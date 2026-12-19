"""The rollout gate of the tree migration's acceptance run (docs/design/tree-migration.md): a warehouse loader of
another checkout (release 2, before the migration) facing a snapshot of the new tree must refuse it as
`incompatible` before it writes anything, by each path that loads at run time: the startup thread
(`start_from_settings`) and the published-snapshot load (`apply_published`), and `autoload` itself.

    DB_URL=<a local throwaway database> python tools/tree_migration/rollout_loader.py --root <old checkout> \
        --snapshot <new snapshot.json.gz>

Loads that checkout's app/warehouse_load.py by its path (as tools/db/load.py does; the site is not imported). Counts
the rows of meta.[load] and the pages before and after; exit status 1 unless every path answered `incompatible`
and nothing was written. Never point DB_URL at Azure.
"""
import argparse
import importlib.util
import logging
import os
import sys
from pathlib import Path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True)
    ap.add_argument('--snapshot', required=True)
    args = ap.parse_args(argv)
    url = os.environ.get('DB_URL', '')
    if 'localhost' not in url and '127.0.0.1' not in url:
        sys.exit('DB_URL must name a local database')
    spec = importlib.util.spec_from_file_location('warehouse_load_under_test',
                                                  Path(args.root) / 'app' / 'warehouse_load.py')
    WL = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(WL)
    records = []

    class Keep(logging.Handler):
        def emit(self, record):
            records.append(record.getMessage())
    WL.log.addHandler(Keep())
    WL.log.setLevel(logging.INFO)
    from sqlalchemy import text
    eng = WL.make_engine(url)

    def counts():
        with eng.connect() as c:
            return (c.execute(text('SELECT COUNT(*) FROM meta.[load]')).scalar(),
                    c.execute(text('SELECT COUNT(*) FROM content.page')).scalar(),
                    c.execute(text('SELECT COUNT(*) FROM content.page_revision')).scalar())

    head = WL.read_header(args.snapshot)
    print(f'loader of {args.root}: supports compatibility {WL.supported_compatibility()}; snapshot {head["git_sha"][:12]} '
          f'needs {head.get("compatibility_version")}')
    before = counts()
    print(f'before: meta.[load] rows, pages, revisions = {before}')
    results = {}
    results['autoload'] = WL.autoload(eng, args.snapshot)
    env = {WL.SETTING: url, WL.ENABLE: '1'}
    thread = WL.start_from_settings(path=args.snapshot, environ=env)
    if thread is None:
        results['startup thread'] = ('not started', '')
    else:
        thread.join(600)
        results['startup thread'] = ('finished' if not thread.is_alive() else 'still running', '')
    WL.configure(environ=env)
    t = WL.apply_published(args.snapshot, 'acceptance-key')
    if t is None:
        results['apply_published'] = ('not started', '')
    else:
        t.join(600)
        results['apply_published'] = ('final' if WL._published['done'] == 'acceptance-key' else 'not final', '')
    after = counts()
    print(f'after:  meta.[load] rows, pages, revisions = {after}')
    for k, v in results.items():
        print(f'{k}: {v[0]} {v[1]}')
    print('log lines:')
    for r in records:
        print('  ' + r)
    refused = [r for r in records if 'refused' in r and head['git_sha'][:7] in r]
    ok = (results['autoload'][0] == 'incompatible' and before == after and len(refused) == 3
          and results['startup thread'][0] == 'finished' and results['apply_published'][0] == 'final')
    print('ROLLOUT GATE: ' + ('pass' if ok else 'FAIL') + f' ({len(refused)} refusals logged, rows unchanged: '
          f'{before == after})')
    eng.dispose()
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
