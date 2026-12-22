"""Small helpers shared by the experiment scripts of two Vector Search articles
(nearest-neighbor-search-in-high-dimensions.py, locality-sensitive-hashing.py).

- half_up, quantiles_exact, med_iqr: medians and quartiles over the 30 seeds as exact Fractions (the
  linear interpolation of numpy.percentile) and half-up rounding from exact arithmetic, so that a value
  exactly half-way at the shown precision never depends on float formatting.
- Checker: the `chk` convention of the site's scripts. chk(value, shown) asserts that value, rounded
  as the page rounds it, is the string shown, and records whether the page contains that string.
  With --collect on the command line every differing value is listed before the run fails (used
  after a change that moves several numbers).
- small_sets(): the two small real vector sets of these pages, from the module
  tools/experiments/dense/encode.py of the dense retrieval experiments (the pinned MiniLM encoder):
  Cranfield's 1,400 documents with its 225 queries, and this site's passages with the 60 topical
  queries. Needs the repository environment (.venv).

Needs NumPy only, except small_sets().
"""
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SEEDS = range(30)


def half_up(value, places):
    """An exact Fraction rounded half-up (half away from zero) to `places` decimals, with thousands
    separators, as a string."""
    value = Fr(value)
    sign = '-' if value < 0 else ''
    k = math.floor(abs(value) * 10 ** places + Fr(1, 2))
    whole, part = divmod(k, 10 ** places)
    if k == 0:
        sign = ''
    return f'{sign}{whole:,}' + (f'.{part:0{places}d}' if places else '')


def quantile_exact(values, q):
    """The q-quantile (q a Fraction) of exact values by numpy.percentile's linear interpolation."""
    c = sorted(Fr(v) for v in values)
    pos = Fr(len(c) - 1) * q
    lo = math.floor(pos)
    hi = min(lo + 1, len(c) - 1)
    return c[lo] + (pos - lo) * (c[hi] - c[lo])


def med_iqr(values):
    """(median, first quartile, third quartile) as exact Fractions; checked against numpy."""
    out = tuple(quantile_exact(values, q) for q in (Fr(1, 2), Fr(1, 4), Fr(3, 4)))
    ref = np.percentile([float(v) for v in values], [50, 25, 75])
    assert all(abs(float(a) - b) <= 1e-9 * max(1.0, abs(b)) for a, b in zip(out, ref))
    return out


class Checker:
    def __init__(self, slug):
        self.path = ROOT / 'app' / 'content' / 'library' / f'{slug}.md'
        self.text = self.path.read_text(encoding='utf-8') if self.path.exists() else None
        self.missing = []
        self.mismatch = []
        self.collect = '--collect' in sys.argv   # list every value that differs from the page, then fail
        self.count = 0

    def chk(self, value, shown, where=None):
        """Assert that value rounds to the string shown and note whether the page shows it.
        A Fraction or int is rounded half-up exactly; a float is formatted (never use a float for a
        value that can sit exactly half-way). `where` restricts the search to pages' text containing
        that marker's section (a heading text)."""
        places = len(shown.split('.')[1]) if '.' in shown else 0
        if isinstance(value, (Fr, int)) and not isinstance(value, bool):
            got = half_up(Fr(value), places)
        else:
            got = f'{float(value):,.{places}f}'
        if got != shown:
            if not self.collect:
                raise AssertionError((got, shown))
            self.mismatch.append((got, shown))
        self.count += 1
        if self.text is not None:
            hay = self.text
            if where is not None:
                assert f'\n## {where}' in hay, where
                hay = hay.split(f'\n## {where}', 1)[1].split('\n## ', 1)[0]
            if shown not in hay and shown.replace(',', '{,}') not in hay:   # 1{,}122 inside mathematics
                self.missing.append((shown, where))

    def chks(self, value, shown):
        """A non-numeric value (a word list, a count written as text): str(value) must be the string
        shown, and the page must contain it."""
        if str(value) != shown:
            if not self.collect:
                raise AssertionError((str(value), shown))
            self.mismatch.append((str(value), shown))
        self.count += 1
        if self.text is not None and shown not in self.text:
            self.missing.append((shown, None))

    def chk_time(self, value, shown, factor=10.0):
        """A wall-clock time: the page shows `shown`; this run's value must be within `factor` of it
        either way. Timings depend on the machine and its load, so nothing tighter is asserted."""
        ref = float(shown)
        assert ref / factor <= float(value) <= ref * factor, (value, shown)
        self.count += 1
        if self.text is not None and shown not in self.text:
            self.missing.append((shown, None))

    def done(self):
        if self.mismatch:
            for got, shown in self.mismatch:
                print(f'MISMATCH computed {got!r} page {shown!r}')
            raise AssertionError(f'{len(self.mismatch)} values differ from the page')
        if self.text is None:
            print(f'page {self.path.name} not written yet: {self.count} values checked against the '
                  'script only')
            return
        assert not self.missing, f'checked values not found on the page: {self.missing}'
        print(f'{self.count} page values checked against {self.path.name}')


def small_sets():
    """{'cranfield': (docs, queries), 'site': (passages, queries)}: unit float32 rows, 384 dimensions."""
    sys.path.insert(0, str(HERE.parent / 'dense'))
    import encode
    c = encode.cranfield_vectors()
    s = encode.site_vectors()
    return {'cranfield': (np.ascontiguousarray(c['docs']), np.ascontiguousarray(c['queries'])),
            'site': (np.ascontiguousarray(s['vectors']), np.ascontiguousarray(s['query_vectors'])),
            'model': f'{encode.MODEL} @ {encode.REVISION}'}
