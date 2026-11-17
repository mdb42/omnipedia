"""Numbers for the library article em-algorithm (Statistics / Likelihood and Estimation).

Data: the number of Cranfield abstracts at each within-document count of the stemmed terms
"flutter" and "boundari", from data/cranfield-term-counts.json (written by
build_cranfield_term_counts.py; the same counts as tools/experiments/cranfield/twopois.py).
Model: the 2-Poisson mixture, P(k) = pi Pois(k; lam_e) + (1 - pi) Pois(k; lam_n), theta = (pi, lam_e, lam_n).
The functions are in em_core.py.

What is computed, and asserted:
 1. The fit from the start of twopois.py, and that it agrees with the article two-poisson-model.
 2. The decomposition l(theta) = Q(theta; theta') - H(theta; theta') at every one of the first
    iterations, and the split of each rise of l into the M step's gain in Q and the fall in H
    (both asserted nonnegative).
 3. Fixed points: grad_1 Q(theta; theta) = score of l (checked at a point that is not a fixed point).
 4. The rate of convergence: the matrix I - J_com^{-1} J_obs against a finite-difference
    Jacobian of the EM map, its eigenvalues, and the observed ratio of successive errors.
    J_obs = -Hessian of l is computed from these second derivatives of p = pi a + (1 - pi) b,
    a = Pois(k; lam_e), b = Pois(k; lam_n), s_e = k/lam_e - 1, s_n = k/lam_n - 1:
      p_pi = a - b, p_e = pi a s_e, p_n = (1 - pi) b s_n,
      p_pi,e = a s_e, p_pi,n = -b s_n, p_ee = pi a (s_e^2 - k/lam_e^2), p_nn = (1 - pi) b (s_n^2 - k/lam_n^2),
      p_pi,pi = p_en = 0, and d^2 ln p = p_ij / p - p_i p_j / p^2. Checked against finite differences.
 5. Standard errors from the inverse of J_obs.
 6. The single-Poisson point (lam_e = lam_n = mean): a fixed point, with the curvature
    pi (1 - pi) n (v - mean) / mean^2 along the splitting direction, against a finite difference.
 7. Thirty seeded random starts (seeds 7,420,000 to 7,420,029; pi uniform on (0.05, 0.95), each
    mean uniform on (0.05, 10)), 2,000 iterations each: where they end, when a stopping rule on
    the parameter change would have stopped them, and the zero-inflated point one of them stalls at.
 8. The one-parameter EM for pi with the means held at their fitted values (the figure's example).
 9. Worked problems: the two coins (exact fractions), the censored lifetimes (exact fractions).

Run with either Python (NumPy only), about 5 seconds:
    python tools/experiments/statistics/em-algorithm.py
"""
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import em_core as ec  # noqa: E402
from pagecheck import Page  # noqa: E402
from pagecheck import fmt as pagecheck_fmt  # noqa: E402

page = Page('em-algorithm')
S = page.show


def fd_jacobian(f, x, rel=1e-6):
    x = np.array(x, dtype=float)
    cols = []
    for j in range(len(x)):
        h = rel * max(1.0, abs(x[j]))
        e = np.zeros(len(x))
        e[j] = h
        cols.append((np.array(f(x + e)) - np.array(f(x - e))) / (2 * h))
    return np.array(cols).T


def canon(th):
    """Order the two components so that the first has the larger mean."""
    return th if th[1] >= th[2] else np.array([1.0 - th[0], th[2], th[1]])


# ---- 1. the fit --------------------------------------------------------------------------------
print('1. The fit for flutter')
ks, ms = ec.load('flutter')
n = float(np.dot(ms, np.ones_like(ms)))
total = float(np.dot(ms, ks))
mean = total / n
var_n = float(np.dot(ms, (ks - mean) ** 2)) / n
assert n == 1400 and total == 282
page.text('documents', '1,400')
page.text('occurrences', '282', near='occurs', window=30)
S('mean count', mean, 4)
S('variance of the counts (divisor n)', var_n, 4)
th0 = ec.start(ks, ms)
assert abs(th0[1] - 5 * mean) < 1e-15 and abs(th0[2] - (0.3 * mean + 0.001)) < 1e-15
S('start lam_e', th0[1], 4, near=r'5\bar{k} =', window=20)
S('start lam_n', th0[2], 4, near='+ 0.001 =', window=20)
hat, iters = ec.run(th0, ks, ms)
lmax = ec.loglik(hat, ks, ms)
S('pi hat', hat[0], 4)
S('lam_e hat', hat[1], 3)
S('lam_n hat', hat[2], 4)
S('maximum log-likelihood', lmax, 2)
# the article two-poisson-model prints 0.0360, 5.485, 0.0044 and -367.60
assert (round(hat[0], 4), round(hat[1], 3), round(hat[2], 4), round(lmax, 2)) == (0.0360, 5.485, 0.0044, -367.60)
assert float(np.max(np.abs(ec.score(hat, ks, ms)))) < 1e-8

# ---- 2. the decomposition ----------------------------------------------------------------------
print('2. l = Q - H, and the two parts of each rise')
th = th0.copy()
for t in range(4):
    new = ec.em_map(th, ks, ms)
    l_old, l_new = ec.loglik(th, ks, ms), ec.loglik(new, ks, ms)
    assert abs(ec.Q(th, th, ks, ms) - ec.H(th, th, ks, ms) - l_old) < 1e-9
    assert abs(ec.Q(new, th, ks, ms) - ec.H(new, th, ks, ms) - l_new) < 1e-9
    dq = ec.Q(new, th, ks, ms) - ec.Q(th, th, ks, ms)
    dh = ec.H(th, th, ks, ms) - ec.H(new, th, ks, ms)
    assert dq >= 0 and dh >= 0 and abs(dq + dh - (l_new - l_old)) < 1e-9
    assert 0.205 < dh / (dq + dh) < 0.415          # "between 21% and 41% of each rise"
    S(f'iteration {t}: l before', l_old, 2)
    S(f'iteration {t}: gain in Q', dq, 2)
    S(f'iteration {t}: fall in H', dh, 2)
    S(f'iteration {t}: rise of l', l_new - l_old, 2)
    th = new
S('Q at the start', ec.Q(th0, th0, ks, ms), 2)
S('H at the start', ec.H(th0, th0, ks, ms), 2)

# ---- 3. the gradient identity ------------------------------------------------------------------
print('3. grad_1 Q(theta; theta) = score')
pt = np.array([0.08, 4.0, 0.02])
gq = fd_jacobian(lambda x: [ec.Q(x, pt, ks, ms)], pt)[0]
sc = ec.score(pt, ks, ms)
assert np.allclose(gq, sc, rtol=1e-6, atol=1e-4), (gq, sc)
assert np.allclose(fd_jacobian(lambda x: [ec.loglik(x, ks, ms)], pt)[0], sc, rtol=1e-6, atol=1e-4)
assert np.allclose(fd_jacobian(lambda x: ec.score(x, ks, ms), hat), ec.hessian(hat, ks, ms), rtol=1e-5, atol=1e-3)

# ---- 4. the rate -------------------------------------------------------------------------------
print('4. The rate of convergence')


def rate(term):
    k_, m_ = ec.load(term)
    s0 = ec.start(k_, m_)
    fit, _ = ec.run(s0, k_, m_)
    j_obs = -ec.hessian(fit, k_, m_)
    j_com = ec.complete_information(fit, k_, m_)
    dm = np.eye(3) - np.linalg.solve(j_com, j_obs)
    assert np.allclose(dm, fd_jacobian(lambda x: ec.em_map(x, k_, m_), fit), atol=1e-5)
    eig = np.sort(np.linalg.eigvals(dm).real)
    assert np.all(np.linalg.eigvalsh(j_obs) > 0)          # a strict local maximum
    # observed ratio of successive errors, late in the run
    t_, errs = s0.copy(), []
    for _ in range(40):
        errs.append(float(np.linalg.norm(t_ - fit)))
        t_ = ec.em_map(t_, k_, m_)
    ratios = [errs[i + 1] / errs[i] for i in range(len(errs) - 1) if errs[i + 1] > 1e-9]
    # iterations until no parameter changes by more than 1e-8
    t_, count = s0.copy(), 0
    while True:
        nxt = ec.em_map(t_, k_, m_)
        count += 1
        if float(np.max(np.abs(nxt - t_))) <= 1e-8:
            break
        t_ = nxt
    return fit, j_obs, j_com, eig, ratios[-1], count


hat_f, jobs_f, jcom_f, eig_f, ratio_f, count_f = rate('flutter')
assert np.allclose(hat_f, hat)
assert abs(eig_f[0]) < 1e-6
S('flutter: largest eigenvalue', eig_f[2], 3)
S('flutter: second eigenvalue', eig_f[1], 3)
S('flutter: observed error ratio', ratio_f, 3)
assert abs(ratio_f - eig_f[2]) < 2e-3
FL, BO = '\n| *flutter* |', '\n| *boundary* |'            # the two rows of the rate table
page.text('flutter: iterations to 1e-8', str(count_f), near=FL, window=80)
hat_b, jobs_b, jcom_b, eig_b, ratio_b, count_b = rate('boundari')
kb, mb = ec.load('boundari')
S('boundary: pi hat', hat_b[0], 3)
S('boundary: lam_e hat', hat_b[1], 2)
S('boundary: lam_n hat', hat_b[2], 3)
S('boundary: largest eigenvalue', eig_b[2], 3)
S('boundary: second eigenvalue', eig_b[1], 3)
S('boundary: observed error ratio', ratio_b, 3)
assert abs(ratio_b - eig_b[2]) < 2e-3 and abs(eig_b[0]) < 1e-6
page.text('boundary: iterations to 1e-8', str(count_b), near=BO, window=80)
S('flutter: iterations per decimal digit', math.log(10) / -math.log(eig_f[2]), 1, near=FL, window=80)
S('boundary: iterations per decimal digit', math.log(10) / -math.log(eig_b[2]), 1, near=BO, window=80)
# the mean is preserved by every M step (two-poisson-model, Problem 4): the zero eigenvalue
for t_ in (th0, pt):
    m1 = ec.em_map(t_, ks, ms)
    assert abs(m1[0] * m1[1] + (1 - m1[0]) * m1[2] - mean) < 1e-12

# ---- 5. standard errors ------------------------------------------------------------------------
print('5. Standard errors from the observed information')
se_f = np.sqrt(np.diag(np.linalg.inv(jobs_f)))
se_b = np.sqrt(np.diag(np.linalg.inv(jobs_b)))
S('flutter: se pi', se_f[0], 4)
S('flutter: se lam_e', se_f[1], 3)
S('flutter: se lam_n', se_f[2], 4)
naive_f = math.sqrt(hat[0] * (1 - hat[0]) / n)
naive_b = math.sqrt(hat_b[0] * (1 - hat_b[0]) / n)
S('flutter: se pi if the classes were observed', naive_f, 4)
S('flutter: Wald lower', hat[0] - 1.96 * se_f[0], 4)
S('flutter: Wald upper', hat[0] + 1.96 * se_f[0], 4)
S('flutter: documents lower', n * (hat[0] - 1.96 * se_f[0]), 0, near='with an interval of', window=20)
S('flutter: documents upper', n * (hat[0] + 1.96 * se_f[0]), 0, near='with an interval of', window=20)
S('flutter: elite documents', n * hat[0], 1)
S('boundary: se pi', se_b[0], 4)
S('boundary: se pi if the classes were observed', naive_b, 4)
S('flutter: variance ratio', (naive_f / se_f[0]) ** 2, 3)
S('boundary: variance ratio', (naive_b / se_b[0]) ** 2, 3)

# ---- 6. the single-Poisson point ---------------------------------------------------------------
print('6. The single-Poisson point')
deg = np.array([0.1, mean, mean])
assert np.allclose(ec.em_map(deg, ks, ms), deg, atol=1e-14)
assert float(np.max(np.abs(ec.score(deg, ks, ms)))) < 1e-9          # a stationary point of l
S('single-Poisson log-likelihood', ec.loglik(deg, ks, ms), 2)
curv = 0.1 * 0.9 * n * (var_n - mean) / mean ** 2


def along(delta, w=0.1):
    return ec.loglik(np.array([w, mean + (1 - w) * delta, mean - w * delta]), ks, ms)


h = 1e-4
fd = (along(h) - 2 * along(0.0) + along(-h)) / h ** 2
assert abs(fd - curv) / curv < 1e-5
S('curvature along the split at pi = 0.1', curv, 1)
S('variance minus mean', var_n - mean, 4)
# a start 1 percent away from the single-Poisson point
th = np.array([0.1, 1.01 * mean, 0.99 * mean])
trace = [ec.loglik(th, ks, ms)]
while trace[-1] < lmax - 0.01:
    th = ec.em_map(th, ks, ms)
    trace.append(ec.loglik(th, ks, ms))
S('1 percent start: l after one iteration', trace[1], 2)
S('1 percent start: l after five iterations', trace[5], 2)
page.text('1 percent start: iterations to within 0.01', str(len(trace) - 1), near='within 0.01 of the maximum after', window=10)

# ---- 7. thirty random starts -------------------------------------------------------------------
print('7. Thirty random starts')
ITER = 2000
ends, stall, lowest = [], {}, {}
for seed in range(30):
    rng = np.random.default_rng(7_420_000 + seed)
    th = np.array([rng.uniform(0.05, 0.95), rng.uniform(0.05, 10.0), rng.uniform(0.05, 10.0)])
    prev_l = ec.loglik(th, ks, ms)
    first_stop = None
    need = None
    low = 1.0
    for it in range(1, ITER + 1):
        new = ec.em_map(th, ks, ms)
        l_new = ec.loglik(new, ks, ms)
        assert l_new >= prev_l - 1e-9, (seed, it)            # monotone
        change = float(np.max(np.abs(new - th)))
        if first_stop is None and change <= 1e-8:
            first_stop = (it, l_new, canon(new))
        if need is None and l_new >= lmax - 1e-6:
            need = it
        th, prev_l = new, l_new
        low = min(low, float(new[1]), float(new[2]))
    ends.append(canon(th))
    lowest[seed] = low
    stall[seed] = (first_stop, need)
assert all(np.allclose(e, hat, atol=1e-8) for e in ends)       # all 30 end at the same point
false_stops = [s for s, (fs, _) in stall.items() if fs[1] < lmax - 1e-6]
assert false_stops == [4, 6], false_stops
assert len(false_stops) == 2                               # "the other two runs" on the page
good = sorted(v[1] for s, v in stall.items() if s not in false_stops)
assert len(good) == 28
page.text('other 28 starts: median iterations to within 1e-6 of the maximum',
          str(good[13]) if good[13] == good[14] else str((good[13] + good[14]) / 2), near='after a median of', window=10)
page.text('other 28 starts: largest', str(good[-1]), near='iterations, and at most', window=10)
# each number is tied to its own seed: the anchor is the text immediately before it, window 0
# ("... seeds 4 and 6, took A and B iterations ... At iteration C of the first run and iteration D of the second")
BEFORE = {4: ('seeds 4 and 6, took ', 'At iteration '),
          6: (f'seeds 4 and 6, took {stall[4][1]} and ', 'of the first run and iteration ')}
for seed in false_stops:
    fs, need = stall[seed]
    page.text(f'seed {seed}: iteration at which a 1e-8 rule stops', str(fs[0]), near=BEFORE[seed][1], window=0)
    S(f'seed {seed}: log-likelihood there', fs[1], 2)
    page.text(f'seed {seed}: iterations to within 1e-6', str(need), near=BEFORE[seed][0], window=0)
    assert fs[2][2] < 1e-9
def sci(x_):
    """x in TeX scientific notation, the mantissa rounded half up to one decimal."""
    e_ = math.floor(math.log10(x_))
    return pagecheck_fmt(x_ / 10 ** e_, 1) + r' \times 10^{' + str(e_) + '}'


for seed in false_stops:
    page.text(f'seed {seed}: lowest rate reached', sci(lowest[seed]))
fs = stall[4][0]
S('seed 4: shortfall', lmax - fs[1], 2)
S('seed 4: pi there (larger-mean class)', fs[2][0], 4)
S('seed 4: larger mean there', fs[2][1], 3)
# the zero-inflated point: maximize over (pi, lam_e) with lam_n = 0, by its own EM
m0 = float(ms[ks == 0][0])
m1 = float(ms[ks == 1][0])
w, lam = 0.04, 5.0
for _ in range(5000):
    r0 = w * math.exp(-lam) / (w * math.exp(-lam) + 1 - w)      # posterior of the Poisson class at count 0
    npois = (n - m0) + m0 * r0
    w, lam = npois / n, total / npois
zip_l = m0 * math.log(1 - w + w * math.exp(-lam)) + float(np.dot(ms[ks > 0], math.log(w) + ec.logpois(ks[ks > 0], lam)))
S('zero-inflated: weight of the Poisson class', w, 4)
S('zero-inflated: its mean', lam, 3)
S('zero-inflated: log-likelihood', zip_l, 2)
assert abs(zip_l - fs[1]) < 1e-3 and abs(w - fs[2][0]) < 1e-3
assert abs((1 - w + w * math.exp(-lam)) - m0 / n) < 1e-12   # the zero-inflated fit reproduces the share of zeros
exp1 = n * w * lam * math.exp(-lam)
for seed, word in ((4, 'about 22'), (6, 'about 11')):
    its = math.log(1e-8 / lowest[seed]) / math.log(m1 / exp1)
    assert word == f'about {its:.0f}' and abs(its - round(its)) < 0.4, (seed, its)
    page.text(f'seed {seed}: iterations from the lowest rate to 1e-8', word)
S('zero-inflated: expected documents with one occurrence', exp1, 2)
kappa = m1 / exp1
S('multiplier at the zero-inflated point', kappa, 2)
# the multiplier against the EM map itself, at a tiny lam_n
tiny = np.array([w, lam, 1e-12])
assert abs(ec.em_map(tiny, ks, ms)[2] / 1e-12 - kappa) < 1e-3
# derivative of l with respect to lam_n at the zero-inflated point (not a stationary point)
dl = (m1 * (1 - w) / (w * lam * math.exp(-lam)) - m0 * (1 - w) / (1 - w + w * math.exp(-lam)))
fd = (ec.loglik(np.array([w, lam, 2e-7]), ks, ms) - ec.loglik(np.array([w, lam, 1e-7]), ks, ms)) / 1e-7
assert abs(fd - dl) / dl < 1e-3
S('derivative of l in lam_n at the zero-inflated point', dl, 0)

# ---- 8. the one-parameter example of the figure -------------------------------------------------
print('8. EM for pi alone, the means held at their fitted values (boundary)')
le_b, ln_b = hat_b[1], hat_b[2]
pe = np.exp(ec.logpois(kb, le_b))
pn = np.exp(ec.logpois(kb, ln_b))


def m_pi(w_):
    return float(np.dot(mb, w_ * pe / (w_ * pe + (1 - w_) * pn))) / n


w_ = 0.6
seq = [w_]
for _ in range(400):
    w_ = m_pi(w_)
    seq.append(w_)
assert abs(seq[-1] - hat_b[0]) < 1e-9
jobs1 = float(np.dot(mb, ((pe - pn) / (hat_b[0] * pe + (1 - hat_b[0]) * pn)) ** 2))
jcom1 = n / (hat_b[0] * (1 - hat_b[0]))
rate1 = 1 - jobs1 / jcom1
assert abs((m_pi(hat_b[0] + 1e-6) - m_pi(hat_b[0] - 1e-6)) / 2e-6 - rate1) < 1e-6
S('pi alone: after one step from 0.6', seq[1], 3)
S('pi alone: after two steps', seq[2], 3)
S('pi alone: rate', rate1, 3)
S('pi alone: observed information', jobs1, 0)
S('pi alone: complete information', jcom1, 0)

# ---- 9. worked problems ------------------------------------------------------------------------
print('9. Worked problems')
# Problem 1: two coins. P(heads) = 3/4 for coin A, 1/4 for coin B; coin A chosen with probability w.


def coin_step(w_, heads, tosses):
    rh = w_ * Fr(3, 4) / (w_ * Fr(3, 4) + (1 - w_) * Fr(1, 4))
    rt = w_ * Fr(1, 4) / (w_ * Fr(1, 4) + (1 - w_) * Fr(3, 4))
    return (heads * rh + (tosses - heads) * rt) / tosses


w1 = coin_step(Fr(1, 2), 6, 10)
w2 = coin_step(w1, 6, 10)
assert w1 == Fr(11, 20) and w2 == Fr(781, 1330)
S('coins: second iterate', w2, 4)
assert coin_step(Fr(7, 10), 6, 10) == Fr(7, 10)                     # the fixed point
# rate at 7/10: M'(w) = [h * 3/(1+2w)^2 + (n-h) * 3/(3-2w)^2] / n
wf = Fr(7, 10)
rate_c = (6 * 3 / (1 + 2 * wf) ** 2 + 4 * 3 / (3 - 2 * wf) ** 2) / 10
assert rate_c == Fr(25, 32)
S('coins: rate', rate_c, 4)
j_obs_c = 6 * Fr(4) / (1 + 2 * wf) ** 2 + 4 * Fr(4) / (3 - 2 * wf) ** 2      # -l''(w)
j_com_c = 10 / (wf * (1 - wf))
assert 1 - j_obs_c / j_com_c == rate_c
page.text('coins: observed information', str(j_obs_c))
page.text('coins: complete information', str(j_com_c))
e0, e1, e2 = wf - Fr(1, 2), wf - w1, wf - w2
S('coins: third error', e2, 4)
S('coins: first error ratio', e1 / e0, 3)
S('coins: second error ratio', e2 / e1, 3)
# nine heads in ten: the maximum is on the boundary
w_ = Fr(1, 2)
for _ in range(3):
    w_ = coin_step(w_, 9, 10)
    assert w_ < 1
wfl = 0.5
for _ in range(200):
    rh = wfl * 0.75 / (wfl * 0.75 + (1 - wfl) * 0.25)
    rt = wfl * 0.25 / (wfl * 0.25 + (1 - wfl) * 0.75)
    wfl = (9 * rh + rt) / 10
assert abs(wfl - 1) < 1e-12
assert coin_step(Fr(1), 9, 10) == 1
rate_b = (9 * 3 / Fr(9) + 1 * 3 / Fr(1)) / 10
assert rate_b == Fr(3, 5)
slope = 9 * Fr(2) / 3 - 1 * Fr(2) / 1                               # l'(1) = 9*2/(1+2) - 1*2/(3-2)
assert slope == 4
# Problem 2: censored lifetimes. 7 failures with total 21, 3 units censored at 5.
tsum, r_, n_, c_ = Fr(21), 7, 10, Fr(5)
star = (tsum + (n_ - r_) * c_) / r_
assert star == Fr(36, 7)
S('lifetimes: maximum likelihood estimate', star, 3)
th_, seq_ = Fr(3), [Fr(3)]
for _ in range(3):
    th_ = (tsum + (n_ - r_) * (c_ + th_)) / n_
    seq_.append(th_)
assert seq_[1] == Fr(9, 2) and seq_[2] == Fr(99, 20) and seq_[3] == Fr(1017, 200)
for a, b in zip(seq_, seq_[1:]):
    assert (star - b) / (star - a) == Fr(3, 10)
S('lifetimes: first error', star - seq_[0], 4)
S('lifetimes: second error', star - seq_[1], 4)
S('lifetimes: third error', star - seq_[2], 4)
S('lifetimes: standard error', star / Fr(7) ** Fr(1, 2) if False else float(star) / math.sqrt(7), 3)

page.done()
