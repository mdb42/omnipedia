"""Numbers for the library article `multinomial-and-softmax-regression` (Generalized Linear Models unit).

System Python (3.13: NumPy, pandas for the NHANES loader, SciPy). 2 to 20 seconds.

    python tools/experiments/statistics/multinomial-and-softmax-regression.py

Sections
 1. NHANES 2017-2018 adults (../applied-statistics/descdata.nhanes_describe(), hash-pinned files):
    self-rated health (HUQ010, five classes) on age, sex and BMI, by Newton's method with the exact
    Hessian; reference class Excellent; standard errors from the inverse information; likelihood ratio
    tests; score equations; Hessian eigenvalues and Bohning's bound.
 2. The bigram character model of Tiny Shakespeare as a softmax regression on one-hot inputs: zero
    cells, nonexistence of the maximum likelihood estimate, the infimum of the loss.
 3. The small GPT's output layer: reads data/multinomial-and-softmax-regression-gpt.json, written by
    softmax_gpt.py (repository environment with PyTorch; 30 seeds), and reports medians and IQRs.
 4. Exact checks of the theorems on small cases (softmax mean and covariance, rank, Gumbel-max,
    identifiability, gradient-descent invariance, the L2 representative, Bohning's bound, separation,
    conditional maximum entropy) and the worked problems.
Every number shown on the page is asserted by ptcheck.Page at the end.
"""
import json
import math
import os
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))

SLUG = 'multinomial-and-softmax-regression'
HEALTH = ['Excellent', 'Very good', 'Good', 'Fair', 'Poor']
R = {}


def softmax(Z):
    Z = np.atleast_2d(Z)
    Z = Z - Z.max(axis=1, keepdims=True)
    E = np.exp(Z)
    return E / E.sum(axis=1, keepdims=True)


def fit(X, y, K, ref=0, tol=1e-13, maxit=50, trace=False):
    """Maximum likelihood for the baseline-category (softmax) model with reference class `ref`.
    Newton's method from zero with the exact Hessian. Returns coefficients (p x K, reference column 0),
    log-likelihood, information matrix (in the order: class-major over the non-reference classes),
    and the iteration trace of log-likelihoods."""
    N, p = X.shape
    others = [k for k in range(K) if k != ref]
    Y = np.eye(K)[y]
    B = np.zeros((p, K))
    lls = []
    for it in range(maxit):
        P = softmax(X @ B)
        ll = math.fsum(np.log(P[np.arange(N), y]))
        lls.append(ll)
        G = (X.T @ (Y - P))[:, others].T.ravel()
        I = info(X, P[:, others])
        step = np.linalg.solve(I, G)
        B[:, others] += step.reshape(len(others), p).T
        if np.max(np.abs(step)) < tol:
            break
    P = softmax(X @ B)
    ll = math.fsum(np.log(P[np.arange(N), y]))
    lls.append(ll)
    return B, ll, info(X, P[:, others]), lls, P


def info(X, P):
    """sum_i (diag(p_i) - p_i p_i^T) (x) x_i x_i^T, class-major blocks."""
    N, p = X.shape
    J = P.shape[1]
    I = np.zeros((J * p, J * p))
    for k in range(J):
        for l in range(J):
            w = P[:, k] * ((k == l) - P[:, l])
            I[k * p:(k + 1) * p, l * p:(l + 1) * p] = (X * w[:, None]).T @ X
    return I


def nhanes():
    import descdata
    d = descdata.nhanes_describe()
    d = d[d.health.notna()]
    R['n_health'] = len(d)
    R['health_counts_all'] = d.health.value_counts().sort_index().astype(int).tolist()
    d = d[d.bmi.notna()].reset_index(drop=True)
    y = d.health.to_numpy().astype(int) - 1
    age10 = (d.age.to_numpy() - 50) / 10
    female = (d.sex.to_numpy() == 2).astype(float)
    bmi5 = (d.bmi.to_numpy() - 30) / 5
    N = len(y)
    R['N'] = N
    R['counts'] = np.bincount(y, minlength=5).tolist()
    R['n_female'] = int(female.sum())
    R['age_mean'] = float(np.mean(d.age))
    R['bmi_median'] = float(np.median(d.bmi))
    one = np.ones(N)
    models = {
        'null': np.column_stack([one]),
        'age': np.column_stack([one, age10]),
        'age_sex': np.column_stack([one, age10, female]),
        'age_bmi': np.column_stack([one, age10, bmi5]),
        'sex_bmi': np.column_stack([one, female, bmi5]),
        'full': np.column_stack([one, age10, female, bmi5]),
    }
    fits = {k: fit(X, y, 5) for k, X in models.items()}
    B, ll, I, lls, P = fits['full']
    X = models['full']
    R['full_B'] = B[:, 1:].T.tolist()                 # rows: Very good..Poor; cols: const, age10, female, bmi5
    cov = np.linalg.inv(I)
    R['full_se'] = np.sqrt(np.diag(cov)).reshape(4, 4).tolist()
    R['full_ll'] = ll
    R['newton_lls'] = lls
    R['null_ll'] = fits['null'][1]
    R['null_B'] = fits['null'][0][0, 1:].tolist()
    # exact closed form of the intercept-only fit
    c = R['counts']
    for k in range(1, 5):
        assert abs(R['null_B'][k - 1] - math.log(c[k] / c[0])) < 1e-12
    R['null_se'] = np.sqrt(np.diag(np.linalg.inv(fits['null'][2]))).tolist()
    for k in range(1, 5):
        assert abs(R['null_se'][k - 1] - math.sqrt(1 / c[k] + 1 / c[0])) < 1e-12
    # likelihood ratio statistics (deviance differences), df 4 each
    from scipy.stats import chi2
    lr = {}
    for name, small in (('age', 'sex_bmi'), ('female', 'age_bmi'), ('bmi', 'age_sex')):
        stat = 2 * (ll - fits[small][1])
        lr[name] = (stat, float(chi2.sf(stat, 4)))
    lr['all'] = (2 * (ll - fits['null'][1]), float(chi2.sf(2 * (ll - fits['null'][1]), 12)))
    R['lr'] = lr
    # Wald for BMI, Poor vs Excellent
    b, se = R['full_B'][3][3], R['full_se'][3][3]
    R['wald_bmi_poor'] = (b, se, b / se, math.exp(b), math.exp(b - 1.96 * se), math.exp(b + 1.96 * se))
    # score equations: X^T (Y - P) = 0, in particular fitted class counts = observed
    Y = np.eye(5)[y]
    S = X.T @ (Y - P)
    R['score_maxabs'] = float(np.max(np.abs(S)))
    R['fitted_counts'] = P.sum(axis=0).tolist()
    # Hessian (information) eigenvalues against Bohning's bound, per observation
    ev = np.linalg.eigvalsh(I / N)
    R['info_eig'] = (float(ev[0]), float(ev[-1]))
    xtx = np.linalg.eigvalsh(X.T @ X / N)
    R['bohning'] = 0.5 * float(xtx[-1])
    # full parametrization (all 5 classes): null space of dimension p
    Ifull = info(X, P) / N
    evf = np.linalg.eigvalsh(Ifull)
    R['info_full_small'] = evf[:6].tolist()
    # for the figure: coefficients (inputs x classes, reference column of zeros) and input ranges
    (HERE / 'data').mkdir(exist_ok=True)
    (HERE / 'data' / f'{SLUG}.json').write_text(json.dumps(dict(
        classes=HEALTH, B=B.tolist(), inputs=['1', '(age - 50)/10', 'female', '(bmi - 30)/5'],
        bmi_range=[float(np.percentile(d.bmi, 1)), float(np.percentile(d.bmi, 99))],
        age_range=[18, 80]), indent=1))
    # figure caption: excellent + very good at the ends of the two panels
    ends = []
    for x in ([1, 0, 1, (18 - 30) / 5], [1, 0, 1, (53 - 30) / 5], [1, (18 - 50) / 10, 1, 0], [1, (80 - 50) / 10, 1, 0]):
        pr = softmax(np.array(x) @ B)[0]
        ends.append(float(pr[0] + pr[1]))
    R['fig_ends'] = ends
    assert round(np.percentile(d.bmi, 1)) == 18 and round(np.percentile(d.bmi, 99)) == 53
    # fitted probabilities for two profiles: woman aged 50, BMI 25 and 40
    for bmi in (25, 40):
        x = np.array([1, 0, 1, (bmi - 30) / 5])
        R[f'profile_{bmi}'] = softmax(x @ B)[0].tolist()
    # monotone by class: BMI coefficients increase from Very good to Poor
    R['ordered_bmi'] = all(np.diff([0] + [R['full_B'][k][3] for k in range(4)]) > 0)
    # saturated age-group model: health x age group
    from cdadata import health_age
    h, a = health_age()
    tab = np.zeros((3, 5), int)
    np.add.at(tab, (a, h), 1)
    R['tab_age'] = tab.tolist()
    Xg = np.column_stack([np.ones(len(h)), (a == 1).astype(float), (a == 2).astype(float)])
    Bg, llg, _, _, Pg = fit(Xg, h, 5)
    Bn, lln, _, _, _ = fit(np.ones((len(h), 1)), h, 5)
    for g in range(3):
        row = tab[g] / tab[g].sum()
        assert np.max(np.abs(Pg[np.argmax(a == g)] - row)) < 1e-10
    E = np.outer(tab.sum(1), tab.sum(0)) / tab.sum()
    G2 = 2 * float(np.sum(tab * np.log(tab / E)))
    assert abs(G2 - 2 * (llg - lln)) < 1e-8
    R['G2_age'] = G2
    R['G2_age_p'] = float(chi2.sf(G2, 8))
    R['sat_coef'] = Bg[:, 1:].T.tolist()


def bigram():
    import infotheory
    t = infotheory.shakespeare()
    ch = sorted(set(t))
    s = {c: i for i, c in enumerate(ch)}
    ids = np.array([s[c] for c in t])
    n = int(0.9 * len(ids))
    tr = ids[:n]
    C = np.zeros((65, 65), np.int64)
    np.add.at(C, (tr[:-1], tr[1:]), 1)
    R['bg_pairs'] = int(C.sum())
    R['bg_zero'] = int((C == 0).sum())
    R['bg_rows_with_zero'] = int((C == 0).any(axis=1).sum())
    # every character occurs as a previous character, so the one-hot design has full column rank
    assert (C.sum(axis=1) > 0).all()
    tot = C.sum(axis=1, keepdims=True)
    with np.errstate(divide='ignore'):
        L = np.where(C > 0, np.log(C / tot), 0.0)
    H = -math.fsum((C[C > 0] * L[C > 0]).tolist()) / C.sum()
    R['bg_floor'] = H
    # logits ln(count share) on seen pairs and -M below the row's... : -M on unseen pairs
    out = {}
    for M in (5, 10, 20):
        Z = np.where(C > 0, L, -float(M))
        lse = np.log(np.exp(Z).sum(axis=1))
        loss = -math.fsum((C * (Z - lse[:, None])).ravel().tolist()) / C.sum()
        out[M] = loss
    R['bg_loss_M'] = out
    # the excess over the floor is sum_a share(a) ln(1 + z_a e^{-M}), z_a = number of zero cells in row a
    for M, v in out.items():
        ex = math.fsum((tot[:, 0] / C.sum() * np.log1p((C == 0).sum(axis=1) * math.exp(-M))).tolist())
        assert abs(v - H - ex) < 1e-12


def gpt(path=None):
    path = Path(path) if path else HERE / 'data' / 'multinomial-and-softmax-regression-gpt.json'
    if not path.exists():
        print('no GPT results yet:', path)
        return
    d = json.loads(path.read_text())
    S = d['seeds']
    R['gpt_cfg'] = d['config']
    R['gpt_torch'] = d['torch']
    R['gpt_nseeds'] = len(S)

    def q(key):
        fn = key if callable(key) else (lambda r: r[key])
        v = np.array([fn(r) for r in S], float)
        return float(np.median(v)), float(np.percentile(v, 25)), float(np.percentile(v, 75))
    R['gpt'] = {}
    G = R['gpt']
    for key in ('trained_train_ce', 'trained_val_ce', 'full_train_ce', 'full_grad_maxabs', 'full_count_maxabs_diff',
                'full_count_maxrel_diff', 'rowmean_norm', 'row_norm_median', 'init_rowmean_norm',
                'init_row_norm_median', 'grad_maxabs_diff', 'grad_maxabs', 'grad_classsum_maxabs',
                'trained_grad_maxabs', 'centered_val_ce_diff', 'hess_full_largest', 'hess_ref_largest',
                'bohning_bound', 'train_seconds', 'refit_seconds', 'seconds', 'trained_norm', 'classes_le5'):
        G[key] = q(key)
    for lam in ('lam0.001', 'lam1e-05'):
        for key in ('train_ce', 'val_ce', 'grad_maxabs', 'iters', 'colsum_norm', 'coef_maxabs',
                    'coef_maxabs_class_count', 'norm', 'val_prob_maxabs_diff'):
            G[lam + '_' + key] = q(lambda r, lam=lam, key=key: r[lam][key])
        G[lam + '_train_gain'] = q(lambda r, lam=lam: r['trained_train_ce'] - r[lam]['train_ce'])
        G[lam + '_val_loss'] = q(lambda r, lam=lam: r[lam]['val_ce'] - r['trained_val_ce'])
        G[lam + '_val_worse'] = sum(1 for r in S if r[lam]['val_ce'] > r['trained_val_ce'])
        G[lam + '_train_better'] = sum(1 for r in S if r[lam]['train_ce'] < r['trained_train_ce'])
        G[lam + '_max'] = dict(colsum=max(r[lam]['colsum_norm'] for r in S), grad=max(r[lam]['grad_maxabs'] for r in S),
                               iters=max(r[lam]['iters'] for r in S), halvings=max(t[3] for r in S for t in r[lam]['trace']))
    G['nulls_full'] = sorted({sum(1 for v in r['hess_full_smallest'] if abs(v) < 1e-10) for r in S})
    G['nulls_ref'] = sorted({sum(1 for v in r['hess_ref_smallest'] if abs(v) < 1e-10) for r in S})
    G['next_after_null'] = q(lambda r: sorted(abs(v) for v in r['hess_full_smallest'])[129])
    G['max_null'] = max(sorted(abs(v) for v in r['hess_full_smallest'])[128] for r in S)
    G['max_ln_rel'] = max(r['ln_null_rel'] for r in S)
    G['x_sv_min'] = q(lambda r: r['x_singular_smallest'][-1])
    G['x_sv_max'] = q(lambda r: r['x_singular_largest'])
    G['refit_grad_max'] = max(r[lam]['grad_maxabs'] for r in S for lam in ('lam0.001', 'lam1e-05'))
    G['colsum_max'] = max(r[lam]['colsum_norm'] for r in S for lam in ('lam0.001', 'lam1e-05'))
    G['worst_distinct'] = len({r['full_count_worst'][0] for r in S})
    G['max_ln_shift'] = max(r['ln_shift_val_ce_diff'] for r in S)
    G['bound_ok'] = all(r['hess_ref_largest'] <= r['bohning_bound'] for r in S)
    G['max_grad_diff'] = max(r['grad_maxabs_diff'] for r in S)
    G['max_classsum'] = max(r['grad_classsum_maxabs'] for r in S)
    G['max_centered'] = max(r['centered_val_ce_diff'] for r in S)
    G['drift_ratio'] = q(lambda r: r['rowmean_norm'] / r['init_rowmean_norm'])
    G['n_train'] = S[0]['n_train']
    G['n_val'] = S[0]['n_val']
    G['full_n'] = S[0]['full_n']
    G['absent'] = sorted({r['classes_absent'] for r in S})
    G['worst_class'] = [r['full_count_worst'] for r in S]


def theorems():
    """Exact or numerical checks of the theorems on small seeded cases."""
    rng = np.random.default_rng(20261118)
    for _ in range(200):
        K = int(rng.integers(2, 7))
        z = rng.normal(size=K) * 3
        pi = softmax(z)[0]
        S = np.diag(pi) - np.outer(pi, pi)
        ev = np.linalg.eigvalsh(S)
        assert abs(ev[0]) < 1e-12 and ev[1] > 1e-12                      # rank K-1 (Theorem 1)
        assert np.max(np.abs(S @ np.ones(K))) < 1e-15
        bound = 0.5 * (np.eye(K) - np.ones((K, K)) / K)
        assert np.linalg.eigvalsh(bound - S)[0] > -1e-12                  # Theorem 7
        # Theorem 1 part 2: gradient of A is the softmax (finite differences)
        th = z[:-1] - z[-1]
        A = lambda t: math.log1p(math.fsum(np.exp(t)))
        for k in range(K - 1):
            e = np.zeros(K - 1)
            e[k] = 1e-6
            assert abs((A(th + e) - A(th - e)) / 2e-6 - pi[k]) < 1e-8
    # Theorem 3/4 on a random regression
    n, p, K = 200, 3, 4
    X = np.column_stack([np.ones(n), rng.normal(size=(n, p - 1))])
    Btrue = rng.normal(size=(p, K))
    y = np.array([rng.choice(K, p=pr) for pr in softmax(X @ Btrue)])
    Y = np.eye(K)[y]
    B = rng.normal(size=(p, K))
    c = rng.normal(size=p)
    assert np.max(np.abs(softmax(X @ B) - softmax(X @ (B + c[:, None])))) < 1e-12
    G = X.T @ (Y - softmax(X @ B))
    assert np.max(np.abs(G.sum(axis=1))) < 1e-10                          # Theorem 4 part 1
    s0 = B.sum(axis=1).copy()
    for _ in range(500):                                                  # plain gradient ascent, step 1/L
        L = 0.5 * np.linalg.eigvalsh(X.T @ X / n)[-1]
        f0 = -math.fsum(np.log(softmax(X @ B)[np.arange(n), y])) / n
        B = B + (X.T @ (Y - softmax(X @ B)) / n) / L
        f1 = -math.fsum(np.log(softmax(X @ B)[np.arange(n), y])) / n
        assert f1 <= f0 + 1e-15                                           # safe step (Theorem 7)
    assert np.max(np.abs(B.sum(axis=1) - s0)) < 1e-10
    # L2 penalty: the maximizer has columns summing to zero
    from scipy.optimize import minimize
    lam = 0.5

    def negpen(b):
        Bm = b.reshape(p, K)
        P = softmax(X @ Bm)
        val = -math.fsum(np.log(P[np.arange(n), y])) + lam / 2 * np.sum(Bm ** 2)
        g = -(X.T @ (Y - P)) + lam * Bm
        return val, g.ravel()
    res = minimize(negpen, rng.normal(size=p * K), jac=True, method='L-BFGS-B',
                   options=dict(gtol=1e-12, ftol=1e-15, maxiter=5000))
    assert np.max(np.abs(res.x.reshape(p, K).sum(axis=1))) < 1e-6
    # Theorem 9: random members of Q have lower total entropy
    Bh, ll, I, _, Ph = fit(X, y, K, ref=K - 1)
    H = lambda Q: -np.sum(np.where(Q > 0, Q * np.log(np.where(Q > 0, Q, 1)), 0))
    from scipy.linalg import null_space
    # directions E (n x K) with rows summing to 0 and X^T E = 0 keep q in Q
    M = np.vstack([np.kron(np.eye(n), np.ones((1, K))),
                   np.kron(X.T, np.eye(K))])
    Nsp = null_space(M)
    for _ in range(20):
        E = (Nsp @ rng.normal(size=Nsp.shape[1])).reshape(n, K)
        t = 0.9 / np.max(np.abs(E) / Ph)
        Q = Ph + t * E * 0.5
        assert np.min(Q) > 0
        assert np.max(np.abs(X.T @ (Q - Y))) < 1e-8
        D = np.sum(Q * np.log(Q / Ph))
        assert abs(H(Q) - (H(Ph) - D)) < 1e-8 and D > 0
    R['theorems_checked'] = True


def problems():
    # Problem 1: intercept-only, reference Excellent
    c = R['counts']
    n = R['N']
    b = math.log(c[4] / c[0])
    se = math.sqrt(1 / c[4] + 1 / c[0])
    R['p1'] = dict(b=b, se=se, orr=c[4] / c[0], lo=math.exp(b - 1.96 * se), hi=math.exp(b + 1.96 * se))
    pi = np.array(c[1:]) / n
    pr = c[0] / n
    Iinv = (np.diag(1 / pi) + np.ones((4, 4)) / pr) / n
    I = n * (np.diag(pi) - np.outer(pi, pi))
    assert np.max(np.abs(I @ Iinv - np.eye(4))) < 1e-12
    # Problem 2: numbers already in R (G2_age); log odds ratio Poor vs Excellent, 60+ vs 18-39
    t = R['tab_age']
    R['p2'] = dict(lor=math.log((t[2][4] / t[2][0]) / (t[0][4] / t[0][0])), icpt=math.log(t[0][4] / t[0][0]),
                   n=int(np.sum(t)))
    assert abs(R['p2']['lor'] - R['sat_coef'][3][2]) < 1e-9
    assert abs(R['p2']['icpt'] - R['sat_coef'][3][0]) < 1e-9
    # Problem 3: separation
    x = np.array([1, 2, 3, 4, 5, 6], float)
    y = np.array([0, 0, 1, 1, 2, 2])
    X = np.column_stack([np.ones(6), x])
    D = np.array([[0, -5, -14], [0, 2, 4]], float)
    F = X @ D
    assert all(F[i, y[i]] > F[i, k] for i in range(6) for k in range(3) if k != y[i])
    R['p3_F'] = F.tolist()
    losses = {}
    for tt in (1, 2, 5):
        P = softmax(X @ (tt * D))
        losses[tt] = -math.fsum(np.log(P[np.arange(6), y]))
    R['p3_losses'] = losses
    # overlap: add a class-1 observation at x = 6
    x2 = np.append(x, 6.0)
    y2 = np.append(y, 0)
    X2 = np.column_stack([np.ones(7), x2])
    B2, ll2, I2, lls2, P2 = fit(X2, y2, 3, ref=0)
    R['p3_ll'] = ll2
    R['p3_B'] = B2[:, 1:].T.tolist()
    R['p3_iters'] = len(lls2) - 1
    # check no separating direction by linear programming: maximize nothing subject to
    # x_i'(d_{y_i} - d_k) >= 0, d_0 = 0, and normalisation; the feasible set must be {0}
    from scipy.optimize import linprog
    rows = []
    for i in range(7):
        for k in range(3):
            if k == y2[i]:
                continue
            r = np.zeros(4)                      # d_1 (2), d_2 (2); d_0 = 0
            for cls, sgn in ((y2[i], 1), (k, -1)):
                if cls > 0:
                    r[2 * (cls - 1):2 * cls] += sgn * X2[i]
            rows.append(-r)                      # -r d <= 0
    A = np.array(rows)
    for j in range(4):
        for sgn in (1, -1):
            obj = np.zeros(4)
            obj[j] = -sgn
            res = linprog(obj, A_ub=A, b_ub=np.zeros(len(A)), bounds=[(-1, 1)] * 4)
            assert res.status == 0 and abs(res.fun) < 1e-9
    # Problem 4: Gumbel-max sampling, 30 seeds x 10,000 draws
    z = np.array([0.0, 1.0, 2.0])
    pz = softmax(z)[0]
    R['p4_pi'] = pz.tolist()
    S = math.fsum(np.exp(z))
    R['p4_lse'] = math.log(S)
    counts = []
    for s in range(1, 31):
        g = np.random.default_rng(s).gumbel(size=(10_000, 3))
        win = np.argmax(z + g, axis=1)
        counts.append(np.bincount(win, minlength=3))
    counts = np.array(counts)
    # exact quantiles of the shares (Fractions, NumPy's linear interpolation), so that rounding is half up
    # from the exact value and not from a float such as 0.24114999999999998
    from cdadata import median_iqr
    qs = [median_iqr(counts[:, k], 10_000) for k in range(3)]
    R['p4_med'] = [q[0] for q in qs]
    R['p4_q1'] = [q[1] for q in qs]
    R['p4_q3'] = [q[2] for q in qs]
    for k in range(3):
        for a, b in zip(qs[k], (np.median(counts[:, k] / 10_000), np.percentile(counts[:, k] / 10_000, 25),
                                np.percentile(counts[:, k] / 10_000, 75))):
            assert abs(float(a) - b) < 1e-12


def sci(v):
    """a small number as the page writes it in TeX, one significant figure: 2 \\times 10^{-30}"""
    e = math.floor(math.log10(abs(v)))
    m = round(v / 10 ** e)
    if m == 10:
        m, e = 1, e + 1
    return f'{m} \\times 10^{{{e}}}'


def check():
    from ptcheck import Page
    pg = Page(SLUG)
    s = pg.show
    s('answered', R['n_health'], 0)
    s('N', R['N'], 0)
    for c in R['counts']:
        s('count', c, 0)
    s('women', R['n_female'], 0)
    # Newton table
    for it, ll in enumerate(R['newton_lls'][:5]):
        pg.ctx(f'iteration {it}', f'| {it} | {fmt3(ll)} |')
    pg.ctx('iteration 5', '| 5 | ' + MINUS + f'{-R["newton_lls"][5]:,.6f} |')
    assert abs(R['newton_lls'][5] - R['full_ll']) < 1e-8
    assert abs(R['newton_lls'][0] + R['N'] * math.log(5)) < 1e-6
    assert R['score_maxabs'] < 1.25e-13
    pg.ctx('score max', '$1.2 \\times 10^{-13}$')
    pg.ctx('newton steps', f'stops after {len(R["newton_lls"]) - 1} steps')
    # coefficient table
    names = ['Very good', 'Good', 'Fair', 'Poor']
    for k in range(4):
        cells = ' | '.join(f'{fmt(R["full_B"][k][j], 3)} ({fmt(R["full_se"][k][j], 3)})' for j in range(4))
        pg.ctx(f'coef {names[k]}', f'| {names[k]} | {cells} |')
    w = R['wald_bmi_poor']
    for v, pl in ((w[0], 3), (w[1], 3), (w[2], 2), (w[3], 3), (w[4], 3), (w[5], 3)):
        s('wald', v, pl)
    for name, row in (('age', 'Age'), ('female', 'Female'), ('bmi', 'BMI')):
        stat, pv = R['lr'][name]
        shown = fmt(pv, 3) if pv > 1e-3 else f'${sci(pv)}$'
        pg.ctx(f'lr {name}', f'| {row} | {fmt(stat, 2)} | {shown} |')
    s('lr all', R['lr']['all'][0], 2)
    for bmi in (25, 40):
        pg.ctx(f'profile {bmi}', '(' + ', '.join(fmt(v, 3) for v in R[f'profile_{bmi}']) + ')')
    assert R['ordered_bmi']
    assert all(a < b for a, b in zip([R['full_B'][k][1] for k in range(3)], [R['full_B'][k][1] for k in range(1, 4)]))
    assert R['full_B'][0][1] > 0
    assert fmt(R['newton_lls'][5], 6) == fmt(R['full_ll'], 6) and fmt(R['newton_lls'][4], 6) != fmt(R['full_ll'], 6)
    pg.ctx('bmi order', '(' + ', '.join(fmt(R['full_B'][k][3], 3) for k in range(4)) + ')')
    assert max(abs(a - b) for a, b in zip(R['fitted_counts'], R['counts'])) < 1e-11
    e = [fmt(v, 2) for v in R['fig_ends']]
    pg.ctx('caption', f'falls from about {e[0]} to {e[1]} across BMI and from about {e[2]} to {e[3]} across age')
    s('info min', R['info_eig'][0], 4)
    s('info max', R['info_eig'][1], 3)
    assert all(abs(v) < 1e-15 for v in R['info_full_small'][:4]) and R['info_full_small'][4] > 1e-3
    s('info next', R['info_full_small'][4], 4)
    s('bohning', R['bohning'], 3)
    assert R['info_eig'][1] < R['bohning']
    # bigram
    s('pairs', R['bg_pairs'], 0)
    s('zero', R['bg_zero'], 0)
    assert R['bg_rows_with_zero'] == 65
    s('floor', R['bg_floor'], 4)
    s('floor7', R['bg_floor'], 7)
    for M, pl in ((5, 4), (10, 4), (20, 7)):
        s(f'M={M}', R['bg_loss_M'][M], pl)
    # problems
    p1 = R['p1']
    for v, pl in ((p1['lo'], 3), (p1['hi'], 3), (p1['orr'], 3), (p1['b'], 3), (p1['se'], 3)):
        s('p1', v, pl)
    for v in R['null_B']:
        s('null b', v, 3)
    for v in R['null_se']:
        s('null se', v, 3)
    s('G2', R['G2_age'], 2)
    pg.ctx('G2 p', f'${sci(R["G2_age_p"])}$')
    s('lor', R['p2']['lor'], 3)
    pg.text('icpt (TeX)', fmt(R['p2']['icpt'], 3).replace(MINUS, '-'))
    s('or', math.exp(R['p2']['lor']), 2)
    for g, lab in enumerate(['18–39', '40–59', '60 and over']):
        pg.ctx(f'table {lab}', f'| {lab} | ' + ' | '.join(f'{v:,}' for v in R['tab_age'][g]) + ' |')
    assert R['p2']['n'] == R['n_health']
    for t, v in R['p3_losses'].items():
        s(f'p3 t={t}', v, 3)
    for k in range(2):
        for j in range(2):
            pg.text('p3 coef (TeX)', fmt(R['p3_B'][k][j], 3).replace(MINUS, '-'))
    s('p3 ll', R['p3_ll'], 3)
    pg.ctx('p3 iters', f'finds it in {R["p3_iters"]} steps')
    for v in R['p4_pi']:
        s('p4 pi', v, 4)
    for v in (math.e, math.e ** 2, math.fsum([1, math.e, math.e ** 2])):
        s('p4 exp', v, 4)
    for v in R['p4_med'] + R['p4_q1'] + R['p4_q3']:
        s('p4 share', v, 4)
    dev = max(abs(a - b) for a, b in zip(R['p4_med'], R['p4_pi']))
    s('p4 dev', dev, 4)
    for k in range(3):
        assert R['p4_q1'][k] <= R['p4_pi'][k] <= R['p4_q3'][k]
    s('p4 sd', math.sqrt(R['p4_pi'][2] * (1 - R['p4_pi'][2]) / 10_000), 4)
    s('p4 lse', R['p4_lse'], 4)
    s('p4 2+ln3', 2 + math.log(3), 4)
    if 'gpt' in R:
        check_gpt(pg)
    pg.done()


def fmt3(v):
    from pagecheck import fmt as f
    return f(v, 3)


def fmt(v, pl):
    from pagecheck import fmt as f
    return f(v, pl)


MINUS = chr(0x2212)


def med_iqr(t, pl):
    return f'{fmt(t[0], pl)} [{fmt(t[1], pl)} to {fmt(t[2], pl)}]'


def check_gpt(pg):
    G = R['gpt']
    s = pg.show
    assert R['gpt_nseeds'] == 30
    assert G['n_train'] == 16384 and G['n_val'] == 111520 and G['full_n'] == 1003840
    for v in (G['n_train'], G['n_val'], G['full_n']):
        s('positions', v, 0)
    pg.ctx('val loss (opening)', f'median validation loss of {fmt(G["trained_val_ce"][0], 3)} nats')
    # gradient identity
    pg.ctx('grad diff', f'to within ${sci(G["max_grad_diff"])}$ in every model')
    pg.ctx('grad size', f'gradient entries of size up to {fmt(G["grad_maxabs"][0], 3)}')
    pg.ctx('class sum', f'sum to zero to within ${sci(G["max_classsum"])}$')
    # drift of the free direction
    pg.ctx('init', f'its length is {med_iqr(G["init_rowmean_norm"], 3)}')
    pg.ctx('trained', f'after training it is {med_iqr(G["rowmean_norm"], 3)}')
    s('row norm', G['row_norm_median'][0], 3)
    assert G['max_centered'] < 1e-15
    # layer normalization
    pg.ctx('ln rel', f'at most ${sci(G["max_ln_rel"])}$ of')
    pg.ctx('sv min', f'is ${sci(G["x_sv_min"][0])}$ against a largest of {fmt(G["x_sv_max"][0], 2)}')
    assert G['nulls_full'] == [129] and G['nulls_ref'] == [64]
    assert G['max_null'] < 1e-14
    pg.ctx('null max', 'exactly 129 eigenvalues below $10^{-14}$ per position')
    pg.ctx('next', f'followed by a jump to ${sci(G["next_after_null"][0])}$')
    pg.ctx('hmax', f'The largest eigenvalue per position is {fmt(G["hess_full_largest"][0], 2)}')
    pg.ctx('bohning', f'= {fmt(G["bohning_bound"][0], 2)}$ (Theorem 7)'.replace('= ', '= ', 1))
    assert G['bound_ok']
    # trained head on the whole split
    pg.ctx('full ce', f'mean loss of {med_iqr(G["full_train_ce"], 3)} nats per character')
    pg.ctx('val ce', f'validation loss of {med_iqr(G["trained_val_ce"], 3)}')
    pg.ctx('full grad', f'is {med_iqr(G["full_grad_maxabs"], 3)}')
    pg.ctx('count diff', f'by as much as {fmt(G["full_count_maxabs_diff"][0], 0)} positions')
    pg.ctx('worst chars', f'it is one of {G["worst_distinct"]} different characters')
    # refits
    assert G['refit_grad_max'] < 1e-12 and G['colsum_max'] < 1e-11
    for lab, tr, va, nm in (('Trained', G['trained_train_ce'], G['trained_val_ce'], G['trained_norm']),
                            ('Refit, $\\lambda = 10^{-3}$', G['lam0.001_train_ce'], G['lam0.001_val_ce'], G['lam0.001_norm']),
                            ('Refit, $\\lambda = 10^{-5}$', G['lam1e-05_train_ce'], G['lam1e-05_val_ce'], G['lam1e-05_norm'])):
        pg.ctx(f'table {lab}', f'| {lab} | {fmt(tr[0], 3)} | {fmt(va[0], 3)} | {fmt(nm[0], 1)} |')
    pg.ctx('worse a', f'in {G["lam0.001_val_worse"]} of 30 models at $\\lambda = 10^{{-3}}$')
    pg.ctx('worse b', f'and {G["lam1e-05_val_worse"]} of 30 at $\\lambda = 10^{{-5}}$')
    assert G['lam0.001_train_better'] == 30 and G['lam1e-05_train_better'] == 30
    pg.ctx('max coef', f'from {fmt(G["lam0.001_coef_maxabs"][0], 2)} to {fmt(G["lam1e-05_coef_maxabs"][0], 2)}')
    pg.ctx('norms', f'rises from {fmt(G["lam0.001_norm"][0], 1)} to {fmt(G["lam1e-05_norm"][0], 1)}')
    pg.ctx('refit grad', 'largest gradient entry below $10^{-12}$ per position')
    pg.ctx('colsum', 'sum to zero to within $10^{-11}$, as Theorem 4 requires')
    pg.ctx('centered', 'by less than $10^{-15}$ in every model')
    s('init row norm', G['init_row_norm_median'][0], 3)
    cfg = R['gpt_cfg']
    assert cfg['steps'] * cfg['batch'] * cfg['block'] == 2_560_000
    assert (cfg['C'], cfg['heads'], cfg['layers'], cfg['block'], cfg['batch'], cfg['steps'], cfg['lr']) == \
        (64, 4, 3, 32, 32, 2500, 1e-3)
    pg.ctx('positions seen', '2,560,000 positions (2,500 batches of 32 windows of 32 characters)')
    assert 65 * 65 - 129 == 4096 and R['gpt_torch'].startswith('2.15')
    assert G['absent'] == [4]


if __name__ == '__main__':
    nhanes()
    bigram()
    theorems()
    problems()
    gpt()
    check()
