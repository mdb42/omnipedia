"""Check that the numbers a page shows are the numbers a script computed (standard library only).

    pc = PageCheck("assembling-the-context")       # reads app/content/library/<slug>.md
    pc.chk(Fraction(115, 150), "0.767")            # rounds half up exactly, asserts equality, looks for "0.767"
    pc.has("115/150")                              # a literal string the page must contain
    pc.done()                                      # fails listing every value not found on the page

A Fraction is rounded half up exactly. A float stands for the decimal of its shortest repr, rounded half up.
`fmt(value, places)` gives the string without checking the page.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def fmt(value, places: int) -> str:
    v = value if isinstance(value, Fraction) else Fraction(repr(float(value))) if isinstance(value, float) else Fraction(value)
    q = Decimal(v.numerator) / Decimal(v.denominator) if v.denominator != 1 else Decimal(v.numerator)
    # exact: scale, then round half up on the exact rational
    scaled = v * 10 ** places
    n = scaled.numerator // scaled.denominator
    rem = scaled - n
    if rem >= Fraction(1, 2):
        n += 1
    neg = n < 0
    s = str(abs(n)).rjust(places + 1, "0")
    out = s if places == 0 else s[:-places] + "." + s[-places:]
    del q
    return ("-" if neg else "") + out


def comma(n: int) -> str:
    return f"{n:,}"


class PageCheck:
    def __init__(self, slug: str, section: str = "library"):
        self.slug = slug
        self.path = ROOT / "app" / "content" / section / f"{slug}.md"
        self.text = self.path.read_text(encoding="utf-8") if self.path.exists() else ""
        self.missing: list = []
        self.n = 0

    def chk(self, value, shown: str) -> str:
        places = len(shown.split(".")[1]) if "." in shown else 0
        got = fmt(value, places)
        assert got == shown.lstrip("+").replace("−", "-"), (got, shown)
        self.has(shown)
        return shown

    def has(self, s: str) -> None:
        self.n += 1
        if s not in self.text:
            self.missing.append(s)

    def done(self) -> None:
        if not self.text:
            print(f"page {self.path.name} not written yet; {self.n} values computed")
            return
        if self.missing:
            raise SystemExit(f"{self.slug}: {len(self.missing)} of {self.n} values not on the page: {self.missing}")
        print(f"{self.slug}: all {self.n} checked values are on the page")
