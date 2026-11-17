"""Numbers for the library article `maximum-entropy-distributions` (Information Theory unit).

Data
  - Reuters-21578 postings gaps, built exactly as /wiki/index-compression builds them
    (../indexing/reuters_data.py and codes.py; NLTK_DATA_DIR names the directory that holds
    corpora/reuters, default <system temp>/nltk_data): the 1,038 gaps of the term "oil" and the
    725,793 gaps of all terms.
  - Tiny Shakespeare (infotheory.shakespeare()): the characters that follow a capital T in the
    training split (the first 90% of the text), the row of the bigram table that
    /library/bigram-language-model quotes.

Sections
  1. The general theorem on small exact cases: random distributions that satisfy the constraints
     never have more entropy than the exponential-form one, and the gap equals the divergence
  2. The geometric distribution: the gaps of "oil" and the pooled gaps; Poisson against geometric
  3. Densities: uniform, exponential, normal; competitors with the same constraints (numerical integrals)
  4. Softmax: one expected-score constraint, existence and uniqueness of the multiplier; the row
     after "T" at three temperatures; maximum likelihood as moment matching
  5. Worked problems: a die with mean 4.5; a density on [0, 1] with mean 0.3; and the rest

Section 1 draws competitors with random.Random(seed), seeds 0..199; they only test a theorem.
Everything else is deterministic. Every number shown on the page is formatted from the computed
value (half up) and searched for on the page (pagecheck.Page).

Runs under the system Python (3.13) or the repository environment (3.11); standard library and
NLTK only. About 20 seconds.
    python tools/experiments/statistics/maximum-entropy-distributions.py
Writes data/maximum-entropy-distributions.json (read by tools/figures/maximum-entropy-distributions.py).
"""
import json
import math
import os
import random
import sys
import tempfile
from collections import Counter
from fractions import Fraction as Fr
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'indexing'))
os.environ.setdefault('NLTK_DATA_DIR', str(Path(tempfile.gettempdir()) / 'nltk_data'))
import infotheory as it  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('maximum-entropy-distributions')
show, shown = page.show, page.text
LN2 = math.log(2)
TWO_PI_E = 2 * math.pi * math.e
out = {}


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol


def H(ps):
    """Entropy in nats of a list of probabilities."""
    return -math.fsum(p * math.log(p) for p in ps if p > 0)


def D(ps, qs):
    return math.fsum(p * math.log(p / q) for p, q in zip(ps, qs) if p > 0)


def softmax(zs, beta=1.0):
    m = max(beta * z for z in zs)
    w = [math.exp(beta * z - m) for z in zs]
    t = math.fsum(w)
    return [v / t for v in w]


def mean(ps, zs):
    return math.fsum(p * z for p, z in zip(ps, zs))


def bisect(f, lo, hi, tol=1e-13):
    flo = f(lo)
    for _ in range(200):
        mid = (lo + hi) / 2
        fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
        if hi - lo < tol:
            break
    return (lo + hi) / 2


def simpson(f, a, b, n=20000):
    h = (b - a) / n
    return h / 3 * math.fsum((1 if i in (0, n) else 4 if i % 2 else 2) * f(a + i * h) for i in range(n + 1))


def h_num(f, a, b, n=20000):
    return -simpson(lambda x: f(x) * math.log(f(x)) if f(x) > 0 else 0.0, a, b, n)


def kl_num(f, g, a, b, n=20000):
    return simpson(lambda x: f(x) * math.log(f(x) / g(x)) if f(x) > 0 else 0.0, a, b, n)


# ------------------------------------------------------------------ 1. the theorem on small cases
print('== 1. The theorem on small cases')
# alphabet {0, ..., 5}, statistics T1(x) = x and T2(x) = x^2; q has the exponential form.
xs = list(range(6))
lam = (0.4, -0.15)
q = softmax([lam[0] * x + lam[1] * x * x for x in xs])
c1, c2 = mean(q, xs), mean(q, [x * x for x in xs])
lnZ = math.log(math.fsum(math.exp(lam[0] * x + lam[1] * x * x) for x in xs))
assert close(H(q), lnZ - lam[0] * c1 - lam[1] * c2)
# competitors: q + t * v with v orthogonal to (1, x, x^2), so the two means and the total are kept
tested = 0
for seed in range(200):
    rng = random.Random(seed)
    v = [rng.uniform(-1, 1) for _ in xs]
    basis = [[1.0] * 6, [float(x) for x in xs], [float(x * x) for x in xs]]
    ortho = []
    for bvec in basis:                               # Gram-Schmidt
        w = bvec[:]
        for o in ortho:
            d = math.fsum(a * b for a, b in zip(w, o))
            w = [a - d * b for a, b in zip(w, o)]
        nrm = math.sqrt(math.fsum(a * a for a in w))
        ortho.append([a / nrm for a in w])
    for o in ortho:
        d = math.fsum(a * b for a, b in zip(v, o))
        v = [a - d * b for a, b in zip(v, o)]
    t = 0.9 * min(qi / abs(vi) for qi, vi in zip(q, v) if vi != 0)
    p = [qi + t * vi for qi, vi in zip(q, v)]
    assert min(p) > 0 and close(math.fsum(p), 1) and close(mean(p, xs), c1) and close(mean(p, [x * x for x in xs]), c2)
    assert H(p) < H(q)
    assert close(H(q) - H(p), D(p, q))               # the gap is the divergence
    tested += 1
shown('competitors tested', str(tested))

# ------------------------------------------------------------------ 2. geometric
print('== 2. Geometric')
from codes import gaps  # noqa: E402
from reuters_data import build_index, documents  # noqa: E402

docs = documents()
index = build_index(docs)
oil = gaps(index['oil'])
n_oil, s_oil = len(oil), sum(oil)
assert n_oil == 1038
shown('oil postings', f'{n_oil:,}')
shown('oil last docID', f'{s_oil:,}')
mu = Fr(s_oil, n_oil)
show('oil mean gap', mu, 2)
show('oil mean gap 1dp', mu, 1)
theta = 1 / float(mu)
show('theta oil', theta, 4)


def geo_entropy_bits(th):
    return (-th * math.log2(th) - (1 - th) * math.log2(1 - th)) / th


Hgeo = geo_entropy_bits(theta)
show('geometric entropy oil', Hgeo, 2)
oilc = Counter(oil)
Hoil = it.entropy(oilc, 2)
show('oil entropy', Hoil, 2)
show('oil gap to geometric', Hgeo - Hoil, 2)
kmax = 4000
geo = {k: (1 - theta) ** (k - 1) * theta for k in range(1, kmax)}
assert close(math.fsum(geo.values()), 1.0) and close(math.fsum(k * v for k, v in geo.items()), float(mu), 1e-7)
assert close(-math.fsum(v * math.log2(v) for v in geo.values()), Hgeo, 1e-9)
Doil = math.fsum(c / n_oil * math.log2((c / n_oil) / geo[g]) for g, c in sorted(oilc.items()))
assert close(Doil, Hgeo - Hoil)                      # the gap is the divergence (same mean)
show('oil share of gaps equal to 1', 100 * oilc[1] / n_oil, 1)
show('geometric P(1)', 100 * theta, 1)
shown('oil largest gap', str(max(oil)))
show('geometric P(gap > 60)', 100 * (1 - theta) ** 60, 2)
show('oil share gap > 60', 100 * sum(c for g, c in oilc.items() if g > 60) / n_oil, 2)
out['oil'] = {'counts': sorted(oilc.items()), 'theta': theta, 'n': n_oil}
# the caption of the figure: the empirical share above g is below the geometric line at 5 and 10, above from 20
surv = lambda g_: sum(c for k_, c in oilc.items() if k_ > g_) / n_oil  # noqa: E731
assert surv(5) < (1 - theta) ** 5 and surv(10) < (1 - theta) ** 10
assert all(surv(g_) > (1 - theta) ** g_ for g_ in (20, 30, 40, 60, 100))
# Rice code with k = 3 on oil (from /wiki/index-compression): 5,000 bits
show('oil Rice bits per gap', 5000 / n_oil, 2)
# the pooled gaps
gapc = Counter(g for plist in index.values() for g in gaps(plist))
P = sum(gapc.values())
assert P == 725793
mu_all = Fr(sum(g * c for g, c in gapc.items()), P)
show('pooled mean gap', mu_all, 1)
Hall = it.entropy(gapc, 2)
show('pooled entropy', Hall, 2)
Hgeo_all = geo_entropy_bits(1 / float(mu_all))
show('pooled geometric entropy', Hgeo_all, 2)
show('pooled gap to geometric', Hgeo_all - Hall, 2)
assert Hall < Hgeo_all and Hoil < Hgeo
# Poisson against geometric on {0, 1, 2, ...} with the same mean
for m in (1.0, 10.0):
    hg = (m + 1) * math.log(m + 1) - m * math.log(m)                 # geometric on 0, 1, ... with mean m
    pg = [(m / (m + 1)) ** k / (m + 1) for k in range(3000)]
    assert close(H(pg), hg, 1e-9) and close(math.fsum(k * v for k, v in enumerate(pg)), m, 1e-9)
    pp, term = [], math.exp(-m)
    for k in range(400):
        pp.append(term)
        term *= m / (k + 1)
    assert close(math.fsum(pp), 1.0) and close(math.fsum(k * v for k, v in enumerate(pp)), m)
    show(f'geometric entropy mean {m:g} nats', hg, 4)
    show(f'Poisson entropy mean {m:g} nats', H(pp), 4)
    assert H(pp) < hg
    assert close(hg - H(pp), D(pp, pg[:400]), 1e-9)

# ------------------------------------------------------------------ 3. densities
print('== 3. Densities')
# on [0, inf) with mean 1: exponential (h = 1) against competitors
expo = lambda x: math.exp(-x)  # noqa: E731
gam2 = lambda x: 4 * x * math.exp(-2 * x)  # noqa: E731     gamma, shape 2, mean 1
sig = math.sqrt(math.pi / 2)                               # half-normal with mean 1
halfn = lambda x: math.sqrt(2 / math.pi) / sig * math.exp(-x * x / (2 * sig * sig))  # noqa: E731
unif2 = lambda x: 0.5 if x <= 2 else 0.0  # noqa: E731
for name, f, hi in (('gamma shape 2', gam2, 60), ('half-normal', halfn, 30), ('uniform on [0, 2]', unif2, 2)):
    assert close(simpson(f, 0, hi, 60000), 1.0, 1e-6) and close(simpson(lambda x: x * f(x), 0, hi, 60000), 1.0, 1e-6)
    hf = h_num(f, 0, hi, 60000)
    show(f'h {name}', hf, 4)
    assert hf < 1
    assert close(1 - hf, kl_num(f, expo, 0, hi, 60000), 1e-6)       # the gap is D(f || exponential)
assert close(h_num(expo, 0, 60, 60000), 1.0, 1e-6)
assert close(h_num(unif2, 0, 2), math.log(2))
show('ln 2', math.log(2), 4)
# on [0, 1] with no other constraint: uniform (h = 0) against two competitors
beta22 = lambda x: 6 * x * (1 - x)  # noqa: E731
tri = lambda x: 4 * x if x <= 0.5 else 4 * (1 - x)  # noqa: E731
show('h beta(2,2) abs', abs(h_num(beta22, 0, 1)), 4)
show('h triangular on [0,1] abs', abs(h_num(tri, 0, 1)), 4)
assert h_num(beta22, 0, 1) < 0 and h_num(tri, 0, 1) < 0
assert close(h_num(tri, 0, 1), 0.5 - math.log(2), 1e-7)
# normal with variance 1 (values quoted from the differential-entropy article)
show('h normal variance 1', 0.5 * math.log(TWO_PI_E), 4)
# the entropy of the exponential with mean mu and of the normal as functions of the constraint
show('h exponential mean 10.4 nats', 1 + math.log(10.4), 4)

# ------------------------------------------------------------------ 4. softmax
print('== 4. Softmax')
text = it.shakespeare()
cut = int(0.9 * len(text))
tr = text[:cut]
succ = Counter(tr[i + 1] for i in range(len(tr) - 1) if tr[i] == 'T')
nT = sum(succ.values())
K = len(succ)
shown('T count', f'{nT:,}')
shown('successors of T', str(K))
order = [c for c, _ in succ.most_common()]
pstar = [succ[c] / nT for c in order]
for c, shownas in (('h', '46.2'), ('o', '13.8'), ('E', '7.6'), (':', '6.4')):     # as the bigram article reports
    assert f'{100 * succ[c] / nT:.1f}' == shownas, (c, 100 * succ[c] / nT)
assert order[:4] == ['h', 'o', 'E', ':']
z = [math.log(p) for p in pstar]                    # scores: log probabilities
rows = []
for T in (0.5, 1.0, 2.0):
    p = softmax(z, 1 / T)
    rows.append({'T': T, 'p': p, 'H': H(p) / LN2, 'score': mean(p, z)})
    show(f'T={T} entropy bits', H(p) / LN2, 2)
    show(f'T={T} expected score', abs(mean(p, z)), 2)
    show(f'T={T} top probability', 100 * p[0], 1)
    show(f'T={T} perplexity', math.exp(H(p)), 1)
assert all(close(a, b) for a, b in zip(rows[1]['p'], pstar))
show('log2 K', math.log2(K), 2)
show('mean score uniform', abs(math.fsum(z) / K), 2)
show('max score', abs(max(z)), 2)
# a competitor with the same expected score as the T = 2 distribution: mix p* with the uniform
target = rows[2]['score']
u = [1 / K] * K
w = bisect(lambda w_: mean([w_ * a + (1 - w_) * b for a, b in zip(pstar, u)], z) - target, 0.0, 1.0)
mix = [w * a + (1 - w) * b for a, b in zip(pstar, u)]
assert close(mean(mix, z), target, 1e-9)
show('mixture weight', w, 3)
show('mixture entropy bits', H(mix) / LN2, 2)
assert H(mix) < H(rows[2]['p'])
assert close(H(rows[2]['p']) - H(mix), D(mix, rows[2]['p']), 1e-9)
show('mixture gap bits', (H(rows[2]['p']) - H(mix)) / LN2, 2)
# the expected score is strictly increasing in beta, with derivative the variance of the score
for beta in (-2.0, 0.0, 0.5, 1.0, 3.0):
    p = softmax(z, beta)
    m0 = mean(p, z)
    var = mean(p, [(v - m0) ** 2 for v in z])
    eps = 1e-5
    deriv = (mean(softmax(z, beta + eps), z) - mean(softmax(z, beta - eps), z)) / (2 * eps)
    assert abs(deriv - var) < 1e-6 and var > 0
assert abs(mean(softmax(z, 400.0), z) - max(z)) < 1e-9 and abs(mean(softmax(z, -400.0), z) - min(z)) < 1e-9
# H'(beta) = -beta Var_beta(z); with tied top scores the entropy tends to ln(number of ties)
for beta in (-1.5, -0.3, 0.4, 1.0, 2.5):
    p_ = softmax(z, beta)
    m0 = mean(p_, z)
    var = mean(p_, [(v - m0) ** 2 for v in z])
    eps = 1e-5
    dH = (H(softmax(z, beta + eps)) - H(softmax(z, beta - eps))) / (2 * eps)
    assert abs(dH + beta * var) < 1e-6
assert H(softmax(z, 300.0)) < 1e-9                     # the top score after T is unique
assert abs(H(softmax([0.0, 1.0, 1.0], 200.0)) - math.log(2)) < 1e-9
# the mean of the truncated exponential on [0, 1] increases with lambda and tends to 1/2 and 0
_tm = lambda l_: math.exp(l_) / (math.exp(l_) - 1) - 1 / l_  # noqa: E731
assert all(_tm(a_) < _tm(b_) for a_, b_ in zip((-50, -5, -1, -0.1, 0.1, 1), (-5, -1, -0.1, 0.1, 1, 5)))
assert abs(_tm(-1e-4) - 0.5) < 1e-4 and _tm(-500.0) < 0.003
# the entropy of the maximum entropy distribution as a function of the expected score
curve = []
for i in range(-40, 121):
    beta = i / 20
    p = softmax(z, beta)
    curve.append((mean(p, z), H(p) / LN2))
out['softmax'] = {'curve': curve, 'points': [(r['T'], r['score'], r['H']) for r in rows],
                  'mix': (mean(mix, z), H(mix) / LN2), 'top': [(c, succ[c] / nT) for c in order[:8]],
                  'ptemps': {str(r['T']): r['p'][:8] for r in rows}}
# maximum likelihood = moment matching, on the wheat / grain table of /library/mutual-information
# (Reuters-21578 training stories: 7,769; 243 contain "wheat"; 433 are about grain; 227 are both).
# cells: (term present, class grain); features: the two indicators
counts = {(1, 1): 227, (1, 0): 243 - 227, (0, 1): 433 - 227, (0, 0): 7769 - 243 - 433 + 227}
ntot = sum(counts.values())
assert ntot == 7769 and counts[(1, 0)] == 16 and counts[(0, 1)] == 206 and counts[(0, 0)] == 7320
cells = sorted(counts)
phat = {k: counts[k] / ntot for k in cells}
target_m = [math.fsum(phat[k] * k[j] for k in cells) for j in (0, 1)]
assert close(target_m[0], 243 / 7769) and close(target_m[1], 433 / 7769)


def model(l1, l2):
    return dict(zip(cells, softmax([l1 * k[0] + l2 * k[1] for k in cells])))


# with two indicator features the exponential form is a product of the two margins
l1 = math.log(target_m[0] / (1 - target_m[0]))
l2 = math.log(target_m[1] / (1 - target_m[1]))
qm = model(l1, l2)
for k in cells:
    assert close(qm[k], (target_m[0] if k[0] else 1 - target_m[0]) * (target_m[1] if k[1] else 1 - target_m[1]))
for j in (0, 1):
    assert close(math.fsum(qm[k] * k[j] for k in cells), target_m[j])
loglik = math.fsum(phat[k] * math.log(qm[k]) for k in cells)
assert close(-loglik, H(list(qm.values())))            # maximum entropy = minimum cross-entropy
for dl1, dl2 in ((0.1, 0), (-0.1, 0), (0, 0.1), (0, -0.1), (0.07, -0.05)):
    q2 = model(l1 + dl1, l2 + dl2)
    assert math.fsum(phat[k] * math.log(q2[k]) for k in cells) < loglik
Hfit, Hact = H(list(qm.values())) / LN2, H(list(phat.values())) / LN2
show('fitted entropy bits', Hfit, 4)
show('table entropy bits', Hact, 4)
show('entropy gap bits', Hfit - Hact, 3)
assert f'{Hfit - Hact:.3f}' == '0.124'                 # the mutual information that article reports
assert close(Hfit - Hact, D([phat[k] for k in cells], [qm[k] for k in cells]) / LN2)
show('independent cell', ntot * qm[(1, 1)], 1)
show('lambda 1 (abs)', abs(l1), 4)
show('lambda 2 (abs)', abs(l2), 4)
assert l1 < 0 and l2 < 0

# ------------------------------------------------------------------ 5. worked problems
print('== 5. Worked problems')
# Problem 1: a die with mean 4.5
faces = [1, 2, 3, 4, 5, 6]
beta = bisect(lambda b: mean(softmax(faces, b), faces) - 4.5, 0.0, 5.0)
pd = softmax(faces, beta)
assert close(mean(pd, faces), 4.5, 1e-10)
show('die beta', beta, 4)
for k, v in zip(faces, pd):
    show(f'die p{k}', v, 4)
show('die entropy nats', H(pd), 4)
show('ln 6', math.log(6), 4)
show('die entropy bits', H(pd) / LN2, 3)
show('log2 6', math.log2(6), 3)
show('die ratio', math.exp(beta), 4)
# a competitor with mean 4.5: only faces 3 and 6, equally likely
comp = [0, 0, 0.5, 0, 0, 0.5]
assert close(mean(comp, faces), 4.5)
show('competitor entropy nats', H(comp), 4)
assert close(H(pd) - H(comp), D(comp, pd))
# Problem 2: density on [0, 1] with mean 0.3


def trunc_mean(l):
    return math.exp(l) / (math.exp(l) - 1) - 1 / l


lam3 = bisect(lambda l: trunc_mean(l) - 0.3, -20.0, -1e-6)
show('lambda on [0,1] (abs)', abs(lam3), 4)
Z3 = (math.exp(lam3) - 1) / lam3
f3 = lambda x: math.exp(lam3 * x) / Z3  # noqa: E731
assert close(simpson(f3, 0, 1), 1.0, 1e-9) and close(simpson(lambda x: x * f3(x), 0, 1), 0.3, 1e-9)
h3 = math.log(Z3) - lam3 * 0.3
assert close(h_num(f3, 0, 1), h3, 1e-8)
show('h on [0,1] mean 0.3 (abs)', abs(h3), 4)
show('density at 0', f3(0), 4)
show('density at 1', f3(1), 4)
# competitor: Beta(1.5, 3.5) has mean 0.3
B = math.gamma(1.5) * math.gamma(3.5) / math.gamma(5.0)
fb = lambda x: x ** 0.5 * (1 - x) ** 2.5 / B  # noqa: E731
assert close(simpson(lambda x: x * fb(x), 0, 1, 200000), 0.3, 1e-6)
hb = h_num(fb, 0, 1, 200000)
show('h beta(1.5,3.5) (abs)', abs(hb), 4)
assert hb < h3 < 0
# Problem 3: mean at most mu on the half line: h <= 1 + ln mu; numbers for mu = 10.4 and a smaller mean
show('h exponential mean 5 nats', 1 + math.log(5), 4)
# Problem 4: the geometric code length for oil: cross-entropy of the list against the geometric
cross = Hoil + Doil
assert close(cross, Hgeo)
show('ideal geometric code bits, total', cross * n_oil, 0)
shown('Rice excess bits', str(5000 - round(cross * n_oil)))
show('effective width on [0,1]', math.exp(h3), 2)

(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'maximum-entropy-distributions.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n',
                                                                 encoding='utf-8')
page.done()
