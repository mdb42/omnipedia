"""Numbers for the library article listwise-losses.

1. The Plackett-Luce model on three documents with scores (2, 1, 0): the six permutation probabilities, the top
   one probabilities, and (on seeded random score lists of up to six documents, by enumeration) the facts proved
   on the page: the probabilities sum to 1, the first k positions have the product of the first k factors as
   their probability, the top one probability is the softmax, the sorted order is the most probable permutation
   and its reverse the least probable.
2. ListNet: the top one cross entropy and its gradient P_s - P_y; the permutation-level cross entropy on three
   documents; the two-document case.
3. ListMLE: the likelihood loss and its gradient on the three documents and on the first six candidates of
   Cranfield query 185; the two-document case equals RankNet's loss; convexity checked on random segments.
4. Consistency: an explicit distribution of labels for two documents for which the minimizer of the expected
   ListNet loss orders them against the order that maximizes expected nDCG, and the gain-normalized target that
   repairs it (after Ravikumar, Tewari and Yang 2011).
5. Cranfield: ListMLE (whole permutation, and only the positions of the relevant documents) trained as the
   article learning-to-rank trained ListNet, on its 30 fold assignments; ListNet read from ../cranfield/data/ltr.json and
   re-run for seed 0 with this script's code as a check.
6. LETOR 4.0 MQ2008, predefined folds: ListNet and the two forms of ListMLE, linear, by stochastic gradient
   descent, 30 seeds; each loss's learning rate is the value of LR_GRID best on fold 1's validation queries with
   seed 0.
7. The worked problems.
8. Added checks (printed after the worked problems): per-query paired randomization tests on Cranfield's first fold
   assignment, the spreads and differences of the medians, the fitted weights, and the two-document minimum.

Every number shown on the page is asserted here and the page is checked to contain it as a whole token (newer
checks also after a stated context on the same line).
Needs ir_datasets and nltk (the repository's .venv Python 3.11). Run from this directory:
    python listwise-losses.py            (about 4 to 6 minutes; --quick skips parts 5 and 6)
Writes data/listwise-losses.json for tools/figures/listwise-losses.py.
"""
import itertools
import json
import math
import random
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "cranfield"))

import rankers as R                                         # noqa: E402
from ltrlib import _token_pattern                           # noqa: E402

PAGE = HERE.parents[2] / "app" / "content" / "library" / "listwise-losses.md"
section = PAGE.read_text(encoding="utf-8") if PAGE.exists() else ""
missing = []
DRAFT = "--draft" in sys.argv
QUICK = "--quick" in sys.argv
T0 = time.time()


def mean(xs):
    """Mean by math.fsum (the built-in sum differs between Python 3.11 and 3.12+)."""
    xs = [float(v) for v in xs]
    return math.fsum(xs) / len(xs)


def on_page(shown, ctx=None, near=400):
    """True if `shown` is on the page as a whole token (not part of a longer number), and, when `ctx` is given,
    with `ctx` earlier on the same line and at most `near` characters before it."""
    pat = _token_pattern(shown)
    for line in section.split("\n"):
        for m in pat.finditer(line):
            if ctx is None or ctx in line[max(0, m.start() - near):m.start()]:
                return True
    return False


def chk(value, shown, ctx=None):
    """Assert that value, rounded half up as the page rounds it, is the string shown, and that the page shows it
    as a whole token (after the context `ctx` on the same line, when one is given)."""
    places = len(shown.split(".")[1]) if "." in shown else 0
    txt = shown.replace("−", "-")
    got = f"{float(R.half_up(abs(value), places)) * (-1 if value < 0 else 1):,.{places}f}"
    if float(got.replace(",", "")) == 0:
        got = got.replace("-", "")
    if DRAFT and got != txt:
        print(f"      DRAFT: computed {got}, written {txt}")
        return
    assert got == txt, (got, shown)
    if section and not on_page(shown, ctx):                  # the token pattern accepts either minus sign
        missing.append(shown if ctx is None else f"{shown} after {ctx!r}")


def pl(perm, s):
    """Plackett-Luce probability of the permutation perm (document indices, first position first) under scores s."""
    out = 1.0
    for j in range(len(perm)):
        out *= math.exp(s[perm[j]]) / math.fsum(math.exp(s[k]) for k in perm[j:])
    return out


def softmax(v):
    z = math.fsum(math.exp(x) for x in v)
    return [math.exp(x) / z for x in v]


out = {}
print("== 1. The Plackett-Luce model")
S3 = [2.0, 1.0, 0.0]
names = "abc"
probs = {p: pl(p, S3) for p in itertools.permutations(range(3))}
for p, v in probs.items():
    print("  ", "".join(names[i] for i in p), f"{v:.4f}")
shown_p = {(0, 1, 2): "0.4863", (0, 2, 1): "0.1789", (1, 0, 2): "0.2156", (1, 2, 0): "0.0292", (2, 0, 1): "0.0658",
           (2, 1, 0): "0.0242"}
for p, s in shown_p.items():
    chk(probs[p], s)
assert abs(math.fsum(probs.values()) - 1) < 1e-12
top1 = [math.fsum(v for p, v in probs.items() if p[0] == j) for j in range(3)]
print("   top one probabilities:", [round(v, 4) for v in top1])
assert np.allclose(top1, softmax(S3))
for v, s in zip(top1, ("0.6652", "0.2447", "0.0900")):
    chk(v, s)
chk(math.exp(2) + math.e + 1, "11.107")
chk(math.exp(2), "7.389")
chk(math.e, "2.718")
chk(1 / (math.exp(2) + 1), "0.1192")
chk(math.e / (math.e + 1), "0.7311")
chk(math.exp(2) / (math.exp(2) + 1), "0.8808")
chk(1 / (math.e + 1), "0.2689")
# a pairwise marginal: P(b before c) = e^1/(e^1 + e^0), whatever a's score
pbc = math.fsum(v for p, v in probs.items() if p.index(1) < p.index(2))
assert abs(pbc - math.e / (math.e + 1)) < 1e-12
rnd = random.Random(2007)
for _ in range(300):
    n = rnd.randint(2, 6)
    s = [rnd.gauss(0, 1.5) for _ in range(n)]
    allp = {p: pl(p, s) for p in itertools.permutations(range(n))}
    assert abs(math.fsum(allp.values()) - 1) < 1e-10
    k = rnd.randint(1, n)
    head = tuple(rnd.sample(range(n), k))
    marg = math.fsum(v for p, v in allp.items() if p[:k] == head)
    rest = [i for i in range(n) if i not in head]
    prod = 1.0
    for j in range(k):
        prod *= math.exp(s[head[j]]) / math.fsum(math.exp(s[i]) for i in list(head[j:]) + rest)
    assert abs(marg - prod) < 1e-10                                         # top k probability
    order = tuple(sorted(range(n), key=lambda i: -s[i]))
    assert max(allp, key=allp.get) == order and min(allp, key=allp.get) == order[::-1]
    i, j = rnd.sample(range(n), 2)                                          # pairwise marginal: Luce's choice rule
    pij = math.fsum(v for p, v in allp.items() if p.index(i) < p.index(j))
    assert abs(pij - math.exp(s[i]) / (math.exp(s[i]) + math.exp(s[j]))) < 1e-10
print("checked on 300 random score lists: total 1, top k probability, most and least probable order, pairwise marginal")

print("\n== 2. ListNet")
Y3 = [1.0, 0.0, 0.0]
py, ps = softmax(Y3), softmax(S3)
ce = -math.fsum(a * math.log(b) for a, b in zip(py, ps))
print(f"top one cross entropy {ce:.4f}; gradient P_s - P_y {[round(a - b, 4) for a, b in zip(ps, py)]}")
chk(ce, "1.043")
for v, s in zip([a - b for a, b in zip(ps, py)], ("0.0891", "0.0328", "−0.1219")):
    chk(v, s)
for v, s in zip(py, ("0.5761", "0.2119", "0.2119")):
    chk(v, s)
g_ln, l_ln = R.listnet_grad(np.array([S3]), np.array([Y3]), np.ones((1, 3), bool))
assert np.allclose(g_ln[0], [a - b for a, b in zip(ps, py)]) and abs(l_ln[0] - ce) < 1e-12
# permutation-level cross entropy on three documents (all six permutations)
py_perm = {p: pl(p, Y3) for p in probs}
ce_perm = -math.fsum(py_perm[p] * math.log(probs[p]) for p in probs)
ent_perm = -math.fsum(v * math.log(v) for v in py_perm.values())
print(f"permutation-level cross entropy {ce_perm:.4f} (its minimum, the entropy of the target, {ent_perm:.4f}); "
      f"target probabilities {[round(v, 4) for v in py_perm.values()]}")
chk(ce_perm, "1.776")
chk(ent_perm, "1.621")
chk(py_perm[(0, 1, 2)], "0.2881")
chk(py_perm[(1, 0, 2)], "0.1549")
chk(math.factorial(10), "3,628,800")
# two documents with labels (y1, y2): the loss as a function of d = s1 - s2 is minimized at d = y1 - y2
for y1, y2 in ((1.0, 0.0), (2.0, 0.0), (4.0, 1.0)):
    f = lambda d: R.listnet_grad(np.array([[d, 0.0]]), np.array([[y1, y2]]), np.ones((1, 2), bool))[1][0]   # noqa: E731
    grid = [i / 100 for i in range(-800, 801)]
    best = min(grid, key=f)
    assert abs(best - (y1 - y2)) < 1e-9
two = {d: R.listnet_grad(np.array([[d, 0.0]]), np.array([[1.0, 0.0]]), np.ones((1, 2), bool))[1][0] for d in (1.0, 5.0)}
print(f"two documents, labels (1, 0): loss at d = 1 {two[1.0]:.4f}, at d = 5 {two[5.0]:.4f}")
chk(two[1.0], "0.5822")
chk(two[5.0], "1.3514")

print("\n== 3. ListMLE")
m3 = np.ones((1, 3), bool)
for perm, shown in (((0, 1, 2), ("0.7209", "−0.3348", "−0.0242", "0.3590")), ((2, 1, 0), ("3.7209", "1.3963", "−0.4863", "−0.9100"))):
    g, l = R.listmle_grad(np.array([S3]), np.array([perm]), m3)
    assert abs(l[0] + math.log(probs[perm])) < 1e-12
    print(f"   permutation {''.join(names[i] for i in perm)}: loss {l[0]:.4f}, gradient {g[0].round(4).tolist()}")
    chk(l[0], shown[0])
    for v, s in zip(g[0], shown[1:]):
        chk(v, s)
    assert abs(g[0].sum()) < 1e-12
chk(math.log(11.107), "2.4076")
chk(math.log(math.e + 1), "1.3133")
chk(math.e / (math.e + 1) + top1[1] - 1, "−0.0242")
# six candidates of query 185: labels 2, 3, 3, 0, 3, 2 in BM25 order; all scores 0
SIX = [2.0, 3.0, 3.0, 0.0, 3.0, 2.0]
m6 = np.ones((1, 6), bool)
perm6 = R.label_permutation(np.array([SIX]), m6)                              # ties in list order
assert perm6[0].tolist() == [1, 2, 4, 0, 5, 3]
g6, l6 = R.listmle_grad(np.zeros((1, 6)), perm6, m6)
print(f"   six candidates, scores 0: loss {l6[0]:.4f} = log 720 = {math.log(720):.4f}; gradient {g6[0].round(4).tolist()}")
assert abs(l6[0] - math.log(720)) < 1e-12
chk(l6[0], "6.5793")
for v, s in zip(g6[0], ("−0.0500", "−0.8333", "−0.6333", "1.4500", "−0.3833", "0.4500")):
    chk(v, s)
n_perfect = math.factorial(3) * math.factorial(2)
assert n_perfect == 12 and (not section or "Twelve orderings are consistent with those grades" in section)
g6k, l6k = R.listmle_grad(np.zeros((1, 6)), perm6, m6, length=np.array([5]))
assert abs(l6k[0] - l6[0]) < 1e-12 and np.allclose(g6k, g6)                   # the last factor is always 1
npos6 = sum(g > 0 for g in SIX)
assert npos6 == 5                                     # R = 5 of 6: stopping after the relevant ones changes nothing
chk(npos6, "5", ctx="five of the six abstracts have positive gain, so $R =")
g6r, l6r = R.listmle_grad(np.zeros((1, 6)), perm6, m6, length=np.array([3]))
print(f"   first three positions only: loss {l6r[0]:.4f} = log 120 = {math.log(120):.4f}; gradient {g6r[0].round(4).tolist()}")
chk(l6r[0], "4.7875")
for v, s in zip(g6r[0], ("0.6167", "−0.8333", "−0.6333", "0.6167", "−0.3833", "0.6167")):
    chk(v, s)
# two documents: ListMLE is RankNet's loss with sigma = 1
for d in (-2.0, -0.3, 0.0, 1.0, 3.3):
    l2 = R.listmle_grad(np.array([[d, 0.0]]), np.array([[0, 1]]), np.ones((1, 2), bool))[1][0]
    assert abs(l2 - math.log(1 + math.exp(-d))) < 1e-12
# convexity on random segments (both forms), and of the ListNet loss
rng = np.random.default_rng(3)
for _ in range(300):
    a, b = rng.normal(size=(1, 6)) * 2, rng.normal(size=(1, 6)) * 2
    for fn in (lambda z: R.listmle_grad(z, perm6, m6)[1][0], lambda z: R.listmle_grad(z, perm6, m6, np.array([3]))[1][0],
               lambda z: R.listnet_grad(z, np.array([SIX]), m6)[1][0]):
        assert fn((a + b) / 2) <= (fn(a) + fn(b)) / 2 + 1e-12
print("two-document ListMLE equals log(1 + exp(-d)); midpoint convexity holds on 300 random segments")

print("\n== 4. Consistency: an explicit example")
# Two documents A and B for one query. With probability p the labels are (A, B) = (1, 0); otherwise (0, 2).
p = 0.55
d2 = 1 / math.log2(3)
gain = lambda y: 2.0 ** y - 1                                                 # noqa: E731
cases = [(p, (1.0, 0.0)), (1 - p, (0.0, 2.0))]
exp_soft = [math.fsum(pr * softmax(list(y))[i] for pr, y in cases) for i in range(2)]
exp_norm = [math.fsum(pr * gain(y[i]) / max(gain(y[0]), gain(y[1])) for pr, y in cases) for i in range(2)]
ndcg_a_first = math.fsum(pr * (gain(y[0]) + gain(y[1]) * d2) / max(gain(y[0]), gain(y[1])) for pr, y in cases)
ndcg_b_first = math.fsum(pr * (gain(y[1]) + gain(y[0]) * d2) / max(gain(y[0]), gain(y[1])) for pr, y in cases)
print(f"expected softmax of the labels: A {exp_soft[0]:.4f}, B {exp_soft[1]:.4f}; expected normalized gain: A {exp_norm[0]:.2f}, "
      f"B {exp_norm[1]:.2f}; expected nDCG: A first {ndcg_a_first:.4f}, B first {ndcg_b_first:.4f}")
chk(exp_soft[0], "0.4557")
chk(exp_soft[1], "0.5443")
chk(ndcg_a_first, "0.8339")
chk(ndcg_b_first, "0.7970")
chk(d2, "0.6309")
assert exp_soft[1] > exp_soft[0] and ndcg_a_first > ndcg_b_first
# the minimizer of the expected ListNet loss has s_A - s_B = log(exp_soft[0] / exp_soft[1]) < 0
dstar = math.log(exp_soft[0] / exp_soft[1])
exp_loss = lambda d: math.fsum(pr * R.listnet_grad(np.array([[d, 0.0]]), np.array([list(y)]), np.ones((1, 2), bool))[1][0]   # noqa: E731
                               for pr, y in cases)
grid = [i / 1000 for i in range(-3000, 3001)]
assert abs(min(grid, key=exp_loss) - dstar) < 1e-3 and dstar < 0
print(f"minimizer of the expected ListNet loss: s_A - s_B = {dstar:.4f}")
chk(dstar, "−0.1776")
# ListMLE on the same distribution: expected loss p log(1 + e^-d) + (1 - p) log(1 + e^d), minimized where sigmoid(d) = p
dmle = math.log(p / (1 - p))
assert abs(min(grid, key=lambda d: p * math.log(1 + math.exp(-d)) + (1 - p) * math.log(1 + math.exp(d))) - dmle) < 1e-3
chk(dmle, "0.2007")
out["consistency"] = {"p": p, "exp_soft": exp_soft, "ndcg": [ndcg_a_first, ndcg_b_first]}

if not QUICK:
    print("\n== 5. Cranfield, 30 fold assignments")
    import ltr_example as L
    from cranexp import qrels, ap, ndcg as cran_ndcg          # their means here use this script's mean (math.fsum)
    data = L.build()
    qids = L.qids
    ref = json.loads((HERE.parent / "cranfield" / "data" / "ltr.json").read_text(encoding="utf-8"))
    assert data["185"]["y"][:6].tolist() == SIX
    # among the 100 candidates of a query the nonrelevant ones are the great majority (the restricted ListMLE drops
    # most factors): the share of candidates with gain 0, over the queries used in training (some relevant one)
    share0 = mean([float((data[q]["y"] == 0).mean()) for q in qids if data[q]["y"].max() > 0])
    print(f"   share of the 100 candidates with gain 0, mean over queries with a relevant candidate: {share0:.3f}")
    assert share0 > 0.9

    def evalq(q, s):
        order = sorted(range(len(s)), key=lambda i: (-s[i], i))
        r = [data[q]["docs"][i] for i in order] + data[q]["rest"]
        return ap(r, qrels[q]), cran_ndcg(r, qrels[q])

    def train(method, X, y, mask, rng, iters=300, lr=0.5, l2=1e-3, trace=None):
        """Batch gradient descent as ltr_example.train: the gradient is averaged over the training queries."""
        w = np.zeros(X.shape[2])
        perm = R.label_permutation(y, mask, rng)
        npos = ((y > 0) & mask).sum(axis=1)
        scale = {"listnet": 1.0, "listmle": 0.02, "listmle-top": 0.1}[method]
        for _ in range(iters):
            s = X @ w
            if method == "listnet":
                gs, ls = R.listnet_grad(s, y, mask)
            elif method == "listmle":
                gs, ls = R.listmle_grad(s, perm, mask)
            else:
                gs, ls = R.listmle_grad(s, perm, mask, npos)
            if trace is not None:
                trace.append(float(ls.mean()))
            w -= lr * scale * np.einsum("qn,qnm->m", gs, X) / len(X) + lr * l2 * w
        return w

    def cv(method, seed):
        sh = qids[:]
        random.Random(seed).shuffle(sh)
        rng = np.random.default_rng(seed)
        per = {}
        for f in range(5):
            test = sh[f::5]
            ts = set(test)
            tr = [x for x in sh if x not in ts and data[x]["y"].max() > 0]
            X, y, mask = R.pad([(data[q]["X"], data[q]["y"]) for q in tr])
            w = train(method, X, y, mask, rng)
            for q in test:
                per[q] = evalq(q, data[q]["X"] @ w)
        return mean([per[q][0] for q in qids]), mean([per[q][1] for q in qids])

    mine = cv("listnet", 0)
    print(f"   ListNet, seed 0, this script: MAP {mine[0]:.5f} nDCG@10 {mine[1]:.5f}; overview: {ref['runs']['listnet'][0]}")
    assert abs(mine[0] - ref["runs"]["listnet"][0][0]) < 2e-5 and abs(mine[1] - ref["runs"]["listnet"][0][1]) < 2e-5
    out["cranfield"] = {}
    shown_cr = {"listmle": ("0.315", "0.314", "0.315", "0.382", "0.381", "0.383"),
                "listmle-top": ("0.311", "0.310", "0.312", "0.379", "0.379", "0.380")}
    runs = {}
    for method in ("listmle", "listmle-top"):
        runs[method] = [cv(method, seed) for seed in range(30)]
        m = R.median_iqr([a for a, _ in runs[method]])
        n = R.median_iqr([b for _, b in runs[method]])
        print(f"   {method:12s} MAP {m[0]:.4f} ({m[1]:.4f} to {m[2]:.4f})  nDCG@10 {n[0]:.4f} ({n[1]:.4f} to {n[2]:.4f})"
              f"  ({time.time() - T0:.0f} s)", flush=True)
        for v, s in zip(m + n, shown_cr[method]):
            chk(v, s)
        out["cranfield"][method] = {"map": list(m), "ndcg": list(n), "runs": runs[method]}
    m = R.median_iqr([a for a, _ in ref["runs"]["listnet"]])
    n = R.median_iqr([b for _, b in ref["runs"]["listnet"]])
    print(f"   ListNet (overview) MAP {m[0]:.4f} ({m[1]:.4f} to {m[2]:.4f})  nDCG@10 {n[0]:.4f} ({n[1]:.4f} to {n[2]:.4f})")
    for v, s in zip(m + n, ("0.315", "0.315", "0.316", "0.385", "0.384", "0.386")):
        chk(v, s)
    out["cranfield"]["listnet"] = {"map": list(m), "ndcg": list(n)}
    oc = out["cranfield"]
    assert oc["listmle-top"]["ndcg"][2] < oc["listmle"]["ndcg"][1] and oc["listmle"]["ndcg"][2] < oc["listnet"]["ndcg"][1]
    assert max(oc[k]["map"][0] for k in oc) - min(oc[k]["map"][0] for k in oc) < 0.0045
    assert max(oc[k]["ndcg"][0] for k in oc) - min(oc[k]["ndcg"][0] for k in oc) < 0.0065
    # the same fold assignment (seed) for every loss: in how many of the 30 does one loss beat another in nDCG@10?
    ln_runs = ref["runs"]["listnet"]
    assert len(ln_runs) == len(runs["listmle"]) == len(runs["listmle-top"]) == 30
    paired = {
        ("listnet", "listmle"): sum(a[1] > b[1] for a, b in zip(ln_runs, runs["listmle"])),
        ("listmle", "listmle-top"): sum(a[1] > b[1] for a, b in zip(runs["listmle"], runs["listmle-top"])),
        ("listnet", "listmle-top"): sum(a[1] > b[1] for a, b in zip(ln_runs, runs["listmle-top"]))}
    print("   fold assignments of 30 in which the first loss has the higher nDCG@10:", paired)
    chk(paired[("listnet", "listmle")], "26", ctx="ListNet had a higher nDCG@10 than the whole-ordering likelihood in")
    chk(paired[("listmle", "listmle-top")], "28", ctx="the whole-ordering likelihood higher than the restricted form in")
    chk(paired[("listnet", "listmle-top")], "30", ctx="and ListNet higher than the restricted form in")
    out["cranfield"]["paired"] = {f"{a} > {b}": v for (a, b), v in paired.items()}
    # weights on all queries, to compare the losses' solutions
    Xa, ya, ma = R.pad([(data[q]["X"], data[q]["y"]) for q in qids if data[q]["y"].max() > 0])
    for method in ("listnet", "listmle", "listmle-top"):
        tr_loss = []
        w = train(method, Xa, ya, ma, np.random.default_rng(0), trace=tr_loss)
        print(f"   {method:12s} weights on all queries:", ", ".join(f"{nm} {v:+.2f}" for nm, v in zip(L.FEATURES, w)))
        print(f"      mean loss per query at iterations 1, 100, 200, 300: {tr_loss[0]:.4f}, {tr_loss[99]:.4f}, "
              f"{tr_loss[199]:.4f}, {tr_loss[299]:.4f}")
        assert all(b <= a + 1e-9 for a, b in zip(tr_loss, tr_loss[1:]))             # the loss never rises
        assert (tr_loss[199] - tr_loss[299]) < 0.002 * tr_loss[299]                 # and has levelled off
        shown_fit = {"listnet": ("4.605", "4.464", "0.88", "0.75"), "listmle": ("363.74", "363.33", "0.22", "0.11"),
                     "listmle-top": ("23.37", "19.39", "1.95", "1.34")}[method]
        chk(tr_loss[0], shown_fit[0])
        chk(tr_loss[299], shown_fit[1])
        chk(w[4], shown_fit[2])                                                     # title BM25
        chk(w[0], shown_fit[3])                                                     # BM25
        if method == "listmle":
            assert abs(tr_loss[0] - math.lgamma(101)) < 1e-9 and np.abs(w).max() < 0.25
            chk(100 * (tr_loss[0] - tr_loss[299]) / tr_loss[0], "0.11")
        out["cranfield"][method]["weights"] = w.tolist()

    print("\n== 6. LETOR 4.0 MQ2008, predefined folds")
    import letor
    dl = letor.load()
    groups = letor.by_query(dl)

    def padq(qs):
        return R.pad([(dl["X"][groups[q]], dl["y"][groups[q]].astype(float)) for q in qs])

    def score(nd):
        return float(np.nanmean(nd))

    folds = [tuple(padq(part) for part in letor.fold(k)) for k in range(1, 6)]
    LR_GRID = (0.01, 0.03, 0.1, 0.3, 1.0, 3.0)      # learning rates tried, chosen below
    LR = {}
    EPOCHS, BATCH = 40, 16

    def sgd(method, seed, lr=None, only=None):
        """Mean test nDCG@10 over the folds (or the folds listed in `only`); each fold keeps the pass with the best
        validation nDCG@10. Returns (mean test value, list of best validation values)."""
        res, vals = [], []
        for k, ((Xt, yt, mt), (Xv, yv, mv), (Xe, ye, me)) in enumerate(folds, 1):
            if only is not None and k not in only:
                continue
            rng = np.random.default_rng(seed)
            w = np.zeros(Xt.shape[2])
            perm = R.label_permutation(yt, mt, rng)
            npos = ((yt > 0) & mt).sum(axis=1)
            gv, ge = 2.0 ** yv - 1, 2.0 ** ye - 1
            best = (-1.0, 0.0)
            for ep in range(EPOCHS):
                order = rng.permutation(len(Xt))
                for a in range(0, len(order), BATCH):
                    b = order[a:a + BATCH]
                    s = Xt[b] @ w
                    if method == "listnet":
                        gs = R.listnet_grad(s, yt[b], mt[b])[0]
                    elif method == "listmle":
                        gs = R.listmle_grad(s, perm[b], mt[b])[0]
                    else:
                        gs = R.listmle_grad(s, perm[b], mt[b], npos[b])[0]
                    w -= (lr or LR[method]) * np.einsum("qn,qnm->m", gs, Xt[b]) / len(b)
                v = score(R.ndcg(Xv @ w, gv, mv))
                if v > best[0]:
                    best = (v, score(R.ndcg(Xe @ w, ge, me)))
            res.append(best[1])
            vals.append(best[0])
        return mean(res), vals

    # each loss's learning rate: the value of LR_GRID with the best validation nDCG@10 on fold 1, one seed (0);
    # the test parts are not used
    with np.errstate(invalid="ignore", over="ignore"):       # the largest rates can diverge for ListMLE
        for method in ("listnet", "listmle", "listmle-top"):
            sel = {lr: sgd(method, 0, lr=lr, only=(1,))[1][0] for lr in LR_GRID}
            LR[method] = max(LR_GRID, key=lambda lr: sel[lr])
            print(f"   learning rate for {method}: {LR[method]} (fold 1 validation nDCG@10: "
                  + ", ".join(f"{lr} {v:.4f}" for lr, v in sel.items()) + ")", flush=True)
    assert LR == {"listnet": 0.3, "listmle": 0.03, "listmle-top": 0.3}
    chk(LR["listnet"], "0.3", ctx="so no test query played a part:")
    chk(LR["listmle"], "0.03", ctx="0.3 for ListNet,")
    chk(LR["listmle-top"], "0.3", ctx="0.03 for ListMLE on the whole ordering and")

    out["mq2008"] = {"lr": LR}
    chk(len(groups), "784")
    chk(len(dl["y"]), "15,211")
    chk(100 * float((dl["y"] == 0).mean()), "81")
    shown_mq = {"listnet": ("0.696", "0.695", "0.698"), "listmle": ("0.689", "0.686", "0.694"),
                "listmle-top": ("0.698", "0.696", "0.702")}
    for method in ("listnet", "listmle", "listmle-top"):
        vals = [sgd(method, seed)[0] for seed in range(30)]
        med = R.median_iqr(vals)
        print(f"   linear {method:12s} mean over folds, median of 30 seeds {med[0]:.4f} ({med[1]:.4f} to {med[2]:.4f})"
              f"  ({time.time() - T0:.0f} s)", flush=True)
        for v, s in zip(med, shown_mq[method]):
            chk(v, s)
        out["mq2008"][method] = {"median": list(med), "runs": vals}

print("\n== 7. Worked problems")
# Problem 1: scores (1, 0, 0): probabilities of permutations and of "a first"
S1 = [1.0, 0.0, 0.0]
pp = {p: pl(p, S1) for p in itertools.permutations(range(3))}
print("P1:", {"".join(names[i] for i in p): round(v, 4) for p, v in pp.items()})
chk(pp[(0, 1, 2)], "0.2881")
chk(pp[(1, 0, 2)], "0.1549")
chk(pp[(1, 2, 0)], "0.0570")
chk(math.e + 2, "4.718")
assert abs(pp[(0, 1, 2)] - (math.e / (math.e + 2)) / 2) < 1e-12
assert abs(pp[(1, 2, 0)] - (1 / (math.e + 2)) / (math.e + 1)) < 1e-12
assert abs(2 * pp[(0, 1, 2)] + 2 * pp[(1, 0, 2)] + 2 * pp[(1, 2, 0)] - 1) < 1e-12
# Problem 2: ListMLE loss and gradient for scores (0.5, 1.5, 0) and permutation a, b, c
S2 = [0.5, 1.5, 0.0]
g2, l2 = R.listmle_grad(np.array([S2]), np.array([[0, 1, 2]]), m3)
z1 = math.exp(0.5) + math.exp(1.5) + 1
z2 = math.exp(1.5) + 1
print(f"P2: Z1 {z1:.4f} Z2 {z2:.4f} loss {l2[0]:.4f} gradient {g2[0].round(4).tolist()}")
chk(z1, "7.1304")
chk(z2, "5.4817")
chk(math.log(z1), "1.9644")
chk(math.log(z2), "1.7014")
chk(l2[0], "1.6658")
assert abs(l2[0] - (math.log(z1) - 0.5 + math.log(z2) - 1.5)) < 1e-12
for v, s in zip(g2[0], ("−0.7688", "0.4461", "0.3227")):
    chk(v, s)
chk(math.exp(0.5) / z1, "0.2312")
chk(math.exp(1.5) / z1, "0.6285")
chk(math.exp(1.5) / z2, "0.8176")
chk(1 / z1, "0.1402")
chk(1 / z2, "0.1824")
# Problem 3: top one target for labels (2, 0, 0) against (1, 0, 0), same scores (2, 1, 0)
py2 = softmax([2.0, 0.0, 0.0])
ce2 = -math.fsum(a * math.log(b) for a, b in zip(py2, ps))
ent2 = -math.fsum(a * math.log(a) for a in py2)
ent1 = -math.fsum(a * math.log(a) for a in py)
print(f"P3: target {[round(v, 4) for v in py2]}, loss {ce2:.4f}, minimum {ent2:.4f}; labels (1,0,0): loss {ce:.4f}, minimum {ent1:.4f}")
for v, s in zip(py2, ("0.7870", "0.1065", "0.1065")):
    chk(v, s)
chk(ce2, "0.727")
chk(ent2, "0.666")
chk(ent1, "0.975")
chk(ce - ent1, "0.068")
chk(ce2 - ent2, "0.062")
# Problem 4: top two probability of (b, a) under scores (2, 1, 0) = P(bac)
chk(probs[(1, 0, 2)], "0.2156")
assert abs(probs[(1, 0, 2)] - top1[1] * math.exp(2) / (math.exp(2) + 1)) < 1e-12
if not QUICK:
    om = out["mq2008"]
    assert om["listmle"]["median"][2] < om["listnet"]["median"][1] and om["listmle"]["median"][2] < om["listmle-top"]["median"][1]
    assert om["listnet"]["median"][2] > om["listmle-top"]["median"][1]              # these two overlap
if not QUICK:
    print("\n== 8. Added checks")
    from ltrlib import randtest

    def cv_per_query(method, seed):
        """cv() above, returning (AP, nDCG@10) for each query instead of the means."""
        sh = qids[:]
        random.Random(seed).shuffle(sh)
        rng = np.random.default_rng(seed)
        per = {}
        for f in range(5):
            test = sh[f::5]
            ts = set(test)
            tr = [x for x in sh if x not in ts and data[x]["y"].max() > 0]
            X, y, mask = R.pad([(data[q]["X"], data[q]["y"]) for q in tr])
            w = train(method, X, y, mask, rng)
            for q in test:
                per[q] = evalq(q, data[q]["X"] @ w)
        return per

    PQ = {m: cv_per_query(m, 0) for m in ("listnet", "listmle", "listmle-top")}
    for m in PQ:                                                             # the same runs as cv(m, 0)
        assert abs(mean([PQ[m][q][1] for q in qids]) - (mine[1] if m == "listnet" else runs[m][0][1])) < 1e-12
    shown_pq = {("listnet", "listmle"): ("0.80", "53", "63"), ("listmle", "listmle-top"): ("0.49", None, None),
                ("listnet", "listmle-top"): ("0.28", None, None)}
    out["cranfield"]["per_query_seed0"] = {}
    for (a, b), shown in shown_pq.items():
        res = {}
        for k, nm in ((0, "AP"), (1, "nDCG@10")):
            x = [PQ[a][q][k] for q in qids]
            y = [PQ[b][q][k] for q in qids]
            hi, lo = sum(u > v for u, v in zip(x, y)), sum(u < v for u, v in zip(x, y))
            pv = randtest(x, y)
            print(f"   fold assignment 0, {a} vs {b}, {nm}: mean difference {mean(x) - mean(y):+.4f}; {a} higher on {hi} "
                  f"queries, lower on {lo}; paired randomization p = {pv:.3f}")
            res[nm] = {"diff": mean(x) - mean(y), "higher": hi, "lower": lo, "p": pv}
            assert pv > 0.05                                                  # no difference significant across queries
        chk(res["nDCG@10"]["p"], shown[0], ctx="p = ")
        if shown[1]:
            chk(res["nDCG@10"]["higher"], shown[1], ctx="whole-ordering likelihood on")
            chk(res["nDCG@10"]["lower"], shown[2], ctx="queries and below it on")
        out["cranfield"]["per_query_seed0"][f"{a} > {b}"] = res
    # spreads of the medians; "under 0.01" in median nDCG@10 on both collections
    sp_map = max(oc[k]["map"][0] for k in ("listnet", "listmle", "listmle-top")) - min(oc[k]["map"][0] for k in ("listnet", "listmle", "listmle-top"))
    sp_cr = max(oc[k]["ndcg"][0] for k in ("listnet", "listmle", "listmle-top")) - min(oc[k]["ndcg"][0] for k in ("listnet", "listmle", "listmle-top"))
    sp_mq = max(om[k]["median"][0] for k in ("listnet", "listmle", "listmle-top")) - min(om[k]["median"][0] for k in ("listnet", "listmle", "listmle-top"))
    print(f"   spread of the medians: Cranfield MAP {sp_map:.4f}, nDCG@10 {sp_cr:.4f}; MQ2008 nDCG@10 {sp_mq:.4f}")
    chk(sp_map, "0.004", ctx="within about")
    chk(sp_cr, "0.006", ctx="median MAP and")
    assert sp_cr < 0.01 and sp_mq < 0.01 and on_page("0.01", ctx="differed by under")
    chk(om["listnet"]["median"][0] - om["listmle"]["median"][0], "0.007", ctx="lower by about")
    chk(om["listmle-top"]["median"][0] - om["listmle"]["median"][0], "0.009", ctx="lower by about 0.007 to")
    assert om["listmle"]["median"][2] < min(om["listnet"]["median"][1], om["listmle-top"]["median"][1])
    # "some 95 nonrelevant abstracts per query": the mean share of gain-0 candidates, 0.949
    assert round(100 * share0) == 95 and on_page("95", ctx="some")
    # the fitted weights: title BM25 (column 4) the largest in size in all three fits; ListNet's second BM25;
    # the restricted fit's the largest of the three; the whole-ordering fit's at most 0.25
    W = {m: np.array(oc[m]["weights"]) for m in ("listnet", "listmle", "listmle-top")}
    for m, w in W.items():
        assert int(np.argmax(np.abs(w))) == 4
    assert int(np.argsort(-np.abs(W["listnet"]))[1]) == 0
    assert np.abs(W["listmle-top"]).max() > max(np.abs(W["listnet"]).max(), np.abs(W["listmle"]).max())
    assert np.abs(W["listmle"]).max() < 0.25
    # the seed-0 ListNet check agrees to the five decimals printed
    assert f"{mine[0]:.5f}" == f"{ref['runs']['listnet'][0][0]:.5f}" and f"{mine[1]:.5f}" == f"{ref['runs']['listnet'][0][1]:.5f}"
    print("   added checks: per-query tests, spreads, weights, seed-0 agreement")
# the two-document minimum of ListNet equals the entropy of the target softmax(1, 0)
ent_two = -math.fsum(v * math.log(v) for v in softmax([1.0, 0.0]))
assert abs(ent_two - two[1.0]) < 1e-12
chk(ent_two, "0.5822", ctx="where it equals")
print("checks passed")

d = HERE / "data"
d.mkdir(exist_ok=True)
if not QUICK:
    (d / "listwise-losses.json").write_text(json.dumps(out, indent=0), encoding="utf-8")
if section and missing:
    raise SystemExit(f"numbers not found on the page: {missing}")
if not section:
    print("page not written yet; numbers not checked against it")
