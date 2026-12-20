"""Numbers behind the worked examples in the wiki article "Token Normalization"
(/library/token-normalization).

1. Unicode forms (NFC, NFD, NFKC, NFKD), lowercasing and case folding on example strings,
   with code-point counts.
2. Vocabulary size on Reuters-21578 under cumulative normalization rules, starting from
   the UAX #29 tokens of tokenizers.py.
3. Which case-folding merges in Reuters join frequent, different words (US/us, ...).
4. The asymmetric expansion table of Manning, Raghavan and Schutze (2008, 2.2.3) run
   against a five-document toy collection.

Run:  NLTK_DATA_DIR=<dir with reuters> python normalization.py
"""
import collections
import os
import sys
import unicodedata

import nltk
import regex

nltk.data.path.insert(0, os.environ.get('NLTK_DATA_DIR', 'nltk_data'))


def cps(s):
    return ' '.join(f'U+{ord(c):04X}' for c in s)


def unicode_forms():
    print('== Unicode forms ==')
    for s in ['résumé', 'résumé', 'ﬁnd', 'ＡＢＣ１', 'x²',
              'Straße', 'İstanbul', 'IRMAK', 'Ångström', 'Ångström']:
        print(f'{s!r}: {len(s)} code points [{cps(s)}]')
        for form in ('NFC', 'NFD', 'NFKC', 'NFKD'):
            t = unicodedata.normalize(form, s)
            print(f'    {form:5s} {t!r:16s} {len(t)} cp')
        print(f'    lower {s.lower()!r} [{cps(s.lower())}]   casefold {s.casefold()!r}')
    a, b = 'résumé', 'résumé'
    print('composed == decomposed?', a == b, '; after NFC?', unicodedata.normalize('NFC', a) == unicodedata.normalize('NFC', b))
    s = unicodedata.normalize('NFD', 'Universität naïve résumé øl łódź peña')
    print('strip marks:', ''.join(c for c in s if not unicodedata.combining(c)))


def tokens(text):
    return [t for t in regex.split(r'(?w)\b', text) if regex.search(r'[\p{L}\p{N}]', t)]


def reuters_vocab():
    from nltk.corpus import reuters
    docs = [reuters.raw(f) for f in reuters.fileids()]
    nonascii = sum(1 for d in docs for ch in d if ord(ch) > 127)
    print('\n== Reuters vocabulary under cumulative normalization ==')
    print('non-ASCII characters in the collection:', nonascii)
    counts = collections.Counter()
    for d in docs:
        counts.update(tokens(d))
    total = sum(counts.values())
    print('tokens', total)

    from nltk.stem import PorterStemmer
    porter = PorterStemmer(mode=PorterStemmer.ORIGINAL_ALGORITHM).stem

    def strip_marks(t):
        return ''.join(c for c in unicodedata.normalize('NFKD', t) if not unicodedata.combining(c))

    stages = [
        ('as tokenized', lambda t: t),
        ('+ NFKC', lambda t: unicodedata.normalize('NFKC', t)),
        ('+ case folding', lambda t: unicodedata.normalize('NFKC', t).casefold()),
        ('+ diacritics removed', lambda t: strip_marks(t).casefold()),
        ("+ periods and apostrophes deleted", lambda t: strip_marks(t).casefold().replace('.', '').replace("'", '')),
        ('+ Porter stemming', lambda t: porter(strip_marks(t).casefold().replace('.', '').replace("'", ''))),
    ]
    prev = None
    sizes = []
    for name, f in stages:
        v = collections.Counter()
        for t, c in counts.items():
            v[f(t)] += c
        n = len(v)
        delta = '' if prev is None else f'  change {n - prev:+,d} ({100 * (n - prev) / prev:+.1f}%)'
        print(f'  {name:36s} {n:7,d}{delta}')
        prev = n
        sizes.append((name, n))
    digits = sum(1 for t in counts if regex.search(r'\d', t))
    print('  types containing a digit (as tokenized):', digits, f'({100 * digits / len(counts):.1f}%)')

    # Case: how the merged classes look
    classes = collections.defaultdict(collections.Counter)
    for t, c in counts.items():
        classes[t.casefold()][t] += c
    merged = {k: v for k, v in classes.items() if len(v) > 1}
    print('  lowercase classes with more than one cased form:', len(merged))
    nforms = collections.Counter(len(v) for v in merged.values())
    print('  forms per merged class:', sorted(nforms.items()))
    allcaps_only = sum(1 for k, v in merged.items() if set(v) <= {k, k.upper(), k.capitalize()})
    print('  merged classes whose forms are only lower/Capitalized/UPPER:', allcaps_only)
    # risky merges: an all-caps or capitalized form and the lowercase form both frequent
    print('  frequent merges (lower form and a capitalized form both >= 30):')
    rows = []
    for k, v in merged.items():
        low = v.get(k, 0)
        for form, c in v.items():
            if form != k and form != k.upper() or (form == k.upper() and len(k) <= 3):
                if form != k:
                    rows.append((min(low, c), k, form, c, low))
    for m, k, form, c, low in sorted(rows, reverse=True)[:60]:
        if m >= 30:
            print(f'    {form:10s} {c:6d}   {k:10s} {low:6d}')
    for w in ['US', 'us', 'Us', 'U.S', 'IT', 'it', 'Fed', 'fed', 'FED', 'May', 'may', 'MAY', 'March', 'march',
              'Bush', 'bush', 'Apple', 'apple', 'GM', 'gm', 'Ford', 'ford', 'OPEC', 'opec', 'Opec']:
        print(f'    {w!r} {counts[w]}')
    return sizes


def expansion():
    print('\n== asymmetric expansion on a toy collection ==')
    docs = {1: 'Windows crashed again', 2: 'clean the windows', 3: 'a window seat',
            4: 'WINDOWS update failed', 5: 'the window of opportunity'}
    index = collections.defaultdict(set)
    for d, text in docs.items():
        for t in text.split():
            index[t].add(d)
    table = {'window': ['window', 'windows'], 'windows': ['Windows', 'windows', 'window'], 'Windows': ['Windows']}
    folded = collections.defaultdict(set)
    for t, ds in index.items():
        folded[t.lower()] |= ds
    for q in ['window', 'windows', 'Windows']:
        exp = set().union(*(index.get(t, set()) for t in table[q]))
        print(f'  {q:8s} expansion -> {sorted(exp)}   case-folded classes -> {sorted(folded[q.lower()])}')


def fold(t):
    """The article's rule sequence: NFKD, drop combining marks, case-fold, delete periods and apostrophes."""
    t = ''.join(c for c in unicodedata.normalize('NFKD', t) if not unicodedata.combining(c))
    return t.casefold().replace('.', '').replace("'", '')


def reference_pass(sizes):
    print('\n== Reference pass (Nov 2026)')
    # -- numbers on the page, pinned
    assert [n for _, n in sizes] == SIZES, [n for _, n in sizes]
    assert f'{1 - sizes[2][1] / sizes[0][1]:.1%}' == '17.7%'
    # the collection's one non-ASCII character
    from nltk.corpus import reuters
    odd = [(f, t) for f in reuters.fileids() for t in tokens(reuters.raw(f)) if any(ord(ch) > 127 for ch in t)]
    print('tokens with a non-ASCII character:', odd)
    assert odd == [('test/17980', 'growth.üside')]
    assert unicodedata.normalize('NFKC', 'growth.üside') == 'growth.üside'
    # Table 5.1 of Manning, Raghavan and Schütze (2008) (Reuters-RCV1), "no numbers" to "case folding"
    print(f'RCV1 case folding: terms -{1 - 391523 / 473723:.1%}, nonpositional postings -{1 - 96969056 / 100680242:.1%}')
    # (arithmetic on counts copied from the book; stopwords.py holds the whole table)

    print('\n-- Worked problems')
    # 1. Exercise 2.2 of Manning, Raghavan and Schütze (2008)
    from tokenizers import t_alnum, t_nltk, t_uax29
    words = ["'Cos", "Shi'ite", "cont'd", "Hawai'i", "O'Rourke"]
    for w in words:
        print(f'  {w:10s} fold -> {fold(w):9s} site {t_alnum(w)}  UAX #29 {t_uax29(w)}  NLTK {t_nltk(w)}')
    assert [fold(w) for w in words] == ['cos', 'shiite', 'contd', 'hawaii', 'orourke']
    assert [t_alnum(w) for w in words] == EX22_SITE, [t_alnum(w) for w in words]
    assert [t_uax29(w) for w in words] == EX22_UAX, [t_uax29(w) for w in words]
    print('  NLTK version', nltk.__version__, '(the article reports 3.9.1 and notes what 3.10.4 changes)')
    assert [t_nltk(w) for w in words] == EX22_NLTK[nltk.__version__], [t_nltk(w) for w in words]

    # 2. the expansion table extended with the all-capital form
    docs = {1: 'Windows crashed again', 2: 'clean the windows', 3: 'a window seat',
            4: 'WINDOWS update failed', 5: 'the window of opportunity'}
    index = collections.defaultdict(set)
    for d, text in docs.items():
        for t in text.split():
            index[t].add(d)
    table = {'window': ['window', 'windows'], 'windows': ['Windows', 'windows', 'window', 'WINDOWS'],
             'Windows': ['Windows', 'WINDOWS']}
    got = {q: sorted(set().union(*(index[t] for t in terms))) for q, terms in table.items()}
    lists = {q: len(terms) for q, terms in table.items()}
    print('  extended table:', got, ' postings lists read per query:', lists)
    assert got == {'window': [2, 3, 5], 'windows': [1, 2, 3, 4, 5], 'Windows': [1, 4]}
    assert sorted(index['WINDOWS']) == [4] and lists == {'window': 2, 'windows': 4, 'Windows': 2}

    # 3. one word, four stored forms
    forms = ['ﬁancé', 'ﬁancé', 'FIANCÉ', 'fiance']
    for s in forms:
        row = {f: len(unicodedata.normalize(f, s)) for f in ('NFC', 'NFD', 'NFKC', 'NFKD')}
        print(f'  {s!r}: stored {len(s)}  {row}  lower {s.lower()!r}  casefold {s.casefold()!r}  fold {fold(s)!r}')
    lens = [[len(s)] + [len(unicodedata.normalize(f, s)) for f in ('NFC', 'NFD', 'NFKC', 'NFKD')] for s in forms]
    assert lens == [[5, 5, 6, 6, 7], [6, 5, 6, 6, 7], [6, 6, 7, 6, 7], [6, 6, 6, 6, 6]], lens
    assert {fold(s) for s in forms} == {'fiance'}
    assert len({s.lower() for s in forms}) == 4 and len({s.casefold() for s in forms}) == 3
    assert len({unicodedata.normalize('NFKC', s).casefold() for s in forms}) == 2

    # 4. nine types through two rules
    types = ['U.S.A.', 'USA', 'usa', 'U.S', 'us', 'US', "it's", 'its', 'Its']
    step1 = sorted({t.casefold() for t in types})
    step2 = sorted({fold(t) for t in types})
    print(f'  {len(types)} types -> case folding {len(step1)} {step1} -> periods and apostrophes deleted {len(step2)} {step2}')
    assert step1 == ["it's", 'its', 'u.s', 'u.s.a.', 'us', 'usa'] and step2 == ['its', 'us', 'usa']


SIZES = [60203, 60203, 49530, 49530, 46513, 37896]     # the six bars of the article's figure
EX22_SITE = [['cos'], ['shi', 'ite'], ['cont', 'd'], ['hawai', 'i'], ['o', 'rourke']]
EX22_UAX = [['Cos'], ["Shi'ite"], ["cont'd"], ["Hawai'i"], ["O'Rourke"]]
EX22_NLTK = {'3.9.1': [["'Cos"], ["Shi'ite"], ['cont', "'d"], ['Hawai', "'", 'i'], ["O'Rourke"]],
             '3.10.4': [["'", 'Cos'], ["Shi'ite"], ['cont', "'d"], ["Hawai'i"], ["O'Rourke"]]}


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    unicode_forms()
    expansion()
    reference_pass(reuters_vocab())
