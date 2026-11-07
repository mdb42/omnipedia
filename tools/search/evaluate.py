"""Evaluate and tune the site search on known-item queries (queries.tsv).

Each query has one best article. Reports mean reciprocal rank (MRR) and
success at 1 and 3, on the first half of the queries (tuning) and the second
half (held out). With --tune, grid-searches the BM25F field weights and k1 on
the tuning half only.

Run from the repository root with the project's virtual environment:
    python tools/search/evaluate.py [--tune]
"""
import itertools, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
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
