"""The Porter (1980) stemmer with a step-by-step trace, for the wiki article
"The Porter Stemmer" (/wiki/porter-stemmer) and its demo
(app/static/wiki/demos/porter-stemmer.js, which ports this file line for line).

trace(word) returns the final stem and one record per step: the suffix considered
(the longest that matches), the stem left by removing it, that stem's measure m, the
condition, and whether the rule fired. stem() is checked against app/porter.py and
NLTK's PorterStemmer(mode=ORIGINAL_ALGORITHM) by porter_stats.py.
"""
VOWELS = 'aeiou'


def is_cons(w, i):
    ch = w[i]
    if ch in VOWELS:
        return False
    if ch == 'y':
        return i == 0 or not is_cons(w, i - 1)
    return True


def cv(w):
    """The consonant/vowel pattern, e.g. trouble -> CCVVCCV."""
    return ''.join('C' if is_cons(w, i) else 'V' for i in range(len(w)))


def measure(w):
    """m in [C](VC)^m[V]: the number of times a vowel run is followed by a consonant run."""
    p = cv(w)
    return sum(1 for i in range(1, len(p)) if p[i - 1] == 'V' and p[i] == 'C')


def has_vowel(w):
    return 'V' in cv(w)


def ends_double(w):
    return len(w) >= 2 and w[-1] == w[-2] and is_cons(w, len(w) - 1)


def ends_cvc(w):
    n = len(w)
    return (n >= 3 and is_cons(w, n - 3) and not is_cons(w, n - 2) and is_cons(w, n - 1)
            and w[-1] not in 'wxy')


STEP2 = [('ational', 'ate'), ('tional', 'tion'), ('enci', 'ence'), ('anci', 'ance'), ('izer', 'ize'),
         ('abli', 'able'), ('alli', 'al'), ('entli', 'ent'), ('eli', 'e'), ('ousli', 'ous'),
         ('ization', 'ize'), ('ation', 'ate'), ('ator', 'ate'), ('alism', 'al'), ('iveness', 'ive'),
         ('fulness', 'ful'), ('ousness', 'ous'), ('aliti', 'al'), ('iviti', 'ive'), ('biliti', 'ble')]
STEP3 = [('icate', 'ic'), ('ative', ''), ('alize', 'al'), ('iciti', 'ic'), ('ical', 'ic'), ('ful', ''), ('ness', '')]
STEP4 = ['al', 'ance', 'ence', 'er', 'ic', 'able', 'ible', 'ant', 'ement', 'ment', 'ent', 'ion', 'ou',
         'ism', 'ate', 'iti', 'ous', 'ive', 'ize']


def longest(w, suffixes):
    best = None
    for s in suffixes:
        if w.endswith(s) and (best is None or len(s) > len(best)):
            best = s
    return best


def rec(step, w, suffix, repl, cond, ok, out, note=''):
    stem = w[:len(w) - len(suffix)] if suffix is not None else w
    return {'step': step, 'in': w, 'suffix': suffix, 'repl': repl, 'stem': stem,
            'm': measure(stem), 'cond': cond, 'fired': ok, 'out': out, 'note': note}


def step1a(w):
    s = longest(w, ['sses', 'ies', 'ss', 's'])
    if s is None:
        return w, rec('1a', w, None, None, '', False, w)
    repl = {'sses': 'ss', 'ies': 'i', 'ss': 'ss', 's': ''}[s]
    out = w[:len(w) - len(s)] + repl
    return out, rec('1a', w, s, repl, 'none', True, out)


def step1b(w):
    s = longest(w, ['eed', 'ed', 'ing'])
    if s is None:
        return w, rec('1b', w, None, None, '', False, w)
    stem = w[:len(w) - len(s)]
    if s == 'eed':
        ok = measure(stem) > 0
        out = stem + 'ee' if ok else w
        return out, rec('1b', w, s, 'ee', 'm > 0', ok, out)
    ok = has_vowel(stem)
    if not ok:
        return w, rec('1b', w, s, '', '*v*', False, w)
    note = ''
    out = stem
    if out.endswith(('at', 'bl', 'iz')):
        out += 'e'
        note = '+e (' + stem[-2:].upper() + ' -> ' + stem[-2:].upper() + 'E)'
    elif ends_double(out) and out[-1] not in 'lsz':
        out = out[:-1]
        note = 'double consonant -> single'
    elif measure(out) == 1 and ends_cvc(out):
        out += 'e'
        note = '+e (m = 1 and *o)'
    return out, rec('1b', w, s, '', '*v*', True, out, note)


def step1c(w):
    if w.endswith('y'):
        stem = w[:-1]
        ok = has_vowel(stem)
        out = stem + 'i' if ok else w
        return out, rec('1c', w, 'y', 'i', '*v*', ok, out)
    return w, rec('1c', w, None, None, '', False, w)


def table_step(name, w, rules, m_min):
    s = longest(w, [r[0] for r in rules])
    if s is None:
        return w, rec(name, w, None, None, '', False, w)
    repl = dict(rules)[s]
    stem = w[:len(w) - len(s)]
    ok = measure(stem) > m_min
    out = stem + repl if ok else w
    return out, rec(name, w, s, repl, f'm > {m_min}', ok, out)


def step4(w):
    s = longest(w, STEP4)
    if s is None:
        return w, rec('4', w, None, None, '', False, w)
    stem = w[:len(w) - len(s)]
    if s == 'ion':
        ok = measure(stem) > 1 and stem.endswith(('s', 't'))
        cond = 'm > 1 and (*S or *T)'
    else:
        ok = measure(stem) > 1
        cond = 'm > 1'
    out = stem if ok else w
    return out, rec('4', w, s, '', cond, ok, out)


def step5a(w):
    if not w.endswith('e'):
        return w, rec('5a', w, None, None, '', False, w)
    stem = w[:-1]
    m = measure(stem)
    ok = m > 1 or (m == 1 and not ends_cvc(stem))
    out = stem if ok else w
    return out, rec('5a', w, 'e', '', 'm > 1, or m = 1 and not *o', ok, out)


def step5b(w):
    if not w.endswith('ll'):
        return w, rec('5b', w, None, None, '', False, w)
    ok = measure(w) > 1
    out = w[:-1] if ok else w
    r = rec('5b', w, '', '', 'm > 1 and *d and *L', ok, out)
    r['stem'] = w
    r['m'] = measure(w)
    return out, r


def trace(word):
    w = word.lower()
    steps = []
    for f in (step1a, step1b, step1c,
              lambda x: table_step('2', x, STEP2, 0),
              lambda x: table_step('3', x, STEP3, 0),
              step4, step5a, step5b):
        w, r = f(w)
        steps.append(r)
    return w, steps


def stem(word):
    return trace(word)[0]


if __name__ == '__main__':
    import sys
    for word in sys.argv[1:] or ['generalizations', 'hopefulness', 'relational', 'conditional', 'hopping',
                                 'replacement', 'cement', 'university', 'univers', 'agreed', 'feed', 'filing']:
        out, steps = trace(word)
        print(word, '->', out, '| cv', cv(word.lower()), 'm', measure(word.lower()))
        for r in steps:
            if r['suffix'] is not None:
                print(f"   {r['step']:3s} suffix {r['suffix']!r:10} stem {r['stem']!r:16} m={r['m']} "
                      f"[{r['cond']}] {'FIRES' if r['fired'] else 'no'} -> {r['out']} {r['note']}")
