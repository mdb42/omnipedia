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
    assert [(r['step'], r['suffix'], r['stem'], r['m'], r['fired']) for r in trace('sensibilities')[1] if r['step'] == '4'] \
        == [('4', 'ible', 'sens', 1, False)]

    # -- further claims of the page (Dec 2026)
    # the measure: Porter's examples, the labeled table, and the y rule
    for ws, m in ((('tr', 'ee', 'tree', 'y', 'by', ''), 0), (('trouble', 'oats', 'trees', 'ivy'), 1),
                  (('troubles', 'private', 'oaten', 'orrery'), 2)):
        for w in ws:
            assert measure(w) == m, (w, measure(w))
    for w, labels, m in (('tree', 'CCVV', 0), ('by', 'CV', 0), ('ivy', 'VCV', 1), ('happy', 'CVCCV', 1),
                         ('trouble', 'CCVVCCV', 1), ('troubles', 'CCVVCCVC', 2), ('orrery', 'VCCVCV', 2),
                         ('syzygy', 'CVCVCV', 2), ('generalization', 'CVCVCVCVCVCVVC', 6)):
        assert (cv(w), measure(w)) == (labels, m), (w, cv(w), measure(w))
    assert cv('toy') == 'CVC'                                       # consonants t and y
    # telling a suffix from the end of a stem
    assert stem('airliner') == 'airlin' and measure('airlin') == 2
    assert stem('wander') == 'wander' and stem('sander') == 'sander' and stem('warmer') == 'warmer'
    assert measure('wand') == measure('sand') == measure('warm') == 1
    assert stem('sand') != stem('sander') and stem('wand') != stem('wander')
    assert stem('argument') == 'argument' and stem('agreement') == 'agreement'
    assert measure('argu') == 1 and measure('argum') == 2
    assert {stem(w) for w in ('connect', 'connected', 'connecting', 'connection', 'connections')} == {'connect'}
    # step 1a, 1b (with the cleanup rules) and 1c, rule by rule
    for w, out in (('caresses', 'caress'), ('ponies', 'poni'), ('ties', 'ti'), ('caress', 'caress'), ('cats', 'cat')):
        assert step1a(w)[0] == out, (w, step1a(w)[0])
    for w, out in (('feed', 'feed'), ('agreed', 'agree'), ('plastered', 'plaster'), ('bled', 'bled'),
                   ('motoring', 'motor'), ('sing', 'sing'), ('conflated', 'conflate'), ('troubled', 'trouble'),
                   ('sized', 'size'), ('hopping', 'hop'), ('tanned', 'tan'), ('falling', 'fall'), ('hissing', 'hiss'),
                   ('fizzed', 'fizz'), ('failing', 'fail'), ('filing', 'file')):
        assert step1b(w)[0] == out, (w, step1b(w)[0])
    assert step1c('happy')[0] == 'happi' and step1c('sky')[0] == 'sky' and step1c('differently')[0] == 'differentli'
    # step 2, 3 and 4 examples, each rule alone
    for w, out in (('relational', 'relate'), ('conditional', 'condition'), ('valenci', 'valence'),
                   ('hesitanci', 'hesitance'), ('digitizer', 'digitize'), ('conformabli', 'conformable'),
                   ('radicalli', 'radical'), ('differentli', 'different'), ('vileli', 'vile'),
                   ('analogousli', 'analogous'), ('vietnamization', 'vietnamize'), ('predication', 'predicate'),
                   ('operator', 'operate'), ('feudalism', 'feudal'), ('decisiveness', 'decisive'),
                   ('hopefulness', 'hopeful'), ('callousness', 'callous'), ('formaliti', 'formal'),
                   ('sensitiviti', 'sensitive'), ('sensibiliti', 'sensible')):
        assert table_step('2', w, STEP2, 0)[0] == out, (w, table_step('2', w, STEP2, 0)[0])
    assert table_step('2', 'rational', STEP2, 0)[1]['suffix'] == 'ational' and measure('r') == 0
    assert table_step('2', 'rational', STEP2, 0)[0] == 'rational' and stem('rational') == 'ration'
    for w, out in (('triplicate', 'triplic'), ('formative', 'form'), ('formalize', 'formal'),
                   ('electriciti', 'electric'), ('electrical', 'electric'), ('hopeful', 'hope'), ('goodness', 'good')):
        assert table_step('3', w, STEP3, 0)[0] == out, (w, table_step('3', w, STEP3, 0)[0])
    for w, out in (('revival', 'reviv'), ('allowance', 'allow'), ('inference', 'infer'), ('airliner', 'airlin'),
                   ('gyroscopic', 'gyroscop'), ('adjustable', 'adjust'), ('defensible', 'defens'),
                   ('irritant', 'irrit'), ('replacement', 'replac'), ('adjustment', 'adjust'),
                   ('dependent', 'depend'), ('adoption', 'adopt'), ('homologou', 'homolog'),
                   ('communism', 'commun'), ('activate', 'activ'), ('angulariti', 'angular'),
                   ('homologous', 'homolog'), ('effective', 'effect'), ('bowdlerize', 'bowdler'), ('cement', 'cement')):
        assert step4(w)[0] == out, (w, step4(w)[0])
    assert measure('replac') == 2 and measure('c') == 0 and step4('cement')[1]['suffix'] == 'ement'
    # lists A and B: -ate kept (stem of measure 1) and removed
    for w in ('relate', 'probate', 'conflate', 'pirate', 'prelate'):
        assert step4(w)[0] == w and measure(w[:-3]) == 1, w
    for w in ('derivate', 'activate', 'demonstrate', 'necessitate', 'renovate'):
        assert step4(w)[0] == w[:-3], w
    for a, b in (('derivate', 'derive'), ('activate', 'active'), ('demonstrate', 'demonstrable'),
                 ('necessitate', 'necessitous')):
        assert stem(a) == stem(b), (a, b, stem(a), stem(b))
    assert stem('archprelate') == 'archprel' and measure('archprel') == 2 and stem('prelate') == 'prelat'
    # step 5
    assert step5a('probate')[0] == 'probat' and step5a('rate')[0] == 'rate' and step5a('cease')[0] == 'ceas'
    assert step5b('controll')[0] == 'control' and step5b('roll')[0] == 'roll'
    # the worked traces
    assert fired('warms') == [('1a', 's', 'warm', 1, 'warm')] and fired('warming') == [('1b', 'ing', 'warm', 1, 'warm')]
    assert fired('warmer') == [] and fired('declining') == [('1b', 'ing', 'declin', 2, 'declin')]
    assert fired('climate') == [('5a', 'e', 'climat', 2, 'climat')] and measure('clim') == 1
    assert fired('ice') == [('5a', 'e', 'ic', 1, 'ic')]
    assert fired('generalizations') == [('1a', 's', 'generalization', 6, 'generalization'),
                                        ('2', 'ization', 'general', 3, 'generalize'),
                                        ('3', 'alize', 'gener', 2, 'general'), ('4', 'al', 'gener', 2, 'gener')]
    assert fired('oscillators') == [('1a', 's', 'oscillator', 4, 'oscillator'), ('2', 'ator', 'oscill', 2, 'oscillate'),
                                    ('4', 'ate', 'oscill', 2, 'oscill'), ('5b', '', 'oscill', 2, 'oscil')]
    assert fired('generous') == [('1a', 's', 'generou', 2, 'generou'), ('4', 'ou', 'gener', 2, 'gener')]
    assert fired('hopefulness') == [('1a', 'ss', 'hopefulne', 3, 'hopefulness'),   # the identity rule
                                    ('2', 'fulness', 'hope', 1, 'hopeful'), ('3', 'ful', 'hope', 1, 'hope')]
    assert stem('hopefulness') == 'hope' and measure('hop') == 1 and ends_cvc('hop')
    assert fired('relational') == [('2', 'ational', 'rel', 1, 'relate'), ('5a', 'e', 'relat', 2, 'relat')]
    assert fired('conditional') == [('2', 'tional', 'condi', 1, 'condition'), ('4', 'ion', 'condit', 2, 'condit')]
    assert stem('condition') == 'condit'
    assert fired('rating') == [('1b', 'ing', 'rat', 1, 'rate')] and measure('r') == 0
    assert stem('hopping') == stem('hop') == stem('hops') == 'hop'
    assert fired('agreed') == [('1b', 'eed', 'agr', 1, 'agree'), ('5a', 'e', 'agre', 1, 'agre')]
    assert fired('feed') == [] and [(r['suffix'], r['m']) for r in trace('feed')[1] if r['step'] == '1b'] == [('eed', 0)]
    assert fired('controlling') == [('1b', 'ing', 'controll', 2, 'controll'), ('5b', '', 'controll', 2, 'control')]
    assert stem('falling') == stem('fall') == 'fall'
    # what the rules get wrong, and the stems named in the text
    named = {'general': 'gener', 'generous': 'gener', 'generic': 'gener', 'generalization': 'gener',
             'organization': 'organ', 'organ': 'organ', 'execute': 'execut', 'executive': 'execut',
             'operate': 'oper', 'operating': 'oper', 'operates': 'oper', 'operation': 'oper', 'operative': 'oper',
             'operatives': 'oper', 'operational': 'oper', 'news': 'new', 'was': 'wa', 'gas': 'ga', 'has': 'ha',
             'ties': 'ti', 'ice': 'ic', 'relate': 'relat', 'relativity': 'rel', 'rational': 'ration',
             'archaeology': 'archaeologi', 'archaeological': 'archaeolog', 'possibly': 'possibli',
             'possible': 'possibl', 'archprelate': 'archprel', 'prelate': 'prelat', 'policy': 'polici',
             'police': 'polic', 'probate': 'probat', 'probe': 'probe', 'dying': 'dy', 'skies': 'ski', 'they': 'thei',
             'may': 'mai', 'today': 'todai', 'controlling': 'control', 'replacement': 'replac', 'cement': 'cement',
             'ponies': 'poni', 'pony': 'poni', 'is': 'i', 'as': 'a'}
    for w, s in named.items():
        assert stem(w) == site_porter.stem(w) == s, (w, stem(w), site_porter.stem(w))
    # stemming a stem: the restem table and the longest chain
    for w, s1, s2 in (('increase', 'increas', 'increa'), ('because', 'becaus', 'becau'), ('japanese', 'japanes', 'japan'),
                      ('financial', 'financi', 'financ'), ('agreed', 'agre', 'agr'), ('proposal', 'propos', 'propo'),
                      ('use', 'us', 'u'), ('university', 'univers', 'univ')):
        assert (stem(w), stem(stem(w))) == (s1, s2), (w, stem(w), stem(stem(w)))
    chain = ['rapeseeed']
    for _ in range(5):
        chain.append(stem(chain[-1]))
    assert chain == ['rapeseeed', 'rapesee', 'rapese', 'rapes', 'rape', 'rape']
    assert fired('univers') == [('1a', 's', 'univer', 3, 'univer'), ('4', 'er', 'univ', 2, 'univ')]
    # NLTK: the original mode agrees; the default mode and Snowball differ as the page says
    from nltk.stem import PorterStemmer, SnowballStemmer
    nltk_orig = PorterStemmer(mode=PorterStemmer.ORIGINAL_ALGORITHM).stem
    nltk_default = PorterStemmer().stem
    snowball = SnowballStemmer('english').stem
    for w, s in named.items():
        assert nltk_orig(w) == s, (w, nltk_orig(w))
    for w, orig, default in (('dying', 'dy', 'die'), ('skies', 'ski', 'sky'), ('news', 'new', 'news'), ('ice', 'ic', 'ice'),
                             ('is', 'i', 'is'), ('they', 'thei', 'they'), ('may', 'mai', 'may'),
                             ('today', 'todai', 'today')):
        assert (nltk_orig(w), nltk_default(w)) == (orig, default), (w, nltk_orig(w), nltk_default(w))
    assert snowball('university') == snowball('universe') == 'univers'
    assert snowball('relate') == snowball('relativity') == 'relat'
    assert (snowball('dying'), snowball('was'), snowball('has')) == ('die', 'was', 'has')
    print("reference-pass checks ok")
