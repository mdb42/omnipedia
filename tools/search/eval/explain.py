"""Explain a ranking: per-term BM25F contributions, by field, for chosen pages.

    python tools/search/eval/explain.py "query" [slug ...]

Prints the query's index terms (after parsing, stop words and stemming), any
spelling correction, the top 5 results, and for each listed slug (default: the
top 3) its score split into terms and fields plus the title bonus. Used for
the failure analysis (failure-analysis.md).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rankers  # noqa: E402
import app.search as S  # noqa: E402


def explain(index, query, slugs=()):
    r = index.search(query, limit=10)
    print(f'query {query!r}  terms {r["terms"]}  corrected_from {r["corrected_from"]!r}  total {r["total"]}')
    terms = r['terms']
    for t in terms:
        print(f'  {t:14s} df {index.df.get(t, 0):4d}  idf {index.idf(t):.2f}')
    print('top:', ', '.join(f'{h["slug"]} ({h["score"]})' for h in r['hits'][:5]))
    by_slug = {d['slug']: i for i, d in enumerate(index.docs)}
    for slug in slugs or [h['slug'] for h in r['hits'][:3]]:
        doc = by_slug[slug]
        rank = next((i + 1 for i, h in enumerate(index.search(query, limit=200)['hits']) if h['slug'] == slug), None)
        total = index._bm25f(terms, doc) + index.title_bonus(terms, doc)
        print(f'\n  {slug} (rank {rank}, score {total:.3f}, title bonus {index.title_bonus(terms, doc):.3f})')
        for t in terms:
            fp = index.postings.get(t, {}).get(doc)
            if not fp:
                print(f'    {t:14s} -')
                continue
            part = index._bm25f([t], doc)
            fields = ' '.join(f'{f}:{len(p)}' for f, p in fp.items())
            print(f'    {t:14s} {part:.3f}  ({fields})')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    idx = rankers.build('baseline').index
    explain(idx, sys.argv[1], sys.argv[2:])
