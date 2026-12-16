"""Redact a text: the emergency procedure through store step 4 (docs/design/content-store.md, section 10).

    python tools/redact.py <slug or sha256> [...] --reason "personal data"

A redaction suppresses an exact text by its source hash (a page's file, CRLF as LF). This tool:

1. resolves each slug to the source hash of its current file (or takes a hash as given);
2. records the hashes in the blob record `visibility/suppressed.json` (the moment the redaction takes effect: each
   instance applies it within 30 seconds, without a rebuild): directly when STORE_SAS_URL is in the environment or
   in .env (never printed), else through the `redact` workflow (.github/workflows/redact.yml), which holds the SAS;
3. mirrors the record in git (app/content/suppressed.json, hashes only), for you to commit with the fix;
4. keeps the reason out of git and the store: one line in tools/storage/out/redactions.tsv (gitignored);
5. waits until the live site reports the new version as applied (/api/version `suppression`).

It reports the three separately: recorded in the blob, mirrored in git, applied by the site. Then: commit the mirror
with a fix commit that removes or replaces the text (the publishing job publishes it, and the conservative mode ends
once a clean generation is active). Whether to rewrite git history is the owner's decision (a force push, which
the publishing job then stops on until re-published deliberately); tags such as `paper-submitted-2026-11-23` keep
old trees reachable.

The warehouse's derived rows of a redacted text are refused by its loader (step 4 part 2c).
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if 'app' not in sys.modules:   # a bare package: app/__init__.py would build the whole site
    import types
    _pkg = types.ModuleType('app')
    _pkg.__path__ = [str(ROOT / 'app')]
    sys.modules['app'] = _pkg

HEX64 = re.compile(r'[0-9a-f]{64}')
REASONS = ROOT / 'tools' / 'storage' / 'out' / 'redactions.tsv'
SITE = 'https://omnipedia.tech'


def resolve(targets):
    """[(slug or None, hash)] for slugs and hashes."""
    from app import manifest as M
    pages = {slug: path for _, slug, path in M.page_sources(ROOT)}
    out = []
    for t in targets:
        t = t.strip()
        if HEX64.fullmatch(t.lower()):
            slug = next((s for s, p in pages.items() if M.sha256(M._bytes(p)) == t.lower()), None)
            out.append((slug, t.lower()))
        elif t in pages:
            out.append((t, M.sha256(M._bytes(pages[t]))))
        else:
            raise SystemExit(f'redact: {t!r} is neither a page slug nor a sha256')
    return out


def sas_url():
    if os.environ.get('STORE_SAS_URL'):
        return os.environ['STORE_SAS_URL']
    env = ROOT / '.env'
    if env.exists():
        for line in env.read_text(encoding='utf-8').splitlines():
            key, _, value = line.partition('=')
            if key.strip() == 'STORE_SAS_URL' and value.strip():
                return value.strip().strip('"').strip("'")
    return None


def record_directly(url, hashes, store_dir=None):
    """The blob record after adding the hashes: (version, every hash it holds)."""
    from app import blob_provider as BP
    store = BP.DirStore(store_dir) if store_dir else BP.HttpStore(sas_url=url)
    return BP.add_to_record(store, hashes)


def _gh(*args):
    return subprocess.run(['gh', *args], cwd=ROOT, capture_output=True, text=True)


def _run_ids():
    r = _gh('run', 'list', '--workflow', 'redact.yml', '--limit', '20', '--json', 'databaseId')
    return {run['databaseId'] for run in json.loads(r.stdout or '[]')}


def record_by_workflow(hashes):
    """Run the redact workflow; returns the blob record it reports. Only a run started here counts, and it must
    have succeeded and report every hash."""
    before = _run_ids()
    r = _gh('workflow', 'run', 'redact.yml', '-f', f'hashes={" ".join(hashes)}')
    if r.returncode != 0:
        raise SystemExit(f'redact: the workflow did not start: {r.stderr.strip()[:300]}')
    run_id = None
    for _ in range(45):   # the run just started: an id not listed before
        time.sleep(4)
        new = _run_ids() - before
        if new:
            run_id = min(new)
            break
    if not run_id:
        raise SystemExit('redact: the workflow run did not appear; check the Actions tab')
    watch = subprocess.run(['gh', 'run', 'watch', str(run_id), '--exit-status', '--interval', '5'], cwd=ROOT,
                           capture_output=True)
    if watch.returncode != 0:
        raise SystemExit(f'redact: the workflow run {run_id} failed; nothing is confirmed recorded')
    log = _gh('run', 'view', str(run_id), '--log').stdout
    versions = re.findall(r'record: version (\d+)', log)
    held = re.findall(r'record hashes: ([0-9a-f ]*)', log)
    if not versions or not held:
        raise SystemExit(f'redact: the workflow run {run_id} did not report the record')
    record = (int(versions[-1]), frozenset(held[-1].split()))
    if not set(hashes) <= record[1]:
        raise SystemExit(f'redact: the workflow run {run_id} reports a record without every hash')
    return record


def mirror(record):
    """Write the git mirror: the union of it and the blob's whole record (so it never drops a hash the blob holds)."""
    from app import suppression as S
    merged = S.union(S.load(), record)
    S.RECORD.write_bytes(S.to_bytes(merged))
    return merged


def applied_version(site):
    try:
        with urllib.request.urlopen(f'{site}/api/version', timeout=20) as r:
            return json.load(r).get('suppression')
    except Exception:   # noqa: BLE001
        return None


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('targets', nargs='+', help='page slugs or source hashes')
    p.add_argument('--reason', required=True, help='kept locally in tools/storage/out/redactions.tsv only')
    p.add_argument('--site', default=SITE)
    p.add_argument('--store-dir', help='a local store (tests, trials); skips the wait for the site')
    p.add_argument('--no-wait', action='store_true', help='do not wait for the site to apply it')
    args = p.parse_args(argv)

    pairs = resolve(args.targets)
    hashes = sorted({h for _, h in pairs})
    for slug, h in pairs:
        print(f'redact: {slug or "(no current page)"} {h}')
    url = None if args.store_dir else sas_url()
    record = (record_directly(url, hashes, args.store_dir) if (url or args.store_dir)
              else record_by_workflow(hashes))
    version = record[0]
    print(f'1. recorded in the blob: version {version}')
    merged = mirror(record)
    print(f'2. mirrored in git: {S_path()} (version {merged[0]}); commit it with the fix commit')
    REASONS.parent.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    with REASONS.open('a', encoding='utf-8') as f:
        for slug, h in pairs:
            f.write(f'{now}\t{h}\t{slug or ""}\t{" ".join(args.reason.split())}\n')
    if args.store_dir or args.no_wait:
        print('3. applied by the site: not checked')
        return 0
    deadline = time.time() + 300
    seen = None
    while time.time() < deadline:
        seen = applied_version(args.site)
        if isinstance(seen, int) and seen >= version:
            break
        time.sleep(10)
    if isinstance(seen, int) and seen >= version:
        print(f'3. applied by the site: version {seen}')
    else:
        print(f'3. applied by the site: NOT YET (it reports {seen}); check {args.site}/api/version')
        return 1
    print('Next: remove or replace the text in a fix commit (with the mirror); the owner decides on history.')
    return 0


def S_path():
    from app import suppression as S
    try:
        return S.RECORD.relative_to(ROOT).as_posix()
    except ValueError:
        return str(S.RECORD)


if __name__ == '__main__':
    sys.exit(main())
