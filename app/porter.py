"""The Porter stemmer, as described in Porter (1980), "An algorithm for suffix
stripping", Program 14(3): 130-137.

This follows the original paper, as NLTK's PorterStemmer does in
ORIGINAL_ALGORITHM mode, so that the site's search stems words the same way
as the experiments behind the wiki articles. tools/search/check_porter.py
compares the two on every word in the wiki.
"""

_VOWELS = frozenset('aeiou')


def _is_cons(word, i):
    ch = word[i]
    if ch in _VOWELS:
        return False
    if ch == 'y':
        return i == 0 or not _is_cons(word, i - 1)
    return True


def _measure(stem):
    """m in [C](VC)^m[V]: the number of vowel-consonant sequences."""
    m, i, n = 0, 0, len(stem)
    while i < n and _is_cons(stem, i):
        i += 1
    while i < n:
        while i < n and not _is_cons(stem, i):
            i += 1
        if i >= n:
            break
        while i < n and _is_cons(stem, i):
            i += 1
        m += 1
    return m


def _has_vowel(stem):
    return any(not _is_cons(stem, i) for i in range(len(stem)))


def _ends_double_cons(word):
    return len(word) >= 2 and word[-1] == word[-2] and _is_cons(word, len(word) - 1)


def _ends_cvc(word):
    """*o: ends consonant-vowel-consonant, the last not w, x, or y."""
    n = len(word)
    return (n >= 3 and _is_cons(word, n - 3) and not _is_cons(word, n - 2)
            and _is_cons(word, n - 1) and word[-1] not in 'wxy')


def _apply(word, rules, condition):
    """Apply the rule with the longest matching suffix, if its condition holds.
    Only that rule is considered, as in the paper."""
    for suffix, repl in rules:
        if word.endswith(suffix):
            stem = word[:len(word) - len(suffix)]
            return stem + repl if condition(stem) else word
    return word


_STEP2 = sorted([
    ('ational', 'ate'), ('tional', 'tion'), ('enci', 'ence'), ('anci', 'ance'),
    ('izer', 'ize'), ('abli', 'able'), ('alli', 'al'), ('entli', 'ent'),
    ('eli', 'e'), ('ousli', 'ous'), ('ization', 'ize'), ('ation', 'ate'),
    ('ator', 'ate'), ('alism', 'al'), ('iveness', 'ive'), ('fulness', 'ful'),
    ('ousness', 'ous'), ('aliti', 'al'), ('iviti', 'ive'), ('biliti', 'ble'),
], key=lambda r: -len(r[0]))

_STEP3 = sorted([
    ('icate', 'ic'), ('ative', ''), ('alize', 'al'), ('iciti', 'ic'),
    ('ical', 'ic'), ('ful', ''), ('ness', ''),
], key=lambda r: -len(r[0]))

_STEP4 = sorted([
    'al', 'ance', 'ence', 'er', 'ic', 'able', 'ible', 'ant', 'ement', 'ment',
    'ent', 'ion', 'ou', 'ism', 'ate', 'iti', 'ous', 'ive', 'ize',
], key=lambda s: -len(s))


def _step1a(w):
    for suffix, repl in (('sses', 'ss'), ('ies', 'i'), ('ss', 'ss'), ('s', '')):
        if w.endswith(suffix):
            return w[:len(w) - len(suffix)] + repl
    return w


def _step1b(w):
    if w.endswith('eed'):
        stem = w[:-3]
        return stem + 'ee' if _measure(stem) > 0 else w
    for suffix in ('ed', 'ing'):
        if w.endswith(suffix):
            stem = w[:len(w) - len(suffix)]
            if not _has_vowel(stem):
                return w
            w = stem
            if w.endswith(('at', 'bl', 'iz')):
                return w + 'e'
            if _ends_double_cons(w) and w[-1] not in 'lsz':
                return w[:-1]
            if _measure(w) == 1 and _ends_cvc(w):
                return w + 'e'
            return w
    return w


def _step1c(w):
    if w.endswith('y') and _has_vowel(w[:-1]):
        return w[:-1] + 'i'
    return w


def _step4(w):
    for suffix in _STEP4:
        if w.endswith(suffix):
            stem = w[:len(w) - len(suffix)]
            if _measure(stem) > 1 and (suffix != 'ion' or stem.endswith(('s', 't'))):
                return stem
            return w
    return w


def _step5(w):
    if w.endswith('e'):
        stem = w[:-1]
        m = _measure(stem)
        if m > 1 or (m == 1 and not _ends_cvc(stem)):
            w = stem
    if w.endswith('ll') and _measure(w) > 1:
        w = w[:-1]
    return w


def stem(word):
    """Stem one lowercase word."""
    w = word.lower()
    w = _step1a(w)
    w = _step1b(w)
    w = _step1c(w)
    w = _apply(w, _STEP2, lambda s: _measure(s) > 0)
    w = _apply(w, _STEP3, lambda s: _measure(s) > 0)
    w = _step4(w)
    w = _step5(w)
    return w
