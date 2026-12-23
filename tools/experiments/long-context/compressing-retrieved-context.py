"""Every number of the library article `compressing-retrieved-context`, from the recorded runs.

Runs under the long-context environment or any Python with numpy and scipy; it reads only the files in
data/compressing-retrieved-context/ written by compressing_retrieved_context_run.py (and, for the questions' text and
answers, Liu et al.'s data through ../rag/ragdata.py). It prints each value, checks that the page shows it (via
../rag/pagecheck.py, exact half-up rounding), asserts the claims of the worked problems, and writes
data/compressing-retrieved-context/summary.json for tools/figures/compressing-retrieved-context.py.
"""
from __future__ import annotations

import gzip
import json
import math
import statistics
import sys
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "rag"))
from pagecheck import PageCheck, comma, fmt  # noqa: E402

SLUG = "compressing-retrieved-context"
DATA = HERE / "data" / SLUG
RATIOS = [0.5, 0.25, 0.1, 0.05]
DET = ["surprisal", "iterative", "pmi", "extractive"]
RAND = ["random-tokens", "random-sentences"]
SEEDS_AT = {0.5: range(1, 6), 0.25: range(1, 6), 0.1: range(1, 31), 0.05: range(1, 31)}
pc = PageCheck(SLUG)


def rows(name):
    with gzip.open(DATA / name, "rt", encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def q25(xs):
    return float(np.percentile(xs, 25))


def q75(xs):
    return float(np.percentile(xs, 75))


def mcnemar(a: dict, b: dict):
    """Exact two-sided McNemar on paired 0/1 outcomes keyed by question: (only a, only b, p)."""
    qa = sum(1 for q in a if a[q] and not b[q])
    qb = sum(1 for q in a if b[q] and not a[q])
    p = binomtest(min(qa, qb), qa + qb, 0.5).pvalue if qa + qb else 1.0
    return qa, qb, min(1.0, p)


def chkc(value, shown):
    """pc.chk for a number shown with thousands separators."""
    places = len(shown.split(".")[1]) if "." in shown else 0
    got = fmt(value, places)
    whole, _, frac = got.partition(".")
    got = comma(int(whole)) + ("." + frac if frac else "")
    assert got == shown, (got, shown)
    hasx(shown)


def hasx(shown):
    """pc.has accepting the number either as text or in TeX with a {,} separator."""
    pc.has(shown if shown in pc.text or shown.replace(",", "{,}") not in pc.text else shown.replace(",", "{,}"))


def log2_binom(n, m):
    return (math.lgamma(n + 1) - math.lgamma(m + 1) - math.lgamma(n - m + 1)) / math.log(2)


# ---------------------------------------------------------------- load

meta = json.loads((DATA / "questions.json").read_text(encoding="utf-8"))
NQ = meta["n"]
comp = {r["qid"]: r for r in rows("compress.jsonl.gz")}
example = rows("example.jsonl.gz")[0]


def acc(key):
    return sum(r["c"] for r in R[key].values())


def surv(key):
    return sum(r["a"] for r in R[key].values())


def outcome(key):
    return {q: r["c"] for q, r in R[key].items()}


# ---------------------------------------------------------------- the running example (nq0298, gold tenth)

summary = {"n_q": NQ, "ratios": RATIOS}

toks = example["tokens"]
pc.has(comma(len(toks)))
pc.has(comma(round(sum(t["bits"] for t in toks))))
text = "".join(t["t"] for t in toks)
lo, hi = text.index("Document [10]"), text.index("Document [11]")
gold, pos = [], 0
for t in toks:
    if lo <= pos < hi:
        gold.append(t)
    pos += len(t["t"])
gb = {}
for t in gold:
    gb.setdefault(t["t"], t["bits"])
for piece, shown in ((" Mc", "13.23"), ("F", "5.70"), ("err", "8.77"), ("in", "0.32"), (" Robin", "10.59"),
                     (" Williams", "3.52"), (" Ir", "10.05"), ("win", "0.24"), (" comedic", "14.29"),
                     (" somewhat", "14.10")):
    pc.chk(gb[piece], shown)
thr = sorted((t["bits"] for t in toks), reverse=True)[round(0.1 * len(toks)) - 1]
pc.chk(thr, "9.58")
kept = [t["t"] for t in gold if t["bits"] >= thr]
print("example: gold tokens kept at 0.1:", kept)
for w in (" Mc", " Robin", " Ir", " comedic", " original", " stars", " somewhat"):
    assert w in kept, w
for w in (" Williams", " Bill", "F", "err", "in", "win"):
    assert w not in kept, w
names = [t["t"] for t in gold]
i0 = names.index(" Mc")
assert names[i0:i0 + 12] == [" Mc", "F", "err", "in", ",", " Robin", " Williams", ",", " and", " Bill", " Ir", "win"]
assert sum(1 for x in names[i0:i0 + 12] if x not in (",", " and")) == 9  # "the three names take nine of them"
pc.has("three names take nine")
c01 = example["contexts"]["surprisal@0.1"]
pc.has("Ak, comedic original stars Mc Robin Ir somewhat")
assert "Ak, comedic original stars Mc Robin Ir somewhat" in c01 and "bob hips Ellenap" in c01
pc.has("bob hips Ellenap")
assert example["reads"]["surprisal@0.1"]["r"].startswith("The video featuring") and \
    "Bob Dylan and Ellen Page" in example["reads"]["surprisal@0.1"]["r"]
assert example["reads"]["full"]["r"] == "McFerrin, Robin Williams, and Bill Irwin."
# the position term of Proposition 2 on the running example (bullet after it, and Worked problem 2)
eb = sorted((t["bits"] for t in toks), reverse=True)
for rho, shown_gap, shown_drop in ((0.1, "1,402", "6,336"), (0.5, "2,998", "689")):
    m_ = round(rho * len(toks))
    gap_, drop_ = log2_binom(len(toks), m_), sum(eb[m_:])
    pc.has(shown_gap); pc.has(shown_drop)
    assert comma(round(gap_)) == shown_gap and comma(round(drop_)) == shown_drop, (rho, gap_, drop_)
    assert example["stats"][f"m@{rho}"] == m_ or rho != 0.1, example["stats"][f"m@{rho}"]
    print(f"example rho {rho}: m={m_}, log2 C = {gap_:.1f}, dropped bits {drop_:.1f}, kept {sum(eb[:m_]):.1f}")
summary["example_reads"] = {k: v for k, v in example["reads"].items()}

# ---------------------------------------------------------------- arithmetic on the published numbers

# LLMLingua's Equation 9 at r = 5, k = 2, c_small = c_LLM / 25
w = (1 + Fraction(2, 5) + Fraction(1, 5)) / 25 + Fraction(1, 5)
assert w == Fraction(264, 1000)
pc.has("0.264"); pc.has("0.064"); pc.has("0.936")
assert Fraction(16, 10) / 25 == Fraction(64, 1000) and 1 - Fraction(64, 1000) == Fraction(936, 1000)
# RECOMP's Table 2 and Table 6
pc.chk(100 * 36 / 660, "5.5"); pc.chk(39.39 - 37.04, "2.35")
for x, shown in ((10584 - 4880, "5,704"), (10584 - 4936, "5,648"), (4880 - 4104, "776"), (4936 - 4104, "832"),
                 (10584 - 4104, "6,480")):
    assert comma(x) == shown; hasx(shown)
pc.chk(871 / 113, "7.7")

# ---------------------------------------------------------------- Worked problems

# Problem 1: the toy joint distribution
F = Fraction
Qa, Qb = F(1, 2), F(1, 2)
px1 = Qa * F(3, 4) + Qb * F(1, 4)
assert px1 == F(1, 2)
s1, s2 = -math.log2(px1), -math.log2(F(1, 8))
pmi1, pmi2 = math.log2(F(3, 4) / px1), math.log2(F(1, 8) / F(1, 8))
post = Qa * F(3, 4) / px1
assert post == F(3, 4)
assert s1 == 1 and s2 == 3 and pmi2 == 0 and abs(pmi1 - math.log2(post / Qa)) < 1e-12
pc.chk(pmi1, "0.585")
assert max((s1, 1), (s2, 2))[1] == 2 and max((pmi1, 1), (pmi2, 2))[1] == 1

# Problem 2: the binomial bounds, exhaustively for small n, and on the running example
for n_ in range(2, 120):
    for m_ in range(1, n_):
        r_ = m_ / n_
        h_ = -r_ * math.log2(r_) - (1 - r_) * math.log2(1 - r_)
        lb = log2_binom(n_, m_)
        assert n_ * h_ - math.log2(n_ + 1) - 1e-9 <= lb <= n_ * h_ + 1e-9, (n_, m_)
        # the mode of Binomial(n, m/n) is at m
        t = [math.comb(n_, k) * F(m_, n_) ** k * F(n_ - m_, n_) ** (n_ - k) for k in range(n_ + 1)]
        assert max(range(n_ + 1), key=lambda k: t[k]) == m_
n_, m_ = len(toks), 300
r_ = m_ / n_
h_ = -r_ * math.log2(r_) - (1 - r_) * math.log2(1 - r_)
pc.chk(r_, "0.0999"); pc.chk(h_, "0.469"); chkc(n_ * h_, "1,407.6"); chkc(n_ * h_ - math.log2(n_ + 1), "1,396.0")
chkc(log2_binom(n_, m_), "1,402.2")
kept_bits, drop_bits = sum(eb[:m_]), sum(eb[m_:])
chkc(kept_bits, "3,880"); chkc(drop_bits, "6,336.4"); hasx("2,704")
assert n_ - m_ == 2704
assert math.ceil(log2_binom(n_, m_)) + math.ceil(drop_bits) == 7740; hasx("7,740")
assert round(kept_bits + drop_bits + log2_binom(n_, m_)) == 11618

# Problem 3: RECOMP's break-even rates
pc.chk(113 / 6480, "0.0174"); pc.chk(1 - 113 / 6480, "0.983")
pc.chk(871 / 6480, "0.134"); pc.chk(1 - 871 / 6480, "0.866")
pred_e, pred_a = 4104 + 6480 * 37 / 660, 4104 + 6480 * 36 / 660
chkc(pred_e, "4,467"); chkc(pred_a, "4,457")
under = (1 - pred_e / 4880, 1 - pred_a / 4936)
print("affine model under measured by", under)
assert [round(100 * u) for u in under] == [8, 10]; pc.has("by 8% and 10%")

if not (DATA / "reads.jsonl.gz").exists():
    print("no readings yet: stopping after the worked problems")
    raise SystemExit(0)
reads = rows("reads.jsonl.gz")

R = defaultdict(dict)  # (method, ratio, seed) -> qid -> row
for r in reads:
    meth, rho, seed = r["k"].split("|")
    R[(meth, float(rho) if rho else None, int(seed) if seed else None)][r["q"]] = r
for key, d in R.items():
    assert len(d) == NQ, (key, len(d))
print(f"{len(reads)} readings, {len(R)} conditions, {NQ} questions")

# ---------------------------------------------------------------- setup numbers

pc.has(comma(meta["pool"]))
pc.has(str(NQ))
n_tokens = [comp[q]["n"] for q in comp]
print("context tokens n: median", statistics.median(n_tokens), "range", min(n_tokens), max(n_tokens))

# ---------------------------------------------------------------- accuracy table

base = {name: acc((name, None, None)) for name in ("closedbook", "oracle", "full", "abstractive")}
for k, v in base.items():
    print(f"{k}: {v}/{NQ} = {v / NQ:.3f}")
summary["base"] = {k: v / NQ for k, v in base.items()}
summary["det"] = {}
summary["rand"] = {}
for meth in DET:
    for rho in RATIOS:
        key = (meth, rho, None)
        a, s = acc(key), surv(key)
        m = statistics.median(r["m"] for r in R[key].values())
        print(f"{meth:>16} {rho:<5} acc {a:3d} ({a / NQ:.3f})  survive {s:3d}  median kept tokens {m}")
        summary["det"][f"{meth}@{rho}"] = {"acc": a / NQ, "surv": s / NQ, "m": m}
for meth in RAND:
    for rho in RATIOS:
        accs = [acc((meth, rho, sd)) / NQ for sd in SEEDS_AT[rho]]
        survs = [surv((meth, rho, sd)) / NQ for sd in SEEDS_AT[rho]]
        m = statistics.median(r["m"] for sd in SEEDS_AT[rho] for r in R[(meth, rho, sd)].values())
        print(f"{meth:>16} {rho:<5} acc median {statistics.median(accs):.3f} IQR [{q25(accs):.3f}, {q75(accs):.3f}]"
              f"  range [{min(accs):.3f}, {max(accs):.3f}] over {len(accs)} seeds  survive median {statistics.median(survs):.3f}  kept tokens {m}")
        summary["rand"][f"{meth}@{rho}"] = {"acc_med": statistics.median(accs), "acc_q25": q25(accs),
                                            "acc_q75": q75(accs), "acc_min": min(accs), "acc_max": max(accs),
                                            "n_seeds": len(accs), "surv_med": statistics.median(survs), "m": m}

# ---------------------------------------------------------------- decomposition P(C) = R a1 + (1 - R) a0

def decompose(key):
    d = R[key]
    s = [q for q in d if d[q]["a"]]
    ns = [q for q in d if not d[q]["a"]]
    c1 = sum(d[q]["c"] for q in s)
    c0 = sum(d[q]["c"] for q in ns)
    assert c1 + c0 == acc(key)
    return len(s), c1, len(ns), c0


summary["decomp"] = {}
for meth in DET:
    for rho in RATIOS:
        ns, c1, nn, c0 = decompose((meth, rho, None))
        a1 = c1 / ns if ns else float("nan")
        a0 = c0 / nn if nn else float("nan")
        print(f"  {meth:>10} {rho:<5} R={ns}/{NQ}  a1={c1}/{ns}={a1:.3f}  a0={c0}/{nn}={a0:.3f}")
        summary["decomp"][f"{meth}@{rho}"] = {"R": ns / NQ, "a1": a1, "a0": a0}
for meth in RAND:
    for rho in RATIOS:
        a1s, a0s = [], []
        for sd in SEEDS_AT[rho]:
            ns, c1, nn, c0 = decompose((meth, rho, sd))
            a1s.append(c1 / ns if ns else float("nan"))
            a0s.append(c0 / nn if nn else float("nan"))
        print(f"  {meth:>10} {rho:<5} a1 median {np.nanmedian(a1s):.3f}  a0 median {np.nanmedian(a0s):.3f}")
        summary["decomp"][f"{meth}@{rho}"] = {"a1_med": float(np.nanmedian(a1s)), "a0_med": float(np.nanmedian(a0s))}
ns, c1, nn, c0 = decompose(("full", None, None))
print("full: answer present in", ns, "correct", c1)

# ---------------------------------------------------------------- paired comparisons

print("paired comparisons (only first right, only second right, exact McNemar p):")
PAIRS = [(("pmi", rho, None), ("surprisal", rho, None)) for rho in RATIOS] \
    + [(("iterative", rho, None), ("surprisal", rho, None)) for rho in RATIOS] \
    + [(("extractive", rho, None), ("pmi", rho, None)) for rho in RATIOS] \
    + [(("extractive", rho, None), ("full", None, None)) for rho in RATIOS] \
    + [(("surprisal", rho, None), ("closedbook", None, None)) for rho in RATIOS] \
    + [(("pmi", rho, None), ("closedbook", None, None)) for rho in RATIOS] \
    + [(("iterative", rho, None), ("closedbook", None, None)) for rho in RATIOS] \
    + [(("full", None, None), ("closedbook", None, None)), (("oracle", None, None), ("full", None, None)),
       (("abstractive", None, None), ("closedbook", None, None)), (("abstractive", None, None), ("full", None, None))]
summary["pairs"] = {}
for a, b in PAIRS:
    x, y, p = mcnemar(outcome(a), outcome(b))
    name = f"{a[0]}@{a[1]} vs {b[0]}@{b[1]}"
    print(f"  {name:>40}: {x:3d} {y:3d}  p={p:.4f}")
    summary["pairs"][name] = [x, y, p]

# how often a deterministic compressor beats the 30 random seeds of its own granularity
for meth, rnd in (("surprisal", "random-tokens"), ("pmi", "random-tokens"), ("iterative", "random-tokens"),
                  ("extractive", "random-sentences")):
    for rho in RATIOS:
        a = acc((meth, rho, None))
        rs = [acc((rnd, rho, sd)) for sd in SEEDS_AT[rho]]
        print(f"  {meth} {rho}: {a} vs {rnd} seeds min {min(rs)} max {max(rs)}; seeds below: {sum(r < a for r in rs)}")

# ---------------------------------------------------------------- bits kept and the gap term of Proposition 2

summary["bits"] = {}
bits_total = [comp[q]["bits_total"] for q in comp]
print("bits per token of the passages under Qwen2.5-0.5B: median",
      statistics.median(comp[q]["bits_total"] / comp[q]["n"] for q in comp))
for rho in RATIOS:
    kept = [comp[q][f"bits_kept@{rho}"] / comp[q]["bits_total"] for q in comp]
    rkept = [comp[q][f"bits_kept_random1@{rho}"] / comp[q]["bits_total"] for q in comp]
    dropped = [comp[q]["bits_total"] - comp[q][f"bits_kept@{rho}"] for q in comp]
    gap = [log2_binom(comp[q]["n"], comp[q][f"m@{rho}"]) for q in comp]
    print(f"  rho {rho}: share of bits kept by surprisal median {statistics.median(kept):.3f}, by random "
          f"{statistics.median(rkept):.3f}; dropped bits median {statistics.median(dropped):.0f}, "
          f"log2 C(n,m) median {statistics.median(gap):.0f}")
    summary["bits"][str(rho)] = {"kept": statistics.median(kept), "rkept": statistics.median(rkept),
                                 "dropped": statistics.median(dropped), "gap": statistics.median(gap)}

# ---------------------------------------------------------------- timing and the break-even rate

def fit(curve, quad=False):
    n = np.array([c["n"] for c in curve], float)
    t = np.array([c["seconds"] for c in curve], float)
    X = np.column_stack([np.ones_like(n), n] + ([n ** 2] if quad else []))
    coef, *_ = np.linalg.lstsq(X, t, rcond=None)
    return coef


# ---------------------------------------------------------------- the page's results section

F_ = Fraction
pc.has(f"{statistics.median(n_tokens):,}"); pc.has(comma(min(n_tokens))); pc.has(comma(max(n_tokens)))
for name, shown_n, shown_p in (("full", "125", "41.7"), ("closedbook", "47", "15.7"), ("oracle", "245", "81.7"),
                               ("abstractive", "78", "26.0")):
    assert str(base[name]) == shown_n; pc.has(shown_n); pc.chk(F_(100 * base[name], NQ), shown_p)
ROWS = {"surprisal": ["20.3", "17.7", "19.0", "18.7"], "iterative": ["20.0", "19.7", "15.3", "18.0"],
        "pmi": ["21.0", "16.0", "17.0", "15.7"], "extractive": ["42.3", "47.7", "45.0", "43.3"]}
SURV = {"surprisal": ["29.7", "15.3", "6.3", "3.3"], "iterative": ["34.3", "17.0", "5.3", "2.7"],
        "pmi": ["30.7", "13.0", "6.7", "5.0"], "extractive": ["91.3", "85.7", "71.0", "58.3"]}
for meth in DET:
    pc.has("| " + " | ".join(ROWS[meth]) + " |")
    pc.has("| " + " | ".join(SURV[meth]) + " |")
    for rho, a, sv in zip(RATIOS, ROWS[meth], SURV[meth]):
        assert fmt(F_(100 * acc((meth, rho, None)), NQ), 1) == a, (meth, rho)
        assert fmt(F_(100 * surv((meth, rho, None)), NQ), 1) == sv, (meth, rho)
RROW = {"random-tokens": [], "random-sentences": []}
RSURV = {"random-tokens": [], "random-sentences": []}
for meth in RAND:
    for rho in RATIOS:
        accs = [F_(100 * acc((meth, rho, sd)), NQ) for sd in SEEDS_AT[rho]]
        med = statistics.median(accs)
        if len(accs) == 30:
            lo_, hi_ = q25([float(a) for a in accs]), q75([float(a) for a in accs])
        else:
            lo_, hi_ = min(accs), max(accs)
        RROW[meth].append(f"{fmt(med, 1)} ({fmt(lo_, 1)} to {fmt(hi_, 1)})")
        RSURV[meth].append(fmt(statistics.median(F_(100 * surv((meth, rho, sd)), NQ) for sd in SEEDS_AT[rho]), 1))
    pc.has("| " + " | ".join(RROW[meth]) + " |")
    pc.has("| " + " | ".join(RSURV[meth]) + " |")
print("random rows:", RROW, RSURV)
ab_m = [R[("abstractive", None, None)][q]["m"] for q in R[("abstractive", None, None)]]
pc.has(f"{statistics.median(ab_m):.0f} tokens at the median"); pc.chk(statistics.median(
    F_(R[("abstractive", None, None)][q]["m"], comp[q]["n"]) * 100 for q in comp), "1.0")
tok_accs = [F_(100 * acc((m_, rho, None)), NQ) for m_ in ("surprisal", "iterative", "pmi") for rho in RATIOS]
pc.chk(min(tok_accs), "15.3"); pc.chk(max(tok_accs), "21.0")
P = summary["pairs"]
for m_ in ("surprisal", "pmi"):
    for rho in RATIOS:
        assert P[f"{m_}@{rho} vs closedbook@None"][2] > 0.05
assert P["pmi@0.5 vs closedbook@None"][:2] == [39, 23]; pc.chk(P["pmi@0.5 vs closedbook@None"][2], "0.056")
assert min(P[f"{m_}@{rho} vs closedbook@None"][2] for m_ in ("surprisal", "pmi") for rho in RATIOS) == \
    P["pmi@0.5 vs closedbook@None"][2]
assert acc(("surprisal", 0.1, None)) == 57 and max(acc(("random-tokens", 0.1, sd)) for sd in SEEDS_AT[0.1]) == 54
assert P["iterative@0.1 vs surprisal@0.1"][:2] == [6, 17]; pc.chk(P["iterative@0.1 vs surprisal@0.1"][2], "0.035")
assert [r_ for r_ in RATIOS if P[f"iterative@{r_} vs surprisal@{r_}"][2] < 0.05] == [0.1]
assert len(PAIRS) == 32; pc.has("32 paired tests"); pc.chk(F_(5, 100) / 32, "0.0016")
ex_pm = [P[f"extractive@{r_} vs pmi@{r_}"] for r_ in RATIOS]
assert all(x[2] < 1e-4 for x in ex_pm)
assert min(x[0] for x in ex_pm) == 77 and max(x[0] for x in ex_pm) == 102
assert min(x[1] for x in ex_pm) == 7 and max(x[1] for x in ex_pm) == 19
for r_ in RATIOS:
    assert acc(("extractive", r_, None)) > max(acc(("random-sentences", r_, sd)) for sd in SEEDS_AT[r_])
assert [acc(("extractive", r_, None)) for r_ in RATIOS] == [127, 143, 135, 130]; pc.has("127, 143, 135 and 130")
assert P["extractive@0.25 vs full@None"][:2] == [41, 23]; pc.chk(P["extractive@0.25 vs full@None"][2], "0.033")
assert all(P[f"extractive@{r_} vs full@None"][2] > 0.0016 for r_ in RATIOS)
pc.has(f"about {statistics.median(r['m'] for r in R[('extractive', 0.05, None)].values()):.0f} of them")
assert P["abstractive@None vs closedbook@None"][:2] == [53, 22]; pc.chk(P["abstractive@None vs closedbook@None"][2], "0.0004")
assert P["abstractive@None vs full@None"][:2] == [23, 70]
# decomposition sentences
assert max(surv((m_, 0.5, None)) for m_ in ("surprisal", "iterative", "pmi")) / NQ < 0.35
assert decompose(("surprisal", 0.1, None)) == (19, 4, 281, 53); pc.chk(F_(5300, 281), "18.9")
assert decompose(("pmi", 0.05, None))[:2] == (15, 9)
pc.chk(summary["bits"]["0.1"]["kept"] * 100, "36.1"); pc.chk(summary["bits"]["0.1"]["rkept"] * 100, "10.0")
pc.chk(summary["bits"]["0.05"]["kept"] * 100, "21.0"); pc.chk(summary["bits"]["0.05"]["rkept"] * 100, "5.0")
d5, d05 = decompose(("extractive", 0.5, None)), decompose(("extractive", 0.05, None))
assert d5[:2] == (274, 126) and d05[:2] == (175, 122)
pc.chk(F_(12600, 274), "46.0"); pc.chk(F_(12200, 175), "69.7")
cbo = outcome(("closedbook", None, None))
lost = [q for q, r_ in R[("extractive", 0.05, None)].items() if not r_["a"]]
assert len(lost) == 125 and sum(R[("extractive", 0.05, None)][q]["c"] for q in lost) == 8 and sum(cbo[q] for q in lost) == 17
# the running example under each compressor
rd_ = example["reads"]
wrong_tok = [k for k in rd_ if k.split("@")[0] in ("surprisal", "pmi", "iterative") and not rd_[k]["c"]]
assert len(wrong_tok) == 11 and rd_["iterative@0.5"]["c"] == 1
pc.has(rd_["iterative@0.5"]["r"]); pc.has(rd_["extractive@0.05"]["r"]); pc.has(example["contexts"]["abstractive"].strip())
assert all("Sebastian" in rd_[f"pmi@{r_}"]["r"] for r_ in RATIOS)
assert rd_["extractive@0.05"]["c"] == 1 and rd_["abstractive"]["c"] == 0

# Worked problem 4: the decomposition on the run
Rr, A1, A0 = F_(175, 300), F_(122, 175), F_(8, 125)
assert d05 == (175, 122, 125, 8)
assert Rr * A1 + (1 - Rr) * A0 == F_(130, 300) == F_(acc(("extractive", 0.05, None)), NQ)
pc.chk(Rr, "0.583"); pc.chk(A1, "0.697"); pc.chk(A0, "0.064"); pc.chk(F_(130, 300), "0.433"); pc.chk(A1 * 100, "69.7")

# review fixes: matched question sets (Problem 4 and "Where the answers were lost")
S05 = [q for q, r_ in R[("extractive", 0.05, None)].items() if r_["a"]]
fu, orc_ = outcome(("full", None, None)), outcome(("oracle", None, None))
e05, e5 = outcome(("extractive", 0.05, None)), outcome(("extractive", 0.5, None))
mS = {k: sum(o[q] for q in S05) for k, o in (("ex05", e05), ("ex5", e5), ("full", fu), ("oracle", orc_))}
mL = {k: sum(o[q] for q in lost) for k, o in (("full", fu), ("oracle", orc_), ("cb", cbo))}
print("matched on the 175 surviving at 0.05:", mS, " on the 125 lost:", mL)
assert mS == {"ex05": 122, "ex5": 90, "full": 89, "oracle": 152} and mL == {"full": 36, "oracle": 93, "cb": 17}
assert all(R[("extractive", 0.5, None)][q]["a"] for q in S05)
pc.chk(F_(15200, 175), "86.9"); pc.chk(F_(8900, 175), "50.9"); pc.chk(F_(9000, 175), "51.4")
pc.chk(F_(9300, 125), "74.4"); pc.chk(F_(3600, 125), "28.8")
pc.chk(F_(12200 - 8900, 175), "19"); pc.chk(F_(15200 - 12200, 175), "17")
pc.chk(F_(89 + 8, 300) * 100, "32.3"); pc.chk(F_(130 - 97, 300) * 100, "11")
x_, y_, p_ = mcnemar({q: e05[q] for q in S05}, {q: e5[q] for q in S05})
print("ex0.05 vs ex0.5 on the 175:", x_, y_, p_)
summary["matched_ex05_ex5"] = [x_, y_, p_]
assert (x_, y_) == (43, 11) and p_ < 1e-4; pc.has("right on 43 of those questions")
x_, y_, p_ = mcnemar({q: e05[q] for q in lost}, {q: cbo[q] for q in lost})
assert (x_, y_) == (6, 15); pc.chk(p_, "0.078")
# token compressors against closed-book, and against the random-token seeds
for m_ in ("iterative",):
    for rho in RATIOS:
        assert P[f"{m_}@{rho} vs closedbook@None"][2] > 0.05
pc.chk(P["iterative@0.5 vs closedbook@None"][2], "0.11"); pc.chk(P["surprisal@0.5 vs closedbook@None"][2], "0.070")
accs12 = [acc((m_, rho, None)) for m_ in ("surprisal", "iterative", "pmi") for rho in RATIOS]
assert sum(a >= 47 for a in accs12) == 11; pc.has("Eleven of their twelve")
assert [acc((m_, 0.5, None)) for m_ in ("surprisal", "iterative", "pmi")] == [61, 60, 63]; pc.has("61, 60 and 63")
assert max(acc(("random-tokens", 0.5, sd)) for sd in SEEDS_AT[0.5]) == 57
assert sum(acc(("random-tokens", 0.05, sd)) < 56 for sd in SEEDS_AT[0.05]) == 29; pc.has("29 of 30 at 0.05")
# bits kept relative to random
for rho, shown in ((0.5, "1.84"), (0.25, "2.66"), (0.1, "3.6"), (0.05, "4.2")):
    pc.chk(summary["bits"][str(rho)]["kept"] / summary["bits"][str(rho)]["rkept"], shown)
pc.chk(F_(19 * 100, 300), "6.3"); pc.has("2.8% at 0.1")
# the substring caveat: one question survives under the question-aware compressor at 0.05 but not at 0.1
viol = [q for q in R[("pmi", 0.05, None)] if R[("pmi", 0.05, None)][q]["a"] and not R[("pmi", 0.1, None)][q]["a"]]
assert viol == ["nq0047"]; pc.has("Charles enough Darwin")
for m_ in ("surprisal", "pmi"):
    for a_, b_ in ((0.05, 0.1), (0.1, 0.25), (0.25, 0.5)):
        v_ = [q for q in R[(m_, a_, None)] if R[(m_, a_, None)][q]["a"] and not R[(m_, b_, None)][q]["a"]]
        assert len(v_) == (1 if (m_, a_) == ("pmi", 0.05) else 0)
# Worked problem 2, consistent sums
assert 3880 + 7740 == 11620; hasx("11,620")

if not (DATA / "timing.json").exists():
    print("no timing yet: stopping before the timing section")
    summary["abstractive_share"] = statistics.median(R[("abstractive", None, None)][q]["m"] / comp[q]["n"] for q in comp)
    (DATA / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    pc.done()
    raise SystemExit(0)
timing = json.loads((DATA / "timing.json").read_text(encoding="utf-8"))
print("GPU:", timing["gpu"], "torch", timing["torch"], "transformers", timing["transformers"])
rc = timing["prefill_curve"]
sc = timing["surprisal_curve"]
for c in rc:
    print(f"  reader prefill n={c['n']:>6}: {c['seconds'] * 1000:.1f} ms")
for c in sc:
    print(f"  surprisal pass n={c['n']:>6}: {c['seconds'] * 1000:.1f} ms")
comps = timing["compressors"]
med = {k: statistics.median(t[k] for t in comps) for k in comps[0] if k not in ("qid", "n")}
for k, v in med.items():
    print(f"  compressor {k}: median {v * 1000:.0f} ms per question")
rd = defaultdict(list)
for r in timing["reader"]:
    rd[r["cond"]].append(r)
for k, v in rd.items():
    print(f"  reader {k}: median input {statistics.median(x['n_in'] for x in v)} tokens, prefill "
          f"{statistics.median(x['prefill'] for x in v) * 1000:.0f} ms, generate "
          f"{statistics.median(x['generate'] for x in v) * 1000:.0f} ms, new tokens "
          f"{statistics.median(x['new_tokens'] for x in v)}")
summary["timing"] = {"compressors": med, "reader": {k: {"n_in": statistics.median(x["n_in"] for x in v),
                                                         "generate": statistics.median(x["generate"] for x in v),
                                                         "prefill": statistics.median(x["prefill"] for x in v)}
                                                     for k, v in rd.items()},
                     "prefill_curve": rc, "surprisal_curve": sc}

# per-question end to end at batch size 1: compressor time plus reader generation time, against the full context
full_gen = {r["qid"]: r["generate"] for r in rd["full"]}
budget = [{"label": "all 20 passages", "compress": 0.0, "read": statistics.median(full_gen.values())}]
COMP_TIME = {"surprisal": "onepass", "extractive": "extractive"}
for meth in ("surprisal", "extractive"):
    for rho in RATIOS:
        g = {r["qid"]: r["generate"] for r in rd[f"{meth}@{rho}"]}
        ct = {t["qid"]: t[COMP_TIME[meth]] for t in comps}
        saved = [full_gen[q] - g[q] - ct[q] for q in g]
        print(f"  {meth}@{rho}: compress {statistics.median(ct.values()):.3f} s + read "
              f"{statistics.median(g.values()):.3f} s; net saving per question median {statistics.median(saved):.3f} s,"
              f" questions with a net saving {sum(x > 0 for x in saved)}/{len(saved)}")
        if rho == 0.1:
            budget.append({"label": f"{'surprisal tokens' if meth == 'surprisal' else 'sentences'}, rate 0.1",
                           "compress": statistics.median(ct.values()), "read": statistics.median(g.values())})
it = {t["qid"]: t["iterative@0.1"] for t in comps}
pm = {t["qid"]: t["pmi"] for t in comps}
for name, ct, key in (("iterative tokens, rate 0.1", it, "iterative@0.1"),
                      ("question-aware tokens, rate 0.1", pm, "pmi@0.1")):
    budget.append({"label": name, "compress": statistics.median(ct.values()),
                   "read": statistics.median(r["generate"] for r in rd[key])})
ab = {t["qid"]: t["abstractive"] for t in comps}
budget.append({"label": "abstractive summary", "compress": statistics.median(ab.values()),
               "read": statistics.median(r["generate"] for r in rd["abstractive"])})
summary["budget"] = budget
summary["abstractive_share"] = statistics.median(R[("abstractive", None, None)][q]["m"] / comp[q]["n"] for q in comp)


# ---------------------------------------------------------------- the page's cost section and Worked problem 5
# The surprisal pass at n = 4096 took over 100 s, two orders of magnitude off the trend of the shorter lengths: on
# a GPU shared with three other runs, that pass ran out of device memory and spilled to host memory. The page uses
# only the per-question times (all contexts under 3,700 tokens) and the reader's prefill curve, not that point.
pre = {c["n"]: c["seconds"] for c in rc}
assert next(c["seconds"] for c in sc if c["n"] == 4096) > 50 * next(c["seconds"] for c in sc if c["n"] == 3072)
nT = len(comps)
assert nT == 20; pc.has("20 questions")
pc.chk(pre[64] * 1000, "46"); pc.chk(pre[256] * 1000, "46"); pc.chk(pre[1024] * 1000, "137")
pc.chk(pre[3072] * 1000, "781")
b_ = (pre[3072] - pre[1024]) / 2048
pc.chk(b_ * 1000, "0.314")
fr = summary["timing"]["reader"]
hasx(f"{fr['full']['n_in']:,}")
pc.chk(fr["full"]["prefill"] * 1000, "814"); pc.chk(fr["full"]["generate"], "1.62")
assert all(fr[k]["generate"] > 0.5 for k in fr)
pc.chk(fr["closedbook"]["generate"], "0.58")
for k, shown in (("onepass", "0.55"), ("pmi", "1.11"), ("extractive", "0.043"), ("abstractive", "1.69"),
                 ("iterative@0.1", "1.31")):
    pc.chk(med[k], shown)
pc.chk(min(med[f"iterative@{r_}"] for r_ in RATIOS), "1.31"); pc.chk(max(med[f"iterative@{r_}"] for r_ in RATIOS), "2.34")
g_one = statistics.median(t["onepass"] / t["n"] for t in comps)
g_ext = statistics.median(t["extractive"] / t["n"] for t in comps)
print(f"g one-pass {g_one * 1000:.4f} ms/token, extractive {g_ext * 1000:.4f}; b {b_ * 1000:.4f}")
pc.chk(g_one * 1000, "0.18"); pc.chk(g_one / b_, "0.58"); pc.chk(1 - g_one / b_, "0.42")
pc.chk(g_ext * 1000, "0.014"); pc.chk(g_ext / b_, "0.045"); pc.chk(1 - g_ext / b_, "0.955")
# the largest saving any compressor could make on prefill: the full context's prefill less a short one
pc.chk(fr["full"]["prefill"] - pre[64], "0.77")
bound = fr["full"]["generate"] - fr["closedbook"]["generate"]
pc.chk(bound, "1.04"); hasx("1.62 - 0.58 = 1.04")
for k in ("pmi", "abstractive"):
    assert med[k] > bound
assert min(med[f"iterative@{r_}"] for r_ in RATIOS) > bound
for k in ("pmi", "abstractive", "iterative@0.1"):
    assert med[k] > fr["full"]["prefill"] - pre[64]
# net saving per question, end to end (compressor plus reader's generate), against the full context
net = {}
for meth, ck in (("surprisal", "onepass"), ("extractive", "extractive")):
    for r_ in RATIOS:
        g = {r["qid"]: r["generate"] for r in rd[f"{meth}@{r_}"]}
        ct = {t["qid"]: t[ck] for t in comps}
        net[(meth, r_)] = [full_gen[q] - g[q] - ct[q] for q in g]
pc.chk(statistics.median(net[("surprisal", 0.5)]), "-0.05")
assert sum(x > 0 for x in net[("surprisal", 0.5)]) == 9; pc.has("9 of the 20")
assert all(statistics.median(net[("surprisal", r_)]) > 0 for r_ in (0.25, 0.1, 0.05))
pc.chk(statistics.median(net[("surprisal", 0.1)]), "0.25")
pc.chk(statistics.median(net[("extractive", 0.1)]), "0.71")
assert all(statistics.median(net[("extractive", r_)]) > 0 for r_ in RATIOS)
for row in summary["budget"]:
    print("budget row", row)
pc.chk(med["pmi"] + fr["pmi@0.1"]["generate"], "1.84"); pc.chk(med["abstractive"] + fr["abstractive"]["generate"], "2.55")
pc.chk(med["iterative@0.1"] + fr["iterative@0.1"]["generate"], "2.16")
pc.chk(med["onepass"] + fr["surprisal@0.1"]["generate"], "1.35"); pc.chk(med["extractive"] + fr["extractive@0.1"]["generate"], "1.08")


# ---------------------------------------------------------------- fix round: Holm over the 32 paired tests, seeds, decoding


def holm(ps: dict) -> dict:
    """Holm's step-down adjusted p-values over one family {name: p}."""
    order = sorted(ps, key=lambda k: ps[k])
    m, run, out = len(order), 0.0, {}
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = run
    return out


HP = holm({k: v[2] for k, v in P.items()})
assert len(HP) == 32
sep = sorted(k for k, v in HP.items() if v < 0.05)
print("Holm over the 32 paired tests; separated:", len(sep), sep)
assert len(sep) == 8 and set(sep) == {
    "oracle@None vs full@None", "full@None vs closedbook@None", "abstractive@None vs full@None",
    "abstractive@None vs closedbook@None"} | {f"extractive@{r_} vs pmi@{r_}" for r_ in RATIOS}
pc.chk(HP["iterative@0.1 vs surprisal@0.1"], "0.80"); pc.chk(HP["extractive@0.25 vs full@None"], "0.79")
pc.chk(HP["abstractive@None vs closedbook@None"], "0.011")
assert all(HP[f"extractive@{r_} vs pmi@{r_}"] < 1e-4 for r_ in RATIOS)
assert P["abstractive@None vs full@None"][2] < 1e-4
print("Holm: iterative@0.1 vs surprisal@0.1 %.4f, extractive@0.25 vs full %.4f, abstractive vs closedbook %.4f,"
      " largest extractive vs pmi %.2e; abstractive vs full raw p %.2e" % (
          HP["iterative@0.1 vs surprisal@0.1"], HP["extractive@0.25 vs full@None"],
          HP["abstractive@None vs closedbook@None"], max(HP[f"extractive@{r_} vs pmi@{r_}"] for r_ in RATIOS),
          P["abstractive@None vs full@None"][2]))
# seed counts against the random-token baseline, and the median comparison
below = {(m_, r_): sum(acc(("random-tokens", r_, sd)) < acc((m_, r_, None)) for sd in SEEDS_AT[r_])
         for m_ in ("surprisal", "iterative", "pmi") for r_ in RATIOS}
assert below[("pmi", 0.05)] == 6 and below[("iterative", 0.1)] == 8; pc.has("only 6 of the 30"); pc.has("only 8")
rt05 = [acc(("random-tokens", 0.05, sd)) for sd in SEEDS_AT[0.05]]
assert max(rt05) == 56 == acc(("surprisal", 0.05, None)) and rt05.count(56) == 1; pc.has("tying the thirtieth (56)")
assert all(acc(("random-tokens", 0.5, sd)) < min(acc((m_, 0.5, None)) for m_ in ("surprisal", "iterative", "pmi"))
           for sd in SEEDS_AT[0.5]) and len(SEEDS_AT[0.5]) == 5; pc.has("above all 5 random-token seeds")
rmed = {r_: statistics.median(F_(100 * acc(("random-tokens", r_, sd)), NQ) for sd in SEEDS_AT[r_]) for r_ in RATIOS}
gaps = [F_(100 * acc((m_, r_, None)), NQ) - rmed[r_] for m_ in ("surprisal", "iterative", "pmi") for r_ in RATIOS]
assert sum(g > 0 for g in gaps) == 10 and max(gaps) <= 4; pc.has("In ten of the twelve conditions")
print("token compressors above the random-token median:", sum(g > 0 for g in gaps), "of 12; largest gap",
      float(max(gaps)), "points")
# the reader's decoding cost against its reading cost
cb_new = statistics.median(x["new_tokens"] for x in rd["closedbook"])
assert cb_new == 14.0; pc.has("about 14 tokens written")
per_tok = (fr["closedbook"]["generate"] - fr["closedbook"]["prefill"]) / cb_new
pc.chk(per_tok * 1000, "38"); pc.chk(pre[1024] * 1000 / 1024, "0.13")
print(f"closed-book: {cb_new} new tokens, {per_tok * 1000:.1f} ms per token written; prefill {pre[1024] * 1000 / 1024:.3f} ms per token read at 1,024")

(DATA / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
pc.done()
