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
