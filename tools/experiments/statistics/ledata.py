"""Data, likelihood functions and the page checker shared by the Likelihood and Estimation scripts
(likelihood-function.py, maximum-likelihood-estimation.py, sufficient-statistics.py).

Needs the system Python (pandas for the NHANES and NCHS loaders, SciPy for the gamma functions).

Data (all from loaders that already exist; nothing new is downloaded)
- hypertension_sample(): the worked sample of the course page confidence-intervals-for-a-proportion:
  40 adults aged 18 to 39 drawn without replacement (numpy default_rng(3)) from the 1,696 such adults
  of NHANES 2017-2018 (applied-statistics/proportions.nhanes_bp_status), 389 of whom have
  hypertension. Returns (the 0/1 sequence in the order drawn, N, number with hypertension).
- iowa_weekly(): Iowa's weekly deaths, 2014 to 2019 (313 weeks), from cancer and from all causes
  (applied-statistics/distdata.weekly_deaths, NCHS dataset 3yf8-kanr).
- horse_kicks(): Bortkiewicz's 200 corps-years (109, 65, 22, 3, 1 with 0 to 4 deaths), as on the
  course page poisson-distribution.
- sleep(): Student's ten differences in hours of sleep (statdata.sleep_differences).
- cranfield_counts(term): occurrences of a stemmed term in each of the 1,400 Cranfield abstracts, from
  the committed file cranfield/data/twopois_eliteness.json (written by cranfield/twopois_eliteness.py),
  with the 2-Poisson fit stored there.
- CHINA: the eight training tokens of class China in the textbook example used by naive-bayes
  (reuters/data/china_japan.json).

Checker
    page = Page('likelihood-function')
    s = page.show(value, 4)          # formats, prints nothing, records that the page must contain s
    page.done()                      # asserts every recorded string is on the page
Matching follows pagecheck.py: whole tokens only, a missing page is an error, half-up rounding
(Fractions exactly, a float as the decimal of its shortest repr), near= / section= anchors, and every value of
three characters or fewer must be anchored.
"""
import json
import math
import os
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import special as sp

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(EXP / 'applied-statistics'))
import statdata as sd  # noqa: E402

CHINA = {'Chinese': 5, 'Beijing': 1, 'Shanghai': 1, 'Macao': 1, 'Tokyo': 0, 'Japan': 0}


def hypertension_sample():
    import proportions as pr
    b = pr.nhanes_bp_status()
    young = b[(b.age >= 18) & (b.age <= 39)].htn.to_numpy()
    s = np.random.default_rng(3).choice(young, 40, replace=False)
    assert (len(young), int(young.sum()), int(s.sum())) == (1696, 389, 10)
    return [int(v) for v in s], len(young), int(young.sum())


def iowa_weekly():
    import distdata as dd
    w = dd.weekly_deaths()
    io = w[w.state == 'Iowa']
    cancer, allc = io.cancer.to_numpy().astype(int), io.allcause.to_numpy().astype(int)
    assert len(cancer) == len(allc) == 313
    return cancer, allc


def horse_kicks():
    x = np.repeat(np.arange(5), [109, 65, 22, 3, 1])
    assert len(x) == 200 and int(x.sum()) == 122
    return x


def sleep():
    return sd.sleep_differences()


def cranfield_counts(term):
    j = json.loads((EXP / 'cranfield' / 'data' / 'twopois_eliteness.json').read_text())[term]
    x = np.repeat([v for v, _ in j['counts']], [c for _, c in j['counts']])
    assert len(x) == 1400
    return x, (j['pi'], j['l1'], j['l2'])


def china_tokens():
    j = json.loads((EXP / 'reuters' / 'data' / 'china_japan.json').read_text())
    assert j['T']['China'] == CHINA
    return dict(CHINA)


# ---- log-likelihoods (natural logarithms; math.fsum for every total) ------------------------------

def fsum(v):
    return math.fsum(float(t) for t in np.asarray(v, float).ravel())


def binom_loglik(p, n, x, coef=True):
    c = math.log(math.comb(n, x)) if coef else 0.0
    return c + x * math.log(p) + (n - x) * math.log(1 - p)


def poisson_loglik(lam, x):
    x = np.asarray(x)
    return fsum(x * math.log(lam) - lam - sp.gammaln(x + 1))


def normal_loglik(mu, var, x):
    x = np.asarray(x, float)
    return -len(x) / 2 * math.log(2 * math.pi * var) - fsum((x - mu) ** 2) / (2 * var)


def negbin_loglik(mu, k, x):
    """Negative binomial with mean mu and shape k: P(X = x) = Gamma(x+k)/(x! Gamma(k)) (k/(k+mu))^k (mu/(k+mu))^x,
    the pmf of overdispersion-in-count-data with theta = mu/k."""
    x = np.asarray(x)
    return fsum(sp.gammaln(x + k) - sp.gammaln(k) - sp.gammaln(x + 1)
                + k * math.log(k / (k + mu)) + x * math.log(mu / (k + mu)))


def negbin_profile_score(k, x):
    """Derivative in k of the negative binomial log-likelihood with mu fixed at the sample mean."""
    x = np.asarray(x)
    m = fsum(x) / len(x)
    return fsum(sp.digamma(x + k) - sp.digamma(k)) + len(x) * math.log(k / (k + m))


def negbin_profile_curv(k, x):
    """Second derivative in k of the same profile log-likelihood."""
    x = np.asarray(x)
    m = fsum(x) / len(x)
    return fsum(sp.polygamma(1, x + k) - sp.polygamma(1, k)) + len(x) * (1 / k - 1 / (k + m))


# ---- rounding and the page check ----------------------------------------------------------------

def half_up(value, places):
    """An exact Fraction rounded half-up (away from zero for negatives) to places decimals, as a string."""
    assert isinstance(value, Fr)
    sign = '-' if value < 0 else ''
    k = math.floor(abs(value) * 10 ** places + Fr(1, 2))
    whole, part = divmod(k, 10 ** places)
    if k == 0:
        sign = ''
    return f'{sign}{whole:,}.{part:0{places}d}' if places else f'{sign}{whole:,}'


def fmt(value, places):
    """pagecheck.fmt with an ASCII minus: half up from the exact value (a Fraction exactly, a float as the
    decimal of its shortest repr); a value that rounds to zero has no sign."""
    import pagecheck
    return pagecheck.plain(value, places)


def sci(value, digits=3):
    """value as a x 10^b in the page's TeX form, e.g. 1.70 \\times 10^{-10}."""
    m, e = f'{float(value):.{digits - 1}e}'.split('e')
    return f'{m} \\times 10^{{{int(e)}}}'


class Page:
    """The unit's page checker, with the matching rules of pagecheck.py (same folder): a value must stand
    on the page as a whole token (not inside a longer number), a missing article is an error, values are
    rounded half up from their exact value (Fractions exactly, a float as its shortest repr), and a value may be tied to a
    phrase (near=, within `window` characters) or to a section (section=). A value of three characters or
    fewer MUST be anchored with near= or section=: it would otherwise be found somewhere on any long page.

        P = Page('likelihood-function')
        s = P.show(value, 4)                       # formats; the page must contain the string
        s = P.show(18, 0, near='650 or more')      # a short value, tied to a phrase
        P.done()                                   # AssertionError unless every value was found
    """

    def __init__(self, slug):
        import pagecheck
        self._pc = pagecheck
        self.slug = slug
        self.page = pagecheck.Page(slug)           # FileNotFoundError if the article is missing
        self.text = self.page.body
        self.count = 0
        self.missing = []

    def show(self, value, places=4, label='', near=None, section=None, window=120):
        s = value if isinstance(value, str) else self._pc.fmt(value, places)
        self.count += 1
        if len(s) <= 3 and near is None and section is None:
            why = 'a value of three characters or fewer must be anchored with near= or section='
        else:
            why = self.page.found(s, near, section, window)
        if why:
            self.missing.append((s, label, why))
        s = s.replace(self._pc.MINUS, '-')         # scripts print and compare with the ASCII minus
        if label:
            print(f'  {label}: {s}')
        return s

    def done(self):
        assert not self.missing, f'values computed here but not shown on the page as required: {self.missing}'
        print(f'[{self.slug}] all {self.count} checked values appear on the page')


def median_iqr(values):
    """Median, first and third quartile (numpy's linear interpolation) of a list of floats."""
    v = np.sort(np.asarray(values, float))
    return tuple(float(np.percentile(v, q)) for q in (50, 25, 75))


def exact_median_iqr(counts, denom):
    """The same for shares counts/denom, as exact Fractions (for half-way rounding)."""
    c = sorted(int(v) for v in counts)

    def quantile(q):
        pos = Fr(len(c) - 1) * q
        lo = math.floor(pos)
        hi = min(lo + 1, len(c) - 1)
        return (c[lo] + (pos - lo) * (c[hi] - c[lo])) / denom
    return quantile(Fr(1, 2)), quantile(Fr(1, 4)), quantile(Fr(3, 4))
