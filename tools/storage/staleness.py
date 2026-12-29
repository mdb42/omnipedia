"""The staleness check (content store step 4; docs/design/content-store.md, section 7.2): a stalled path logs no error.

    python tools/storage/staleness.py [--site https://omnipedia.tech] [--store-dir DIR]

Run hourly by .github/workflows/staleness.yml, from a checkout of main with its history and the container SAS in
STORE_SAS_URL (never printed). Each problem is one line starting with its category (publication, site, redaction,
SAS, store, deploy); the exit status is 1 when there is any. The job opens one issue per category ("Content store:
<category>", or "Deploy: behind main") unless one is open, which GitHub sends to the owner by email, and does not
itself fail (no hourly failure emails):

- publication behind main: the pointer's commit is not the tip of main, and the first commit after it is more than
  MAX_AGE_S old (a failed or stopped publishing job, an expired SAS);
- the site behind the pointer: the live content state differs from the published one more than MAX_AGE_S after it
  was published (a failing build, an incompatible state waiting for a deploy, the site not reading the store);
- the warehouse behind the site: the site serves the published state, but its warehouse load (/api/version
  `warehouse`) has not loaded the published commit MAX_AGE_S after publication (reported as a site problem);
- a redaction not applied: the blob record's version is above the one the site reports, on two reads 90 s apart;
- the SAS expires within RENEW_DAYS days (from its `se` field; the URL itself is never printed);
- a deploy due and not done: the deploy decision (tools/deploy_needed.py) for the tip of main against the commit the
  site runs says deploy, and the first commit on main that made it due is more than DEPLOY_MAX_AGE_S old. A deploy can
  be lost without any run failing: GitHub keeps one waiting job per concurrency group and cancels the waiting one when
  another queues, which is not always the older commit, and the older deploy then skips itself as not the newest
  (finding A of the review of fix 2, 2026-12-29; docs/design/pipeline.md). A failed deploy shows here too.
A transient site status (behind, error, building) is read again RECHECK_S later before it counts.
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commitmap  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # tools/: deploy_needed (stdlib only)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
if 'app' not in sys.modules:   # a bare package: app/__init__.py would build the whole site
    import types
    _pkg = types.ModuleType('app')
    _pkg.__path__ = [str(ROOT / 'app')]
    sys.modules['app'] = _pkg

MAX_AGE_S = 3600
DEPLOY_MAX_AGE_S = 90 * 60   # a run takes about 25-35 minutes, more when queued behind another deploy
RENEW_DAYS = 30
RECHECK_S = 90


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True)


def live(site):
    try:
        with urllib.request.urlopen(f'{site}/api/version', timeout=30) as r:
            return json.load(r)
    except Exception as e:   # noqa: BLE001
        return {'error': type(e).__name__}


def sas_expiry(url, now):
    """Days until the SAS's `se` (expiry), or None if it has none. Raises ValueError with a fixed message (never the
    field, which a mis-pasted URL may run into the signature)."""
    se = urllib.parse.parse_qs(urllib.parse.urlsplit(url.strip()).query).get('se')
    if not se:
        return None
    try:
        when = dt.datetime.fromisoformat(se[0].replace('Z', '+00:00'))
    except ValueError:
        raise ValueError('the store SAS has an expiry (se) that cannot be read') from None
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt.timezone.utc)
    return (when.timestamp() - now) / 86400


def publication_problems(ptr, tip, now, git=git):
    if ptr is None:
        return ['publication: nothing is published (no pointer in the store)']
    ptr = dict(ptr, git_commit=commitmap.current(ptr['git_commit']))   # ids from before the move to mdb42/omnipedia
    if ptr['git_commit'] == tip:
        return []
    if git('merge-base', '--is-ancestor', ptr['git_commit'], tip).returncode != 0:
        return [f'publication: the published commit {ptr["git_commit"][:12]} is not an ancestor of main '
                f'({tip[:12]}): history was rewritten, or a newer commit is missing here']
    r = git('rev-list', '--first-parent', '--reverse', f'{ptr["git_commit"]}..{tip}')
    first = r.stdout.split()
    if r.returncode != 0 or not first:
        return [f'publication: git cannot list the commits after {ptr["git_commit"][:12]}']
    shown = git('show', '-s', '--format=%ct', first[0]).stdout.strip()
    if not shown.isdigit():
        return [f'publication: git cannot date {first[0][:12]}']
    when = int(shown)
    if now - when > MAX_AGE_S:
        return [f'publication: main has moved past the published commit {ptr["git_commit"][:12]} for '
                f'{(now - when) / 3600:.1f} h (the tip is {tip[:12]})']
    return []


def deploy_problems(tip, version, now, git=git, decide=None):
    """A deploy due for main and not done within DEPLOY_MAX_AGE_S (above). A site that does not answer is the site
    category's problem, not this one's."""
    import deploy_needed as DN
    decide = decide or DN.decide
    live = version.get('commit')
    if not (isinstance(live, str) and len(live) == 40):
        return []
    store_live = (version.get('store') or {}).get('status') in DN.STORE_LIVE and DN.SKIP_PUBLISHED_CONTENT
    due, reason = decide(tip, live, store_live)
    if not due:
        return []
    if git('merge-base', '--is-ancestor', live, tip).returncode != 0:
        return [f'deploy: the live commit {live[:12]} is not an ancestor of main ({tip[:12]}): {reason}']
    r = git('rev-list', '--first-parent', '--reverse', f'{live}..{tip}')
    if r.returncode != 0:
        return [f'deploy: git cannot list the commits after the live commit {live[:12]}']
    first = next((c for c in r.stdout.split() if decide(c, live, store_live)[0]), tip)
    shown = git('show', '-s', '--format=%ct', first).stdout.strip()
    if not shown.isdigit():
        return [f'deploy: git cannot date {first[:12]}']
    if now - int(shown) > DEPLOY_MAX_AGE_S:
        return [f'deploy: main has needed a deploy for {(now - int(shown)) / 3600:.1f} h, since {first[:12]}; the site '
                f'runs {live[:12]} ({reason}). Run the deploy workflow by hand, or push, to deploy the tip.']
    return []


TRANSIENT = ('behind', 'error', 'building', 'polling')   # counted only when a second read agrees


def site_problems(ptr, version, now):
    if 'error' in version:
        return [f'site: /api/version did not answer ({version["error"]})']
    store = version.get('store')
    out = []
    if not isinstance(store, dict):
        out.append('site: it does not report the store (STORE=off, no managed identity, or older code)')
    else:
        if store.get('status') in ('error', 'failed', 'incompatible', 'behind', 'off'):
            out.append(f'site: store status {store.get("status")}')
        last = store.get('last_pass')
        since = store.get('since')
        building = store.get('status') == 'building' and isinstance(since, (int, float)) and now - since < 45 * 60
        if not building and (not isinstance(last, (int, float)) or now - last > 10 * 60):
            out.append('site: reconciliation has not completed a pass for over 10 minutes (a stopped thread?)')
        read = store.get('record_read_at')
        if not isinstance(read, (int, float)) or now - read > 10 * 60:
            out.append('site: the suppression record has not been read for over 10 minutes')
    if ptr is not None and not isinstance(ptr.get('published_at'), (int, float)):
        out.append('site: the pointer has no publication time')
    elif ptr is not None and version.get('content_state') != ptr['content_state'] \
            and now - ptr['published_at'] > MAX_AGE_S:
        out.append(f'site: it serves content state {str(version.get("content_state"))[:12]}, not the one published '
                   f'{(now - ptr["published_at"]) / 3600:.1f} h ago ({ptr["content_state"][:12]}, state '
                   f'{ptr["state_version"]})')
    out += warehouse_problems(ptr, version, now)
    return out


WAREHOUSE_DONE = ('loaded', 'already loaded')


def warehouse_problems(ptr, version, now):
    """The warehouse behind the site: the site serves the published content state, the pointer has a warehouse
    snapshot published over MAX_AGE_S ago, and the site's load (/api/version `warehouse`, when configured) has not
    loaded that commit. Reported in the site category."""
    wh = version.get('warehouse')
    if not isinstance(wh, dict) or wh.get('configured') is not True or ptr is None \
            or not ptr.get('warehouse_sha256') or version.get('content_state') != ptr['content_state'] \
            or not isinstance(ptr.get('published_at'), (int, float)) or now - ptr['published_at'] <= MAX_AGE_S:
        return []
    last = wh.get('last') if isinstance(wh.get('last'), dict) else {}
    if last.get('commit') == ptr['git_commit'] and last.get('status') in WAREHOUSE_DONE:
        return []
    why = ', '.join(f'{k} {v}' for k, v in (
        ('last load', f'{last.get("status")} of {str(last.get("commit"))[:12]} at {last.get("at")}' if last else None),
        ('hand-off', (wh.get('handoff') or {}).get('reason')), ('running since', (wh.get('running') or {}).get('since')),
        ('next attempt', (wh.get('retry') or {}).get('next_at'))) if v)
    return [f'site: the warehouse has not loaded the published commit {ptr["git_commit"][:12]} '
            f'{(now - ptr["published_at"]) / 3600:.1f} h after it was published ({why or "no load attempted"})']


def main(argv=None, live=live, sleep=time.sleep):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--site', default='https://omnipedia.tech')
    p.add_argument('--store-dir')
    p.add_argument('--tip', help='the commit of main (default: HEAD)')
    args = p.parse_args(argv)
    from app import blob_provider as BP
    now = time.time()
    problems = []

    def done():
        for line in problems:
            print(line)
        return 1 if problems else 0
    url = os.environ.get('STORE_SAS_URL', '')
    if args.store_dir:
        store = BP.DirStore(args.store_dir)
    else:
        try:
            store = BP.HttpStore(sas_url=url)
            days = sas_expiry(url, now)
        except ValueError as e:   # never the URL
            problems.append(f'SAS: {e} (STORE_SAS_URL)')
            return done()
        if days is not None and days < RENEW_DAYS:
            problems.append(f'SAS: the store SAS (STORE_SAS_URL) expires in {days:.0f} days: generate a new one'
                            if days > 0 else 'SAS: the store SAS (STORE_SAS_URL) has expired: generate a new one')
    try:
        ptr, _ = BP.read_pointer(store)
        record, _ = BP.read_record(store)
    except (OSError, ValueError) as e:
        problems.append(f'store: it cannot be read: {e}')
        return done()
    tip = args.tip or git('rev-parse', 'HEAD').stdout.strip()
    problems += publication_problems(ptr, tip, now)
    version = live(args.site)
    found = site_problems(ptr, version, now)
    if found and ('error' in version or (version.get('store') or {}).get('status') in TRANSIENT + ('current',)):
        sleep(RECHECK_S)   # a deploy, a restart or a build in progress passes; a stuck one does not
        version = live(args.site)
        found = site_problems(ptr, version, time.time())
    problems += found
    problems += deploy_problems(tip, version, time.time())
    if record is not None and record[0] > 0:
        applied = version.get('suppression')
        if type(applied) is not int or applied < record[0]:
            sleep(RECHECK_S)
            applied = live(args.site).get('suppression')
            if type(applied) is not int or applied < record[0]:
                problems.append(f'redaction: the blob record is at version {record[0]}, the site applies {applied}')
    if not problems:
        print(f'staleness: fine (published {ptr["git_commit"][:12] if ptr else None}, state '
              f'{ptr["state_version"] if ptr else None}; site {str(version.get("content_state"))[:12]})')
    return done()


if __name__ == '__main__':
    sys.exit(main())
