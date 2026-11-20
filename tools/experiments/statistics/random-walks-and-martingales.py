"""Numbers for the library article `random-walks-and-martingales` (Random Walks and Martingales), statistics
collection, unit Stochastic Processes and Time Series.

Any Python with NumPy and SciPy (the system Python or the repository environment); about three minutes.
Run from the repository root:

    python tools/experiments/statistics/random-walks-and-martingales.py [--draft]

Sections:
1. Gambler's ruin, exact: the fair game from 20 to 40, and Durrett's roulette example (win probability
   18/38 per one-unit bet); win probabilities and expected durations from the formulas, checked against
   the absorbing-chain equations (fundamental matrix) and by simulation (30 seeds 71,000,000 + s,
   20,000 games each).
2. A martingale that optional stopping does not apply to: the fair walk from 1 stopped at 0; exact
   distributions by counting paths (integers), E[S_{tau ^ n}] = 1, P(tau > n) and E[S_n | tau > n].
3. Peeking at an A/B test: click rate 0.40 in both arms, users in pairs (one per arm), a two-proportion
   z test after every 100 pairs up to 20,000 pairs; the share of experiments ever rejecting, by the largest
   number of pairs allowed; the test martingale on discordant pairs (beta mixture, h = 1 and the h of the
   design rule) with threshold 1/alpha = 20; power when the second arm's rate is 0.42. 30 seeds
   (72,000,000 + s for the null, 72,100,000 + s for the alternative), 2,000 experiments each.
4. Wald's sequential probability ratio test on the discordant pairs, theta = 1/2 against theta_1 (the
   share of discordant pairs won by the second arm when its rate is 0.42), alpha = 0.05, beta = 0.20:
   error rates and mean numbers of discordant pairs, against Wald's bounds and approximations. 30 seeds
   (73,000,000 + s), 2,000 tests under each hypothesis.
5. The normal-mixture boundary on the z scale, checked by numerical integration.
6. Worked problems.
"""
import math
import os
import sys
from fractions import Fraction as F

import numpy as np
from scipy import integrate, special, stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pagecheck import Page  # noqa: E402

page = Page('random-walks-and-martingales', allow_missing=('--draft' in sys.argv))
Z975 = stats.norm.ppf(0.975)


def med_iqr(values):
    a = np.asarray(values, dtype=float)
    q = np.percentile(a, [25, 50, 75])
    return float(q[1]), float(q[0]), float(q[2])


def show3(label, values, places, near=None, section=None):
    m, lo, hi = med_iqr(values)
    page.show(label + ' median', m, places, near=near, section=section)
    page.show(label + ' q1', lo, places, near=near, section=section)
    page.show(label + ' q3', hi, places, near=near, section=section)
    return m, lo, hi


# ------------------------------------------------------------------ 1. gambler's ruin
def ruin_exact(p, a, b):
    """P_a(reach b before 0) and E_a[duration] for steps +1 w.p. p, -1 w.p. q, as Fractions."""
    p = F(p)
    q = 1 - p
    if p == q:
        return F(a, b), F(a * (b - a))
    r = q / p
    win = (r ** a - 1) / (r ** b - 1)
    dur = F(a) / (q - p) - F(b) / (q - p) * (1 - r ** a) / (1 - r ** b)
    return win, dur


def ruin_chain(p, a, b):
    """The same numbers from the absorbing chain: N = (I - Q)^{-1}, B = N R, t = N 1."""
    m = b - 1                                   # transient states 1..b-1
    Q = np.zeros((m, m))
    R = np.zeros((m, 2))                        # columns: absorbed at 0, absorbed at b
    for i in range(1, b):
        if i + 1 < b:
            Q[i - 1, i] = p
        else:
            R[i - 1, 1] = p
        if i - 1 > 0:
            Q[i - 1, i - 2] = 1 - p
        else:
            R[i - 1, 0] = 1 - p
    N = np.linalg.inv(np.eye(m) - Q)
    B = N @ R
    t = N @ np.ones(m)
    return B[a - 1, 1], t[a - 1]


fair_win, fair_dur = ruin_exact(F(1, 2), 20, 40)
assert fair_win == F(1, 2) and fair_dur == 400
rou_p = F(18, 38)
rou_win, rou_dur = ruin_exact(rou_p, 20, 40)
cw, ct = ruin_chain(float(rou_p), 20, 40)
assert abs(cw - float(rou_win)) < 1e-12 and abs(ct - float(rou_dur)) < 1e-9
cw2, ct2 = ruin_chain(0.5, 20, 40)
assert abs(cw2 - 0.5) < 1e-12 and abs(ct2 - 400) < 1e-9
print('roulette: win', float(rou_win), 'duration', float(rou_dur))
page.show('roulette win', rou_win, 4, near='roulette')
page.show('roulette duration', rou_dur, 1, near='bets')
page.show('fair duration', 400, 0, near='400')
# the win probability of the unfair game from other starts: ruined from 20 needing 1 to reach 21 etc.
# simulation
sim_win, sim_dur = [], []
for s in range(30):
    rng = np.random.default_rng(71_000_000 + s)
    G = 20_000
    x = np.full(G, 20)
    steps = np.zeros(G, dtype=np.int64)
    alive = np.ones(G, bool)
    while alive.any():
        idx = np.flatnonzero(alive)
        up = rng.random(len(idx)) < float(rou_p)
        x[idx] += np.where(up, 1, -1)
        steps[idx] += 1
        alive[idx] = (x[idx] > 0) & (x[idx] < 40)
    sim_win.append(F(int((x == 40).sum()), G))
    sim_dur.append(steps.mean())
show3('sim roulette win', [float(v) for v in sim_win], 4, near='simulated')
show3('sim roulette duration', sim_dur, 1, near='mean number of bets')
lo_w, hi_w = min(sim_win), max(sim_win)
assert lo_w <= rou_win <= hi_w
print('roulette runs range', float(lo_w), float(hi_w))
page.show('roulette runs min', lo_w, 4, near='range of the 30 runs')
page.show('roulette runs max', hi_w, 4, near='range of the 30 runs')

# expected loss: Wald's identity E[S_tau] - 20 = (p - q) E[tau]
loss = (rou_win * 40 - 20)
assert loss == (2 * rou_p - 1) * rou_dur
page.show('roulette expected loss', -loss, 2, near='loss')

# ------------------------------------------------------------------ 2. walk from 1 stopped at 0
# counts of paths: c[k] = number of paths of length n from 1, never at 0 before, now at k (k >= 1),
# absorbed mass at 0 tracked separately
def stopped_walk(nmax, report):
    c = {1: 1}
    absorbed = 0           # number of paths (weighted by 2^(nmax - time)) is awkward; use Fractions
    probs = {1: F(1)}
    p0 = F(0)
    out = {}
    for n in range(1, nmax + 1):
        new = {}
        for k, pr in probs.items():
            for d in (1, -1):
                j = k + d
                if j == 0:
                    p0 += pr / 2
                else:
                    new[j] = new.get(j, F(0)) + pr / 2
        probs = new
        if n in report:
            alive = sum(probs.values())
            mean_alive = sum(k * pr for k, pr in probs.items())
            assert mean_alive == 1                       # E[S_{tau ^ n}] = 1 (the stopped part is 0)
            assert alive + p0 == 1
            out[n] = (alive, mean_alive / alive)
    return out


sw = stopped_walk(1000, {10, 100, 1000})
for n, (alive, cond) in sw.items():
    print('stopped walk n =', n, 'P(tau > n) =', float(alive), 'E[S_n | tau > n] =', float(cond))
    page.show(f'P(tau > {n})', alive, 4, near='P(\\tau >')
    page.show(f'E[S | tau > {n}]', cond, 2, near='P(\\tau >')

# ------------------------------------------------------------------ 3. peeking at an A/B test
PA = 0.40
BATCH, LOOKS = 100, 200                      # 20,000 pairs
NMAX_SHOWN = [100, 200, 500, 1000, 2000, 5000, 10000, 20000]


def design_h(pa, pb):
    th1 = pb * (1 - pa) / (pb * (1 - pa) + pa * (1 - pb))
    # prior standard deviation of Beta(h, h) is 1 / (2 sqrt(2h + 1)); match it to th1 - 1/2
    h = (1 / (4 * (th1 - 0.5) ** 2) - 1) / 2
    return th1, h


TH1, H_RAW = design_h(0.40, 0.42)
H_DES = round(H_RAW)
print('theta_1 =', TH1, 'design h =', H_RAW, '->', H_DES)
page.show('theta1', TH1, 4, near='theta_1')
page.show('h design', H_DES, 0, near='h =')


def log_mixture(k, m, h):
    """ln of 2^m B(k + h, m - k + h) / B(h, h): the beta-mixture likelihood ratio of k wins in m."""
    return m * math.log(2) + special.betaln(k + h, m - k + h) - special.betaln(h, h)


def simulate_ab(pb, seed, E=2000):
    rng = np.random.default_rng(seed)
    probs = [PA * (1 - pb), (1 - PA) * pb, PA * pb, (1 - PA) * (1 - pb)]   # A only, B only, both, neither
    draws = rng.multinomial(BATCH, probs, size=(E, LOOKS))
    cum = np.cumsum(draws, axis=1)
    a_only, b_only, both = cum[:, :, 0], cum[:, :, 1], cum[:, :, 2]
    n = BATCH * np.arange(1, LOOKS + 1)[None, :]
    cA, cB = a_only + both, b_only + both
    pbar = (cA + cB) / (2 * n)
    se = np.sqrt(pbar * (1 - pbar) * 2 / n)
    z = np.where(se > 0, (cB - cA) / n / np.where(se > 0, se, 1), 0.0)
    naive = np.abs(z) >= Z975
    m = a_only + b_only
    k = b_only
    lam = {}
    for h in (1, H_DES):
        lm = m * math.log(2) + special.betaln(k + h, m - k + h) - special.betaln(h, h)
        lam[h] = lm >= math.log(20)
    return naive, lam, z


null_rates = {nm: [] for nm in NMAX_SHOWN}
mart_null = {1: [], H_DES: []}
single_null = []
for s in range(30):
    naive, lam, z = simulate_ab(PA, 72_000_000 + s)
    for nm in NMAX_SHOWN:
        L = nm // BATCH
        null_rates[nm].append(F(int(naive[:, :L].any(axis=1).sum()), naive.shape[0]))
    single_null.append(F(int(naive[:, -1].sum()), naive.shape[0]))
    for h in mart_null:
        mart_null[h].append(F(int(lam[h].any(axis=1).sum()), naive.shape[0]))
for nm in NMAX_SHOWN:
    m_, lo_, hi_ = med_iqr([float(v) for v in null_rates[nm]])
    print('peeking up to', nm, 'pairs:', m_, lo_, hi_)
    page.show(f'peek {nm}', m_, 3, near='pairs')
show3('peek 20000', [float(v) for v in null_rates[20000]], 3, near='interquartile')
show3('single test at 20,000', [float(v) for v in single_null], 3, near='single')
for h in mart_null:
    show3(f'martingale h={h} null', [float(v) for v in mart_null[h]], 3, near='martingale')

# power under the alternative 0.42
pow_fixed, pow_mart, stop_mart = [], {1: [], H_DES: []}, {1: [], H_DES: []}
pow_mart95 = {1: [], H_DES: []}
for s in range(30):
    naive, lam, z = simulate_ab(0.42, 72_100_000 + s)
    pow_fixed.append(F(int(naive[:, 94].sum()), naive.shape[0]))      # single test at 9,500 pairs
    for h in lam:
        rej = lam[h].any(axis=1)
        pow_mart[h].append(F(int(rej.sum()), naive.shape[0]))
        pow_mart95[h].append(F(int(lam[h][:, :95].any(axis=1).sum()), naive.shape[0]))
        first = np.argmax(lam[h], axis=1)
        stop_mart[h].append(float(np.median(BATCH * (first[rej] + 1))))
show3('power fixed 9500', [float(v) for v in pow_fixed], 3, near='9,500')
for h in pow_mart:
    show3(f'power martingale h={h}', [float(v) for v in pow_mart[h]], 3, near='power')
    show3(f'median stop h={h}', stop_mart[h], 0, near='stopped')
    show3(f'power by 9500 h={h}', [float(v) for v in pow_mart95[h]], 3, near='9,500')

# Ville: the threshold 20 = 1/alpha
page.show('threshold', 20, 0, near='1/\\alpha')

# ------------------------------------------------------------------ 4. Wald's SPRT on discordant pairs
ALPHA, BETA = 0.05, 0.20
A_W, B_W = (1 - BETA) / ALPHA, BETA / (1 - ALPHA)
page.show('A', A_W, 0, near='A =')
page.show('B', B_W, 4, near='B =')
z_win, z_lose = math.log(TH1 / 0.5), math.log((1 - TH1) / 0.5)
mu0 = 0.5 * z_win + 0.5 * z_lose                 # E_0[Z] = -D(f0 || f1) < 0
mu1 = TH1 * z_win + (1 - TH1) * z_lose           # E_1[Z] = D(f1 || f0) > 0
asn0 = (ALPHA * math.log(A_W) + (1 - ALPHA) * math.log(B_W)) / mu0
asn1 = ((1 - BETA) * math.log(A_W) + BETA * math.log(B_W)) / mu1
print('Wald approx ASN0', asn0, 'ASN1', asn1)
page.show('ASN0 approx', asn0, 0, near='approximation')
page.show('ASN1 approx', asn1, 0, near='approximation')
lnA, lnB = math.log(A_W), math.log(B_W)


def sprt(theta, rng, E=2000, block=2000):
    llr = np.zeros(E)
    done = np.zeros(E, bool)
    reject = np.zeros(E, bool)
    n = np.zeros(E, dtype=np.int64)
    while not done.all():
        idx = np.flatnonzero(~done)
        x = rng.random((len(idx), block)) < theta
        steps = np.where(x, z_win, z_lose)
        path = llr[idx, None] + np.cumsum(steps, axis=1)
        hitA = path >= lnA
        hitB = path <= lnB
        hit = hitA | hitB
        any_hit = hit.any(axis=1)
        first = np.argmax(hit, axis=1)
        r = np.arange(len(idx))
        fin = idx[any_hit]
        n[fin] += first[any_hit] + 1
        reject[fin] = hitA[r[any_hit], first[any_hit]]
        done[fin] = True
        cont = idx[~any_hit]
        llr[cont] = path[~any_hit, -1]
        n[cont] += block
    return reject, n


a_hat, b_hat, n0, n1 = [], [], [], []
for s in range(30):
    rng = np.random.default_rng(73_000_000 + s)
    rej0, nn0 = sprt(0.5, rng)
    rej1, nn1 = sprt(TH1, rng)
    a_hat.append(F(int(rej0.sum()), len(rej0)))
    b_hat.append(F(int((~rej1).sum()), len(rej1)))
    n0.append(nn0.mean())
    n1.append(nn1.mean())
show3('SPRT alpha', [float(v) for v in a_hat], 4, near='Type I')
show3('SPRT beta', [float(v) for v in b_hat], 3, near='Type II')
show3('SPRT n0', n0, 0, near='numbers of discordant pairs had medians')
show3('SPRT n1', n1, 0, near='numbers of discordant pairs had medians')
# discordant pairs to pairs: divide by the probability that a pair is discordant
d0 = 2 * PA * (1 - PA)
d1 = PA * (1 - 0.42) + 0.42 * (1 - PA)
page.show('d0', d0, 2, near='discordant')
page.show('d1', d1, 3, near='discordant')
page.show('pairs0', med_iqr(n0)[0] / d0, 0, near='pairs')
page.show('pairs1', med_iqr(n1)[0] / d1, 0, near='pairs')
# fixed-sample test of theta with the same alpha and beta (one-sided z on discordant pairs)
nfix = ((stats.norm.ppf(1 - ALPHA) * 0.5 + stats.norm.ppf(1 - BETA) * math.sqrt(TH1 * (1 - TH1)))
        / (TH1 - 0.5)) ** 2
page.show('fixed n discordant', math.ceil(nfix), 0, near='fixed')
page.show('SPRT share of fixed, null', 100 * med_iqr(n0)[0] / math.ceil(nfix), 0, near='fixed sample')
page.show('SPRT share of fixed, alt', 100 * med_iqr(n1)[0] / math.ceil(nfix), 0, near='fixed sample')

# ------------------------------------------------------------------ 5. the normal-mixture boundary
def mixture_lr(z, n, rho):
    """Closed form of the N(0, tau) mixture of normal likelihood ratios, rho = tau^2 / sigma^2."""
    return (1 + n * rho) ** -0.5 * math.exp(n * z * z * rho / (2 * (1 + n * rho)))


def mixture_lr_numeric(z, n, rho):
    # sigma = 1, tau = sqrt(rho); S = z sqrt(n); integrate exp(d S - n d^2 / 2) over d ~ N(0, tau)
    tau = math.sqrt(rho)
    S = z * math.sqrt(n)
    f = lambda d: math.exp(d * S - n * d * d / 2) * stats.norm.pdf(d, 0, tau)
    return integrate.quad(f, -1, 1, points=[S / n], limit=200)[0]


for z_, n_, r_ in ((1.5, 100, 0.01), (2.5, 1000, 0.001), (3.0, 50, 0.05)):
    assert abs(mixture_lr(z_, n_, r_) / mixture_lr_numeric(z_, n_, r_) - 1) < 1e-7


def boundary(n, rho, alpha=0.05):
    return math.sqrt((1 + 1 / (n * rho)) * (math.log(1 + n * rho) + 2 * math.log(1 / alpha)))


RHO = 1e-3
for n_ in (10 ** 4, 10 ** 6, 10 ** 8):
    b_ = boundary(n_, RHO)
    assert abs(mixture_lr(b_, n_, RHO) - 20) < 1e-6
    page.show(f'boundary n={n_}', b_, 2, near='boundary')
    lil = math.sqrt(2 * math.log(math.log(n_)))
    page.show(f'lil n={n_}', lil, 2, near='iterated')

# ------------------------------------------------------------------ 6. worked problems
# Problem 1: fair game from 3 to 10: win 3/10, duration 21; with p = 0.6: exact
w1, d1_ = ruin_exact(F(1, 2), 3, 10)
page.show('P1 fair win', w1, 1, section='Worked problems')
page.show('P1 fair dur', d1_, 0, section='Worked problems')
w2, d2 = ruin_exact(F(3, 5), 3, 10)
page.show('P1 p=0.6 win', w2, 4, section='Worked problems')
page.show('P1 p=0.6 dur', d2, 2, section='Worked problems')
assert 10 * w2 - 3 == F(1, 5) * d2                      # Wald's identity
page.show('P1 Wald', 10 * w2 - 3, 3, section='Worked problems')
# Problem 2: Ville bound for the fair walk: P(max (q/p)^S ...) - use the exponential martingale of a fair
# coin bet: wealth doubling; P(sup W_n >= 32) <= 1/32 for W_0 = 1
page.show('P2 bound', F(1, 32), 5, section='Worked problems')
# exact for the bet-everything strategy: reaching 32 needs 5 straight wins
page.show('P2 exact', F(1, 2) ** 5, 5, section='Worked problems')
# Problem 3: SPRT bounds with A = 16, B = 0.2105: alpha' <= 1/A, beta' <= B
page.show('P3 1/A', 1 / A_W, 4, section='Worked problems')
# Problem 4: the discordant-pair mixture after k = 60 wins in m = 100 with h = 1
lm = log_mixture(60, 100, 1)
page.show('P4 Lambda', math.exp(lm), 2, section='Worked problems')
lm2 = log_mixture(62, 100, 1)
page.show('P4 Lambda 62', math.exp(lm2), 2, section='Worked problems')
pval = 2 * stats.binom.sf(59, 100, 0.5)
page.show('P4 two-sided p', pval, 4, section='Worked problems')
page.show('P4 1/Lambda', math.exp(-lm), 3, section='Worked problems')
assert min(1.0, math.exp(-lm)) == 1.0                       # the single-look p-value is 1
lam10 = math.exp(log_mixture(10, 10, 1))
assert abs(lam10 - 1024 / 11) < 1e-9
page.show('P4 Lambda_10', lam10, 1, section='Worked problems')
page.show('P4 peek 100 looks', med_iqr([float(v) for v in null_rates[10000]])[0], 3, near='100 looks')
page.done()
