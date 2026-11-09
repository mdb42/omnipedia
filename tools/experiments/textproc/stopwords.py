"""Numbers behind the worked examples in the wiki article "Stop Words" (/wiki/stop-words).

On Reuters-21578 (all 10,788 NLTK documents; lowercase runs of letters, as in /wiki/term-statistics):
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
    """Runs of letters a-z after lowercasing: the tokenizer of /wiki/term-statistics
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


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
