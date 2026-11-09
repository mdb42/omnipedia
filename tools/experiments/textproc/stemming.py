"""Numbers behind the worked examples in the wiki article "Stemming and Lemmatization"
(/wiki/stemming-and-lemmatization).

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
    wordnet_eval(counts, classes)
    lemmatizer_pos()
    pipeline()
