"""Numbers for the Library article visualizing-one-feature.

Data: NHANES 2017-2018 adults (exploredata.adults(): 5,533 examined adults) and their
prescription medicines (exploredata.rx_drugs()); the Old Faithful eruptions (dsdata.faithful()).
Everything here is deterministic except the jitter of the strip plot, which uses seed 645.

1. Kernel density estimates of adult height (both sexes together): the Gaussian KDE written out,
   Scott's and Silverman's rule-of-thumb bandwidths, the estimate at half and twice Scott's
   bandwidth, the number of modes of each, and the mixture of the two sexes compared with the
   condition of Schilling, Watkins and Watkins (2002) for bimodality.
2. C-reactive protein: skewness, quantiles, the share of a raw-scale KDE that falls below zero,
   the spread of the data on a log scale, and the values filled in below the detection limit.
3. Old Faithful eruption times: the five-number summary and box plot, the gap that the box plot
   hides, and the KDE of a violin plot with and without cutting at the data range.
4. Prescription medicines: a categorical feature with hundreds of levels; counts, ranks, the
   share of reports covered by the top names, and how many names occur once.
Writes data/visualizing-one-feature.json for tools/figures/visualizing-one-feature.py.

Run: python tools/experiments/data-science/visualizing-one-feature.py
"""
import os
import sys

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import faithful, jsonable, save  # noqa: E402
import exploredata as ed  # noqa: E402

out = {}
A = ed.adults()
print('adults', len(A))


def gauss_kde(x, h, grid):
    """f(t) = 1/(n h) sum phi((t - x_i)/h), evaluated on grid."""
    z = (grid[:, None] - x[None, :]) / h
    return np.exp(-0.5 * z ** 2).sum(1) / (len(x) * h * np.sqrt(2 * np.pi))


def modes(f):
    return int(((f[1:-1] > f[:-2]) & (f[1:-1] > f[2:])).sum())


# ------------------------------------------------------------------ 1. height
print('== 1. Height')
h = A.height.dropna().to_numpy()
men = A.loc[A.sex == 1, 'height'].dropna().to_numpy()
wom = A.loc[A.sex == 2, 'height'].dropna().to_numpy()
n = len(h)
sd_ = h.std(ddof=1)
iqr = np.subtract(*np.percentile(h, [75, 25]))
scott = sd_ * n ** (-1 / 5)
silver = 0.9 * min(sd_, iqr / 1.34) * n ** (-1 / 5)
kde_sp = stats.gaussian_kde(h)            # scipy default, Scott's factor
print(f'  n = {n}, mean {h.mean():.2f}, sd {sd_:.3f}, IQR {iqr:.2f}')
print(f'  Scott h = sd * n^(-1/5) = {scott:.3f} cm; scipy factor*sd = {kde_sp.factor * sd_:.3f}')
print(f'  Silverman h = 0.9 min(sd, IQR/1.34) n^(-1/5) = {silver:.3f} cm')
grid = np.linspace(130, 205, 1501)
curves = {}
for lab, bw in (('half', scott / 2), ('scott', scott), ('double', scott * 2), ('quarter', scott / 4)):
    f = gauss_kde(h, bw, grid)
    curves[lab] = f
    pk = np.where((f[1:-1] > f[:-2]) & (f[1:-1] > f[2:]))[0] + 1
    tr = np.where((f[1:-1] < f[:-2]) & (f[1:-1] < f[2:]))[0] + 1
    print(f'  bandwidth {lab:7s} {bw:.3f} cm: modes {modes(f)}, peak at {grid[f.argmax()]:.1f}, '
          f'max density {f.max():.4f}')
    if lab == 'half':
        print('    modes', [(round(grid[i], 1), round(f[i], 4)) for i in pk],
              'trough', [(round(grid[i], 1), round(f[i], 4)) for i in tr])
mm, sm, mw, sw = men.mean(), men.std(ddof=1), wom.mean(), wom.std(ddof=1)
pm = len(men) / n
pooled = np.sqrt(((len(men) - 1) * sm ** 2 + (len(wom) - 1) * sw ** 2) / (n - 2))
print(f'  men n={len(men)} mean {mm:.2f} sd {sm:.2f}; women n={len(wom)} mean {mw:.2f} sd {sw:.2f}')
print(f'  share men {pm:.4f}; difference {mm - mw:.2f} cm; sum of sds {sm + sw:.2f}; pooled sd {pooled:.3f}; '
      f'difference / pooled sd = {(mm - mw) / pooled:.3f} (bimodal needs > 2 for equal weights and sds)')
# Schilling, Watkins and Watkins (2002): with r = s1^2/s2^2 (s1 <= s2), the mixture is unimodal for
# every mixing proportion if |m1 - m2| < S(r)(s1 + s2).
r_v = min(sm, sw) ** 2 / max(sm, sw) ** 2
S_r = (np.sqrt(-2 + 3 * r_v + 3 * r_v ** 2 - 2 * r_v ** 3 + 2 * (1 - r_v + r_v ** 2) ** 1.5)
       / (np.sqrt(r_v) * (1 + np.sqrt(r_v))))
print(f'  variance ratio r = {r_v:.3f}; separation factor S(r) = {S_r:.3f}; threshold S(r)(s1 + s2) = '
      f'{S_r * (sm + sw):.2f} cm against a difference of {mm - mw:.2f} cm')
mix = pm * stats.norm.pdf(grid, mm, sm) + (1 - pm) * stats.norm.pdf(grid, mw, sw)
print(f'  normal mixture with these parameters: modes {modes(mix)}')
f_men = gauss_kde(men, sm * len(men) ** -0.2, grid) * pm
f_wom = gauss_kde(wom, sw * len(wom) ** -0.2, grid) * (1 - pm)
# a histogram with 1 cm bins
edges = np.arange(138, 199, 1.0)
cnt, _ = np.histogram(h, edges)
out['height'] = dict(n=n, sd=sd_, iqr=iqr, scott=scott, silverman=silver, grid=grid[::5],
                     curves={k: v[::5] for k, v in curves.items()}, men=f_men[::5], women=f_wom[::5],
                     edges=edges, counts=cnt, mean_m=mm, mean_w=mw, sd_m=sm, sd_w=sw, share_m=pm,
                     pooled=pooled)

# ------------------------------------------------------------------ 2. CRP
print('== 2. C-reactive protein')
crp = A.crp.dropna().to_numpy()
print(f'  n = {len(crp)}, mean {crp.mean():.3f}, median {np.median(crp):.3f}, sd {crp.std(ddof=1):.3f}, '
      f'max {crp.max():.2f}, skewness {stats.skew(crp):.3f}')
q = np.percentile(crp, [1, 5, 25, 50, 75, 95, 99])
print('  percentiles 1,5,25,50,75,95,99:', np.round(q, 3))
print(f'  below detection limit (filled {ed.CRP_LOD / np.sqrt(2):.4f}): {int(A.crp_below.sum())}; '
      f'distinct filled value count {(np.isclose(crp, 0.11)).sum()}')
print(f'  share above 10 mg/L: {(crp > 10).mean():.4f}; above 3 mg/L {(crp > 3).mean():.4f}')
bw = crp.std(ddof=1) * len(crp) ** -0.2
mass_neg = stats.norm.cdf(0, crp, bw).mean()
print(f'  raw-scale Gaussian KDE (Scott, h = {bw:.3f}): share of its area below 0 = {mass_neg:.4f}')
lc = np.log10(crp)
print(f'  log10 CRP: mean {lc.mean():.3f}, median {np.median(lc):.3f}, sd {lc.std(ddof=1):.3f}, '
      f'skewness {stats.skew(lc):.3f}; range {crp.min():.2f} to {crp.max():.2f} '
      f'= {np.log10(crp.max() / crp.min()):.2f} decades')
lin_edges = np.arange(0, 186, 5.0)
log_edges = np.logspace(np.log10(0.1), np.log10(200), 34)
gk = np.linspace(-15, 60, 751)
out['crp'] = dict(n=len(crp), lin_edges=lin_edges, lin_counts=np.histogram(crp, lin_edges)[0],
                  log_edges=log_edges, log_counts=np.histogram(crp, log_edges)[0], bw=bw,
                  kgrid=gk, kde=gauss_kde(crp, bw, gk), mass_neg=mass_neg, median=np.median(crp),
                  mean=crp.mean())

# ------------------------------------------------------------------ 3. Old Faithful
print('== 3. Old Faithful eruption times')
e = faithful()[:, 0]
q1, med, q3 = np.percentile(e, [25, 50, 75])
iqr_e = q3 - q1
lo_f, hi_f = q1 - 1.5 * iqr_e, q3 + 1.5 * iqr_e
print(f'  n = {len(e)}, min {e.min():.3f}, Q1 {q1:.4f}, median {med:.3f}, Q3 {q3:.4f}, max {e.max():.3f}, '
      f'IQR {iqr_e:.4f}; fences {lo_f:.3f}, {hi_f:.3f}; beyond {(e < lo_f).sum() + (e > hi_f).sum()}')
mid = ((e > 2.5) & (e < 3.5)).sum()
print(f'  eruptions between 2.5 and 3.5 min: {mid} of {len(e)}; below 2.5: {(e <= 2.5).sum()}, '
      f'at or above 3.5: {(e >= 3.5).sum()}')
print(f'  median {med:.3f} lies in the sparse middle? eruptions within 0.25 min of the median: '
      f'{(abs(e - med) < 0.25).sum()}')
bw_e = e.std(ddof=1) * len(e) ** -0.2
ge = np.linspace(e.min() - 2 * bw_e, e.max() + 2 * bw_e, 600)  # seaborn violinplot default cut=2
fe = gauss_kde(e, bw_e, ge)
print(f'  KDE (Scott h = {bw_e:.3f} min): modes {modes(fe)}, at '
      f'{[round(float(ge[i + 1]), 2) for i in np.where((fe[1:-1] > fe[:-2]) & (fe[1:-1] > fe[2:]))[0]]}; '
      f'grid with cut=2 (seaborn violinplot default) runs {ge[0]:.2f} to {ge[-1]:.2f} (data {e.min():.2f} to {e.max():.2f})')
print(f'  KDE area outside the data range: {1 - (stats.norm.cdf(e.max(), e, bw_e) - stats.norm.cdf(e.min(), e, bw_e)).mean():.4f}')
rng = np.random.default_rng(645)
jit = rng.uniform(-0.18, 0.18, len(e))
out['faithful'] = dict(e=e, q=[e.min(), q1, med, q3, e.max()], fences=[lo_f, hi_f], bw=bw_e,
                       grid=ge, kde=fe, jitter=jit)

# ------------------------------------------------------------------ 4. medicines
print('== 4. Prescription medicines')
D = ed.rx_drugs(A.seqn)
users = D.seqn.nunique()
vc = D.drug.value_counts()
codes = {c: int((D.drug == c).sum()) for c in ('55555', '77777', '99999')}
named = vc.drop([c for c in codes if c in vc.index])
total = int(len(D))
print(f'  reports {total} from {users} adults; distinct values {D.drug.nunique()}; codes {codes}')
print(f'  distinct named entries {len(named)}; multi-ingredient (contain ";") {int(named.index.str.contains(";").sum())}; '
      f'"unspecified" classes {int(named.index.str.contains("UNSPECIFIED").sum())}')
share = named.to_numpy() / total
cum = np.cumsum(share)
for k in (1, 5, 10, 20, 50, 100):
    print(f'  top {k:3d} names: {cum[k - 1]:.4f} of reports')
once = int((named == 1).sum())
print(f'  names reported once {once} ({once / len(named):.4f} of names); twice or fewer {(named <= 2).sum()}')
half = int(np.searchsorted(cum, 0.5) + 1)
print(f'  names needed to cover half the reports: {half}')
print('  top 20:', [(k, int(v)) for k, v in named.head(20).items()])
alpha = sorted(named.index)[:5]
print('  first five alphabetically:', [(k, int(named[k])) for k in alpha])
print(f'  adults reporting any medicine {users} of {len(A)} ({users / len(A):.4f}); n_rx distribution:',
      A.n_rx.value_counts().sort_index().head(8).to_dict())
out['drugs'] = dict(total=total, users=users, n_names=len(named), codes=codes,
                    top=[[k, int(v)] for k, v in named.head(20).items()], counts=named.to_numpy(),
                    cum=cum, once=once, half=half)

save('visualizing-one-feature', jsonable(out))
