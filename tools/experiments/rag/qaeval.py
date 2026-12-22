"""Answer scoring for the retrieval-augmented generation pages: SQuAD exact match and token F1, TREC answer
patterns, small page checker.

Standard library only; runs under the system Python (3.13) and the repository's .venv (3.11) with identical output.

`normalize`, `exact_match` and `f1` follow the official SQuAD evaluation script, version 2.0
(Rajpurkar et al.), whose normalization the open-domain QA papers cited on these pages use (Lee et al. 2019;
Izacard and Grave 2021, whose evaluation code copies it from the DPR repository): lowercase, delete every
character in `string.punctuation`, replace the whole words a, an, the by a space, collapse whitespace.
F1 is computed on the bags (multisets) of normalized tokens; both scores take the maximum over the gold answers.
The empty-answer rule of version 2.0 (F1 is 1 if both token lists are empty, else 0 when one is) is kept.

`trec_pattern_match` is the matching rule of NIST's TREC-8 script `pp_eval.pl`: a response is correct if some
pattern for the question matches it, case-insensitively, between non-word characters or string ends:
`$response =~ /(?:\\W|^)$p(?:\\W|$)/i`.
"""
from __future__ import annotations

import collections
import re
import string
from fractions import Fraction as Fr

_PUNCT = set(string.punctuation)
_ARTICLES = re.compile(r'\b(a|an|the)\b', re.UNICODE)


def lower(s: str) -> str:
    return s.lower()


def remove_punc(s: str) -> str:
    return ''.join(ch for ch in s if ch not in _PUNCT)


def remove_articles(s: str) -> str:
    return re.sub(_ARTICLES, ' ', s)


def white_space_fix(s: str) -> str:
    return ' '.join(s.split())


def normalize(s: str) -> str:
    """SQuAD's normalize_answer: the four steps in the script's order."""
    return white_space_fix(remove_articles(remove_punc(lower(s))))


def tokens(s: str) -> list[str]:
    return normalize(s).split() if s else []


def em_one(pred: str, gold: str) -> int:
    return int(normalize(pred) == normalize(gold))


def f1_one(pred: str, gold: str) -> Fr:
    """Token F1 as an exact fraction: 2c / (|pred| + |gold|), c = size of the multiset intersection."""
    g, p = tokens(gold), tokens(pred)
    if not g or not p:
        return Fr(int(g == p))
    common = collections.Counter(g) & collections.Counter(p)
    c = sum(common.values())
    if c == 0:
        return Fr(0)
    prec, rec = Fr(c, len(p)), Fr(c, len(g))
    out = 2 * prec * rec / (prec + rec)
    assert out == Fr(2 * c, len(p) + len(g))
    return out


def exact_match(pred: str, golds) -> int:
    return max(em_one(pred, g) for g in golds)


def f1(pred: str, golds) -> Fr:
    return max(f1_one(pred, g) for g in golds)


def trec_pattern_match(response: str, patterns) -> bool:
    return any(re.search(r'(?:\W|^)' + p + r'(?:\W|$)', response, re.I) for p in patterns)


def contains(passage: str, answer: str) -> bool:
    """Answer containment under the SAME normalization: the normalized tokens of the answer occur as a contiguous
    run in the normalized tokens of the passage (the empty run is contained in every passage)."""
    a, t = tokens(answer), tokens(passage)
    if not a:
        return True
    return any(t[i:i + len(a)] == a for i in range(len(t) - len(a) + 1))


def half_up(x: Fr, places: int) -> str:
    """Round an exact fraction half up to `places` decimals and format it."""
    x = Fr(x)
    q = Fr(10) ** places
    n = x * q
    neg = n < 0
    n = abs(n)
    r = int(n)
    if n - r >= Fr(1, 2):
        r += 1
    s = str(r).rjust(places + 1, '0')
    out = (s[:-places] + '.' + s[-places:]) if places else s
    return ('-' if neg and r else '') + out


class Page:
    """Checks that each shown number is the rounded value and that the page shows the string."""

    def __init__(self, path):
        import os
        self.draft = os.environ.get('RAG_DRAFT') == '1'   # drafting only: report mismatches instead of failing
        self.text = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
        self.n = 0
        self.missing = []

    def chk(self, value, shown, context=None):
        num = shown.replace('{,}', '').replace(',', '').rstrip('%')
        places = len(num.split('.')[1]) if '.' in num else 0
        got = half_up(Fr(value) if not isinstance(value, float) else Fr(repr(value)), places)
        if self.draft and got != num:
            print(f'  DRAFT mismatch: shown {shown!r}, computed {got}')
        else:
            assert got == num, (value, got, shown)
        hay = self.text if context is None else context
        if shown not in hay:
            self.missing.append(shown)
        self.n += 1

    def has(self, s):
        if s not in self.text:
            self.missing.append(s)
        self.n += 1

    def done(self, name):
        if self.draft:
            print(f'{name}: DRAFT run, {len(self.missing)} strings not yet on the page')
            return
        assert not self.missing, f'{name}: not on the page: {self.missing}'
        print(f'{name}: {self.n} values checked against the page')
