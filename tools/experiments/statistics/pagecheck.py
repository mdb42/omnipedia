"""Check that a library article shows the numbers its script computes.

Shared by scripts of several units of the statistics collection. Standard library only; runs
under either Python.

    from pagecheck import Page
    page = Page('em-algorithm')              # FileNotFoundError if the article does not exist
    page.show('rate', 0.31234, 3)            # prints 'rate: 0.312'; the article must contain 0.312
    page.show('median', Fraction(1, 8), 2)   # a Fraction is rounded half up exactly: '0.13'
    page.text('n', '1,400')                  # a string computed by the script, checked as it is
    page.show('iterations', 18, 0, near='*flutter* |')            # 18 must stand near that phrase
    page.show('rate', 0.6, 1, section='Worked problems')          # ... or inside that section
    page.done()                              # AssertionError unless every value was found

Matching (all forms):
- Whole tokens only. The string must not be part of a longer number: it may not be preceded or
  followed by a digit, by a decimal point or comma attached to a digit (so 12 does not match in
  20.12 or 1,312, and 0.502 does not match in 0.5024). The sign is not checked for a value
  shown without one, so scripts that pass an absolute value for a number the page prints with
  a minus sign keep working; a negative value must appear with its minus sign.
- Forms accepted: as formatted (Unicode minus, plain thousands commas) and as written inside TeX
  math (ASCII minus, thousands separator {,}).
- near='phrase' (or a list of phrases, any of which will do): the value must occur within
  `window` characters (default 250) before or after an occurrence of the phrase. Use it for
  every short or repeated value (integers, one- and two-digit decimals), which would otherwise
  be found somewhere on any long page. A phrase that is not on the page fails the check.
- section='Heading': the value must occur in the section with that heading text (any level),
  up to the next heading of the same or a higher level. Can be combined with near.

A float is rounded half up from its exact binary value (decimal.Decimal(float) is exact), so the
result does not depend on the platform's float formatting. A value that is an exact tie in
decimal arithmetic must be passed as a Fraction.

Page(slug, allow_missing=True) restores the drafting behavior: with no article file, values are
printed and done() reports that nothing was checked. Without it a missing article is an error.
"""
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

LIBRARY = Path(__file__).resolve().parents[3] / 'app' / 'content' / 'library'
MINUS = chr(0x2212)          # the Unicode minus sign the articles print in running text
WINDOW = 250

# not part of a longer number
_BEFORE = r'(?<![0-9])(?<![0-9][.,])(?<![0-9]\{,\})'
_AFTER = r'(?![0-9])(?![.,][0-9])(?!\{,\}[0-9])'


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


def pattern(shown):
    """A compiled regular expression that finds `shown`, in any of its forms, as a whole token."""
    alts = []
    for v in sorted(variants(shown)):
        starts_digit = v[:1].isdigit()
        ends_digit = v[-1:].isdigit()
        before = _BEFORE if starts_digit else ''
        after = _AFTER if ends_digit else ''
        alts.append(before + re.escape(v) + after)
    return re.compile('|'.join(f'(?:{a})' for a in alts), re.M)


def section_span(body, heading):
    """(start, end) of the section whose heading text is `heading`, or None."""
    m = re.search(r'^(#{1,6})[ \t]+' + re.escape(heading) + r'[ \t]*$', body, re.M)
    if not m:
        return None
    level = len(m.group(1))
    nxt = re.compile(r'^#{1,' + str(level) + r'}[ \t]+\S', re.M).search(body, m.end())
    return m.end(), (nxt.start() if nxt else len(body))


class Page:
    def __init__(self, slug, allow_missing=False):
        self.slug = slug
        self.path = LIBRARY / f'{slug}.md'
        if self.path.exists():
            self.body = self.path.read_text(encoding='utf-8')
        elif allow_missing:
            self.body = None
        else:
            raise FileNotFoundError(f'{self.path}: the article does not exist, so nothing can be checked '
                                    f'(Page(slug, allow_missing=True) while drafting)')
        self.missing = []
        self.count = 0

    def found(self, shown, near=None, section=None, window=WINDOW):
        """None if `shown` is on the page as required, else a short reason."""
        body = self.body
        lo, hi = 0, len(body)
        if section is not None:
            span = section_span(body, section)
            if span is None:
                return f'no section headed {section!r}'
            lo, hi = span
        hits = [m.start() for m in pattern(shown).finditer(body, lo, hi)]
        if not hits:
            return 'not on the page as a whole number' + (f' in section {section!r}' if section else '')
        if near is None:
            return None
        phrases = [near] if isinstance(near, str) else list(near)
        # with section=, the anchor phrase must be inside the section too
        anchors = [m.start() for ph in phrases for m in re.compile(re.escape(ph)).finditer(body, lo, hi)]
        if not anchors:
            return f'anchor phrase not on the page{" in that section" if section else ""}: {phrases!r}'
        for h in hits:
            for a in anchors:
                if -window - len(shown) <= h - a <= window + max(len(ph) for ph in phrases):
                    return None
        return f'not within {window} characters of {phrases!r}'

    def text(self, label, shown, near=None, section=None, window=WINDOW):
        self.count += 1
        print(f'  {label}: {shown.replace(MINUS, "-")}')     # the console may not encode U+2212
        if self.body is not None:
            why = self.found(shown, near, section, window)
            if why:
                self.missing.append((label, shown, why))
        return shown

    def show(self, label, value, places, thousands=True, near=None, section=None, window=WINDOW):
        return self.text(label, fmt(value, places, thousands), near, section, window)

    def done(self):
        if self.body is None:
            print(f'[{self.slug}] article not written yet: {self.count} values printed, none checked')
            return
        if self.missing:
            for label, shown, why in self.missing:
                print(f'  NOT ON PAGE: {label}: {shown.replace(MINUS, "-")} ({why})')
            raise AssertionError(f'{len(self.missing)} of {self.count} values are not on the page')
        print(f'[{self.slug}] all {self.count} values are on the page')
