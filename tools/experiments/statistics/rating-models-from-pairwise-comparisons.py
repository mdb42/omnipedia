"""Numbers for the library article `rating-models-from-pairwise-comparisons` (unit Statistics of Model
Evaluation): the Bradley-Terry model fitted to the MT-bench expert judgments, its standard errors, a
cluster bootstrap over questions, a coverage simulation, two models of ties, goodness of fit, Elo run
over random orders of the same votes, the GPT-4 judge's votes, and pairwise outcomes derived from the
HELM MMLU results of evaldata.py.

System Python (NumPy, SciPy); about 2 to 4 minutes after the data are cached (the first run downloads
the MT-bench votes, about 3 minutes, and the HELM files, about 1 minute). Run from the repository root:

    python tools/experiments/statistics/rating-models-from-pairwise-comparisons.py

Seeds: the cluster bootstrap uses seeds 7,410,000 + s, the coverage simulation 7,420,000 + s, the
Elo orders 7,430,000 + s and the MMLU cluster bootstrap 7,440,000 + s, for s = 1, ..., 30 (the site's
convention: 30 runs, median and interquartile range). Writes data/rating-models-from-pairwise-comparisons.json
for tools/figures/rating-models-from-pairwise-comparisons.py.
"""
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import optimize, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaldata  # noqa: E402
import pairdata  # noqa: E402
from pagecheck import Page, fmt  # noqa: E402

page = Page('rating-models-from-pairwise-comparisons')
SEEDS = range(1, 31)
ELO = 400 / math.log(10)           # Elo points per unit of log-odds
OUT = {}

NAMES = {'gpt-4': 'GPT-4', 'claude-v1': 'Claude-v1', 'gpt-3.5-turbo': 'GPT-3.5', 'vicuna-13b-v1.2': 'Vicuna-13B',
         'alpaca-13b': 'Alpaca-13B', 'llama-13b': 'LLaMA-13B'}


def med_iqr(xs):
    q = np.percentile(np.asarray(xs, float), [50, 25, 75])
    return float(q[0]), float(q[1]), float(q[2])


def sig(x):
    return 1.0 / (1.0 + np.exp(-x))


# ---------------------------------------------------------------- Bradley-Terry machinery

def loglik(beta, w):
    d = beta[:, None] - beta[None, :]
    return float(np.sum(w * np.log(sig(d))))


def mm_fit(w, tol=1e-12, max_iter=100000, trace=False):
    """Zermelo's iteration (Hunter's MM algorithm (3)), all components at once. Returns beta (mean zero)."""
    k = len(w)
    n = w + w.T
    W = w.sum(1)
    p = np.ones(k)
    hist = [loglik(np.log(p), w)]
    for it in range(1, max_iter + 1):
        den = (n / (p[:, None] + p[None, :])).sum(1)
        new = W / den
        new /= np.exp(np.log(new).mean())
        hist.append(loglik(np.log(new), w))
        step = np.max(np.abs(np.log(new) - np.log(p)))
        p = new
        if step < tol:
            break
    beta = np.log(p) - np.log(p).mean()
    return (beta, it, hist) if trace else beta


def info(beta, n):
    """Fisher information of the log-likelihood in beta: the Laplacian with weights n_ij p_ij (1 - p_ij)."""
    p = sig(beta[:, None] - beta[None, :])
    c = n * p * (1 - p)
    return np.diag(c.sum(1)) - c


def newton_fit(w, beta0=None, tol=1e-12):
    """Newton's method with the last model as reference (beta_k = 0); returns beta with mean zero."""
    k = len(w)
    n = w + w.T
    W = w.sum(1)
    b = np.zeros(k) if beta0 is None else beta0 - beta0[-1]
    for _ in range(100):
        p = sig(b[:, None] - b[None, :])
        g = W - (n * p).sum(1)
        H = info(b, n)
        step = np.linalg.solve(H[:-1, :-1], g[:-1])
        b[:-1] += step
        if np.max(np.abs(step)) < tol:
            break
    return b - b.mean()


def cov_ref(beta, n, ref):
    """Inverse information with model `ref` held at 0, embedded in a k x k matrix (zeros for ref)."""
    k = len(beta)
    keep = [i for i in range(k) if i != ref]
    V = np.zeros((k, k))
    V[np.ix_(keep, keep)] = np.linalg.inv(info(beta, n)[np.ix_(keep, keep)])
    return V


def se_diff(V, i, j):
    e = np.zeros(len(V))
    e[i], e[j] = 1, -1
    return float(np.sqrt(e @ V @ e))


def strongly_connected(w):
    k = len(w)
    A = w > 0
    for start in range(k):
        seen = {start}
        stack = [start]
        while stack:
            u = stack.pop()
            for v in np.nonzero(A[u])[0]:
                if v not in seen:
                    seen.add(int(v))
                    stack.append(int(v))
        if len(seen) < k:
            return False
    return True


# ---------------------------------------------------------------- data

M = pairdata.MODELS
k = len(M)
votes = pairdata.votes('human')
w = np.zeros((k, k))
t = np.zeros((k, k))
for v in votes:
    a, b = M.index(v.model_a), M.index(v.model_b)
    if v.winner == 'model_a':
        w[a, b] += 1
    elif v.winner == 'model_b':
        w[b, a] += 1
    else:
        t[a, b] += 1
        t[b, a] += 1
n = w + w.T
nties = int(t.sum() / 2)
ndec = int(w.sum())
print('MT-bench human votes')
page.show('votes', len(votes), 0, near='votes')
page.show('ties', nties, 0, near='tie')
page.show('decisive', ndec, 0, near='decisive')
page.show('tie share %', Fraction(100 * nties, len(votes)), 0, near='tie')
experts = {v.judge for v in votes if v.judge.startswith('expert')}
authors = {v.judge for v in votes if v.judge.startswith('author')}
assert len(experts) + len(authors) == len({v.judge for v in votes})
page.show('expert judges', len(experts), 0, near='experts')
page.show('expert votes', sum(v.judge in experts for v in votes), 0, near='experts')
page.show('author judges', len(authors), 0, near='authors')
page.show('author votes', sum(v.judge in authors for v in votes), 0, near='authors')
per_turn = {}
for v in votes:
    key = (v.question_id, min(v.model_a, v.model_b), max(v.model_a, v.model_b), v.turn)
    per_turn[key] = per_turn.get(key, 0) + 1
assert max(per_turn.values()) == 7
page.text('most votes on one pair of answers', 'up to seven judges')
page.show('questions', len({v.question_id for v in votes}), 0, near='questions')
assert ndec + nties == len(votes)
# probit against logit: the best scale and the largest gap
from scipy import optimize as _opt  # noqa: E402
_x = np.linspace(-12, 12, 240001)
_s = 1 / (1 + np.exp(-_x))
_res = _opt.minimize_scalar(lambda a: np.max(np.abs(_s - stats.norm.cdf(a * _x))), bounds=(0.4, 0.8),
                            method='bounded', options={'xatol': 1e-10})
page.show('probit scale', 1 / _res.x, 3, near='Phi(x/')
_shown = float(fmt(1 / _res.x, 3))
_gap_shown = float(np.max(np.abs(_s - stats.norm.cdf(_x / _shown))))
assert abs(_gap_shown - _res.fun) < 5e-5        # the bound holds at the scale displayed, to four places
page.show('largest probit-logit gap at the shown scale', _gap_shown, 4)

# win shares, average pairwise win rate, the schedule
W = w.sum(1)
share = W / n.sum(1)
avgwr = np.array([np.mean([w[i, j] / n[i, j] for j in range(k) if j != i]) for i in range(k)])
iG, iC, i35, iV, iA, iL = (M.index(m) for m in M)
print('win shares and games')
for i in range(k):
    page.show(f'games {M[i]}', int(n[i].sum()), 0)
    page.show(f'wins {M[i]}', int(W[i]), 0)
    page.show(f'share {M[i]}', Fraction(int(W[i]), int(n[i].sum())), 3)
    page.show(f'avg pair win rate {M[i]}', avgwr[i], 3)
weak = [iV, iA, iL]
page.show('GPT-3.5 games vs the three 13B models', int(n[i35, weak].sum()), 0)
page.show('Claude games vs the three 13B models', int(n[iC, weak].sum()), 0)
page.show('GPT-3.5 share of its games vs 13B', Fraction(int(n[i35, weak].sum()), int(n[i35].sum())), 2)
page.show('Claude share of its games vs 13B', Fraction(int(n[iC, weak].sum()), int(n[iC].sum())), 2)
page.show('Claude-GPT-3.5 decisive comparisons', int(n[iC, i35]), 0)
page.show('GPT-3.5 vs Claude wins', int(w[i35, iC]), 0)
page.show('LLaMA beats GPT-4', int(w[iL, iG]), 0, near='12 times')
iu_ = np.triu_indices(k, 1)
page.show('fewest meetings of a pair', int(n[iu_].min()), 0, near='met between')
page.show('most meetings of a pair', int(n[iu_].max()), 0, near='met between')
assert (w + np.eye(k) > 0).all()     # every pair has wins in both directions

# ---------------------------------------------------------------- the fit
assert strongly_connected(w)
beta, iters, hist = mm_fit(w, trace=True)
assert all(b >= a - 1e-9 for a, b in zip(hist, hist[1:])), 'MM log-likelihood must not decrease'
beta_n = newton_fit(w)
assert np.max(np.abs(beta - beta_n)) < 1e-9
p_hat = sig(beta[:, None] - beta[None, :])
score = W - (n * p_hat).sum(1)
assert np.max(np.abs(score)) < 1e-7, score
print('MM iterations to 1e-12:', iters)
beta1, it6, _ = mm_fit(w, tol=1e-6, trace=True)
page.show('MM iterations to 1e-6', it6, 0, near='steps no rating moves')
ll_hat = loglik(beta, w)
page.show('log-likelihood at the MLE', ll_hat, 1)
page.show('log-likelihood at start', hist[0], 1)
page.show('log-likelihood after one MM step', hist[1], 1)
print('ratings')
for i in range(k):
    page.show(f'beta {M[i]}', beta[i], 2)
    page.show(f'Elo {M[i]}', ELO * beta[i], 0)
    page.show(f'expected wins {M[i]}', (n[i] * p_hat[i]).sum(), 1)
page.show('P(Claude beats GPT-3.5)', p_hat[iC, i35], 3)
# agreement between different judges' decisive votes on the same answer pair (same question and turn)
_groups = {}
for v in votes:
    if v.winner not in ('model_a', 'model_b'):
        continue
    win = v.model_a if v.winner == 'model_a' else v.model_b
    key = (v.question_id, v.turn, min(v.model_a, v.model_b), max(v.model_a, v.model_b))
    _groups.setdefault(key, []).append((v.judge, win))
_agree = _pairs = 0
_expect = []
for (q_, t_, a_, b_), lst in _groups.items():
    pab = p_hat[M.index(a_), M.index(b_)]
    for x in range(len(lst)):
        for y in range(x + 1, len(lst)):
            if lst[x][0] == lst[y][0]:
                continue
            _pairs += 1
            _agree += lst[x][1] == lst[y][1]
            _expect.append(pab * pab + (1 - pab) * (1 - pab))
page.show('pairs of votes by different judges', _pairs, 0, near='pairs of decisive votes')
page.show('observed agreement %', Fraction(100 * _agree, _pairs), 1, near='pairs of decisive votes')
page.show('expected agreement % under independence', 100 * math.fsum(_expect) / _pairs, 1, near='pairs of decisive votes')

page.show('P(GPT-4 beats LLaMA)', p_hat[iG, iL], 3)
page.show('P(GPT-4 beats Claude)', p_hat[iG, iC], 3)
page.show('observed Claude vs GPT-3.5 share', Fraction(int(w[iC, i35]), int(n[iC, i35])), 3)
page.show('Elo per log-odds', ELO, 2)
page.show('Elo 100 points as a win probability', 1 / (1 + 10 ** (-100 / 400)), 2)
OUT['beta'] = beta.tolist()

# standard errors
V = cov_ref(beta, n, iV)
pairs_se = {}
for (i, j) in [(iG, iC), (iC, i35), (i35, iV), (iV, iA), (iA, iL)]:
    s = se_diff(V, i, j)
    d = beta[i] - beta[j]
    pairs_se[(i, j)] = s
    page.show(f'diff {M[i]}-{M[j]}', d, 2)
    page.show(f'SE {M[i]}-{M[j]}', s, 3)
    page.show(f'z {M[i]}-{M[j]}', d / s, 2)
    page.show(f'95% low {M[i]}-{M[j]}', d - 1.959963984540054 * s, 2)
    page.show(f'95% high {M[i]}-{M[j]}', d + 1.959963984540054 * s, 2)
# the difference is invariant to the reference
for ref in range(k):
    assert abs(se_diff(cov_ref(beta, n, ref), iC, i35) - pairs_se[(iC, i35)]) < 1e-10
# pseudo-inverse gives the same variances of differences
Vp = np.linalg.pinv(info(beta, n))
assert abs(se_diff(Vp, iC, i35) - pairs_se[(iC, i35)]) < 1e-10
d_c35 = beta[iC] - beta[i35]
page.show('two-sided p Claude vs GPT-3.5', 2 * stats.norm.sf(abs(d_c35 / pairs_se[(iC, i35)])), 2)

# ---------------------------------------------------------------- cluster bootstrap over questions
qids = sorted({v.question_id for v in votes})
qidx = {q: r for r, q in enumerate(qids)}
G = len(qids)
Wq = np.zeros((G, k, k))           # decisive votes per question
for v in votes:
    a, b = M.index(v.model_a), M.index(v.model_b)
    if v.winner == 'model_a':
        Wq[qidx[v.question_id], a, b] += 1
    elif v.winner == 'model_b':
        Wq[qidx[v.question_id], b, a] += 1
assert np.array_equal(Wq.sum(0), w)
B = 1000
boot_se = {key: [] for key in pairs_se}
for s in SEEDS:
    rng = np.random.default_rng(7_410_000 + s)
    reps = {key: [] for key in pairs_se}
    for _ in range(B):
        cnt = np.bincount(rng.integers(0, G, G), minlength=G)
        wb = np.tensordot(cnt, Wq, axes=1)
        bb = newton_fit(wb, beta0=beta.copy())
        for (i, j) in pairs_se:
            reps[(i, j)].append(bb[i] - bb[j])
    for key in pairs_se:
        boot_se[key].append(np.std(reps[key], ddof=1))
print('cluster bootstrap SEs (B = 1000, 30 seeds)')
for (i, j), s in pairs_se.items():
    m_, lo, hi = med_iqr(boot_se[(i, j)])
    page.show(f'boot SE {M[i]}-{M[j]}', m_, 3)
    page.show(f'boot SE ratio {M[i]}-{M[j]}', m_ / s, 2)
m_, lo, hi = med_iqr(boot_se[(iC, i35)])
page.show('boot SE Claude-GPT-3.5 q1', lo, 3)
page.show('boot SE Claude-GPT-3.5 q3', hi, 3)
ratios = {key: med_iqr(boot_se[key])[0] / s for key, s in pairs_se.items()}
rmin, rmax = min(ratios.values()), max(ratios.values())
page.show('smallest SE ratio', rmin, 2, near='times the model')
page.show('largest SE ratio', rmax, 2, near='times the model')
page.show('GPT-4 - Claude in bootstrap SEs', (beta[iG] - beta[iC]) / med_iqr(boot_se[(iG, iC)])[0], 1)
page.show('variance inflation low', round(rmin, 2) ** 2, 1, near='factors of about')
page.show('variance inflation high', round(rmax, 2) ** 2, 1, near='factors of about')
OUT['boot_se'] = {f'{M[i]}|{M[j]}': med_iqr(v) for (i, j), v in boot_se.items()}

# ---------------------------------------------------------------- coverage of the Wald interval under the model
REPS = 1000
cov_hits = {(iC, i35): [], (iG, iC): []}
for s in SEEDS:
    rng = np.random.default_rng(7_420_000 + s)
    hits = {key: 0 for key in cov_hits}
    iu = np.triu_indices(k, 1)
    for _ in range(REPS):
        ws = np.zeros((k, k))
        x = rng.binomial(n[iu].astype(int), p_hat[iu])
        ws[iu] = x
        ws[(iu[1], iu[0])] = n[iu] - x
        bs = newton_fit(ws, beta0=beta.copy())
        Vs = cov_ref(bs, n, iV)
        for (i, j) in cov_hits:
            d = bs[i] - bs[j]
            sd = se_diff(Vs, i, j)
            true = beta[i] - beta[j]
            hits[(i, j)] += abs(d - true) <= 1.959963984540054 * sd
    for key in cov_hits:
        cov_hits[key].append(Fraction(hits[key], REPS))
for (i, j), v in cov_hits.items():
    q = np.percentile([float(x) for x in v], [50, 25, 75])
    page.show(f'coverage {M[i]}-{M[j]}', q[0], 3)
    page.show(f'coverage q1 {M[i]}-{M[j]}', q[1], 3)
    page.show(f'coverage q3 {M[i]}-{M[j]}', q[2], 3)

# ---------------------------------------------------------------- ties
w_half = w + t / 2
beta_half = mm_fit(w_half)
print('half-win ratings', np.round(beta_half, 3))
assert list(np.argsort(-beta_half)) == list(np.argsort(-beta))
page.show('half beta GPT-4', beta_half[iG], 2)
page.show('half beta LLaMA', beta_half[iL], 2)


def davidson_negll(par):
    b = np.concatenate([par[:-1], [0.0]])
    th = par[-1]
    nll = 0.0
    grad = np.zeros(k + 1)
    for i in range(k):
        for j in range(i + 1, k):
            ei, ej = math.exp(b[i]), math.exp(b[j])
            et = math.exp(th + (b[i] + b[j]) / 2)
            D = ei + ej + et
            nll -= w[i, j] * (b[i] - math.log(D)) + w[j, i] * (b[j] - math.log(D)) \
                + t[i, j] * (th + (b[i] + b[j]) / 2 - math.log(D))
            tot = w[i, j] + w[j, i] + t[i, j]
            # d log D / d b_i = (ei + et/2)/D ; d/d th = et/D
            grad[i] -= w[i, j] + t[i, j] / 2 - tot * (ei + et / 2) / D
            grad[j] -= w[j, i] + t[i, j] / 2 - tot * (ej + et / 2) / D
            grad[k] -= t[i, j] - tot * et / D
    g = np.concatenate([grad[:k - 1], [grad[k]]])
    return nll, g


x0 = np.concatenate([beta[:-1] - beta[-1], [0.0]])
res = optimize.minimize(davidson_negll, x0, jac=True, method='BFGS', options={'gtol': 1e-10, 'maxiter': 10000})
assert res.success or np.max(np.abs(res.jac)) < 1e-6, res.message
bd = np.concatenate([res.x[:-1], [0.0]])
bd -= bd.mean()
nu = math.exp(res.x[-1])
print('Davidson ratings, nu')
for i in range(k):
    page.show(f'Davidson beta {M[i]}', bd[i], 2)
page.show('Davidson nu', nu, 2)
pt_equal = nu / (2 + nu)
page.show('Davidson tie probability for equal models', pt_equal, 2)
# tie probability for Claude vs GPT-3.5 and GPT-4 vs LLaMA under Davidson, against the observed tie shares
for (i, j) in [(iC, i35), (iG, iL)]:
    ei, ej, et = math.exp(bd[i]), math.exp(bd[j]), nu * math.exp((bd[i] + bd[j]) / 2)
    page.show(f'Davidson P(tie) {M[i]}-{M[j]}', et / (ei + ej + et), 2)
    page.show(f'observed tie share {M[i]}-{M[j]}', Fraction(int(t[i, j]), int(n[i, j] + t[i, j])), 2)
OUT['beta_half'] = beta_half.tolist()
OUT['beta_davidson'] = bd.tolist()

# ---------------------------------------------------------------- goodness of fit
iu = np.triu_indices(k, 1)
E = n * p_hat
G2 = 2 * float(np.sum(w[w > 0] * np.log(w[w > 0] / E[w > 0])))
X2 = float(np.sum((w[iu] - E[iu]) ** 2 / (n[iu] * p_hat[iu] * (1 - p_hat[iu]))))
df = len(iu[0]) - (k - 1)
page.show('G2', G2, 1)
page.show('X2', X2, 1)
page.show('df', df, 0, near='degrees of freedom')
page.show('p G2', stats.chi2.sf(G2, df), 2)
page.show('p X2', stats.chi2.sf(X2, df), 2)
# largest standardized residual
z = (w - E) / np.sqrt(n * p_hat * (1 - p_hat) + (n == 0))
i_, j_ = np.unravel_index(np.argmax(np.abs(np.where(np.triu(np.ones((k, k)), 1) > 0, z, 0))), z.shape)
print('largest residual', M[i_], M[j_], z[i_, j_])
page.show('largest residual', abs(z[i_, j_]), 2)
page.show('observed share in largest-residual pair', Fraction(int(w[i_, j_]), int(n[i_, j_])), 3)
page.show('fitted share in largest-residual pair', p_hat[i_, j_], 3)
OUT['largest_residual'] = [M[i_], M[j_], float(z[i_, j_])]
# weak stochastic transitivity of the raw proportions
pr = np.where(n > 0, w / np.maximum(n, 1), 0.5)
viol = 0
for a in range(k):
    for b in range(k):
        for c in range(k):
            if len({a, b, c}) == 3 and pr[a, b] > 0.5 and pr[b, c] > 0.5 and pr[a, c] < 0.5:
                viol += 1
page.show('transitivity violations', viol, 0, near='triples')

# ---------------------------------------------------------------- Elo over random orders
games = []
for i in range(k):
    for j in range(k):
        games += [(i, j)] * int(w[i, j])          # winner, loser
games = np.array(games)
assert len(games) == ndec
KS = [4, 16, 32]
elo_final = {K: [] for K in KS}
flip = {K: 0 for K in KS}
traj = {}
for K in KS:
    for s in SEEDS:
        rng = np.random.default_rng(7_430_000 + s)
        order = rng.permutation(len(games))
        r = np.full(k, 1000.0)
        tr = [] if s == 1 else None
        for g in order:
            a, b = games[g]
            ea = 1 / (1 + 10 ** ((r[b] - r[a]) / 400))
            r[a] += K * (1 - ea)
            r[b] -= K * (1 - ea)
            if tr is not None:
                tr.append(r.copy())
        assert abs(r.sum() - 1000 * k) < 1e-6        # Elo is zero-sum
        elo_final[K].append(r - r.mean())
        flip[K] += r[i35] > r[iC]
        if tr is not None:
            traj[K] = np.array(tr)[::10].tolist()
mle_elo = ELO * beta
for K in KS:
    F = np.array(elo_final[K])
    dev = np.abs(F - mle_elo).max(1)
    md = med_iqr(dev)[0]
    for i in [iG, iC, i35, iL]:
        m_, lo, hi = med_iqr(F[:, i])
        print(f'   K={K} {M[i]} median {m_:.1f} IQR {lo:.1f}-{hi:.1f}  MLE {mle_elo[i]:.1f}')
    gm = med_iqr(F[:, iG])[0]
    width = np.subtract(*np.percentile(F[:, iG], [75, 25]))
    row = f'| {K} | {fmt(gm, 0)} | {fmt(width, 0)} | {fmt(md, 0)} | {flip[K]} of 30 |'
    page.text(f'Elo table row K={K}', row)
    avg = F.mean(0)
    if K == 16:
        page.show('Elo K=16 mean over orders, GPT-4', avg[iG], 0, near='averages are')
        page.show('Elo K=16 mean over orders, LLaMA', avg[iL], 0, near='averages are')
    if K == 4:
        page.show('Elo K=4 LLaMA median', med_iqr(F[:, iL])[0], 0, near='short of the batch')
        page.show('Elo K=4 GPT-4 median', gm, 0, near='short of the batch')
OUT['elo_traj'] = {str(K): traj[K] for K in KS}
OUT['elo_final'] = {str(K): np.array(elo_final[K]).tolist() for K in KS}
OUT['mle_elo'] = mle_elo.tolist()
OUT['models'] = [NAMES[m] for m in M]
# at the MLE the average Elo update over the games is zero for every model
r = mle_elo
upd = np.zeros(k)
for a, b in games:
    ea = 1 / (1 + 10 ** ((r[b] - r[a]) / 400))
    upd[a] += 1 - ea
    upd[b] -= 1 - ea
assert np.max(np.abs(upd)) < 1e-6

# ---------------------------------------------------------------- the GPT-4 judge
gv = pairdata.votes('gpt4_pair')
wg = np.zeros((k, k))
tg = 0
incons = 0
for v in gv:
    a, b = M.index(v.model_a), M.index(v.model_b)
    if v.winner == 'model_a':
        wg[a, b] += 1
    elif v.winner == 'model_b':
        wg[b, a] += 1
    else:
        tg += 1
        incons += v.winner == 'tie (inconsistent)'
page.show('GPT-4 judge votes', len(gv), 0, near='GPT-4')
page.show('GPT-4 judge ties', tg, 0, near='tie')
page.show('GPT-4 judge inconsistent', incons, 0, near='inconsistent')
assert strongly_connected(wg)
beta_g = mm_fit(wg)
for i in range(k):
    page.show(f'GPT-4 judge beta {M[i]}', beta_g[i], 2)
spread_h = beta[iG] - beta[iL]
spread_g = beta_g[iG] - beta_g[iL]
page.show('human spread', spread_h, 2)
page.show('GPT-4 judge spread', spread_g, 2)
page.show('spread ratio', spread_g / spread_h, 2)
page.show('GPT-4 judge Claude - GPT-3.5', beta_g[iC] - beta_g[i35], 2)
assert list(np.argsort(-beta_g)) == list(np.argsort(-beta))
OUT['beta_gpt4judge'] = beta_g.tolist()

# ---------------------------------------------------------------- pairs derived from MMLU
r = evaldata.mmlu()
SEL = ['mistralai_mixtral-8x7b-32kseqlen', 'google_gemini-1.0-pro-001', 'meta_llama-2-70b',
       'openai_gpt-3.5-turbo-0613', 'anthropic_claude-instant-1.2', 'google_text-bison@001', 'qwen_qwen1.5-14b']
Cm = r.correct.astype(np.int64)
K28 = len(r.models)
Wm = Cm @ (1 - Cm).T
np.fill_diagonal(Wm, 0)
acc = Cm.mean(1)
nq = Cm.shape[1]
page.show('MMLU questions', nq, 0, near='questions')
page.show('MMLU models', K28, 0, near='models')
bm = mm_fit(Wm.astype(float), tol=1e-11)
ob, oa = list(np.argsort(-bm)), list(np.argsort(-acc))
swaps = [(r.models[a], r.models[b]) for a, b in zip(ob, oa) if a != b]
print('BT order vs accuracy order, 28 models: positions that differ', swaps)
# net wins equal k * correct_i - total correct (all models answer every question)
net = Wm.sum(1) - Wm.sum(0)
assert np.array_equal(net, K28 * Cm.sum(1) - Cm.sum())
# the claude-instant / gpt-3.5 pair, which BT and accuracy order differently
iCI, iGT = r.models.index('anthropic_claude-instant-1.2'), r.models.index('openai_gpt-3.5-turbo-0613')
assert (acc[iCI] > acc[iGT]) != (bm[iCI] > bm[iGT])
page.show('acc claude-instant', acc[iCI], 4)
page.show('acc gpt-3.5', acc[iGT], 4)
page.show('correct claude-instant', int(Cm[iCI].sum()), 0)
page.show('correct gpt-3.5', int(Cm[iGT].sum()), 0)
page.show('BT28 gpt-3.5 ahead of claude-instant by', bm[iGT] - bm[iCI], 3, near='ahead by')
b_, c_ = int(Wm[iCI, iGT]), int(Wm[iGT, iCI])
page.show('b claude-instant over gpt-3.5', b_, 0)
page.show('c gpt-3.5 over claude-instant', c_, 0)
lr = math.log(b_ / c_)
se2 = math.sqrt(1 / b_ + 1 / c_)
page.show('two-model log(b/c)', lr, 3)
page.show('two-model SE', se2, 3)
page.show('two-model z', lr / se2, 2)
page.show('McNemar z', (b_ - c_) / math.sqrt(b_ + c_), 2)
# a cluster bootstrap over questions for the 28-model fit: the two models' difference
diffs = []
for s in SEEDS[:30]:
    rng = np.random.default_rng(7_440_000 + s)
    reps = []
    for _ in range(200):
        cnt = np.bincount(rng.integers(0, nq, nq), minlength=nq)
        Wb = (Cm * cnt) @ (1 - Cm).T
        np.fill_diagonal(Wb, 0)
        bb = newton_fit(Wb.astype(float), beta0=bm.copy())
        reps.append(bb[iCI] - bb[iGT])
    diffs.append(np.std(reps, ddof=1))
Vm = cov_ref(bm, (Wm + Wm.T).astype(float), iGT)
se_model = se_diff(Vm, iCI, iGT)
m_, lo, hi = med_iqr(diffs)
page.show('BT28 model SE', se_model, 3)
page.show('BT28 boot SE', m_, 3)
page.show('BT28 boot SE ratio', m_ / se_model, 1)
page.show('28-model SE over two-model SE', se_model / se2, 2, near='about a quarter')
assert len(swaps) // 2 == 3
page.text('swapped adjacent pairs', 'swap three adjacent pairs')
assert all(abs(ob.index(r.models.index(a)) - oa.index(r.models.index(a))) == 1 for a, _ in swaps)
half = K28 // 2
page.show('games from one question', half * (K28 - half), 0, near='of the 378')
page.show('pairs of 28', K28 * (K28 - 1) // 2, 0, near='pairs at once')
page.show('b + c', b_ + c_, 0, section='Worked problems')
page.show('b - c', b_ - c_, 0, section='Worked problems')

# ---------------------------------------------------------------- worked problems
print('worked problems')
# Problem 1: three models, one MM step by hand
w3 = np.array([[0, 3, 2], [1, 0, 3], [1, 1, 0]], float)
n3 = w3 + w3.T
W3 = w3.sum(1)
p1 = W3 / (n3 / 2).sum(1)
for i, x in enumerate(W3):
    page.show(f'P1 wins {i}', int(x), 0, section='Worked problems')
for i, x in enumerate(p1):
    page.show(f'P1 step pi {i}', Fraction(int(W3[i]) * 2, int(n3[i].sum())), 3, section='Worked problems')
ll0 = loglik(np.zeros(3), w3)
ll1 = loglik(np.log(p1), w3)
page.show('P1 loglik start', ll0, 3, section='Worked problems')
page.show('P1 loglik after step', ll1, 3, section='Worked problems')
q1 = sig(np.log(p1)[:, None] - np.log(p1)[None, :])
page.show('P1 step p_AB', q1[0, 1], 3, section='Worked problems')
page.show('P1 step p_AC', q1[0, 2], 3, section='Worked problems')
page.show('P1 step p_BC', q1[1, 2], 3, section='Worked problems')
assert abs(3 * math.log(round(q1[0, 1], 3)) + math.log(1 - round(q1[0, 1], 3)) + 2 * math.log(round(q1[0, 2], 3))
           + math.log(1 - round(q1[0, 2], 3)) + 3 * math.log(round(q1[1, 2], 3)) + math.log(1 - round(q1[1, 2], 3))
           - ll1) < 0.002
b3 = mm_fit(w3)
for i in range(3):
    page.show(f'P1 MLE beta {i}', b3[i], 3, section='Worked problems')
p3 = sig(b3[:, None] - b3[None, :])
for i in range(3):
    page.show(f'P1 expected wins {i}', (n3[i] * p3[i]).sum(), 3, section='Worked problems')
page.show('P1 P(A beats C)', p3[0, 2], 3, section='Worked problems')
# Problem 2: an Elo update by hand
ea = 1 / (1 + 10 ** (100 / 400))
page.show('P2 expected score', ea, 4, section='Worked problems')
page.show('P2 gain', 32 * (1 - ea), 2, section='Worked problems')
page.show('P2 new rating low', 1500 + 32 * (1 - ea), 2, section='Worked problems')
page.show('P2 new rating high', 1600 - 32 * (1 - ea), 2, section='Worked problems')
page.show('P2 gain if favourite wins', 32 * ea, 2, section='Worked problems')
# Problem 4: the variance of a two-model difference
page.show('P4 var', 1 / b_ + 1 / c_, 6, section='Worked problems')

(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'rating-models-from-pairwise-comparisons.json').write_text(json.dumps(OUT))
page.done()
