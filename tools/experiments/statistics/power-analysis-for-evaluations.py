"""Every number in the library article power-analysis-for-evaluations (Power Analysis for Evaluations).

System Python (NumPy, SciPy); the HELM per-question results come through evaldata.py (first load
downloads about 30 MB into the system temp folder, later loads take a second). Runs in about two to
four minutes. Writes data/power-analysis-for-evaluations.json for the figure script.

Running example: Claude 3 Opus against GPT-4 (0613) on the 14,042 MMLU test questions of HELM
(evaldata.mmlu()). The 14,042 questions serve as the population of questions; simulated
evaluations draw questions from it with replacement, so that the questions of one simulated
evaluation are independent draws from a known population with a known mean difference.
Seeds: 30 seeds per setting, seed = BASE + s, s = 0..29, with BASE stated at each experiment.
Results are reported as the median and interquartile range over the 30 seeds.

    python tools/experiments/statistics/power-analysis-for-evaluations.py [--draft]
"""
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaldata                      # noqa: E402
from pagecheck import Page          # noqa: E402

page = Page('power-analysis-for-evaluations', allow_missing='--draft' in sys.argv)
show, text = page.show, page.text
OUT = {}

Z = stats.norm.ppf(0.975)            # z_{1 - alpha/2}, alpha = 0.05
ZB = stats.norm.ppf(0.80)            # z_{1 - beta}, power 0.80
Phi = stats.norm.cdf


def med_iqr(x):
    q = np.percentile(np.asarray(x, float), [25, 50, 75])
    return q[1], q[0], q[2]


def power_z(lam, z=Z):
    """Two-sided power of a z test whose statistic is normal with mean lam and sd 1."""
    return Phi(lam - z) + Phi(-lam - z)


def n_for(var, delta, z=Z, zb=ZB):
    return (z + zb) ** 2 * var / delta ** 2


# ------------------------------------------------------------------------------------------------
print('== the running pair ==')
r = evaldata.mmlu()
NAME = {'anthropic_claude-3-opus-20240229': 'Claude 3 Opus', 'openai_gpt-4-0613': 'GPT-4 (0613)'}
A, B = 'anthropic_claude-3-opus-20240229', 'openai_gpt-4-0613'
sA = r.correct[r.models.index(A)].astype(np.int64)
sB = r.correct[r.models.index(B)].astype(np.int64)
N = len(sA)
text('questions', f'{N:,}')
n11 = int(((sA == 1) & (sB == 1)).sum()); n12 = int(((sA == 1) & (sB == 0)).sum())
n21 = int(((sA == 0) & (sB == 1)).sum()); n22 = int(((sA == 0) & (sB == 0)).sum())
pA, pB = Fraction(int(sA.sum()), N), Fraction(int(sB.sum()), N)
show('acc Opus', 100 * pA, 2); show('acc GPT-4', 100 * pB, 2)
show('n11', n11, 0); show('n12', n12, 0, near='only'); show('n21', n21, 0, near='only'); show('n22', n22, 0)
Delta = Fraction(n12 - n21, N)
show('Delta (points)', 100 * Delta, 2)
show('Delta', Delta, 4)
disc = Fraction(n12 + n21, N)                      # discordance share, delta of mcnemars-test
var_d = disc - Delta ** 2                          # population variance of d (divisor N)
show('discordant share', disc, 4)
show('var d', var_d, 4)
sd_d = math.sqrt(var_d)
show('sd d', sd_d, 4)
varA, varB = pA * (1 - pA), pB * (1 - pB)
show('var A', varA, 4); show('var B', varB, 4)
cov = Fraction(n11, N) - pA * pB
rAB = float(cov) / math.sqrt(varA * varB)
show('r_AB', rAB, 3)
var_unp = varA + varB
show('unpaired var', var_unp, 4)
show('ratio unpaired/paired', var_unp / var_d, 2)
assert abs(float(var_d) - float(varA + varB - 2 * cov)) < 1e-15
OUT['pair'] = dict(Delta=float(Delta), var_d=float(var_d), var_unp=float(var_unp), N=N)

print('== sample size and MDE ==')
show('z975', Z, 2); show('z80', ZB, 4)
show('(z+zb)^2', (Z + ZB) ** 2, 3)
n_pair = n_for(float(var_d), float(Delta))
n_unp = n_for(float(var_unp), float(Delta))
show('n paired', math.ceil(n_pair), 0)
show('n unpaired', math.ceil(n_unp), 0)
# McNemar's formula (mcnemars-test): uses the null variance disc for the critical value
n_mcn = ((Z * math.sqrt(disc) + ZB * math.sqrt(var_d)) / float(Delta)) ** 2
show('n McNemar', math.ceil(n_mcn), 0)
show('McNemar / paired', n_mcn / n_pair, 4)
lam_full = float(Delta) * math.sqrt(N) / sd_d
show('lambda at N', lam_full, 2)
show('power at N', power_z(lam_full), 3)
mde = lambda n, v=float(var_d): (Z + ZB) * math.sqrt(v / n)
show('MDE at N (points)', 100 * mde(N), 2)
for n in (100, 164, 500, 1000):
    show(f'MDE at {n} (points)', 100 * mde(n), 1)
for n in (1000, 2000):
    lam = float(Delta) * math.sqrt(n) / sd_d
    show(f'power at {n}', power_z(lam), 3)
OUT['mde_curve'] = [(n, mde(n)) for n in [50, 100, 150, 200, 300, 500, 750, 1000, 1500, 2000, 3000, 5000,
                                          7500, 10000, 14042, 20000]]

print('== simulation of power (draws with replacement from the 14,042) ==')
D = (sA - sB).astype(np.int64)
SIM_N = [1000, 2000, 4000, math.ceil(n_pair), N]
R = 2000
BASE = 31_000_000
sim = {}
signif_est = {}
for n in SIM_N:
    rates, exag, wrong = [], [], []
    for s in range(30):
        rng = np.random.default_rng(BASE + s)
        rej = 0
        sig_vals = []
        for chunk in range(R // 200):
            idx = rng.integers(0, N, size=(200, n))
            x = D[idx]
            m = x.mean(axis=1)
            sd = x.std(axis=1, ddof=1)
            zst = m / (sd / math.sqrt(n))
            sig = np.abs(zst) > Z
            rej += int(sig.sum())
            sig_vals.extend(m[sig].tolist())
        rates.append(rej / R)
        sv = np.array(sig_vals)
        exag.append(np.abs(sv).mean() / float(Delta))
        wrong.append((sv < 0).mean())
    sim[n] = (med_iqr(rates), med_iqr(exag), med_iqr(wrong))
    lam = float(Delta) * math.sqrt(n) / sd_d
    print(f'  n={n}: formula {power_z(lam):.3f}; simulated {sim[n][0]}')
for n in SIM_N:
    (m, lo, hi), _, _ = sim[n]
    show(f'sim power n={n} median', m, 3); show(f'sim power n={n} q1', lo, 3); show(f'sim power n={n} q3', hi, 3)
    lam = float(Delta) * math.sqrt(n) / sd_d
    show(f'formula power n={n}', power_z(lam), 3)
OUT['sim'] = {str(n): sim[n][0] for n in SIM_N}

print('== Type S and exaggeration (Gelman and Carlin) ==')


def design(lam, z=Z):
    """power, Type S rate and exaggeration ratio for an unbiased normal estimate with mean lam
    standard errors (lam > 0) and two-sided threshold z."""
    pw = Phi(lam - z) + Phi(-lam - z)
    typeS = Phi(-lam - z) / pw
    e_abs = lam * (Phi(lam - z) - Phi(-lam - z)) + stats.norm.pdf(lam - z) + stats.norm.pdf(lam + z)
    return pw, typeS, e_abs / (lam * pw)


pw, ts, ex = design(2.8)
show('G&C power at 2.8', pw, 2); show('G&C exaggeration at 2.8', ex, 3)
assert f'{ts:.1e}' == '1.2e-06', ts
text('G&C type S at 2.8', '1.2 \\times 10^{-6}')
# numerical check of the closed form
zz = np.linspace(-12, 15, 2_000_001); dz = zz[1] - zz[0]
for lam in (0.5, 1.0, 2.8):
    dens = stats.norm.pdf(zz - lam)
    sigm = np.abs(zz) > Z
    num = np.sum(np.abs(zz)[sigm] * dens[sigm]) * dz
    assert abs(num / (lam * np.sum(dens[sigm]) * dz) - design(lam)[2]) < 1e-5
for n in (1000, 2000):
    lam = float(Delta) * math.sqrt(n) / sd_d
    pw, ts, ex = design(lam)
    show(f'lambda n={n}', lam, 2)
    show(f'typeS n={n}', ts, 3); show(f'exag n={n}', ex, 2)
    if n == 1000:
        ex1000 = ex
    (_, (em, elo, ehi), (wm, wlo, whi)) = sim[n]
    show(f'sim exag n={n} median', em, 2); show(f'sim exag n={n} q1', elo, 2); show(f'sim exag n={n} q3', ehi, 2)
    show(f'sim wrong sign n={n} median', wm, 3)
OUT['design'] = [(lam, *design(lam)) for lam in np.linspace(0.25, 4.0, 76)]

print('== all 378 pairs ==')
C = r.correct.astype(np.int64)
M = len(r.models)
rs, needs, deltas, vds = [], [], [], []
for a in range(M):
    for b in range(a + 1, M):
        d = C[a] - C[b]
        rs.append(np.corrcoef(C[a], C[b])[0, 1])
        dl = d.mean(); vd = d.var()
        deltas.append(abs(dl)); vds.append(vd)
        needs.append(n_for(vd, dl) if dl != 0 else math.inf)
rs = np.array(rs); needs = np.array(needs); deltas = np.array(deltas); vds = np.array(vds)
text('pairs', f'{len(rs)}')
m_, lo_, hi_ = med_iqr(rs)
show('median r', m_, 2); show('r q1', lo_, 2); show('r q3', hi_, 2)
show('min r', rs.min(), 2); show('max r', rs.max(), 2)
detect = int((needs <= N).sum())
show('pairs detectable at N', detect, 0)
show('pairs not detectable at N', len(rs) - detect, 0)
show('pairs needing > 1000', int((needs > 1000).sum()), 0)
small = deltas < 0.02
show('pairs closer than 2 points', int(small.sum()), 0)
m_, lo_, hi_ = med_iqr(vds[small])
show('median var d close pairs', m_, 3)
OUT['pairs'] = dict(r=rs.tolist(), need=[float(x) if np.isfinite(x) else None for x in needs],
                    delta=deltas.tolist())

print('== clustered sampling: subjects as clusters ==')
G = len(r.subjects)
cl = r.cluster
mu_g = np.array([D[cl == g].mean() for g in range(G)])
var_g = np.array([D[cl == g].var() for g in range(G)])       # within-subject, divisor n_g
tau2 = mu_g.var()                                            # between subjects, equal weights, divisor G
sw2 = var_g.mean()
rho = tau2 / (tau2 + sw2)
show('G', G, 0)
show('tau2', tau2, 6); show('sigma_w2', sw2, 4); show('rho d', rho, 4)
sA_g = np.array([sA[cl == g].mean() for g in range(G)])
rhoA = sA_g.var() / (sA_g.var() + np.array([sA[cl == g].var() for g in range(G)]).mean())
show('rho Opus scores', rhoA, 3)
for m in (20, 50):
    show(f'deff m={m}', 1 + (m - 1) * rho, 3)
show('deff scores m=50', 1 + 49 * rhoA, 2)
# simulation: g subjects without replacement, m questions with replacement within each
g_, m_cl = 20, 50
BASE_CL = 32_000_000
vr = []
for s in range(30):
    rng = np.random.default_rng(BASE_CL + s)
    means = np.empty(4000)
    idx_by = [np.flatnonzero(cl == g) for g in range(G)]
    for k in range(4000):
        gs = rng.choice(G, size=g_, replace=True)
        tot = 0.0
        for g in gs:
            tot += D[idx_by[g][rng.integers(0, len(idx_by[g]), m_cl)]].sum()
        means[k] = tot / (g_ * m_cl)
    vr.append(means.var() / ((tau2 + sw2) / (g_ * m_cl)))
m_, lo_, hi_ = med_iqr(vr)
show('sim deff median', m_, 3); show('sim deff q1', lo_, 3); show('sim deff q3', hi_, 3)
show('formula deff g20 m50', 1 + (m_cl - 1) * rho, 3)
# sampling noise in the observed subject means (as estimates for new topics)
n_g = np.array([(cl == g).sum() for g in range(G)])
noise = float(np.mean(var_g / n_g))
tau2_c = tau2 - noise
rho_c = tau2_c / (tau2_c + sw2)
show('noise in tau2', noise, 4); show('tau2 plug-in 4dp', tau2, 4)
show('rho corrected', rho_c, 4)
show('deff corrected m=50', 1 + 49 * rho_c, 2)


def icc(x):
    mg = np.array([x[cl == g].mean() for g in range(G)])
    return mg.var() / (mg.var() + np.array([x[cl == g].var() for g in range(G)]).mean())


icc_score = [icc(C[a].astype(float)) for a in range(M)]
icc_d, below_both = [], 0
for a in range(M):
    for b in range(a + 1, M):
        v = icc((C[a] - C[b]).astype(float))
        icc_d.append(v)
        below_both += v < min(icc_score[a], icc_score[b])
show('median ICC scores', np.median(icc_score), 3)
show('median ICC differences', np.median(icc_d), 3)
show('max ICC differences', max(icc_d), 3)
show('min ICC scores', min(icc_score), 3)
show('pairs with diff ICC below both', below_both, 0)

print('== answers given more than once: HELM Classic, three runs with the same five examples in three orders ==')
c = evaldata.classic()
A2, B2 = 'openai_text-davinci-003', 'openai_text-davinci-002'
SA = c.correct[c.models.index(A2)].astype(float)      # 3 x 514
SB = c.correct[c.models.index(B2)].astype(float)
nq = SA.shape[1]; K0 = SA.shape[0]
show('classic questions', nq, 0)
dd = SA - SB                                          # per-run differences, 3 x 514
dbar = dd.mean(axis=0)
Delta2 = dbar.mean()
show('classic Delta (points)', 100 * Delta2, 2)
show('acc 003 trial mean', SA.mean(), 4); show('acc 002 trial mean', SB.mean(), 4)
w = dd.var(axis=0, ddof=1)                            # within-question variance of the difference
v_hat = w.mean()
between = dbar.var(ddof=1)
omega2 = between - v_hat / K0
show('v hat', v_hat, 4); show('between var of 3-run means', between, 4); show('omega2 hat', omega2, 4)
show('share of one-run variance from the order', v_hat / (omega2 + v_hat), 2)
vA = SA.var(axis=0, ddof=1).mean(); vB = SB.var(axis=0, ddof=1).mean()
show('vA', vA, 4); show('vB', vB, 4)
show('cov term', (vA + vB - v_hat) / 2, 4)
for K in (1, 3, 10):
    show(f'MDE 514 K={K} (points)', 100 * (Z + ZB) * math.sqrt((omega2 + v_hat / K) / nq), 1)
show('MDE 514 K=inf (points)', 100 * (Z + ZB) * math.sqrt(omega2 / nq), 1)
# optimal K for costs: cost per new question c_q, per answer c_a
for ratio in (1, 10, 100):
    Kstar = math.sqrt(ratio * v_hat / omega2)
    show(f'K* c_q/c_a={ratio}', Kstar, 2)
OUT['classic'] = dict(omega2=omega2, v=v_hat, n=nq)

print('== the crossed design: one order per subject and run, shared by all its questions ==')
# Model: d_ik = delta_i + gamma_{g(i)k} + e_ik, gamma the run effect of subject g's order in run k
# (variance tau_r2), e the remaining answer noise (variance v_e). Per subject g with n_g questions:
#   A_g = sample variance (over the K runs) of the subject's run means, E = tau_r2 + v_e / n_g
#   W_g = mean within-question variance (over runs),                 E = tau_r2 + v_e
csub = np.array([q[0] for q in c.qid])
subs = sorted(set(csub))
tr_g, ve_g, ratio_g, wg = [], [], [], []
for sname in subs:
    x = dd[:, csub == sname]
    ng = x.shape[1]
    Wg = x.var(axis=0, ddof=1).mean()
    Ag = x.mean(axis=1).var(ddof=1)
    ratio_g.append(Ag / (Wg / ng))
    tr_g.append((ng * Ag - Wg) / (ng - 1))
    ve_g.append((Wg - Ag) * ng / (ng - 1))
    wg.append(Fraction(ng, nq))
for sname, rt in zip(subs, ratio_g):
    show(f'run-effect ratio {sname}', rt, 1)
show('ratio min', min(ratio_g), 1); show('ratio max', max(ratio_g), 1)
tau_r2 = float(np.mean(tr_g)); v_e = float(np.mean(ve_g))
sw = float(sum(x * x for x in wg))
show('tau_r2 hat', tau_r2, 5); show('v_e hat', v_e, 4); show('sum w^2', sw, 3)
show('tau_r2 min subject', min(tr_g), 5); show('tau_r2 max subject', max(tr_g), 5)
# omega2 under the crossed model: E[S_b^2] = omega2 + v_e/K + (tau_r2/K) n (1 - sum w^2)/(n - 1)
omega2_x = between - v_e / K0 - (tau_r2 / K0) * nq * (1 - sw) / (nq - 1)
show('omega2 crossed', omega2_x, 4)
show('gap nested vs crossed omega2', abs(omega2 - omega2_x), 6)
show('derived bias of nested omega2', (tau_r2 / K0) * (nq * sw - 1) / (nq - 1), 6)
# subject clustering of the question means for the Classic pair: variance of subject means of dbar_i,
# less its within-subject sampling noise (plug-in variance within subject / n_g, averaged)
sm = np.array([dbar[csub == s_].mean() for s_ in subs])
sn = np.array([dbar[csub == s_].var() / (csub == s_).sum() for s_ in subs])
tau_d2 = float(sm.var() - sn.mean())
assert tau_d2 < 0
show('tau_delta2 corrected', tau_d2, 4)


def var_crossed(K, n=nq, sw_=sw):
    return (omega2_x + v_e / K) / n + tau_r2 * sw_ / K


for K in (1, 3, 10):
    show(f'MDE crossed K={K} (points)', 100 * (Z + ZB) * math.sqrt(var_crossed(K)), 1)
show('MDE crossed unlimited (points)', 100 * (Z + ZB) * math.sqrt(omega2_x / nq), 1)
for n_ in (514, 5140, 51400):
    share = tau_r2 * sw / var_crossed(1, n=n_)
    show(f'run share K=1 n={n_}', share, 2)
se_cut = 1 - math.sqrt(var_crossed(1, n=51400) / var_crossed(1, n=5140))
show('SE cut 5140 to 51400 percent', 100 * se_cut, 0)
OUT['crossed'] = dict(tau_r2=tau_r2, v_e=v_e, sum_w2=sw, ratios=ratio_g)

print('== planning from a pilot ==')
BASE_P = 33_000_000
DELTA0 = 0.02
for m in (100, 300, 1000):
    realized = []
    for s in range(30):
        rng = np.random.default_rng(BASE_P + s)
        x = D[rng.integers(0, N, m)]
        vh = x.var(ddof=1)
        n_plan = math.ceil(n_for(vh, DELTA0))
        realized.append(power_z(DELTA0 * math.sqrt(n_plan) / sd_d))
    mm, lo, hi = med_iqr(realized)
    show(f'pilot {m} realized power median', mm, 2); show(f'pilot {m} q1', lo, 2); show(f'pilot {m} q3', hi, 2)
    show(f'pilot {m} min', min(realized), 2)
show('n for 2 points, true var', math.ceil(n_for(float(var_d), DELTA0)), 0)
show('power if variance underestimated by 20%', Phi((Z + ZB) * math.sqrt(0.8) - Z), 2)
show('power if variance overestimated by 20%', Phi((Z + ZB) * math.sqrt(1.2) - Z), 2)
show('1/(1-r)', 1 / (1 - rAB), 2)

print('== worked problems ==')
# P1: 164 questions
show('P1 MDE 164 (points)', 100 * mde(164), 1, section='Worked problems')
show('P1 power for 1.04 at 164', power_z(float(Delta) * math.sqrt(164) / sd_d), 3, section='Worked problems')
# P2: five comparisons with Bonferroni
zb5 = stats.norm.ppf(1 - 0.05 / 10)
show('P2 z bonferroni', zb5, 3, section='Worked problems')
show('P2 inflation', ((zb5 + ZB) / (Z + ZB)) ** 2, 2, section='Worked problems')
show('P2 n', math.ceil(n_for(float(var_d), DELTA0, z=zb5)), 0, section='Worked problems')
show('P2 n one comparison', math.ceil(n_for(float(var_d), DELTA0)), 0, section='Worked problems')
# P3: cost-optimal K with c_q/c_a = 20 on the Classic pair, target MDE 5 points
ratio = 20
Kst = math.sqrt(ratio * v_hat / omega2)
show('P3 K*', Kst, 2, section='Worked problems')
best = None
for K in (1, 2, 3, 4, 5, 6):
    n_needed = math.ceil(n_for(omega2 + v_hat / K, 0.05))
    cost = n_needed * (ratio + K)
    show(f'P3 n K={K}', n_needed, 0, section='Worked problems')
    show(f'P3 cost K={K}', cost, 0, section='Worked problems')
    if best is None or cost < best[1]:
        best = (K, cost)
assert best[0] in (math.floor(Kst), math.ceil(Kst)), best
show('P3 best K', best[0], 0, section='Worked problems')
# the same problem under the crossed model, with five subjects of equal weight in the new questions
T5 = (0.05 / (Z + ZB)) ** 2
bestx = None
for K in range(1, 13):
    avail = T5 - tau_r2 * 0.2 / K
    n_needed = math.ceil((omega2_x + v_e / K) / avail)
    cost = n_needed * (ratio + K)
    if bestx is None or cost < bestx[1]:
        bestx = (K, cost, n_needed)
show('P3 crossed best K', bestx[0], 0, section='Worked problems')
show('P3 crossed n', bestx[2], 0, section='Worked problems')
show('P3 crossed cost', bestx[1], 0, section='Worked problems')
show('P3 run-term floor share K=1', tau_r2 * 0.2 / T5, 2, section='Worked problems')
# P4: clusters: 50 per topic; how many topics for 80% power at 2 points
mper = 50
deff = 1 + (mper - 1) * rho
n_srs = n_for(float(tau2 + sw2), DELTA0)
show('P4 n srs (mixture var)', math.ceil(n_srs), 0, section='Worked problems')
show('P4 var mixture', tau2 + sw2, 4, section='Worked problems')
show('P4 topics', math.ceil(n_srs * deff / mper), 0, section='Worked problems')
show('P4 n srs unrounded', n_srs, 1, section='Worked problems')
show('P4 deff 4dp', deff, 4, section='Worked problems')
show('P4 n x deff', n_srs * deff, 1, section='Worked problems')
show('P4 topics unrounded', n_srs * deff / mper, 3, section='Worked problems')
show('P4 (z+zb)^2 4dp', (Z + ZB) ** 2, 4, section='Worked problems')
show('P4 var 5dp', tau2 + sw2, 5, section='Worked problems')
n_srs_c = n_for(float(tau2_c + sw2), DELTA0)
show('P4 topics noise-corrected', math.ceil(n_srs_c * (1 + 49 * rho_c) / mper), 0, section='Worked problems')
# P1 addition: power against 3 points at 164 questions
p3pt = power_z(0.03 * math.sqrt(164) / sd_d)
show('P1 power 3 points', p3pt, 2, section='Worked problems')
assert 0.75 <= 1 - p3pt <= 0.85     # "about four times in five"
show('P4 questions', math.ceil(n_srs * deff / mper) * mper, 0, section='Worked problems')
show('P1 z+zb', Z + ZB, 4, section='Worked problems')
show('P1 sqrt(V/164)', math.sqrt(float(var_d) / 164), 5, section='Worked problems')
show('P1 lambda', float(Delta) * math.sqrt(164) / sd_d, 2, section='Worked problems')
text('P3 percent', '29%', section='Worked problems')
assert round(100 * (10500 / best[1] - 1)) == 29
show('v/omega2', v_hat / omega2, 2)
k1 = 100 * (Z + ZB) * math.sqrt((omega2 + v_hat) / nq); k3 = 100 * (Z + ZB) * math.sqrt((omega2 + v_hat / 3) / nq)
kinf = 100 * (Z + ZB) * math.sqrt(omega2 / nq)
show('gain 1->3', k1 - k3, 1); show('gain 3->inf', k3 - kinf, 1)
show('winner margin', ex1000 * float(Delta) * 100, 1)
show('pilot discordant expected', 100 * disc, 1)

(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'power-analysis-for-evaluations.json').write_text(json.dumps(OUT, indent=0, default=float))
page.done()
