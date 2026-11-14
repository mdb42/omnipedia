"""Named ranker configurations for evaluation and pooling.

A ranker is built from the site's pages (app.wiki.Wiki().all()) and returns a
function search(query, limit) -> [slug, ...], best first. Register a variant
with @register('name'); evaluate.py --ranker/--compare and pool.py --ranker
then accept the name.

Variants must not change app/search.py's module globals (WEIGHTS, K1,
TITLE_BONUS, ...) for good, since every ranker in one run shares that module.
Subclass SearchIndex and override what changes (title_bonus, _bm25f, search),
or set and restore globals inside the returned function.

    baseline   the live site search: SearchIndex.search with spelling correction
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

REGISTRY = {}
_pages = None


def register(name, doc=''):
    def deco(fn):
        REGISTRY[name] = fn
        fn.doc = doc or (fn.__doc__ or '').strip().splitlines()[0]
        return fn
    return deco


def pages():
    """The site's pages, loaded once per process."""
    global _pages
    if _pages is None:
        from app.wiki import Wiki
        _pages = Wiki().all()
    return _pages


def build(name):
    if name not in REGISTRY:
        raise SystemExit(f'unknown ranker {name!r}; registered: {", ".join(sorted(REGISTRY))}')
    return REGISTRY[name](pages())


@register('baseline')
def baseline(pages):
    """The live site search (BM25F with title bonus, spelling correction on)."""
    from app.search import SearchIndex
    index = SearchIndex(pages)

    def search(query, limit=100):
        return [h['slug'] for h in index.search(query, limit=limit)['hits']]
    search.index = index
    return search
