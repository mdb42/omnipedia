"""Numbers for the library article choosing-priors (Choosing a Prior).

Needs ir_datasets and NLTK for Cranfield (the repository environment, .venv, or any Python with the
same packages; NumPy and SciPy). Cranfield is loaded and analyzed exactly as in
tools/experiments/cranfield/cranexp.py (title and abstract, lowercased, split on non-alphanumerics,
31 stop words, Porter stemmer), which the article language-models-for-retrieval also uses.

1. Flat priors on two scales; improper priors; zero events: posteriors for 0 and 10 of 40 under
   the uniform, Jeffreys, Haldane and logit-Cauchy priors (grid integration). The counts are those of
   the running NHANES sample, asserted by ledata.hypertension_sample() in conjugate-priors.py.
2. Jeffreys priors: the normal location-scale case, exact coverage of the joint-Jeffreys interval;
   the Poisson case on the horse-kick data; the multinomial (Dirichlet(1/2)) case on the China class.
3. Cranfield: what uniform Dirichlet priors predict for unseen terms; the Dirichlet smoothing
   parameter mu chosen by (a) the marginal likelihood of all abstracts, (b) leave-one-out predictive
   log-likelihood, (c) held-out halves, 30 seeds (numpy default_rng(seed), seeds 1..30); per-token
   leave-one-out log-likelihood for add-one, add-half, the best symmetric constant and Dirichlet
   smoothing; mean average precision of Dirichlet-smoothed query likelihood at several mu (the
   ranking of language-models-for-retrieval: documents sharing a query term, top 1,000).
Writes data/choosing-priors.json for tools/figures/choosing-priors.py. Every shown number is
asserted against the page (pagecheck.Page). Runs in about two minutes.

Run: .venv/Scripts/python.exe tools/experiments/statistics/choosing-priors.py
"""
import collections
import json
import math
import sys
from fractions import Fraction as F
from pathlib import Path

import numpy as np
from scipy import integrate, optimize, special, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'cranfield'))
from pagecheck import Page  # noqa: E402

page = Page('choosing-priors')
show, text = page.show, page.text

# ---- 1. flat and improper priors; zero events ---------------------------------------------------------
print('== 1. flat, improper, zero events')
sec = 'A flat prior is flat on one scale only'
# uniform on p, as a density on the log odds: e^phi / (1 + e^phi)^2 (the logistic density)
for ph in (-3.0, 0.0, 2.0):
    p = 1 / (1 + math.exp(-ph))
    assert abs(p * (1 - p) - math.exp(ph) / (1 + math.exp(ph)) ** 2) < 1e-15
show('P(|phi|<2) under uniform p', 2 / (1 + math.exp(-2)) - 1, 4, section=sec)
show('uniform-p prob of |phi| <= 2 as p range lo', 1 / (1 + math.exp(2)), 4, section=sec)
show('uniform-p prob of |phi| <= 2 as p range hi', 1 / (1 + math.exp(-2)), 4, section=sec)


def grid_posterior(logprior, x, n, lo=-40.0, hi=40.0, m=800001):
    """Posterior mean, median and 97.5% point of p when the prior is given as a log density on the
    log odds phi, by adaptive quadrature over the whole real line (a heavy-tailed prior on phi keeps
    posterior mass at very negative phi when x = 0, so a finite grid would truncate it)."""
    def dens(ph):
        ll = -x * math.log1p(math.exp(-ph)) if ph > -700 else x * ph
        ll += -(n - x) * (math.log1p(math.exp(ph)) if ph < 700 else ph)
        return math.exp(ll + float(logprior(ph)))

    cuts = [-math.inf, -1e4, -50.0, 0.0, 50.0, math.inf]

    def integral(f, upto=math.inf):
        tot = []
        for a_, b_ in zip(cuts[:-1], cuts[1:]):
            if a_ >= upto:
                break
            tot.append(integrate.quad(f, a_, min(b_, upto), limit=400, epsabs=0, epsrel=1e-11)[0])
        return math.fsum(tot)

    Z = integral(dens)
    mean = integral(lambda ph: dens(ph) / (1 + math.exp(-ph)) if ph > -700 else 0.0) / Z

    def quantile(q):
        t = optimize.brentq(lambda t: integral(dens, t) / Z - q, -1e8, 60, xtol=1e-12, rtol=1e-13)
        return 1 / (1 + math.exp(-t))
    return mean, quantile(0.5), quantile(0.975)


def sig2(v):
    """v with two significant figures, as the page writes small numbers: '0.00031' or '3.3 \\times 10^{-6}'."""
    e = math.floor(math.log10(abs(v)))
    if e >= -4:
        return f'{v:.{1 - e}f}'
    m = round(v / 10 ** e, 1)
    return f'{m} \\times 10^{{{e}}}'


def cauchy_logit(scale):
    return lambda phi: stats.cauchy.logpdf(phi, 0, scale)


sec = 'Weakly informative priors'
res = {}
for x in (0, 10):
    for name, a in (('uniform', 1.0), ('jeffreys', 0.5)):
        res[(x, name)] = (F(x) + F(a)) / (F(40) + 2 * F(a)), stats.beta.median(x + a, 40 - x + a), \
            stats.beta.ppf(0.975, x + a, 40 - x + a)
    for name, sc in (('cauchy2.5', 2.5), ('cauchy10', 10.0)):
        res[(x, name)] = grid_posterior(cauchy_logit(sc), x, 40)
    # check the grid method against the exact beta posterior (Jeffreys prior on the logit scale)
    g = grid_posterior(lambda ph: 0.5 * ph - np.log1p(np.exp(ph)), x, 40)
    assert abs(g[0] - float(res[(x, 'jeffreys')][0])) < 1e-6 and abs(g[2] - res[(x, 'jeffreys')][2]) < 1e-6
# independent check of the zero-event Cauchy posteriors with mpmath at 30 digits
import mpmath as mp  # noqa: E402
mp.mp.dps = 30
for sc in (2.5, 10.0):
    d = lambda t: sc / (mp.pi * (sc ** 2 + t ** 2)) * (1 + mp.e ** t) ** (-40)  # noqa: E731
    pts = [-mp.inf, -1e6, -1e3, -50, 0, 50, mp.inf]
    m_ = mp.quad(lambda t: d(t) / (1 + mp.e ** (-t)), pts) / mp.quad(d, pts)
    assert abs(float(m_) - res[(0, f'cauchy{sc:g}')][0]) < 1e-7, (sc, m_)
for (x, name), (mn, med, up) in res.items():
    print(f'  x = {x}, {name}: mean {float(mn):.4f}, median {med:.4f}, 97.5% point {up:.4f}')
    row = {'uniform': 'Uniform', 'jeffreys': 'Jeffreys', 'cauchy2.5': 'scale 2.5 |', 'cauchy10': 'scale 10 |'}[name]
    show(f'{x} {name} mean', mn, 4, section=sec, near=(row if row.startswith('scale') else '| ' + row))
    if med >= 0.001:
        show(f'{x} {name} median', med, 4, section=sec, near=(row if row.startswith('scale') else '| ' + row))
    else:
        text(f'{x} {name} median', sig2(med), section=sec, near=(row if row.startswith('scale') else '| ' + row))
    show(f'{x} {name} upper', up, 4, section=sec, near=(row if row.startswith('scale') else '| ' + row))
# BDA3's rare-disease example: 0 of 100 under U(0, 1)
show('BDA rare', F(1, 102), 4, section=sec, near='0 of 100')
# Jeffreys on the logit scale = e^{phi/2}/(1 + e^phi), the half-success half-failure likelihood
for ph in (-4.0, -1.0, 0.5, 3.0):
    p = 1 / (1 + math.exp(-ph))
    jp = p ** -0.5 * (1 - p) ** -0.5 * p * (1 - p)
    assert abs(jp - math.exp(ph / 2) / (1 + math.exp(ph))) < 1e-14

# Haldane: improper posterior at x = 0 (integral diverges), proper for 0 < x < n
sec = 'Improper priors'
r = integrate.quad(lambda p: p ** -1 * (1 - p) ** 39, 1e-12, 0.5)[0]
r2 = integrate.quad(lambda p: p ** -1 * (1 - p) ** 39, 1e-6, 0.5)[0]
assert r > r2 + 13          # grows like ln(1/eps)
show('haldane 1 of 40 mean', F(1, 40), 3, section=sec, near='Beta}(1, 39)')

# ---- 2. Jeffreys priors -------------------------------------------------------------------------------
print('== 2. Jeffreys')
sec = 'Jeffreys priors for the standard families'
# normal (mu, sigma): coverage of the joint-Jeffreys credible interval
for n in (2, 10, 30):
    c = stats.t.ppf(0.975, n) * math.sqrt((n - 1) / n)
    cov = 2 * stats.t.cdf(c, n - 1) - 1
    print(f'  n = {n}: joint-Jeffreys interval coverage {cov:.4f}')
    show(f'joint Jeffreys cov {n}', cov, 4, section=sec)
sl = [1.2, 2.4, 1.3, 1.3, 0.0, 1.0, 1.8, 0.8, 4.6, 1.4]   # statdata.sleep_differences()
xb, s = np.mean(sl), np.std(sl, ddof=1)
half = stats.t.ppf(0.975, 10) * s * math.sqrt(9 / 10) / math.sqrt(10)
show('jj lo', xb - half, 3, section=sec)
show('jj hi', xb + half, 3, section=sec)
show('t10 quantile', stats.t.ppf(0.975, 10), 4, section=sec)
# Poisson Jeffreys on the horse kicks (122 deaths, 200 corps-years)
hl, hh = stats.gamma.ppf([0.025, 0.975], 122.5, scale=1 / 200)   # shown in Worked problems
# multinomial: determinant of the information matrix = 1 / prod theta
th = np.array([0.5, 0.2, 0.1, 0.15, 0.05])
K = len(th)
I = np.diag(1 / th[:-1]) + 1 / th[-1]
assert abs(np.linalg.det(I) - 1 / np.prod(th)) / (1 / np.prod(th)) < 1e-12

# ---- 3. smoothing as a prior; Cranfield ---------------------------------------------------------------
print('== 3. Cranfield')
import cranexp as C  # noqa: E402

docs = C.docs
counts = [collections.Counter(docs[d]) for d in sorted(docs, key=int)]
T = sum(C.dlen.values())
V = len(C.postings)
cf = collections.Counter()
for c in counts:
    cf.update(c)
pc = {t: cf[t] / T for t in cf}
lens = np.array([sum(c.values()) for c in counts])
distinct = np.array([len(c) for c in counts])
assert (C.N, T, V) == (1400, 156309, 4803)
sec = 'Smoothing is a choice of prior'
text('V', '4,803', section=sec)
text('T', '156,309', section=sec)
show('avg len', F(T, 1400), 1, section=sec, near='average Cranfield abstract')
show('avg distinct', distinct.mean(), 1, section=sec, near='distinct terms')
unseen1 = np.mean([(V - len(c)) / (sum(c.values()) + V) for c in counts])
unseen5 = np.mean([(V - len(c)) * 0.5 / (sum(c.values()) + V * 0.5) for c in counts])
show('add-one unseen', 100 * unseen1, 1, section=sec, near='add-one smoothing gives')
show('add-half unseen', 100 * unseen5, 1, section=sec, near='add-half')
once = sum(sum(1 for k in c.values() if k == 1) for c in counts)
show('first occurrences', 100 * F(once, T), 1, section=sec, near='only occurrence')
# Jelinek-Mercer as Dirichlet with mu_d = L_d (1 - lam)/lam
for lam in (0.2, 0.5):
    for L in (50, 112, 300):
        mu_d = L * (1 - lam) / lam
        assert abs(L / (L + mu_d) - lam) < 1e-12
show('JM 0.2 avg mu', F(T, 1400) * 4, 1, section='Worked problems')


def evidence(mu):
    s_ = 0.0
    for c in counts:
        L = sum(c.values())
        s_ += special.gammaln(mu) - special.gammaln(mu + L)
        for t, k in c.items():
            a = mu * pc[t]
            s_ += special.gammaln(k + a) - special.gammaln(a)
    return s_


def loo(mu):
    s_ = 0.0
    for c in counts:
        L = sum(c.values())
        for t, k in c.items():
            s_ += k * math.log((k - 1 + mu * pc[t]) / (L - 1 + mu))
    return s_


def loo_sym(alpha):
    s_ = 0.0
    for c in counts:
        L = sum(c.values())
        for t, k in c.items():
            s_ += k * math.log((k - 1 + alpha) / (L - 1 + V * alpha))
    return s_


# the evidence formula against a direct sequential (Polya) product for one abstract
c0 = counts[0]
seq = [t for t, k in c0.items() for _ in range(k)]
mu_ = 150.0
acc, seen, Lsofar = 0.0, collections.Counter(), 0
for t in seq:
    acc += math.log((seen[t] + mu_ * pc[t]) / (Lsofar + mu_))
    seen[t] += 1
    Lsofar += 1
one = special.gammaln(mu_) - special.gammaln(mu_ + len(seq)) + sum(
    special.gammaln(k + mu_ * pc[t]) - special.gammaln(mu_ * pc[t]) for t, k in c0.items())
assert abs(acc - one) < 1e-8

sec = 'Choosing the strength of the prior on Cranfield'
r_ev = optimize.minimize_scalar(lambda m: -evidence(math.exp(m)), bounds=(1, 9), method='bounded',
                                options={'xatol': 1e-9})
mu_ev = math.exp(r_ev.x)
r_lo = optimize.minimize_scalar(lambda m: -loo(math.exp(m)), bounds=(1, 9), method='bounded',
                                options={'xatol': 1e-9})
mu_lo = math.exp(r_lo.x)
show('mu evidence', mu_ev, 1, section=sec)
show('mu loo', mu_lo, 1, section=sec)
show('weight at mu_ev', F(T, 1400) / (F(T, 1400) + F(str(round(mu_ev, 6)))), 2, section=sec,
     near='document weight')
# held-out halves, 30 seeds


def heldout(train, test, mu):
    s_ = 0.0
    for tr, te in zip(train, test):
        L = sum(tr.values())
        for t, k in te.items():
            s_ += k * math.log((tr.get(t, 0) + mu * pc[t]) / (L + mu))
    return s_


best_half = []
for seed in range(1, 31):
    g = np.random.default_rng(seed)
    train, test = [], []
    for c in counts:
        toks = np.array([t for t, k in c.items() for _ in range(k)], dtype=object)
        toks = toks[g.permutation(len(toks))]
        h_ = len(toks) // 2
        train.append(collections.Counter(toks[:h_]))
        test.append(collections.Counter(toks[h_:]))
    rr = optimize.minimize_scalar(lambda m: -heldout(train, test, math.exp(m)), bounds=(1, 9),
                                  method='bounded', options={'xatol': 1e-6})
    best_half.append(math.exp(rr.x))
q1, med, q3 = np.percentile(best_half, [25, 50, 75])
print(f'  held-out halves: best mu median {med:.1f} (IQR {q1:.1f} to {q3:.1f})')
show('half median', med, 1, section=sec, near='median of')
show('half q1', q1, 1, section=sec, near='interquartile range')
show('half q3', q3, 1, section=sec, near='interquartile range')
show('half len', F(T, 2800), 1, section=sec, near='half-abstracts')

# per-token leave-one-out log-likelihood and perplexity
rows = {}
rows['add-one'] = loo_sym(1.0) / T
rows['add-half'] = loo_sym(0.5) / T
rs = optimize.minimize_scalar(lambda m: -loo_sym(math.exp(m)), bounds=(-12, 2), method='bounded',
                              options={'xatol': 1e-9})
alpha_best = math.exp(rs.x)
rows['best symmetric'] = loo_sym(alpha_best) / T
for mu in (mu_lo, 300.0, 2000.0):
    rows[f'mu {mu:.0f}'] = loo(mu) / T
show('alpha best', alpha_best, 3, section=sec)
for k_, v in rows.items():
    print(f'  {k_}: {v:.4f} nats per token, perplexity {math.exp(-v):.0f}')
    show(k_ + ' ll', v, 3, section=sec)
    show(k_ + ' ppl', math.exp(-v), 0, section=sec)

# mean average precision of Dirichlet-smoothed query likelihood (as lm_example.py)
qids = sorted(C.queries, key=int)


def ql_dirichlet(q, mu):
    qtf = collections.Counter(t for t in q if t in C.postings)
    nq = sum(qtf.values())
    sc = collections.defaultdict(float)
    for t, c in qtf.items():
        for d, tf in C.postings[t].items():
            sc[d] += c * math.log(1 + tf / (mu * pc[t]))
    for d in sc:
        sc[d] += nq * math.log(mu / (C.dlen[d] + mu))
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]


maps = {}
for mu in (mu_ev, mu_lo, 200.0, 300.0, 2000.0):
    aps = [C.ap(ql_dirichlet(C.queries[q], mu)[:1000], C.qrels[q]) for q in qids]
    maps[mu] = math.fsum(aps) / len(aps)
    print(f'  MAP at mu = {mu:.1f}: {maps[mu]:.4f}')
assert round(maps[300.0], 3) == 0.284 and round(maps[2000.0], 3) == 0.266   # as language-models-for-retrieval
show('map ev', maps[mu_ev], 3, section=sec, near='mean average precision')
show('map loo', maps[mu_lo], 3, section=sec)
grid = np.exp(np.linspace(math.log(10), math.log(5000), 60))
curve = {'mu': grid.tolist(), 'loo': [loo(m) / T for m in grid], 'evidence': [evidence(m) / T for m in grid],
         'mu_ev': mu_ev, 'mu_loo': mu_lo, 'map': {f'{k:.1f}': v for k, v in maps.items()}}
(HERE / 'data').mkdir(exist_ok=True)
json.dump(curve, open(HERE / 'data' / 'choosing-priors.json', 'w'), indent=0)

sec = 'Choosing the strength of the prior on Cranfield'
text('pseudo add-half', '2,401.5', section=sec)
show('pseudo best symmetric', V * alpha_best, 0, section=sec, near='Best symmetric')
show('map gap 300', maps[300.0] - maps[mu_ev], 3, section=sec, near='a small difference of')
show('map gap 2000', maps[300.0] - maps[2000.0], 3, section=sec, near='costs')
show('map 200', maps[200.0], 3, section=sec, near='0.284 at')
show('map 2000', maps[2000.0], 3, section=sec, near='0.266 at')
for k_, v_ in ((mu_ev, 'ev'), (300.0, '300'), (2000.0, '2000')):
    show(f'map4 {v_}', maps[k_], 4, section=sec, near='mean average precision is')
sec = 'Weakly informative priors'
show('spread at x=10', float(res[(10, 'uniform')][0]) - res[(10, 'cauchy10')][0], 3, section=sec,
     near='a spread of')
assert float(res[(0, 'uniform')][0]) / res[(0, 'cauchy10')][0] > 10

# ---- worked problems ---------------------------------------------------------------------------------
sec = 'Worked problems'
show('P3 avg mu_d', 4 * F(T, 1400), 1, section=sec)
text('P3 300', '1,200', section=sec)
show('P3 weight 300', 300 / (300 + mu_ev), 2, section=sec, near='300-token abstract weight')
show('P3 agree length', mu_ev * 0.25, 1, section=sec, near='agree only for')
show('P3 mu shown', mu_ev, 2, section=sec, near='agree only for')
show('P3 exact avg len', F(T, 1400), 3, section=sec)
show('P3 avg len 2dp', F(T, 1400), 2, section=sec, near='4 \\times')
show('P5 mean', F(1, 40), 3, section=sec, near='Beta}(1, 39)')
show('P1 gamma(1,1) mean', F(123, 201), 4, section=sec)
gl, gh = stats.gamma.ppf([0.025, 0.975], 123, scale=1 / 201)
show('P1 gamma lo', gl, 4, section=sec)
show('P1 gamma hi', gh, 4, section=sec)
show('P1 horse mean', F(1225, 2000), 4, section=sec)
show('P1 horse lo', hl, 4, section=sec)
show('P1 horse hi', hh, 4, section=sec)
assert abs(integrate.quad(lambda p: p ** -0.5 * (1 - p) ** -0.5, 0, 1)[0] - math.pi) < 1e-8
# Problem: add-half on the China class (Dirichlet(1/2) posterior means)
china = [5, 1, 1, 1, 0, 0]
show('china add-half chinese', F(11, 2) / 11, 4, section=sec)
show('china add-half tokyo', F(1, 2) / 11, 4, section=sec)
show('china add-one chinese', F(6, 14), 4, section=sec)
page.done()
