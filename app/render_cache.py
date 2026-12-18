"""Caches of rendered pages and the search index, built at deploy, so that startup need not redo them.

Rendering the site's pages (app/wiki.py) and indexing them (app/search.py) are most of its startup time,
and each gunicorn worker repeats them. The deploy job (.github/workflows/main_omniverse.yml) runs

    python -c "from app.render_cache import build; build()"

on the commit it deploys, which renders every page and builds the index fresh and writes CACHE_PATH and
SEARCH_CACHE_PATH (both gitignored, never committed). The search cache is used when its key, a hash of
the indexing code and of every page field the index reads, matches; see load_search.
At startup `Wiki` takes a page from the cache only when its entry matches exactly:

  - the cache's renderer version equals `renderer_version()`: a hash of the code that renders (app/wiki.py,
    app/static_media.py, this file), the blob manifest, and the installed markdown package's version, so any
    change to them invalidates the whole cache;
  - the page's key equals `page_key()`: a hash of everything the page's HTML is made from (its slug, section,
    title and Markdown body as the site reads them, and the url and title of each page it links to, which
    become its link text);
  - every figure or demo the page uses would get the same URL now (blob or /static; see app/static_media.py).

Anything else (a missing, corrupt or stale cache, or one page's mismatch) renders as before; the cache can
make startup faster but never changes what is served.

The cache also records the SHA-256 of each file under app/static/wiki/ with its size and modification
time, so startup need not hash 43 MB per worker to choose blob or /static URLs. A file whose size or
modification time (within 2 s, the resolution of a zip archive) differs is hashed as before.
"""
import gzip
import hashlib
import json
import os
import pickle
import sys
import time
from pathlib import Path

from .static_media import MANIFEST, STATIC_DIR, file_sha256, media

APP_DIR = Path(__file__).parent
CACHE_PATH = APP_DIR / 'content' / '.render-cache.json.gz'
SEARCH_CACHE_PATH = APP_DIR / 'content' / '.search-cache.pickle.gz'
FORMAT = 1
DEFAULT = object()  # Wiki(cache=DEFAULT): CACHE_PATH for the site's own content, no cache otherwise
MTIME_SLACK = 2.0


def _normalized(path):
    try:
        return Path(path).read_bytes().replace(b'\r\n', b'\n')
    except OSError:
        return b''


def renderer_version():
    """A hash of everything rendering depends on besides the pages themselves."""
    import markdown
    h = hashlib.sha256(f'format={FORMAT};markdown={markdown.__version__};'.encode())
    for path in (APP_DIR / 'wiki.py', APP_DIR / 'static_media.py', APP_DIR / 'render_cache.py', MANIFEST):
        h.update(path.name.encode() + b'\0' + _normalized(path) + b'\0')
    return h.hexdigest()


def page_key(article, articles):
    """A hash of everything a page's rendered HTML and passages are made from, and its place in the tree (`parent`:
    the HTML does not depend on it, but a cached page is never served from another tree; tree migration)."""
    table = [[s, articles[s]['url'], articles[s]['title']] if s in articles else [s]
             for s in sorted(article['links'])]
    blob = json.dumps([article['slug'], article['section'], article['title'], article['body'], table,
                       article.get('parent')], ensure_ascii=False)
    return hashlib.sha256(blob.encode('utf-8')).hexdigest()


def load(path):
    """The cached pages {slug: entry} if the cache at `path` is readable and of this renderer version, else {}.
    Also hands the recorded static file hashes to `media`."""
    if path is None:
        return {}
    try:
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            data = json.load(f)
        if data.get('format') != FORMAT or data.get('version') != renderer_version():
            print(f'render cache: {path} is for another renderer version; rendering every page', file=sys.stderr)
            return {}
        media.add_known_hashes(_known_hashes(data.get('media', {})))
        pages = data.get('pages', {})
        return pages if isinstance(pages, dict) else {}
    except FileNotFoundError:
        return {}
    except Exception as e:  # corrupt or unreadable: render as without a cache
        print(f'render cache: cannot read {path} ({type(e).__name__}: {e}); rendering every page', file=sys.stderr)
        return {}


def _known_hashes(record):
    """{path: sha256} for the recorded files whose size and modification time still match."""
    known = {}
    for path, (size, mtime, sha) in record.items():
        try:
            st = (STATIC_DIR / path).stat()
        except OSError:
            continue
        if st.st_size == size and abs(st.st_mtime - mtime) <= MTIME_SLACK:
            known[path] = sha
    return known


def lookup(pages, slug, key):
    """The cached entry for a page if it matches `key` and its media URLs, else None."""
    e = pages.get(slug)
    try:
        if not e or e['key'] != key:
            return None
        if any(media.url(src) != e['media'].get(src) for src in e['assets']):
            return None
        if not isinstance(e['html'], str) or not isinstance(e['passages'], list):
            return None
        return e
    except (KeyError, TypeError, AttributeError):
        return None


def entry(article, articles):
    return {'key': page_key(article, articles), 'html': str(article['html']), 'assets': article['assets'],
            'media': {src: media.url(src) for src in article['assets']}, 'passages': article['passages']}


def media_record():
    """{path below app/static: [size, mtime, sha256]} for every file under app/static/wiki/."""
    out = {}
    for p in sorted((STATIC_DIR / 'wiki').rglob('*')):
        if p.is_file():
            st = p.stat()
            out[p.relative_to(STATIC_DIR).as_posix()] = [st.st_size, st.st_mtime, file_sha256(p)]
    return out


# ---- the search index (app/search.py) -------------------------------------------------------------------
# Built from the pages' Markdown, not their HTML, so it has its own key: the code that builds it and every
# page field it reads. The file is a pickle written by `build` below in the deploy job, from the same commit.

SEARCH_FIELDS = ('slug', 'title', 'summary', 'tags', 'section', 'url', 'type', 'body')


def search_key(articles):
    h = hashlib.sha256(f'format={FORMAT};'.encode())
    for name in ('search.py', 'porter.py', 'query.py', 'wiki.py', 'render_cache.py'):
        h.update(name.encode() + b'\0' + _normalized(APP_DIR / name) + b'\0')
    # A page at a time: one JSON string of every page was a passing 100 MB at startup.
    for a in articles:
        h.update(json.dumps([a.get(f) for f in SEARCH_FIELDS], ensure_ascii=False).encode('utf-8'))
    return h.hexdigest()


def load_search(path, articles):
    """The cached search index state if the file at `path` was built from these articles by this code, else None."""
    try:
        with gzip.open(path, 'rb') as f:
            data = pickle.load(f)
        if data.get('key') == search_key(articles) and len(data['state']['docs']) == len(articles):
            return data['state']
        print(f'search cache: {path} is for other pages or code; building the index', file=sys.stderr)
    except FileNotFoundError:
        pass
    except Exception as e:
        print(f'search cache: cannot read {path} ({type(e).__name__}: {e}); building the index', file=sys.stderr)
    return None


def _write(path, write):
    path = Path(path)
    tmp = path.with_name(path.name + '.tmp')
    write(tmp)
    os.replace(tmp, path)
    return path.stat().st_size // 1024


def write_pages(wiki, path=CACHE_PATH):
    """Write the render cache for a freshly rendered Wiki (one built with cache=None)."""
    data = {'format': FORMAT, 'version': renderer_version(), 'media': media_record(),
            'pages': {slug: entry(a, wiki.articles) for slug, a in wiki.articles.items()}}

    # ASCII JSON: load() reads the file as one string, and a single character outside the Basic Multilingual
    # Plane (an emoji on one page) made that string 4 bytes a character, a passing 280 MB at startup.
    def write(tmp):
        with gzip.open(tmp, 'wt', encoding='utf-8', compresslevel=6) as f:
            json.dump(data, f, ensure_ascii=True, separators=(',', ':'))
    return _write(path, write)


def write_search(articles, index, path=SEARCH_CACHE_PATH):
    """Write the search cache for an index freshly built from `articles`."""
    index.export_gz()  # the instant-search export, cached with the index
    state = {'key': search_key(articles), 'state': index.state()}

    def write(tmp):
        with gzip.open(tmp, 'wb', compresslevel=6) as f:
            pickle.dump(state, f, protocol=pickle.HIGHEST_PROTOCOL)
    return _write(path, write)


def build(path=CACHE_PATH, search_path=SEARCH_CACHE_PATH):
    """Render every page and build the search index fresh, and write both caches."""
    from .search import SearchIndex
    from .wiki import Wiki
    t0 = time.perf_counter()
    wiki = Wiki(cache=None)
    kb = write_pages(wiki, path)
    print(f'render cache: {len(wiki.articles)} pages in {path} ({kb} KB, {time.perf_counter() - t0:.1f} s)')
    t0 = time.perf_counter()
    articles = wiki.all()
    kb = write_search(articles, SearchIndex(articles), search_path)
    print(f'search cache: {len(articles)} pages in {search_path} ({kb} KB, {time.perf_counter() - t0:.1f} s)')
    if path == CACHE_PATH:   # the site's own caches (tests build into other paths)
        from . import bibliography
        t0 = time.perf_counter()
        n = bibliography.write_parse_cache(wiki.articles)
        print(f'bibliography parse cache: {n} entries in {bibliography.PARSE_CACHE} ({time.perf_counter() - t0:.1f} s)')
