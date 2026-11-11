"""Plain-text statistics shared by the analysis tools: words, sentences, syllables.

Text here is the plain text the corpus model extracts from rendered HTML, with
mathematics still written as TeX between dollar signs. Words exclude
mathematics; sentence lengths count each inline formula as one word, so that
"Let $x$ be a vector." is a five-word sentence.
"""
import re

DISPLAY_MATH = re.compile(r'\$\$.+?\$\$', re.S)
INLINE_MATH = re.compile(r'\$[^$]+?\$')
_WORD = re.compile(r"[^\W_]+(?:[-'’.][^\W_]+)*")
# Abbreviations after which a period does not end a sentence.
_ABBREV = re.compile(
    r'(?:\b(?:e\.g|i\.e|et al|cf|vs|etc|Fig|Figs|Eq|Eqs|Sec|Ch|No|Vol|pp|approx|ca|Dr|Mr|Ms|Mrs|St|Prof|ed|eds|Ed|Eds)'
    r'|\b[A-Z])\.$')
_SENTENCE_END = re.compile(r'[.!?]["”\')\]]*\s+(?=["“(\[]?[A-Z0-9$])')
LONG_SENTENCE = 30  # words; a common plain-language threshold


def strip_math(text):
    """Text with display and inline math removed."""
    return INLINE_MATH.sub(' ', DISPLAY_MATH.sub(' ', text))


def words(text):
    """Words in text, excluding mathematics. Hyphenated and dotted forms
    (k-means, e.g.) count once."""
    return _WORD.findall(strip_math(text))


def word_count(text):
    return len(words(text))


def sentences(text):
    """Split prose into sentences. Display math is dropped and inline math is
    kept as one placeholder word. A period after a common abbreviation or a
    single capital initial does not end a sentence."""
    text = INLINE_MATH.sub(' X ', DISPLAY_MATH.sub(' ', text))
    text = re.sub(r'\s+', ' ', text).strip()
    out, start = [], 0
    for m in _SENTENCE_END.finditer(text):
        head = text[start:m.start() + 1]
        if _ABBREV.search(head.rstrip('"”\')]')):
            continue
        out.append(head.strip())
        start = m.end()
    tail = text[start:].strip()
    if tail:
        out.append(tail)
    return [s for s in out if _WORD.search(s)]


def syllables(word):
    """Rough English syllable count: vowel groups, less a silent final e."""
    w = word.lower()
    if not w.isalpha():
        return 1
    groups = re.findall(r'[aeiouy]+', w)
    n = len(groups)
    if w.endswith('e') and not w.endswith(('le', 'ee')) and n > 1:
        n -= 1
    return max(1, n)


def reading_stats(blocks):
    """Sentence statistics over a list of prose strings.

    Returns sentences, mean sentence length in words, the share of sentences
    longer than LONG_SENTENCE words, and a Flesch-Kincaid grade. The grade uses
    a heuristic syllable counter and treats formulas as words, so it is only a
    rough signal for comparing pages with each other, not a measured level."""
    lengths, syl, nwords = [], 0, 0
    for block in blocks:
        for s in sentences(block):
            ws = _WORD.findall(s)
            lengths.append(len(ws))
            nwords += len(ws)
            syl += sum(syllables(w) for w in ws)
    if not lengths:
        return {'sentences': 0, 'mean_sentence_words': 0.0, 'long_sentence_share': 0.0, 'fk_grade_rough': 0.0}
    mean = nwords / len(lengths)
    return {
        'sentences': len(lengths),
        'mean_sentence_words': round(mean, 1),
        'long_sentence_share': round(sum(n > LONG_SENTENCE for n in lengths) / len(lengths), 3),
        'fk_grade_rough': round(0.39 * mean + 11.8 * syl / max(nwords, 1) - 15.59, 1),
    }


def median(values):
    v = sorted(values)
    if not v:
        return 0
    mid = len(v) // 2
    return v[mid] if len(v) % 2 else (v[mid - 1] + v[mid]) / 2


def quartiles(values):
    """(q1, median, q3) by the median-of-halves rule."""
    v = sorted(values)
    if not v:
        return 0, 0, 0
    half = len(v) // 2
    return median(v[:half] or v), median(v), median(v[(len(v) + 1) // 2:] or v)


def fold(text):
    """Lowercase with accents removed (Schütze -> schutze)."""
    import unicodedata
    text = unicodedata.normalize('NFKD', text)
    return ''.join(c for c in text if not unicodedata.combining(c)).lower()
