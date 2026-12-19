"""The HTTP gate of the tree migration's acceptance run (docs/design/tree-migration.md): every URL the old site served
still reaches its page, in one hop, from the new site.

    python tools/tree_migration/http_check.py --root <new checkout> --before BEFORE.json

For every old sitemap URL, every page's old URL under /wiki/, /research/ and /library/, every old alias under each
prefix, every MOVED_TO_COURSE slug and the old index and course URLs: GET and HEAD, each with and without a query
string, must answer 200, or 301 with the exact expected Location (query kept) whose GET answers 200. Lists every
failure; exit status 1 if there is any.
"""
import argparse
import importlib
import json
import os
import sys
from pathlib import Path

SITE = 'https://omnipedia.tech'
COURSES = {'csc-790': 'information-retrieval', 'mth-645': 'statistics', 'mth-532': 'abstract-algebra',
           'csc-742': 'evolutionary-computation', 'eng-684': None}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True)
    ap.add_argument('--before', required=True)
    args = ap.parse_args(argv)
    before = json.loads(Path(args.before).read_text(encoding='utf-8'))
    root = Path(args.root).resolve()
    os.chdir(root)
    sys.path.insert(0, str(root))
    for k in ('APPSETTING_SQL_CONNECTION_STRING', 'APPSETTING_STORAGE_SAS_URL', 'BLOB_SAS_URL', 'STORE_SAS_URL',
              'STORE_ACCOUNT_URL', 'STORE_DIR', 'WEBSITE_SITE_NAME'):
        os.environ[k] = ''
    os.environ.update(HOME_STATS_WAREHOUSE='0', WAREHOUSE_AUTOLOAD='0', STORE='off')
    from app import app
    routes = importlib.import_module('app.routes')
    wiki = importlib.import_module('app.site').site().wiki
    client = app.test_client()

    expect = {}   # old path -> final path (None: 404 expected)
    for url in before['sitemap']:
        path = url[len(SITE):] or '/'
        expect[path] = None   # filled below from the page or the index rules
    uid_slug = {lock['uid']: s for s, lock in json.loads((root / 'app/content/pages.lock.json')
                                                          .read_text(encoding='utf-8'))['pages'].items()}
    old_url = {}
    for uid, p in before['pages'].items():
        new = uid_slug.get(uid)
        if new is None or wiki.get(new) is None:
            continue
        final = wiki.get(new)['url']
        old_url[p['url']] = final
        for prefix in ('/wiki/', '/research/', '/library/'):
            expect[prefix + p['slug']] = final
    for old, new in {**before['aliases'], **routes.SLUG_ALIASES}.items():
        target = routes.SLUG_ALIASES.get(old, new)
        if wiki.get(target):
            for prefix in ('/wiki/', '/research/', '/library/'):
                expect[prefix + old] = wiki.get(target)['url']
    for old, course_path in before.get('moved_to_course', {}).items():
        course = course_path.rstrip('/').split('/')[-1]
        coll = COURSES.get(course)
        target = routes.SLUG_ALIASES.get(old, old)
        final = wiki.get(target)['url'] if wiki.get(target) else ('/library/' + coll if coll else '/library')
        for prefix in ('/wiki/', '/library/'):
            expect[prefix + old] = final
    for path in ('/wiki', '/wiki/', '/research', '/research/', '/academics', '/academics/'):
        expect[path] = '/library'
    for course, coll in COURSES.items():
        expect['/academics/' + course] = '/library/' + coll if coll else '/library'
    for path in list(expect):
        if expect[path] is None:
            expect[path] = old_url.get(path, path)   # an index page that stays where it was
    expect['/academics/xyz-000'] = 404
    expect['/wiki/no-such-page'] = 404

    failures, counts = [], {'200': 0, '301': 0, '404': 0}
    for path, final in sorted(expect.items()):
        for qs in ('', '?x=1&y=two'):
            for method in ('get', 'head'):
                r = getattr(client, method)(path + qs)
                if final == 404:
                    ok = r.status_code == 404
                    counts['404'] += ok
                elif final == path:
                    ok = r.status_code == 200
                    counts['200'] += ok
                else:
                    loc = r.headers.get('Location', '')
                    loc = loc[len(SITE):] if loc.startswith(SITE) else loc
                    ok = r.status_code == 301 and loc == final + qs
                    if ok and method == 'get':
                        ok = client.get(loc).status_code == 200   # one hop
                    counts['301'] += ok
                if not ok:
                    failures.append(f'{method.upper()} {path + qs}: {r.status_code} '
                                    f'{r.headers.get("Location", "")} (expected {final})')
    print(f'{len(expect)} old paths, each by GET and HEAD with and without a query string: {counts}')
    print(f'{len(failures)} failures')
    for f in failures[:100]:
        print('  ' + f)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
