"""Term-weighting constraints checked on the vector space weighting schemes
(/library/term-weighting-constraints).

The constraints are those of Fang, Tao and Zhai (SIGIR 2004): TFC1, TFC2, the property the
paper derives from TFC2 (named TFC3 in Fang, Tao and Zhai, ACM TOIS 2011), TDC, LNC1, LNC2 and
TF-LNC; the relaxed TDC of the 2011 article; and the three constraints of Fang and Zhai
(SIGIR 2005). Five scoring functions defined in the Vector Space Model articles are tested:

    raw      ntn.bnn   sum over query terms of tf x idf            (tf-idf)
    log      ltn.bnn   sum of (1 + log10 tf) x idf                  (tf-idf-variants, "sublinear")
    ntc      ntc.ntc   cosine-normalized tf-idf document vector     (cosine-similarity)
    lnc      lnc.ltc   cosine-normalized (1 + log10 tf) vector      (tf-idf-variants)
    pivoted  pivoted lnc: divide by (1 - s) p + s |V(d)| instead     (tf-idf-variants)

Every query term occurs once in the query, and the query's own normalization is a positive
constant, so it is left out. IDF values are constants taken from the running example
(0.125, 0.301, 0.602); a term with IDF 0 is excluded, since it adds nothing to any score.

Part 1 evaluates explicit cases (the ones printed in the article) with asserts, including
the constraints as printed where they leave the non-query words free, and pivoted
normalization on long documents (added after the independent review).
Part 2 is a seeded random search: for every (scheme, constraint, reading) it draws 20,000
instances and counts violations and ties, then asserts that the verdict table of the article
agrees: a "holds" cell has no violation or tie, a "ties" cell no violation, a "fails" cell at
least one violation. Half the documents are short (up to four other terms) and half are
long (up to 60 other terms, query-term counts up to 120). A search can refute a verdict, not
prove one: every "holds" in the article has a proof there.
Part 3 evaluates the bound on the slope s that the 2004 paper derives from LNC2 for the
pivoted normalization formula it analyzes (with |d2| = avdl).

Run:  python weighting_constraints.py        (about a minute; seed 790)
"""
import math
import random

from running_example import DOCS, lnc_lengths

SEED = 790
TRIALS = 20_000
EPS = 1e-12
IDFS = (math.log10(4 / 3), math.log10(2), math.log10(4))        # 0.125, 0.301, 0.602
PIVOT = sum(lnc_lengths().values()) / len(DOCS)                  # mean lnc length, 2.310


def lw(c):
    return 1 + math.log10(c) if c > 0 else 0.0


def raw(d, q, idf):
    return sum(d.get(t, 0) * idf[t] for t in q)


def log(d, q, idf):
    return sum(lw(d.get(t, 0)) * idf[t] for t in q)


def ntc(d, q, idf):
    n = math.sqrt(sum((c * idf[t]) ** 2 for t, c in d.items()))
    return sum(idf[t] * d.get(t, 0) * idf[t] for t in q) / n if n else 0.0


def lnc(d, q, idf):
    n = math.sqrt(sum(lw(c) ** 2 for c in d.values()))
    return sum(idf[t] * lw(d.get(t, 0)) for t in q) / n if n else 0.0


def pivoted(s, p=PIVOT):
    def f(d, q, idf):
        n = math.sqrt(sum(lw(c) ** 2 for c in d.values()))
        return sum(idf[t] * lw(d.get(t, 0)) for t in q) / ((1 - s) * p + s * n)
    f.__name__ = f'pivoted s={s}'
    return f


SCHEMES = {'raw': raw, 'log': log, 'ntc': ntc, 'lnc': lnc,
           'piv.25': pivoted(0.25), 'piv.50': pivoted(0.5), 'piv.75': pivoted(0.75)}


def clean(d):
    return {t: c for t, c in d.items() if c > 0}


def tokens(d):
    return sum(d.values())


# ---------------------------------------------------------------- instance generators
# Each returns (query, idf, documents, check) where check(scores) is 'ok', 'tie' or 'viol'.

def strict_gt(a, b):
    return 'ok' if a > b + EPS else ('tie' if abs(a - b) <= EPS else 'viol')


def weak_ge(a, b):
    return 'ok' if a >= b - EPS else 'viol'


N_REST = 60                                    # distinct non-query terms available to a document
REST_TERMS = [f'x{i}' for i in range(N_REST)]


def rand_idf(rng, terms):
    """IDF for the named (query) terms and for every possible non-query term."""
    return {t: rng.choice(IDFS) for t in list(terms) + REST_TERMS}


def qcount(rng, lo):
    """Count of a query term: usually small, in two draws of five up to 120."""
    return rng.randint(lo, 8) if rng.random() < 0.6 else rng.randint(max(lo, 1), 120)


def rand_rest(rng, min_tokens=0):
    """The non-query part of a document. Half the draws are short (1 to 4 terms, counts 0 to
    6). Half are long: 5 to 60 distinct terms, four in five of them once and the rest 2 to
    100 times. The first version of the search drew only short documents and so missed the
    violations of LNC2 by pivoted normalization at small slopes."""
    while True:
        if rng.random() < 0.5:
            d = {f'x{i}': rng.randint(0, 6) for i in range(rng.randint(1, 4))}
        else:
            d = {t: (1 if rng.random() < 0.8 else rng.randint(2, 100))
                 for t in rng.sample(REST_TERMS, rng.randint(5, N_REST))}
        d = clean(d)
        if tokens(d) >= min_tokens:
            return d


def fill(rng, k):
    """k non-query tokens, spread over 6 or over all 60 terms."""
    pool = 6 if rng.random() < 0.5 else N_REST
    d = {}
    for _ in range(k):
        t = f'x{rng.randint(0, pool - 1)}'
        d[t] = d.get(t, 0) + 1
    return d


def move_to(rng, d, w, j):
    """Replace j occurrences of non-query terms of d by occurrences of w."""
    d = dict(d)
    for _ in range(j):
        t = rng.choice([x for x in d if x != w and d[x] > 0])
        d[t] -= 1
        d[w] = d.get(w, 0) + 1
    return clean(d)


def gen_tfc1_literal(rng):
    """Equal token length, c(w, d1) > c(w, d2), everything else free."""
    n = rng.randint(3, 20) if rng.random() < 0.5 else rng.randint(21, 150)
    c2 = rng.randint(0, n - 1)
    c1 = rng.randint(c2 + 1, n)
    d1, d2 = fill(rng, n - c1), fill(rng, n - c2)
    d1['w'], d2['w'] = c1, c2
    return ['w'], rand_idf(rng, ['w']), [clean(d1), clean(d2)], lambda s: strict_gt(s[0], s[1])


def gen_tfc1_replace(rng):
    d2 = rand_rest(rng, min_tokens=1)
    rest = tokens(d2)
    d2['w'] = qcount(rng, 0)
    d2 = clean(d2)
    d1 = move_to(rng, d2, 'w', rng.randint(1, min(rest, 30)))
    return ['w'], rand_idf(rng, ['w']), [d1, d2], lambda s: strict_gt(s[0], s[1])


def gen_tfc2_replace(rng):
    d1 = rand_rest(rng, min_tokens=2)
    d1['w'] = qcount(rng, 1)
    d2 = move_to(rng, d1, 'w', 1)
    d3 = move_to(rng, d2, 'w', 1)
    return ['w'], rand_idf(rng, ['w']), [d1, d2, d3], lambda s: strict_gt(s[1] - s[0], s[2] - s[1])


def gen_tfc3(rng):
    rest = rand_rest(rng)
    a, b = qcount(rng, 1), qcount(rng, 1)
    d1 = dict(rest, w1=a + b)
    d2 = dict(rest, w1=a, w2=b)
    idf = rand_idf(rng, [])
    idf['w1'] = idf['w2'] = rng.choice(IDFS)
    return ['w1', 'w2'], idf, [d1, d2], lambda s: strict_gt(s[1], s[0])


def gen_tdc04(rng):
    rest = rand_rest(rng)
    total = qcount(rng, 1)
    c12 = rng.randint(0, total)
    c11 = rng.randint(c12, total)
    d1 = clean(dict(rest, w1=c11, w2=total - c11))
    d2 = clean(dict(rest, w1=c12, w2=total - c12))
    idf = rand_idf(rng, [])
    i1, i2 = sorted((rng.choice(IDFS), rng.choice(IDFS)), reverse=True)
    idf['w1'], idf['w2'] = i1, i2
    return ['w1', 'w2'], idf, [d1, d2], lambda s: weak_ge(s[0], s[1])


def gen_tdc11_literal(rng):
    d = clean(dict(rand_rest(rng), w1=qcount(rng, 0), w2=qcount(rng, 0)))
    k = rng.randint(1, 3)
    idf = rand_idf(rng, [])
    i2, i1 = sorted(rng.sample(IDFS, 2))
    idf['w1'], idf['w2'] = i1, i2
    da = dict(d, w1=d.get('w1', 0) + k)
    db = dict(d, w2=d.get('w2', 0) + k)
    return ['w1', 'w2'], idf, [da, db], lambda s: strict_gt(s[0], s[1])


def gen_tdc11_derived(rng):
    c1 = qcount(rng, 1)
    c2 = c1 + (0 if rng.random() < 0.3 else qcount(rng, 0))
    d = dict(rand_rest(rng), w1=c1, w2=c2)
    idf = rand_idf(rng, [])
    i2, i1 = sorted(rng.sample(IDFS, 2))
    idf['w1'], idf['w2'] = i1, i2
    da = dict(d, w1=c1 + 1)
    db = dict(d, w2=c2 + 1)
    return ['w1', 'w2'], idf, [da, db], lambda s: strict_gt(s[0], s[1])


def gen_lnc1(rng, strict=False):
    """LNC1 in its 2011 form: one non-query occurrence added, every other count equal."""
    d1 = clean(dict(rand_rest(rng), w1=qcount(rng, 0), w2=qcount(rng, 0)))
    t = rng.choice(REST_TERMS)
    d2 = dict(d1)
    d2[t] = d2.get(t, 0) + 1
    idf = rand_idf(rng, ['w1', 'w2'])
    if strict:
        return ['w1', 'w2'], idf, [d1, d2], lambda s: strict_gt(s[0], s[1])
    return ['w1', 'w2'], idf, [d1, d2], lambda s: weak_ge(s[0], s[1])


def gen_lnc1_2004(rng):
    """LNC1 as printed in 2004: the query terms' counts are equal and one non-query word has
    one more occurrence in d2; the other non-query words are not constrained."""
    qpart = clean({'w1': qcount(rng, 0), 'w2': qcount(rng, 0)})
    wp = rng.choice(REST_TERMS)
    c = rng.randint(0, 5)
    r1 = {t: v for t, v in rand_rest(rng).items() if t != wp}
    r2 = {t: v for t, v in rand_rest(rng).items() if t != wp}
    d1 = clean(dict(r1, **qpart, **{wp: c}))
    d2 = clean(dict(r2, **qpart, **{wp: c + 1}))
    return ['w1', 'w2'], rand_idf(rng, ['w1', 'w2']), [d1, d2], lambda s: weak_ge(s[0], s[1])


def gen_lnc1_strict(rng):
    """Constraint 2 of Fang and Zhai (2005), for documents that contain a query term."""
    q, idf, docs, check = gen_lnc1(rng, strict=True)
    if not (docs[0].get('w1') or docs[0].get('w2')):
        docs[0]['w1'] = docs[1]['w1'] = 1
    return q, idf, docs, check


def gen_lnc2(rng):
    d2 = clean(dict(rand_rest(rng), w1=qcount(rng, 1), w2=qcount(rng, 0)))
    k = rng.randint(2, 4)
    d1 = {t: k * c for t, c in d2.items()}
    return ['w1', 'w2'], rand_idf(rng, ['w1', 'w2']), [d1, d2], lambda s: weak_ge(s[0], s[1])


def gen_lnc2_short(rng):
    """LNC2 on short documents only (at most four other terms, counts up to 8), the kind
    the first version of the search drew."""
    rest = clean({f'x{i}': rng.randint(0, 6) for i in range(rng.randint(1, 4))})
    d2 = clean(dict(rest, w1=rng.randint(1, 8), w2=rng.randint(0, 8)))
    k = rng.randint(2, 4)
    d1 = {t: k * c for t, c in d2.items()}
    return ['w1', 'w2'], rand_idf(rng, ['w1', 'w2']), [d1, d2], lambda s: weak_ge(s[0], s[1])


def gen_tflnc(rng):
    """TF-LNC like for like: d1 is d2 with occurrences of w added and nothing else changed.
    One draw in ten is a document that consists of w alone."""
    if rng.random() < 0.1:
        d2 = {'w': qcount(rng, 1)}
    else:
        d2 = clean(dict(rand_rest(rng, min_tokens=1), w=qcount(rng, 0)))
    d1 = dict(d2, w=d2.get('w', 0) + rng.randint(1, 4))
    return ['w'], rand_idf(rng, ['w']), [d1, d2], lambda s: strict_gt(s[0], s[1])


def gen_tflnc_printed(rng):
    """TF-LNC as printed: c(w, d1) > c(w, d2) and |d1| = |d2| + c(w, d1) - c(w, d2); the
    non-query tokens are equal in number but otherwise free."""
    k = rng.randint(1, 20) if rng.random() < 0.5 else rng.randint(21, 150)
    c2 = qcount(rng, 0)
    c1 = c2 + rng.randint(1, 4)
    d1, d2 = fill(rng, k), fill(rng, k)
    d1['w'], d2['w'] = c1, c2
    d1, d2 = clean(d1), clean(d2)
    assert tokens(d1) == tokens(d2) + c1 - c2
    return ['w'], rand_idf(rng, ['w']), [d1, d2], lambda s: strict_gt(s[0], s[1])


def gen_grow_concave(rng):
    """Constraint 3 of Fang and Zhai (2005): adding w to D raises the score by more than
    adding it to D + {w}. D contains w; one draw in ten is a document of w alone."""
    if rng.random() < 0.1:
        d1 = {'w': qcount(rng, 1)}
    else:
        d1 = clean(dict(rand_rest(rng, min_tokens=1), w=qcount(rng, 1)))
    d2 = dict(d1, w=d1['w'] + 1)
    d3 = dict(d1, w=d1['w'] + 2)
    return ['w'], rand_idf(rng, ['w']), [d1, d2, d3], lambda s: strict_gt(s[1] - s[0], s[2] - s[1])


GENERATORS = {
    'TFC1 as printed': gen_tfc1_literal,
    'TFC1 by replacement': gen_tfc1_replace,
    'TFC2 by replacement': gen_tfc2_replace,
    'TFC3': gen_tfc3,
    'TDC 2004': gen_tdc04,
    'TDC 2011 as printed': gen_tdc11_literal,
    'TDC 2011 derived': gen_tdc11_derived,
    'LNC1 as printed (2004)': gen_lnc1_2004,
    'LNC1 (2011 form)': gen_lnc1,
    'LNC1 strict (2005 C2)': gen_lnc1_strict,
    'LNC2': gen_lnc2,
    'LNC2, short documents only': gen_lnc2_short,
    'TF-LNC as printed': gen_tflnc_printed,
    'TF-LNC like for like': gen_tflnc,
    'growing document (2005 C3)': gen_grow_concave,
}

# The article's verdicts, asserted against the search. 'holds': no violation and no tie in
# the generator's cases; 'ties': never violated, but equality occurs (a strict constraint
# then fails by a tie in those cases, which the article names); 'fails': violated in at
# least one case; None: no claim is made in the article (the result is only printed).
H, T, F_ = 'holds', 'ties', 'fails'
VERDICTS = {
    #                              raw  log  ntc  lnc  piv.25 piv.50 piv.75
    'TFC1 as printed':            (H,   H,   F_,  F_,  F_,    F_,    F_),
    'TFC1 by replacement':        (H,   H,   H,   H,   H,     H,     H),
    'TFC2 by replacement':        (T,   H,   F_,  F_,  F_,    F_,    F_),
    'TFC3':                       (T,   H,   H,   H,   H,     H,     H),
    'TDC 2004':                   (H,   F_,  F_,  F_,  F_,    F_,    F_),
    'TDC 2011 as printed':        (H,   F_,  F_,  F_,  F_,    F_,    F_),
    'TDC 2011 derived':           (H,   H,   None, None, None, None, None),
    'LNC1 as printed (2004)':     (H,   H,   F_,  F_,  F_,    F_,    F_),
    'LNC1 (2011 form)':           (H,   H,   H,   H,   H,     H,     H),
    'LNC1 strict (2005 C2)':      (T,   T,   H,   H,   H,     H,     H),
    'LNC2':                       (H,   H,   H,   F_,  F_,    F_,    F_),
    'LNC2, short documents only': (H,   H,   H,   F_,  None,  None,  F_),
    'TF-LNC as printed':          (H,   H,   F_,  F_,  F_,    F_,    F_),
    'TF-LNC like for like':       (H,   H,   T,   T,   H,     H,     H),
    'growing document (2005 C3)': (T,   H,   T,   T,   H,     H,     H),
}


PIVOTED_LNC2_EXPECTED = {'LNC2': [504, 3919, 8402], 'LNC2, short documents only': [0, 0, 100]}


def search():
    print(f'\n## Random search, seed {SEED}, {TRIALS} instances per row; cells are violations/ties')
    names = list(SCHEMES)
    print('constraint'.ljust(28), *[n.rjust(11) for n in names])
    results = {}
    for cname, gen in GENERATORS.items():
        rng = random.Random(f'{SEED}:{cname}')
        counts = {n: {'ok': 0, 'tie': 0, 'viol': 0} for n in names}
        for _ in range(TRIALS):
            q, idf, docs, check = gen(rng)
            for n in names:
                counts[n][check([SCHEMES[n](d, q, idf) for d in docs])] += 1
        results[cname] = counts
        print(cname.ljust(28), *[f"{counts[n]['viol']}/{counts[n]['tie']}".rjust(11) for n in names])
    for cname, row in VERDICTS.items():
        for n, v in zip(names, row):
            c = results[cname][n]
            if v == H:
                assert c['viol'] == 0 and c['tie'] == 0, (cname, n, c)
            elif v == T:
                assert c['viol'] == 0 and c['tie'] > 0, (cname, n, c)
            elif v == F_:
                assert c['viol'] > 0, (cname, n, c)
    # the violation counts quoted in the article for pivoted LNC2
    got = {row: [results[row][n]['viol'] for n in ('piv.25', 'piv.50', 'piv.75')]
           for row in ('LNC2', 'LNC2, short documents only')}
    print('pivoted LNC2 violations at s = 0.25, 0.5, 0.75:', got)
    assert got == PIVOTED_LNC2_EXPECTED, got
    print('verdict table of the article agrees with the search')
    return results


# ---------------------------------------------------------------- explicit cases

def r3(x):
    return round(x, 3)


def explicit():
    print('## Explicit cases (running-example IDFs: best = car = 0.125, insurance = auto = rate = 0.301, loan = 0.602)')
    i_car, i_ins, i_loan = IDFS
    idf = {'best': i_car, 'car': i_car, 'insurance': i_ins, 'auto': i_ins, 'rate': i_ins, 'loan': i_loan}
    idf.update({f'x{i}': i_ins for i in range(30)})
    head = {'car': 1, 'insurance': 1, 'rate': 1}                      # the headline d1
    piv = SCHEMES['piv.75']
    print(f'pivot p = mean lnc length of the running example = {PIVOT:.3f}')
    assert r3(PIVOT) == 2.310

    print('\nTFC1 and TF-LNC, query insurance: the headline, and with one or two more occurrences of insurance')
    q = ['insurance']
    docs = [head, dict(head, insurance=2), dict(head, insurance=3)]
    rows = {n: [f(d, q, idf) for d in docs] for n, f in
            [('raw', raw), ('log', log), ('ntc', ntc), ('lnc', lnc), ('piv.75', piv)]}
    for n, s in rows.items():
        print(f'  {n:7s}', [r3(x) for x in s], 'increments', r3(s[1] - s[0]), r3(s[2] - s[1]))
        assert s[0] < s[1] < s[2]
    assert [r3(x) for x in rows['raw']] == [0.301, 0.602, 0.903]
    assert [r3(x) for x in rows['log']] == [0.301, 0.392, 0.445]
    assert [r3(x) for x in rows['ntc']] == [0.204, 0.265, 0.283]
    assert [r3(x) for x in rows['lnc']] == [0.174, 0.204, 0.217]
    assert [r3(x) for x in rows['piv.75']] == [0.160, 0.194, 0.211]
    # increments: equal for raw, shrinking for the others (the document grows here)
    assert abs((rows['raw'][1] - rows['raw'][0]) - (rows['raw'][2] - rows['raw'][1])) < EPS
    for n in ('log', 'ntc', 'lnc', 'piv.75'):
        assert rows[n][1] - rows[n][0] > rows[n][2] - rows[n][1]

    print('\nTFC1 as stated fails under cosine normalization: 20 tokens each')
    d2 = {'insurance': 1, 'x0': 19}
    d1 = dict({f'x{i}': 1 for i in range(18)}, insurance=2)
    assert tokens(d1) == tokens(d2) == 20
    for n, f in [('raw', raw), ('log', log), ('lnc', lnc), ('piv.75', piv)]:
        a, b = f(d1, q, idf), f(d2, q, idf)
        print(f'  {n:7s} d1 (insurance twice, 18 other words once each) {a:.3f}; '
              f'd2 (insurance once, one other word 19 times) {b:.3f}')
    assert r3(lnc(d1, q, idf)) == 0.088 and r3(lnc(d2, q, idf)) == 0.121
    assert r3(piv(d1, q, idf)) == 0.100 and r3(piv(d2, q, idf)) == 0.123
    assert raw(d1, q, idf) > raw(d2, q, idf) and log(d1, q, idf) > log(d2, q, idf)
    print('  lnc vector lengths:', r3(math.sqrt(lw(2) ** 2 + 18)), r3(math.sqrt(1 + lw(19) ** 2)),
          '; lnc weight of a word 19 times: 1 + log10 19 =', f'{lw(19):.3f}')
    assert f'{lw(19):.3f}' == '2.279'
    assert r3(math.sqrt(lw(2) ** 2 + 18)) == 4.438 and r3(math.sqrt(1 + lw(19) ** 2)) == 2.489
    # ntc: the opposite arrangement defeats it
    e2 = dict({f'x{i}': 1 for i in range(19)}, insurance=1)
    e1 = {'insurance': 2, 'x0': 18}
    print(f'  ntc     e1 (insurance twice, one other word 18 times) {ntc(e1, q, idf):.3f}; '
          f'e2 (insurance once, 19 other words once each) {ntc(e2, q, idf):.3f}')
    assert r3(ntc(e1, q, idf)) == 0.033 and r3(ntc(e2, q, idf)) == 0.067

    print('\nTFC2 by replacement fails under normalization')
    chain = [{'insurance': 2, 'rate': 2}, {'insurance': 3, 'rate': 1}, {'insurance': 4}]
    for n, f in [('raw', raw), ('log', log), ('lnc', lnc), ('piv.75', piv)]:
        s = [f(d, q, idf) for d in chain]
        print(f'  {n:7s}', [r3(x) for x in s], 'increments', r3(s[1] - s[0]), r3(s[2] - s[1]))
    s = [lnc(d, q, idf) for d in chain]
    assert [r3(x) for x in s] == [0.213, 0.249, 0.301] and s[1] - s[0] < s[2] - s[1]
    s = [piv(d, q, idf) for d in chain]
    assert [r3(x) for x in s] == [0.200, 0.232, 0.271] and s[1] - s[0] < s[2] - s[1]
    s = [log(d, q, idf) for d in chain]
    assert [r3(x) for x in s] == [0.392, 0.445, 0.482] and s[1] - s[0] > s[2] - s[1]
    # the table's rows and rises, in the page's form (three decimals)
    rises = {}
    for n, f in [('raw', raw), ('log', log), ('lnc', lnc), ('piv.75', piv)]:
        v = [f(d, q, idf) for d in chain]
        rises[n] = (f'{v[1] - v[0]:.3f}', f'{v[2] - v[1]:.3f}')
    assert [f'{raw(d, q, idf):.3f}' for d in chain] == ['0.602', '0.903', '1.204']
    assert rises == {'raw': ('0.301', '0.301'), 'log': ('0.053', '0.038'),
                     'lnc': ('0.036', '0.052'), 'piv.75': ('0.032', '0.039')}, rises
    chain_n = [{'insurance': 1, 'rate': 1, 'loan': 100}, {'insurance': 2, 'loan': 100}, {'insurance': 3, 'loan': 99}]
    s = [ntc(d, q, idf) for d in chain_n]
    print('  ntc     x 1000:', [round(1000 * x, 4) for x in s], 'increments x 1000',
          round(1000 * (s[1] - s[0]), 4), round(1000 * (s[2] - s[1]), 4))
    assert s[1] - s[0] < s[2] - s[1]
    assert [round(1000 * x, 3) for x in s] == [1.505, 3.010, 4.561]
    assert [round(x, 5) for x in s] == [0.00151, 0.00301, 0.00456]
    assert (round(s[1] - s[0], 5), round(s[2] - s[1], 5)) == (0.00151, 0.00155)

    print('\nTFC3 and TDC 2004, query best car (equal IDF): car four times against car twice and best twice')
    q2 = ['best', 'car']
    d1 = {'car': 4, 'rate': 1}
    d2 = {'car': 2, 'best': 2, 'rate': 1}
    for n, f in [('raw', raw), ('log', log), ('ntc', ntc), ('lnc', lnc), ('piv.75', piv)]:
        print(f'  {n:7s} concentrated {f(d1, q2, idf):.3f}, spread {f(d2, q2, idf):.3f}')
    assert r3(raw(d1, q2, idf)) == r3(raw(d2, q2, idf)) == 0.500
    assert r3(log(d1, q2, idf)) == 0.200 and r3(log(d2, q2, idf)) == 0.325
    assert r3(ntc(d1, q2, idf)) == 0.107 and r3(ntc(d2, q2, idf)) == 0.135
    assert r3(lnc(d1, q2, idf)) == 0.106 and r3(lnc(d2, q2, idf)) == 0.155
    assert r3(piv(d1, q2, idf)) == 0.100 and r3(piv(d2, q2, idf)) == 0.151
    # the instance satisfies the hypotheses of both TFC3 and TDC 2004, whose conclusions conflict
    assert idf['best'] == idf['car'] and tokens(d1) == tokens(d2)
    assert d1['car'] == d2['car'] + d2['best'] and d1.get('best', 0) == 0          # TFC3: f(d1) < f(d2)
    assert d1['car'] >= d2['car'] and d1['car'] + 0 == d2['car'] + d2['best']        # TDC:  f(d1) >= f(d2)

    print('\nTDC 2004 where the IDFs differ, query car insurance: three query-term occurrences')
    q3 = ['car', 'insurance']
    a = {'insurance': 3, 'rate': 1}
    b = {'insurance': 2, 'car': 1, 'rate': 1}
    for n, f in [('raw', raw), ('log', log), ('ntc', ntc), ('lnc', lnc), ('piv.75', piv)]:
        print(f'  {n:7s} insurance x3: {f(a, q3, idf):.3f}; insurance x2 + car: {f(b, q3, idf):.3f}')
    assert r3(raw(a, q3, idf)) == 0.903 and r3(raw(b, q3, idf)) == 0.727
    assert r3(log(a, q3, idf)) == 0.445 and r3(log(b, q3, idf)) == 0.517
    assert log(a, q3, idf) < log(b, q3, idf) and raw(a, q3, idf) > raw(b, q3, idf)
    assert r3(lnc(a, q3, idf)) == 0.249 and r3(lnc(b, q3, idf)) == 0.269
    assert r3(ntc(a, q3, idf)) == 0.286 and r3(ntc(b, q3, idf)) == 0.288

    # the printed TDC of 2011 on the pivoted formula of the papers: D has w1 ten times;
    # adding w1 gains tf(11) - tf(10), adding a new term w2 gains tf(1) = 1, lengths equal
    def tf2(c):
        return 1 + math.log(1 + math.log(c))
    print(f'  paper formula: tf(10) = {tf2(10):.3f}, tf(11) = {tf2(11):.3f}, gain {tf2(11) - tf2(10):.3f}, '
          f'tf(1) = {tf2(1):.0f}, ratio {1 / (tf2(11) - tf2(10)):.1f}')
    assert r3(tf2(10)) == 2.195 and r3(tf2(11)) == 2.223 and r3(tf2(11) - tf2(10)) == 0.028 and tf2(1) == 1
    assert 35 < 1 / (tf2(11) - tf2(10)) < 36

    print('\nTDC 2011: add one insurance or one car to a document')
    base = {'insurance': 10, 'rate': 1}
    for n, f in [('raw', raw), ('log', log), ('lnc', lnc)]:
        print(f'  {n:7s} base insurance x10: + insurance {f(dict(base, insurance=11), q3, idf):.3f}, '
              f'+ car {f(dict(base, car=1), q3, idf):.3f}')
    assert r3(log(dict(base, insurance=11), q3, idf)) == 0.615
    assert r3(log(dict(base, car=1), q3, idf)) == 0.727
    base2 = {'insurance': 2, 'car': 3, 'rate': 1}
    x, y = log(dict(base2, insurance=3), q3, idf), log(dict(base2, car=4), q3, idf)
    print(f'  log     base insurance x2, car x3: + insurance {x:.3f}, + car {y:.3f}')
    assert r3(x) == 0.629 and r3(y) == 0.592 and x > y

    print('\nLNC1: the headline, and the headline with loan appended; query best car insurance')
    qq = ['best', 'car', 'insurance']
    longer = dict(head, loan=1)
    for n, f in [('raw', raw), ('log', log), ('ntc', ntc), ('lnc', lnc), ('piv.75', piv)]:
        print(f'  {n:7s} {f(head, qq, idf):.3f} -> {f(longer, qq, idf):.3f}')
    assert r3(raw(head, qq, idf)) == r3(raw(longer, qq, idf)) == 0.426
    assert r3(ntc(head, qq, idf)) == 0.239 and r3(ntc(longer, qq, idf)) == 0.142
    assert r3(lnc(head, qq, idf)) == 0.246 and r3(lnc(longer, qq, idf)) == 0.213
    assert r3(piv(head, qq, idf)) == 0.227 and r3(piv(longer, qq, idf)) == 0.205

    print('\nLNC2: a document doubled; query insurance')
    hi = {'insurance': 9, 'rate': 1}
    lo = {'insurance': 1, 'rate': 9}
    for name, d in [('headline', head), ('insurance x9, rate x1', hi), ('insurance x1, rate x9', lo)]:
        dd = {t: 2 * c for t, c in d.items()}
        print(f'  {name}:', {n: (r3(f(d, q, idf)), r3(f(dd, q, idf))) for n, f in
                             [('raw', raw), ('log', log), ('ntc', ntc), ('lnc', lnc), ('piv.75', piv)]})
    dd = {t: 2 * c for t, c in hi.items()}
    assert r3(lnc(hi, q, idf)) == 0.268 and r3(lnc(dd, q, idf)) == 0.261
    assert abs(ntc(hi, q, idf) - ntc(dd, q, idf)) < EPS
    dl = {t: 2 * c for t, c in lo.items()}
    assert r3(lnc(lo, q, idf)) == 0.137 and r3(lnc(dl, q, idf)) == 0.150
    assert abs(lnc(head, q, idf) - lnc({t: 2 * c for t, c in head.items()}, q, idf)) < EPS
    assert f'{lnc(head, q, idf):.3f}' == '0.174'
    # pivoted: f(doubled) >= f(original) iff (1 - s) p (x' - x) >= s (x n' - x' n)
    x, n = lw(9), math.sqrt(lw(9) ** 2 + 1)
    x2, n2 = lw(18), math.sqrt(lw(18) ** 2 + lw(2) ** 2)
    ratio = (x * n2 - x2 * n) / (x2 - x)
    s_max = PIVOT / (PIVOT + ratio)
    print(f'  pivoted, insurance x9 + rate x1 doubled: lengths {n:.3f} -> {n2:.3f}, weights {x:.3f} -> {x2:.3f}; '
          f'holds iff (1 - s) p / s >= {ratio:.3f}, that is s <= {s_max:.3f} at p = {PIVOT:.3f}')
    assert r3(n) == 2.195 and r3(n2) == 2.604 and r3(x) == 1.954 and r3(x2) == 2.255
    assert r3(ratio) == 0.456 and r3(s_max) == 0.835
    for s in (0.75, 0.83, 0.84, 0.9, 1.0):
        f = pivoted(s)
        print(f'    s = {s}: {f(hi, q, idf):.4f} -> {f(dd, q, idf):.4f}')
        assert (f(dd, q, idf) >= f(hi, q, idf)) == (s <= s_max)
    assert (f'{piv(hi, q, idf):.4f}', f'{piv(dd, q, idf):.4f}') == ('0.2645', '0.2683')
    assert (f'{lnc(hi, q, idf):.4f}', f'{lnc(dd, q, idf):.4f}') == ('0.2680', '0.2608')       # s = 1 is lnc
    assert abs(pivoted(1.0)(hi, q, idf) - lnc(hi, q, idf)) < EPS

    print('\nTF-LNC degenerate case: a document that is only the query term')
    for n, f in [('ntc', ntc), ('lnc', lnc), ('piv.75', piv)]:
        print(f'  {n:7s}', r3(f({'insurance': 1}, q, idf)), r3(f({'insurance': 5}, q, idf)))
    assert abs(lnc({'insurance': 1}, q, idf) - lnc({'insurance': 5}, q, idf)) < EPS
    assert piv({'insurance': 5}, q, idf) > piv({'insurance': 1}, q, idf)
    assert (f"{piv({'insurance': 1}, q, idf):.3f}", f"{piv({'insurance': 5}, q, idf):.3f}") == ('0.227', '0.276')


def printed_forms_and_long_documents():
    """Cases added after the independent review: the constraints as printed, where they leave
    the non-query words free, and pivoted normalization on long documents."""
    print('\n## Constraints as printed, and pivoted LNC2 on long documents')
    i_ins = IDFS[1]
    idf = {'insurance': i_ins}
    idf.update({f'x{i}': i_ins for i in range(200)})
    q = ['insurance']
    piv = SCHEMES['piv.75']

    def others(m, start=0):
        return {f'x{i}': 1 for i in range(start, start + m)}

    print('TF-LNC as printed, lnc and pivoted: d2 = insurance once + one word 19 times; d1 = insurance twice + 19 words once')
    d2 = {'insurance': 1, 'x0': 19}
    d1 = dict(others(19), insurance=2)
    assert tokens(d1) == tokens(d2) + 1
    print(f'  lnc {lnc(d2, q, idf):.3f} -> {lnc(d1, q, idf):.3f}; pivoted {piv(d2, q, idf):.3f} -> {piv(d1, q, idf):.3f}')
    assert (r3(lnc(d2, q, idf)), r3(lnc(d1, q, idf))) == (0.121, 0.086)
    assert (r3(piv(d2, q, idf)), r3(piv(d1, q, idf))) == (0.123, 0.098)
    e2 = dict(others(19), insurance=1)
    e1 = {'insurance': 2, 'x0': 19}
    assert tokens(e1) == tokens(e2) + 1
    print(f'  ntc (the opposite arrangement) {ntc(e2, q, idf):.3f} -> {ntc(e1, q, idf):.3f}')
    assert (r3(ntc(e2, q, idf)), r3(ntc(e1, q, idf))) == (0.067, 0.032)
    for f in (raw, log):
        assert f(d1, q, idf) > f(d2, q, idf) and f(e1, q, idf) > f(e2, q, idf)

    print('LNC1 as printed in 2004: d1 = insurance once + 19 words once; d2 = insurance once + the first of those words twice')
    a1 = dict(others(19), insurance=1)
    a2 = {'insurance': 1, 'x0': 2}
    assert a2['x0'] == a1['x0'] + 1 and a2['insurance'] == a1['insurance']
    for n, f in [('ntc', ntc), ('lnc', lnc), ('piv.75', piv)]:
        print(f'  {n:7s} f(d1) = {f(a1, q, idf):.3f}, f(d2) = {f(a2, q, idf):.3f}')
        assert f(a1, q, idf) < f(a2, q, idf)
    assert (r3(ntc(a1, q, idf)), r3(ntc(a2, q, idf))) == (0.067, 0.135)
    assert (r3(lnc(a1, q, idf)), r3(lnc(a2, q, idf))) == (0.067, 0.183)
    assert (r3(piv(a1, q, idf)), r3(piv(a2, q, idf))) == (0.077, 0.166)
    assert raw(a1, q, idf) == raw(a2, q, idf) and log(a1, q, idf) == log(a2, q, idf)

    print('growing document, a document of insurance alone: counts 1, 2, 3')
    alone = [{'insurance': c} for c in (1, 2, 3)]
    for n, f in [('ntc', ntc), ('lnc', lnc), ('piv.75', piv)]:
        s = [f(d, q, idf) for d in alone]
        print(f'  {n:7s}', [r3(x) for x in s])
    for f in (ntc, lnc):
        s = [f(d, q, idf) for d in alone]
        assert abs(s[0] - s[1]) < EPS and abs(s[1] - s[2]) < EPS and r3(s[0]) == 0.301
    s = [piv(d, q, idf) for d in alone]
    assert s[1] - s[0] > s[2] - s[1] > 0 and [r3(x) for x in s] == [0.227, 0.252, 0.264]
    assert (r3(s[1] - s[0]), r3(s[2] - s[1])) == (0.025, 0.012), (s[1] - s[0], s[2] - s[1])

    print('pivoted LNC2, k = 2: long documents put the cap on the slope as low as we like')

    def cap(c, m, k=2):
        """Largest slope for which a document with insurance c times and m other words once
        each does not lose score when repeated k times, and the bound's right-hand side."""
        L = math.log10(k)
        x, n = lw(c), math.sqrt(lw(c) ** 2 + m)
        x2, n2 = lw(k * c), math.sqrt(lw(k * c) ** 2 + m * (1 + L) ** 2)
        rhs = (x * n2 - x2 * n) / (x2 - x)
        return PIVOT / (PIVOT + rhs), rhs

    for s, c, m, before, after, capv in ((0.5, 10, 50, 0.1247, 0.1175, 0.253), (0.25, 100, 100, 0.2080, 0.1953, 0.107)):
        d = dict(others(m), insurance=c)
        dd = {t: 2 * v for t, v in d.items()}
        f = pivoted(s)
        print(f'  s = {s}: insurance x{c} + {m} other words once: {f(d, q, idf):.4f} -> {f(dd, q, idf):.4f}; '
              f'cap for this document s <= {cap(c, m)[0]:.3f}')
        assert (round(f(d, q, idf), 4), round(f(dd, q, idf), 4)) == (before, after)
        assert r3(cap(c, m)[0]) == capv and s > cap(c, m)[0]
        g = pivoted(cap(c, m)[0] - 0.005)
        assert g(dd, q, idf) > g(d, q, idf)
    # the right-hand side grows like sqrt(m) (x - 1): its ratio to that tends to 1
    x = lw(10)
    ratios = [cap(10, m)[1] / (math.sqrt(m) * (x - 1)) for m in (10 ** 2, 10 ** 4, 10 ** 6)]
    caps = [cap(10, m)[0] for m in (10 ** 2, 10 ** 4, 10 ** 6)]
    print('  insurance x10, m = 100, 10,000, 1,000,000 other words: RHS / (sqrt(m)(x - 1)) =',
          [round(v, 3) for v in ratios], '; caps', [round(v, 4) for v in caps])
    assert abs(ratios[2] - 1) < 0.01 and abs(ratios[1] - 1) < abs(ratios[0] - 1)
    assert caps[0] > caps[1] > caps[2] and caps[2] < 0.01
    assert [round(v, 3) for v in caps] == CAPS_EXPECTED, [round(v, 3) for v in caps]
    # a query term that occurs once (x = 1) among words that occur once: nothing changes
    one = dict(others(50), insurance=1)
    two = {t: 2 * v for t, v in one.items()}
    assert abs(lnc(one, q, idf) - lnc(two, q, idf)) < EPS and pivoted(0.5)(two, q, idf) > pivoted(0.5)(one, q, idf)


CAPS_EXPECTED = [0.19, 0.023, 0.002]       # insurance x10 with 100, 10,000, 1,000,000 other words


def paper_bound():
    """Fang, Tao and Zhai (2004), section 3.1: for the pivoted formula with TF part
    1 + ln(1 + ln c) and |d2| = avdl, LNC2 holds iff s <= (tf1 / tf2 - 1) / (k - 1), where
    tf1 = 1 + ln(1 + ln(k c)) and tf2 = 1 + ln(1 + ln c)."""
    print('\n## The 2004 bound on the slope s from LNC2 (|d2| = avdl)')

    def tf(c):
        return 1 + math.log(1 + math.log(c))
    out = {}
    for k in (2, 3, 4):
        row = [(tf(k * c) / tf(c) - 1) / (k - 1) for c in (1, 2, 5, 10, 30)]
        out[k] = row
        print(f'  k = {k}:', [round(x, 3) for x in row], 'for c = 1, 2, 5, 10, 30')
    assert [round(x, 3) for x in out[2]] == [0.527, 0.225, 0.120, 0.087, 0.059]
    assert [round(x, 3) for x in out[3]] == [0.371, 0.164, 0.090, 0.065, 0.045]
    assert [round(x, 3) for x in out[4]] == [0.290, 0.131, 0.072, 0.053, 0.037]
    # direct check of the equivalence on the formula itself, |d2| = avdl = 100, c = 2, k = 2
    def score(c, length, s, avdl=100.0):
        return tf(c) / ((1 - s) + s * length / avdl)
    b = out[2][1]
    assert score(4, 200, b - 0.01) > score(2, 100, b - 0.01)
    assert score(4, 200, b + 0.01) < score(2, 100, b + 0.01)


def okapi_verbose_count():
    """Fang, Tao and Zhai (2004), Table 9, verbose queries (LV, SV) on AP, DOE, FR, ADF, Web, Trec7,
    Trec8: average precision as printed. Counts the runs in which Okapi is below both pivoted
    normalization and the Dirichlet prior (the page's "12 of 14")."""
    table = {
        'lv': {'piv': [0.29, 0.21, 0.23, 0.21, 0.22, 0.20, 0.23], 'dir': [0.29, 0.23, 0.24, 0.24, 0.28, 0.22, 0.26],
               'okapi': [0.03, 0.07, 0.09, 0.06, 0.23, 0.08, 0.11]},
        'sv': {'piv': [0.19, 0.10, 0.14, 0.14, 0.21, 0.15, 0.20], 'dir': [0.20, 0.13, 0.16, 0.16, 0.27, 0.18, 0.23],
               'okapi': [0.08, 0.08, 0.08, 0.09, 0.21, 0.09, 0.10]},
    }
    below = sum(o < p and o < d for t in table.values() for o, p, d in zip(t['okapi'], t['piv'], t['dir']))
    runs = sum(len(t['okapi']) for t in table.values())
    print(f'\n## 2004 Table 9: Okapi below both other formulas in {below} of {runs} verbose runs')
    assert (below, runs) == (12, 14)


def worked_problems():
    print('\n## Worked problems')
    i_car, i_ins, i_loan = IDFS
    idf = {'best': i_car, 'car': i_car, 'insurance': i_ins, 'auto': i_ins, 'rate': i_ins, 'loan': i_loan}
    # 1. Boolean term frequency against TFC1 and TF-LNC
    q = ['insurance']

    def bnc(d, q, idf):
        return sum(idf[t] for t in q if d.get(t, 0) > 0) / math.sqrt(len(d))
    a, b = bnc({'insurance': 1, 'rate': 2}, q, idf), bnc({'insurance': 2, 'rate': 1}, q, idf)
    print(f'  1. bnc: insurance x1 + rate x2: {a:.3f}; insurance x2 + rate x1: {b:.3f} (tie)')
    assert abs(a - b) < EPS and r3(a) == 0.213
    # 2. augmented term frequency (unnormalized) against TFC1
    def aug(d, q, idf):
        m = max(d.values())
        return sum(idf[t] * (0.5 + 0.5 * d[t] / m) for t in q if d.get(t, 0) > 0)
    a, b = aug({'insurance': 3, 'rate': 2}, q, idf), aug({'insurance': 4, 'rate': 1}, q, idf)
    c = aug({'insurance': 1, 'rate': 4}, q, idf), aug({'insurance': 2, 'rate': 3}, q, idf)
    print(f'  2. augmented: insurance 3 of 5 -> {a:.3f}, 4 of 5 -> {b:.3f} (tie: it is the largest count in both);'
          f' 1 of 5 -> {c[0]:.3f}, 2 of 5 -> {c[1]:.3f}')
    assert abs(a - b) < EPS and r3(a) == 0.301 and r3(c[0]) == 0.188 and r3(c[1]) == 0.251
    # 3. the running example's car review against LNC2 under lnc.ltc, query best car insurance
    qq = ['best', 'car', 'insurance']
    d = DOCS['d2']
    dd = {t: 2 * c for t, c in d.items()}
    x, y = lnc(d, qq, idf), lnc(dd, qq, idf)
    w = {t: lw(c) for t, c in d.items()}
    w2 = {t: lw(c) for t, c in dd.items()}
    print('  3. car review weights', {t: r3(v) for t, v in w.items()}, 'length', r3(math.sqrt(sum(v * v for v in w.values()))),
          '; doubled', {t: r3(v) for t, v in w2.items()}, 'length', r3(math.sqrt(sum(v * v for v in w2.values()))))
    print(f'     unnormalized query weights: {x:.4f} -> {y:.4f}; divided by the query length 0.349: '
          f'{x / math.sqrt(2 * i_car ** 2 + i_ins ** 2):.3f} -> {y / math.sqrt(2 * i_car ** 2 + i_ins ** 2):.3f}')
    assert r3(x / math.sqrt(2 * i_car ** 2 + i_ins ** 2)) == 0.455
    qw = i_car / math.sqrt(2 * i_car ** 2 + i_ins ** 2)
    print(f'     ltc query weight of best and car: {qw:.3f}')
    assert f'{qw:.3f}' == '0.358'
    assert r3(y / math.sqrt(2 * i_car ** 2 + i_ins ** 2)) == 0.449
    assert r3(math.sqrt(sum(v * v for v in w.values()))) == 2.362
    assert r3(math.sqrt(sum(v * v for v in w2.values()))) == 2.874
    # 4. largest slope for which pivoted lnc keeps LNC2 on the car review doubled, query car
    qc = ['car']
    x1, n1 = lw(5), math.sqrt(sum(v * v for v in w.values()))
    x2, n2 = lw(10), math.sqrt(sum(v * v for v in w2.values()))
    ratio = (x1 * n2 - x2 * n1) / (x2 - x1)
    s_max = PIVOT / (PIVOT + ratio)
    print(f'  4. query car on the car review doubled: weights {x1:.3f} -> {x2:.3f}, lengths {n1:.3f} -> {n2:.3f}, '
          f'threshold (1 - s) p / s >= {ratio:.3f}, s <= {s_max:.3f}')
    assert r3(x1) == 1.699 and r3(x2) == 2.000 and r3(ratio) == 0.527 and r3(s_max) == 0.814
    # hand arithmetic quoted in problems 3 and 4
    assert (r3(x1 * n2), r3(x2 * n1), r3(x2 - x1)) == (4.883, 4.724, 0.301)
    assert r3((w['best'] + w['car']) / n1) == 1.270 and r3((w2['best'] + w2['car']) / n2) == 1.253
    assert [r3(v * v) for v in w2.values()] == [1.693, 2.567, 4.000]
    for s in (0.75, 0.81, 0.82, 1.0):
        f = pivoted(s)
        assert (f(dd, qc, idf) >= f(d, qc, idf)) == (s <= s_max)


if __name__ == '__main__':
    explicit()
    printed_forms_and_long_documents()
    paper_bound()
    okapi_verbose_count()
    worked_problems()
    search()
