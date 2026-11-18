"""Agreement between the site's relevance judges (tools/search/eval/qrels.tsv), computed exactly.

Runs under either Python (standard library only). Reads qrels.tsv as committed at QRELS_COMMIT through git, so
judgments added later do not move these numbers. Judges: the owner (`mdb`), the full-read model judge
(`claude-sonnet-5-5-full`) and the skim model judge (`claude-sonnet-5-5-skim`), on the 150 calibration pairs
(25 topical queries, 6 pages each); see tools/search/eval/model-judging-2026-11-14.md.

Quadratic-weighted kappa as tools/search/eval/metrics.py computes it (Cohen's chance term from each judge's own
marginals, weights (i - j)^2 / (k - 1)^2 on a 0..3 scale), here in exact fractions.
"""
from __future__ import annotations

import csv
import io
import subprocess
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
QRELS_COMMIT = "817b13a"
OWNER, FULL, SKIM = "mdb", "claude-sonnet-5-5-full", "claude-sonnet-5-5-skim"


def qrels() -> dict:
    """(qid, slug) -> {judge: grade}."""
    txt = subprocess.run(["git", "show", f"{QRELS_COMMIT}:tools/search/eval/qrels.tsv"], cwd=ROOT,
                         capture_output=True, check=True).stdout.decode("utf-8")
    g = defaultdict(dict)
    for r in csv.DictReader(io.StringIO(txt), delimiter="\t"):
        g[(r["qid"], r["slug"])][r["judge"]] = Fraction(r["grade"])
    return g


def pairs(g: dict, a: str, b: str) -> list:
    out = []
    for key in sorted(g):
        d = g[key]
        if a in d and b in d:
            x, y = d[a], d[b]
            assert x.denominator == 1 and y.denominator == 1
            out.append((int(x), int(y)))
    return out


def confusion(ps: list, k: int = 4) -> list:
    m = [[0] * k for _ in range(k)]
    for x, y in ps:
        m[x][y] += 1
    return m


def kappa(ps: list, k: int = 4, weights: str = "quadratic") -> Fraction:
    n = len(ps)
    m = confusion(ps, k)
    row = [sum(m[i]) for i in range(k)]
    col = [sum(m[i][j] for i in range(k)) for j in range(k)]
    if weights == "quadratic":
        w = [[Fraction((i - j) ** 2, (k - 1) ** 2) for j in range(k)] for i in range(k)]
    elif weights == "none":
        w = [[Fraction(int(i != j)) for j in range(k)] for i in range(k)]
    else:
        raise ValueError(weights)
    obs = sum(w[i][j] * m[i][j] for i in range(k) for j in range(k)) / n
    exp = sum(w[i][j] * row[i] * col[j] for i in range(k) for j in range(k)) / (n * n)
    return 1 - obs / exp


def exact(ps: list) -> Fraction:
    return Fraction(sum(x == y for x, y in ps), len(ps))


def binarize(ps: list, cut: int = 2) -> list:
    return [(int(x >= cut), int(y >= cut)) for x, y in ps]


def baseline_top10() -> dict:
    """qid -> the baseline ranker's top 10 slugs, from the ranks recorded in pool.tsv at QRELS_COMMIT."""
    txt = subprocess.run(["git", "show", f"{QRELS_COMMIT}:tools/search/eval/pool.tsv"], cwd=ROOT,
                         capture_output=True, check=True).stdout.decode("utf-8")
    rows = [line for line in txt.splitlines() if not line.startswith("#")]
    ranked = defaultdict(list)
    for r in csv.DictReader(io.StringIO("\n".join(rows)), delimiter="\t"):
        for part in (r["ranks"] or "").split(","):
            if ":" not in part:  # pooled earlier, no longer in any recorded top 20
                continue
            name, rank = part.split(":")
            if name == "baseline" and int(rank) <= 10:
                ranked[r["qid"]].append((int(rank), r["slug"]))
    return {q: [s for _, s in sorted(v)] for q, v in ranked.items()}


def ndcg10(top: list, judged: dict) -> float:
    """tools/search/eval/metrics.py's topical nDCG@10: gain 2^g - 1, discount 1/log2(rank + 1), ideal over the
    query's judged pages, unjudged pages grade 0."""
    import math

    def dcg(gs):
        return math.fsum((2 ** float(g) - 1) / math.log2(i + 2) for i, g in enumerate(gs))
    ideal = dcg(sorted(judged.values(), reverse=True)[:10])
    return dcg([judged.get(s, 0) for s in top[:10]]) / ideal


def judge_effect() -> dict:
    """Mean nDCG@10 of the baseline over the 25 calibration queries when the 150 calibration pairs carry the
    owner's, the full-read judge's or the skim judge's grade; every other judged pair keeps the mean of its
    grades over its judges (as metrics.qrels() does), with the calibration judges left out."""
    g = qrels()
    top = baseline_top10()
    calib_q = sorted({q for (q, s), d in g.items() if OWNER in d})
    out = {}
    for who in (OWNER, FULL, SKIM):
        vals = []
        for q in calib_q:
            judged = {}
            for (qq, s), d in g.items():
                if qq != q:
                    continue
                if OWNER in d:
                    judged[s] = d[who]
                else:
                    others = [v for j, v in d.items() if j not in (OWNER, FULL)]
                    judged[s] = sum(others) / len(others)
            vals.append(ndcg10(top[q], judged))
        out[who] = vals
    out["queries"] = calib_q
    return out


def report() -> dict:
    g = qrels()
    out = {}
    for a, b in ((FULL, OWNER), (SKIM, OWNER), (FULL, SKIM)):
        ps = pairs(g, a, b)
        bp = binarize(ps)
        out[f"{a}|{b}"] = {
            "n": len(ps), "exact": exact(ps), "qwk": kappa(ps), "kappa": kappa(ps, weights="none"),
            "confusion": confusion(ps), "higher_b": sum(y > x for x, y in ps), "lower_b": sum(y < x for x, y in ps),
            "two_apart": sum(abs(x - y) >= 2 for x, y in ps),
            "bin_exact": exact(bp), "bin_kappa": kappa(bp, k=2, weights="none"), "bin_confusion": confusion(bp, 2),
        }
    return out


if __name__ == "__main__":
    for key, r in report().items():
        print(key, r["n"], f"exact {float(r['exact']):.3f} qwk {float(r['qwk']):.4f} kappa {float(r['kappa']):.4f}",
              f"b-higher {r['higher_b']} b-lower {r['lower_b']} two-apart {r['two_apart']}",
              f"binary exact {float(r['bin_exact']):.3f} kappa {float(r['bin_kappa']):.4f}")
        for row in r["confusion"]:
            print("   ", row)
        print("    bin", r["bin_confusion"])
