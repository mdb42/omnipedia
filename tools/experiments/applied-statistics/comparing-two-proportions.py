"""Numbers for the MTH 645 article comparing-two-proportions.

Part 1: populations: men and women aged 18-39 in the NHANES hypertension population, and men and
  women of all ages; the true differences, relative risks and odds ratios.
Part 2: worked comparison: 80 men and 80 women aged 18-39 (seed 4): proportions, pooled
  proportion, pooled and unpooled standard errors, z, p-values, 95% interval for the difference;
  the 2 x 2 table, expected counts, Pearson's chi-square, z^2, Yates' corrected chi-square,
  Fisher's exact test; relative risk and odds ratio.
Part 3: exact size (double binomial sum) of the pooled z test and of the unpooled-SE test at
  p1 = p2 = the prevalence at ages 18-39 (0.2294) for n = 20, 40, 80 per group; exact coverage of the Wald interval for the
  difference at the true proportions for the same n.
Part 4: sample size per group for 80% and 90% power: the pooled formula and the unpooled
  formula; exact power of the pooled test at each; simulation from the finite populations
  (30 seeds x 10,000); and the all-ages comparison of men and women.
Writes data/comparing-two-proportions.json for the figure script.

Run: python tools/experiments/applied-statistics/comparing-two-proportions.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import proportions as pr  # noqa: E402

SLUG = 'comparing-two-proportions'
Phi = sd.N01.cdf
z975, z80, z90 = sd.z(0.975), sd.z(0.80), sd.z(0.90)
out = {}

print('=== Part 1: populations ===')
B = pr.nhanes_bp_status()
Y = B[(B.age >= 18) & (B.age <= 39)]
men = Y[Y.sex == 1].htn.to_numpy()
women = Y[Y.sex == 2].htn.to_numpy()
P1, P2 = men.mean(), women.mean()
P0 = round(float(Y.htn.mean()), 4)   # both sexes, ages 18-39
print(f'men 18-39: N = {len(men)}, p1 = {P1:.4f}; women 18-39: N = {len(women)}, p2 = {P2:.4f}')
print(f'difference {P1 - P2:.4f}; RR {P1 / P2:.3f}; OR {P1 / (1 - P1) / (P2 / (1 - P2)):.3f}')
am = B[B.sex == 1].htn.mean()
aw = B[B.sex == 2].htn.mean()
print(f'all ages: men {am:.4f}, women {aw:.4f}, difference {am - aw:.4f}')

print('\n=== Part 2: worked comparison, 80 + 80 (seed 4) ===')
n1 = n2 = 80
g = np.random.default_rng(4)
x1 = int(g.choice(men, n1, replace=False).sum())
x2 = int(g.choice(women, n2, replace=False).sum())
p1, p2 = x1 / n1, x2 / n2
zv, pp, se0 = pr.pooled_z(x1, n1, x2, n2)
print(f'x1 = {x1}, p1-hat = {p1:.4f}; x2 = {x2}, p2-hat = {p2:.4f}; difference {p1 - p2:.4f}')
print(f'pooled p = {pp:.4f}; pooled SE = {se0:.5f}; z = {zv:.4f}; two-sided p = {pr.p_two_sided_z(zv):.5f}')
seu = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
print(f'unpooled SE = {seu:.5f}; 95% interval ({p1 - p2 - z975 * seu:.4f}, {p1 - p2 + z975 * seu:.4f}); '
      f'unpooled z = {(p1 - p2) / seu:.4f}')
a, b, c, d = x1, n1 - x1, x2, n2 - x2
N = a + b + c + d
obs = np.array([[a, b], [c, d]], float)
row = obs.sum(1)
col = obs.sum(0)
exp = np.outer(row, col) / N
X2 = float(((obs - exp) ** 2 / exp).sum())
print(f'table [[{a}, {b}], [{c}, {d}]]; expected {exp.round(2).tolist()}')
print(f'chi-square = {X2:.4f}; z^2 = {zv ** 2:.4f}; p (1 df) = {1 - sd.chi2_cdf(X2, 1):.5f}; '
      f'shortcut N(ad - bc)^2/(r1 r2 c1 c2) = {N * (a * d - b * c) ** 2 / (row[0] * row[1] * col[0] * col[1]):.4f}')
Y2 = float(((np.abs(obs - exp) - 0.5) ** 2 / exp).sum())
print(f'Yates corrected chi-square = {Y2:.4f}, p = {1 - sd.chi2_cdf(Y2, 1):.5f}')


def lc(n_, k_):
    return math.lgamma(n_ + 1) - math.lgamma(k_ + 1) - math.lgamma(n_ - k_ + 1)


r1, c1 = int(row[0]), int(col[0])
ks = range(max(0, r1 + c1 - N), min(r1, c1) + 1)
hp = {k_: math.exp(lc(c1, k_) + lc(N - c1, r1 - k_) - lc(N, r1)) for k_ in ks}
fisher = sum(v for v in hp.values() if v <= hp[a] * (1 + 1e-7))
print(f'Fisher exact two-sided p = {fisher:.5f}')
rr = p1 / p2
orr = (a * d) / (b * c)
print(f'sample RR = {rr:.3f}; OR = {orr:.3f}')

print('\n=== Part 3: exact size and coverage ===')


def two_sample_reject(n1, n2, kind):
    x1s = np.arange(n1 + 1)[:, None]
    x2s = np.arange(n2 + 1)[None, :]
    q1, q2 = x1s / n1, x2s / n2
    with np.errstate(divide='ignore', invalid='ignore'):
        if kind == 'pooled':
            pp_ = (x1s + x2s) / (n1 + n2)
            se_ = np.sqrt(pp_ * (1 - pp_) * (1 / n1 + 1 / n2))
        else:
            se_ = np.sqrt(q1 * (1 - q1) / n1 + q2 * (1 - q2) / n2)
        zz = (q1 - q2) / se_
    return np.where(np.isfinite(zz), np.abs(zz) >= z975, np.abs(q1 - q2) > 0)


def prob(n1, n2, pa, pb, mask):
    return float(pr.binom_pmf(n1, pa) @ mask.astype(float) @ pr.binom_pmf(n2, pb))


for nn in (20, 40, 80):
    sp = prob(nn, nn, P0, P0, two_sample_reject(nn, nn, 'pooled'))
    su = prob(nn, nn, P0, P0, two_sample_reject(nn, nn, 'unpooled'))
    x1s = np.arange(nn + 1)[:, None] / nn
    x2s = np.arange(nn + 1)[None, :] / nn
    se_ = np.sqrt(x1s * (1 - x1s) / nn + x2s * (1 - x2s) / nn)
    cov = (np.abs(x1s - x2s - (P1 - P2)) <= z975 * se_)
    cv = prob(nn, nn, P1, P2, cov)
    print(f'n = {nn} per group: size pooled {sp:.4f}, unpooled {su:.4f}; Wald CI coverage at '
          f'({P1:.4f}, {P2:.4f}) = {cv:.4f}')
print(f'power at n = 80 per group, pooled test: {prob(80, 80, P1, P2, two_sample_reject(80, 80, "pooled")):.4f}')

print('\n=== Part 4: sample size ===')


def n_pooled(p1, p2, za, zb):
    pb = (p1 + p2) / 2
    return ((za * math.sqrt(2 * pb * (1 - pb)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) / (p1 - p2)) ** 2


def n_unpooled(p1, p2, za, zb):
    return (za + zb) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p1 - p2) ** 2


def normal_power(n, p1, p2, za):
    pb = (p1 + p2) / 2
    return Phi((abs(p1 - p2) * math.sqrt(n) - za * math.sqrt(2 * pb * (1 - pb)))
               / math.sqrt(p1 * (1 - p1) + p2 * (1 - p2)))


curve = {}
for pw, zb in ((0.80, z80), (0.90, z90)):
    a1, a2 = n_pooled(P1, P2, z975, zb), n_unpooled(P1, P2, z975, zb)
    na, nb = math.ceil(a1), math.ceil(a2)
    ea = prob(na, na, P1, P2, two_sample_reject(na, na, 'pooled'))
    eb = prob(nb, nb, P1, P2, two_sample_reject(nb, nb, 'pooled'))
    print(f'power {pw}: pooled formula {a1:.2f} -> {na} (exact power {ea:.4f}); unpooled formula '
          f'{a2:.2f} -> {nb} (exact power {eb:.4f})')
    for m in range(nb - 3, na + 4):
        pass
nn = math.ceil(n_pooled(P1, P2, z975, z80))
ns = list(range(20, 161))
curve = [prob(m, m, P1, P2, two_sample_reject(m, m, 'pooled')) for m in ns]
first = next(m for m, v in zip(ns, curve) if v >= 0.8)
print(f'smallest n per group with exact power >= 0.80: {first}; normal-formula power curve at 40, 80, 120: '
      f'{normal_power(40, P1, P2, z975):.4f}, {normal_power(80, P1, P2, z975):.4f}, {normal_power(120, P1, P2, z975):.4f}; '
      f'exact {curve[20]:.4f}, {curve[60]:.4f}, {curve[100]:.4f}')
out['power'] = dict(n=ns, exact=curve, normal=[normal_power(m, P1, P2, z975) for m in ns], nplan=nn)
sims = []
for seed in range(30):
    gg = np.random.default_rng(seed)
    r = 0
    for _ in range(10_000):
        u = int(gg.choice(men, nn, replace=False).sum())
        v = int(gg.choice(women, nn, replace=False).sum())
        r += abs(pr.pooled_z(u, nn, v, nn)[0]) >= z975
    sims.append(r / 10_000)
md, q1, q3 = sd.median_iqr(sims)
print(f'simulated power at n = {nn} per group from the finite populations: median {md:.4f} '
      f'(IQR {q1:.4f} to {q3:.4f})')
for pw, zb in ((0.80, z80), (0.90, z90)):
    print(f'all ages, men {am:.4f} vs women {aw:.4f}, power {pw}: pooled formula '
          f'{n_pooled(am, aw, z975, zb):.1f}, unpooled {n_unpooled(am, aw, z975, zb):.1f}')

sd.save(SLUG, out)

print('\n== Reference pass (Nov 2026)')
assert (x1, x2, n1, n2) == (26, 9, 80, 80) and (a, b, c, d) == (26, 54, 9, 71)


def newcombe(xa, na, xb, nb, conf=0.95):
    """Newcombe's (1998) interval for pa - pb from the two Wilson intervals (his method 10)."""
    la, ua = pr.wilson(xa, na, conf)
    lb, ub = pr.wilson(xb, nb, conf)
    pa_, pb_ = np.asarray(xa, float) / na, np.asarray(xb, float) / nb
    dd = pa_ - pb_
    return dd - np.sqrt((pa_ - la) ** 2 + (ub - pb_) ** 2), dd + np.sqrt((ua - pa_) ** 2 + (pb_ - lb) ** 2)


w1 = [float(v) for v in pr.wilson(x1, n1)]
w2 = [float(v) for v in pr.wilson(x2, n2)]
nl, nu = (float(v) for v in newcombe(x1, n1, x2, n2))
print(f'Wilson: men ({w1[0]:.4f}, {w1[1]:.4f}), women ({w2[0]:.4f}, {w2[1]:.4f}); Newcombe interval for the difference '
      f'({nl:.4f}, {nu:.4f}); pieces {p1 - w1[0]:.4f}, {w2[1] - p2:.4f}, {w1[1] - p1:.4f}, {p2 - w2[0]:.4f}')
cov_new = {}
for nn_ in (20, 40, 80):
    xa = np.arange(nn_ + 1)[:, None]
    xb = np.arange(nn_ + 1)[None, :]
    lo_n, hi_n = newcombe(xa, nn_, xb, nn_)
    cov_new[nn_] = prob(nn_, nn_, P1, P2, (lo_n <= P1 - P2) & (P1 - P2 <= hi_n))
    se_w = np.sqrt(xa / nn_ * (1 - xa / nn_) / nn_ + xb / nn_ * (1 - xb / nn_) / nn_)
    cov_w = prob(nn_, nn_, P1, P2, np.abs(xa / nn_ - xb / nn_ - (P1 - P2)) <= z975 * se_w)
    print(f'  n = {nn_} per group: exact coverage at ({P1:.4f}, {P2:.4f}): Newcombe {cov_new[nn_]:.4f}, Wald {cov_w:.4f}')
    assert (lo_n >= -1 - 1e-12).all() and (hi_n <= 1 + 1e-12).all()

# Fisher's exact test: the conditional distribution of a given both margins is hypergeometric
for pp_ in (0.1, 0.2188, 0.6):
    num = np.array([math.exp(lc(n1, k_) + lc(n2, c1 - k_)) * pp_ ** c1 * (1 - pp_) ** (N - c1) if 0 <= c1 - k_ <= n2 else 0.0
                    for k_ in ks])
    cond = num / num.sum()
    assert np.allclose(cond, [hp[k_] for k_ in ks], atol=1e-12)                       # free of p
    assert np.allclose(cond, [math.exp(lc(n1, k_) + lc(n2, c1 - k_) - lc(N, c1)) for k_ in ks], atol=1e-12)
assert abs(sum(hp.values()) - 1) < 1e-12 and list(ks) == list(range(0, 36))
assert all(abs(hp[k_] - hp[35 - k_]) < 1e-12 for k_ in ks)                            # n1 = n2: symmetric
as_extreme = [k_ for k_ in ks if hp[k_] <= hp[a] * (1 + 1e-7)]
assert as_extreme == list(range(0, 10)) + list(range(26, 36))
upper = sum(hp[k_] for k_ in range(26, 36))
print(f'Fisher: P(a = 26) = {hp[26]:.6f}, P(a = 27) = {hp[27]:.6f}, P(a = 28) = {hp[28]:.6f}; P(a >= 26) = {upper:.6f}; '
      f'two-sided 2 x that = {2 * upper:.5f}; mean {sum(k_ * v for k_, v in hp.items()):.2f}')
assert abs(2 * upper - fisher) < 1e-12 and round(fisher, 5) == 0.00193

print('\n-- Worked problems')
# Problem 1: tuberculin skin tests: 24.7% of 97 who share needles, 17.4% of 161 who do not
xa_, na_, xb_, nb_ = 24, 97, 28, 161
assert round(100 * xa_ / na_, 1) == 24.7 and round(100 * xb_ / nb_, 1) == 17.4
assert [round(100 * v / na_, 1) for v in (23, 25)] != [24.7, 24.7] and [round(100 * v / nb_, 1) for v in (27, 29)] != [17.4, 17.4]
zq, ppq, seq0 = pr.pooled_z(xa_, na_, xb_, nb_)
pa_, pb_ = xa_ / na_, xb_ / nb_
pq = pr.p_two_sided_z(zq)
seq_u = math.sqrt(pa_ * (1 - pa_) / na_ + pb_ * (1 - pb_) / nb_)
ci_q = (pa_ - pb_ - z975 * seq_u, pa_ - pb_ + z975 * seq_u)
nq = [float(v) for v in newcombe(xa_, na_, xb_, nb_)]
obs_q = np.array([[xa_, na_ - xa_], [xb_, nb_ - xb_]], float)
exp_q = np.outer(obs_q.sum(1), obs_q.sum(0)) / obs_q.sum()
x2_q = float(((obs_q - exp_q) ** 2 / exp_q).sum())
print(f'P1 p1 = {pa_:.4f}, p2 = {pb_:.4f}, difference {pa_ - pb_:.4f}; pooled {ppq:.4f}; SE0 = {seq0:.5f}; z = {zq:.4f}; '
      f'p = {pq:.4f}; unpooled SE = {seq_u:.5f}, margin {z975 * seq_u:.4f}, interval ({ci_q[0]:.4f}, {ci_q[1]:.4f}); '
      f'Newcombe ({nq[0]:.4f}, {nq[1]:.4f}); expected counts {exp_q.round(1).tolist()}; chi-square {x2_q:.4f}')
assert abs(x2_q - zq ** 2) < 1e-9 and exp_q.min() > 5

# Problem 2: Fisher's exact test on a small table: 15 young men and 15 young women (seed 1)
g_rp = np.random.default_rng(1)
s_m = int(g_rp.choice(men, 15, replace=False).sum())
s_w = int(g_rp.choice(women, 15, replace=False).sum())
m_tot = s_m + s_w
hp2 = {k_: math.comb(15, k_) * math.comb(15, m_tot - k_) / math.comb(30, m_tot) for k_ in range(max(0, m_tot - 15), min(15, m_tot) + 1)}
fisher2 = sum(v for v in hp2.values() if v <= hp2[s_m] * (1 + 1e-7))
z_s, pp_s, se_s = pr.pooled_z(s_m, 15, s_w, 15)
obs_s = np.array([[s_m, 15 - s_m], [s_w, 15 - s_w]], float)
exp_s = np.outer(obs_s.sum(1), obs_s.sum(0)) / 30
yates_s = float(((np.abs(obs_s - exp_s) - 0.5) ** 2 / exp_s).sum())
print(f'P2 15 men: {s_m} with hypertension; 15 women: {s_w}; total {m_tot}; hypergeometric probabilities '
      f'{ {k_: round(v, 5) for k_, v in hp2.items()} }; Fisher two-sided p = {fisher2:.4f}; expected {exp_s.round(1).tolist()}; '
      f'z = {z_s:.4f}, p = {pr.p_two_sided_z(z_s):.4f}; Yates chi-square {yates_s:.4f}, p = {1 - sd.chi2_cdf(yates_s, 1):.4f}')

# Problem 3: sample size for adults aged 40 to 59 against adults aged 60 and over
A40 = B[(B.age >= 40) & (B.age <= 59)].htn
A60 = B[B.age >= 60].htn
p40, p60 = float(A40.mean()), float(A60.mean())
assert (len(A40), int(A40.sum()), len(A60), int(A60.sum())) == (1574, 919, 1912, 1529)
res3 = {}
for pw_, zb in ((0.80, z80), (0.90, z90)):
    raw_p, raw_u = n_pooled(p60, p40, z975, zb), n_unpooled(p60, p40, z975, zb)
    n_p = math.ceil(raw_p)
    res3[pw_] = (raw_p, n_p, prob(n_p, n_p, p60, p40, two_sample_reject(n_p, n_p, 'pooled')), raw_u)
    print(f'P3 {p40:.4f} vs {p60:.4f}, difference {p60 - p40:.4f}, power {pw_}: pooled formula {raw_p:.2f} -> {n_p} '
          f'(exact power {res3[pw_][2]:.4f}); simpler formula {raw_u:.2f}')
pbar3 = (p40 + p60) / 2
print(f'   p-bar = {pbar3:.4f}, sqrt(2 p-bar q-bar) = {math.sqrt(2 * pbar3 * (1 - pbar3)):.4f}, '
      f'sqrt(p1 q1 + p2 q2) = {math.sqrt(p40 * (1 - p40) + p60 * (1 - p60)):.4f}')
# the numbers quoted in the article
assert [round(v, 4) for v in w1 + w2] == [0.2324, 0.4336, 0.0603, 0.2002]
assert (round(nl, 4), round(nu, 4)) == (0.0850, 0.3330)
assert [round(v, 4) for v in (p1 - w1[0], w2[1] - p2, w1[1] - p1, p2 - w2[0])] == [0.0926, 0.0877, 0.1086, 0.0522]
assert [round(cov_new[k_], 4) for k_ in (20, 40, 80)] == [0.9539, 0.9495, 0.9492]
assert [round(hp[k_], 6) for k_ in (26, 27, 28)] == [0.000736, 0.000184, 0.000038] and round(upper, 6) == 0.000965
assert (round(pa_, 4), round(pb_, 4), round(pa_ - pb_, 4), round(ppq, 4)) == (0.2474, 0.1739, 0.0735, 0.2016)
assert round(seq0, 5) == 0.05156 and round(zq, 3) == 1.426 and round(pq, 3) == 0.154 and round(x2_q, 3) == 2.033
assert round(seq_u, 5) == 0.05303 and round(z975 * seq_u, 4) == 0.1039 and [round(v, 4) for v in ci_q] == [-0.0304, 0.1774]
assert [round(v, 4) for v in nq] == [-0.0265, 0.1807] and exp_q.round(1).tolist() == [[19.6, 77.4], [32.4, 128.6]]
assert (s_m, s_w, m_tot) == (6, 1, 7) and math.comb(30, m_tot) == 2035800
assert [math.comb(15, k_) * math.comb(15, m_tot - k_) for k_ in hp2] == [6435, 75075, 315315, 621075, 621075, 315315, 75075, 6435]
assert [round(v, 4) for v in hp2.values()] == [0.0032, 0.0369, 0.1549, 0.3051, 0.3051, 0.1549, 0.0369, 0.0032]
assert round(fisher2, 4) == 0.0801 and abs(fisher2 - 2 * (6435 + 75075) / 2035800) < 1e-12
assert round(z_s, 3) == 2.158 and round(pr.p_two_sided_z(z_s), 4) == 0.0309 and round(se_s, 4) == 0.1544
assert round(yates_s, 3) == 2.981 and round(1 - sd.chi2_cdf(yates_s, 1), 3) == 0.084 and exp_s.tolist() == [[3.5, 11.5], [3.5, 11.5]]
assert (round(res3[0.80][0], 2), res3[0.80][1], round(res3[0.80][2], 3), round(res3[0.80][3], 2)) == (70.67, 71, 0.811, 67.93)
assert (round(res3[0.90][0], 2), res3[0.90][1], round(res3[0.90][2], 3), round(res3[0.90][3], 2)) == (94.10, 95, 0.905, 90.94)
assert round(pbar3, 4) == 0.6918 and round(math.sqrt(2 * pbar3 * (1 - pbar3)), 4) == 0.6530
assert round(math.sqrt(p40 * (1 - p40) + p60 * (1 - p60)), 4) == 0.6349 and round(p60 - p40, 4) == 0.2158

print('\n-- Review (Nov 2026)')


def test_and_interval(xa, na, xb, nb):
    zz = pr.pooled_z(xa, na, xb, nb)[0]
    qa, qb = xa / na, xb / nb
    se_ = math.sqrt(qa * (1 - qa) / na + qb * (1 - qb) / nb)
    return zz, qa - qb - z975 * se_, qa - qb + z975 * se_


# the pooled test and the unpooled interval can disagree in both directions
z_a, lo_a, hi_a = test_and_interval(2, 20, 7, 20)
z_b, lo_b, hi_b = test_and_interval(1, 20, 0, 80)
print(f'2/20 vs 7/20: z = {z_a:.3f}, interval ({lo_a:.3f}, {hi_a:.3f}); 1/20 vs 0/80: z = {z_b:.3f}, interval ({lo_b:.3f}, {hi_b:.3f})')
assert abs(z_a) < z975 and hi_a < 0 and round(z_a, 2) == -1.89 and (round(lo_a, 3), round(hi_a, 3)) == (-0.497, -0.003)
assert abs(z_b) >= z975 and lo_b < 0 < hi_b and round(z_b, 2) == 2.01 and (round(lo_b, 3), round(hi_b, 3)) == (-0.046, 0.146)
# with equal group sizes the pooled variance exceeds the unpooled one by (p1 - p2)^2/(2n): the test never
# rejects while the interval contains 0
for nn_ in (5, 20, 37, 80):
    for xa in range(nn_ + 1):
        for xb in range(nn_ + 1):
            qa, qb = xa / nn_, xb / nn_
            pooled_var = (qa + qb) / 2 * (1 - (qa + qb) / 2) * 2 / nn_
            unpooled_var = (qa * (1 - qa) + qb * (1 - qb)) / nn_
            assert abs(pooled_var - unpooled_var - (qa - qb) ** 2 / (2 * nn_)) < 1e-12
            if xa != xb and 0 < xa + xb < 2 * nn_:
                zz, lo_, hi_ = test_and_interval(xa, nn_, xb, nn_)
                assert not (abs(zz) >= z975 and lo_ <= 0 <= hi_)
# the exact power printed as 0.900 for the simpler formula's 123 per group is just below 0.90
pw123 = prob(123, 123, P1, P2, two_sample_reject(123, 123, 'pooled'))
pw92 = prob(92, 92, P1, P2, two_sample_reject(92, 92, 'pooled'))
assert round(pw123, 4) == 0.8997 and round(pw92, 3) == 0.796
# the course text's form of the check: each group's own counts
assert (x1, n1 - x1, x2, n2 - x2) == (26, 54, 9, 71) and (xa_, na_ - xa_, xb_, nb_ - xb_) == (24, 73, 28, 133)
# Yates' corrected p-value against Fisher's and the uncorrected one, in the article's two tables
p_y1, p_y2 = 1 - sd.chi2_cdf(Y2, 1), 1 - sd.chi2_cdf(yates_s, 1)
assert pr.p_two_sided_z(zv) < fisher < p_y1 and pr.p_two_sided_z(z_s) < fisher2 < p_y2
assert [round(v, 5) for v in (p_y1, fisher, pr.p_two_sided_z(zv))] == [0.00221, 0.00193, 0.00115]
assert [round(v, 3) for v in (p_y2, fisher2, pr.p_two_sided_z(z_s))] == [0.084, 0.080, 0.031]
print('reference pass checks passed')
