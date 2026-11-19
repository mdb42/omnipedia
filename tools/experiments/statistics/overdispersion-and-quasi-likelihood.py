"""Numbers and figure data for the library article overdispersion-and-quasi-likelihood (Statistics / Generalized
Linear Models).

Needs the system Python (NumPy, SciPy, pandas for the NCHS loader). About ten minutes (Python 3.13), most of it
the simulation of part 6.

Data: NCHS weekly counts of deaths by state, 2014-2019 (data.cdc.gov 3yf8-kanr), through
../applied-statistics/distdata.weekly_deaths() (parsed table checked by SHA-256): Iowa's 313 weeks of deaths from
all causes and from cancer, and all-cause deaths in the 53 reporting areas other than the national total.

The seasonal model of every fit: ln mu_t = b0 + b1 (t - 156)/52.18 + three harmonics of period 365.25/7 = 52.18
weeks (cos and sin of 2 pi h t / 52.18, h = 1, 2, 3), t = 0..312: the trend and cycle that
bootstrap-for-dependent-data removes by least squares, here on the log scale. b1 is the change in ln mu per
52.18 weeks (one year).

What is computed
1. Iowa, Poisson fit: deviance, Pearson X^2, phi-hat = X^2/(n - p); cancer for contrast.
2. Standard errors of the trend: Poisson, quasi-Poisson, sandwich, negative binomial; the negative binomial fit
   (beta and k jointly), its log-likelihood against the Poisson one.
3. The quasi-likelihood F test of the second and third harmonics.
4. Working weights of quasi-Poisson and negative binomial fits.
5. The 53 areas: phi-hat against the mean weekly count, the common k of phi = 1 + mu/k by least squares, the
   slope of ln(phi - 1) on ln mean; figure data.
6. Simulation (30 seeds, 200 series each, default_rng(20261120 + seed)): coverage of 95% intervals for b1 under
   (a) independent negative binomial weeks with Iowa's fitted means and k, (b) Poisson weeks whose log rate has
   an AR(1) disturbance (rho = 0.6) of the size that gives Iowa's phi-hat.
7. Worked problems.

Every number typed on the page is recomputed here and checked on the page by pagecheck.Page.

Run: python tools/experiments/statistics/overdispersion-and-quasi-likelihood.py [--draft] [--nosim]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import special, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
sys.path.insert(0, str(HERE))
import distdata as dd  # noqa: E402
import glmcount as gc  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('overdispersion-and-quasi-likelihood', allow_missing='--draft' in sys.argv)
show = page.show
Z975 = stats.norm.ppf(0.975)
PERIOD = 365.25 / 7


def design(n, harmonics=3, period=PERIOD):
    t = np.arange(n, dtype=float)
    cols = [np.ones(n), (t - (n - 1) / 2) / period]
    for h in range(1, harmonics + 1):
        cols += [np.cos(2 * np.pi * h * t / period), np.sin(2 * np.pi * h * t / period)]
    return np.column_stack(cols)


def sandwich(f, X, y):
    """Robust covariance A^{-1} B A^{-1} for a log-link fit with Poisson score: A = X^T W X, B = sum x x^T (y-mu)^2."""
    mu = f['mu']
    B = (X.T * (y - mu) ** 2) @ X
    Ai = np.linalg.inv(f['info'])
    return Ai @ B @ Ai


W = dd.weekly_deaths()
io = W[W.state == 'Iowa']
y = io.allcause.to_numpy(float)
yc = io.cancer.to_numpy(float)
n = len(y)
X = design(n)
p = X.shape[1]
assert n == 313 and p == 8
show('weeks', n, 0, near='weeks')

print('1. Iowa, Poisson fit')
fp = gc.fit(X, y, 'poisson')
phi = fp['pearson'] / (n - p)
show('mean', y.mean(), 2, near='mean')
show('D', fp['deviance'], 1, near='deviance')
show('X2', fp['pearson'], 1, near='Pearson')
show('df', n - p, 0, near='degrees of freedom')
show('phi', phi, 3, near='phi')
show('D/df', fp['deviance'] / (n - p), 3, near='deviance')
pX2 = gc.chi2_sf(fp['pearson'], n - p)
print(f'  P(chi2_{n-p} > X2) = {pX2:.3g}')
fcn = gc.fit(X, yc, 'poisson')
phic = fcn['pearson'] / (n - p)
show('phi cancer', phic, 3, near='cancer')
show('p cancer', gc.chi2_sf(fcn['pearson'], n - p), 2, near='cancer')
show('X2 cancer', fcn['pearson'], 1, near='cancer')
b = fp['beta']
show('b1', b[1], 4, near='trend')
show('annual pct', (math.exp(b[1]) - 1) * 100, 2, near='per cent')
amp1 = math.hypot(b[2], b[3])
show('amplitude 1', amp1, 4, near='harmonic')
show('exp amplitude', math.exp(amp1), 3, near='harmonic')
fitted = fp['mu']
show('fitted max', fitted.max(), 1, near='fitted')
show('fitted min', fitted.min(), 1, near='fitted')
# the overdispersion page's raw ratio of variance to mean, for continuity
show('raw ratio', y.var(ddof=1) / y.mean(), 3, near='3.85')
# Pearson residual autocorrelation
rp = (y - fitted) / np.sqrt(fitted)
acf1 = float(np.corrcoef(rp[:-1], rp[1:])[0, 1])
show('acf1', acf1, 2, near='lag')
acf52 = float(np.corrcoef(rp[:-52], rp[52:])[0, 1])
show('acf52', acf52, 2, near='lag')

print('\n2. Standard errors of the trend')
se_p = fp['se'][1]
se_q = se_p * math.sqrt(phi)
Sw = sandwich(fp, X, y)
se_s = math.sqrt(Sw[1, 1])
nb = gc.nb_fit(X, y)
se_nb = nb['se'][1]
k = nb['k']
print(f'  Poisson {se_p:.6f} quasi {se_q:.6f} sandwich {se_s:.6f} NB {se_nb:.6f}; k {k:.2f}; b1 NB {nb["beta"][1]:.6f}')
for nm, s_ in [('Poisson', se_p), ('quasi', se_q), ('sandwich', se_s), ('NB', se_nb)]:
    show(f'se {nm}', s_, 5, near='|')
    bb = nb['beta'][1] if nm == 'NB' else b[1]
    show(f'lo {nm}', (math.exp(bb - Z975 * s_) - 1) * 100, 2, near='|')
    show(f'hi {nm}', (math.exp(bb + Z975 * s_) - 1) * 100, 2, near='|')
show('b1 NB', nb['beta'][1], 4, near='negative binomial')
show('k', k, 0, near='k')
show('ll NB', nb['loglik'], 2, near='log-likelihood')
show('ll P', fp['loglik'], 2, near='log-likelihood')
show('LR NB', 2 * (nb['loglik'] - fp['loglik']), 2, near='log-likelihood')
show('sqrt phi', math.sqrt(phi), 3, near='Poisson ones times')
# NB implied dispersion at the mean count: 1 + mu/k
show('1 + mu/k', 1 + y.mean() / k, 3, near='mu')
# score in beta is orthogonal to k: the expected cross derivative vanishes (checked numerically by the
# derivative of the NB score with respect to k at the fit, which has mean zero over simulated y)
X2nb = math.fsum((y - nb['mu']) ** 2 / (nb['mu'] + nb['mu'] ** 2 / k))
show('X2 NB', X2nb, 1, near='negative binomial')
show('X2 NB df', X2nb / (n - p), 3, near='negative binomial')

print('\n3. Quasi-likelihood F test of the second and third harmonics')
X1 = design(n, 1)
f1 = gc.fit(X1, y, 'poisson')
dd_ = f1['deviance'] - fp['deviance']
F = dd_ / 4 / phi
show('D one harmonic', f1['deviance'], 1, near='harmonic')
show('drop', dd_, 1, near='harmonic')
show('F', F, 2, near='F')
show('p F', float(stats.f.sf(F, 4, n - p)), 4, near='F')
print(f'  naive chi2(4) p = {gc.chi2_sf(dd_, 4):.3g}, F p = {stats.f.sf(F, 4, n - p):.3g}')
show('naive p', gc.chi2_sf(dd_, 4), 4, near='Poisson model would')
# the same F test with the period rounded to 52.18 weeks
fr3 = gc.fit(design(n, 3, 52.18), y, 'poisson')
fr1 = gc.fit(design(n, 1, 52.18), y, 'poisson')
Fr = (fr1['deviance'] - fr3['deviance']) / 4 / (fr3['pearson'] / (n - p))
show('p F rounded period', float(stats.f.sf(Fr, 4, n - p)), 4, near='rounding the period')
# predicted Poisson coverage in the independent simulation scenario (true dispersion 1 + mu/k)
disp_true = float(np.mean(1 + nb['mu'] / k))
show('true dispersion', disp_true, 3, near='true dispersion')
show('sqrt true dispersion', math.sqrt(disp_true), 3, near='true dispersion')
show('predicted Poisson coverage', 2 * stats.norm.cdf(Z975 / math.sqrt(disp_true)) - 1, 3, near='predicted coverage')
assert 5e-10 < pX2 < 2e-9   # 'about one in a billion' on the page
# NB LR for the same terms
nb1 = gc.nb_fit(X1, y)
lr_nb = 2 * (nb['loglik'] - nb1['loglik'])
show('NB LR harmonics', lr_nb, 2, near='negative binomial')
show('p NB LR harmonics', gc.chi2_sf(lr_nb, 4), 4, near='negative binomial')

print('\n4. Working weights')
mu_ = fp['mu']
wq = mu_ / phi
wn = mu_ / (1 + mu_ / k)
show('weight ratio quasi', mu_.max() / mu_.min(), 3, near='weight')
show('weight ratio NB', wn.max() / wn.min(), 3, near='weight')
# for a large state the same ratio
ca = W[W.state == 'California'].allcause.to_numpy(float)
fca = gc.fit(X, ca, 'poisson')
nbca = gc.nb_fit(X, ca)
show('CA mean', ca.mean(), 1, near='California')
show('CA phi', fca['pearson'] / (n - p), 2, near='California')
show('CA k', nbca['k'], 0, near='California')
mca = fca['mu']
show('CA weight ratio quasi', mca.max() / mca.min(), 3, near='California')
wnca = nbca['mu'] / (1 + nbca['mu'] / nbca['k'])
show('CA weight ratio NB', wnca.max() / wnca.min(), 3, near='California')
show('CA b1 quasi', (math.exp(fca['beta'][1]) - 1) * 100, 2, near='California')
show('CA b1 NB', (math.exp(nbca['beta'][1]) - 1) * 100, 2, near='California')

print('\n5. The 53 areas')
areas = []
for s, g in W.groupby('state'):
    if s == 'United States':
        continue
    yy = g.allcause.to_numpy(float)
    assert len(yy) == n and not np.isnan(yy).any(), s
    ff = gc.fit(X, yy, 'poisson')
    areas.append(dict(state=s, mean=float(yy.mean()), phi=float(ff['pearson'] / (n - p)),
                      raw=float(yy.var(ddof=1) / yy.mean())))
assert len(areas) == 53
show('areas', len(areas), 0, near='areas')
m = np.array([a['mean'] for a in areas])
ph = np.array([a['phi'] for a in areas])
kc = float((m ** 2).sum() / (m * (ph - 1)).sum())
show('k common', kc, 0, near='least squares')
slope, icpt = np.polyfit(np.log(m), np.log(ph - 1), 1)
assert (ph > 1).all()
show('slope', slope, 2, near='slope')
show('phi min', ph.min(), 2, near='run from')
show('phi max', ph.max(), 2, near='run from')
show('phi median', float(np.median(ph)), 2, near='median')
show('raw median', float(np.median([a['raw'] for a in areas])), 2, near='median')
imax = int(np.argmax(ph))
print('  largest phi', areas[imax])
show('n phi above 2', int((ph > 2).sum()), 0, near='dispersion above 2')
for a in sorted(areas, key=lambda a: a['mean'])[::8]:
    print(f"  {a['state']:22s} mean {a['mean']:8.1f} phi {a['phi']:.3f} 1+mu/k {1 + a['mean'] / kc:.3f}")
pr = W[W.state == 'Puerto Rico']
ypr = pr.allcause.to_numpy(float)
fpr = gc.fit(X, ypr, 'poisson')
rpr = (ypr - fpr['mu']) / np.sqrt(fpr['mu'])
top = np.argsort(-rpr)[:3]
print('  Puerto Rico largest residuals', list(zip(pr.year.to_numpy()[top], pr.week.to_numpy()[top], rpr[top])))
assert set(pr.year.to_numpy()[top]) == {2017} and sorted(pr.week.to_numpy()[top]) == [38, 39, 40]
show('PR phi', fpr['pearson'] / (n - p), 2, near='Puerto Rico')
show('PR max residual', rpr.max(), 1, near='Puerto Rico')
show('PR mean', ypr.mean(), 1, near='Puerto Rico')
show('phi Iowa', phi, 3, near='Iowa')
show('pred Iowa', 1 + y.mean() / kc, 3, near='Iowa')
data_dir = HERE / 'data'
data_dir.mkdir(exist_ok=True)
(data_dir / 'overdispersion-and-quasi-likelihood.json').write_text(json.dumps(
    {'areas': areas, 'k_common': kc, 'iowa_k': k, 'iowa_phi': phi,
     'iowa_y': [int(v) for v in y], 'iowa_mu': [round(float(v), 3) for v in fitted],
     'iowa_year': [int(v) for v in io.year], 'iowa_week': [int(v) for v in io.week]}, indent=0), encoding='utf-8', newline='\n')

print('\n6. Coverage simulation')
if '--nosim' not in sys.argv:
    b1_true = nb['beta'][1]
    mu_true = nb['mu']
    cover = {sc: {m_: [] for m_ in ['Poisson', 'quasi', 'sandwich', 'NB']} for sc in ['NB', 'AR']}
    # AR(1) scenario: log rate disturbance u_t, rho 0.6, variance s2 so that mu-bar s2 = phi - 1 (Var of
    # exp(u) ~ s2 for small s2): s2 = (phi - 1) / mean count
    rho = 0.6
    s2 = (phi - 1) / y.mean()
    acf_sim = {'NB': [], 'AR': []}
    phi_sim = {'NB': [], 'AR': []}
    for seed in range(1, 31):
        rng = np.random.default_rng(20261120 + seed)
        hits = {sc: {m_: 0 for m_ in cover[sc]} for sc in cover}
        for r in range(200):
            for sc in ['NB', 'AR']:
                if sc == 'NB':
                    lam = rng.gamma(k, mu_true / k)
                    ys = rng.poisson(lam).astype(float)
                else:
                    e = rng.normal(0, math.sqrt(s2 * (1 - rho ** 2)), n)
                    u = np.empty(n)
                    u[0] = rng.normal(0, math.sqrt(s2))
                    for t_ in range(1, n):
                        u[t_] = rho * u[t_ - 1] + e[t_]
                    ys = rng.poisson(mu_true * np.exp(u - s2 / 2)).astype(float)
                f_ = gc.fit(X, ys, 'poisson')
                ph_ = f_['pearson'] / (n - p)
                rr = (ys - f_['mu']) / np.sqrt(f_['mu'])
                acf_sim[sc].append(float(np.corrcoef(rr[:-1], rr[1:])[0, 1]))
                phi_sim[sc].append(ph_)
                sw = math.sqrt(sandwich(f_, X, ys)[1, 1])
                nbs = gc.nb_fit(X, ys)
                for m_, (bb, ss) in {'Poisson': (f_['beta'][1], f_['se'][1]),
                                     'quasi': (f_['beta'][1], f_['se'][1] * math.sqrt(ph_)),
                                     'sandwich': (f_['beta'][1], sw),
                                     'NB': (nbs['beta'][1], nbs['se'][1])}.items():
                    hits[sc][m_] += abs(bb - b1_true) <= Z975 * ss
        for sc in cover:
            for m_ in cover[sc]:
                cover[sc][m_].append(hits[sc][m_] / 200)
        print(f'  seed {seed} done', flush=True)
    for sc in cover:
        for m_ in cover[sc]:
            md, q1, q3 = gc.median_iqr(cover[sc][m_])
            print(f'  {sc} {m_}: median {md:.3f} IQR ({q1:.3f}, {q3:.3f})')
            show(f'cov {sc} {m_}', md, 3, near='|')
            show(f'cov {sc} {m_} q1', q1, 3, near='|')
            show(f'cov {sc} {m_} q3', q3, 3, near='|')
    show('rho', rho, 1, near='rho')
    for sc in ['NB', 'AR']:
        md, q1, q3 = gc.median_iqr(acf_sim[sc])
        print(f'  {sc}: lag-1 autocorrelation of Pearson residuals median {md:.3f} IQR ({q1:.3f}, {q3:.3f})')
        show(f'acf sim {sc}', md, 2, near='autocorrelation')
        md, q1, q3 = gc.median_iqr(phi_sim[sc])
        print(f'  {sc}: phi-hat median {md:.3f} IQR ({q1:.3f}, {q3:.3f})')
        show(f'phi sim {sc}', md, 2, near=['phi', 'median dispersion'])

print('\n7. Worked problems')
# Problem 1: quasi-Poisson standard errors from the Poisson fit by hand
show('P1 se Poisson', se_p, 6, section='Worked problems')
show('P1 phi', phi, 4, section='Worked problems')
show('P1 se quasi', se_q, 6, section='Worked problems')
# Problem 2: E[X^2] for a known mean, small exact check: Poisson mean 4, phi = 1, n = 1: E (Y - 4)^2 / 4 = 1
yy = np.arange(0, 80)
pm = stats.poisson.pmf(yy, 4.0)
assert abs(math.fsum(pm * (yy - 4.0) ** 2 / 4.0) - 1) < 1e-12
# negative binomial with mu = 10, k = 2: E (Y - mu)^2 / mu = 1 + mu/k = 6 (quasi-Poisson phi for one mean)
yy = np.arange(0, 2000)
pnb = stats.nbinom.pmf(yy, 2, 2 / 12)
assert abs(math.fsum(pnb * (yy - 10.0) ** 2) / 10 - 6) < 1e-6
# Problem 3: California's phi predicted from the common k
show('P3 CA pred', 1 + ca.mean() / kc, 2, section='Worked problems')
show('P3 CA phi', fca['pearson'] / (n - p), 2, section='Worked problems')
show('P3 CA mean', ca.mean(), 1, section='Worked problems')
show('P3 kc', kc, 0, section='Worked problems')
show('P3 CA se ratio', math.sqrt(fca['pearson'] / (n - p)), 2, section='Worked problems')
page.done()
