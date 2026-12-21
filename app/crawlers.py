"""For crawlers and agents: /robots.txt, /sitemap.xml and /llms.txt.

Crawlers, AI crawlers included, are welcome to the content. robots.txt keeps them out only of what is an
infinite or bulky space: search results (any query is a URL), the JSON API, the search index export, the
full BibLaTeX file and the bibliography's filtered and paged listings. Bibliography work pages stay
crawlable; unverified ones carry their own noindex meta (app/bibliography.py, work_is_indexable).

The sitemap lists every public page with <lastmod> from app/lastmod.py (git dates computed at deploy);
a page without a known date has no <lastmod>.
"""
from xml.sax.saxutils import escape

from flask import Response

from app import app
from app import assistant
from app import bibliography as bib
from app import lastmod
from app.routes import SITE
from app.site import site

# The bulk download (tools/storage/export_dump.py), once it is published; None until then.
BULK_DOWNLOAD_URL = 'https://omnipediastorage0.blob.core.windows.net/datasets/omnipedia/latest/README.md'
LICENSE_URL = 'https://creativecommons.org/licenses/by/4.0/'

# Paths no crawler needs (prefix matches, as robots.txt reads them).
DISALLOW = (
    '/search',             # HTML search results: every query is a URL
    '/search-index.json',  # the browser's copy of the search index
    '/api/',               # JSON API, for assistants that call it directly
    '/mcp',                # MCP server, for assistants (POST only)
    '/bibliography.bib',   # every work as one BibLaTeX file
    # The bibliography filtered, sorted and paged (each work has its own page). '/bibliography?*' is the rule for
    # parsers that read wildcards (Google, Bing; RFC 9309 leaves them out). Written '/bibliography?' it is read by
    # Python's urllib.robotparser, which drops an empty query, as '/bibliography': every work page blocked. The
    # literal prefixes, one per parameter the listing takes, cover parsers that match without wildcards.
    '/bibliography?*',
    *(f'/bibliography?{p}=' for p in ('q', 'type', 'year', 'sort', 'page')),
    '/bibliography/*.bib$',  # one work as BibLaTeX: the same record as its page
)

SITEMAP_LIMIT = 50000  # URLs per sitemap file (sitemaps.org); the site has far fewer


def sitemap_entries(gen=None):
    """[(absolute URL, lastmod or None)] for every public page of a generation (by default the request's)."""
    gen = gen or site()
    dates = gen.dates or {}

    def _date(*paths):
        found = [dates[p] for p in paths if p in dates]
        return max(found) if found else None

    t = 'app/templates/'
    pages = [('/', _date(t + 'index.html')),
             ('/library', _date(t + 'library/index.html')),
             ('/bibliography', _date(t + 'bibliography/index.html')),
             ('/stats', _date(t + 'stats.html')),
             ('/privacy', _date(t + 'privacy.html')),
             ('/contact', _date(t + 'contact.html'))]
    articles = sorted(gen.wiki.articles.values(), key=lambda a: a['url'])
    pages += [(a['url'], _date(lastmod.source_path(a))) for a in articles]
    if gen.bibliography is not None:
        # A work page is made from the References sections of the pages citing it.
        pages += [(f"/bibliography/{w['id']}",
                   _date(*(lastmod.source_path(gen.wiki.get(s)) for s in w['citing_pages'] if gen.wiki.get(s))))
                  for w in sorted(gen.bibliography.works.values(), key=lambda w: w['id'])
                  if bib.work_is_indexable(w)]
    return [(SITE + path, date) for path, date in pages]


def sitemap_xml(entries):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, date in entries:
        lines.append(f'<url><loc>{escape(url)}</loc>' + (f'<lastmod>{date}</lastmod>' if date else '') + '</url>')
    lines.append('</urlset>')
    return '\n'.join(lines) + '\n'


def _sitemap_bytes(s):
    """The sitemap of one generation (memoized on its Site)."""
    out = sitemap_xml(sitemap_entries(s)[:SITEMAP_LIMIT]).encode('utf-8')
    assert len(out) < 50 * 1024 * 1024, 'sitemap over 50 MB: split it with a sitemap index'
    return out


if site() is not None:   # built at startup, as before, so a problem shows at once (none while unavailable)
    site().memo('sitemap', _sitemap_bytes)


def _bulk_line():
    if BULK_DOWNLOAD_URL:
        return f'Bulk download (every page as JSON Lines, the bibliography as BibLaTeX and CSL-JSON): {BULK_DOWNLOAD_URL}'
    return 'A bulk download of every page is planned; it is not published yet.'


ROBOTS = '\n'.join([
    '# omnipedia.tech: crawlers and AI agents are welcome to the content.',
    f"# Text is licensed CC BY 4.0 ({LICENSE_URL}) unless noted; credit omnipedia.tech. Quotations remain their authors'.",
    f'# Site guide for language models: {SITE}/llms.txt',
    f'# JSON API (search, read pages section by section, bibliography): {SITE}/openapi.json',
    f'# MCP server (the same as tools, Streamable HTTP): {SITE}/mcp',
    '# ' + _bulk_line(),
    '# The paths below are search results, API calls and bulk files, not pages.',
    '',
    'User-agent: *',
    *(f'Disallow: {p}' for p in DISALLOW),
    'Allow: /',
    '',
    f'Sitemap: {SITE}/sitemap.xml',
    '',
])


def _count(s, kind=None):
    return sum(1 for a in s.wiki.articles.values() if kind is None or a['type'] == kind)


def _llms(s):
    """llms.txt for one generation (its page counts), memoized on its Site."""
    return '\n'.join([
        '# omnipedia.tech',
        '',
        '> A personal research site: one library of collections on mathematics, statistics, computing and AI '
        '(listed below), among them reading notes on machine learning research, mostly papers from Anthropic; and a '
        'bibliography of every work the pages cite.',
        '',
        'Some content is AI-generated. Each page\'s review status is tracked; coverage is on the statistics page. '
        'Every page lists its references; bibliography records say whether each work was verified against an '
        'open index.',
        '',
        f"License: text is [CC BY 4.0]({LICENSE_URL}) unless noted; credit omnipedia.tech and link the page. "
        "Quotations and figures from cited works remain their authors'; bibliography metadata is factual.",
        '',
        '## Content',
        '',
        f'- [Library]({SITE}/library): {_count(s)} pages in collections, each collection a page listing its '
        'articles, directly or in units, in reading order; every page is at `/library/<slug>`',
        f'- [Bibliography]({SITE}/bibliography): every cited work, with the pages citing it',
        f'- [Statistics]({SITE}/stats): counts, review coverage and search evaluation',
        f'- [Sitemap]({SITE}/sitemap.xml): every page with its last-modified date',
        '',
        '## Collections',
        '',
        *(f"- [{a['title']}]({SITE}{a['url']}): {a['summary']}" for a in assistant.collections(s.wiki) if a['listed']),
        '',
        '## API',
        '',
        f'- [OpenAPI description]({SITE}/openapi.json): the JSON API for tool use',
        f'- [Search]({SITE}/api/search?q=pagerank): `/api/search?q=&limit=` returns ranked pages with their best '
        'passages',
        f'- [Read a page]({SITE}/api/page/pagerank?outline=1): `/api/page/<slug>?outline=1` gives its sections, '
        '`?section=<index>` one section, `?offset=&max_chars=` the page section by section; the slug is the last part '
        'of its URL',
        f'- [Browse]({SITE}/api/browse/site): `/api/browse/<slug>` gives the collections (`site`), a collection\'s '
        "or unit's pages in reading order, or an article's links",
        f'- [Bibliography]({SITE}/api/bibliography): `/api/bibliography` lists works; `/api/work/<id>` gives one with '
        'CSL-JSON and BibLaTeX',
        f'- MCP server: `{SITE}/mcp` (Streamable HTTP, no authentication) offers the same as tools: search, fetch, '
        'browse, page_outline, read_section, find_works, read_work',
        '',
        '## Bulk download',
        '',
        '- ' + _bulk_line(),
        '',
        '## Optional',
        '',
        f'- [Privacy]({SITE}/privacy): what the API and the site record',
        f'- [Contact]({SITE}/contact)',
        '',
    ])


if site() is not None:
    site().memo('llms', _llms)


def _text(body):
    resp = Response(body, mimetype='text/plain')
    resp.headers['Content-Type'] = 'text/plain; charset=utf-8'
    return resp


@app.route('/robots.txt')
def robots_txt():
    return _text(ROBOTS)


@app.route('/llms.txt')
def llms_txt():
    return _text(site().memo('llms', _llms))


@app.route('/sitemap.xml')
def sitemap():
    return Response(site().memo('sitemap', _sitemap_bytes), mimetype='application/xml')
