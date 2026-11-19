"""Helpers shared by the scripts of the unit Statistics of Model Evaluation (writer A's three articles:
standard-errors-for-benchmark-scores, clustered-standard-errors, paired-comparisons-of-models).
Shared module, not run. NumPy and SciPy (both Pythons have them).

- Check(slug): ptcheck.Page when the article exists; otherwise it only prints, so that a script can be
  run before its page is written. done() asserts only when the page exists.
- se_mean(x): standard error of a mean with divisor n - 1 in the variance.
- cr_var(resid, cluster): the cluster-robust variance (1/n^2) sum_g (sum_i e_gi)^2 of a mean.
- wald, wilson, clopper_pearson: two-sided intervals for a binomial proportion.
- coverage(interval, n, p): exact coverage, a sum over the binomial distribution.
- median_iqr(values): median and quartiles of a list (NumPy's default linear interpolation).
- nice(model): readable model names for the pages.
"""
import math
from fractions import Fraction
from pathlib import Path
from statistics import NormalDist

import numpy as np
from scipy import stats

from ptcheck import Page

Z975 = NormalDist().inv_cdf(0.975)
LIBRARY = Path(__file__).resolve().parents[3] / 'app' / 'content' / 'library'

NICE = {
    '01-ai_yi-34b': 'Yi (34B)', '01-ai_yi-6b': 'Yi (6B)', 'anthropic_claude-2.1': 'Claude 2.1',
    'anthropic_claude-3-haiku-20240307': 'Claude 3 Haiku', 'anthropic_claude-3-opus-20240229': 'Claude 3 Opus',
    'anthropic_claude-3-sonnet-20240229': 'Claude 3 Sonnet', 'anthropic_claude-instant-1.2': 'Claude Instant 1.2',
    'google_gemini-1.0-pro-001': 'Gemini 1.0 Pro', 'google_text-bison@001': 'PaLM 2 (text-bison)',
    'google_text-unicorn@001': 'PaLM 2 (text-unicorn)', 'meta_llama-2-13b': 'Llama 2 (13B)',
    'meta_llama-2-70b': 'Llama 2 (70B)', 'meta_llama-2-7b': 'Llama 2 (7B)', 'microsoft_phi-2': 'Phi-2',
    'mistralai_mistral-7b-v0.1': 'Mistral (7B)', 'mistralai_mixtral-8x7b-32kseqlen': 'Mixtral (8x7B)',
    'openai_gpt-3.5-turbo-0613': 'GPT-3.5 Turbo (0613)', 'openai_gpt-4-0613': 'GPT-4 (0613)',
    'openai_gpt-4-1106-preview': 'GPT-4 Turbo (1106 preview)', 'qwen_qwen1.5-14b': 'Qwen1.5 (14B)',
    'qwen_qwen1.5-72b': 'Qwen1.5 (72B)', 'qwen_qwen1.5-7b': 'Qwen1.5 (7B)', 'allenai_olmo-7b': 'OLMo (7B)',
    'google_gemma-7b': 'Gemma (7B)', 'meta_llama-3-70b': 'Llama 3 (70B)', 'meta_llama-3-8b': 'Llama 3 (8B)',
    'mistralai_mixtral-8x22b': 'Mixtral (8x22B)', 'qwen_qwen1.5-32b': 'Qwen1.5 (32B)',
    'openai_davinci': 'davinci', 'openai_curie': 'curie', 'openai_text-davinci-002': 'text-davinci-002',
    'openai_text-davinci-003': 'text-davinci-003', 'together_gpt-j-6b': 'GPT-J (6B)',
    'together_gpt-neox-20b': 'GPT-NeoX (20B)', 'together_opt-175b': 'OPT (175B)', 'together_bloom': 'BLOOM (176B)',
}


def nice(model):
    return NICE[model]


class Check:
    def __init__(self, slug):
        self.exists = (LIBRARY / f'{slug}.md').exists()
        self.page = Page(slug) if self.exists else None
        self.slug = slug

    def show(self, label, value, places, thousands=True):
        if self.page:
            return self.page.show(label, value, places, thousands)
        from pagecheck import fmt
        s = fmt(value, places, thousands)
        print(f'  {label}: {s}'.replace('−', '-'))
        return s

    def text(self, label, shown):
        if self.page:
            return self.page.text(label, shown)
        print(f'  {label}: {shown}')
        return shown

    def ctx(self, label, snippet):
        if self.page:
            return self.page.ctx(label, snippet)
        print(f'  {label}: {snippet}')
        return snippet

    def done(self):
        if self.page:
            self.page.done()
        else:
            print(f'[{self.slug}] page not written yet; nothing asserted')


def se_mean(x):
    x = np.asarray(x, dtype=float)
    return math.sqrt(x.var(ddof=1) / len(x))


def cr_var(resid, cluster):
    """(1/n^2) sum over clusters of the squared sum of the residuals in the cluster."""
    resid = np.asarray(resid, dtype=float)
    totals = np.bincount(cluster, weights=resid)
    return math.fsum(totals ** 2) / len(resid) ** 2


def wald(x, n, z=Z975):
    p = x / n
    h = z * math.sqrt(p * (1 - p) / n)
    return p - h, p + h


def wilson(x, n, z=Z975):
    p = x / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z / (1 + z * z / n) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return c - h, c + h


def clopper_pearson(x, n, alpha=0.05):
    lo = 0.0 if x == 0 else stats.beta.ppf(alpha / 2, x, n - x + 1)
    hi = 1.0 if x == n else stats.beta.ppf(1 - alpha / 2, x + 1, n - x)
    return lo, hi


def coverage(interval, n, p):
    """Exact probability that interval(X, n) contains p when X is binomial(n, p)."""
    pmf = stats.binom.pmf(np.arange(n + 1), n, p)
    hit = [lo <= p <= hi for lo, hi in (interval(x, n) for x in range(n + 1))]
    return math.fsum(pmf[np.array(hit)])


def exact_quantile(values, q):
    """Quantile q of exact values (Fractions or ints) by NumPy's default rule (linear interpolation
    at position (n - 1) q), computed exactly so that the page's half-up rounding is exact."""
    v = sorted(Fraction(x) for x in values)
    pos = Fraction(q) * (len(v) - 1)
    lo = math.floor(pos)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


def median_iqr(values):
    """Median and quartiles, exact for Fractions (shares counted out of a whole number of draws)."""
    return tuple(exact_quantile(values, q) for q in (Fraction(1, 2), Fraction(1, 4), Fraction(3, 4)))
