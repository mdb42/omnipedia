"""Numbers for the library article `perplexity-and-source-coding` (Information Theory unit).

Data
  - Tiny Shakespeare (infotheory.shakespeare(): 1,115,394 characters, SHA-256 checked). "Whole file"
    figures use all of it; the language models are fitted to the first 90% (the training split of
    the site's GPT walkthrough) and scored on the last 10% (the validation split).
  - Reuters-21578 postings gaps, built exactly as /wiki/index-compression builds them
    (../indexing/reuters_data.py and codes.py). NLTK_DATA_DIR names the directory that holds
    corpora/reuters; default <system temp>/nltk_data.
  - The byte-level BPE tokenizer of the site's token-level GPT, trained as ../gpt/bpe_check.py
    trains it (tokenizers 0.23.3: vocabulary 12,715, 306,651 tokens in the whole text).

Sections
  1. Codes on the five vowels: Kraft sums, Shannon code, Huffman code, the canonical construction
  2. The theorems checked on small cases: Kraft both ways (exhaustive), McMillan (exhaustive,
     Sardinas-Patterson test), Huffman against brute force (300 seeded weight vectors)
  3. The 65 characters: entropy, Shannon and Huffman codes
  4. Blocks of a two-symbol source (space or not): Huffman on blocks of 1 to 10
  5. Reuters gaps: Kraft sums of the gamma, delta, variable byte and Rice codes; expected lengths
     as cross-entropies; Huffman and Shannon codes for the pooled gaps
  6. Perplexity of character n-gram models, context 0 to 6 (add-alpha smoothing), train and validation
  7. Perplexity per token and bits per character for BPE-token unigram and bigram models
  8. A model as a compressor: the Shannon code of the whole validation text; zlib and bz2
  9. Worked problems

Nothing is random except section 2's weight vectors (random.Random(seed), seeds 0..299), which
only test a theorem. Every number shown on the page is recomputed, formatted (half up, from the
exact value) and searched for on the page (pagecheck.Page).

Needs the repository environment (.venv, Python 3.11) for the `tokenizers` package; sections 1 to 6
and 8 use the standard library and NLTK only. About 2 minutes.
    .venv/Scripts/python.exe tools/experiments/statistics/perplexity-and-source-coding.py
Writes data/perplexity-and-source-coding.json (read by tools/figures/perplexity-and-source-coding.py).
"""
import bz2
import heapq
import itertools
import json
import math
import os
import random
import sys
import tempfile
import zlib
from collections import Counter
from fractions import Fraction as Fr
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'indexing'))
os.environ.setdefault('NLTK_DATA_DIR', str(Path(tempfile.gettempdir()) / 'nltk_data'))
import infotheory as it  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('perplexity-and-source-coding')
show, shown = page.show, page.text
LOG2 = math.log(2)
out = {}


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol


# ------------------------------------------------------------------ tools
def kraft(lengths):
    return sum(Fr(1, 2 ** l) for l in lengths)


def is_prefix_free(words):
    ws = sorted(words)
    return len(set(ws)) == len(ws) and not any(b.startswith(a) for a, b in zip(ws, ws[1:]))


def canonical_code(lengths):
    """The construction in the proof of Kraft's inequality: sort the lengths, give word i the
    first l_i binary digits of the running total of 2^-l over the earlier words."""
    order = sorted(range(len(lengths)), key=lambda i: (lengths[i], i))
    words, total = [None] * len(lengths), Fr(0)
    for i in order:
        l = lengths[i]
        k = total * 2 ** l
        assert k.denominator == 1          # the running total is a multiple of 2^-l
        words[i] = format(int(k), 'b').zfill(l) if l else ''
        assert len(words[i]) == l, 'Kraft sum exceeded 1'
        total += Fr(1, 2 ** l)
    return words


def huffman_lengths(weights):
    """Codeword lengths of a binary Huffman code for a dict {symbol: positive weight}. Ties are
    broken by insertion order, so the result is deterministic."""
    if len(weights) == 1:
        return {s: 1 for s in weights}
    heap = [(w, i, (s,)) for i, (s, w) in enumerate(weights.items())]
    heapq.heapify(heap)
    depth = dict.fromkeys(weights, 0)
    counter = len(heap)
    while len(heap) > 1:
        w1, _, s1 = heapq.heappop(heap)
        w2, _, s2 = heapq.heappop(heap)
        for s in s1 + s2:
            depth[s] += 1
        heapq.heappush(heap, (w1 + w2, counter, s1 + s2))
        counter += 1
    return depth


def mean_length(weights, lengths):
    n = sum(weights.values())
    return Fr(sum(weights[s] * lengths[s] for s in weights), n)


def shannon_lengths(weights):
    """l(x) = ceil(log2 1/p(x)), computed in integers: the least l with 2^l * count >= total."""
    n = sum(weights.values())
    res = {}
    for s, c in weights.items():
        l = 0
        while c * 2 ** l < n:
            l += 1
        res[s] = l
    return res


def uniquely_decodable(words):
    """Sardinas-Patterson test."""
    words = set(words)
    if '' in words:
        return False

    def dangling(a_set, b_set):
        return {b[len(a):] for a in a_set for b in b_set if b != a and b.startswith(a)}

    s = dangling(words, words)
    seen = set()
    while s:
        if s & words:
            return False
        key = frozenset(s)
        if key in seen:
            return True
        seen.add(key)
        s = dangling(words, s) | dangling(s, words)
    return True


# ------------------------------------------------------------------ 1. the five vowels
print('== 1. The five vowels')
text = it.shakespeare()
n = len(text)
uni = Counter(text)
V = len(uni)
assert (n, V) == (1115394, 65)
vow = {c: uni[c] for c in 'eoaiu'}
nv = sum(vow.values())
shown('vowel total', f'{nv:,}')
for c in 'eoaiu':
    shown(f'count {c}', f'{vow[c]:,}')
    show(f'share {c}', vow[c] / nv, 4)
    show(f'log2 1/p {c}', -math.log2(vow[c] / nv), 2)
Hv = it.entropy(vow, 2)
show('H vowels', Hv, 4)
# three codes of the opening: fixed, a non-prefix code, a prefix code
fixed = {'e': '000', 'o': '001', 'a': '010', 'i': '011', 'u': '100'}
bad = {'e': '0', 'o': '1', 'a': '00', 'i': '01', 'u': '10'}
assert is_prefix_free(fixed.values()) and not is_prefix_free(bad.values())
assert not uniquely_decodable(bad.values())
assert kraft([3] * 5) == Fr(5, 8) and kraft([1, 1, 2, 2, 2]) == Fr(7, 4)
# Shannon code
sl = shannon_lengths(vow)
assert sl == {'e': 2, 'o': 3, 'a': 3, 'i': 3, 'u': 4}, sl
for c in vow:
    assert sl[c] == math.ceil(-math.log2(vow[c] / nv))
assert kraft(sl.values()) == Fr(11, 16)
Ls = mean_length(vow, sl)
show('Shannon mean', Ls, 4)
sw = canonical_code([sl[c] for c in 'eoaiu'])
assert sw == ['00', '010', '011', '100', '1010'], sw
assert is_prefix_free(sw)
# Huffman code
hl = huffman_lengths(vow)
assert hl == {'e': 2, 'o': 2, 'a': 2, 'i': 3, 'u': 3}, hl
assert kraft(hl.values()) == 1
Lh = mean_length(vow, hl)
show('Huffman mean', Lh, 4)
show('Huffman redundancy', float(Lh) - Hv, 4)
show('Shannon redundancy', float(Ls) - Hv, 4)
assert Hv <= float(Lh) < float(Ls) < Hv + 1
hw = canonical_code([hl[c] for c in 'eoaiu'])
assert hw == ['00', '01', '10', '110', '111'], hw
# the merges, as the page lists them
m1 = vow['u'] + vow['i']
m2 = vow['a'] + vow['o']
m3 = m1 + vow['e']
assert sorted(vow.values())[:2] == [vow['u'], vow['i']]
assert sorted([m1, vow['a'], vow['o'], vow['e']])[:2] == [vow['a'], vow['o']]
assert sorted([m1, m2, vow['e']])[:2] == [m1, vow['e']]
show('merge u+i', m1 / nv, 4)
show('merge a+o', m2 / nv, 4)
show('merge ui+e', m3 / nv, 4)
assert Lh == Fr(m1 + m2 + m3 + nv, nv)        # mean length = sum of the merged weights
# a sample string
sample = 'ouiea'
enc = ''.join(dict(zip('eoaiu', hw))[c] for c in sample)
shown('sample encoding', enc)
assert enc == '0111111000' + '10'
# the implied distribution of the Huffman code and the divergence from it
qh = {c: Fr(1, 2 ** hl[c]) for c in vow}
Dh = it.kl(vow, {c: float(qh[c]) for c in vow}, 2)
assert close(Dh, float(Lh) - Hv)
qs = {c: float(Fr(1, 2 ** sl[c]) / Fr(11, 16)) for c in vow}
assert close(it.kl(vow, qs, 2) - math.log2(11 / 16), float(Ls) - Hv)
show('-log2 Kraft Shannon', -math.log2(11 / 16), 4)
show('D to Shannon implied', it.kl(vow, qs, 2), 4)

# ------------------------------------------------------------------ 2. the theorems on small cases
print('== 2. Small cases')
# Kraft, sufficiency: every multiset of up to 6 lengths in 1..5 with sum <= 1 gets a prefix code
# from the construction; necessity: where the sum exceeds 1, exhaustive search finds no prefix code.
built = refuted = 0
for m in range(1, 7):
    for ls in itertools.combinations_with_replacement(range(1, 6), m):
        if kraft(ls) <= 1:
            w = canonical_code(list(ls))
            assert is_prefix_free(w) and [len(x) for x in w] == list(ls)
            built += 1


def exists_prefix_code(ls):
    def rec(i, chosen):
        if i == len(ls):
            return True
        for bits in itertools.product('01', repeat=ls[i]):
            w = ''.join(bits)
            if all(not w.startswith(c) and not c.startswith(w) for c in chosen):
                if rec(i + 1, chosen + [w]):
                    return True
        return False
    return rec(0, [])


for m in range(1, 6):
    for ls in itertools.combinations_with_replacement(range(1, 4), m):
        ok = exists_prefix_code(ls)
        assert ok == (kraft(ls) <= 1), ls
        refuted += (not ok)
shown('length multisets built', f'{built:,}')
print(f'  multisets of up to 5 lengths in 1..3 with Kraft sum > 1 and no prefix code: {refuted}')
# McMillan: every uniquely decodable set of up to 4 words of length <= 3 satisfies Kraft
allw = [''.join(b) for l in (1, 2, 3) for b in itertools.product('01', repeat=l)]
assert len(allw) == 14
ud = pf = ud_not_pf = total_sets = 0
for m in range(1, 5):
    for ws in itertools.combinations(allw, m):
        total_sets += 1
        p = is_prefix_free(ws)
        u = uniquely_decodable(ws)
        assert not p or u                       # prefix codes are uniquely decodable
        if u:
            assert kraft([len(w) for w in ws]) <= 1, ws
            ud += 1
            pf += p
            ud_not_pf += (not p)
shown('codes tested', f'{total_sets:,}')
shown('uniquely decodable', f'{ud:,}')
shown('prefix-free', f'{pf:,}')
shown('UD not prefix', f'{ud_not_pf:,}')
assert uniquely_decodable(['0', '01', '11']) and not is_prefix_free(['0', '01', '11'])
assert not uniquely_decodable(['0', '01', '10'])
# Huffman against brute force over all length vectors, alphabets of 2 to 6 symbols
tested = 0
for seed in range(300):
    rng = random.Random(seed)
    m = 2 + seed % 5
    w = {i: rng.randint(1, 50) for i in range(m)}
    best = min(sum(w[i] * ls[i] for i in range(m))
               for ls in itertools.product(range(1, m), repeat=m) if kraft(ls) <= 1) if m > 2 else sum(w.values())
    h = huffman_lengths(w)
    assert sum(w[i] * h[i] for i in range(m)) == best, (seed, w)
    tested += 1
shown('Huffman brute-force cases', f'{tested}')

# ------------------------------------------------------------------ 3. the 65 characters
print('== 3. The 65 characters')
H = it.entropy(uni, 2)
show('H chars', H, 4)
show('H chars 2dp', H, 2)
sl65 = shannon_lengths(uni)
hl65 = huffman_lengths(dict(sorted(uni.items())))
Ls65, Lh65 = mean_length(uni, sl65), mean_length(uni, hl65)
show('Shannon mean 65', Ls65, 4)
show('Huffman mean 65', Lh65, 4)
show('Huffman redundancy 65', float(Lh65) - H, 4)
show('Shannon Kraft sum 65', kraft(sl65.values()), 4)
assert kraft(hl65.values()) == 1 and kraft(sl65.values()) < 1
assert H <= float(Lh65) <= float(Ls65) < H + 1
for c, name in ((' ', 'space'), ('e', 'e'), ('q', 'q'), ('Z', 'Z'), ('$', '$')):
    shown(f'Huffman length {name}', str(hl65[c]))
    shown(f'Shannon length {name}', str(sl65[c]))
    print(f'    {name}: count {uni[c]}, log2 1/p = {-math.log2(uni[c] / n):.3f}')
assert [c for c, v in hl65.items() if v == min(hl65.values())] == [' ']
assert sorted(c for c, v in hl65.items() if v == max(hl65.values())) == ['$', '&']
shown('longest Huffman', str(max(hl65.values())))
shown('shortest Huffman', str(min(hl65.values())))
assert is_prefix_free(canonical_code([hl65[c] for c in sorted(uni)]))
show('MB at 8 bits', n / 1e6, 3)
show('MB Huffman', float(Lh65) * n / 8 / 1e6, 3)
show('MB at 7 bits', 7 * n / 8 / 1e6, 3)
show('Huffman share of 8 bits', 100 * float(Lh65) / 8, 1)

# ------------------------------------------------------------------ 4. blocks of a binary source
print('== 4. Blocks')
a, b = uni[' '], n - uni[' ']
shown('spaces', f'{a:,}')
show('p space', a / n, 4)
Hb = it.entropy([a, b], 2)
show('Hb', Hb, 4)
blocks = {}
for k in range(1, 11):
    w = {}
    for bits in itertools.product((0, 1), repeat=k):
        j = sum(bits)
        w[bits] = a ** j * b ** (k - j)
    Lk = mean_length(w, huffman_lengths(w))
    blocks[k] = float(Lk) / k
    assert Hb <= blocks[k] < Hb + 1 / k
    if k in (1, 2, 3, 4, 6, 8, 10):
        show(f'block {k} per symbol', float(Lk) / k, 4)
        show(f'block {k} bound', Hb + 1 / k, 4)
# the pair code by hand
p2 = {'nn': b * b, 'ns': b * a, 'sn': a * b, 'ss': a * a}
h2 = huffman_lengths(p2)
assert h2 == {'nn': 1, 'ns': 2, 'sn': 3, 'ss': 3} or h2 == {'nn': 1, 'ns': 3, 'sn': 2, 'ss': 3}, h2
for key in p2:
    show(f'pair prob {key}', p2[key] / n ** 2, 4)
show('pair mean', mean_length(p2, h2), 4)
out['blocks'] = blocks
out['Hb'] = Hb

# ------------------------------------------------------------------ 5. Reuters gaps
print('== 5. Reuters gaps')
from codes import delta_bits, gamma_bits, gaps, vb_bytes  # noqa: E402
from reuters_data import build_index, documents  # noqa: E402

docs = documents()
index = build_index(docs)
N = len(docs)
gapc = Counter(g for plist in index.values() for g in gaps(plist))
P = sum(gapc.values())
assert (N, P, len(gapc)) == (10788, 725793, 8911)
shown('postings', f'{P:,}')
shown('distinct gaps', f'{len(gapc):,}')
Hg = it.entropy(gapc, 2)
show('H gaps', Hg, 2)
Lgam = Fr(sum(c * gamma_bits(g) for g, c in gapc.items()), P)
Ldel = Fr(sum(c * delta_bits(g) for g, c in gapc.items()), P)
Lvb = Fr(sum(c * 8 * vb_bytes(g) for g, c in gapc.items()), P)
show('gamma mean', Lgam, 2)
show('delta mean', Ldel, 2)
show('VB mean', Lvb, 2)
# Kraft sums: exact partial sums against the closed forms
for K in (1, 5, 12):
    assert kraft(gamma_bits(g) for g in range(1, 2 ** K)) == 1 - Fr(1, 2 ** K)
for K in (1, 2, 3, 4):                           # all gaps of at most 2^K - 1 binary digits
    part = kraft(delta_bits(g) for g in range(1, 2 ** (2 ** K - 1)))
    assert part == kraft(gamma_bits(m) for m in range(1, 2 ** K)) == 1 - Fr(1, 2 ** K)
for k in (1, 2):
    assert kraft(8 * vb_bytes(g) for g in range(1, 128 ** k)) == Fr(127, 128) * (1 - Fr(1, 2 ** k))
assert [gamma_bits(g) for g in (1, 2, 3, 4, 7, 8)] == [1, 3, 3, 5, 5, 7]
assert [delta_bits(g) for g in (1, 2, 3, 4, 7, 8, 16, 32)] == [1, 4, 4, 5, 5, 8, 9, 10]
assert [8 * vb_bytes(g) for g in (1, 127, 128, 16383, 16384)] == [8, 8, 16, 16, 24]


def rice_bits(g, k):
    return (g - 1) // 2 ** k + 1 + k


for k in (0, 3, 10):
    for Q in (1, 4):                             # all gaps with quotient below Q
        assert kraft(rice_bits(g, k) for g in range(1, Q * 2 ** k + 1)) == 1 - Fr(1, 2 ** Q)
show('127/128', 127 / 128, 4)
show('log2 128/127', math.log2(128 / 127), 4)
# expected length = cross-entropy against the implied distribution (complete codes)
Dgam = math.fsum(c / P * math.log2((c / P) / 2.0 ** -gamma_bits(g)) for g, c in sorted(gapc.items()))
Ddel = math.fsum(c / P * math.log2((c / P) / 2.0 ** -delta_bits(g)) for g, c in sorted(gapc.items()))
assert close(Dgam, float(Lgam) - Hg) and close(Ddel, float(Ldel) - Hg)
show('D gamma', Dgam, 2)
show('D delta', Ddel, 2)
zvb = Fr(127, 128)
Dvb = math.fsum(c / P * math.log2((c / P) / (2.0 ** -(8 * vb_bytes(g)) / float(zvb))) for g, c in sorted(gapc.items()))
assert close(Dvb - math.log2(float(zvb)), float(Lvb) - Hg)
show('D VB', Dvb, 2)
hlg = huffman_lengths(dict(sorted(gapc.items())))
slg = shannon_lengths(gapc)
Lhg, Lsg = mean_length(gapc, hlg), mean_length(gapc, slg)
show('Huffman mean gaps', Lhg, 2)
show('Shannon mean gaps', Lsg, 2)
show('Huffman redundancy gaps', float(Lhg) - Hg, 3)
assert Hg <= float(Lhg) <= float(Lsg) < Hg + 1 and kraft(hlg.values()) == 1
shown('Huffman length gap 1', str(hlg[1]))
shown('gap 1 share', f'{100 * gapc[1] / P:.1f}')
show('log2 1/p gap 1', -math.log2(gapc[1] / P), 2)
shown('longest Huffman gap code', str(max(hlg.values())))
show('perplexity gaps', 2 ** Hg, 0)
show('gamma perplexity', 2 ** float(Lgam), 0)
# the gamma code's implied distribution itself: entropy 3 bits (perplexity 8), half its mass on the gap 1
# (the 2^k gaps with k offset bits each have 2k + 1 bits; summed by blocks, checked gap by gap for small k)
Hq_gamma = sum(Fr(2 ** k * (2 * k + 1), 2 ** (2 * k + 1)) for k in range(200))
assert sum(Fr(gamma_bits(g), 2 ** gamma_bits(g)) for g in range(1, 2 ** 12)) == \
    sum(Fr(2 ** k * (2 * k + 1), 2 ** (2 * k + 1)) for k in range(12))
assert abs(float(Hq_gamma) - 3) < 1e-9 and Fr(1, 2 ** gamma_bits(1)) == Fr(1, 2)
for g in (1, 2, 3, 4, 7, 8, 1000, 1023, 1024):          # between 1/(2 G^2) and 2/G^2
    assert Fr(1, 2 * g * g) <= Fr(1, 2 ** gamma_bits(g)) < Fr(2, g * g)
show('MB entropy', Hg * P / 8 / 1e6, 3)
show('MB Huffman gaps', float(Lhg) * P / 8 / 1e6, 3)
show('MB gamma', float(Lgam) * P / 8 / 1e6, 3)

# ------------------------------------------------------------------ 6. character n-gram models
print('== 6. Character n-gram models')
cut = int(0.9 * n)
tr, va = text[:cut], text[cut:]
shown('train chars', f'{len(tr):,}')
shown('val chars', f'{len(va):,}')
ALPHAS = (1.0, 0.1, 0.01)
rows = []
for k in range(0, 7):
    full = Counter(tr[i - k:i + 1] for i in range(k, len(tr)))
    ctx = Counter()
    for g, c in full.items():
        ctx[g[:-1]] += c
    ntr = len(tr) - k
    train_bits = -math.fsum(c * math.log2(c / ctx[g[:-1]]) for g, c in sorted(full.items())) / ntr
    vals = []
    for al in ALPHAS:
        s = math.fsum(math.log2((full.get(va[i - k:i + 1], 0) + al) / (ctx.get(va[i - k:i], 0) + al * V))
                      for i in range(k, len(va)))
        vals.append(-s / (len(va) - k))
    rows.append({'k': k, 'contexts': len(ctx), 'train': train_bits, 'val': vals})
    shown(f'k={k} contexts', f'{len(ctx):,}')
    show(f'k={k} train bits', train_bits, 2)
    for al, v in zip(ALPHAS, vals):
        show(f'k={k} val bits alpha={al}', v, 2)
    show(f'k={k} train perplexity', 2 ** train_bits, 1)
    show(f'k={k} best val perplexity', 2 ** min(vals), 1)
out['ngram'] = rows
best = min((min(r['val']), r['k']) for r in rows)
assert best[1] == 4 and rows[4]['val'].index(min(rows[4]['val'])) == 2
show('best val bits', best[0], 2)
show('best val perplexity', 2 ** best[0], 1)
show('best val nats', best[0] * LOG2, 2)
# agreement with /library/bigram-language-model (nats, perplexity)
assert f'{rows[1]["val"][0] * LOG2:.2f}' == '2.48' and f'{2 ** rows[1]["val"][0]:.1f}' == '12.0'
assert f'{rows[0]["val"][0] * LOG2:.2f}' == '3.35' and f'{2 ** rows[0]["val"][0]:.1f}' == '28.4'
assert f'{rows[1]["train"] * LOG2:.2f}' == '2.45' and f'{2 ** rows[1]["train"]:.1f}' == '11.6'
# reference points
show('uniform bits', math.log2(V), 2)
gpt_nats = 1.48                                  # /library/scaling-the-shakespeare-gpt, the walkthrough's run
show('GPT bits', gpt_nats / LOG2, 2)
show('GPT perplexity', math.exp(gpt_nats), 1)
out['gpt_bits'] = gpt_nats / LOG2
out['uniform_bits'] = math.log2(V)
# the geometric mean is not the arithmetic mean: add-one bigram on validation
big = Counter(tr[i - 1:i + 1] for i in range(1, len(tr)))
prev = Counter(tr[:-1])
qs_ = [(big.get(va[i - 1:i + 1], 0) + 1) / (prev.get(va[i - 1], 0) + V) for i in range(1, len(va))]
pp = math.exp(-math.fsum(math.log(q) for q in qs_) / len(qs_))
mean_q = math.fsum(qs_) / len(qs_)
mean_inv = math.fsum(1 / q for q in qs_) / len(qs_)
assert close(pp, 2 ** rows[1]['val'][0], 1e-9)
show('bigram perplexity', pp, 2)
show('1/PP', 1 / pp, 4)
show('mean q', mean_q, 4)
show('1/mean q', 1 / mean_q, 2)
show('mean 1/q', mean_inv, 1)
assert 1 / mean_q <= pp <= mean_inv
# floor for models without context: the validation text's own character distribution
Hval = it.entropy(Counter(va), 2)
show('H val chars', Hval, 2)
show('PP floor val', 2 ** Hval, 1)
assert Hval <= rows[0]['val'][0]
show('D val to train unigram', rows[0]['val'][0] - Hval, 3)

# ------------------------------------------------------------------ 7. token models
print('== 7. BPE tokens')
import tokenizers  # noqa: E402
from tokenizers import ByteLevelBPETokenizer  # noqa: E402

assert tokenizers.__version__ == '0.23.3', tokenizers.__version__
src = Path(tempfile.gettempdir()) / 'tinyshakespeare-input.txt'
assert src.exists()
tok = ByteLevelBPETokenizer()
tok.train(files=[str(src)], vocab_size=50257, min_frequency=2,
          special_tokens=["<|pad|>", "<|unk|>", "<|bos|>", "<|eos|>"], show_progress=False)
VT = tok.get_vocab_size()
ids_all = tok.encode(text).ids
assert (VT, len(ids_all)) == (12715, 306651)
shown('token vocabulary', f'{VT:,}')
ttr, tva = tok.encode(tr).ids, tok.encode(va).ids
shown('train tokens', f'{len(ttr):,}')
shown('val tokens', f'{len(tva):,}')
ratio = len(tva) / len(va)
show('tokens per char val', ratio, 4)
show('chars per token val', 1 / ratio, 2)
tuni = Counter(ttr)
unseen = len(set(tva) - set(ttr))
shown('val token types unseen in train', f'{unseen}')
tok_rows = {}
for al in (1.0, 0.1):
    bits = -math.fsum(math.log2((tuni[t] + al) / (len(ttr) + al * VT)) for t in tva)
    tok_rows[f'unigram {al}'] = (bits / len(tva), bits / len(va))
    show(f'token unigram alpha={al} bits/token', bits / len(tva), 2)
    show(f'token unigram alpha={al} perplexity', 2 ** (bits / len(tva)), 0)
    show(f'token unigram alpha={al} bits/char', bits / len(va), 2)
tbig = Counter(zip(ttr[:-1], ttr[1:]))
tprev = Counter(ttr[:-1])
LAM = 0.5
bits = -math.fsum(math.log2(LAM * (tbig[(x, y)] / tprev[x] if tprev[x] else 0.0)
                            + (1 - LAM) * (tuni[y] + 0.1) / (len(ttr) + 0.1 * VT))
                  for x, y in zip(tva[:-1], tva[1:]))
bt = bits / (len(tva) - 1)
bc = bits / len(va)
show('token bigram bits/token', bt, 2)
show('token bigram perplexity', 2 ** bt, 0)
show('token bigram bits/char', bc, 2)
show('uniform token bits', math.log2(VT), 2)
show('uniform token bits/char', math.log2(VT) * ratio, 2)
u1 = tok_rows['unigram 1.0']
# perplexity per token and per character of the same model
show('token unigram per-char perplexity', 2 ** u1[1], 2)
assert close(2 ** u1[1], (2 ** u1[0]) ** ratio, 1e-9)
out['tokens'] = {'unigram': u1[1], 'bigram': bc}

# ------------------------------------------------------------------ 8. a model as a compressor
print('== 8. Compression')
raw = va.encode('utf-8')
assert len(raw) == len(va)
zl = 8 * len(zlib.compress(raw, 9)) / len(va)
bz = 8 * len(bz2.compress(raw, 9)) / len(va)
show('zlib bits/char', zl, 2)
show('bz2 bits/char', bz, 2)
out['zlib'] = zl
out['bz2'] = bz
# the Shannon code of the whole validation text under the best character model (context 4, alpha 0.01)
k, al = 4, 0.01
full = Counter(tr[i - k:i + 1] for i in range(k, len(tr)))
ctx = Counter()
for g, c in full.items():
    ctx[g[:-1]] += c
# the first k characters are coded with shorter contexts so that the code covers the whole text
total_bits = 0.0
parts = []
for i in range(len(va)):
    kk = min(k, i)
    if kk == k:
        q = (full.get(va[i - k:i + 1], 0) + al) / (ctx.get(va[i - k:i], 0) + al * V)
    else:
        q = 1 / V
    parts.append(-math.log2(q))
total_bits = math.fsum(parts)
code_bits = math.ceil(total_bits)
shown('sequence code bits', f'{code_bits:,}')
show('log2 1/Q', total_bits, 1)
arith_bits = math.ceil(total_bits + 2)                 # the cited two-bit bound for an arithmetic coder
shown('arithmetic coder bound', f'{arith_bits:,}')
assert f'{arith_bits / 8 / 1000:.1f}' == '35.6'
show('sequence code kB', code_bits / 8 / 1000, 1)
show('raw kB', len(va) / 1000, 1)
show('zlib kB', len(zlib.compress(raw, 9)) / 1000, 1)
show('bz2 kB', len(bz2.compress(raw, 9)) / 1000, 1)
show('sequence code bits/char', code_bits / len(va), 2)
assert code_bits < total_bits + 1

# ------------------------------------------------------------------ 9. worked problems
print('== 9. Worked problems')
# Problem 1: Kraft sums (section 5 asserts them); what variable byte leaves unused
assert Fr(1, 256) + Fr(1, 256) == 1 - Fr(127, 128)
# Problem 2: the distribution for which a Rice code with k = 3 is exact, and its mean
k = 3
mean_rice = sum(Fr(g, 2 ** rice_bits(g, k)) for g in range(1, 4000))
assert abs(float(mean_rice) - 12.5) < 1e-9
ent_rice = sum(Fr(rice_bits(g, k), 2 ** rice_bits(g, k)) for g in range(1, 4000))
assert abs(float(ent_rice) - 5) < 1e-9
oil = gaps(index['oil'])
assert len(oil) == 1038
show('oil mean gap', sum(oil) / len(oil), 1)
oilc = Counter(oil)
Hoil = it.entropy(oilc, 2)
Lrice = Fr(sum(rice_bits(g, 3) for g in oil), len(oil))
Lgoil = Fr(sum(gamma_bits(g) for g in oil), len(oil))
show('oil entropy', Hoil, 2)
show('oil Rice mean', Lrice, 2)
show('oil gamma mean', Lgoil, 2)
show('oil D Rice', float(Lrice) - Hoil, 2)
show('oil D gamma', float(Lgoil) - Hoil, 2)
assert sum(rice_bits(g, 3) for g in oil) == 5000 and sum(gamma_bits(g) for g in oil) == 5728
shown('oil distinct gaps', str(len(oilc)))
# Problem 3: perplexities of two test sets combine as a weighted geometric mean
n1, pp1, n2, pp2 = 300, 8.0, 100, 64.0
comb = 2 ** ((n1 * math.log2(pp1) + n2 * math.log2(pp2)) / (n1 + n2))
show('combined perplexity', comb, 2)
show('arithmetic mean of perplexities', (n1 * pp1 + n2 * pp2) / (n1 + n2), 0)
assert close(comb, 2 ** 3.75)
# Problem 4: conversions
show('5.0 nats per token in bits per char', 5.0 / LOG2 * ratio, 2)
show('GPT bits per char 4dp', gpt_nats / LOG2, 4)
need = gpt_nats / ratio
show('per-token nats to match GPT', need, 2)
show('per-token perplexity to match GPT', math.exp(need), 0)

(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'perplexity-and-source-coding.json').write_text(json.dumps(out, indent=1, sort_keys=True) + '\n',
                                                                 encoding='utf-8')
page.done()
