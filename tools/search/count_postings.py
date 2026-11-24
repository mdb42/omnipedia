"""Count the containers of the search index's positional postings (for how-this-search-works).

Builds app.search.SearchIndex from the site's pages, importing app/ modules through a stub
package as tools/search/dense_build.py does, and prints, for the content terms and for the
stop-word positions kept for phrases:

  - the containers of the current layout, term -> field -> page -> packed bytes;
  - the containers the old layout, term -> page -> field -> list of ints, would need for the
    same positions: a page dictionary per term, a field dictionary per (term, page), a list per
    (term, field, page), and one int per position.

Run: .venv/Scripts/python.exe tools/search/count_postings.py
"""
import importlib
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
if 'app' not in sys.modules:
    _package = types.ModuleType('app')
    _package.__path__ = [str(ROOT / 'app')]
    sys.modules['app'] = _package
wiki = importlib.import_module('app.wiki')
search = importlib.import_module('app.search')


def tally(index):
    term_page, triples, positions, term_field = set(), 0, 0, 0
    for term, by_field in index.items():
        term_field += len(by_field)
        for by_doc in by_field.values():
            for doc, packed in by_doc.items():
                term_page.add((term, doc))
                triples += 1
                positions += search.count(packed)
    return {
        'terms': len(index),
        'packed: dictionaries': len(index) + term_field,
        'packed: bytes objects': triples,
        'old: dictionaries': len(index) + len(term_page),
        'old: lists': triples,
        'old: ints': positions,
    }


def main():
    idx = search.SearchIndex(wiki.Wiki().all())
    print('pages', idx.N)
    for name in ('postings', 'stop_positions'):
        print(name)
        for k, v in tally(getattr(idx, name)).items():
            print(f'  {k}: {v:,}')


if __name__ == '__main__':
    main()
