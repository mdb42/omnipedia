"""Numbers for the Library article prompt-engineering.

Temperature and nucleus (top-p) sampling worked on one invented next-token distribution: five
candidate tokens with logits 4.0, 3.0, 2.5, 1.0 and 0.0. For temperature t the probabilities
are softmax(logits / t) (Holtzman et al., 2020, eq. 4, after Ackley, Hinton and Sejnowski, 1985).
For each t in {0.25, 0.5, 1, 1.5, 2} the table gives the five probabilities and the entropy in
bits; t -> 0 is greedy decoding (the largest logit with probability 1). The nucleus for p = 0.9
at t = 1 is the smallest set of most probable tokens whose probabilities sum to at least 0.9,
renormalized. Finally, 10,000 draws at each temperature (seed 0) to show the share of draws
that are not the most likely token.
Writes data/prompt-engineering.json.

Run: python tools/experiments/data-science/prompt-engineering.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dsdata import jsonable, save  # noqa: E402

TOK = ['Paris', 'Lyon', 'the', 'France', 'banana']
LOGITS = np.array([4.0, 3.0, 2.5, 1.0, 0.0])
TS = [0.25, 0.5, 1.0, 1.5, 2.0]


def softmax_t(z, t):
    z = z / t
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


rows = {}
rng = np.random.default_rng(0)
for t in TS:
    p = softmax_t(LOGITS, t)
    H = -np.sum(p * np.log2(p))
    draws = rng.choice(len(p), size=10_000, p=p)
    rows[str(t)] = dict(p=p, entropy=H, not_top=np.mean(draws != 0))
    print(f't={t:<4}', ' '.join(f'{x:.3f}' for x in p), f' H={H:.3f} bits  draws not top: {np.mean(draws != 0):.3f}')
p1 = softmax_t(LOGITS, 1.0)
order = np.argsort(-p1)
cum = np.cumsum(p1[order])
k = int(np.searchsorted(cum, 0.9) + 1)
nuc = order[:k]
pn = p1[nuc] / p1[nuc].sum()
print('cumulative at t=1:', np.round(cum, 3), 'nucleus p=0.9:', [TOK[i] for i in nuc], np.round(pn, 3))
print('max entropy for 5 tokens', np.log2(5))
save('prompt-engineering', jsonable(dict(tokens=TOK, logits=LOGITS, temps=TS, rows=rows,
                                         nucleus=[TOK[i] for i in nuc], nucleus_p=pn, cum=cum)))

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from statistics import NormalDist  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


def entropy_bits(p):
    return -math.fsum(float(x) * math.log2(float(x)) for x in p if x > 0)


# Numbers already on the page, re-asserted.
assert [rnd(x, 3) for x in softmax_t(LOGITS, 1.0)] == [0.603, 0.222, 0.134, 0.030, 0.011]
assert [rnd(rows[str(t)]['entropy'], 2) for t in TS] == [0.15, 0.78, 1.53, 1.87, 2.03]
assert [rnd(rows[t]['not_top'], 3) for t in ('0.25', '1.0', '2.0')] == [0.020, 0.393, 0.584]
assert rnd(cum[2], 3) == 0.959 and [rnd(x, 3) for x in pn] == [0.629, 0.231, 0.140]
assert rnd(math.log2(5), 2) == 2.32

# Worked problem 1: entropy rises with temperature. With beta = 1/t, p_i = exp(beta u_i) / Z,
# H (nats) = ln Z - beta E[u], and dH/dbeta = -beta Var_p(u) <= 0.
print('Problem 1: entropy is increasing in t; dH/dbeta = -beta Var(u)')
grid = [0.05 * k for k in range(1, 201)]
Hs = [entropy_bits(softmax_t(LOGITS, t)) for t in grid]
assert all(b > a for a, b in zip(Hs, Hs[1:]))
for t in (0.5, 1.0, 2.0):
    beta, h = 1 / t, 1e-6
    Hn = lambda b: entropy_bits(softmax_t(LOGITS, 1 / b)) * math.log(2)  # nats
    num = (Hn(beta + h) - Hn(beta - h)) / (2 * h)
    p = softmax_t(LOGITS, t)
    Eu = math.fsum(float(pi) * float(ui) for pi, ui in zip(p, LOGITS))
    var = math.fsum(float(pi) * (float(ui) - Eu) ** 2 for pi, ui in zip(p, LOGITS))
    assert abs(num - (-beta * var)) < 1e-6
    print(f'  t={t}: Var_p(u) = {var:.4f}, dH/dbeta = {-beta * var:.4f} nats (finite difference {num:.4f})')
v1 = math.fsum(float(pi) * (float(ui) - math.fsum(float(a) * float(b) for a, b in zip(softmax_t(LOGITS, 1.0), LOGITS))) ** 2
               for pi, ui in zip(softmax_t(LOGITS, 1.0), LOGITS))
assert rnd(v1, 3) == 0.660
assert rnd(softmax_t(LOGITS, 0.05)[0], 6) == 1.0 and entropy_bits(softmax_t(LOGITS, 0.05)) < 1e-6
p_hot = softmax_t(LOGITS, 1000.0)
assert abs(entropy_bits(p_hot) - math.log2(5)) < 1e-4
print(f'  t=0.05: P(Paris) = {softmax_t(LOGITS, 0.05)[0]:.9f}; t=1000: H = {entropy_bits(p_hot):.5f} bits')

# Worked problem 2: the nucleus at p = 0.9 for each temperature in the table.
print('Problem 2: nucleus size at p = 0.9 by temperature')
nuc_sizes = {}
for t in TS:
    p = softmax_t(LOGITS, t)
    o = np.argsort(-p)
    c = 0.0
    k = 0
    for i in o:
        c = math.fsum([c, float(p[i])])
        k += 1
        if c >= 0.9:
            break
    nuc_sizes[t] = (k, c)
    print(f'  t={t}: {k} tokens, mass {c:.3f}, removed {1 - c:.3f}')
assert [nuc_sizes[t][0] for t in TS] == [1, 2, 3, 3, 4]
assert [rnd(nuc_sizes[t][1], 3) for t in TS] == [0.980, 0.956, 0.959, 0.902, 0.944]
# combined: t = 2 then top-p 0.9 keeps Paris, Lyon, the, France renormalized
p2 = softmax_t(LOGITS, 2.0)
keep = p2[:4] / math.fsum(float(x) for x in p2[:4])
print('  t=2, p=0.9 renormalized:', [round(float(x), 3) for x in keep])
assert [rnd(x, 3) for x in keep] == [0.434, 0.263, 0.205, 0.097]

# Worked problem 3: how many test cases separate two prompts with accuracies 0.80 and 0.85?
assert rnd(softmax_t(LOGITS, 2.0)[3], 3) == 0.092 and rnd(softmax_t(LOGITS, 1.0)[3], 3) == 0.030
print('Problem 3: test-set size for comparing two prompts (alpha 0.05 two-sided, power 0.8)')
za, zb = NormalDist().inv_cdf(0.975), NormalDist().inv_cdf(0.8)
pA, pB = 0.80, 0.85
dlt = pB - pA
se50 = math.sqrt((pA * (1 - pA) + pB * (1 - pB)) / 50)
print(f'  unpaired SE of the difference on 50 cases each: {se50:.4f}; 95% half-width {za * se50:.4f}')
assert rnd(se50, 4) == 0.0758 and rnd(za * se50, 3) == 0.149
n_unp = (za + zb) ** 2 * (pA * (1 - pA) + pB * (1 - pB)) / dlt ** 2
print(f'  separate test sets: n = {n_unp:.1f} per prompt')
assert math.ceil(n_unp) == 903 and rnd(za, 3) == 1.960 and rnd(zb, 3) == 0.842
assert rnd(pA * (1 - pA) + pB * (1 - pB), 4) == 0.2875
for psi in (0.10, 0.20):
    n_mcn = ((za * math.sqrt(psi) + zb * math.sqrt(psi - dlt ** 2)) / dlt) ** 2
    print(f'  same cases, discordant share {psi}: n = {n_mcn:.1f}')
    assert math.ceil(n_mcn) == {0.10: 312, 0.20: 626}[psi]
print('Review pass checks passed.')

# Page strings: the numbers above as they appear on the page.
_page = (Path(__file__).resolve().parents[3] / 'app' / 'content' / 'library' / 'prompt-engineering.md').read_text(encoding='utf-8')
for _s in ['$\\operatorname{Var}_p(u) = 0.660$', '0.999999998', '2.32193', '| 1.5 | 3 | 0.902 | 0.098 |', '| 2 | 4 | 0.944 | 0.056 |', '0.434, 0.263, 0.205 and 0.097', '= 0.0758$', '0.149 either side', '= 902.6,$$', 'which is 312 cases for', '626 for', '9.2% of the probability']:
    assert _s in _page, _s
print('Page strings checked.')
