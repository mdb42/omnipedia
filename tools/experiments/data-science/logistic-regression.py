"""Numbers for the Library article logistic-regression.

Data: the 23 space shuttle flights before the Challenger accident (UCI Machine Learning Repository,
"Challenger USA Space Shuttle O-Ring", file o-ring-erosion-or-blowby.data; see dsdata.py). The
outcome is 1 if any of the six field-joint O-rings showed thermal distress (erosion or blowby).
Deterministic (no randomness).

1. The data, sorted by temperature.
2. A straight line fitted to the 0/1 outcome (the linear probability model) and its predictions.
3. Maximum likelihood by Newton's method (iteratively reweighted least squares), with the trace of
   coefficients and log-likelihood from (0, 0); checked against scikit-learn with penalty=None, and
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
m0 = LogisticRegression(penalty=None, tol=1e-10, max_iter=10_000).fit(temp[:, None], y)
m1 = LogisticRegression().fit(temp[:, None], y)
print(f'scikit-learn penalty=None: {m0.intercept_[0]:.4f}, {m0.coef_[0, 0]:.5f}')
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
