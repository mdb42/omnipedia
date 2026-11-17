"""Check that a library article shows the numbers its script computes.

Used by fisher-information-and-the-cramer-rao-bound.py, asymptotics-of-the-mle.py and
em-algorithm.py (Likelihood and Estimation unit). Runs under either Python (standard library only).

    from pagecheck import Page
    page = Page('em-algorithm')
    page.show('rate', 0.31234, 3)            # prints 'rate: 0.312' and records that the article
                                             # must contain the string '0.312'
    page.show('median', Fraction(1, 8), 2)   # a Fraction is rounded half up exactly: '0.13'
    page.text('n', '1,400')                  # a string computed by the script, checked as it is
    page.done()                              # asserts that every recorded string is in the article

A float is rounded half up from its exact binary value (decimal.Decimal(float) is exact), so the
result does not depend on the platform's float formatting. A value that is an exact tie in
decimal arithmetic must be passed as a Fraction. Negative numbers are shown with the Unicode
minus sign, as the articles print them in running text; inside TeX math the ASCII minus and the
thousands separator {,} are accepted too. If the article file does not exist yet, done() only prints.
"""
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

LIBRARY = Path(__file__).resolve().parents[3] / 'app' / 'content' / 'library'
MINUS = '−'


def fmt(value, places, thousands=True):
    if isinstance(value, Fraction):
        sign = -1 if value < 0 else 1
        k = int((abs(value) * 10 ** places + Fraction(1, 2)).__floor__())
        d = Decimal(k) / (Decimal(10) ** places)
    else:
        d = Decimal(float(value))
        sign = -1 if d < 0 else 1
        d = abs(d)
    q = Decimal(1).scaleb(-places)
    d = d.quantize(q, rounding=ROUND_HALF_UP)
    s = f'{d:,.{places}f}' if thousands else f'{d:.{places}f}'
    if sign < 0 and d != 0:
        s = MINUS + s
    return s


def variants(shown):
    """The forms a number may take on the page: as formatted (Unicode minus, plain commas), and
    inside TeX math (ASCII minus, thousands separator written {,})."""
    out = {shown, shown.replace(MINUS, '-')}
    return out | {v.replace(',', '{,}') for v in out}


class Page:
    def __init__(self, slug):
        self.slug = slug
        self.path = LIBRARY / f'{slug}.md'
        self.body = self.path.read_text(encoding='utf-8') if self.path.exists() else None
        self.missing = []
        self.count = 0

    def text(self, label, shown):
        self.count += 1
        print(f'  {label}: {shown.replace(MINUS, "-")}')     # the console may not encode U+2212
        if self.body is not None and not any(v in self.body for v in variants(shown)):
            self.missing.append((label, shown))
        return shown

    def show(self, label, value, places, thousands=True):
        return self.text(label, fmt(value, places, thousands))

    def done(self):
        if self.body is None:
            print(f'[{self.slug}] article not written yet: {self.count} values printed, none checked')
            return
        if self.missing:
            for label, shown in self.missing:
                print(f'  NOT ON PAGE: {label}: {shown.replace(MINUS, "-")}')
            raise AssertionError(f'{len(self.missing)} of {self.count} values are not on the page')
        print(f'[{self.slug}] all {self.count} values are on the page')
