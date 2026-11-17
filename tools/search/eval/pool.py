"""Pool the top results of one or more rankers for the topical queries, for judging.

    python tools/search/eval/pool.py                       # baseline, depth 20
    python tools/search/eval/pool.py --ranker baseline --ranker NAME
    python tools/search/eval/pool.py --unjudged            # pooled pairs not yet in qrels.tsv

pool.tsv has one row per (query, page) found in any ranker's top DEPTH, with
the ranks each ranker gave it (ranks=baseline:3,variant:1). Running again with
a new ranker adds its pages and its ranks; existing rows and their order are
kept, so judgments already made stay valid. Re-pooling a ranker replaces its ranks: a row it no
longer retrieves keeps no rank from it (its judgment still counts), and titles are refreshed. Judge with judging-guide.md and
record grades in qrels.tsv (qid, slug, grade, judge).

Pooling bias: a page that no pooled ranker retrieved is unjudged and counts as
not relevant, which favors the pooled rankers over any later variant. Pool a
variant before comparing it on nDCG, and check J@10 in evaluate.py.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import metrics as M  # noqa: E402
import rankers as R  # noqa: E402

COLUMNS = ['qid', 'query', 'slug', 'title', 'section', 'type', 'ranks']


def load(path):
    if not path.exists():
        return []
    return M.read_tsv(path)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser()
    p.add_argument('--ranker', action='append', default=None)
    p.add_argument('--depth', type=int, default=20)
    p.add_argument('--out', default=str(HERE / 'pool.tsv'))
    p.add_argument('--unjudged', action='store_true')
    a = p.parse_args()
    out = Path(a.out)
    rows = load(out)

    if a.unjudged:
        judged = M.qrels()
        todo = [r for r in rows if r['slug'] not in judged.get(r['qid'], {})]
        for r in todo:
            print(f"{r['qid']}\t{r['slug']}\t{r['title']}")
        print(f'{len(todo)} of {len(rows)} pooled pairs unjudged', file=sys.stderr)
        return

    names = a.ranker or ['baseline']
    pages = {pg['slug']: pg for pg in R.pages()}
    queries = M.topical_set()
    index = {(r['qid'], r['slug']): r for r in rows}
    for r in rows:  # a re-pooled ranker's old ranks go: a page it no longer retrieves keeps its row, not a rank
        if r['slug'] in pages:
            r['title'] = pages[r['slug']]['title']
        kept = [x for x in r['ranks'].split(',') if x and x.split(':')[0] not in names]
        r['ranks'] = ','.join(kept)
    for name in names:
        search = R.build(name)
        for q in queries:
            for rank, slug in enumerate(search(q['query'], a.depth)[:a.depth], 1):
                r = index.get((q['qid'], slug))
                if r is None:
                    pg = pages[slug]
                    r = {'qid': q['qid'], 'query': q['query'], 'slug': slug, 'title': pg['title'],
                         'section': pg['section'], 'type': pg['type'], 'ranks': ''}
                    rows.append(r)
                    index[(q['qid'], slug)] = r
                ranks = dict(x.split(':') for x in r['ranks'].split(',') if x)
                ranks[name] = str(rank)
                r['ranks'] = ','.join(f'{k}:{v}' for k, v in ranks.items())
    order = {q['qid']: i for i, q in enumerate(queries)}
    rows.sort(key=lambda r: order.get(r['qid'], len(order)))  # stable: keeps each query's existing order
    head = ['# Pooled results for topical.tsv (pool.py). Judge each row with judging-guide.md; '
            'grades go in qrels.tsv, not here.', '\t'.join(COLUMNS)]
    out.write_text('\n'.join(head + ['\t'.join(r[c] for c in COLUMNS) for r in rows]) + '\n',
                   encoding='utf-8', newline='\n')
    print(f'{len(rows)} pooled pairs for {len({r["qid"] for r in rows})} queries -> {out}')


if __name__ == '__main__':
    main()
