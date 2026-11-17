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
    print('\n== Reference pass (Nov 2026)')
    POS = {d: {w: positions(text, w) for w in set(text.split())} for d, text in DOCS.items()}
    for w in ('to', 'be', 'or', 'not', 'question'):
        print(f'  {w:9s}', {d: POS[d][w] for d in DOCS if w in POS[d]})
    assert {d: POS[d]['to'] for d in DOCS} == {1: [1, 5], 2: [4], 3: [3, 6]}
    assert {d: POS[d]['be'] for d in DOCS} == {1: [2, 6], 2: [5], 3: [1, 9]}
    assert {d: POS[d].get('or') for d in DOCS} == {1: [3], 2: None, 3: None}
    assert {d: POS[d].get('not') for d in DOCS} == {1: [4], 2: None, 3: None}

    def phrase(words, pos):
        """Start positions of the phrase in one document; rarest word first, others checked at offsets."""
        if any(w not in pos for w in words):
            return []
        k = min(range(len(words)), key=lambda i: len(pos[words[i]]))
        return [q - k for q in pos[words[k]]
                if all(q - k + i in pos[w] for i, w in enumerate(words))]

    six = 'to be or not to be'.split()
    hits = {d: phrase(six, POS[d]) for d in DOCS}
    print('  "to be or not to be":', hits)
    assert hits == {1: [1], 2: [], 3: []}
    assert [d for d in DOCS if all(w in POS[d] for w in six)] == [1]
    assert {d: phrase(['to', 'be'], POS[d]) for d in DOCS} == {1: [1, 5], 2: [4], 3: []}
    # phrase() against a scan of the text, in both directions: for every sequence of one to three
    # words of the collection's vocabulary (occurring or not), the starts found equal the starts scanned
    vocab = sorted({w for text in DOCS.values() for w in text.split()})
    tried = found = 0
    for d, text in DOCS.items():
        toks = text.split()
        for n in (1, 2, 3):
            for words in product(vocab, repeat=n):
                scan = [i + 1 for i in range(len(toks) - n + 1) if tuple(toks[i:i + n]) == words]
                assert phrase(list(words), POS[d]) == scan
                tried += 1
                found += bool(scan)
    print(f'  phrase() equals a scan of the text on {tried:,} phrase-document pairs ({found} with an occurrence)')

    # to /k be for k = 1, 2, 3: all pairs, and the documents returned
    for k in (1, 2, 3):
        res = {d: window_proximity(POS[d]['to'], POS[d]['be'], k) for d in DOCS}
        print(f'  to /{k} be:', res)
        assert all(res[d] == brute(POS[d]['to'], POS[d]['be'], k) for d in DOCS)
    assert window_proximity(POS[3]['to'], POS[3]['be'], 1) == []
    assert window_proximity(POS[3]['to'], POS[3]['be'], 2) == [(3, 1)]
    assert window_proximity(POS[3]['to'], POS[3]['be'], 3) == [(3, 1), (6, 9)]
    assert window_proximity(POS[1]['to'], POS[1]['be'], 1) == [(1, 2), (5, 6)]
    assert window_proximity(POS[1]['to'], POS[1]['be'], 3) == [(1, 2), (5, 2), (5, 6)]
    assert window_proximity(POS[2]['to'], POS[2]['be'], 3) == [(4, 5)]
    tr = []
    window_proximity(POS[3]['to'], POS[3]['be'], 2, tr)
    assert tr == [(3, [1]), (6, [])]
    tr = []
    window_proximity(POS[3]['to'], POS[3]['be'], 3, tr)
    assert tr == [(3, [1]), (6, [9])]

    # Sentence and paragraph operators: the three texts as one document of two paragraphs.
    PARAS = [[DOCS[1], DOCS[2]], [DOCS[3]]]
    triples = {}                                        # word -> [(paragraph, sentence, position)]
    n = sent = 0
    for pi, para in enumerate(PARAS, 1):
        for text in para:
            sent += 1
            for w in text.split():
                n += 1
                triples.setdefault(w, []).append((pi, sent, n))
    assert n == 29 and sent == 3
    starts = sorted({min(t[2] for ts in triples.values() for t in ts if t[1] == k) for k in (1, 2, 3)})
    assert starts == [1, 11, 20]
    for w in ('question', 'board', 'kind', 'decided', 'be'):
        print(f'  {w:9s}', triples[w])
    assert triples['question'] == [(1, 1, 10), (1, 2, 12)] and triples['board'] == [(1, 2, 19)]
    assert triples['kind'] == [(2, 3, 29)] and triples['decided'] == [(1, 2, 16)]
    assert triples['be'] == [(1, 1, 2), (1, 1, 6), (1, 2, 15), (2, 3, 20), (2, 3, 28)]

    def same(w1, w2, level):
        """Pairs of positions of w1 and w2 in the same sentence (level 1) or paragraph (level 0)."""
        return [(a[2], b[2]) for a in triples[w1] for b in triples[w2] if a[level] == b[level]]

    def within(w1, w2, k):
        return [(a[2], b[2]) for a in triples[w1] for b in triples[w2] if abs(a[2] - b[2]) <= k]

    assert same('question', 'board', 1) == [(12, 19)] and within('question', 'board', 5) == []
    assert within('question', 'board', 7) == [(12, 19)] and within('question', 'board', 6) == []
    assert same('board', 'kind', 0) == [] and within('board', 'kind', 10) == [(19, 29)]
    assert same('question', 'board', 0) == [(10, 19), (12, 19)]
    assert same('question', 'be', 1) == [(10, 2), (10, 6), (12, 15)]

    def same_merge(l1, l2, level):
        """The same pairs by a merge on the sentence (or paragraph) number, as for docIDs."""
        out, i, j = [], 0, 0
        while i < len(l1) and j < len(l2):
            if l1[i][level] == l2[j][level]:
                unit = l1[i][level]
                i2 = i
                while i2 < len(l1) and l1[i2][level] == unit:
                    j2 = j
                    while j2 < len(l2) and l2[j2][level] == unit:
                        out.append((l1[i2][2], l2[j2][2]))
                        j2 += 1
                    i2 += 1
                i, j = i2, j2
            elif l1[i][level] < l2[j][level]:
                i += 1
            else:
                j += 1
        return out

    for w1 in triples:
        for w2 in triples:
            for level in (0, 1):
                assert same_merge(triples[w1], triples[w2], level) == same(w1, w2, level)
    print('  /s and /p by merge agree with brute force for every pair of words')

    # Smallest window containing all query terms (IIR section 7.2.2), in words.
    def smallest_window(words, pos):
        if any(w not in pos for w in words):
            return None
        best = None
        allp = sorted((q, w) for w in words for q in pos[w])
        for a in range(len(allp)):
            seen = set()
            for b in range(a, len(allp)):
                seen.add(allp[b][1])
                if len(seen) == len(words):
                    width = allp[b][0] - allp[a][0] + 1
                    if best is None or width < best[0]:
                        best = (width, allp[a][0], allp[b][0])
                    break
        return best

    q = ['to', 'be', 'question']
    wins = {d: smallest_window(q, POS[d]) for d in DOCS}
    print('  smallest windows for', q, wins)
    assert wins == {1: (6, 5, 10), 2: (4, 2, 5), 3: None}
    assert smallest_window(['strained', 'mercy'],
                           {w: [i + 1] for i, w in enumerate('the quality of mercy is not strained'.split())})[0] == 4

    print('\n== Worked problems')
    # Problem 2: Exercise 2.9 of the course text.
    EX29 = {
        'angels': {2: [36, 174, 252, 651], 4: [12, 22, 102, 432], 7: [17]},
        'fools': {2: [1, 17, 74, 222], 4: [8, 78, 108, 458], 7: [3, 13, 23, 193]},
        'fear': {2: [87, 704, 722, 901], 4: [13, 43, 113, 433], 7: [18, 328, 528]},
        'in': {2: [3, 37, 76, 444, 851], 4: [10, 20, 110, 470, 500], 7: [5, 15, 25, 195]},
        'rush': {2: [2, 66, 194, 321, 702], 4: [9, 69, 149, 429, 569], 7: [4, 14, 404]},
        'to': {2: [47, 86, 234, 999], 4: [14, 24, 774, 944], 7: [199, 319, 599, 709]},
        'tread': {2: [57, 94, 333], 4: [15, 35, 155], 7: [20, 320]},
        'where': {2: [67, 124, 393, 1001], 4: [11, 41, 101, 421, 431], 7: [16, 36, 736]},
    }
    by_doc = {d: {w: EX29[w][d] for w in EX29} for d in (2, 4, 7)}
    a = {d: phrase('fools rush in'.split(), by_doc[d]) for d in by_doc}
    b = {d: phrase('angels fear to tread'.split(), by_doc[d]) for d in by_doc}
    print('  "fools rush in":', a, ' "angels fear to tread":', b)
    assert a == {2: [1], 4: [8], 7: [3, 13]} and b == {2: [], 4: [12], 7: []}
    assert [d for d in by_doc if a[d] and b[d]] == [4]
    assert {d: phrase(['angels', 'fear'], by_doc[d]) for d in by_doc} == {2: [], 4: [12, 432], 7: [17]}
    # Problem 3: for which k do to /k be and question /k be change their answer?
    def docs_within(w1, w2, k):
        return [d for d in DOCS if w1 in POS[d] and w2 in POS[d] and brute(POS[d][w1], POS[d][w2], k)]
    mind = lambda w1, w2, d: min(abs(x - y) for x in POS[d][w1] for y in POS[d][w2])
    assert [mind('to', 'be', d) for d in DOCS] == [1, 1, 2]
    assert [mind('question', 'be', d) for d in (1, 2)] == [4, 3] and 'question' not in POS[3]
    assert docs_within('to', 'be', 1) == [1, 2] and docs_within('to', 'be', 2) == [1, 2, 3]
    assert docs_within('question', 'be', 2) == [] and docs_within('question', 'be', 3) == [2]
    assert docs_within('question', 'be', 4) == [1, 2] and docs_within('question', 'be', 50) == [1, 2]
    print('  to /k be: k=1 -> [1, 2], k>=2 -> [1, 2, 3]; question /k be: k<=2 -> [], k=3 -> [2], k>=4 -> [1, 2]')
