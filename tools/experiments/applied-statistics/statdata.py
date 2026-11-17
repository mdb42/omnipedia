"""Data and distribution functions shared by the Applied Statistics experiment scripts.

Data
- nhanes_sbp(): systolic blood pressure of the adults (age 18 and over) examined in the
  National Health and Nutrition Examination Survey (NHANES) 2017-2018, from the CDC's public
  files DEMO_J.xpt (demographics) and BPX_J.xpt (blood pressure). Each adult's value is the mean
  of their available systolic readings BPXSY1-BPXSY3 (mm Hg); adults with no reading are dropped.
  The files are downloaded once into the system temporary directory and checked by SHA-256,
  and read by read_xpt(), which restores exact zeros.
  The scripts treat these 5,247 adults as a finite population to sample from. That is a
  teaching device: NHANES is a complex survey, and estimates for the US population would need
  its sampling weights, which are ignored here.
- nhanes_adults(): the same 5,247 adults as a table with sex (DEMO_J RIAGENDR: 1 male, 2 female),
  age, the three systolic readings BPXSY1-BPXSY3 (missing readings as NaN) and their mean.
- SLEEP: Student (1908), Illustration I, from Cushny and Peebles (1905): additional hours of
  sleep for ten patients under two drugs (Student's columns 1 and 2) and the differences 2 - 1.

Distributions (no scipy): normal via statistics.NormalDist; Student's t, F and chi-squared CDFs
via the regularized incomplete beta and gamma functions, quantiles by bisection; the
noncentral t CDF (for the power of t tests) by numerical integration over the chi-squared
variable; the studentized range CDF (for Tukey's procedure) by double numerical integration. Checked against scipy 1.17.1 by check_against_scipy.py (run in a venv that has scipy).

Ranks (for the nonparametric articles): midranks, row-wise midranks for simulations, tie group
sizes, and exact null distributions by dynamic programming: the signed-rank sum (each rank
carries a + or - sign with probability 1/2) and the rank sum of a random subset of fixed size,
both for arbitrary midranks (ranks are doubled so that they are integers); Mann and Whitney's
(1947) recurrence for the distribution of U without ties.

Rounding of simulated values: a share of 10,000 replications is a count out of 10,000, so a median
over 30 seeds is a multiple of 0.00005 and a quartile a multiple of 0.000025. Exact half-way values
(0.91745 at four places) therefore occur, and float formatting rounds them up or down by accident
of binary representation. share() returns such a proportion as a Share, a float that also holds
its exact Fraction; median_iqr() and exact_quantile() keep the exact value through medians and
quartiles, exact_mean() through means; and a Share formats ({x:.4f}, {x:.1%}) and rounds
(round(x, 4)) half-up from the exact value. half_up() is the rounding itself.
"""
import hashlib
import json
import math
import re
import tempfile
import urllib.request
from fractions import Fraction
from pathlib import Path
from statistics import NormalDist

import numpy as np

DATA = Path(__file__).resolve().parent / 'data'
N01 = NormalDist()

NHANES = {
    'DEMO_J.xpt': ('https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/DEMO_J.xpt',
                   'c0b46e0345ea19404928656277c8b0d10b0cca348a9b2fe4fc3c67e8b7ee73ec'),
    'BPX_J.xpt': ('https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BPX_J.xpt',
                  'f98f1d9a4c18173e715c749b4294f6f1525140d5ad5751316bb17cc038fb3423'),
}

# Student (1908), p. 20 of the reprint: patient, column 1, column 2, difference (2 - 1)
SLEEP = [
    (1, 0.7, 1.9), (2, -1.6, 0.8), (3, -0.2, 1.1), (4, -1.2, 0.1), (5, -0.1, -0.1),
    (6, 3.4, 4.4), (7, 3.7, 5.5), (8, 0.8, 1.6), (9, 0.0, 4.6), (10, 2.0, 3.4),
]


def sleep_differences():
    return np.array([round(b - a, 1) for _, a, b in SLEEP])


def _fetch(name):
    url, sha = NHANES[name]
    path = Path(tempfile.gettempdir()) / f'nhanes-2017-2018-{name}'
    if not path.exists():
        urllib.request.urlretrieve(url, path)
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != sha:
        raise RuntimeError(f'{name}: SHA-256 {got} does not match {sha}; the CDC file changed')
    return path


def read_xpt(name):
    """Read the NHANES file name (fetched and checked by _fetch) into a DataFrame.

    pandas reads a zero stored in these SAS transport files as about 5.4e-79, not 0.0, so
    numeric values with |x| < 1e-30 are set to exactly 0.0 (no variable in the files used here
    takes such a value otherwise). Comparisons with 0, such as .replace(0, np.nan) on the
    diastolic readings, then work."""
    import pandas as pd
    d = pd.read_sas(_fetch(name), format='xport')
    num = d.select_dtypes('number').columns
    d[num] = d[num].mask(d[num].abs() < 1e-30, 0.0)
    return d


def nhanes_sbp():
    """Return an array of systolic blood pressure (mm Hg), one value per examined adult."""
    demo = read_xpt('DEMO_J.xpt')
    bpx = read_xpt('BPX_J.xpt')
    m = bpx.merge(demo[['SEQN', 'RIDAGEYR']], on='SEQN')
    adults = m[m.RIDAGEYR >= 18]
    sbp = adults[['BPXSY1', 'BPXSY2', 'BPXSY3']].mean(axis=1, skipna=True)
    keep = sbp.notna()
    return sbp[keep].to_numpy(), adults.RIDAGEYR[keep].to_numpy()


def nhanes_adults():
    """Return a DataFrame, one row per examined adult with at least one systolic reading:
    columns sex (1 male, 2 female), age, sbp1, sbp2, sbp3 (NaN where missing) and sbp (their
    mean). The same adults, in the same order, as nhanes_sbp()."""
    import pandas as pd
    demo = read_xpt('DEMO_J.xpt')
    bpx = read_xpt('BPX_J.xpt')
    m = bpx.merge(demo[['SEQN', 'RIDAGEYR', 'RIAGENDR']], on='SEQN')
    adults = m[m.RIDAGEYR >= 18]
    out = pd.DataFrame({'sex': adults.RIAGENDR, 'age': adults.RIDAGEYR, 'sbp1': adults.BPXSY1,
                        'sbp2': adults.BPXSY2, 'sbp3': adults.BPXSY3})
    out['sbp'] = out[['sbp1', 'sbp2', 'sbp3']].mean(axis=1, skipna=True)
    return out[out.sbp.notna()].reset_index(drop=True)


# ---- distributions -------------------------------------------------------------------------

def z(p):
    """Standard normal quantile z_p, so that P(Z <= z_p) = p."""
    return N01.inv_cdf(p)


def _betacf(a, b, x):
    """Continued fraction for the incomplete beta function (modified Lentz)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 1000):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return h


def betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lbt) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lbt) * _betacf(b, a, 1 - x) / b


def t_cdf(t, df):
    """P(T <= t) for Student's t with df degrees of freedom."""
    tail = 0.5 * betainc(df / 2.0, 0.5, df / (df + t * t))
    return 1.0 - tail if t > 0 else tail


def t_pdf(t, df):
    return math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)
                    - 0.5 * math.log(df * math.pi) - (df + 1) / 2 * math.log1p(t * t / df))


def _bisect(f, lo, hi, tol=1e-12):
    flo = f(lo)
    for _ in range(300):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
        if hi - lo < tol:
            break
    return 0.5 * (lo + hi)


def t(p, df):
    """Student's t quantile t_{df, p}, so that P(T <= t_{df,p}) = p."""
    if p == 0.5:
        return 0.0
    if p < 0.5:
        return -t(1 - p, df)
    hi = 1.0
    while t_cdf(hi, df) < p:
        hi *= 2
    return _bisect(lambda x: t_cdf(x, df) - p, 0.0, hi)


def f_cdf(x, d1, d2):
    """P(F <= x) for the F distribution with d1 and d2 degrees of freedom."""
    if x <= 0:
        return 0.0
    return betainc(d1 / 2.0, d2 / 2.0, d1 * x / (d1 * x + d2))


def f(p, d1, d2):
    """F quantile F_{d1,d2,p}, so that P(F <= F_{d1,d2,p}) = p."""
    hi = 1.0
    while f_cdf(hi, d1, d2) < p:
        hi *= 2
    return _bisect(lambda x: f_cdf(x, d1, d2) - p, 0.0, hi)


def gammainc_lower(a, x):
    """Regularized lower incomplete gamma P(a, x)."""
    if x <= 0:
        return 0.0
    if x < a + 1:
        term = total = 1.0 / a
        ap = a
        for _ in range(10000):
            ap += 1
            term *= x / ap
            total += term
            if abs(term) < abs(total) * 1e-16:
                break
        return total * math.exp(-x + a * math.log(x) - math.lgamma(a))
    # continued fraction for the upper function Q
    tiny = 1e-300
    b = x + 1 - a
    c = 1 / tiny
    d = 1 / b
    h = d
    for i in range(1, 10000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1 / (d if abs(d) > tiny else tiny)
        c = b + an / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-16:
            break
    return 1.0 - math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def chi2_cdf(x, df):
    return gammainc_lower(df / 2.0, x / 2.0)


def nct_cdf(x, df, nc):
    """P(T' <= x) for the noncentral t with df degrees of freedom and noncentrality nc.

    T' = (Z + nc) / sqrt(V / df) with Z standard normal and V chi-squared(df) independent.
    Conditioning on W = sqrt(V): P(T' <= x | W = w) = Phi(x w / sqrt(df) - nc), averaged
    over the density of W, g(w) = w^(df-1) exp(-w^2/2) / (2^(df/2-1) Gamma(df/2)),
    by Simpson's rule on [0, sqrt(df) + 12].
    """
    m = 4000
    hi = math.sqrt(df) + 12.0
    w = np.linspace(0.0, hi, m + 1)
    logc = -(df / 2 - 1) * math.log(2) - math.lgamma(df / 2)
    with np.errstate(divide='ignore'):
        g = np.where(w > 0, np.exp(logc + (df - 1) * np.log(np.where(w > 0, w, 1)) - w * w / 2), 0.0)
    if df == 1:
        g[0] = math.exp(logc)
    arg = x * w / math.sqrt(df) - nc
    phi = 0.5 * np.array([math.erfc(-a / math.sqrt(2)) for a in arg])
    coef = np.ones(m + 1)
    coef[1:-1:2] = 4
    coef[2:-1:2] = 2
    return float(np.sum(coef * g * phi) * (hi / m) / 3)


def t_test_power(delta_over_sigma, n, alpha, sided=2):
    """Power of the one-sample t test of H0: mu = mu0 for a normal population whose mean is
    mu0 + delta, with delta_over_sigma = delta / sigma. sided=2: reject when |t| > t_{n-1,1-a/2};
    sided=1: reject when t > t_{n-1,1-a} (the alternative mu > mu0)."""
    df = n - 1
    nc = delta_over_sigma * math.sqrt(n)
    if sided == 2:
        c = t(1 - alpha / 2, df)
        return 1 - nct_cdf(c, df, nc) + nct_cdf(-c, df, nc)
    c = t(1 - alpha, df)
    return 1 - nct_cdf(c, df, nc)


def two_sample_t_power(delta_over_sigma, n1, n2, alpha, sided=2):
    """Power of the pooled two-sample t test of H0: mu1 = mu2 for two normal populations with a
    common standard deviation sigma whose means differ by delta (delta_over_sigma = delta/sigma).
    The statistic is noncentral t with n1 + n2 - 2 df and noncentrality
    delta / (sigma sqrt(1/n1 + 1/n2))."""
    df = n1 + n2 - 2
    nc = delta_over_sigma / math.sqrt(1.0 / n1 + 1.0 / n2)
    if sided == 2:
        c = t(1 - alpha / 2, df)
        return 1 - nct_cdf(c, df, nc) + nct_cdf(-c, df, nc)
    c = t(1 - alpha, df)
    return 1 - nct_cdf(c, df, nc)


def z_test_power(delta_over_sigma, n, alpha, sided=2):
    """Power of the one-sample z test (sigma known) when the true mean is mu0 + delta."""
    lam = delta_over_sigma * math.sqrt(n)
    if sided == 2:
        c = z(1 - alpha / 2)
        return N01.cdf(lam - c) + N01.cdf(-lam - c)
    return N01.cdf(lam - z(1 - alpha))


_PHI_GRID = np.linspace(-40.0, 40.0, 160_001)
_PHI_TABLE = None


def _Phi(x):
    """Standard normal CDF, vectorized, by interpolation in a table with step 0.0005."""
    global _PHI_TABLE
    if _PHI_TABLE is None:
        _PHI_TABLE = 0.5 * np.array([math.erfc(-v / math.sqrt(2)) for v in _PHI_GRID])
    return np.interp(x, _PHI_GRID, _PHI_TABLE)


def _simpson_weights(m, h):
    w = np.ones(m + 1)
    w[1:-1:2] = 4
    w[2:-1:2] = 2
    return w * h / 3


def ptukey(q, k, df):
    """P(Q <= q) for the studentized range of k independent standard normal variables divided
    by an independent S, with df * S^2 chi-squared on df degrees of freedom.

    Given S = s, the range of k standard normals is below w = q s with probability
    R(w) = k * integral phi(z) [Phi(z) - Phi(z - w)]^(k-1) dz (the largest is at z and the other
    k - 1 lie within w below it). R is averaged over the density of S,
    f(s) = df^(df/2) s^(df-1) exp(-df s^2 / 2) / (Gamma(df/2) 2^(df/2 - 1)), by Simpson's rule.
    """
    if q <= 0:
        return 0.0
    mz = 1600
    zz = np.linspace(-8.5, 8.5, mz + 1)
    wz = _simpson_weights(mz, 17.0 / mz) * np.exp(-zz * zz / 2) / math.sqrt(2 * math.pi)
    Pz = _Phi(zz)

    def R(w):
        w = np.atleast_1d(w)
        inner = np.clip(Pz[None, :] - _Phi(zz[None, :] - w[:, None]), 0, 1) ** (k - 1)
        return k * inner @ wz

    if df == math.inf:
        return float(R(q)[0])
    sd_s = 1 / math.sqrt(2 * df)
    lo, hi = max(1e-9, 1 - 12 * sd_s), 1 + 14 * sd_s
    if df < 30:
        lo, hi = 1e-9, math.sqrt(df + 40 * math.sqrt(df) + 200) / math.sqrt(df)
    ms = 1200
    s = np.linspace(lo, hi, ms + 1)
    logf = (df / 2) * math.log(df) + (df - 1) * np.log(s) - df * s * s / 2         - math.lgamma(df / 2) - (df / 2 - 1) * math.log(2)
    ws = _simpson_weights(ms, (hi - lo) / ms) * np.exp(logf)
    return float(np.clip(R(q * s) @ ws, 0, 1))


def qtukey(p, k, df):
    """Studentized range quantile q_{k, df, p}: P(Q <= q) = p."""
    hi = 2.0
    while ptukey(hi, k, df) < p:
        hi *= 2
    return _bisect(lambda x: ptukey(x, k, df) - p, 0.0, hi, tol=1e-7)


# ---- ranks -------------------------------------------------------------------------------

def midranks(x):
    """Ranks 1..n of x, tied values sharing the mean of the ranks they span."""
    x = np.asarray(x, float)
    s = np.sort(x)
    return (np.searchsorted(s, x, 'left') + np.searchsorted(s, x, 'right') + 1) / 2.0


def midranks_rows(X):
    """Midranks within each row of a 2-d array (vectorized by offsetting the rows)."""
    X = np.asarray(X, float)
    lo, hi = X.min(), X.max()
    span = hi - lo + 1.0
    off = (np.arange(X.shape[0]) * span)[:, None]
    Y = (X - lo) + off
    flat = np.sort(Y, axis=None)
    left = np.searchsorted(flat, Y, 'left') - np.arange(X.shape[0])[:, None] * X.shape[1]
    right = np.searchsorted(flat, Y, 'right') - np.arange(X.shape[0])[:, None] * X.shape[1]
    return (left + right + 1) / 2.0


def tie_sizes(x):
    """Sizes t of the groups of tied values (only groups with t > 1)."""
    _, c = np.unique(np.asarray(x, float), return_counts=True)
    return c[c > 1]


def signrank_null(ranks):
    """Exact null distribution of W+ = sum of the ranks that carry a + sign, when each rank
    independently carries + or - with probability 1/2. ranks may be midranks (multiples of 1/2).
    Returns (values, probabilities) with values the possible W+ in increasing order."""
    r2 = np.rint(2 * np.asarray(ranks, float)).astype(int)
    dist = np.zeros(r2.sum() + 1)
    dist[0] = 1.0
    for r in r2:
        new = 0.5 * dist
        new[r:] += 0.5 * dist[:len(dist) - r]
        dist = new
    v = np.nonzero(dist > 0)[0]
    return v / 2.0, dist[v]


def ranksum_null(ranks, n1):
    """Exact null distribution of the sum of n1 ranks drawn at random without replacement from
    the given (mid)ranks: every subset of size n1 equally likely. Returns (values, probs)."""
    r2 = np.rint(2 * np.asarray(ranks, float)).astype(int)
    tot = r2.sum()
    dp = np.zeros((n1 + 1, tot + 1))     # dp[j, s]: number of j-subsets with doubled sum s
    dp[0, 0] = 1.0
    for r in r2:
        dp[1:, r:] += dp[:-1, :tot + 1 - r].copy()
    row = dp[n1]
    v = np.nonzero(row > 0)[0]
    return v / 2.0, row[v] / row.sum()


def mann_whitney_null(n, m):
    """Mann and Whitney (1947), recurrence (1): p_{n,m}(U) = n/(n+m) p_{n-1,m}(U-m)
    + m/(n+m) p_{n,m-1}(U), with p_{n,0} and p_{0,m} putting all mass on U = 0.
    Returns the array of P(U = u), u = 0..nm (no ties)."""
    memo = {}

    def p(a, b):
        if (a, b) in memo:
            return memo[(a, b)]
        if a == 0 or b == 0:
            out = np.array([1.0])
        else:
            out = np.zeros(a * b + 1)
            left = p(a - 1, b)
            right = p(a, b - 1)
            # In Mann and Whitney's sequence of n 0s (x's) and m 1s (y's), U counts the times a 1
            # precedes a 0. If the last element is a 0 (probability a/(a+b)), all b 1s precede it,
            # adding b; if it is a 1, U is unchanged.
            out[b:b + len(left)] += a / (a + b) * left
            out[:len(right)] += b / (a + b) * right
        memo[(a, b)] = out
        return out

    return p(n, m)


def save(slug, obj):
    DATA.mkdir(exist_ok=True)
    path = DATA / f'{slug}.json'
    path.write_text(json.dumps(obj, indent=1, default=float), encoding='utf-8')
    print('wrote', path)


def half_up(value, places):
    """The exact Fraction value rounded half-up (a half-way value goes to the larger neighbour) to
    the given number of decimal places, as a string."""
    assert isinstance(value, Fraction)
    k = math.floor(value * 10 ** places + Fraction(1, 2))
    whole, part = divmod(abs(k), 10 ** places)
    sign = '-' if k < 0 else ''
    return f'{sign}{whole}.{part:0{places}d}' if places else f'{sign}{whole}'


_FIXED = re.compile(r'(\d*)\.(\d+)([f%])')


class Share(float):
    """A float that also holds its exact value as a Fraction (.exact): a count out of a number of
    replications, or a median, quartile or mean of such shares. Fixed-point formatting ('.4f',
    '8.4f', '.1%') and round() are half-up from the exact value, and the sum or difference of two
    Shares is a Share; everything else is the float's."""

    def __new__(cls, exact):
        exact = Fraction(exact)
        self = super().__new__(cls, exact.numerator / exact.denominator)
        self.exact = exact
        return self

    def __format__(self, spec):
        m = _FIXED.fullmatch(spec)
        if not m:
            return float.__format__(self, spec)
        width, places, kind = m.group(1), int(m.group(2)), m.group(3)
        text = half_up(self.exact * 100, places) + '%' if kind == '%' else half_up(self.exact, places)
        return text.rjust(int(width)) if width else text

    def __round__(self, ndigits=None):
        if ndigits is None:
            return math.floor(self.exact + Fraction(1, 2))
        return float(half_up(self.exact, ndigits))

    def __add__(self, other):
        return Share(self.exact + other.exact) if isinstance(other, Share) else float.__add__(self, other)

    def __sub__(self, other):
        return Share(self.exact - other.exact) if isinstance(other, Share) else float.__sub__(self, other)


def share(hits, reps=None):
    """The proportion of hits as a Share. hits is a boolean array (reps is its size) or a count
    out of reps. As a float it equals np.mean(hits)."""
    if reps is None:
        hits = np.asarray(hits)
        assert hits.dtype == bool
        count, reps = int(hits.sum()), hits.size
    else:
        count = int(hits)
        assert count == hits
    return Share(Fraction(count, int(reps)))


def exact_quantile(values, q):
    """The q-quantile (q a Fraction) of the Shares in values as a Share, by the linear interpolation
    of numpy.percentile, in exact arithmetic."""
    c = sorted(v.exact for v in values)
    pos = (len(c) - 1) * Fraction(q)
    lo = math.floor(pos)
    hi = min(lo + 1, len(c) - 1)
    return Share(c[lo] + (pos - lo) * (c[hi] - c[lo]))


def exact_mean(values):
    """The mean of the Shares in values as a Share."""
    return Share(sum(v.exact for v in values) / len(values))


def median_iqr(values):
    """Median, first quartile and third quartile. If every value is a Share (see share()), the three
    are computed exactly and returned as Shares, so that they are shown rounded half-up."""
    q1, med, q3 = np.percentile(values, [25, 50, 75])
    if len(values) and all(isinstance(v, Share) for v in values):
        exact = [exact_quantile(values, Fraction(k, 4)) for k in (2, 1, 3)]
        assert all(abs(e - f) < 1e-12 for e, f in zip(exact, (med, q1, q3)))
        return tuple(exact)
    return med, q1, q3
