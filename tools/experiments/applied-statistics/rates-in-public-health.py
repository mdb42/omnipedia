"""Numbers for the MTH 645 article rates-in-public-health.

Part 1: Maine and Alaska, 2021: deaths (Murphy et al., 2024, Table 17), Census Vintage 2021
  populations, crude death rates; age structure (share under 15, 65 and over, 85 and over;
  shares in the 11 NCHS groups); males per 100 females; the states with the highest and lowest
  shares aged 65 and over.
Part 2: person-time in a small hypothetical cohort of eight people (our own example):
  person-years, incidence rate, naive proportion, and the risk implied by a constant rate.
Part 3: incidence and prevalence: seeded continuous-time simulation of a two-state population
  (disease-free -> diseased at rate I; recovery at rate 1/D), 30 seeds x 100,000 people, checking
  prevalence P against I D / (1 + I D) and the mean duration of prevalent episodes against 2D.
Part 4: the crude rate as a population-weighted average of age-specific rates: United States,
  2019, from CDC WONDER (checked against Murphy et al., 2024, Table 6); the crude rates Maine and
  Alaska would have with the U.S. 2021 age-specific rates.
Part 5: random variation of a count: standard error and normal interval for Maine's crude rate;
  exact Poisson (gamma) limits, checked against Murphy et al., 2024, Table XI; a small count
  (7 deaths in 25,000); exact coverage of the normal and exact intervals for expected counts from
  1 to 150; the relative standard error at 20 deaths.
Part 6: comparing two crude rates: Maine vs Alaska z statistic, rate difference and rate ratio
  with 95% intervals.
Writes data/rates-in-public-health.json for the figure script.

Run: python tools/experiments/applied-statistics/rates-in-public-health.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import statdata as sd  # noqa: E402
import ratedata as rd  # noqa: E402

SLUG = 'rates-in-public-health'
Z = sd.z(0.975)
out = {}

print('=== Part 1: Maine and Alaska, 2021 ===')
states = {}
for s in ('Maine', 'Alaska'):
    single = rd.state_population_2021(s)
    pop = single.sum()
    d = rd.STATES_2021[s]['deaths']
    g = rd.group_ages(single)
    share = g / pop
    states[s] = dict(pop=pop, deaths=d, crude=d / pop * 1e5, groups=g, share=share)
    print(f'{s}: deaths {d:,}, population {pop:,.0f}, crude {d / pop * 1e5:.1f} per 100,000 '
          f'(published {rd.STATES_2021[s]["crude"]})')
    print(f'  share under 15 {single[:15].sum() / pop:.4f}; 65+ {single[65:].sum() / pop:.4f}; '
          f'85+ {single[85] / pop:.4f}; median age group check: 50% point at age '
          f'{int(np.searchsorted(np.cumsum(single) / pop, 0.5))}')
    print('  shares by group:', ' '.join(f'{a}:{x:.4f}' for a, x in zip(rd.AGES, share)))
import pandas as pd  # noqa: E402
cen = pd.read_csv(rd._fetch_census(), dtype={'STATE': str})
for s in ('Maine', 'Alaska'):
    q = cen[(cen.NAME == s) & (cen.ORIGIN == 0)]
    m, f = q[q.SEX == 1].POPESTIMATE2021.sum(), q[q.SEX == 2].POPESTIMATE2021.sum()
    print(f'{s}: males {m:,}, females {f:,}, males per 100 females {100 * m / f:.1f}')
    states[s]['sexratio'] = 100 * m / f
q = cen[(cen.SEX == 0) & (cen.ORIGIN == 0) & (cen.SUMLEV == 40)]
by = q.groupby(['NAME', 'AGE']).POPESTIMATE2021.sum().unstack()
old65 = (by.loc[:, 65:].sum(axis=1) / by.sum(axis=1)).sort_values(ascending=False)
print('share 65+ among the 50 states and D.C., highest first: '
      + ', '.join(f'{k} {v:.4f}' for k, v in old65.head(3).items()) + '; lowest: '
      + ', '.join(f'{k} {v:.4f}' for k, v in old65.tail(4).items()))
print(f'rank (oldest = 1): Maine {list(old65.index).index("Maine") + 1}, Alaska {list(old65.index).index("Alaska") + 1} of {len(old65)}')
out['states'] = {s: {'share': v['share'].tolist(), 'crude': v['crude']} for s, v in states.items()}

print('\n=== Part 2: person-time in a hypothetical cohort ===')
# (entry, exit, outcome) in years since the study opened; the study closes at year 5.
cohort = [(0.0, 5.0, 'end of study'), (0.0, 2.5, 'case'), (1.0, 5.0, 'end of study'),
          (0.0, 3.0, 'lost to follow-up'), (2.0, 5.0, 'end of study'), (0.5, 4.0, 'case'),
          (0.0, 1.5, 'died of another cause'), (3.0, 5.0, 'end of study')]
py = [b - a for a, b, _ in cohort]
cases = sum(o == 'case' for _, _, o in cohort)
T = sum(py)
lam = cases / T
for i, ((a, b, o), t) in enumerate(zip(cohort, py), 1):
    print(f'  person {i}: {a:.1f} to {b:.1f}, {t:.1f} person-years, {o}')
print(f'person-years {T:.1f}; cases {cases}; rate {lam:.5f} per person-year = {1000 * lam:.1f} per 1,000')
print(f'naive proportion {cases}/{len(cohort)} = {cases / len(cohort):.3f}')
print(f'5-year risk at a constant rate: 1 - exp(-5 x {lam:.5f}) = {1 - math.exp(-5 * lam):.4f}; '
      f'1-year risk {1 - math.exp(-lam):.4f}')
out['cohort'] = [dict(entry=a, exit=b, outcome=o) for a, b, o in cohort]

print('\n=== Part 3: incidence and prevalence (simulation) ===')
I, D, N, T_END = 0.02, 5.0, 100_000, 100.0
target = I * D / (1 + I * D)
prev, durs, inc_obs = [], [], []
for seed in range(30):
    g = np.random.default_rng(seed)
    t = np.zeros(N)
    state = np.zeros(N, bool)                 # everyone starts disease-free at time 0
    start = np.full(N, np.nan)                # start time of the current episode
    events, ptime = 0, 0.0
    active = np.ones(N, bool)
    while active.any():
        idx = np.nonzero(active)[0]
        rate = np.where(state[idx], 1 / D, I)
        stay = g.exponential(1 / rate)
        nxt = t[idx] + stay
        done = nxt >= T_END
        # person-time free of disease and new cases in the last 50 years (steady state)
        free = ~state[idx]
        lo = np.maximum(t[idx], 50.0)
        hi = np.minimum(nxt, T_END)
        ptime += np.clip(hi - lo, 0, None)[free].sum()
        events += int((free & ~done & (nxt >= 50.0)).sum())
        fin = idx[done]
        active[fin] = False
        mv = idx[~done]
        t[mv] = nxt[~done]
        becomes_sick = ~state[mv]
        start[mv[becomes_sick]] = t[mv[becomes_sick]]
        state[mv] = ~state[mv]
        # remember the end of episodes that are under way at T_END
        if fin.size:
            sick_fin = fin[state[fin]]
            end_time = nxt[done][state[fin]]
            durs.append(np.column_stack([np.full(sick_fin.size, seed), end_time - start[sick_fin]]))
    prev.append(state.mean())
    inc_obs.append(events / ptime)
prev = np.array(prev)
dur = np.concatenate(durs)[:, 1]
med, q1, q3 = sd.median_iqr(prev)
mi, i1, i3 = sd.median_iqr(inc_obs)
print(f'I = {I}/yr, D = {D} yr: I*D = {I * D:.3f}; P = ID/(1+ID) = {target:.5f}; '
      f'P/(1-P) = {target / (1 - target):.4f}')
print(f'simulated prevalence at year {T_END:.0f}: median {med:.5f} (IQR {q1:.5f} to {q3:.5f}), 30 seeds x {N:,}')
print(f'observed incidence among disease-free, years 50-100: median {mi:.5f} (IQR {i1:.5f} to {i3:.5f})')
print(f'mean total duration of episodes prevalent at year {T_END:.0f}: {dur.mean():.3f} years '
      f'(n = {dur.size:,}); 2D = {2 * D}')
out['prevalence'] = dict(I=I, D=D, target=target, median=med, q1=q1, q3=q3, dur_mean=float(dur.mean()))

print('\n=== Part 4: crude rate as a weighted average, United States 2019 ===')
U = rd.us_deaths_by_age([2019])
d19, p19, ns19 = U[2019]
crude19 = (d19.sum() + ns19) / p19.sum() * 1e5
r19 = d19 / p19 * 1e5
sh = p19 / p19.sum()
print(f'deaths {d19.sum() + ns19:,.0f} (age not stated {ns19}); population {p19.sum():,.0f}; '
      f'crude {crude19:.2f} (published {rd.NVSR_US[2019][0]})')
for a, dd, pp, rr, s_ in zip(rd.AGES, d19, p19, r19, sh):
    print(f'  {a:>6}: deaths {dd:>9,.0f} pop {pp:>12,.0f} rate {rr:>9.1f} share {s_:.4f} '
          f'share x rate {s_ * rr:>7.1f}')
print(f'sum of share x rate = {np.sum(sh * r19):.2f} (deaths with age stated only)')
print(f'ratio of the 85+ rate to the 5-14 rate: {r19[-1] / r19[2]:.0f}')
out['us2019'] = dict(rates=r19.tolist(), share=sh.tolist())
# Maine and Alaska crude rates if each had the U.S. 2021 age-specific rates
r21 = rd.US2021_DEATHS / rd.group_ages(rd.us_population_2021()) * 1e5
for s in ('Maine', 'Alaska'):
    print(f'{s} crude rate with U.S. 2021 age-specific rates: {np.sum(states[s]["share"] * r21):.1f}')

print('\n=== Part 5: random variation ===')
s = states['Maine']
R, Dm = s['crude'], s['deaths']
se = R / math.sqrt(Dm)
print(f'Maine: R = {R:.2f}, D = {Dm}, SE = R/sqrt(D) = {se:.2f}; RSE = {100 / math.sqrt(Dm):.2f}%; '
      f'95% normal ({R - Z * se:.1f}, {R + Z * se:.1f})')
lo, hi = rd.poisson_ci(Dm)
print(f'  exact: ({lo / s["pop"] * 1e5:.1f}, {hi / s["pop"] * 1e5:.1f})')
for dd, (L, Uf) in rd.NVSR_TABLE_XI.items():
    a, b = rd.poisson_ci(dd)
    print(f'  D = {dd}: factors {a / dd:.6f}, {b / dd:.6f}; Table XI {L}, {Uf}')
d7, n7 = 7, 25_000
r7 = d7 / n7 * 1e5
a, b = rd.poisson_ci(d7)
print(f'small count: {d7} deaths in {n7:,}: rate {r7:.1f}; normal ({r7 - Z * r7 / math.sqrt(d7):.1f}, '
      f'{r7 + Z * r7 / math.sqrt(d7):.1f}); exact ({a / n7 * 1e5:.1f}, {b / n7 * 1e5:.1f}); '
      f'counts ({a:.3f}, {b:.3f})')
print(f'RSE at 20 deaths {100 / math.sqrt(20):.1f}%; at 19 {100 / math.sqrt(19):.1f}%; at 100 '
      f'{100 / math.sqrt(100):.1f}%')
# exact coverage of the two intervals for a Poisson mean mu
mus = np.round(np.arange(1.0, 150.01, 0.25), 2)
dmax = 400
dgrid = np.arange(dmax + 1)
ex_lo = np.array([rd.poisson_ci(int(k))[0] for k in dgrid])
ex_hi = np.array([rd.poisson_ci(int(k))[1] for k in dgrid])
nl, nh = dgrid - Z * np.sqrt(dgrid), dgrid + Z * np.sqrt(dgrid)
cov_n, cov_e = [], []
for mu in mus:
    logp = dgrid * math.log(mu) - mu - np.array([math.lgamma(k + 1) for k in dgrid])
    p = np.exp(logp)
    cov_n.append(float(p[(nl <= mu) & (mu <= nh)].sum()))
    cov_e.append(float(p[(ex_lo <= mu) & (mu <= ex_hi)].sum()))
cov_n, cov_e = np.array(cov_n), np.array(cov_e)
for lo_, hi_ in [(1, 10), (10, 20), (20, 100), (100, 150)]:
    m = (mus >= lo_) & (mus <= hi_)
    print(f'  mu in [{lo_}, {hi_}]: normal coverage min {cov_n[m].min():.4f} mean {cov_n[m].mean():.4f}; '
          f'exact min {cov_e[m].min():.4f} mean {cov_e[m].mean():.4f}')
for mu in (5.0, 20.0, 100.0):
    k = int(np.argmin(abs(mus - mu)))
    print(f'  mu = {mu}: normal {cov_n[k]:.4f}, exact {cov_e[k]:.4f}')
out['coverage'] = dict(mu=mus.tolist(), normal=cov_n.tolist(), exact=cov_e.tolist())

print('\n=== Part 6: comparing two crude rates ===')
m_, a_ = states['Maine'], states['Alaska']
R1, R2 = m_['crude'], a_['crude']
se1, se2 = R1 / math.sqrt(m_['deaths']), R2 / math.sqrt(a_['deaths'])
zst = (R1 - R2) / math.sqrt(se1 ** 2 + se2 ** 2)
print(f'Maine {R1:.1f} (SE {se1:.2f}); Alaska {R2:.1f} (SE {se2:.2f}); difference {R1 - R2:.1f}, '
      f'95% ({R1 - R2 - Z * math.hypot(se1, se2):.1f}, {R1 - R2 + Z * math.hypot(se1, se2):.1f}); z = {zst:.1f}')
rr = R1 / R2
sel = math.sqrt(1 / m_['deaths'] + 1 / a_['deaths'])
print(f'rate ratio {rr:.4f}; SE(log) {sel:.5f}; 95% ({rr * math.exp(-Z * sel):.3f}, {rr * math.exp(Z * sel):.3f})')

sd.save(SLUG, out)

print('\n== Reference pass (Nov 2026)')


def pois_sf(d_, mu_):
    """P(D >= d_) for a Poisson count with mean mu_, by direct summation."""
    return 1 - sum(math.exp(-mu_) * mu_ ** j / math.factorial(j) for j in range(d_))


# Death rates by decade of age from 35-44 on (United States, 2019).
steps = r19[6:] / r19[5:-1]
print('  ratio of each age-specific rate to the one a decade younger, from 45-54 on:', np.round(steps, 3).tolist())
assert round(steps.min(), 2) == 1.97 and round(steps.max(), 2) == 3.07
# Agreement with the figures NCHS published, to the precision published.
for s_name in ('Maine', 'Alaska'):
    assert round(states[s_name]['crude'], 1) == rd.STATES_2021[s_name]['crude'], s_name
assert round(crude19, 1) == rd.NVSR_US[2019][0]
for dd_, (L_, U_x) in rd.NVSR_TABLE_XI.items():
    a_, b_ = rd.poisson_ci(dd_)
    assert round(a_ / dd_, 6) == L_ and round(b_ / dd_, 6) == U_x, dd_
# The cohort's risks, Maine's interval and the two-state comparison, as quoted on the page.
assert round(1 - math.exp(-5 * lam), 3) == 0.335 and round(1 - math.exp(-lam), 4) == 0.0784
assert (round(R - Z * se, 1), round(R + Z * se, 1)) == (1239.7, 1277.2) and round(se, 2) == 9.58
assert round(zst, 1) == 28.6 and round(rr, 3) == 1.485 and round(sel, 4) == 0.0148
assert (round(rr * math.exp(-Z * sel), 3), round(rr * math.exp(Z * sel), 3)) == (1.443, 1.529)
assert round(np.sum(states['Maine']['share'] * r21), 1) == 1257.9
assert round(np.sum(states['Alaska']['share'] * r21), 1) == 799.0
# Coverage figures quoted on the page (mu on a grid of 0.25).
m110 = (mus >= 1) & (mus <= 10)
m20100 = (mus >= 20) & (mus <= 100)
assert round(cov_n[m110].min(), 3) == 0.632 and round(cov_n[m110].mean(), 3) == 0.889
print(f'  normal coverage, mu in [20, 100]: mean {cov_n[m20100].mean():.6f}, min {cov_n[m20100].min():.6f}; '
      f'mu in [1, 10]: mean {cov_n[m110].mean():.6f}')
assert round(cov_n[m20100].min(), 3) == 0.929 and round(cov_n[m20100].mean(), 3) == 0.945
k5_ = int(np.argmin(abs(mus - 5.0)))
assert round(cov_n[k5_], 3) == 0.870 and round(cov_e[k5_], 3) == 0.980
# The Poisson-gamma identity P(D >= d | mu) = P(G_d <= mu).
for d_, mu_ in ((1, 0.3), (7, 2.814), (7, 14.423), (20, 12.2), (50, 61.0)):
    assert abs(pois_sf(d_, mu_) - rd.gamma_cdf(mu_, d_)) < 1e-10
a7, b7 = rd.poisson_ci(7)
print(f'  7 deaths: P(D >= 7 | mu = {a7:.3f}) = {pois_sf(7, a7):.4f}; P(D <= 7 | mu = {b7:.3f}) = {1 - pois_sf(8, b7):.4f}')
assert abs(pois_sf(7, a7) - 0.025) < 1e-8 and abs(1 - pois_sf(8, b7) - 0.025) < 1e-8
assert cov_e.min() >= 0.95
# Example (a common misstatement): the interval formula with the rate per person or per 100,000.
Rm, Nm = states['Maine']['deaths'] / states['Maine']['pop'], states['Maine']['pop']
print(f'  Maine: sqrt(R/N) with R per person = {math.sqrt(Rm / Nm) * 1e5:.2f} per 100,000; '
      f'with R per 100,000 = {math.sqrt(Rm * 1e5 / Nm):.4f}')
assert round(math.sqrt(Rm / Nm) * 1e5, 2) == 9.58 and round(math.sqrt(Rm * 1e5 / Nm), 4) == 0.0303
# Length bias, by sampling: episodes are found by a survey in proportion to their length, so the
# mean length of the episodes found is compared with the theoretical D + Var(T)/D.
g = np.random.default_rng(2026)
for name, T_, theory in (('exponential, mean 5', g.exponential(5.0, 400_000), 10.0),
                         ('uniform on (0, 10)', g.uniform(0, 10, 400_000), 5 + (100 / 12) / 5)):
    found = g.choice(T_, 400_000, p=T_ / T_.sum())      # length-biased sample of the episodes
    print(f'  durations {name}: mean of all episodes {T_.mean():.3f}; mean of the episodes a survey finds '
          f'{found.mean():.3f}; D + Var/D = {theory:.3f}')
    assert abs(found.mean() - theory) < 0.02 * theory
assert round(dur.mean(), 2) == 10.01                    # the simulation's prevalent episodes

print('  Worked problems')
# Problem 1: the eight-person cohort.
print(f'  problem 1: rate {lam:.5f} per person-year = {1000 * lam / 12:.2f} per 1,000 person-months; '
      f'2-year risk {1 - math.exp(-2 * lam):.4f} (rate x time {2 * lam:.4f}); 10-year risk {1 - math.exp(-10 * lam):.4f} '
      f'(rate x time {10 * lam:.4f}); time to a risk of one half {math.log(2) / lam:.2f} years')
assert round(1000 * lam / 12, 2) == 6.80 and round(1 - math.exp(-2 * lam), 4) == 0.1506
assert round(1 - math.exp(-10 * lam), 4) == 0.5579 and round(math.log(2) / lam, 2) == 8.49
# Problem 2: steady state.
for I_, D_ in ((0.02, 5.0), (0.02, 10.0)):
    print(f'  problem 2: I = {I_}, D = {D_}: P = {I_ * D_ / (1 + I_ * D_):.4f} (I x D = {I_ * D_})')
P_, I_ = 0.10, 0.004
print(f'    P = {P_}, I = {I_}: D = P / ((1 - P) I) = {P_ / ((1 - P_) * I_):.1f} years; rare-disease P / I = {P_ / I_:.1f}')
print(f'    uniform (0, 10) durations: mean {5.0}, variance {100 / 12:.3f}, prevalent mean {5 + (100 / 12) / 5:.3f}')
# (Problem 2 is hand arithmetic on given values; the prints above show it. The uniform case is
# checked by sampling in the length-bias block.)
# Problem 3: two age groups, United States 2019.
d_old, p_old = d19[8:].sum(), p19[8:].sum()
d_yng, p_yng = d19[:8].sum(), p19[:8].sum()
r_old, r_yng = d_old / p_old * 1e5, d_yng / p_yng * 1e5
s_old = p_old / p19.sum()
print(f'  problem 3: 65+: deaths {d_old:,.0f}, population {p_old:,.0f}, rate {r_old:.1f}, share {s_old:.4f}; '
      f'under 65: deaths {d_yng:,.0f}, population {p_yng:,.0f}, rate {r_yng:.1f}, share {1 - s_old:.4f}')
print(f'    {s_old:.4f} x {r_old:.1f} + {1 - s_old:.4f} x {r_yng:.1f} = {s_old * r_old:.1f} + {(1 - s_old) * r_yng:.1f} = '
      f'{s_old * r_old + (1 - s_old) * r_yng:.1f}; share of deaths at 65+ {d_old / d19.sum():.4f}')
for share in (0.2166, 0.1333):
    print(f'    with a 65+ share of {share}: {share * r_old + (1 - share) * r_yng:.1f}')
assert abs(s_old * r_old + (1 - s_old) * r_yng - d19.sum() / p19.sum() * 1e5) < 1e-9
assert round(r_old, 1) == 3916.8 and round(r_yng, 1) == 268.9 and round(s_old, 4) == 0.1647
assert round(0.2166 * r_old + 0.7834 * r_yng, 1) == 1059.1 and round(0.1333 * r_old + 0.8667 * r_yng, 1) == 755.2
# Problem 4: 20 deaths in 50,000.
d20, n20 = 20, 50_000
r20 = d20 / n20 * 1e5
a20, b20 = rd.poisson_ci(d20)
print(f'  problem 4: rate {r20:.1f}; SE {r20 / math.sqrt(d20):.2f}; RSE {100 / math.sqrt(d20):.1f}%; normal '
      f'({r20 - Z * r20 / math.sqrt(d20):.1f}, {r20 + Z * r20 / math.sqrt(d20):.1f}); exact counts ({a20:.3f}, {b20:.3f}); '
      f'exact rate ({a20 / n20 * 1e5:.1f}, {b20 / n20 * 1e5:.1f})')
assert abs(pois_sf(20, a20) - 0.025) < 1e-8 and abs(1 - pois_sf(21, b20) - 0.025) < 1e-8
assert round(a20, 3) == 12.217 and round(b20, 3) == 30.888
# Problem 5: Florida and Utah, crude rates.
F_, U_ = rd.STATES_2021['Florida'], rd.STATES_2021['Utah']
seF, seU = F_['crude'] / math.sqrt(F_['deaths']), U_['crude'] / math.sqrt(U_['deaths'])
zFU = (F_['crude'] - U_['crude']) / math.hypot(seF, seU)
rrFU = F_['crude'] / U_['crude']
slFU = math.sqrt(1 / F_['deaths'] + 1 / U_['deaths'])
print(f'  problem 5: Florida SE {seF:.2f}, Utah SE {seU:.2f}; difference {F_["crude"] - U_["crude"]:.1f}, SE '
      f'{math.hypot(seF, seU):.2f}, z = {zFU:.1f}, 95% ({F_["crude"] - U_["crude"] - Z * math.hypot(seF, seU):.1f}, '
      f'{F_["crude"] - U_["crude"] + Z * math.hypot(seF, seU):.1f}); ratio {rrFU:.3f}, SE(log) {slFU:.5f}, '
      f'95% ({rrFU * math.exp(-Z * slFU):.3f}, {rrFU * math.exp(Z * slFU):.3f}); adjusted ratio '
      f'{F_["adjusted"] / U_["adjusted"]:.3f}')
assert round(rrFU, 3) == 1.775 and round(zFU, 1) == 103.2
# Derived figures quoted in the worked problems.
assert round(2 * lam / (1 - math.exp(-2 * lam)), 2) == 1.08 and round(10 * lam / (1 - math.exp(-10 * lam)), 2) == 1.46
assert round(1 / lam, 2) == 12.25
# Problem 3(b), with the year held fixed: the 2019 rates in all eleven groups on the two states' ages.
m11, a11 = np.sum(states['Maine']['share'] * r19), np.sum(states['Alaska']['share'] * r19)
print(f'  problem 3: 2019 rates in eleven groups on the 2021 age shares: Maine {m11:.1f}, Alaska {a11:.1f}, '
      f'ratio {m11 / a11:.2f}')
assert round(m11, 1) == 1028.8 and round(a11, 1) == 646.0 and round(m11 / a11, 2) == 1.59
# Problem 5: the intervals.
dFU = F_['crude'] - U_['crude']
assert (round(dFU - Z * math.hypot(seF, seU), 1), round(dFU + Z * math.hypot(seF, seU), 1)) == (514.0, 533.8)
assert (round(rrFU * math.exp(-Z * slFU), 3), round(rrFU * math.exp(Z * slFU), 3)) == (1.751, 1.799)
assert round(seF, 2) == 2.35 and round(seU, 2) == 4.50 and round(slFU, 5) == 0.00694
assert (round(r20 - Z * r20 / math.sqrt(d20), 1), round(r20 + Z * r20 / math.sqrt(d20), 1)) == (22.5, 57.5)
assert (round(a20 / n20 * 1e5, 1), round(b20 / n20 * 1e5, 1)) == (24.4, 61.8)
assert round((0.2166 * r_old + 0.7834 * r_yng) / (0.1333 * r_old + 0.8667 * r_yng), 2) == 1.40
assert round(d_old / d19.sum(), 3) == 0.742
assert round(b20 / n20 * 1e5 - r20, 1) == 21.8 and round(r20 - a20 / n20 * 1e5, 1) == 15.6
assert round(a20 / d20, 2) == 0.61 and round(b20 / d20, 2) == 1.54
assert round(F_['adjusted'] / U_['adjusted'], 3) == 1.021
assert list(old65.index)[1] == 'Florida' and list(old65.index)[-1] == 'Utah'
