"""Per-page facts of one checkout, for the tree migration's acceptance run (docs/design/tree-migration.md, "Before
merge: acceptance run"). Run it on the checkout before the migration and on the one after, then compare the two
files item by item with tools/tree_migration/compare.py.

    python tools/tree_migration/snapshot.py --root <checkout> --out <file.json>

It imports the site of `--root` (its own code and content, never this checkout's), with the warehouse threads, the
warehouse load and the content store switched off, and records per page (keyed by uid from pages.lock.json):

- identity: slug, uid, section, type, title, summary, tags, source and review hashes (of the file's bytes as checked
  out, so CRLF on Windows: compare snapshots of one machine; the site's own source hash normalizes to LF);
- navigation: the breadcrumb (label and target), the ordered child list and planned slugs of a topic page, and, for
  the old code, each course's topic list from /api/browse/<course>;
- rendering: the passages (heading, anchor, text), the rendered HTML with every page link reduced to its target slug,
  the resolved link targets, backlinks and media;
- reviews and history: the review status as /api/page serves it, the sitemap date and the git revision count;
- search: for every known-item query (tools/search/eval/known_items.tsv) and tuning query (tools/search/queries.tsv),
  the ranked uids of the lexical (BM25F) and the full (hybrid when available) results, top 20;
- the sitemap URLs, the search grouping of every landing page's title query, and the /api/browse/site answer.

Needs only the checkout's own Python packages. Writes nothing inside the checkout.
"""
import argparse
import hashlib
import importlib
import json
import os
import re
import sys
from pathlib import Path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--no-search', action='store_true')
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    os.chdir(root)
    sys.path.insert(0, str(root))
    # Set empty rather than removed: app/__init__.py loads a .env, which never overrides a variable that is set.
    for k in ('APPSETTING_SQL_CONNECTION_STRING', 'APPSETTING_STORAGE_SAS_URL', 'BLOB_SAS_URL', 'STORE_SAS_URL',
              'STORE_ACCOUNT_URL', 'STORE_DIR', 'WEBSITE_SITE_NAME'):
        os.environ[k] = ''
    os.environ['HOME_STATS_WAREHOUSE'] = '0'
    os.environ['WAREHOUSE_AUTOLOAD'] = '0'
    os.environ['STORE'] = 'off'
    from app import app  # noqa: F401  (builds the site)
    routes = importlib.import_module('app.routes')
    site = importlib.import_module('app.site').site()
    lock = json.loads((root / 'app/content/pages.lock.json').read_text(encoding='utf-8'))['pages']
    review_status = importlib.import_module('app.review_status')
    W = site.wiki
    uid = {s: lock[s]['uid'] for s in W.articles}
    url_slug = {a['url']: s for s, a in W.articles.items()}
    for old, new in routes.SLUG_ALIASES.items():
        if new in W.articles:
            for sec in ('wiki', 'library', 'research'):
                url_slug.setdefault(f'/{sec}/{old}', new)

    def target(href):
        """A page link's target slug ('page:<slug>'), else the href as written."""
        path = href.split('#', 1)[0]
        if path in url_slug:
            return 'page:' + url_slug[path] + ('#' + href.split('#', 1)[1] if '#' in href else '')
        m = re.fullmatch(r'/(?:wiki|library|research)/([a-z0-9-]+)', path)
        if m and m.group(1) in W.articles:
            return 'page:' + m.group(1) + ('#' + href.split('#', 1)[1] if '#' in href else '')
        return href

    def norm_html(html):
        return re.sub(r'href="([^"]*)"', lambda m: f'href="{target(m.group(1))}"', str(html))

    guide = site.guide
    with app.test_request_context('/'):
        pages = {}
        for s, a in sorted(W.articles.items()):
            raw = (root / f"app/content/{a['section']}/{s}.md").read_bytes()
            html = norm_html(a['html'])
            entry = {
                'slug': s, 'uid': uid[s], 'section': a['section'], 'type': a['type'], 'title': a['title'],
                'summary': a['summary'], 'tags': a['tags'], 'url': a['url'],
                'source_sha256': hashlib.sha256(raw).hexdigest(),
                'review_sha256': getattr(review_status, 'review_sha256', lambda b: None)(raw),
                'trail': [[label, target(href)] for label, href in routes._trail(a)],
                'html_sha256': hashlib.sha256(html.encode('utf-8')).hexdigest(),
                'html': html,
                'links': sorted(target(h) for h in re.findall(r'class="wikilink" href="([^"]*)"', str(a['html']))),
                'backlinks': [b['slug'] for b in a['backlinks']],
                'assets': list(a['assets']),
                'passages': [[p['heading'], p['anchor'], hashlib.sha256(p['text'].encode('utf-8')).hexdigest()]
                             for p in a['passages']],
                'review': routes.review_of(s),
                'date': (site.dates or {}).get(f"app/content/{a['section']}/{s}.md"),
            }
            if a['type'] == 'topic':
                members, planned = guide._members(a)
                entry['children'] = [m['slug'] for m in members]
                entry['planned'] = planned
            entry['parent'] = (guide.parent(a) or {}).get('slug')
            pages[uid[s]] = entry
        courses = {}
        for c in getattr(routes, 'COURSES', []):
            b = guide.browse(c['slug'])
            courses[c['slug']] = [t['slug'] for t in b['topics']]
        browse_site = guide.browse('site')
        crawlers = importlib.import_module('app.crawlers')
        sitemap = [u for u, _ in crawlers.sitemap_entries(site)]
    out = {'root': str(root), 'generation': site.generation, 'pages': pages, 'courses': courses,
           'browse_site': browse_site, 'sitemap': sitemap, 'aliases': routes.SLUG_ALIASES,
           'moved_to_course': getattr(routes, 'MOVED_TO_COURSE', {}), 'hybrid': bool(site.searcher.hybrid)}
    if not args.no_search:
        searches = {}
        queries = []
        for line in (root / 'tools/search/eval/known_items.tsv').read_text(encoding='utf-8').splitlines():
            if line.startswith('#') or line.startswith('qid\t') or not line.strip():
                continue
            f = line.split('\t')
            queries.append(('known:' + f[0], f[5], f[4]))
        for line in (root / 'tools/search/queries.tsv').read_text(encoding='utf-8').splitlines():
            if line.startswith('#') or not line.strip():
                continue
            f = line.split('\t')
            queries.append(('tune:' + f[0], f[0], f[1]))
        resolve = lambda s: uid.get(routes.SLUG_ALIASES.get(s, s))  # noqa: E731
        for key, q, want in queries:
            lex = site.searcher.lexical(q, limit=20, correct=True)
            full = site.searcher.search(q, limit=20)
            searches[key] = {'query': q, 'target': resolve(want),
                             'lexical': [uid[h['slug']] for h in lex['hits']],
                             'full': [uid[h['slug']] for h in full['hits']], 'ranking': full.get('ranking')}
        grouping = {}
        for a in W.all():
            if a['type'] != 'topic':
                continue
            r = site.searcher.lexical(a['title'], limit=20, correct=False)
            groups = site.search_index.group(r)
            grouping[uid[a['slug']]] = [[uid[g['hit']['slug']], [uid[c['hit']['slug']] for c in g['in']]]
                                        for g in groups]
        out['search'] = searches
        out['grouping'] = grouping
    Path(args.out).write_text(json.dumps(out, indent=1, sort_keys=True, ensure_ascii=False, default=str),
                              encoding='utf-8')
    print(f'snapshot: {len(pages)} pages, generation {site.generation[:12]}, to {args.out}')


if __name__ == '__main__':
    main()
