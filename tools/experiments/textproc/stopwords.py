"""Numbers behind the worked examples in the wiki article "Stop Words" (/library/stop-words).

On Reuters-21578 (all 10,788 NLTK documents; lowercase runs of letters, as in /library/term-statistics):
1. The most frequent terms, which stop lists contain them, and their document frequency.
2. Share of tokens (positional postings) and of document postings removed by Lucene's
   33-word English list, NLTK's 198-word list, and frequency-derived lists of the same sizes.
3. IDF of stop words and content words.
4. The example queries of Manning, Raghavan and Schutze (2008, 2.2.2) under each list.

Run:  NLTK_DATA_DIR=<dir with reuters, stopwords> python stopwords.py
"""
import collections
import math
import os
import sys

import nltk
import regex

nltk.data.path.insert(0, os.environ.get('NLTK_DATA_DIR', 'nltk_data'))

# Lucene's EnglishAnalyzer.ENGLISH_STOP_WORDS_SET (also this site's search stop list).
LUCENE = frozenset("""a an and are as at be but by for if in into is it no not of on or
such that the their then there these they this to was will with""".split())


def nltk_list():
    from nltk.corpus import stopwords
    return frozenset(stopwords.words('english'))


def tokens(text):
    """Runs of letters a-z after lowercasing: the tokenizer of /library/term-statistics
    (tools/experiments/indexing/reuters_data.py), so that the counts agree with it."""
    return regex.findall(r'[a-z]+', text.lower())


def collection():
    """(number of documents, collection frequency, document frequency)."""
    from nltk.corpus import reuters
    cf, df = collections.Counter(), collections.Counter()
    ids = reuters.fileids()
    for f in ids:
        toks = tokens(reuters.raw(f))
        cf.update(toks)
        df.update(set(toks))
    return len(ids), cf, df


def main():
    N, cf, df = collection()
    NLTK = nltk_list()
    ntok = sum(cf.values())
    npost = sum(df.values())
    print(f'documents {N:,}  tokens {ntok:,}  types {len(cf):,}  document postings {npost:,}')
    ranked = [t for t, _ in sorted(cf.items(), key=lambda kv: (-kv[1], kv[0]))]

    print('\n== top 40 terms ==  rank term cf %tokens cum% df %docs lucene nltk')
    cum = 0
    for r, t in enumerate(ranked[:40], 1):
        cum += cf[t]
        print(f'{r:3d} {t:8s} {cf[t]:7,d} {100 * cf[t] / ntok:5.2f} {100 * cum / ntok:5.1f} {df[t]:6,d} '
              f'{100 * df[t] / N:5.1f} {"L" if t in LUCENE else "-"} {"N" if t in NLTK else "-"}')
    top50 = ranked[:50]
    print('top 50 not on NLTK list:', [t for t in top50 if t not in NLTK])
    print('top 50 on NLTK but not Lucene:', [t for t in top50 if t in NLTK and t not in LUCENE])

    print('\n== list sizes and savings ==')
    lists = [('Lucene (33)', LUCENE), ('NLTK (198)', NLTK),
             ('top 33 by cf', frozenset(ranked[:33])), ('top 198 by cf', frozenset(ranked[:198]))]
    for name, L in lists:
        t = sum(cf[w] for w in L)
        p = sum(df[w] for w in L)
        present = sum(1 for w in L if w in cf)
        print(f'  {name:15s} tokens removed {100 * t / ntok:5.1f}%   document postings removed {100 * p / npost:5.1f}%'
              f'   (list words present: {present})')
    for k in (1, 10, 25, 33, 50, 100, 198, 500):
        print(f'  top {k:3d}: {100 * sum(cf[w] for w in ranked[:k]) / ntok:5.1f}% of tokens,'
              f' {100 * sum(df[w] for w in ranked[:k]) / npost:5.1f}% of document postings')
    lucene_ranks = sorted(ranked.index(w) + 1 for w in LUCENE if w in cf)
    print('  ranks of Lucene words:', lucene_ranks)

    print('\n== idf = log10(N/df) ==')
    for w in ['the', 'of', 'said', 'to', 'and', 'mln', 'it', 'not', 'oil', 'wheat', 'coffee', 'cocoa']:
        print(f'  {w:7s} df {df[w]:6,d}  idf {math.log10(N / df[w]):.3f}')

    print('\n== example queries ==')
    for q in ['to be or not to be', 'the who', 'flights to london', 'flights from london', 'vitamin a',
              'let it be', 'president of the united states']:
        words = q.split()
        print(f'  {q!r:34s} Lucene -> {[w for w in words if w not in LUCENE]}  NLTK -> {[w for w in words if w not in NLTK]}')
    print('\n== stories without "the" ==')
    import re
    import statistics
    from nltk.corpus import reuters
    no = [f for f in reuters.fileids() if 'the' not in tokens(reuters.raw(f))]
    print(f'  {len(no):,} stories; containing "vs": {sum(1 for f in no if re.search(r"vs", reuters.raw(f)))}; '
          f'median length {statistics.median(len(tokens(reuters.raw(f))) for f in no)} tokens')
    print('  NLTK entries never seen as tokens:', sorted(w for w in NLTK if cf[w] == 0))
    print(f'  the: cf/df = {cf["the"] / df["the"]:.2f}; cocoa idf / the idf = '
          f'{math.log10(N / df["cocoa"]) / math.log10(N / df["the"]):.1f}')
    return N, cf, df, ranked, NLTK


# Table 5.1 of Manning, Raghavan and Schutze (2008, p. 80), Reuters-RCV1:
# (distinct) terms, nonpositional postings, tokens; and the line each row's reduction is measured from.
TABLE_5_1 = [
    ('unfiltered', 484494, 109971179, 197879290, None),
    ('no numbers', 473723, 100680242, 179158204, 'unfiltered'),
    ('case folding', 391523, 96969056, 179158204, 'no numbers'),
    ('30 stop words', 391493, 83390443, 121857825, 'case folding'),
    ('150 stop words', 391373, 67001847, 94516599, 'case folding'),
    ('stemming', 322383, 63812300, 94516599, '150 stop words'),
]
# The whole-number percentages the book prints: (delta, cumulative) for terms, postings, tokens.
BOOK_PCT = {
    'no numbers': ((2, 2), (8, 8), (9, 9)),
    'case folding': ((17, 19), (3, 12), (0, 9)),
    '30 stop words': ((0, 19), (14, 24), (31, 38)),
    '150 stop words': ((0, 19), (30, 39), (47, 52)),
    'stemming': ((17, 33), (4, 42), (0, 52)),
}


def reference_pass(N, cf, df, ranked, NLTK):
    print('\n== Reference pass (Nov 2026)')
    ntok, npost = sum(cf.values()), sum(df.values())
    assert (N, ntok, len(cf), npost) == (10788, 1330267, 29187, 725793)
    assert len(LUCENE) == 33 and len(NLTK) == 198

    # -- Table 5.1 of Manning, Raghavan and Schütze (2008): reductions recomputed from its counts
    rows = {r[0]: r for r in TABLE_5_1}
    base = rows['unfiltered']
    print('Table 5.1 (RCV1): reduction from the reference line / from unfiltered, in percent')
    for name, terms, post, toks, ref in TABLE_5_1[1:]:
        out = []
        for col, val in ((1, terms), (2, post), (3, toks)):
            d = 100 * (1 - val / rows[ref][col])
            t = 100 * (1 - val / base[col])
            bd, bt = BOOK_PCT[name][col - 1]
            assert abs(d - bd) < 1 and abs(t - bt) < 1, (name, col, d, t)     # the book's figures, to within a point
            out.append(f'{d:5.1f} / {t:4.1f}')
        print(f'  {name:15s} terms {out[0]}   postings {out[1]}   tokens {out[2]}')
    # The page's second table, derived from the rows above (the counts themselves are copied from the book,
    # so these lines check the derivation, not the book).
    def reductions(name):
        row, ref = rows[name], rows[rows[name][4]]
        return tuple(f'{100 * (1 - row[c] / ref[c]):.1f}' for c in (1, 2, 3))

    page_table = {'case folding': ('17.4', '3.7', '0.0'), '30 stop words': ('0.0', '14.0', '32.0'),
                  '150 stop words': ('0.0', '30.9', '47.2'), 'stemming': ('17.6', '4.8', '0.0')}
    for name, want in page_table.items():
        assert reductions(name) == want, (name, reductions(name))
    assert rows['case folding'][1] - rows['30 stop words'][1] == 30
    assert rows['case folding'][1] - rows['150 stop words'][1] == 150
    top30 = sum(cf[w] for w in ranked[:30]) / ntok
    print(f'Reuters-21578: the 30 most frequent terms are {top30:.1%} of the tokens')
    assert f'{top30:.1%}' == '34.6%'

    print('\n-- Worked problems')
    # Exercise 5.1 of Manning, Raghavan and Schütze (2008): one machine word (4 bytes) per nonpositional posting
    for name, _, post, _, _ in TABLE_5_1:
        print(f'  {name:15s} {post:>12,d} postings x 4 bytes = {post * 4:>12,d} bytes = {post * 4 / 1e6:.0f} MB')
    assert [round(r[2] * 4 / 1e6) for r in TABLE_5_1] == [440, 403, 388, 334, 268, 255]
    table_5_6_uncompressed_mb, table_4_2_round = 400.0, 100_000_000        # copied from the book
    exact = rows['case folding'][2]
    print(f'  Table 5.6: {table_5_6_uncompressed_mb} MB = {table_4_2_round:,} x 4 bytes; the case-folding line has '
          f'{exact:,} postings, {1 - exact / table_4_2_round:.1%} fewer; all steps together cut '
          f'{1 - rows["stemming"][2] / rows["unfiltered"][2]:.0%}')
    assert table_4_2_round * 4 / 1e6 == table_5_6_uncompressed_mb and round(exact, -8) == table_4_2_round
    assert f'{1 - exact / table_4_2_round:.1%}' == '3.0%'
    assert f'{1 - rows["stemming"][2] / rows["unfiltered"][2]:.0%}' == '42%'
    assert f'{100 * (1 - rows["30 stop words"][3] / rows["case folding"][3]):.1f}' == '32.0'    # the rule of 30

    # Removing one word: "the" in a positional and in a nonpositional index
    print(f'  the: {cf["the"]:,} of {ntok:,} tokens = {cf["the"] / ntok:.2%}; '
          f'{df["the"]:,} of {npost:,} document postings = {df["the"] / npost:.2%}; '
          f'ratio {cf["the"] / ntok / (df["the"] / npost):.1f}; cf/df {cf["the"] / df["the"]:.2f}; '
          f'tokens per document posting overall {ntok / npost:.2f}')
    assert (cf['the'], df['the']) == (69277, 6951)
    assert f'{cf["the"] / ntok:.2%}' == '5.21%' and f'{df["the"] / npost:.2%}' == '0.96%'
    assert f'{cf["the"] / df["the"]:.2f}' == '9.97' and f'{ntok / npost:.2f}' == '1.83'
    assert f'{cf["the"] / df["the"] / (ntok / npost):.1f}' == '5.4'

    # idf: which document frequency gives a weight below 0.1, and does any term reach it
    need = N * 10 ** -0.1
    top_df = max(df.items(), key=lambda kv: kv[1])
    print(f'  idf < 0.1 needs df > N * 10^-0.1 = {need:.0f}; largest df is {top_df}; idf(to) = '
          f'{math.log10(N / df["to"]):.3f}; idf at df = N/2: {math.log10(2):.3f}; terms with df > N/2: '
          f'{sorted(t for t in df if df[t] > N / 2)}')
    assert round(need) == 8569 and top_df == ('of', 7622) and df['to'] == 6944
    assert f'{math.log10(N / 6944):.3f}' == '0.191' and f'{math.log10(N / 7622):.3f}' == '0.151'
    assert sorted(t for t in df if df[t] > N / 2) == ['a', 'and', 'for', 'in', 'lt', 'of', 'said', 'the', 'to']

    # Four more queries under the two lists
    expect = {'who are you': (['who', 'you'], []), 'as you like it': (['you', 'like'], ['like']),
              'the the': ([], []), 'take that': (['take'], ['take'])}
    for q, (lu, nl) in expect.items():
        words = q.split()
        got = ([w for w in words if w not in LUCENE], [w for w in words if w not in NLTK])
        print(f'  {q!r:18s} Lucene -> {got[0]}  NLTK -> {got[1]}')
        assert got == (lu, nl), (q, got)

    # A common-word pair as an index term: "to be" on Reuters
    from nltk.corpus import reuters
    pair_docs = pair_occ = both = 0
    for f in reuters.fileids():
        toks = tokens(reuters.raw(f))
        n = sum(1 for a, b in zip(toks, toks[1:]) if (a, b) == ('to', 'be'))
        pair_occ += n
        pair_docs += n > 0
        both += 'to' in toks and 'be' in toks
    print(f'  to: cf {cf["to"]:,} df {df["to"]:,}; be: cf {cf["be"]:,} df {df["be"]:,}; documents with both {both:,}; '
          f'"to be" adjacent: {pair_occ:,} occurrences in {pair_docs:,} documents; positions read without the pair '
          f'{cf["to"] + cf["be"]:,}, {(cf["to"] + cf["be"]) / pair_occ:.0f} times the pair list')
    assert (cf['to'], cf['be'], df['be']) == (36401, 6357, 2928)
    assert (pair_docs, pair_occ, both) == (1238, 1637, 2846)
    assert cf['to'] + cf['be'] == 42758 and round(42758 / 1637) == 26 and both - pair_docs == 1608
    return pair_docs, pair_occ, both


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    reference_pass(*main())
