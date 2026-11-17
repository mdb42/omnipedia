"""Numbers for the library article `cross-entropy-and-kl-divergence` (Information Theory unit).

Data: the Tiny Shakespeare text (infotheory.shakespeare()); "training split" is the first 90% of the
characters and "validation split" the rest, as in the language model walkthrough.
Every number the article shows is recomputed here, asserted, and searched for on the page.

Sections
  1. Cross-entropy of three single-character models; the identity H(p, q) = H(p) + D(p || q)
  2. Gibbs' inequality and the lemma, checked on seeded random distributions
  3. The loss as average negative log-likelihood; models with context; held-out text
  4. Asymmetry, the triangle inequality, and the two directions on uniform-on-a-subset models
  5. Log-sum inequality, merging, convexity, additivity (seeded random checks and the text)
  6. Chi-square bounds and the Fisher information limit
  7. Worked problems (Problem 3 includes two seeded experiments on why the validation floor is low:
     30 random samples of training pairs, seeds 0..29, and 30 random nine-way partitions, seeds 0..29)

Writes data/cross-entropy-and-kl-divergence.json for tools/figures/cross-entropy-and-kl-divergence.py.

Run (system Python 3.13 or the repository environment, 3.11; standard library only; about one minute):
    python tools/experiments/statistics/cross-entropy-and-kl-divergence.py
"""
import json
import math
import random
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import infotheory as it  # noqa: E402

page = it.Page('cross-entropy-and-kl-divergence')
chk = page.chk
E = math.e
close = lambda a, b, tol=1e-9: abs(a - b) <= tol  # noqa: E731

text = it.shakespeare()
n = len(text)
uni = Counter(text)
V = len(uni)
ntr = int(0.9 * n)
tr, va = text[:ntr], text[ntr:]
ut, uv = Counter(tr), Counter(va)
unif = {c: 1 for c in uni}
assert (n, V, ntr, len(va), len(ut), len(uv)) == (1115394, 65, 1003854, 111540, 65, 61)

# ---------------------------------------------------------------- 1. three models of one character
print('== 1. Cross-entropy of three models')
Hp = it.entropy(uni, E)
ce_u, ce_tr = it.cross_entropy(uni, unif, E), it.cross_entropy(uni, ut, E)
chk(ce_u, '4.1744'); chk(ce_u, '4.17'); chk(ce_tr, '3.3129'); chk(Hp, '3.3128'); chk(Hp, '3.31')
assert close(ce_u, math.log(65), 1e-12)
chk(it.kl(uni, unif, E), '0.8616'); chk(it.kl(uni, ut, E), '0.0001')
for q in (unif, ut, uni):          # the identity, with D summed term by term
    assert close(it.cross_entropy(uni, q, E), Hp + it.kl(uni, q, E), 1e-12)
assert close(it.cross_entropy(uni, uni, E), Hp, 1e-12)
print(f'  uniform {ce_u:.6f}, training shares {ce_tr:.6f}, own shares {Hp:.6f} nats; D(p||train) {it.kl(uni, ut, E):.6f}')

# ---------------------------------------------------------------- 2. Gibbs' inequality
print('== 2. Gibbs inequality on random distributions')
rnd = random.Random(1948)
assert all(math.log(x) <= x - 1 for x in (rnd.uniform(1e-9, 50) for _ in range(20000)))
assert math.log(1.0) == 0.0


def rand_dist(k, zeros=False):
    w = [rnd.randint(0 if zeros else 1, 9) for _ in range(k)]
    if sum(w) == 0:
        w[0] = 1
    return w


smallest = math.inf
for _ in range(20000):
    k = rnd.randint(2, 8)
    p, q = rand_dist(k, zeros=True), rand_dist(k)
    d = it.kl(p, q, E)
    same = [x * sum(q) for x in p] == [x * sum(p) for x in q]
    assert d >= -1e-15 and (d < 1e-15) == same
    if not same:
        smallest = min(smallest, d)
    # sub-probability q: scale q down by a factor c < 1; D grows by -ln c
    c = rnd.uniform(0.2, 1.0)
    tot = sum(p)
    dsub = math.fsum(x / tot * math.log((x / tot) / (c * y / sum(q))) for x, y in zip(p, q) if x)
    assert dsub >= -1e-15 and close(dsub, d - math.log(c), 1e-9)
print(f'  20,000 pairs: D >= 0, zero exactly when p = q (smallest positive value {smallest:.2e}); sub-probability q checked')

# ---------------------------------------------------------------- 3. the loss is a cross-entropy
print('== 3. Loss = average negative log-likelihood')
# the average of -ln q(x_i) over the file, observation by observation, against H(p-hat, q)
for q in (unif, ut, uni):
    tot = sum(q.values())
    lq = {c: math.log(q[c] / tot) for c in q}
    assert close(-math.fsum(lq[c] for c in text) / n, it.cross_entropy(uni, q, E), 1e-9)
# maximum likelihood = frequencies: no random model beats p-hat
for _ in range(2000):
    q = {c: rnd.random() + 1e-6 for c in uni}
    assert it.cross_entropy(uni, q, E) > Hp
# models with context: the count-based bigram table on the training split
bt = Counter(zip(tr[:-1], tr[1:]))
bv = Counter(zip(va[:-1], va[1:]))
assert (len(bt), len(bv), sum(bv.values())) == (1380, 1030, 111539)
Jt, Jv = it.joint_entropies(bt, E), it.joint_entropies(bv, E)
chk(Jt['HY_X'], '2.4519'); chk(Jt['HY_X'], '2.45'); chk(Jv['HY_X'], '2.3735')
prev = it.marginal(bt, 0)
ntp = sum(bt.values())
floor = -math.fsum(v / ntp * math.log(v / prev[k[0]]) for k, v in sorted(bt.items()))
assert close(floor, Jt['HY_X'], 1e-12)
# a perturbed table is worse than the count table, row by row
for _ in range(200):
    loss = 0.0
    terms = []
    noise = {a: {b: rnd.uniform(0.5, 2.0) for b in uni} for a in prev}
    rowtot = {a: math.fsum(bt.get((a, b), 0) * noise[a][b] + 1e-9 for b in sorted(uni)) for a in prev}
    for (a, b), v in sorted(bt.items()):
        terms.append(v / ntp * math.log((v * noise[a][b] + 1e-9) / rowtot[a]))
    assert -math.fsum(terms) > floor
# held-out text
Hval, ce_val, d_val = it.entropy(uv, E), it.cross_entropy(uv, ut, E), it.kl(uv, ut, E)
chk(ce_val, '3.3473'); chk(Hval, '3.3373'); chk(d_val, '0.0100')
assert close(ce_val, Hval + d_val, 1e-12)
missing = sorted(set(ut) - set(uv))
assert missing == ['$', '&', '3', 'X'] and sum(ut[c] for c in missing) == 143
assert it.cross_entropy(ut, uv, E) == math.inf and it.kl(ut, uv, E) == math.inf
unseen = [k for k in bv if k not in bt]
assert (sum(bv[k] for k in unseen), len(unseen)) == (187, 23)
assert all(k[0] in prev for k in bv)
print(f'  bigram floor on train {Jt["HY_X"]:.6f}; val {ce_val:.6f} = {Hval:.6f} + {d_val:.6f}; unseen pairs at 187 positions')

# ---------------------------------------------------------------- 4. asymmetry and the two directions
print('== 4. Asymmetry; two directions')
d_pu, d_up = it.kl(uni, unif, E), it.kl(unif, uni, E)
chk(d_pu, '0.8616'); chk(d_up, '1.3766'); chk(math.log(n), '13.92')
Db = lambda a, b: it.kl([a, 1 - a], [b, 1 - b], 2)  # noqa: E731
chk(Db(0.5, 0.1), '0.7370'); chk(Db(0.5, 0.25), '0.2075'); chk(Db(0.25, 0.1), '0.1332')
chk(Db(0.5, 0.25) + Db(0.25, 0.1), '0.3407')
assert Db(0.5, 0.1) > 2 * (Db(0.5, 0.25) + Db(0.25, 0.1))
order = [c for c, _ in sorted(uni.items(), key=lambda kv: (-kv[1], kv[0]))]
lnp = {c: math.log(uni[c] / n) for c in uni}


def reverse(A):
    """D(q_A || p) for q_A uniform on the set A, from the closed form; checked against it.kl."""
    k = len(A)
    val = -math.log(k) - math.fsum(lnp[c] for c in sorted(A)) / k
    assert close(val, it.kl({c: 1 for c in A}, uni, E), 1e-9)
    return val


rev = {k: reverse(order[:k]) for k in range(1, 66)}
best = min(rev, key=rev.get)
assert best == 20
assert sorted(order[:20]) == sorted(' \n,' + 'etoahsrnildumywfc') and len('etoahsrnildumywfc') == 17
for k, share, d in ((1, '0.1523', '1.8818'), (5, '0.4060', '0.9890'), (10, '0.6247', '0.5617'), (19, '0.8284', '0.3788'),
                    (20, '0.8424', '0.3747'), (21, '0.8543', '0.3762'), (26, '0.9011', '0.4051'), (65, '1.0000', '1.3766')):
    chk(sum(uni[c] for c in order[:k]) / n, share); chk(rev[k], d)
chk(100 * (1 - sum(uni[c] for c in order[:20]) / n), '15.76')
# for a given size the most frequent characters are best: every other subset of sizes 1, 2, 3 and 64 is worse
for k in (1, 2, 3):
    assert all(reverse(A) >= rev[k] - 1e-12 for A in combinations(order, k))
assert all(reverse([c for c in order if c != x]) >= rev[64] - 1e-12 for x in order)
# forward: finite only for the full alphabet
assert all(it.kl(uni, {c: 1 for c in order[:k]}, E) == math.inf for k in range(1, 65))
assert close(it.kl(uni, {c: 1 for c in order}, E), d_pu, 1e-12)
print(f'  D(p||u) {d_pu:.6f}, D(u||p) {d_up:.6f}; reverse minimum at k = {best}: {rev[best]:.6f} nats')

# ---------------------------------------------------------------- 5. further properties
print('== 5. Log-sum, merging, convexity, additivity')
for _ in range(5000):
    k = rnd.randint(2, 7)
    a = [rnd.randint(0, 9) for _ in range(k)]
    b = [rnd.randint(1, 9) for _ in range(k)]
    A, B = sum(a), sum(b)
    lhs = math.fsum(x * math.log(x / y) for x, y in zip(a, b) if x)
    rhs = A * math.log(A / B) if A else 0.0
    prop = all(x * B == y * A for x, y in zip(a, b))
    assert lhs >= rhs - 1e-12 and (abs(lhs - rhs) < 1e-12) == prop
    # merging: random function onto 3 values
    if A:
        g = [rnd.randint(0, 2) for _ in range(k)]
        pg, qg = [0, 0, 0], [0, 0, 0]
        for x, y, j in zip(a, b, g):
            pg[j] += x; qg[j] += y
        assert it.kl(pg, qg, E) <= it.kl(a, b, E) + 1e-12
    # convexity
    p1, p2, q1, q2 = (rand_dist(k) for _ in range(4))
    lam = rnd.random()
    norm = lambda w: [x / math.fsum(w) for x in w]  # noqa: E731
    mix = lambda u, v: [lam * x + (1 - lam) * y for x, y in zip(norm(u), norm(v))]  # noqa: E731
    assert it.kl(mix(p1, p2), mix(q1, q2), E) <= lam * it.kl(p1, q1, E) + (1 - lam) * it.kl(p2, q2, E) + 1e-12
    # additivity for product distributions
    k2 = rnd.randint(2, 4)
    r1, s1 = rand_dist(k2), rand_dist(k2)
    joint_p = {(i, j): x * y for i, x in enumerate(p1) for j, y in enumerate(r1)}
    joint_q = {(i, j): x * y for i, x in enumerate(q1) for j, y in enumerate(s1)}
    assert close(it.kl(joint_p, joint_q, E), it.kl(p1, q1, E) + it.kl(r1, s1, E), 1e-9)


def folded(C):
    out = Counter()
    for c, v in C.items():
        out[c.lower()] += v
    return out


def cls(c):
    return 'lower' if c.islower() else 'upper' if c.isupper() else 'space' if c in ' \n' else 'punct'


def grouped(C):
    out = Counter()
    for c, v in C.items():
        out[cls(c)] += v
    return out


assert len(folded(ut)) == 39 and len(grouped(ut)) == 4
chk(it.kl(folded(uv), folded(ut), E), '0.0028'); chk(it.kl(grouped(uv), grouped(ut), E), '0.0021')
assert it.kl(grouped(uv), grouped(ut), E) <= it.kl(folded(uv), folded(ut), E) <= d_val
print('  5,000 random cases each; merging on the text: 0.0100 -> 0.0028 -> 0.0021 nats')

# ---------------------------------------------------------------- 6. chi-square and Fisher information
print('== 6. Chi-square bounds, Fisher information')


def chi2(p, q):
    return math.fsum((x - y) ** 2 / y for x, y in zip(p, q))


for _ in range(20000):
    k = rnd.randint(2, 6)
    q = [x / 100 for x in rand_dist(k)]
    q = [x / math.fsum(q) for x in q]
    eps = rnd.uniform(0.01, 0.9)
    t = [rnd.uniform(-eps, eps) for _ in range(k)]
    mean_t = math.fsum(x * y for x, y in zip(q, t))
    t = [x - mean_t for x in t]                       # make sum q t = 0, so p = q (1 + t) sums to 1
    e = max(abs(x) for x in t)
    if e >= 0.99:
        continue
    p = [y * (1 + x) for x, y in zip(t, q)]
    d, c2 = it.kl(p, q, E), chi2(p, q)
    assert c2 / (2 * (1 + e)) - 1e-12 <= d <= c2 / (2 * (1 - e)) + 1e-12 and d <= math.log(1 + c2) + 1e-12 <= c2 + 2e-12
    assert close(math.fsum(x * x / y for x, y in zip(p, q)), 1 + c2, 1e-9)        # sum p^2/q = 1 + chi2
# unconditional bound with zeros in p
for _ in range(5000):
    k = rnd.randint(2, 6)
    p, q = rand_dist(k, zeros=True), rand_dist(k)
    pn, qn = [x / sum(p) for x in p], [x / sum(q) for x in q]          # integer totals
    assert it.kl(pn, qn, E) <= math.log(1 + chi2(pn, qn)) + 1e-12 <= chi2(pn, qn) + 2e-12
ptr = [ut[c] / ntr for c in sorted(ut)]
pva = [uv.get(c, 0) / len(va) for c in sorted(ut)]
c2 = chi2(pva, ptr)
tmax = max(abs((x - y) / y) for x, y in zip(pva, ptr))
chk(c2, '0.0233'); chk(c2 / 2, '0.0116'); chk(tmax, '2.31')
assert d_val <= math.log(1 + c2) <= c2
chk(math.log(1 + c2), '0.0230')
# the bound D <= chi2 is in nats: p = (1, 0), q = (2/3, 1/3) has chi2 = 1/2, D = ln(3/2) nats = log2(3/2) bits
ex_p, ex_q = [1.0, 0.0], [2 / 3, 1 / 3]
assert close(chi2(ex_p, ex_q), 0.5, 1e-12) and close(it.kl(ex_p, ex_q, E), math.log(1.5), 1e-12)
chk(it.kl(ex_p, ex_q, E), '0.405'); chk(it.kl(ex_p, ex_q, 2), '0.585')
assert it.kl(ex_p, ex_q, 2) > 0.5 > it.kl(ex_p, ex_q, E) and close(math.log(1 + 0.5), it.kl(ex_p, ex_q, E), 1e-12)
# Fisher information of a coin
th = 0.2
for dl, exact, approx, ratio in ((0.1, '0.028168', '0.031250', '0.9014'), (0.01, '0.00030870', '0.00031250', '0.9878'),
                                 (0.001, '0.0000031211', '0.0000031250', '0.9988')):
    d = it.kl([th + dl, 1 - th - dl], [th, 1 - th], E)
    a = dl * dl / (2 * th * (1 - th))
    chk(d, exact); chk(a, approx); chk(d / a, ratio)
# the other order of the arguments has the same limit
for dl in (0.01, 0.001, 0.0001):
    r1 = it.kl([th + dl, 1 - th - dl], [th, 1 - th], E) / (dl * dl / (2 * th * (1 - th)))
    r2 = it.kl([th, 1 - th], [th + dl, 1 - th - dl], E) / (dl * dl / (2 * th * (1 - th)))
    assert abs(r1 - 1) < 15 * dl and abs(r2 - 1) < 15 * dl
# I(theta) = 1 / (theta (1 - theta)) from its definition: sum q (d ln q / d theta)^2
assert close(th * (1 / th) ** 2 + (1 - th) * (1 / (1 - th)) ** 2, 1 / (th * (1 - th)), 1e-12)
print(f'  chi2(val, train) {c2:.6f}, half {c2 / 2:.6f}, D {d_val:.6f}, max |t| {tmax:.4f}')

# ---------------------------------------------------------------- 7. worked problems
print('== 7. Worked problems')
# Problem 1
p, u = [2, 1, 1], [1, 1, 1]
assert it.entropy(p, 2) == 1.5
chk(it.cross_entropy(p, u, 2), '1.5850'); chk(it.kl(p, u, 2), '0.0850'); chk(it.cross_entropy(u, p, 2), '1.6667')
chk(it.kl(u, p, 2), '0.0817')
assert close(it.cross_entropy(u, p, 2), 5 / 3, 1e-12)
assert it.kl([1, 1, 0], [1, 1, 2], 2) == 1.0 and it.kl([1, 1, 2], [1, 1, 0], 2) == math.inf
# Problem 2
chk(math.log(65), '4.1744'); chk(math.log(12715), '9.4505')
# (the bigram page reports 4.66 for the untrained table, from its own script ../gpt/initial_loss.py)
# Problem 3: add-one smoothed bigram table on the validation pairs
nvp = sum(bv.values())
loss = -math.fsum(v / nvp * math.log((bt.get(k, 0) + 1) / (prev[k[0]] + 65)) for k, v in sorted(bv.items()))
chk(loss, '2.4819'); chk(loss - Jv['HY_X'], '0.1084')
firstv = it.marginal(bv, 0)
rows_v = {}
for (a, b), v in bv.items():
    rows_v.setdefault(a, {})[b] = v
excess = math.fsum(firstv[a] / nvp * it.kl(rows_v[a], {b: bt.get((a, b), 0) + 1 for b in uni}, E) for a in sorted(rows_v))
assert close(excess, loss - Jv['HY_X'], 1e-9)
print(f'  add-one bigram on validation {loss:.6f} = {Jv["HY_X"]:.6f} + {excess:.6f}')
# Why is the validation floor (2.3735) below the training floor (2.4519)?


def cond_floor(pair_list):
    return it.joint_entropies(Counter(pair_list), E)['HY_X']


def quantile(xs, f):
    xs = sorted(xs)
    pos = f * (len(xs) - 1)
    lo = int(pos)
    return xs[lo] if lo + 1 == len(xs) else xs[lo] + (pos - lo) * (xs[lo + 1] - xs[lo])


trp = list(zip(tr[:-1], tr[1:]))
assert len(trp) == 1003853 and nvp == 111539
chk(Jt['HY_X'] - Jv['HY_X'], '0.0784')
# (a) fewer pairs: 30 random samples, without replacement, of 111,539 of the training pairs
sub = [cond_floor(random.Random(seed).sample(trp, nvp)) for seed in range(30)]
chk(quantile(sub, 0.5), '2.4468'); chk(quantile(sub, 0.25), '2.4440'); chk(quantile(sub, 0.75), '2.4483')
chk(Jt['HY_X'] - quantile(sub, 0.5), '0.0051')
# (b) one contiguous passage: nine windows of the training split, each as long as the validation split
WL = 111539
windows = []
for j in range(9):
    w = tr[j * WL: j * WL + WL + 1]
    assert len(w) == 111540
    windows.append(list(zip(w[:-1], w[1:])))
wf = [cond_floor(w) for w in windows]
chk(min(wf), '2.3723'); chk(max(wf), '2.4219'); chk(math.fsum(wf) / 9, '2.3994')
assert sum(1 for x in wf if x < Jv['HY_X']) == 1                    # one of the nine windows is lower than the validation text
pooled = [pr for w in windows for pr in w]
assert len(pooled) == 1003851                                        # all training pairs but the last two
pooled_floor = cond_floor(pooled)
chk(pooled_floor, '2.4519'); chk(pooled_floor - math.fsum(wf) / 9, '0.0525')
# the gap is exactly the conditional mutual information between the next character and the window, given
# the previous character: H(X2 | X1) - H(X2 | X1, J) = I(X2; J | X1)
by_prev = {}
for j, w in enumerate(windows):
    for a, b in w:
        by_prev.setdefault(a, Counter())[(b, j)] += 1
cmi = math.fsum(sum(t.values()) / len(pooled) * it.mutual_information(t, E) for _, t in sorted(by_prev.items()))
assert close(cmi, pooled_floor - math.fsum(wf) / 9, 1e-9)
# (c) the same nine-way split made at random instead of by position: 30 random partitions of the pooled pairs
part = []
for seed in range(30):
    pp = pooled[:]
    random.Random(seed).shuffle(pp)
    part.append(math.fsum(cond_floor(pp[j * WL:(j + 1) * WL]) for j in range(9)) / 9)
chk(quantile(part, 0.5), '2.4466'); chk(quantile(part, 0.25), '2.4466'); chk(quantile(part, 0.75), '2.4467')
chk(pooled_floor - quantile(part, 0.5), '0.0053')
chk((pooled_floor - math.fsum(wf) / 9) - (pooled_floor - quantile(part, 0.5)), '0.0472')
# the full accounting of the gap between the two floors
whole_vs_avg, avg_vs_val = Jt['HY_X'] - math.fsum(wf) / 9, math.fsum(wf) / 9 - Jv['HY_X']
chk(whole_vs_avg, '0.0525'); chk(avg_vs_val, '0.0260')
assert close(whole_vs_avg + avg_vs_val, Jt['HY_X'] - Jv['HY_X'], 1e-12)
assert sorted(wf + [Jv['HY_X']]).index(Jv['HY_X']) == 1 and sum(1 for x in wf if x > Jv['HY_X']) == 8
# degrees of freedom of the null nine-way split: (s_a - 1)(9 - 1) for each previous character a
succ = Counter(a for a, _ in set(pooled))
assert (len(succ), sum(succ.values())) == (65, 1380)
chk(8 * (sum(succ.values()) - len(succ)) / (2 * len(pooled)), '0.0052')
print(f'  floors: train {Jt["HY_X"]:.4f}, val {Jv["HY_X"]:.4f}; random samples median {quantile(sub, 0.5):.4f} '
      f'(IQR {quantile(sub, 0.25):.4f} to {quantile(sub, 0.75):.4f}); nine windows {min(wf):.4f} to {max(wf):.4f}, '
      f'mean {math.fsum(wf) / 9:.4f}; random partitions median {quantile(part, 0.5):.4f} '
      f'(IQR {quantile(part, 0.25):.4f} to {quantile(part, 0.75):.4f})')
# Problem 4: two normal densities, numerical integration (Simpson) against (mu1 - mu2)^2 / (2 sigma^2)


def normal_kl(m1, m2, s, steps=20000):
    lo, hi = min(m1, m2) - 12 * s, max(m1, m2) + 12 * s
    h = (hi - lo) / steps
    f = lambda x: math.exp(-(x - m1) ** 2 / (2 * s * s)) / (s * math.sqrt(2 * math.pi))  # noqa: E731
    g = lambda x: f(x) * ((x - m2) ** 2 - (x - m1) ** 2) / (2 * s * s)  # noqa: E731
    return h / 3 * math.fsum((1 if i in (0, steps) else 4 if i % 2 else 2) * g(lo + i * h) for i in range(steps + 1))


for s, shown in ((1.0, '0.02'), (0.1, '2.00')):
    val = normal_kl(1.0, 1.2, s)
    assert close(val, 0.2 ** 2 / (2 * s * s), 1e-8)
    chk(val, shown)
assert close(normal_kl(0.0, 3.0, 2.0), 9 / 8, 1e-8) and close(normal_kl(3.0, 0.0, 2.0), 9 / 8, 1e-8)
# Problem 5: the pieces
chk(-0.5 * math.log2(0.5 / 0.75), '0.2925'); chk(0.25 * math.log2(2.5), '0.3305')
chk(-0.75 * math.log2(0.75 / 0.9), '0.1973'); chk(0.5 * math.log2(5), '1.1610'); chk(-0.5 * math.log2(0.5 / 0.9), '0.4240')
# data for the figure
out = {'k': list(range(1, 66)), 'reverse': [rev[k] for k in range(1, 66)], 'best_k': best, 'forward_k65': d_pu,
       'share': [sum(uni[c] for c in order[:k]) / n for k in range(1, 66)]}
(Path(__file__).resolve().parent / 'data' / 'cross-entropy-and-kl-divergence.json').write_text(
    json.dumps(out, indent=1) + '\n', encoding='utf-8', newline='\n')
page.done()
print('all checks passed')
