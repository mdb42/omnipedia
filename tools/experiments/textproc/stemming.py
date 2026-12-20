"""Numbers behind the worked examples in the wiki article "Stemming and Lemmatization"
(/library/stemming-and-lemmatization).

1. How six conflation methods shrink the alphabetic vocabulary of Reuters-21578.
2. The conflation classes that each method forms around a few words.
3. Under- and over-merging measured against WordNet's inflectional groups.
4. The WordNet lemmatizer with and without the right part of speech.
5. One sentence carried through every stage of the text-processing pipeline.

Run:  NLTK_DATA_DIR=<dir with reuters, wordnet, omw-1.4> python stemming.py
"""
import collections
import itertools
import os
import sys
import unicodedata

import nltk
import regex

nltk.data.path.insert(0, os.environ.get('NLTK_DATA_DIR', 'nltk_data'))
from nltk.stem import LancasterStemmer, PorterStemmer, SnowballStemmer, WordNetLemmatizer  # noqa: E402

LUCENE = frozenset("""a an and are as at be but by for if in into is it no not of on or
such that the their then there these they this to was will with""".split())


def s_stemmer(w):
    """Harman's (1991) S stemmer: only the first applicable rule fires.
    ies -> y unless eies/aies; es -> e unless aes/ees/oes; s -> '' unless us/ss.
    Applied only to words of three or more letters (Harman, 1992, NIST IR 4873, ch. 4, table 3)."""
    if len(w) < 3:
        return w
    if w.endswith('ies') and not w.endswith(('eies', 'aies')):
        return w[:-3] + 'y'
    if w.endswith('es') and not w.endswith(('aes', 'ees', 'oes')):
        return w[:-1]
    if w.endswith('s') and not w.endswith(('us', 'ss')):
        return w[:-1]
    return w


_wnl = WordNetLemmatizer()


def lemma_any(w):
    """WordNet lemma without context: the first of noun, verb, adjective that changes the word."""
    for pos in ('n', 'v', 'a'):
        lem = _wnl.lemmatize(w, pos)
        if lem != w:
            return lem
    return w


METHODS = [
    ('none', lambda w: w),
    ('S stemmer', s_stemmer),
    ('WordNet lemmatizer', lemma_any),
    ('Porter (1980)', PorterStemmer(mode=PorterStemmer.ORIGINAL_ALGORITHM).stem),
    ('Snowball English', SnowballStemmer('english').stem),
    ('Lancaster', LancasterStemmer().stem),
]


def vocabulary():
    from nltk.corpus import reuters
    c = collections.Counter()
    for f in reuters.fileids():
        for t in regex.split(r'(?w)\b', reuters.raw(f)):
            t = t.casefold()
            if regex.fullmatch(r'[a-z]{2,}', t):
                c[t] += 1
    return c


def conflation(counts):
    vocab = sorted(counts)
    print(f'== Reuters alphabetic vocabulary: {len(vocab):,} types, {sum(counts.values()):,} tokens ==')
    classes = {}
    for name, f in METHODS:
        cl = collections.defaultdict(list)
        for w in vocab:
            cl[f(w)].append(w)
        classes[name] = cl
        multi = [v for v in cl.values() if len(v) > 1]
        biggest = max(cl.items(), key=lambda kv: (len(kv[1]), kv[0]))
        print(f'  {name:20s} terms {len(cl):6,d}  reduction {100 * (1 - len(cl) / len(vocab)):5.1f}%  '
              f'classes with >1 word {len(multi):5,d}  largest {biggest[0]!r} ({len(biggest[1])})')
    return classes


def families(counts, classes):
    print('\n== conflation classes (members in Reuters with frequency >= 3) ==')
    for probe in ['general', 'university', 'operational', 'news', 'organization', 'policy', 'ran']:
        print(' ', probe)
        for name, f in METHODS[1:]:
            members = sorted(w for w in classes[name][f(probe)] if counts[w] >= 3)
            print(f'    {name:20s} {f(probe)!r:16s} {" ".join(members)}')


def wordnet_eval(counts, classes):
    """Reference groups: words with the same WordNet lemma (context-free). Pairs within a
    reference group that a method separates are under-merges; pairs a method merges that
    WordNet puts in different groups are merges beyond inflection (some derivational and
    wanted, some errors)."""
    from nltk.corpus import wordnet as wn
    words = [w for w in counts if counts[w] >= 5 and wn.synsets(w)]
    ref = {w: lemma_any(w) for w in words}
    groups = collections.defaultdict(list)
    for w in words:
        groups[ref[w]].append(w)
    ref_pairs = {frozenset(p) for g in groups.values() for p in itertools.combinations(g, 2)}
    print(f'\n== against WordNet inflectional groups ({len(words):,} words in WordNet with frequency >= 5; '
          f'{len(ref_pairs):,} same-lemma pairs) ==')
    out = {}
    for name, f in METHODS:
        if name == 'WordNet lemmatizer':
            continue
        stem = {w: f(w) for w in words}
        sg = collections.defaultdict(list)
        for w in words:
            sg[stem[w]].append(w)
        merged = {frozenset(p) for g in sg.values() for p in itertools.combinations(g, 2)}
        under = len(ref_pairs - merged)
        beyond = len(merged - ref_pairs)
        out[name] = (under, len(ref_pairs), beyond, len(set(stem.values())))
        print(f'  {name:20s} same-lemma pairs separated {under:5,d} ({100 * under / len(ref_pairs):5.1f}%)   '
              f'pairs merged across lemmas {beyond:7,d}')
        if name in ('Porter (1980)', 'S stemmer'):
            missed = sorted((tuple(sorted(p)) for p in ref_pairs - merged), key=lambda p: -min(counts[p[0]], counts[p[1]]))
            print('     most frequent separated pairs:', missed[:12])
    return out


def lemmatizer_pos():
    print('\n== WordNet lemmatizer and part of speech ==')
    for w, pos in [('saw', 'n'), ('saw', 'v'), ('meeting', 'n'), ('meeting', 'v'), ('better', 'n'),
                   ('better', 'a'), ('are', 'n'), ('are', 'v'), ('corpora', 'n'), ('ran', 'v'), ('dying', 'v'),
                   ('operational', 'a'), ('operating', 'v')]:
        print(f'  {w:12s} {pos}  {_wnl.lemmatize(w, pos)}')
    porter = METHODS[3][1]
    for w in ['saw', 'meeting', 'better', 'are', 'corpora', 'ran', 'dying', 'operational', 'operating']:
        print(f'  porter {w} -> {porter(w)}   lemma_any -> {lemma_any(w)}')


def pipeline():
    s = 'The CEO’s résumé listed “state-of-the-art” operational ﬁndings.'
    print('\n== one sentence through the pipeline ==')
    b = s.encode('utf-8')
    print('text', s, '| code points', len(s), '| UTF-8 bytes', len(b))
    print('non-ASCII:', [(c, f'U+{ord(c):04X}', c.encode('utf-8').hex(' ').upper()) for c in s if ord(c) > 127])
    print('read as cp1252:', b.decode('cp1252', 'replace'))
    t = unicodedata.normalize('NFKC', s)
    print('NFKC:', t)
    toks = [x for x in regex.split(r'(?w)\b', t) if regex.search(r'[\p{L}\p{N}]', x)]
    print('UAX29 tokens', len(toks), toks)
    toks = [x.casefold() for x in toks]
    print('case folded', toks)
    toks = [''.join(c for c in unicodedata.normalize('NFKD', x) if not unicodedata.combining(c)) for x in toks]
    toks = [regex.sub(r"['’]s$", '', x) for x in toks]
    print('diacritics and possessive removed', toks)
    kept = [x for x in toks if x not in LUCENE]
    print('stop words removed (Lucene 33)', len(kept), kept)
    porter = METHODS[3][1]
    print('Porter', [porter(x) for x in kept])
    print('Snowball', [METHODS[4][1](x) for x in kept])
    print('lemma', [lemma_any(x) for x in kept])


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    counts = vocabulary()
    classes = conflation(counts)
    families(counts, classes)
    wn_out = wordnet_eval(counts, classes)
    lemmatizer_pos()
    pipeline()

    print('\n== Reference pass (Nov 2026)')
    import json
    porter = METHODS[3][1]
    lancaster = METHODS[5][1]
    snowball = METHODS[4][1]
    # answers stated in the labelled examples
    assert _wnl.lemmatize('are', 'n') == 'are' and _wnl.lemmatize('are', 'v') == 'be' and porter('ran') == 'ran'
    assert (porter('operational'), lancaster('operational'), snowball('operational')) == ('oper', 'op', 'oper')
    assert len(classes['Porter (1980)']['oper']) == 13 and len(classes['Lancaster']['fin']) == 36
    under = {k: v[0] for k, v in wn_out.items()}
    beyond = {k: v[2] for k, v in wn_out.items()}
    pairs = wn_out['Porter (1980)'][1]
    assert pairs == 3766
    assert (under['S stemmer'], under['Porter (1980)'], under['Lancaster']) == (2662, 416, 388)
    assert (beyond['S stemmer'], beyond['Porter (1980)'], beyond['Lancaster']) == (45, 1963, 6173)
    assert [round(100 * under[k] / pairs, 1) for k in ('S stemmer', 'Porter (1980)', 'Lancaster')] == [70.7, 11.0, 10.3]

    # retrieval effectiveness of stemming, as already measured on Cranfield by the evaluation
    # scripts (tools/experiments/cranfield/significance.py and pooling.py); nothing is rerun here
    here = os.path.dirname(os.path.abspath(__file__))
    sig = json.load(open(os.path.join(here, '..', 'cranfield', 'data', 'significance.json')))['cranfield']
    pool = json.load(open(os.path.join(here, '..', 'cranfield', 'data', 'pooling.json')))['true_map']
    assert (round(sig['map_stem'], 3), round(sig['map_nostem'], 3), round(sig['dbar'], 3)) == (0.307, 0.282, 0.024)
    assert round(100 * sig['dbar'] / sig['map_nostem'], 1) == 8.6
    assert (sig['wins'], sig['losses'], sig['ties']) == (129, 83, 13)
    assert sig['wins'] + sig['losses'] + sig['ties'] == len(sig['ap_pairs']) == 225
    assert round(sig['p_t'], 3) == 0.001 and [round(x, 3) for x in sig['t_ci']] == [0.010, 0.039]
    assert round(sig['s_d'], 3) == 0.109
    assert round(max(sig['big_wins']), 3) == 0.716 and round(min(sig['big_losses']), 3) == -0.453
    rows = [('BM25', 'BM25 unstemmed', 0.307, 0.282, 0.024), ('TF-IDF', 'TF-IDF unstemmed', 0.294, 0.274, 0.020),
            ('QL Dirichlet', 'QL unstemmed', 0.277, 0.255, 0.022)]
    for a, b, ma, mb, d in rows:
        assert (round(pool[a], 3), round(pool[b], 3), round(pool[a] - pool[b], 3)) == (ma, mb, d), (a, pool[a], pool[b])
    assert pool['BM25'] == sig['map_stem'] and pool['BM25 unstemmed'] == sig['map_nostem']

    print('\n== Worked problems')
    # 1. Exercise 2.1 of Manning, Raghavan and Schütze (2008), on a three-document example
    docs = {1: 'the sea warms', 2: 'warming seas', 3: 'a warm sea'}

    def boolean(query_terms, negated, analyze):
        hits = set()
        for d, text in docs.items():
            toks = {analyze(t) for t in text.split()}
            if all(analyze(q) in toks for q in query_terms) and not any(analyze(q) in toks for q in negated):
                hits.add(d)
        return hits

    ident = lambda w: w  # noqa: E731
    assert boolean(['warm'], [], ident) == {3} and boolean(['warm'], [], porter) == {1, 2, 3}
    assert boolean(['warm'], ['warming'], ident) == {3} and boolean(['warm'], ['warming'], porter) == set()
    assert boolean(['warming'], [], lambda w: w) == {2}
    stems_docs = {d: {porter(t) for t in text.split()} for d, text in docs.items()}
    assert not any('warming' in s for s in stems_docs.values())        # an unstemmed query term finds nothing
    assert porter('university') == porter('universe') == 'univers'
    assert len(classes['Porter (1980)']) == 20906 <= len(counts) == 28390
    # 2. the S stemmer by hand
    got = {w: s_stemmer(w) for w in ('policies', 'houses', 'news', 'circus', 'glass', 'series', 'goes', 'us')}
    print('S stemmer:', got)
    assert got == {'policies': 'policy', 'houses': 'house', 'news': 'new', 'circus': 'circus', 'glass': 'glass',
                   'series': 'sery', 'goes': 'goe', 'us': 'us'}
    # 3. what each step along the trade-off curve buys
    assert under['S stemmer'] - under['Porter (1980)'] == 2246 and beyond['Porter (1980)'] - beyond['S stemmer'] == 1918
    assert under['Porter (1980)'] - under['Lancaster'] == 28 and beyond['Lancaster'] - beyond['Porter (1980)'] == 4210
    assert round(2246 / 1918, 2) == 1.17 and round(4210 / 28) == 150
    assert round(100 * (28390 - 20906) / 28390, 1) == 26.4 and round(100 * (28390 - 18054) / 28390, 1) == 36.4
    print('reference-pass checks ok')
