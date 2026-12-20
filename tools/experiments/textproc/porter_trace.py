"""The Porter (1980) stemmer with a step-by-step trace, for the wiki article
"The Porter Stemmer" (/library/porter-stemmer) and its demo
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

    print('\n== Reference pass (Nov 2026)')
    import itertools
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'app'))
    import porter as site_porter  # app/porter.py, the site's own implementation

    def fired(word):
        return [(r['step'], r['suffix'], r['stem'], r['m'], r['out']) for r in trace(word)[1] if r['fired']]

    # appending one letter never lowers the measure and raises it by at most one
    # (checked on every string of up to 7 letters over a consonant, a vowel and y)
    for k in range(0, 7):
        for w in map(''.join, itertools.product('bay', repeat=k)):
            for c in 'bay':
                assert measure(w) <= measure(w + c) <= measure(w) + 1
    assert (measure('trouble'), measure('troubles')) == (1, 2) and measure('warm') == 1 and cv('warm') == 'CVCC'

    # the *o condition excludes a final w, x or y
    assert ends_cvc('hop') and ends_cvc('wil') and ends_cvc('fil')
    assert not ends_cvc('snow') and not ends_cvc('box') and not ends_cvc('tray')
    assert (cv('snow'), cv('box'), cv('tray')) == ('CCVC', 'CVC', 'CCVC')
    assert stem('snowing') == 'snow' and stem('boxing') == 'box' and stem('filing') == 'file' and stem('hoping') == 'hope'
    assert stem('playing') == 'plai'

    # answers stated in the text
    assert stem('rating') == 'rate' and stem('declining') == 'declin' and measure('declin') == 2
    assert stem('warmer') == 'warmer' and stem('warming') == 'warm' and stem('ice') == 'ic' and stem('climate') == 'climat'
    assert stem('university') == 'univers' and stem('univers') == 'univ'
    # the published algorithm (and the site's implementation of it) strips the s of two-letter words;
    # Porter's reference programs leave words of one or two letters alone
    for w, s in (('is', 'i'), ('as', 'a'), ('us', 'u'), ('a', 'a'), ('i', 'i')):
        assert stem(w) == site_porter.stem(w) == s

    # new traces: step 1c feeding step 2, and step 3 feeding step 4
    assert fired('happiness') == [('1a', 'ss', 'happine', 2, 'happiness'), ('3', 'ness', 'happi', 1, 'happi')]
    assert fired('formality') == [('1c', 'y', 'formalit', 3, 'formaliti'), ('2', 'aliti', 'form', 1, 'formal')]
    assert measure('form') == 1 and stem('formality') == 'formal' and stem('formal') == 'formal'
    assert fired('electrical') == [('3', 'ical', 'electr', 2, 'electric'), ('4', 'ic', 'electr', 2, 'electr')]
    assert stem('electricity') == 'electr' and stem('happy') == 'happi'
    assert (len(STEP2), len(STEP3), len(STEP4)) == (20, 7, 19)       # 27 rules in steps 2 and 3; 4+8+1 in step 1, 3 in step 5

    print('\n== Worked problems')
    # 1. measures
    for w, labels, m in (('private', 'CCVCVCV', 2), ('oaten', 'VVCVC', 2), ('yes', 'CVC', 1), ('crying', 'CCVVCC', 1),
                         ('arctic', 'VCCCVC', 2), ('seabird', 'CVVCVCC', 2)):
        assert (cv(w), measure(w)) == (labels, m), (w, cv(w), measure(w))
    # 2. Exercise 2.4 of Manning, Raghavan and Schütze (2008): the step 1a rule group
    assert [stem1 for stem1 in (step1a('circus')[0], step1a('canaries')[0], step1a('boss')[0])] == \
        ['circu', 'canari', 'boss']
    assert step1a('caress')[0] == 'caress' and step1a('ponies')[0] == 'poni' and step1a('pony')[0] == 'pony'
    assert step1c('pony')[0] == 'poni' and stem('pony') == stem('ponies') == 'poni'
    # 3. Exercise 2.3: pairs that the stemmer conflates
    for a, b, s in (('abandon', 'abandonment', 'abandon'), ('absorbency', 'absorbent', 'absorb'),
                    ('marketing', 'markets', 'market'), ('university', 'universe', 'univers'),
                    ('volume', 'volumes', 'volum')):
        assert stem(a) == stem(b) == s == site_porter.stem(a) == site_porter.stem(b)
    assert fired('absorbency') == [('1c', 'y', 'absorbenc', 3, 'absorbenci'), ('2', 'enci', 'absorb', 2, 'absorbence'),
                                   ('4', 'ence', 'absorb', 2, 'absorb')]
    assert fired('abandonment') == [('4', 'ment', 'abandon', 3, 'abandon')]
    # 4. a full trace: sensibilities
    print('sensibilities', fired('sensibilities'))
    assert fired('sensibilities') == [('1a', 'ies', 'sensibilit', 4, 'sensibiliti'), ('2', 'biliti', 'sensi', 1, 'sensible'),
                                      ('5a', 'e', 'sensibl', 2, 'sensibl')]
    assert measure('sens') == 1 and stem('sensibilities') == stem('sensible') == 'sensibl' == site_porter.stem('sensibilities')
    assert stem('sensibl') == 'sensibl' and cv('sensibl') == 'CVCCVCC' and measure('sensibl') == 2
    print("reference-pass checks ok")
