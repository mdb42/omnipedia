"""Page checks for the first three Probability Theory articles (random-variables-and-distribution-functions,
expectation-variance-and-covariance, conditional-expectation). Standard library only; either Python.

Stricter than pagecheck.py, whose rounding (fmt) it reuses:

    page = Page('conditional-expectation')      # raises if the article file does not exist
    page.show('rho', 0.48659, 4)                # the article must contain 0.4866 as a WHOLE numeric token:
                                                # not as part of 10.4866, 0.48661 or 1,0.4866, and not with a
                                                # minus sign in front (a negative value is shown with U+2212)
    page.ctx('age 50', '| 50 | 74 | 123.14 |')  # an exact snippet, built by the script from computed values,
                                                # that ties a number to its place (table row, sentence, words)
    page.words('at the median', 79, 'Seventy-nine adults have exactly that pressure')
                                                # a count the article writes in words: asserts the spelled
                                                # number matches the value and that the snippet is on the page
    page.done()                                 # asserts that nothing was missing

A value registered with show() is rounded as pagecheck.fmt rounds it: half up from its exact value, a
Fraction exactly and a float as the decimal of its shortest repr.
"""
import re
from pathlib import Path

from pagecheck import MINUS, fmt

LIBRARY = Path(__file__).resolve().parents[3] / 'app' / 'content' / 'library'
ONES = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve',
        'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen']
TENS = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety']


def spell(n):
    """A whole number from 0 to 99 in words, lower case ('seventy-nine')."""
    assert 0 <= n < 100 and n == int(n)
    n = int(n)
    if n < 20:
        return ONES[n]
    return TENS[n // 10] + ('-' + ONES[n % 10] if n % 10 else '')


def token_pattern(shown):
    """shown as a whole numeric token: no digit, point, comma-digit or minus sign joined to it."""
    return re.compile(r'(?<![\d.,' + MINUS + r'\-])' + re.escape(shown) + r'(?![\d])(?![.,]\d)')


class Page:
    def __init__(self, slug):
        self.slug = slug
        self.path = LIBRARY / f'{slug}.md'
        if not self.path.exists():
            raise FileNotFoundError(f'no article at {self.path}')
        self.body = self.path.read_text(encoding='utf-8')
        self.missing = []
        self.count = 0

    def _record(self, label, shown, found):
        self.count += 1
        print(f'  {label}: {shown.replace(MINUS, "-")}')
        if not found:
            self.missing.append((label, shown))
        return shown

    def text(self, label, shown):
        """A number as a string (already formatted by the script), checked as a whole token."""
        return self._record(label, shown, token_pattern(shown).search(self.body) is not None)

    def show(self, label, value, places, thousands=True):
        return self.text(label, fmt(value, places, thousands))

    def ctx(self, label, snippet):
        """An exact snippet of the article that carries one or more computed values in context."""
        return self._record(label, snippet, snippet in self.body)

    def words(self, label, value, snippet):
        """A whole number that the article spells out; the snippet must contain the spelled number."""
        w = spell(value)
        assert w in snippet.lower(), (value, w, snippet)
        return self.ctx(label, snippet)

    def done(self):
        if self.missing:
            for label, shown in self.missing:
                print(f'  NOT ON PAGE: {label}: {shown.replace(MINUS, "-")}')
            raise AssertionError(f'{len(self.missing)} of {self.count} checks are not on the page')
        print(f'[{self.slug}] all {self.count} checks are on the page')
