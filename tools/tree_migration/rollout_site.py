"""The site half of the rollout gate (docs/design/tree-migration.md, acceptance run): start one checkout's site against
a local content store and report what its reconciliation does with the published tree, then request some paths.

    python tools/tree_migration/rollout_site.py --root <checkout> --store <store dir> [--wait 240] [PATH ...]

Imports `--root`'s own app with STORE_DIR set (the warehouse load, the warehouse statistics and every secret off),
waits until reconciliation leaves 'polling'/'building' (or --wait seconds pass), then prints /api/version's store and
startup fields, the generation's content state and each PATH's status. Builds go to a temporary directory outside the
repository.
"""
import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True)
    ap.add_argument('--store', required=True)
    ap.add_argument('--wait', type=int, default=240)
    ap.add_argument('paths', nargs='*')
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    os.chdir(root)
    sys.path.insert(0, str(root))
    for k in ('APPSETTING_SQL_CONNECTION_STRING', 'APPSETTING_STORAGE_SAS_URL', 'BLOB_SAS_URL', 'STORE_SAS_URL',
              'STORE_ACCOUNT_URL', 'WEBSITE_SITE_NAME'):
        os.environ[k] = ''
    os.environ.pop('STORE', None)
    tmp = tempfile.mkdtemp(prefix='omni-rollout-')
    os.environ.update(STORE_DIR=str(Path(args.store).resolve()), HOME_STATS_WAREHOUSE='0', WAREHOUSE_AUTOLOAD='0',
                      TMP=tmp, TEMP=tmp, TMPDIR=tmp)
    t0 = time.time()
    from app import app, reconcile
    from app.site import current
    c = app.test_client()
    seen = []
    while time.time() - t0 < args.wait:
        st = reconcile.state['status']
        if not seen or seen[-1] != st:
            seen.append(st)
        if st not in ('off', 'polling', 'building') and time.time() - t0 > 5:
            break
        time.sleep(1)
    v = c.get('/api/version').get_json()
    print('reconcile statuses seen:', seen)
    print('reconcile:', json.dumps(reconcile.state, default=str))
    print('api/version store:', json.dumps(v.get('store'), default=str))
    print('api/version startup:', json.dumps(v.get('startup'), default=str))
    cur = current()
    print('serving content state:', cur.identities['content_state'][:12] if cur else None, 'pages:',
          len(cur.wiki.articles) if cur else None)
    for p in args.paths:
        r = c.get(p)
        print(f'GET {p}: {r.status_code} {r.headers.get("Location", "")}')
    print(f'elapsed {time.time() - t0:.0f} s')
    sys.stdout.flush()
    os._exit(0)   # the reconciliation thread is a daemon; do not wait for it


if __name__ == '__main__':
    main()
