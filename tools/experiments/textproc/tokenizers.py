"""Numbers behind the worked examples in the wiki article "Tokenization" (/wiki/tokenization).

1. Edge cases under four tokenizers: whitespace, lowercase alphanumeric runs (this
   site's own search), Unicode default word boundaries (UAX #29, via the `regex`
   module's WORD flag; Lucene's StandardTokenizer implements the same rules), and
   NLTK's word_tokenize (Penn Treebank conventions).
2. Token and type counts for each tokenizer on Reuters-21578 (all 10,788 NLTK documents).
3. Forward and backward maximum matching on a Chinese example, and its character bigrams.
4. The type/token/term counts for "to sleep perchance to dream".

Run:  NLTK_DATA_DIR=<dir with reuters, punkt_tab> python tokenizers.py
"""
import collections
import os
import re
import sys
import unicodedata

import nltk
import regex

nltk.data.path.insert(0, os.environ.get('NLTK_DATA_DIR', 'nltk_data'))
from nltk.tokenize import word_tokenize  # noqa: E402


def t_space(s):
    return s.split()


def t_alnum(s):
    """This site's search tokenizer (app/search.py, fold + tokens): NFKD, drop
    combining marks, lowercase, drop a possessive 's, then runs of [a-z0-9]."""
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"(?<=[^\W_])['’]s(?![^\W_])", '', s)
    return re.findall(r'[a-z0-9]+', s)


def t_runs(s):
    """The plain rule of the opening example: lowercase, then runs of [a-z0-9]."""
    return re.findall(r'[a-z0-9]+', s.lower())


def t_uax29(s):
    return [t for t in regex.split(r'(?w)\b', s) if regex.search(r'[\p{L}\p{N}]', t)]


def t_nltk(s):
    return word_tokenize(s)


TOKENIZERS = [('whitespace', t_space), ('site [a-z0-9]+', t_alnum), ('UAX #29', t_uax29), ('NLTK', t_nltk)]

CASES = [
    ('hyphen', 'state-of-the-art'),
    ('hyphen', 'e-mail'),
    ('possessive', "O'Neill's"),
    ('contraction', "wasn't"),
    ('decimal', '3.14'),
    ('thousands', '1,000.50'),
    ('date', '3/20/91'),
    ('abbreviation', 'U.S.A.'),
    ('language', 'C++'),
    ('URL', 'www.example.com'),
    ('email', 'jo@example.com'),
    ('hashtag', '#IR2026'),
    ('accent', 'naïve'),
    ('ligature', 'ﬁnd'),
    ('Chinese', '研究生命起源'),
]


def edge_cases():
    print('== edge cases ==')
    for kind, s in CASES:
        print(f'{kind:12s} {s}')
        for name, f in TOKENIZERS:
            print(f'    {name:16s}', ' '.join(f'`{t}`' for t in f(s)))


def sentence():
    s = "O'Neill's state-of-the-art C++ library wasn't released until 3/20/91 (see www.example.com)."
    print('\n== opening sentence ==')
    for name, f in [('runs [a-z0-9]+', t_runs)] + TOKENIZERS:
        toks = f(s)
        print(f'{name:16s} {len(toks):2d}', ' '.join(toks))


def reuters_counts():
    from nltk.corpus import reuters
    docs = [reuters.raw(f) for f in reuters.fileids()]
    print('\n== Reuters-21578 (NLTK, %d documents, %d characters) ==' % (len(docs), sum(map(len, docs))))
    for name, f in TOKENIZERS:
        c = collections.Counter()
        for d in docs:
            c.update(f(d))
        once = sum(1 for v in c.values() if v == 1)
        lower = len({t.lower() for t in c})
        print(f'{name:16s} tokens {sum(c.values()):9,d}  types {len(c):7,d}  '
              f'lowercased types {lower:7,d}  hapax {once:7,d}')
        digits = sum(1 for t in c if any(ch.isdigit() for ch in t))
        print(f'   types containing a digit: {digits:,} ({100 * digits / len(c):.1f}%)')
        if name == 'whitespace':
            # types that differ only by attached punctuation
            stripped = collections.Counter()
            for t, v in c.items():
                stripped[t.strip('.,;:()"\'<>')] += 1
            print('   whitespace types that collapse when edge punctuation is stripped:',
                  len(c) - len(stripped))
            for w in ['said', 'said.', 'said,', '(said', 'oil', 'oil.', 'oil,']:
                print('   ', repr(w), c[w])


def max_match():
    print('\n== maximum matching ==')
    dictionary = {'研究', '研究生', '生命', '命', '起源'}
    s = '研究生命起源'
    maxlen = max(map(len, dictionary))

    def fmm(s):
        out, i = [], 0
        while i < len(s):
            for n in range(min(maxlen, len(s) - i), 0, -1):
                if s[i:i + n] in dictionary or n == 1:
                    out.append(s[i:i + n])
                    i += n
                    break
        return out

    def bmm(s):
        out, j = [], len(s)
        while j > 0:
            for n in range(min(maxlen, j), 0, -1):
                if s[j - n:j] in dictionary or n == 1:
                    out.insert(0, s[j - n:j])
                    j -= n
                    break
        return out

    print('forward ', fmm(s))
    print('backward', bmm(s))
    print('bigrams ', [s[i:i + 2] for i in range(len(s) - 1)])
    # forward trace
    i = 0
    while i < len(s):
        tried = [s[i:i + n] for n in range(min(maxlen, len(s) - i), 0, -1)]
        hit = next(t for t in tried if t in dictionary or len(t) == 1)
        print('  fmm at', i, 'tried', tried, '->', hit)
        i += len(hit)
    j = len(s)
    while j > 0:
        tried = [s[j - n:j] for n in range(min(maxlen, j), 0, -1)]
        hit = next(t for t in tried if t in dictionary or len(t) == 1)
        print('  bmm ending at', j, 'tried', tried, '->', hit)
        j -= len(hit)


def types_tokens():
    s = 'to sleep perchance to dream'
    toks = s.split()
    types = set(toks)
    terms = types - {'to'}
    print('\n== types and tokens ==', len(toks), 'tokens', len(types), 'types', len(terms), 'terms')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    edge_cases()
    sentence()
    max_match()
    types_tokens()
    reuters_counts()


def bpe_learn(vocab, n_merges):
    """Byte-pair encoding as in Sennrich, Haddow and Birch (2016, Algorithm 1). vocab maps a word,
    written as space-separated symbols, to its count. A tie goes to the pair met first when the
    words are scanned in the order given, each from left to right."""
    vocab = dict(vocab)
    merges = []
    for _ in range(n_merges):
        pairs = collections.Counter()
        for word, n in vocab.items():
            syms = word.split()
            for a, b in zip(syms, syms[1:]):
                pairs[a, b] += n
        best = max(pairs, key=pairs.get)          # first maximal pair in insertion order
        merges.append((best, pairs[best], [p for p in pairs if pairs[p] == pairs[best]]))
        vocab = {bpe_merge(word.split(), best): n for word, n in vocab.items()}
    return merges, vocab


def bpe_merge(syms, pair):
    out, i = [], 0
    while i < len(syms):
        if i + 1 < len(syms) and (syms[i], syms[i + 1]) == pair:
            out.append(syms[i] + syms[i + 1])
            i += 2
        else:
            out.append(syms[i])
            i += 1
    return ' '.join(out)


def bpe_apply(word, merges):
    """Segment a word by replaying the learned merges in the order they were learned."""
    s = ' '.join(word) + ' </w>'
    for pair, _, _ in merges:
        s = bpe_merge(s.split(), pair)
    return s.split()


def max_match_any(s, dictionary, forward=True):
    maxlen = max(map(len, dictionary))
    out = []
    if forward:
        i = 0
        while i < len(s):
            n = next(n for n in range(min(maxlen, len(s) - i), 0, -1) if s[i:i + n] in dictionary or n == 1)
            out.append(s[i:i + n])
            i += n
    else:
        j = len(s)
        while j > 0:
            n = next(n for n in range(min(maxlen, j), 0, -1) if s[j - n:j] in dictionary or n == 1)
            out.insert(0, s[j - n:j])
            j -= n
    return out


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    # -- examples on the page, pinned
    assert t_nltk('C++ library')[0] == 'C++' and t_alnum('C++') == ['c'] and t_uax29('C++') == ['C']
    s = "O'Neill's state-of-the-art C++ library wasn't released until 3/20/91 (see www.example.com)."
    assert [len(f(s)) for f in (t_space, t_runs, t_nltk)] == [10, 20, 15]
    assert 'C++' in t_space(s) and 'C++' in t_nltk(s) and 'c' in t_runs(s)
    print('C++ survives under: whitespace', 'C++' in t_space('C++'), '| site', t_alnum('C++'),
          '| UAX #29', t_uax29('C++'), '| NLTK', t_nltk('C++'))
    assert max_match_any('研究生命起源', {'研究', '研究生', '生命', '命', '起源'}) == ['研究生', '命', '起源']
    assert max_match_any('研究生命起源', {'研究', '研究生', '生命', '命', '起源'}, False) == ['研究', '生命', '起源']
    corpus = {'l o w </w>': 5, 'l o w e r </w>': 2, 'n e w e s t </w>': 6, 'w i d e s t </w>': 3}
    merges, vocab = bpe_learn(corpus, 10)
    assert [(m[0], m[1]) for m in merges[:5]] == [(('e', 's'), 9), (('es', 't'), 9), (('est', '</w>'), 9),
                                                  (('l', 'o'), 7), (('lo', 'w'), 7)]
    assert merges[0][2] == [('e', 's'), ('s', 't'), ('t', '</w>')]
    assert bpe_apply('lowest', merges[:5]) == ['low', 'est</w>']

    print('\n-- Worked problems')
    # 1. tokens, types, terms
    line = 'to be or not to be that is the question'
    toks = line.split()
    stop = {'to', 'be', 'or', 'not', 'that', 'is', 'the'}
    print(len(toks), 'tokens;', len(set(toks)), 'types;', len(set(toks) - stop), 'terms', sorted(set(toks) - stop))
    assert (len(toks), len(set(toks)), sorted(set(toks) - stop)) == (10, 8, ['question'])

    # 2. the four tokenizers on a new string
    new = "Dr. O'Brien e-mailed 2,500.75 dlrs to AT&T's U.K. office on 12/31/86."
    out = {name: f(new) for name, f in TOKENIZERS}
    for name, toks in out.items():
        print(f'{name:16s} {len(toks):2d}', ' '.join(f'`{t}`' for t in toks))
    assert [len(out[n]) for n, _ in TOKENIZERS] == NEW_COUNTS, [len(out[n]) for n, _ in TOKENIZERS]
    shared = [t for t in out['UAX #29'] if t in out['NLTK']]
    print('  tokens that UAX #29 and NLTK both produce:', shared)
    assert shared == ["O'Brien", '2,500.75', 'dlrs', 'to', 'AT', 'office', 'on']
    assert out['site [a-z0-9]+'] == 'dr o brien e mailed 2 500 75 dlrs to at t u k office on 12 31 86'.split()
    assert out['UAX #29'] == "Dr O'Brien e mailed 2,500.75 dlrs to AT T's U.K office on 12 31 86".split()
    assert out['NLTK'] == "Dr. O'Brien e-mailed 2,500.75 dlrs to AT & T 's U.K. office on 12/31/86 .".split()
    assert t_alnum('AT&T') == ['at', 't'] and t_uax29('AT&T') == ['AT', 'T'] and t_nltk('AT&T') == ['AT', '&', 'T']

    # 3. maximum matching on a string of English letters
    d = {'the', 'theta', 'table', 'bled', 'down', 'own', 'there'}
    fwd, bwd = max_match_any('thetabledownthere', d), max_match_any('thetabledownthere', d, False)
    print('forward ', fwd, '\nbackward', bwd)
    assert fwd == ['theta', 'bled', 'own', 'there'] and bwd == ['the', 'table', 'down', 'there']
    assert len(fwd) == len(bwd) == 4 and not any(len(w) == 1 for w in fwd + bwd)

    # 4. byte-pair encoding continued to ten merges
    for i, (pair, n, ties) in enumerate(merges, 1):
        print(f'  merge {i}: {pair[0]} + {pair[1]}  count {n}  tied: {ties if len(ties) > 1 else ""}')
    print('  words after ten merges:', vocab)
    for w in ('newest', 'lower', 'widest', 'lowest', 'wider', 'newer'):
        print(f'  {w}: after 5 merges {bpe_apply(w, merges[:5])}; after 10 {bpe_apply(w, merges)}')
    assert [m[0] for m in merges[5:]] == MERGES_6_10, [m[0] for m in merges[5:]]


NEW_COUNTS = [11, 19, 15, 15]          # whitespace, this site's search, UAX #29, NLTK
MERGES_6_10 = [('n', 'e'), ('ne', 'w'), ('new', 'est</w>'), ('low', '</w>'), ('w', 'i')]

if __name__ == '__main__':
    reference_pass()
