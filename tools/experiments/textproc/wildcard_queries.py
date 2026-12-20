"""Worked examples and measurements for /library/wildcard-queries.

Run:  NLTK_DATA_DIR=<dir with corpora/reuters> python wildcard_queries.py

Four ways to answer a wildcard pattern over a dictionary of terms, each checked against a
brute-force regular-expression match:

  1. a sorted dictionary (the leaf order of a search tree) for trailing wildcards, a reversed
     one for leading wildcards, and their intersection for one wildcard in the middle;
  2. a small B-tree-style search tree with at most four children per node (lookup trace only);
  3. a permuterm index: every rotation of term + '$', sorted;
  4. a k-gram index (k = 2 and k = 3) with a post-filtering step.

Part A works every query form on a 20-term vocabulary drawn from Reuters-21578. Part B builds
both indexes for the whole Reuters-21578 vocabulary (29,187 terms, the tokenizer of
tools/experiments/indexing/reuters_data.py), reports their sizes, and answers 1,000 random
patterns (seed 790) by every method. Part C counts what a wildcard costs in terms and postings.
"""
import bisect
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'indexing'))

SEED = 790


# ---------------------------------------------------------------- brute force
def regex_match(pattern, terms):
    rx = re.compile('^' + '.*'.join(re.escape(p) for p in pattern.split('*')) + '$')
    return sorted(t for t in terms if rx.match(t))


def matches(pattern, term):
    return bool(re.match('^' + '.*'.join(re.escape(p) for p in pattern.split('*')) + '$', term))


# ---------------------------------------------------------------- 1. sorted dictionaries
def prefix_range(sorted_keys, prefix):
    """Half-open index range of the keys that begin with prefix, by two binary searches."""
    lo = bisect.bisect_left(sorted_keys, prefix)
    if not prefix:
        return lo, len(sorted_keys)
    upper = prefix[:-1] + chr(ord(prefix[-1]) + 1)       # the smallest string above every prefix...
    return lo, bisect.bisect_left(sorted_keys, upper)


class Trees:
    """A forward and a reverse sorted dictionary."""

    def __init__(self, terms):
        self.fwd = sorted(terms)
        self.rev = sorted(t[::-1] for t in terms)

    def trailing(self, prefix):
        lo, hi = prefix_range(self.fwd, prefix)
        return self.fwd[lo:hi]

    def leading(self, suffix):
        lo, hi = prefix_range(self.rev, suffix[::-1])
        return sorted(r[::-1] for r in self.rev[lo:hi])

    def candidates(self, pattern):
        """Terms with the pattern's first part as prefix and last part as suffix (before any check)."""
        parts = pattern.split('*')
        if len(parts) == 1:
            i = bisect.bisect_left(self.fwd, pattern)
            return [pattern] if i < len(self.fwd) and self.fwd[i] == pattern else []
        x, z = parts[0], parts[-1]
        if x and z:
            return sorted(set(self.trailing(x)) & set(self.leading(z)))
        if x:
            return self.trailing(x)
        if z:
            return self.leading(z)
        return list(self.fwd)

    def lookup(self, pattern):
        return [t for t in self.candidates(pattern) if matches(pattern, t)]


# ---------------------------------------------------------------- 2. a small search tree
def build_tree(sorted_terms, leaf_size=3, fanout=4):
    """Bulk-loaded search tree: terms in the leaves, separator keys in the internal nodes.
    A node is ('leaf', [terms]) or ('node', [separators], [children]); separator i is the
    smallest term under child i + 1."""
    level = [('leaf', sorted_terms[i:i + leaf_size]) for i in range(0, len(sorted_terms), leaf_size)]
    while len(level) > 1:
        groups, i = [], 0
        while i < len(level):
            take = fanout if len(level) - i - fanout != 1 else fanout - 1   # never leave one child alone
            groups.append(level[i:i + take])
            i += take
        level = [('node', [smallest(c) for c in g[1:]], g) for g in groups]
    return level[0]


def smallest(node):
    return node[1][0] if node[0] == 'leaf' else smallest(node[2][0])


def tree_height(node):
    return 1 if node[0] == 'leaf' else 1 + tree_height(node[2][0])


def tree_descend(node, key, trace):
    """Follow the path to the leaf that would hold key; record the comparisons made."""
    while node[0] == 'node':
        seps, i = node[1], 0
        while i < len(seps) and key >= seps[i]:
            i += 1
        trace.append((list(seps), i))
        node = node[2][i]
    return node


def leaves(node):
    if node[0] == 'leaf':
        return [node[1]]
    return [lf for c in node[2] for lf in leaves(c)]


# ---------------------------------------------------------------- 3. permuterm index
def rotations(term):
    s = term + '$'
    return [s[i:] + s[:i] for i in range(len(s))]


class Permuterm:
    def __init__(self, terms):
        pairs = sorted((r, t) for t in terms for r in rotations(t))
        self.keys = [r for r, _ in pairs]
        self.terms = [t for _, t in pairs]

    @staticmethod
    def key(pattern):
        """The prefix to look up, and whether the hits still need checking against the pattern."""
        parts = pattern.split('*')
        if len(parts) == 1:
            return pattern + '$', False, True                # exact rotation term$
        x, z = parts[0], parts[-1]
        if len(parts) == 2:
            return z + '$' + x, False, False                 # X*Z -> Z$X*
        if not x and not z and len(parts) == 3:
            return parts[1], False, False                    # *Y* -> Y*
        if not x and not z:
            return parts[1], True, False                     # *Y*...* -> Y*, then filter
        return z + '$' + x, True, False                      # X*Y*Z -> Z$X*, then filter

    def candidates(self, pattern):
        key, _, exact = self.key(pattern)
        if exact:
            i = bisect.bisect_left(self.keys, key)
            return [self.terms[i]] if i < len(self.keys) and self.keys[i] == key else []
        lo, hi = prefix_range(self.keys, key)
        return sorted(set(self.terms[lo:hi]))

    def lookup(self, pattern):
        cands = self.candidates(pattern)
        return [t for t in cands if matches(pattern, t)] if self.key(pattern)[1] else cands


# ---------------------------------------------------------------- 4. k-gram index
def kgrams(term, k):
    s = '$' + term + '$'
    return {s[i:i + k] for i in range(len(s) - k + 1)}


def query_grams(pattern, k):
    parts = pattern.split('*')
    parts[0] = '$' + parts[0]
    parts[-1] = parts[-1] + '$'
    return sorted({p[i:i + k] for p in parts for i in range(len(p) - k + 1)})


class KGram:
    def __init__(self, terms, k):
        self.k = k
        self.terms = sorted(terms)
        self.postings = {}
        for i, t in enumerate(self.terms):
            for g in kgrams(t, k):
                self.postings.setdefault(g, []).append(i)

    def candidates(self, pattern):
        grams = query_grams(pattern, self.k)
        if not grams:                                        # every piece is shorter than k
            return list(self.terms)
        lists = sorted((self.postings.get(g, []) for g in grams), key=len)
        ids = set(lists[0])
        for lst in lists[1:]:
            ids &= set(lst)
        return [self.terms[i] for i in sorted(ids)]

    def lookup(self, pattern):
        return [t for t in self.candidates(pattern) if matches(pattern, t)]


# ================================================================ Part A: twenty terms
SMALL = ['amount', 'common', 'main', 'major', 'man', 'manner', 'margin', 'miner', 'minor', 'monday',
         'money', 'monitor', 'month', 'motion', 'red', 'reduce', 'retired', 'salmon', 'salomon', 'simon']


def part_a():
    print('== Part A: the 20-term vocabulary')
    assert SMALL == sorted(SMALL) and len(SMALL) == 20
    tr, pm, k2, k3 = Trees(SMALL), Permuterm(SMALL), KGram(SMALL, 2), KGram(SMALL, 3)
    chars = sum(len(t) for t in SMALL)
    print(f'terms {len(SMALL)}, characters {chars}, rotations {len(pm.keys)}')
    assert chars == 109 and len(pm.keys) == chars + len(SMALL) == 129

    # sorted dictionary and reverse dictionary
    assert prefix_range(tr.fwd, 'mon') == (9, 13) and tr.fwd[9:13] == ['monday', 'money', 'monitor', 'month']
    assert tr.fwd[8] == 'minor' and tr.fwd[13] == 'motion'
    lo, hi = prefix_range(tr.rev, 'nom')
    print('reverse dictionary:', tr.rev)
    print('  keys beginning nom:', lo, hi, tr.rev[lo:hi])
    assert tr.rev[lo:hi] == ['nomis', 'nomlas', 'nommoc', 'nomolas'] and (lo, hi) == (8, 12)
    assert tr.leading('mon') == ['common', 'salmon', 'salomon', 'simon']
    # one wildcard in the middle: intersect, then check the length
    assert tr.trailing('m') == SMALL[2:14] and len(tr.trailing('m')) == 12
    assert tr.leading('n') == ['common', 'main', 'man', 'margin', 'motion', 'salmon', 'salomon', 'simon']
    assert tr.candidates('m*n') == ['main', 'man', 'margin', 'motion'] == tr.lookup('m*n')
    assert tr.trailing('ma') == ['main', 'major', 'man', 'manner', 'margin'] and tr.leading('an') == ['man']
    assert tr.candidates('ma*an') == ['man'] and tr.lookup('ma*an') == [] and len('man') < len('ma') + len('an')

    # search tree with at most four children per node
    tree = build_tree(SMALL)
    lv = leaves(tree)
    print('tree height', tree_height(tree), 'leaves', lv)
    print('root', tree[1], 'children', [c[1] for c in tree[2]])
    trace = []
    leaf = tree_descend(tree, 'mon', trace)
    print('descent for mon:', trace, '->', leaf[1])
    assert tree_height(tree) == 3 and len(lv) == 7 and [len(x) for x in lv] == [3, 3, 3, 3, 3, 3, 2]
    assert tree[1] == ['month'] and [c[1] for c in tree[2]] == [['major', 'margin', 'monday'], ['reduce', 'salomon']]
    assert trace == [(['month'], 0), (['major', 'margin', 'monday'], 2)] and leaf[1] == ['margin', 'miner', 'minor']
    # scanning on from that leaf collects the range
    flat = [t for lf in lv for t in lf]
    start = flat.index(leaf[1][0])
    got = []
    for t in flat[start:]:
        if t >= 'moo':
            stop = t
            break
        if t.startswith('mon'):
            got.append(t)
    assert got == ['monday', 'money', 'monitor', 'month'] and stop == 'motion'

    # permuterm
    print('rotations of man:', rotations('man'), '; of money:', rotations('money'))
    assert rotations('man') == ['man$', 'an$m', 'n$ma', '$man']
    assert rotations('money') == ['money$', 'oney$m', 'ney$mo', 'ey$mon', 'y$mone', '$money']
    rules = {'money': 'money$', 'mon*': '$mon', '*mon': 'mon$', 'm*n': 'n$m', '*mon*': 'mon', 'm*n*r': 'r$m',
             'ma*an': 'an$ma', 'red*': '$red'}
    for pat, key in rules.items():
        assert pm.key(pat)[0] == key, pat
    lo, hi = prefix_range(pm.keys, 'n$m')
    print('permuterm keys beginning n$m:', list(zip(pm.keys[lo:hi], pm.terms[lo:hi])))
    assert list(zip(pm.keys[lo:hi], pm.terms[lo:hi])) == [('n$ma', 'man'), ('n$mai', 'main'), ('n$margi', 'margin'),
                                                          ('n$motio', 'motion')]
    assert pm.candidates('m*n*r') == ['major', 'manner', 'miner', 'minor', 'monitor']
    assert pm.lookup('m*n*r') == ['manner', 'miner', 'minor', 'monitor']
    assert pm.candidates('ma*an') == []
    lo, hi = prefix_range(pm.keys, 'm')              # *m*: a term with two m's is reached twice
    assert [k for k, t in zip(pm.keys[lo:hi], pm.terms[lo:hi]) if t == 'common'] == ['mmon$co', 'mon$com']
    assert hi - lo == 18 and len(set(pm.terms[lo:hi])) == 17 == len(regex_match('*m*', SMALL))
    lo, hi = prefix_range(pm.keys, 'mon')
    print('permuterm keys beginning mon:', pm.keys[lo:hi])
    assert hi - lo == 8 and len(set(pm.terms[lo:hi])) == 8

    # k-gram indexes
    print('bigrams of man:', sorted(kgrams('man', 2)), '; trigrams of money:', sorted(kgrams('money', 3)))
    assert sorted(kgrams('man', 2)) == ['$m', 'an', 'ma', 'n$']
    assert sorted(kgrams('money', 3)) == ['$mo', 'ey$', 'mon', 'ney', 'one']
    post2 = sum(len(p) for p in k2.postings.values())
    post3 = sum(len(p) for p in k3.postings.values())
    print(f'bigram index: {len(k2.postings)} bigrams, {post2} postings; trigram index: {len(k3.postings)} trigrams, '
          f'{post3} postings')
    assert (len(k2.postings), post2, len(k3.postings), post3) == (60, 128, 75, 109)
    qg = {('mon*', 2): ['$m', 'mo', 'on'], ('mon*', 3): ['$mo', 'mon'], ('*mon', 2): ['mo', 'n$', 'on'],
          ('m*n', 2): ['$m', 'n$'], ('m*n', 3): [], ('m*n*r', 2): ['$m', 'r$'], ('red*', 3): ['$re', 'red'],
          ('red*', 2): ['$r', 'ed', 're'], ('ma*an', 2): ['$m', 'an', 'ma', 'n$'], ('*mon*', 2): ['mo', 'on']}
    for (pat, k), grams in qg.items():
        assert query_grams(pat, k) == grams, (pat, k, query_grams(pat, k))
    print('postings: $m', [k2.terms[i] for i in k2.postings['$m']])
    print('          mo', [k2.terms[i] for i in k2.postings['mo']])
    print('          on', [k2.terms[i] for i in k2.postings['on']])
    assert [k2.terms[i] for i in k2.postings['mo']] == ['amount', 'common', 'monday', 'money', 'monitor', 'month',
                                                        'motion', 'salmon', 'salomon', 'simon']
    assert [k2.terms[i] for i in k2.postings['on']] == ['common', 'monday', 'money', 'monitor', 'month', 'motion',
                                                        'salmon', 'salomon', 'simon']
    assert k2.candidates('mon*') == ['monday', 'money', 'monitor', 'month', 'motion']
    assert k3.candidates('mon*') == ['monday', 'money', 'monitor', 'month']
    assert k3.candidates('red*') == ['red', 'reduce', 'retired'] and k3.lookup('red*') == ['red', 'reduce']
    assert sorted(kgrams('retired', 3)) == ['$re', 'ed$', 'eti', 'ire', 'red', 'ret', 'tir']
    assert k2.candidates('red*') == ['red', 'reduce', 'retired']
    assert k2.candidates('ma*an') == ['man'] and k2.lookup('ma*an') == []
    assert k2.candidates('m*n*r') == ['major', 'manner', 'miner', 'minor', 'monitor']
    assert k3.candidates('m*n') == SMALL                    # no trigram: the whole vocabulary is scanned
    assert k2.candidates('*mon') == ['common', 'motion', 'salmon', 'salomon', 'simon'] and k3.candidates('ma*an') == ['man']

    print('pattern | answer | tree candidates | permuterm candidates | bigram candidates | trigram candidates')
    answers = {}
    for pat in ['money', 'mon*', '*mon', 'm*n', 'm*n*r', '*mon*', 'red*', 'ma*an']:
        truth = regex_match(pat, SMALL)
        for name, ix in (('trees', tr), ('permuterm', pm), ('bigram', k2), ('trigram', k3)):
            assert ix.lookup(pat) == truth, (pat, name, ix.lookup(pat), truth)
        answers[pat] = truth
        print(f'{pat} | {" ".join(truth) or "(none)"} | {len(tr.candidates(pat))} | {len(pm.candidates(pat))} | '
              f'{len(k2.candidates(pat))} | {len(k3.candidates(pat))}')
    assert answers == {'money': ['money'], 'mon*': ['monday', 'money', 'monitor', 'month'],
                       '*mon': ['common', 'salmon', 'salomon', 'simon'], 'm*n': ['main', 'man', 'margin', 'motion'],
                       'm*n*r': ['manner', 'miner', 'minor', 'monitor'],
                       '*mon*': ['common', 'monday', 'money', 'monitor', 'month', 'salmon', 'salomon', 'simon'],
                       'red*': ['red', 'reduce'], 'ma*an': []}
    cand = {p: (len(tr.candidates(p)), len(pm.candidates(p)), len(k2.candidates(p)), len(k3.candidates(p)))
            for p in answers}
    assert cand == {'money': (1, 1, 1, 1), 'mon*': (4, 4, 5, 4), '*mon': (4, 4, 5, 4), 'm*n': (4, 4, 4, 20),
                    'm*n*r': (5, 5, 5, 20), '*mon*': (20, 8, 9, 8), 'red*': (2, 2, 3, 3), 'ma*an': (1, 0, 1, 1)}
    return tr, pm, k2, k3


# ================================================================ Part B: Reuters-21578
def random_patterns(vocab, rng, n_each=200):
    """Patterns of five forms cut from random terms (some mix two terms, so that some match nothing)."""
    out = []
    long_terms = [t for t in vocab if len(t) >= 5]
    for _ in range(n_each):
        t, u = rng.choice(long_terms), rng.choice(long_terms)
        a = rng.randint(1, 4)
        out.append(('X*', t[:a] + '*'))
        out.append(('*X', '*' + t[-a:]))
        b, c = rng.randint(1, 3), rng.randint(1, 3)
        out.append(('X*Y', t[:b] + '*' + (t if rng.random() < 0.5 else u)[-c:]))
        i = rng.randint(1, len(t) - 3)
        j = rng.randint(i + 1, len(t) - 1)
        mid = t[i:j][:2] if rng.random() < 0.7 else u[1:3]
        out.append(('X*Y*Z', t[:1] + '*' + mid + '*' + t[-1:]))
        s = rng.randint(0, len(t) - 3)
        out.append(('*X*', '*' + t[s:s + rng.randint(2, 4)] + '*'))
    return out


def part_b():
    from reuters_data import build_index, documents
    docs = documents()
    index = build_index(docs)
    vocab = sorted(index)
    M, chars = len(vocab), sum(len(t) for t in vocab)
    print(f'\n== Part B: Reuters-21578 vocabulary: {M} terms, {chars} characters, mean length {chars / M:.2f}')
    assert (M, chars) == (29187, 203992)
    tr, pm, k2, k3 = Trees(vocab), Permuterm(vocab), KGram(vocab, 2), KGram(vocab, 3)

    # sizes
    n_rot = len(pm.keys)
    rot_chars = sum(len(k) for k in pm.keys)
    print(f'permuterm: {n_rot} rotations ({n_rot / M:.2f} per term), {rot_chars} characters if every rotation '
          f'is stored in full ({rot_chars / chars:.1f} times the dictionary string)')
    assert n_rot == chars + M == 233179 and round(n_rot / M, 2) == 7.99
    assert rot_chars == sum((len(t) + 1) ** 2 for t in vocab) == 2079293 and round(rot_chars / chars, 1) == 10.2
    sizes = {}
    for ix in (k2, k3):
        grams, posts = len(ix.postings), sum(len(p) for p in ix.postings.values())
        longest = max(ix.postings.items(), key=lambda kv: len(kv[1]))
        sizes[ix.k] = (grams, posts)
        print(f'{ix.k}-gram index: {grams} distinct k-grams, {posts} postings ({posts / M:.2f} per term); '
              f'longest list {longest[0]!r} with {len(longest[1])} terms; possible k-grams {27 ** ix.k}')
    assert sizes == {2: (699, 231108), 3: (9059, 203831)}
    # byte models, stated in the article: 4-byte term pointers, 1-byte characters
    perm_full = rot_chars + 4 * n_rot              # each rotation as a string plus a pointer to its term
    perm_pairs = 5 * n_rot                         # (4-byte termID, 1-byte offset), compared through the term
    kg = {k: 4 * posts + (k + 4) * grams for k, (grams, posts) in sizes.items()}   # postings + key and pointer
    dict_string = 525049                           # the dictionary-as-a-string layout of /library/dictionary-compression
    print(f'bytes: permuterm with full rotations {perm_full}; as (termID, offset) pairs {perm_pairs}; '
          f'bigram index {kg[2]}; trigram index {kg[3]}; dictionary as a string {dict_string}')
    assert (perm_full, perm_pairs, kg[2], kg[3]) == (3012009, 1165895, 928626, 878737)
    assert [round(x / dict_string, 1) for x in (perm_full, perm_pairs, kg[2], kg[3])] == [5.7, 2.2, 1.8, 1.7]
    assert round(perm_full / kg[2], 1) == 3.2 and round(perm_pairs / kg[2], 2) == 1.26

    # the article's patterns on the whole vocabulary
    print('pattern | matches | permuterm candidates | bigram candidates | trigram candidates | examples')
    table = {}
    for pat in ['mon*', '*mon', 'm*n', 'm*n*r', '*mon*', 'red*', 'ma*an']:
        truth = regex_match(pat, vocab)
        for name, ix in (('trees', tr), ('permuterm', pm), ('bigram', k2), ('trigram', k3)):
            assert ix.lookup(pat) == truth, (pat, name)
        table[pat] = (len(truth), len(pm.candidates(pat)), len(k2.candidates(pat)), len(k3.candidates(pat)))
        print(f'{pat} | {len(truth)} | {table[pat][1]} | {table[pat][2]} | {table[pat][3]} | {truth[:6]}')
    assert table == {'mon*': (70, 70, 90, 70), '*mon': (16, 16, 40, 22), 'm*n': (159, 159, 159, 29187),
                     'm*n*r': (31, 119, 119, 29187), '*mon*': (162, 162, 197, 162), 'red*': (54, 54, 235, 70),
                     'ma*an': (13, 13, 22, 14)}
    # the tree methods on the whole vocabulary
    assert (len(tr.trailing('m')), len(tr.leading('n')), len(tr.candidates('m*n'))) == (1708, 2689, 159)
    assert len(tr.candidates('ma*an')) == 14 and [t for t in tr.candidates('ma*an') if not matches('ma*an', t)] == ['man']
    lo, hi = prefix_range(tr.fwd, 'mon')
    assert (lo, hi, tr.fwd[lo - 1], tr.fwd[hi]) == (16772, 16842, 'momentum', 'mood') and hi - lo == 70
    assert M.bit_length() == 15                       # at most 15 steps for each of the two binary searches
    fp3 = [t for t in k3.candidates('red*') if not t.startswith('red')]
    fp2 = [t for t in k2.candidates('mon*') if not t.startswith('mon')]
    print('trigram false positives for red*:', fp3)
    print('bigram false positives for mon*:', fp2)
    assert len(fp3) == 16 and 'retired' in fp3 and len(fp2) == 20 and {'motion', 'morton', 'morrison'} <= set(fp2)

    # 1,000 random patterns, every method against the regular expression
    rng = random.Random(SEED)
    pats = random_patterns(vocab, rng)
    assert len(pats) == 1000
    stats = {}
    for form, pat in pats:
        truth = regex_match(pat, vocab)
        for name, ix in (('trees', tr), ('permuterm', pm), ('bigram', k2), ('trigram', k3)):
            got = ix.lookup(pat)
            assert got == truth, (pat, name, len(got), len(truth))
        s = stats.setdefault(form, dict(n=0, hits=0, empty=0, perm=0, k2=0, k3=0, scan3=0, hits3=0, cand3=0))
        s['n'] += 1
        s['hits'] += len(truth)
        s['empty'] += not truth
        s['perm'] += len(pm.candidates(pat))
        s['k2'] += len(k2.candidates(pat))
        s['k3'] += len(k3.candidates(pat))
        s['scan3'] += not query_grams(pat, 3)
        if query_grams(pat, 3):                             # patterns the trigram index can filter
            s['hits3'] += len(truth)
            s['cand3'] += len(k3.candidates(pat))
    print(f'\n{len(pats)} random patterns (seed {SEED}): all four methods agree with the regular expression')
    print('form | patterns | matching none | mean matches | mean candidates: permuterm, bigram, trigram | '
          'share of candidates that match: permuterm, bigram, trigram | trigram index unusable')
    summary, usable = {}, {}
    for form, s in stats.items():
        n = s['n']
        summary[form] = (s['empty'], round(s['hits'] / n, 1), round(s['perm'] / n, 1), round(s['k2'] / n, 1),
                         round(s['k3'] / n, 1), round(100 * s['hits'] / s['perm']), round(100 * s['hits'] / s['k2']),
                         round(100 * s['hits'] / s['k3']), s['scan3'])
        print(f'{form} | {n} | {s["empty"]} | {s["hits"] / n:.1f} | {s["perm"] / n:.1f}, {s["k2"] / n:.1f}, '
              f'{s["k3"] / n:.1f} | {100 * s["hits"] / s["perm"]:.0f}%, {100 * s["hits"] / s["k2"]:.0f}%, '
              f'{100 * s["hits"] / s["k3"]:.0f}% | {s["scan3"]}'
              + (f' | where usable: {s["cand3"] / (n - s["scan3"]):.1f} candidates, '
                 f'{100 * s["hits3"] / s["cand3"]:.0f}% match' if s['cand3'] else ''))
        usable[form] = (round(s['cand3'] / (n - s['scan3']), 1), round(100 * s['hits3'] / s['cand3'])) if s['cand3'] else None
    return index, vocab, summary, usable


# ================================================================ Part C: what a wildcard costs
def part_c(index, vocab):
    print('\n== Part C: terms and postings behind one wildcard')
    P = sum(len(v) for v in index.values())
    out = {}
    for pat in ['mon*', '*mon', 'm*n', 'm*n*r', 's*', '*s', '*e*']:
        ts = regex_match(pat, vocab)
        posts = sum(len(index[t]) for t in ts)
        docs = len({d for t in ts for d in index[t]})
        out[pat] = (len(ts), posts, docs)
        print(f'{pat}: {len(ts)} terms, {posts} postings to read ({100 * posts / P:.1f}% of the index), '
              f'{docs} distinct documents')
    return out, P


if __name__ == '__main__':
    part_a()
    index, vocab, summary, usable = part_b()
    cost, P = part_c(index, vocab)
    assert P == 725793 and len(index['month']) > 0
    print('\nsummary', summary)
    print('usable', usable)
    print('cost', cost)
    # the seeded results quoted in the article
    assert summary == {'X*': (0, 475.4, 475.4, 482.8, 6806.7, 100, 98, 7, 46),
                       '*X': (0, 905.9, 905.9, 923.2, 6922.3, 100, 98, 13, 46),
                       'X*Y': (37, 29.0, 29.0, 30.0, 3903.1, 100, 97, 1, 26),
                       'X*Y*Z': (18, 15.1, 157.5, 33.1, 29187.0, 10, 46, 0, 200),
                       '*X*': (0, 462.2, 462.2, 476.4, 9413.6, 100, 97, 5, 64)}
    assert cost == {'mon*': (70, 2946, 2222), '*mon': (16, 781, 770), 'm*n': (159, 6148, 5474),
                    'm*n*r': (31, 788, 747), 's*': (2990, 72247, 10342), '*s': (4854, 121279, 10679),
                    '*e*': (16373, 348202, 10719)}
    assert [round(100 * cost[p][1] / P, 1) for p in ('mon*', 's*', '*s', '*e*')] == [0.4, 10.0, 16.7, 48.0]
    assert usable == {'X*': (121.6, 100), '*X': (271.8, 100), 'X*Y': (125.1, 8), 'X*Y*Z': None, '*X*': (108.4, 100)}
    assert sum(v[8] for v in summary.values()) == 382       # patterns the trigram index cannot filter

    # the upper end of a prefix's run when the alphabet has a largest character (a to z here)
    def successor(prefix, last='z'):
        """Drop trailing largest characters, then raise the last remaining one; None if nothing remains."""
        q = prefix.rstrip(last)
        return q[:-1] + chr(ord(q[-1]) + 1) if q else None

    assert (successor('mon'), successor('mz'), successor('mzz'), successor('z'), successor('zz')) == \
        ('moo', 'n', 'n', None, None)
    rng2 = random.Random(SEED + 1)
    prefixes = ['mz', 'z', 'zz', 'az', 'oz', 'buzz', 'jazz', 'zu', 'mon'] + [
        rng2.choice(vocab)[:rng2.randint(1, 4)] for _ in range(300)] + [
        rng2.choice(vocab)[:rng2.randint(1, 3)] + 'z' * rng2.randint(1, 2) for _ in range(300)]
    for pre in prefixes:
        up = successor(pre)
        lo = bisect.bisect_left(vocab, pre)
        hi = len(vocab) if up is None else bisect.bisect_left(vocab, up)
        assert vocab[lo:hi] == [t for t in vocab if t.startswith(pre)], pre
    assert [t for t in vocab if t.startswith('mz')] == [] and len([t for t in vocab if t.startswith('z')]) == 79 and vocab[-1] == 'zzzz'

    print('== Worked problems')
    # 1. Exercise 3.1 of Manning, Raghavan and Schütze (2008): a rotation determines its term
    for t in vocab[::97]:
        for r in rotations(t):
            i = r.index('$')
            assert r.count('$') == 1 and r[i + 1:] + r[:i] == t
    pm_all = Permuterm(vocab)
    assert len(set(pm_all.keys)) == len(pm_all.keys)       # no two terms share a rotation
    # 2. Exercise 3.2
    assert rotations('mama') == ['mama$', 'ama$m', 'ma$ma', 'a$mam', '$mama']
    # 3. Exercise 3.3
    assert Permuterm.key('s*ng')[0] == 'ng$s' and len(pm_all.lookup('s*ng')) == 219 == len(regex_match('s*ng', vocab))
    assert {'saying', 'selling', 'samsung'} <= set(pm_all.lookup('s*ng'))
    mon = regex_match('mon*', vocab)
    assert (mon[0], mon[-1], len(mon)) == ('monarch', 'mony', 70)
    # 4. Exercise 3.5
    assert query_grams('fi*mo*er', 2) == ['$f', 'er', 'fi', 'mo', 'r$'] and Permuterm.key('fi*mo*er')[0] == 'er$fi'
    assert matches('fi*mo*er', 'fishmonger') and set(query_grams('fi*mo*er', 2)) <= kgrams('fishmonger', 2)
    assert matches('fi*er', 'filibuster') and not matches('fi*mo*er', 'filibuster') and 'mo' not in kgrams('filibuster', 2)
    c16 = pm_all.candidates('fi*mo*er')
    assert len(c16) == 16 and 'filibuster' in c16 and pm_all.lookup('fi*mo*er') == [] == KGram(vocab, 2).candidates('fi*mo*er')
    # 5. s*on on the 20-term vocabulary, three ways
    tr5, pm5, k5 = Trees(SMALL), Permuterm(SMALL), KGram(SMALL, 2)
    assert tr5.trailing('s') == ['salmon', 'salomon', 'simon']
    assert tr5.leading('on') == ['common', 'motion', 'salmon', 'salomon', 'simon']
    lo, hi = prefix_range(pm5.keys, 'on$s')
    assert list(zip(pm5.keys[lo:hi], pm5.terms[lo:hi])) == [('on$salm', 'salmon'), ('on$salom', 'salomon'), ('on$sim', 'simon')]
    assert query_grams('s*on', 2) == ['$s', 'n$', 'on']
    assert [len(k5.postings[g]) for g in ('$s', 'n$', 'on')] == [3, 8, 9]
    for ix in (tr5, pm5, k5):
        assert ix.lookup('s*on') == ['salmon', 'salomon', 'simon'] == ix.candidates('s*on')
    # X*Y under the trigram index, split by whether both pieces give a trigram (the article's
    # "one end unfiltered" reading): 91 patterns with one, 7% of candidates match; 83 with both, 99%
    k3 = KGram(vocab, 3)
    split = {'one': [0, 0, 0], 'both': [0, 0, 0]}
    for form, pat in random_patterns(vocab, random.Random(SEED)):
        if form != 'X*Y':
            continue
        x, y = pat.split('*')
        gx, gy = len(x) + 1 >= 3, len(y) + 1 >= 3
        if gx or gy:
            row = split['both' if gx and gy else 'one']
            row[0] += 1
            row[1] += len(regex_match(pat, vocab))
            row[2] += len(k3.candidates(pat))
    assert [(r[0], round(100 * r[1] / r[2])) for r in (split['one'], split['both'])] == [(91, 7), (83, 99)], split
    # Problem 6: moonish holds every bigram of mon*h but does not match it, and is not in the vocabulary
    assert set(query_grams('mon*h', 2)) <= kgrams('moonish', 2) and not matches('mon*h', 'moonish')
    assert matches('mon*h', 'month') and 'moonish' not in vocab
    print('all checks ok')
