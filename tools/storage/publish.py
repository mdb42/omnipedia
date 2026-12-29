"""Publish the tip of main to the blob provider (content store step 4; docs/design/content-store.md, section 11).

    python tools/storage/publish.py [--store-dir DIR] [--dry-run]

Run by the publishing job (GitHub Actions, no build) after each push to main and every hour, with the container SAS
in STORE_SAS_URL (never printed). --store-dir publishes to a local directory instead (tests, trials).

1. Checks out nothing itself: it publishes the working tree at HEAD, which must be the tip of main (the job checks
   out the tip, with full history for the dates and the ancestry test).
2. Computes the git dates and revision counts (app/lastmod.py), which instances cannot compute without history.
3. Validates at the door: the tree rules (app/tree_rules.py) before anything is written; content must not need newer
   code than any deploy supports (COMPATIBILITY within SUPPORTED_COMPATIBILITY of this commit's code), every page has
   a uid, the suppression record is readable, and no page's current text is redacted (its source hash in the record):
   a new commit is published only once the fix commit has removed the text. Republishing the commit the pointer
   already names is allowed, so a redaction recorded since still reaches the published manifest.
4. Builds the warehouse load's snapshot of the commit (tools/db/load.py --snapshot), published as one more object
   that an instance applies (app/warehouse_load.py); without it the content is published anyway.
5. Uploads the objects, the manifest and last the pointer (app/blob_provider.py); a pointer at a later commit means
   a newer run already published (exit 0); one that is not an ancestor means history was rewritten (exit 3).
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commitmap  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
if 'app' not in sys.modules:   # a bare package: app/__init__.py would build the whole site
    import types
    _pkg = types.ModuleType('app')
    _pkg.__path__ = [str(ROOT / 'app')]
    sys.modules['app'] = _pkg


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True)


def is_ancestor(a, b):
    """Whether commit a is an ancestor of b. A commit this checkout lacks (a later run published it after this one
    checked out) is fetched once before giving up."""
    a, b = commitmap.current(a), commitmap.current(b)   # ids from before the move to mdb42/omnipedia
    for attempt in (0, 1):
        r = git('merge-base', '--is-ancestor', a, b)
        if r.returncode in (0, 1):
            return r.returncode == 0
        if attempt == 0:
            git('fetch', '--quiet', 'origin', 'main')
    raise RuntimeError(f'git cannot compare {a[:12]} and {b[:12]} (fetch more history): {r.stderr.strip()[:200]}')


def warehouse_snapshot(head, record=None, skip=False, cache=None):
    """The warehouse load's snapshot of the commit (tools/db/load.py --snapshot: the parse, which needs git), without
    the text of pages the suppression `record` (the union published) redacts; None when it cannot be built: the content
    is published anyway, and the warehouse keeps its last load."""
    if skip:
        return None
    import tempfile
    from app import suppression
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / 'snapshot.json.gz'
        rec = Path(d) / 'suppressed.json'
        rec.write_bytes(suppression.to_bytes(record or (0, frozenset())))
        env = {k: v for k, v in os.environ.items() if k not in ('STORE_SAS_URL', 'STORE_DIR')}   # the record given
        r = subprocess.run([sys.executable, str(ROOT / 'tools' / 'db' / 'load.py'), '--snapshot', str(out),
                            '--commit', head, '--suppressed', str(rec),
                            *(['--cache', str(Path(cache).resolve())] if cache else [])],
                           cwd=ROOT, capture_output=True, text=True, env=env)
        if r.returncode != 0 or not out.exists():
            print(f'publish: no warehouse snapshot ({(r.stderr or r.stdout).strip()[-300:]})', file=sys.stderr)
            return None
        lines = r.stdout.strip().splitlines()
        for line in lines:
            if line.strip().startswith(('history', 'parsed')) or line.startswith('snapshot:'):
                print(line.strip())
        if not lines:
            print('publish: warehouse snapshot built')
        return out.read_bytes()


def redacted(record, pages, predecessors=None):
    """[(slug, source hash)] of the pages (slug, source hash) whose text the suppression record (version, hashes)
    redacts: their own hash or one of its predecessors (the tree's hash-predecessors.json, app/suppression.py) is in
    it. A page without a valid hash raises ValueError: an unreadable page is never taken as unredacted."""
    from app import blob_provider as BP
    from app import suppression
    out = []
    for slug, digest in pages:
        if not (isinstance(digest, str) and BP.DIGEST.fullmatch(digest)):
            raise ValueError(f'page {slug!r} has no source hash (unreadable?)')
        if suppression.identities(digest, predecessors or {}) & record[1]:
            out.append((slug, digest))
    return out


def uploaded_pages(files):
    """[(section, slug, source hash)] of the page files among `files` ({tree path: bytes}, as uploaded), hashed as the
    manifest hashes them (CRLF as LF)."""
    import hashlib
    out = []
    for path, data in files.items():
        parts = path.split('/')
        if len(parts) == 4 and parts[:2] == ['app', 'content'] and parts[2] in ('wiki', 'library') \
                and parts[3].endswith('.md'):
            out.append((parts[2], parts[3][:-3], hashlib.sha256(data.replace(b'\r\n', b'\n')).hexdigest()))
    return out


def page_hashes(root=ROOT):
    """[(slug, source hash)] of every page of the tree at `root`, as the manifest hashes them (CRLF as LF); a file
    that cannot be read raises."""
    import hashlib
    from app import manifest as M
    return [(slug, hashlib.sha256(Path(path).read_bytes().replace(b'\r\n', b'\n')).hexdigest())
            for _, slug, path in M.page_sources(root)]


def current_record(store=None, root=ROOT):
    """The git mirror's suppression record, covered (read only, nothing written) by the blob record when a store is
    given. Raises when either cannot be read."""
    from app import blob_provider as BP
    from app import suppression
    record = suppression.load(suppression.record_path(None if Path(root) == ROOT else root))
    if store is not None:
        blob, _ = BP.read_record(store)
        if blob is not None:
            record = suppression.cover(record, blob)
    return record


def unfixed_redactions(store=None, root=ROOT):
    """[(slug, source hash)] of the current pages whose text is redacted and not yet fixed: the git mirror's record,
    united (read only, nothing written) with the blob record when a store is given. A script that edits pages
    mechanically (release 3's migration, docs/design/tree-migration.md) refuses while this returns anything: an edit
    would change the hash the redaction is keyed on, and the text would no longer be suppressed. Raises when a record
    or a page cannot be read."""
    from app import suppression
    return redacted(current_record(store, root), page_hashes(root), suppression.load_predecessors(root))


class RedactedMeanwhile(Exception):
    """A page of the publication was redacted while the run was publishing it."""


def recheck_record(store, record, pages, head, predecessors=None):
    """before_pointer for BP.publish: read the blob record again just before the pointer moves (redactions are recorded
    independently, by tools/redact.py or the redact workflow) and stop if it now redacts a page being published, unless
    the commit is the pointer's own (published again so the record reaches its manifest)."""
    def check(ptr):
        from app import blob_provider as BP
        from app import suppression
        blob, _ = BP.read_record(store)
        now = suppression.cover(record, blob) if blob is not None else record
        held = redacted(now, pages, predecessors)
        if held and (ptr is None or ptr['git_commit'] != head):
            raise RedactedMeanwhile([slug for slug, _ in held][:10])
    return check


def validate(man):
    from app import manifest as M
    problems = []
    if man['compatibility_version'] > M.SUPPORTED_COMPATIBILITY:
        problems.append(f'content needs compatibility {man["compatibility_version"]}, the code supports '
                        f'{M.SUPPORTED_COMPATIBILITY}')
    missing = [p['slug'] for p in man['pages'] if not p['page_uid']]
    if missing:
        problems.append(f'pages without a uid (run tools/db/update_page_lock.py): {missing[:10]}')
    return problems


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--store-dir', help='publish to a local directory instead of STORE_SAS_URL')
    p.add_argument('--skip-dates', action='store_true', help='do not recompute the git dates (tests)')
    p.add_argument('--dry-run', action='store_true', help='validate and list, write nothing')
    p.add_argument('--skip-warehouse', action='store_true', help='publish no warehouse snapshot (tests)')
    p.add_argument('--cache', help="a directory kept between runs for the snapshot's render cache and page histories "
                                   '(the publishing job restores it; only saves time)')
    args = p.parse_args(argv)

    from app import blob_provider as BP
    from app import lastmod
    from app import manifest as M
    from app import suppression
    from app.builder import slug_aliases
    from app.tree import REPO

    head = git('rev-parse', 'HEAD').stdout.strip()
    if len(head) != 40:
        print('publish: not in a git checkout', file=sys.stderr)
        return 2
    depth = git('rev-list', '--count', '--first-parent', 'HEAD').stdout.strip()
    if not depth.isdigit():
        print('publish: cannot count the history (a shallow checkout?)', file=sys.stderr)
        return 2
    from app import tree_rules
    tree_problems = tree_rules.check_tree(ROOT, slug_aliases())   # before any write
    if tree_problems:
        for line in tree_problems:
            print(f'publish: refused: tree: {line}', file=sys.stderr)
        return 4
    if not args.skip_dates:
        lastmod.build(REPO.lastmod, ROOT, REPO.revisions)
    store = None
    if args.store_dir:
        store = BP.DirStore(args.store_dir)
    elif not args.dry_run:
        if not os.environ.get('STORE_SAS_URL'):
            print('publish: no store (STORE_SAS_URL or --store-dir)', file=sys.stderr)
            return 2
        try:
            store = BP.HttpStore(sas_url=os.environ['STORE_SAS_URL'])
        except ValueError as e:   # the message never contains the URL
            print(f'publish: {e}', file=sys.stderr)
            return 2
    try:
        record = suppression.load(REPO.suppression)   # raises if unreadable: nothing is published
        if store is not None and not args.dry_run:
            # The blob record is authoritative and git mirrors it: publish (and restore either copy to) the union.
            record = BP.merge_record(store, record)
        man = M.build_manifest(ROOT, aliases=slug_aliases(), git_commit=head, suppression_record=record)
    except BP.Conflict:
        print('publish: the suppression record kept changing; the next run publishes', file=sys.stderr)
        return 5
    except OSError as e:   # the store did not answer (the message never contains the URL)
        print(f'publish: the store could not be read: {e}', file=sys.stderr)
        return 5
    except Exception as e:   # noqa: BLE001 - a content error: refuse, and the job opens an issue
        print(f'publish: refused: the content does not parse: {type(e).__name__}: {str(e)[:300]}', file=sys.stderr)
        return 4
    problems = validate(man)
    if problems:
        for line in problems:
            print(f'publish: refused: {line}', file=sys.stderr)
        return 4
    files = BP.tree_files(REPO)
    # The committed hashes of the figures and demos, so a build of this tree chooses blob or /static without the files
    # (app/static_media.py, use_tree; pipeline redesign, change 2).
    from app import static_media
    files[REPO.asset_hashes.relative_to(ROOT).as_posix()] = json.dumps(
        static_media.asset_hashes(), sort_keys=True, separators=(',', ':')).encode('utf-8')
    if record != (0, frozenset()):
        files[REPO.suppression.relative_to(ROOT).as_posix()] = suppression.to_bytes(record)
    # The pages as uploaded, read once: the manifest's hashes must be theirs, and the suppression checks use them.
    pages = uploaded_pages(files)
    if sorted(pages) != sorted((p['section'], p['slug'], p['source_sha256']) for p in man['pages']):
        print('publish: the working tree changed during the run; the next run publishes', file=sys.stderr)
        return 5
    pages = [(slug, digest) for _, slug, digest in pages]
    try:
        # The rewritten pages' previous hashes, as uploaded (a redaction of the text before a rewrite still holds).
        predecessors = suppression.parse_predecessors(files.get(suppression.PREDECESSORS), suppression.PREDECESSORS)
        held = redacted(record, pages, predecessors)
    except ValueError as e:
        print(f'publish: refused: {e}', file=sys.stderr)
        return 4
    if args.dry_run:
        if held:
            print(f'publish: {len(held)} pages hold redacted text: only a republish of the published commit would '
                  f'pass: {[slug for slug, _ in held][:10]}', file=sys.stderr)
        print(f'publish: {head[:12]} would publish {len(files)} files, content state {M.content_state(man)[:12]}')
        return 0
    # The snapshot is built unless the pointer already has one for this commit and content (an hourly run on an
    # unchanged main); without one, BP.publish keeps the pointer's (same commit) or publishes none.
    try:
        ptr, _ = BP.read_pointer(store)
    except (OSError, ValueError) as e:
        print(f'publish: the store could not be read: {e}', file=sys.stderr)
        return 5
    if held and (ptr is None or ptr['git_commit'] != head):
        print(f'publish: refused: {len(held)} pages hold redacted text (commit the fix that removes it first): '
              f'{[slug for slug, _ in held][:10]}', file=sys.stderr)
        return 4
    have = (ptr is not None and ptr['git_commit'] == head and ptr['content_state'] == M.content_state(man)
            and ptr.get('warehouse_sha256'))
    warehouse = None if have else warehouse_snapshot(head, record, args.skip_warehouse, args.cache)
    missing = not have and warehouse is None and not args.skip_warehouse
    for attempt in range(5):
        try:
            outcome = BP.publish(store, files, man, head, is_ancestor=is_ancestor, commit_depth=int(depth),
                                 warehouse=warehouse, before_pointer=recheck_record(store, record, pages, head,
                                                                              predecessors))
            print(f'publish: {outcome}')
            if missing and outcome != 'newer':
                print('publish: published without a warehouse snapshot; the next run tries again', file=sys.stderr)
                return 6
            return 0
        except BP.Conflict:
            print(f'publish: the pointer moved during the run (attempt {attempt + 1}); starting again', file=sys.stderr)
        except BP.HistoryRewritten as e:
            print(f'publish: stopped: {e}', file=sys.stderr)
            return 3
        except RedactedMeanwhile as e:
            print(f'publish: refused: pages were redacted during the run, the pointer was not moved: {e}',
                  file=sys.stderr)
            return 4
        except (OSError, ValueError) as e:   # the record could not be read again: nothing is published
            print(f'publish: the store could not be read: {e}', file=sys.stderr)
            return 5
    return 5


if __name__ == '__main__':
    sys.exit(main())
