"""Numbers for the Library article logistic-regression.

Data: the 23 space shuttle flights before the Challenger accident (UCI Machine Learning Repository,
"Challenger USA Space Shuttle O-Ring", file o-ring-erosion-or-blowby.data; see dsdata.py). The
outcome is 1 if any of the six field-joint O-rings showed thermal distress (erosion or blowby).
Deterministic (no randomness).

1. The data, sorted by temperature.
2. A straight line fitted to the 0/1 outcome (the linear probability model) and its predictions.
3. Maximum likelihood by Newton's method (iteratively reweighted least squares), with the trace of
   coefficients and log-likelihood from (0, 0); checked against scikit-learn with C=np.inf (no penalty), and
   compared with scikit-learn's default (L2 penalty, C = 1).
4. Standard errors from the inverse information matrix, Wald z, 95% intervals for the slope and
   the odds ratio, the likelihood-ratio (deviance) test, and the score equations at the solution.
5. Interpretation: probabilities at several temperatures, odds, odds ratios per 1 and 10 deg F,
   the divide-by-4 rule, the 50% temperature, and the forecast 31 deg F as extrapolation.
6. Classification at cutoffs 0.5 and 0.2 on the 23 flights.
7. Two inputs: temperature and leak-check pressure, with the likelihood-ratio test for pressure.
Writes data/logistic-regression.json for tools/figures/logistic-regression.py.

Run: python tools/experiments/data-science/logistic-regression.py
"""
import os
import sys

import numpy as np
from scipy import stats
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import challenger, save  # noqa: E402

temp, press, y, count, flight = challenger()
n = len(y)

print('=== 1. Data ===')
order = np.argsort(temp, kind='stable')
for i in order:
    print(f'  flight {int(flight[i]):2d}: {temp[i]:.0f} F, pressure {press[i]:.0f}, distressed O-rings {int(count[i])}, y = {int(y[i])}')
print(f'flights with distress: {int(y.sum())} of {n}; temperature range {temp.min():.0f} to {temp.max():.0f} F')
print(f'distress rate below 65 F: {int(y[temp < 65].sum())} of {(temp < 65).sum()}; '
      f'at 65 F or above: {int(y[temp >= 65].sum())} of {(temp >= 65).sum()}')

print('\n=== 2. Linear probability model ===')
A = np.column_stack([np.ones(n), temp])
lpm = np.linalg.solve(A.T @ A, A.T @ y)
print(f'p-hat = {lpm[0]:.4f} + ({lpm[1]:.5f}) * temp')
for t0 in (31, 53, 70, 81, 90):
    print(f'  {t0} F: {lpm[0] + lpm[1] * t0:.3f}')
print(f'  predicts below 0 above {-lpm[0] / lpm[1]:.1f} F and above 1 below {(1 - lpm[0]) / lpm[1]:.1f} F')


def sigmoid(z):
    return 1 / (1 + np.exp(-z))


def loglik(b, A, y):
    z = A @ b
    return float(np.sum(y * z - np.logaddexp(0, z)))


def newton(A, y, iters=8, verbose=True):
    b = np.zeros(A.shape[1])
    trace = [(b.copy(), loglik(b, A, y))]
    for k in range(iters):
        p = sigmoid(A @ b)
        W = p * (1 - p)
        grad = A.T @ (y - p)
        H = (A.T * W) @ A
        b = b + np.linalg.solve(H, grad)
        trace.append((b.copy(), loglik(b, A, y)))
    if verbose:
        for k, (bb, ll) in enumerate(trace):
            print(f'  iteration {k}: b = {np.round(bb, 5).tolist()}, log-likelihood {ll:.5f}')
    return b, trace


print('\n=== 3. Maximum likelihood ===')
b, trace = newton(A, y)
m0 = LogisticRegression(C=np.inf, tol=1e-10, max_iter=10_000).fit(temp[:, None], y)
m1 = LogisticRegression().fit(temp[:, None], y)
print(f'scikit-learn C=inf (no penalty): {m0.intercept_[0]:.4f}, {m0.coef_[0, 0]:.5f}')
print(f'scikit-learn default (L2, C=1): {m1.intercept_[0]:.4f}, {m1.coef_[0, 0]:.5f}')
z = (temp - temp.mean()) / temp.std()
m2 = LogisticRegression().fit(z[:, None], y)
bz, _ = newton(np.column_stack([np.ones(n), z]), y, verbose=False)
print(f'standardized temperature: MLE slope {bz[1]:.4f}, default-penalty slope {m2.coef_[0, 0]:.4f}')

print('\n=== 4. Inference ===')
p = sigmoid(A @ b)
H = (A.T * (p * (1 - p))) @ A
cov = np.linalg.inv(H)
se = np.sqrt(np.diag(cov))
zst = b / se
pv = 2 * stats.norm.sf(np.abs(zst))
print(f'b0 = {b[0]:.4f} (SE {se[0]:.4f}), b1 = {b[1]:.5f} (SE {se[1]:.5f}), z = {zst[1]:.3f}, p = {pv[1]:.4f}')
lo, hi = b[1] - 1.96 * se[1], b[1] + 1.96 * se[1]
print(f'95% Wald CI for b1: [{lo:.4f}, {hi:.4f}]; for the odds ratio per F: [{np.exp(lo):.3f}, {np.exp(hi):.3f}]')
ll1 = loglik(b, A, y)
pbar = y.mean()
ll0 = float(np.sum(y * np.log(pbar) + (1 - y) * np.log(1 - pbar)))
dev0, dev1 = -2 * ll0, -2 * ll1
lr = dev0 - dev1
print(f'null deviance {dev0:.3f}, residual deviance {dev1:.3f}, LR statistic {lr:.3f}, '
      f'p = {stats.chi2.sf(lr, 1):.4f}')
print(f'log-likelihood {ll1:.4f}; null {ll0:.4f}')
print(f'score equations: sum(y - p) = {np.sum(y - p):.2e}, sum(x (y - p)) = {np.sum(temp * (y - p)):.2e}')
print(f'sum of fitted probabilities {p.sum():.4f} = number of distress flights {int(y.sum())}')

print('\n=== 5. Interpretation ===')
for t0 in (31, 53, 60, 65, 70, 75, 81):
    pr = sigmoid(b[0] + b[1] * t0)
    print(f'  {t0} F: log-odds {b[0] + b[1] * t0:7.3f}, odds {pr / (1 - pr):9.3f}, p = {pr:.4f}')
print(f'odds ratio per +1 F: {np.exp(b[1]):.4f}; per -1 F: {np.exp(-b[1]):.4f}; per -10 F: {np.exp(-10 * b[1]):.3f}')
t50 = -b[0] / b[1]
print(f'50% temperature: {t50:.2f} F; slope there b1/4 = {b[1] / 4:.4f} per F')
for t0 in (60, 70):
    pr = sigmoid(b[0] + b[1] * t0)
    print(f'  slope of p at {t0} F: {b[1] * pr * (1 - pr):.4f}; actual change {t0}->{t0 + 1}: '
          f'{sigmoid(b[0] + b[1] * (t0 + 1)) - pr:.4f}')
pr31 = sigmoid(b[0] + b[1] * 31)
# delta-method interval on the logit scale at 31 F
g = np.array([1, 31.0])
se31 = np.sqrt(g @ cov @ g)
print(f'31 F: logit {g @ b:.3f} (SE {se31:.3f}), 95% interval for p '
      f'[{sigmoid(g @ b - 1.96 * se31):.3f}, {sigmoid(g @ b + 1.96 * se31):.4f}]')
print(f'31 F is {temp.min() - 31:.0f} F below the coldest previous launch ({temp.min():.0f} F)')
# leave out the coldest flight
keep = temp > 53
bk, _ = newton(A[keep], y[keep], verbose=False)
print(f'without the 53 F flight: b = {np.round(bk, 4).tolist()}, p(31 F) = {sigmoid(bk[0] + bk[1] * 31):.4f}')

print('\n=== 6. Classification on the 23 flights ===')
cls = {}
for cut in (0.5, 0.2):
    pred = (p >= cut).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum()); fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum()); tn = int(((pred == 0) & (y == 0)).sum())
    print(f'cutoff {cut}: TP {tp}, FP {fp}, FN {fn}, TN {tn}; accuracy {(tp + tn) / n:.3f}; '
          f'flags temperatures up to {temp[pred == 1].max() if pred.any() else None}')
    cls[str(cut)] = dict(tp=tp, fp=fp, fn=fn, tn=tn)
print(f'all-zero classifier accuracy: {(y == 0).mean():.3f}')
for i in order:
    print(f'  {temp[i]:.0f} F y={int(y[i])} p={p[i]:.3f}')

print('\n=== 7. Temperature and pressure ===')
A2 = np.column_stack([np.ones(n), temp, press])
b2, _ = newton(A2, y, verbose=False)
p2 = sigmoid(A2 @ b2)
cov2 = np.linalg.inv((A2.T * (p2 * (1 - p2))) @ A2)
se2 = np.sqrt(np.diag(cov2))
print(f'b = {np.round(b2, 5).tolist()}, SE = {np.round(se2, 5).tolist()}')
print(f'odds ratio per 100 psi: {np.exp(100 * b2[2]):.3f}; per -1 F: {np.exp(-b2[1]):.4f}')
lr2 = -2 * (ll1 - loglik(b2, A2, y))
print(f'LR test for adding pressure: {lr2:.3f}, p = {stats.chi2.sf(lr2, 1):.3f}')
print(f'pressure values: {sorted(set(press.astype(int).tolist()))}; counts '
      f'{[int((press == v).sum()) for v in (50, 100, 200)]}')

grid = np.linspace(25, 85, 241)
save('logistic-regression', dict(
    temp=temp.tolist(), y=y.tolist(), count=count.tolist(), b=b.tolist(), lpm=lpm.tolist(),
    cov=cov.tolist(), grid=grid.tolist(), trace=[(t[0].tolist(), t[1]) for t in trace], cls=cls))


# ---------------------------------------------------------------------------------------------
print('\n== Review pass (Nov 2026)')
import warnings  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rhu(v, d):
    """Round half up from the exact decimal value of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))


# The In Python block: C=np.inf is the unpenalized fit (penalty=None is deprecated from scikit-learn 1.8)
with warnings.catch_warnings():
    warnings.simplefilter('ignore')
    m_inf = LogisticRegression(C=np.inf, tol=1e-10, max_iter=10_000).fit(temp[:, None], y)
assert abs(m_inf.intercept_[0] - b[0]) < 1e-3 and abs(m_inf.coef_[0, 0] - b[1]) < 1e-5
print(f'C=inf: {m_inf.intercept_[0]:.4f}, {m_inf.coef_[0, 0]:.5f}')
# the flight-order arrays printed on the page
page_temp = [66, 70, 69, 68, 67, 72, 73, 70, 57, 63, 70, 78, 67, 53, 67, 75, 70, 81, 76, 79, 75, 76, 58]
page_y = [0, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 1]
assert np.array_equal(temp[np.argsort(flight)], page_temp) and np.array_equal(y[np.argsort(flight)], page_y)

# The derivative of p is b1 p (1 - p), at most |b1| / 4 in size
assert rhu(b[1] / 4, 3) == -0.058

# Problem 1: why the interval at 31 F is computed on the log-odds scale
g31 = np.array([1.0, 31.0])
se_logit = np.sqrt(g31 @ cov @ g31)
p31 = sigmoid(g31 @ b)
se_p = p31 * (1 - p31) * se_logit
wald_p = (p31 - 1.96 * se_p, p31 + 1.96 * se_p)
logit_int = (sigmoid(g31 @ b - 1.96 * se_logit), sigmoid(g31 @ b + 1.96 * se_logit))
var_logit = cov[0, 0] + 2 * 31 * cov[0, 1] + 31 ** 2 * cov[1, 1]
print(f'P1: Var(b0) {cov[0, 0]:.4f}, Cov {cov[0, 1]:.5f}, Var(b1) {cov[1, 1]:.6f}; SE of log-odds at 31 F '
      f'{se_logit:.3f}; p {p31:.4f}; delta-method SE of p {se_p:.5f}; Wald interval on the probability scale '
      f'[{wald_p[0]:.4f}, {wald_p[1]:.4f}]; on the log-odds scale [{logit_int[0]:.3f}, {logit_int[1]:.7f}]')
assert abs(var_logit - se_logit ** 2) < 1e-9
assert rhu(cov[0, 0], 2) == 54.44 and rhu(cov[0, 1], 4) == -0.7964 and rhu(cov[1, 1], 5) == 0.01172
assert rhu(se_logit, 3) == 4.041 and rhu(se_p, 5) == 0.00158
assert rhu(wald_p[0], 4) == 0.9965 and rhu(wald_p[1], 4) == 1.0027 and wald_p[1] > 1
assert rhu(logit_int[0], 3) == 0.482 and logit_int[1] > 0.999

# Problem 2: counting O-rings: a binomial model with six trials per flight
def newton_binomial(A, s, m, iters=25):
    bb = np.zeros(A.shape[1])
    for _ in range(iters):
        pp = sigmoid(A @ bb)
        bb = bb + np.linalg.solve((A.T * (m * pp * (1 - pp))) @ A, A.T @ (s - m * pp))
    return bb


m6 = np.full(n, 6.0)
bbin = newton_binomial(A, count, m6)
pbin = sigmoid(A @ bbin)
covb = np.linalg.inv((A.T * (m6 * pbin * (1 - pbin))) @ A)
seb = np.sqrt(np.diag(covb))
ring31 = sigmoid(bbin[0] + 31 * bbin[1])
ring70 = sigmoid(bbin[0] + 70 * bbin[1])
print(f'P2: {int(count.sum())} distressed O-rings of {6 * n}; binomial fit {bbin[0]:.3f} + ({bbin[1]:.4f}) temp, '
      f'SE of slope {seb[1]:.4f}; per-ring probability at 70 F {ring70:.4f}, at 31 F {ring31:.3f}; expected '
      f'distressed rings at 31 F {6 * ring31:.2f}; fitted total {(m6 * pbin).sum():.4f}; P(any of 6) at 70 F if '
      f'independent {1 - (1 - ring70) ** 6:.3f}; odds ratio per degree {np.exp(bbin[1]):.4f}')
assert count.sum() == 9 and abs((m6 * pbin).sum() - 9) < 1e-9
assert rhu(bbin[0], 3) == 5.085 and rhu(bbin[1], 4) == -0.1156 and rhu(seb[1], 4) == 0.0470
assert rhu(ring70, 4) == 0.0471 and rhu(ring31, 3) == 0.818 and rhu(6 * ring31, 2) == 4.91
assert rhu(1 - (1 - ring70) ** 6, 3) == 0.251 and rhu(np.exp(bbin[1]), 4) == 0.8908

# Problem 3: separation. Remove the three distress flights at 70 and 75 F
keep_sep = ~((y == 1) & (temp >= 66))
As, ys = A[keep_sep], y[keep_sep]
bsep = np.zeros(2)
sep_trace = []
for k in range(12):
    ps = sigmoid(As @ bsep)
    bsep = bsep + np.linalg.solve((As.T * (ps * (1 - ps))) @ As, As.T @ (ys - ps))
    sep_trace.append((bsep.copy(), loglik(bsep, As, ys)))
print(f'P3: {keep_sep.sum()} flights; distress at {sorted(temp[keep_sep & (y == 1)].tolist())}, none at '
      f'{sorted(set(temp[keep_sep & (y == 0)].tolist()))[:2]}...')
for k in (0, 3, 7, 11):
    bk, ll = sep_trace[k]
    print(f'    iteration {k + 1}: b = [{bk[0]:.2f}, {bk[1]:.3f}], log-likelihood {ll:.6f}, '
          f'p = 0.5 at {-bk[0] / bk[1]:.2f} F')
assert keep_sep.sum() == 20 and temp[keep_sep & (y == 1)].max() == 63 and temp[keep_sep & (y == 0)].min() == 66
slopes = [t[0][1] for t in sep_trace]
lls = [t[1] for t in sep_trace]
assert all(s2_ < s1_ for s1_, s2_ in zip(slopes, slopes[1:])) and all(l2 > l1 for l1, l2 in zip(lls, lls[1:]))
assert rhu(sep_trace[0][0][1], 3) == -0.173 and rhu(sep_trace[11][0][1], 3) == -5.553
assert rhu(sep_trace[11][1], 4) == -0.0005 and 63 < -sep_trace[11][0][0] / sep_trace[11][0][1] < 66
# the separating direction of Theorem 4: b = (64.5, -1) puts every distress flight above zero, every other below
sdir = np.array([64.5, -1.0])
assert np.all((2 * ys - 1) * (As @ sdir) > 0)
# Problem 1, the variance of the log-odds at 31 F written out
assert rhu(var_logit, 2) == 16.33 and rhu(cov[0, 0], 3) == 54.444 and rhu(cov[0, 1], 5) == -0.79639
assert rhu(cov[1, 1], 6) == 0.011715 and rhu(g31 @ b, 3) == 7.846
# Problem 2: two flights had two distressed O-rings; the binary model's probability at 70 F
assert int((count == 2).sum()) == 2 and rhu(sigmoid(b[0] + 70 * b[1]), 3) == 0.230
# Newton's quadratic convergence in the trace: error in the slope at iterations 3, 4, 5
errs = [abs(trace[k][0][1] - b[1]) for k in (3, 4, 5)]
print('slope errors at iterations 3, 4, 5:', [f'{v:.1e}' for v in errs])
assert errs[0] > 1e-3 and errs[1] < 1e-4 and errs[2] < 1e-8
# Problem 2 (revised after review): at least one of six O-rings at 31 F under independence
any31 = 1 - (1 - ring31) ** 6
print(f'P2: P(at least one of six) at 31 F {any31:.6f}')
assert rhu(any31, 5) == 0.99996 and rhu(p31, 4) == 0.9996
