"""Positional intersection traces and Cranfield index statistics for the phrase-queries article.

Run: python phrase_queries.py
Cranfield is read from the ir_datasets cache (~/.ir_datasets/cranfield/cran.tar.gz,
the original cran.all.1400 file); set CRAN_TAR to point elsewhere.
Tokens: lowercase [a-z0-9]+ runs of title and abstract, no stop list, no stemming.
"""
import os
import random
import re
import tarfile
from collections import defaultdict
from itertools import product

DOCS = {1: 'to be or not to be that is the question',
        2: 'the question is to be decided by the board',
        3: 'be sure to read it to them and be kind'}

# IIR Figure 2.11, document 4
TO4 = [8, 16, 190, 429, 433]
BE4 = [17, 191, 291, 430, 434]


def positions(text, word):
    return [i + 1 for i, w in enumerate(text.split()) if w == word]


def phrase_merge(p1, p2, offset=1, trace=None):
    """Positions q in p1 with q + offset in p2, by a single merge of the two sorted lists."""
    i = j = 0
    out = []
    while i < len(p1) and j < len(p2):
        want = p1[i] + offset
        if p2[j] == want:
            act = f'{p2[j]} = {p1[i]} + {offset}: match'
            out.append((p1[i], p2[j])); i += 1; j += 1
        elif p2[j] < want:
            act = f'{p2[j]} < {want}: advance second'
            j += 1
        else:
            act = f'{p2[j]} > {want}: advance first'
            i += 1
        if trace is not None:
            trace.append((p1[i - 1] if act.endswith('first') or act.endswith('match') else p1[i],
                           want, p2[j - 1] if not act.endswith('first') else p2[j], act))
    return out


def window_proximity(p1, p2, k, trace=None):
    """Pairs (a, b) with |a - b| <= k, in linear time plus output (IIR Figure 2.12, per document).
    The window holds positions of the second term within k of the current first-term position."""
    out, window, j = [], [], 0
    for a in p1:
        while j < len(p2) and p2[j] <= a + k:     # admit positions up to a + k
            window.append(p2[j]); j += 1
        while window and window[0] < a - k:       # drop positions more than k behind
            window.pop(0)
        out += [(a, b) for b in window]
        if trace is not None:
            trace.append((a, list(window)))
    return out


def brute(p1, p2, k):
    return [(a, b) for a in p1 for b in p2 if abs(a - b) <= k]


def cranfield():
    path = os.environ.get('CRAN_TAR', os.path.expanduser('~/.ir_datasets/cranfield/cran.tar.gz'))
    with tarfile.open(path) as tf:
        raw = tf.extractfile('cran.all.1400').read().decode('latin-1')
    docs = []
    for rec in raw.split('.I ')[1:]:
        t = re.search(r'\.T\n(.*?)\n\.A', rec, re.S)
        w = re.search(r'\.W\n(.*)', rec, re.S)
        text = ((t.group(1) if t else '') + ' ' + (w.group(1) if w else '')).lower()
        docs.append(re.findall(r'[a-z0-9]+', text))
    return docs


if __name__ == '__main__':
    print('== the three-document example')
    for d, text in DOCS.items():
        print(f'  doc {d}: to {positions(text, "to")}  be {positions(text, "be")}')
    for d, text in DOCS.items():
        to, be = positions(text, 'to'), positions(text, 'be')
        print(f'  doc {d}: "to be" {phrase_merge(to, be)}   to /2 be {window_proximity(to, be, 2)}')
        assert window_proximity(to, be, 2) == brute(to, be, 2)

    print('== IIR Figure 2.11, doc 4, phrase "to be" by merge')
    tr = []
    print('  matches', phrase_merge(TO4, BE4, 1, tr))
    for row in tr:
        print('   ', row)
    hits = [q for q in TO4 if q + 1 in BE4 and q + 4 in TO4 and q + 5 in BE4]
    print('  "to be or not to be" candidates from to/be alone (to@p, be@p+1, to@p+4, be@p+5):', hits)
    print('== window algorithm, doc 4, to /3 be')
    tr = []
    res = window_proximity(TO4, BE4, 3, tr)
    for row in tr:
        print('   ', row)
    print('  pairs', res)
    assert res == brute(TO4, BE4, 3)

    rng = random.Random(1)
    for _ in range(500):
        a = sorted(rng.sample(range(60), rng.randint(0, 12)))
        b = sorted(rng.sample(range(60), rng.randint(0, 12)))
        k = rng.randint(0, 5)
        assert window_proximity(a, b, k) == brute(a, b, k)
        assert [x for x, _ in phrase_merge(a, b)] == [x for x in a if x + 1 in b]
    print('window and merge algorithms checked against brute force on 500 random cases')

    print('== Cranfield statistics')
    docs = cranfield()
    words, biwords = defaultdict(set), defaultdict(set)
    tokens = 0
    for d, toks in enumerate(docs):
        tokens += len(toks)
        for w in toks:
            words[w].add(d)
        for a, b in zip(toks, toks[1:]):
            biwords[(a, b)].add(d)
    postings = sum(len(v) for v in words.values())
    bipostings = sum(len(v) for v in biwords.values())
    print(f'  documents {len(docs)}, tokens {tokens:,}')
    print(f'  distinct words {len(words):,}, distinct biwords {len(biwords):,}, ratio {len(biwords) / len(words):.1f}')
    print(f'  docID postings {postings:,}; positional entries {tokens:,}; ratio {tokens / postings:.2f}')
    print(f'  biword postings {bipostings:,}')
    # three-word phrases: biword conjunction versus the exact phrase
    tri = defaultdict(set)
    for d, toks in enumerate(docs):
        for g in zip(toks, toks[1:], toks[2:]):
            tri[g].add(d)
    cand_total = true_total = 0
    worst = []
    for g, true in tri.items():
        cand = biwords[g[:2]] & biwords[g[1:]]
        cand_total += len(cand)
        true_total += len(true)
        if len(cand) > len(true):
            worst.append((len(cand) - len(true), len(cand), len(true), g))
    print(f'  distinct 3-word phrases {len(tri):,}; summed biword-AND candidates {cand_total:,}, '
          f'true matches {true_total:,}, false positives {cand_total - true_total:,} '
          f'({(cand_total - true_total) / cand_total:.1%} of candidates)')
    print(f'  phrases with at least one false positive: {len(worst):,}')
    # split by whether the phrase contains a stop word (the site's stop list, app/search.py)
    stop = set('a an and are as at be but by for if in into is it no not of on or such that the their '
               'then there these they this to was will with'.split())
    split = {True: [0, 0], False: [0, 0]}
    for g, true in tri.items():
        cand = len(biwords[g[:2]] & biwords[g[1:]])
        s = split[any(w in stop for w in g)]
        s[0] += cand
        s[1] += cand - len(true)
    for has, (cand, fp) in split.items():
        print(f'  phrases {"with" if has else "without"} a stop word: candidates {cand:,}, '
              f'false positives {fp:,} ({fp / cand:.1%})')
    print(f'  share of false positives from phrases with a stop word: '
          f'{split[True][1] / (split[True][1] + split[False][1]):.1%}')
    worst.sort(reverse=True)
    for row in worst[:8]:
        print('   ', row)
    # a content-word example
    for g in [('boundary', 'layer', 'flow'), ('heat', 'transfer', 'rate'), ('shock', 'wave', 'boundary'),
              ('mach', 'number', 'range'), ('flow', 'field', 'behind')]:
        if g in tri:
            cand = biwords[g[:2]] & biwords[g[1:]]
            print(f'    {" ".join(g)}: candidates {len(cand)}, true {len(tri[g])}')

    # The Arctic sentences of /wiki/inverted-index (tools/experiments/indexing/toy_index.py):
    # positions count every word, stop words included; terms are Porter stems.
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'app'))
    from porter import stem
    arctic = {1: 'Arctic sea ice is declining as the climate warms.',
              2: 'A warming climate threatens Arctic seabirds and their food.'}
    arctic_stop = {'a', 'and', 'as', 'in', 'is', 'of', 'the', 'their'}
    print('== Arctic d1, d2: positions of warm and climat')
    for d, text in arctic.items():
        toks = re.findall(r'[a-z]+', text.lower())
        pos = defaultdict(list)
        for i, tok in enumerate(toks, 1):
            if tok not in arctic_stop:
                pos[stem(tok)].append(i)
        w, c = pos['warm'], pos['climat']
        print(f'  d{d}: warm {w} climat {c}; phrase "warm climat" {phrase_merge(w, c)}; '
              f'warm /1 climat {window_proximity(w, c, 1)}')
