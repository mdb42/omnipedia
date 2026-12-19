"""The provenance gate of the tree migration's acceptance run (docs/design/tree-migration.md): suppression on the new
tree, across a generation swap, against a local content store.

    python tools/tree_migration/provenance_check.py prepare --store DIR --after AFTER.json SLUG ...
    python tools/tree_migration/provenance_check.py run --store DIR --after AFTER.json

prepare: records the source hashes of the named pages in a new local store's suppression record, then publishes this
working tree there with one unrelated page edited and the record in its manifest (as the publisher republishes after a
redaction), so the site's own build and the published state differ and reconciliation swaps generations.

run: starts this checkout's site against the store, then checks every page twice, before and after reconciliation
activates the published state: /library/<slug> and the old /wiki/<slug> answer 410 for a redacted page, 503 for a
page that shows a redacted page's title (its links, backlinks, parent chain and members, computed here from the
snapshot AFTER.json of tools/tree_migration/snapshot.py, not by the code under test), else 200 (the old URL 301);
/api/page likewise; and the pages assembled from many (/library, search, the APIs, /mcp, the sitemap) answer 503.
"""
import argparse
import json
import os
import sys
import tempfile
import time
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EDITED = 'k-means'
MARKER = 'Provenance-check-marker'
ASSEMBLED = ['/', '/library', '/search?q=retrieval', '/api/search?q=retrieval', '/api/browse', '/sitemap.xml',
             '/llms.txt', '/bibliography', '/stats', '/search-index.json']


def bare_app():
    sys.path.insert(0, str(ROOT))
    if 'app' not in sys.modules:
        pkg = types.ModuleType('app')
        pkg.__path__ = [str(ROOT / 'app')]
        sys.modules['app'] = pkg


def prepare(args):
    bare_app()
    from app import blob_provider as BP, manifest as M
    from app.tree import Tree
    after = json.loads(Path(args.after).read_text(encoding='utf-8'))
    by_slug = {p['slug']: p for p in after['pages'].values()}
    store_dir = Path(args.store)
    if store_dir.exists():
        sys.exit(f'{store_dir} exists: give a new directory')
    files = BP.tree_files(Tree(ROOT))
    page = f'app/content/library/{EDITED}.md'
    files[page] = files[page] + f'\n\n{MARKER}\n'.encode()
    # The site's source hash: the file's bytes with CRLF normalized to LF (app/manifest.py), as git stores them.
    hashes = sorted(M.sha256(M._bytes(ROOT / f'app/content/library/{s}.md')) for s in args.slugs if s in by_slug)
    record = {'format': 1, 'version': 1, 'hashes': hashes}
    # The publisher publishes the union of the records, the tree's mirror included (a redaction recorded after a
    # commit was published reaches the store by republishing): the published state carries suppression version 1.
    files['app/content/suppressed.json'] = json.dumps(record).encode()
    tree = Path(tempfile.mkdtemp(prefix='omni-prov-tree-'))
    for path, data in files.items():
        out = tree / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    aliases = {'anthropic-research-library': 'anthropic-research', 'applied-statistics': 'statistics'}
    store = BP.DirStore(store_dir)
    (store_dir / BP.RECORD).parent.mkdir(parents=True, exist_ok=True)
    (store_dir / BP.RECORD).write_text(json.dumps(record), encoding='utf-8')
    man = M.build_manifest(tree, aliases=aliases)
    BP.publish(store, files, man, 'c' * 40, log=print)
    Path(store_dir / 'acceptance-redacted.json').write_text(json.dumps(args.slugs), encoding='utf-8')
    print(f'published {len(files)} files (one edited: {EDITED}); recorded {len(hashes)} hashes: {args.slugs}')


def expected(after, redacted):
    pages = {p['slug']: p for p in after['pages'].values()}
    near = {s: set() for s in pages}
    for s, p in pages.items():
        for t in p['links']:
            t = t[5:].split('#')[0] if t.startswith('page:') else None
            if t in pages and t != s:
                near[s].add(t)
                near[t].add(s)
        parent, seen = p.get('parent'), {s}
        if parent in pages:
            near[parent].add(s)
        while parent in pages and parent not in seen:
            near[s].add(parent)
            seen.add(parent)
            parent = pages[parent].get('parent')
    out = {}
    for s in pages:
        if s in redacted:
            out[s] = 410
        elif near[s] & set(redacted):
            out[s] = 503
        else:
            out[s] = 200
    return out


def run(args):
    for k in ('APPSETTING_SQL_CONNECTION_STRING', 'APPSETTING_STORAGE_SAS_URL', 'BLOB_SAS_URL', 'STORE_SAS_URL',
              'STORE_ACCOUNT_URL', 'WEBSITE_SITE_NAME'):
        os.environ[k] = ''
    os.environ.pop('STORE', None)
    tmp = tempfile.mkdtemp(prefix='omni-prov-')
    os.environ.update(STORE_DIR=str(Path(args.store).resolve()), HOME_STATS_WAREHOUSE='0', WAREHOUSE_AUTOLOAD='0',
                      TMP=tmp, TEMP=tmp, TMPDIR=tmp, SEARCH_HYBRID='0')
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    after = json.loads(Path(args.after).read_text(encoding='utf-8'))
    redacted = json.loads((Path(args.store) / 'acceptance-redacted.json').read_text(encoding='utf-8'))
    want = expected(after, redacted)
    print(f'redacted {redacted}: expected {sum(v == 410 for v in want.values())} pages 410, '
          f'{sum(v == 503 for v in want.values())} pages 503, {sum(v == 200 for v in want.values())} pages 200')
    t0 = time.time()
    from app import app, ratelimit, reconcile
    from app.site import current
    client = app.test_client()

    class Unlimited:
        """The test client, with the per-client request limit of /api/* and /mcp cleared before each request."""
        def __getattr__(self, name):
            ratelimit._hits.clear()
            return getattr(client, name)
    c = Unlimited()
    failures = []

    def check(label):
        cur = current()
        print(f'{label}: generation {cur.generation[:12]}, content state {cur.identities["content_state"][:12]}, '
              f'suppression {cur.suppression.version if cur.suppression else None}, '
              f'{len(cur.suppression.redacted) if cur.suppression else 0} redacted, '
              f'{len(cur.suppression.withheld) if cur.suppression else 0} withheld')
        got = {}
        for s, code in sorted(want.items()):
            for path in (f'/library/{s}', f'/wiki/{s}', f'/api/page/{s}'):
                r = c.get(path)
                got[r.status_code] = got.get(r.status_code, 0) + 1
                if r.status_code != (301 if code == 200 and path.startswith('/wiki/') else code):
                    failures.append(f'{label} {path}: {r.status_code}, expected {code}')
        for path in ASSEMBLED:
            r = c.get(path)
            if r.status_code != 503:
                failures.append(f'{label} {path}: {r.status_code}, expected 503')
        r = c.post('/mcp', json={'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'})
        if r.status_code != 503:
            failures.append(f'{label} POST /mcp: {r.status_code}, expected 503')
        print(f'  page, old URL and /api/page answers by status: {got}')
        edited = MARKER in c.get(f'/api/page/{EDITED}?max_chars=200000').get_data(as_text=True)
        return edited

    edited_before = check('before the swap')
    published = None
    while time.time() - t0 < args.wait:
        st = reconcile.state
        published = (st.get('published') or {}).get('content_state')
        if st['status'] in ('current', 'failed') and published and current().identities['content_state'] == published:
            break
        time.sleep(2)
    print(f'reconcile: {reconcile.state["status"]} ({reconcile.state.get("detail")})')
    swapped = current().identities['content_state'] == published
    edited_after = check('after the swap')
    print(f'generation swap: {swapped}; the edit served before {edited_before}, after {edited_after}')
    if not swapped or edited_before or not edited_after:
        failures.append('the published state was not activated')
    print(f'{len(failures)} failures')
    for f in failures[:60]:
        print('  ' + f)
    sys.stdout.flush()
    os._exit(1 if failures else 0)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=('prepare', 'run'))
    ap.add_argument('--store', required=True)
    ap.add_argument('--after', required=True)
    ap.add_argument('--wait', type=int, default=900)
    ap.add_argument('slugs', nargs='*')
    args = ap.parse_intermixed_args(argv)
    prepare(args) if args.mode == 'prepare' else run(args)


if __name__ == '__main__':
    main()
