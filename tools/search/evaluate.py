"""Evaluate and tune the site search.

Original mode (no options, or --tune only), unchanged: known-item queries in
queries.tsv, MRR and success at 1 and 3 on the first half (tuning) and the
second half (held out). With --tune, grid-searches the BM25F field weights and
k1 on the tuning half only.

    python tools/search/evaluate.py [--tune]

Evaluation framework (tools/search/eval/, see its README): any of the options
below switches to it. Rankers are named configurations registered in
tools/search/eval/rankers.py ("baseline" is the live search).

    python tools/search/evaluate.py --set known --misses          # new known-item set, with every miss
    python tools/search/evaluate.py --set known,legacy,topical    # all sets (topical needs qrels.tsv)
    python tools/search/evaluate.py --ranker NAME                 # a registered variant
    python tools/search/evaluate.py --compare baseline NAME       # paired bootstrap, NAME minus baseline
    python tools/search/evaluate.py --agreement                   # weighted kappa between judges in qrels.tsv
    python tools/search/evaluate.py --set known --by type         # also break down by section, stratum or type

Known items: MRR, S@1, S@3, S@10. Topical: nDCG@10, R@20 (grade >= 2), J@10
(judged share of the top 10). Every mean has a 95% bootstrap interval over
queries (--resamples, default 10,000; --seed), per split (tune, held, all).

Run from the repository root with the project's virtual environment.
"""
import itertools
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

NEW_OPTIONS = ('--set', '--ranker', '--compare', '--misses', '--resamples', '--seed', '--judge',
               '--agreement', '--list-rankers', '--runs', '--by')


def original_main():
    import app.search as S
    from app.routes import wiki

    rows = [l.split("\t") for l in (ROOT / "tools/search/queries.tsv").read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")]
    half = len(rows) // 2
    dev, held = rows[:half], rows[half:]
    index = S.SearchIndex(wiki.all())
    missing = [t for _, t in rows if t not in {d["slug"] for d in index.docs}]
    assert not missing, missing

    def measure(qs):
        rr, s1, s3, fails = [], 0, 0, []
        for q, target in qs:
            slugs = [h["slug"] for h in index.search(q, limit=50)["hits"]]
            r = slugs.index(target) + 1 if target in slugs else None
            rr.append(1 / r if r else 0); s1 += r == 1; s3 += bool(r and r <= 3)
            if r != 1: fails.append((q, target, r, slugs[:2]))
        n = len(qs)
        return sum(rr) / n, s1 / n, s3 / n, fails

    def report(label):
        for name, qs in (("tuning", dev), ("held out", held)):
            mrr, s1, s3, _ = measure(qs)
            print(f"{label:10s} {name:9s} MRR {mrr:.3f}  S@1 {s1:.2f}  S@3 {s3:.2f}  (n={len(qs)})")

    report("current")
    if "--tune" in sys.argv:
        best = None
        for wt, ws, wh, k1, bb in itertools.product((2, 4, 8, 12, 16), (1, 2, 4), (1, 2, 4), (0.9, 1.2, 2.0), (0.5, 0.75, 0.9)):
            S.WEIGHTS.update(title=wt, summary=ws, headings=wh, body=1.0); S.K1 = k1; S.B["body"] = bb
            mrr = measure(dev)[0]
            if best is None or mrr > best[0] + 1e-9:
                best = (mrr, wt, ws, wh, k1, bb)
        mrr, wt, ws, wh, k1, bb = best
        S.WEIGHTS.update(title=wt, summary=ws, headings=wh, body=1.0); S.K1 = k1; S.B["body"] = bb
        print(f"best on tuning half: title {wt}, summary {ws}, headings {wh}, k1 {k1}, body b {bb}")
        report("tuned")
    for q, t, r, top in measure(rows)[3]:
        print(f"  miss: {q!r} -> want {t} at rank {r}; got {top}")


# ---- evaluation framework -------------------------------------------------
KNOWN_METRICS = ('MRR', 'S@1', 'S@3', 'S@10')
TOPICAL_METRICS = ('nDCG@10', 'R@20', 'J@10')
SPLITS = ('tune', 'held', 'all')


def run_set(name, search, judged):
    """Per-query results for one query set under one ranker."""
    from metrics import known_item, topical, known_set, legacy_set, topical_set
    out = []
    if name in ('known', 'legacy'):
        for q in (known_set() if name == 'known' else legacy_set()):
            slugs = search(q['query'], 100)
            m = known_item(slugs, q['slug'])
            m['MRR'] = m.pop('RR')
            out.append({**q, **m, 'top': slugs[:3]})
    else:
        for q in topical_set():
            if q['qid'] not in judged:
                continue
            slugs = search(q['query'], 100)
            out.append({**q, **topical(slugs, judged[q['qid']]), 'top': slugs[:3]})
    return out


def by_split(rows, split):
    return rows if split == 'all' else [r for r in rows if r['split'] == split]


def main(argv):
    import argparse
    sys.path.insert(0, str(ROOT / 'tools/search/eval'))
    import metrics as M
    import rankers as R
    sys.stdout.reconfigure(encoding='utf-8')

    p = argparse.ArgumentParser(description='Search evaluation framework (tools/search/eval/).')
    p.add_argument('--set', default=None, help='comma list of known, legacy, topical (default: known,legacy and topical if judged)')
    p.add_argument('--ranker', default='baseline')
    p.add_argument('--compare', nargs=2, metavar=('A', 'B'), help='paired bootstrap of B minus A')
    p.add_argument('--misses', action='store_true', help='list known-item misses (rank > 1) with the top 3')
    p.add_argument('--resamples', type=int, default=M.RESAMPLES)
    p.add_argument('--seed', type=int, default=M.SEED)
    p.add_argument('--judge', default=None, help='use one judge from qrels.tsv (default: average of judges)')
    p.add_argument('--agreement', action='store_true', help='agreement between judges in qrels.tsv')
    p.add_argument('--list-rankers', action='store_true')
    p.add_argument('--runs', default=None, help='write per-query results to this TSV file')
    p.add_argument('--by', default=None, help='also break the "all" split down by a column: section, stratum or type')
    a = p.parse_args(argv)

    if a.list_rankers:
        for name, fn in sorted(R.REGISTRY.items()):
            print(f'{name:16s} {fn.doc}')
        return
    if a.agreement:
        return agreement(M)

    judged = M.qrels(a.judge)
    sets = a.set.split(',') if a.set else ['known', 'legacy'] + (['topical'] if judged else [])
    if 'topical' in sets and not judged:
        print('topical: no qrels.tsv yet (judge pool.tsv first); skipped')
        sets.remove('topical')
    names = a.compare or [a.ranker]
    searches = {n: R.build(n) for n in names}
    titles = {pg['slug']: pg['title'] for pg in R.pages()}
    types = {pg['slug']: pg['type'] for pg in R.pages()}
    results = {n: {s: run_set(s, searches[n], judged) for s in sets} for n in names}
    for n in names:
        for s in sets:
            for r in results[n][s]:
                r['type'] = types.get(r.get('slug'), '')

    for s in sets:
        metric_names = TOPICAL_METRICS if s == 'topical' else KNOWN_METRICS
        print(f'\n== {s} ({"paired: " + names[1] + " minus " + names[0] if a.compare else names[0]}), '
              f'95% bootstrap CI, {a.resamples:,} resamples, seed {a.seed}')
        groups = [(split, [by_split(results[n][s], split) for n in names]) for split in SPLITS]
        if a.by:
            for value in sorted({r.get(a.by, '') for r in results[names[0]][s]}):
                groups.append((f'{a.by}={value}', [[r for r in results[n][s] if r.get(a.by, '') == value] for n in names]))
        for split, rows in groups:
            if not rows[0]:
                continue
            idx = M.resample_index(len(rows[0]), a.resamples, a.seed)
            cells = []
            for m in metric_names:
                if a.compare:
                    d, lo, hi, p_le0, n = M.paired([r[m] for r in rows[0]], [r[m] for r in rows[1]], idx)
                    cells.append(f'{m} {d:+.3f} [{lo:+.3f}, {hi:+.3f}] P(<=0)={p_le0:.3f}')
                else:
                    mean, lo, hi, n = M.ci([r[m] for r in rows[0]], idx)
                    cells.append(f'{m} {mean:.3f} [{lo:.3f}, {hi:.3f}]')
            print(f'  {split:4s} n={len(rows[0]):3d}  ' + '  '.join(cells))
        if a.compare and s != 'topical':
            changed = [(x, y) for x, y in zip(results[names[0]][s], results[names[1]][s]) if x['rank'] != y['rank']]
            print(f'  rank changed on {len(changed)} queries')
            for x, y in changed:
                print(f'    {x["qid"]} {x["query"]!r}: {x["rank"]} -> {y["rank"]}')

    if a.misses:
        for s in [x for x in sets if x != 'topical']:
            rows = results[names[-1]][s]
            miss = [r for r in rows if r['rank'] != 1]
            print(f'\n== {s} misses under {names[-1]}: {len(miss)} of {len(rows)}')
            for r in miss:
                print(f'  {r["qid"]} [{r["split"]}] {r["query"]!r} -> want {r["slug"]} at rank {r["rank"]}')
                for i, slug in enumerate(r['top'], 1):
                    print(f'      {i}. {slug}  ({titles.get(slug, "?")})')

    if a.runs:
        with open(a.runs, 'w', encoding='utf-8', newline='\n') as f:
            f.write('ranker\tset\tqid\tsplit\ttarget\trank\ttop3\tquery\n')
            for n in names:
                for s in sets:
                    for r in results[n][s]:
                        f.write('\t'.join([n, s, r['qid'], r['split'], r.get('slug', ''), str(r.get('rank', '')),
                                           ','.join(r['top']), r['query']]) + '\n')


def agreement(M):
    from collections import defaultdict
    path = M.HERE / 'qrels.tsv'
    if not path.exists():
        print('no qrels.tsv'); return
    grades = defaultdict(dict)
    for r in M.read_tsv(path):
        grades[(r['qid'], r['slug'])][r['judge']] = int(round(float(r['grade'])))
    judges = sorted({j for d in grades.values() for j in d})
    for j1, j2 in itertools.combinations(judges, 2):
        pairs = [(d[j1], d[j2]) for d in grades.values() if j1 in d and j2 in d]
        exact = sum(x == y for x, y in pairs) / len(pairs) if pairs else float('nan')
        print(f'{j1} vs {j2}: {len(pairs)} pairs, exact {exact:.2f}, quadratic-weighted kappa {M.weighted_kappa(pairs):.2f}')


if __name__ == '__main__':
    if any(arg.split('=')[0] in NEW_OPTIONS for arg in sys.argv[1:]):
        main(sys.argv[1:])
    else:
        original_main()
