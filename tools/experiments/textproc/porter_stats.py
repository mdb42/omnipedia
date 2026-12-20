"""Checks and statistics for the wiki article "The Porter Stemmer" (/library/porter-stemmer).

1. porter_trace.stem agrees with app/porter.py and NLTK's ORIGINAL_ALGORITHM mode on the
   Reuters vocabulary plus NLTK's `words` list; writes the combined list to
   <scratch>/porter_words.txt so that the demo's JavaScript port can be checked
   against the same list (node porter_js_check.js <list> <expected>).
2. On the Reuters alphabetic vocabulary: how often each step changes a word, the
   vocabulary reduction, the distribution of the measure, and how often stemming a stem
   changes it again (idempotence).
3. How NLTK's default mode and Snowball differ from the original algorithm.

Run:  NLTK_DATA_DIR=<dir with reuters, words> python porter_stats.py [outdir]
"""
import collections
import os
import sys

import nltk

nltk.data.path.insert(0, os.environ.get('NLTK_DATA_DIR', 'nltk_data'))
from nltk.stem import PorterStemmer, SnowballStemmer  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'app'))
import porter as site_porter  # noqa: E402  (app/porter.py, which has no dependencies)
import porter_trace as pt  # noqa: E402
from stemming import vocabulary  # noqa: E402


def main(outdir):
    counts = vocabulary()
    from nltk.corpus import words as wordlist
    extra = {w.lower() for w in wordlist.words() if w.isalpha() and w.isascii()}
    allwords = sorted(set(counts) | extra)
    orig = PorterStemmer(mode=PorterStemmer.ORIGINAL_ALGORITHM).stem
    nltk_default = PorterStemmer().stem
    snow = SnowballStemmer('english').stem

    mism_site = [w for w in allwords if pt.stem(w) != site_porter.stem(w)]
    mism_nltk = [w for w in allwords if pt.stem(w) != orig(w)]
    print(f'words checked {len(allwords):,}; differ from app/porter.py: {len(mism_site)}; '
          f'differ from NLTK original: {len(mism_nltk)}', mism_nltk[:20])
    if outdir:
        os.makedirs(outdir, exist_ok=True)
        with open(os.path.join(outdir, 'porter_words.txt'), 'w', encoding='utf-8') as f:
            for w in allwords:
                f.write(f'{w}\t{site_porter.stem(w)}\n')

    vocab = sorted(counts)
    print(f'\nReuters alphabetic vocabulary: {len(vocab):,} types')
    stems = collections.Counter(pt.stem(w) for w in vocab)
    print(f'distinct stems {len(stems):,} ({100 * len(stems) / len(vocab):.1f}% of the vocabulary)')
    fired = collections.Counter()
    changed_any = 0
    nsteps = collections.Counter()
    for w in vocab:
        out, steps = pt.trace(w)
        k = 0
        for r in steps:
            if r['fired'] and r['out'] != r['in']:
                fired[r['step']] += 1
                k += 1
        nsteps[k] += 1
        changed_any += out != w
    print(f'words changed at all: {changed_any:,} ({100 * changed_any / len(vocab):.1f}%)')
    for s in ['1a', '1b', '1c', '2', '3', '4', '5a', '5b']:
        print(f'  step {s:3s} changes {fired[s]:6,d} words ({100 * fired[s] / len(vocab):5.1f}%)')
    print('  number of steps that change a word:', sorted(nsteps.items()))
    mdist = collections.Counter(min(pt.measure(w), 6) for w in vocab)
    print('  measure of whole words (6 = 6 or more):', sorted(mdist.items()))

    again = [(w, pt.stem(w), pt.stem(pt.stem(w))) for w in vocab if pt.stem(pt.stem(w)) != pt.stem(w)]
    print(f'\nnot idempotent: {len(again):,} of {len(vocab):,} words ({100 * len(again) / len(vocab):.1f}%) '
          'change again when their stem is stemmed')
    byfreq = sorted(again, key=lambda t: -counts[t[0]])
    print('  most frequent:', byfreq[:15])
    chains = {}
    for w in vocab:
        ch = [w]
        while pt.stem(ch[-1]) != ch[-1]:
            ch.append(pt.stem(ch[-1]))
        chains[w] = ch
    dist = collections.Counter(len(ch) - 1 for ch in chains.values())
    print('  number of applications that change the word (0 = already a fixed point):', sorted(dist.items()))
    print('  longest chain:', max(chains.values(), key=len))

    d_default = [w for w in vocab if orig(w) != nltk_default(w)]
    d_snow = [w for w in vocab if orig(w) != snow(w)]
    print(f'\nNLTK default mode differs from the original on {len(d_default):,} words '
          f'({100 * len(d_default) / len(vocab):.1f}%); e.g.',
          [(w, orig(w), nltk_default(w)) for w in sorted(d_default, key=lambda w: -counts[w])[:12]])
    print(f'Snowball differs from the original on {len(d_snow):,} words ({100 * len(d_snow) / len(vocab):.1f}%); e.g.',
          [(w, orig(w), snow(w)) for w in sorted(d_snow, key=lambda w: -counts[w])[:15]])

    # -- the numbers the article "The Porter Stemmer" gives (Dec 2026)
    assert (len(allwords), len(mism_site), len(mism_nltk)) == (251369, 0, 0)
    assert (len(vocab), len(stems), changed_any) == (28390, 20906, 14669)
    assert [fired[s] for s in ['1a', '1b', '1c', '2', '3', '4', '5a', '5b']] == [4619, 3789, 1821, 1007, 398, 3683, 3215, 266]
    assert nsteps[0] == 13721 and len(again) == 1134 and round(100 * len(again) / len(vocab), 1) == 4.0
    assert [dist[k] for k in (2, 3, 4)] == [1076, 57, 1]
    assert max(chains.values(), key=len) == ['rapeseeed', 'rapesee', 'rapese', 'rapes', 'rape']
    assert (len(d_default), round(100 * len(d_default) / len(vocab), 1)) == (590, 2.1)
    assert (len(d_snow), round(100 * len(d_snow) / len(vocab), 1)) == (1160, 4.1)
    print('reference-pass checks ok')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1] if len(sys.argv) > 1 else None)
