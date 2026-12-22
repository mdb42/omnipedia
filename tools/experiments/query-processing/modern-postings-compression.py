"""Numbers for /library/modern-postings-compression.

Run from this folder (needs NLTK and the Reuters corpus). The last section reads this site's search
index and so needs the repository's virtual environment and git; with --no-site everything else runs
under either Python and prints the same:

    NLTK_DATA_DIR=<dir with corpora/reuters> ../../../.venv/Scripts/python.exe modern-postings-compression.py

Three to seven minutes. The postings are those of /library/index-compression: Reuters-21578 through
tools/experiments/indexing/reuters_data.py (10,788 stories, 29,187 terms, 725,793 postings, docIDs in
Reuters-ID order), and the variable-byte, gamma and delta codes are imported from that folder's
codes.py, so that the baseline rows reproduce that page's table.

Codes measured here (each encodes every list to a string of bits and decodes it back; the decoded list
must equal the original, and the bit count must equal the formula used for the size):

  bp(B)        binary packing: gaps in blocks of B, each block an 8-bit width w and then w bits per gap;
               the last block of a list is shorter.
  bp128+vb     binary packing for the full blocks of 128 and variable byte for the rest of the list.
  patched(B)   patched binary packing: per block, a width w chosen to minimize the block's size; the low w
               bits of every gap are packed; a gap that needs more bits is an exception, stored as an
               8-bit position and its high bits. Header: w and the number of exceptions (8 bits each),
               and the largest width (8 bits) when there are exceptions.
  simple9      Simple-9 (Anh and Moffat 2005): 32-bit words, a 4-bit selector and 28 data bits.
  elias-fano   the docIDs themselves (not gaps), n = df, universe u = N: the low l = floor(log2(u/n)) bits
               of each docID, and the high parts as unary-coded gaps.

Sizes are exact bit counts: no padding to bytes between lists, the convention of the gamma row of
/library/index-compression. Every list's length (its document frequency) is taken from the dictionary.
Every table row printed is required to appear, character for character, on the page.
"""
import math
import random
import sys
from collections import Counter
from fractions import Fraction as Fr

import qp_common as Q
from qp_common import Page, half_up, median_iqr

sys.path.insert(0, str(Q.ROOT / 'tools' / 'experiments' / 'indexing'))
from codes import (delta_bits, gamma_bits, gamma_decode, gamma_encode, gaps, ungaps, vb_bytes,  # noqa: E402
                   vb_decode, vb_encode)
from reuters_data import build_index, documents  # noqa: E402

page = Page('modern-postings-compression')


# =============================================================================================
# The codes
# =============================================================================================
def bits_of(x, w):
    return format(x, f'0{w}b') if w else ''


# ---- binary packing --------------------------------------------------------------------------
def bp_encode(gs, B):
    out = []
    for i in range(0, len(gs), B):
        blk = gs[i:i + B]
        w = max(blk).bit_length()
        out.append(bits_of(w, 8))
        out.extend(bits_of(g, w) for g in blk)
    return ''.join(out)


def bp_decode(bits, n, B):
    out, i = [], 0
    while len(out) < n:
        w = int(bits[i:i + 8], 2)
        i += 8
        for _ in range(min(B, n - len(out))):
            out.append(int(bits[i:i + w], 2))
            i += w
    assert i == len(bits)
    return out


def bp_bits(gs, B):
    return sum(8 + len(gs[i:i + B]) * max(gs[i:i + B]).bit_length() for i in range(0, len(gs), B))


# ---- binary packing of full blocks, variable byte for the tail --------------------------------
def bpvb_encode(gs, B=128):
    full = len(gs) - len(gs) % B
    return bp_encode(gs[:full], B) + ''.join(bits_of(b, 8) for b in vb_encode(gs[full:]))


def bpvb_decode(bits, n, B=128):
    full = n - n % B
    cut = bp_bits_len(bits, full, B)
    head = bp_decode(bits[:cut], full, B) if full else []
    tail = bits[cut:]
    return head + vb_decode([int(tail[i:i + 8], 2) for i in range(0, len(tail), 8)])


def bp_bits_len(bits, n, B):
    i, done = 0, 0
    while done < n:
        w = int(bits[i:i + 8], 2)
        i += 8 + w * min(B, n - done)
        done += min(B, n - done)
    return i


def bpvb_bits(gs, B=128):
    full = len(gs) - len(gs) % B
    return (bp_bits(gs[:full], B) if full else 0) + 8 * sum(vb_bytes(g) for g in gs[full:])


# ---- patched binary packing -------------------------------------------------------------------
def patched_cost(blk, w, maxw):
    c = sum(1 for g in blk if g.bit_length() > w)
    return 16 + len(blk) * w + (8 + c * (8 + maxw - w) if c else 0), c


def patched_width(blk):
    """The width that minimizes the block's size (the smallest such width on a tie)."""
    maxw = max(blk).bit_length()
    best = min(range(maxw + 1), key=lambda w: (patched_cost(blk, w, maxw)[0], w))
    return best, maxw


def patched_encode(gs, B):
    out = []
    for i in range(0, len(gs), B):
        blk = gs[i:i + B]
        w, maxw = patched_width(blk)
        exc = [(j, g >> w) for j, g in enumerate(blk) if g.bit_length() > w]
        out.append(bits_of(w, 8) + bits_of(len(exc), 8))
        out.extend(bits_of(g & ((1 << w) - 1), w) for g in blk)
        if exc:
            out.append(bits_of(maxw, 8))
            out.extend(bits_of(j, 8) for j, _ in exc)
            out.extend(bits_of(h, maxw - w) for _, h in exc)
    return ''.join(out)


def patched_decode(bits, n, B):
    out, i = [], 0
    while len(out) < n:
        w, c = int(bits[i:i + 8], 2), int(bits[i + 8:i + 16], 2)
        i += 16
        m = min(B, n - len(out))
        blk = []
        for _ in range(m):
            blk.append(int(bits[i:i + w], 2) if w else 0)
            i += w
        if c:
            maxw = int(bits[i:i + 8], 2)
            i += 8
            pos = [int(bits[i + 8 * j:i + 8 * j + 8], 2) for j in range(c)]
            i += 8 * c
            for j in pos:                                   # the patch: add the high bits back
                blk[j] |= int(bits[i:i + maxw - w], 2) << w
                i += maxw - w
        out.extend(blk)
    assert i == len(bits)
    return out


def patched_bits(gs, B):
    total = exceptions = 0
    for i in range(0, len(gs), B):
        blk = gs[i:i + B]
        w, maxw = patched_width(blk)
        cost, c = patched_cost(blk, w, maxw)
        total += cost
        exceptions += c
    return total, exceptions


# ---- Simple-9 ---------------------------------------------------------------------------------
S9 = [(28, 1), (14, 2), (9, 3), (7, 4), (5, 5), (4, 7), (3, 9), (2, 14), (1, 28)]   # (integers, bits each)


def s9_words(gs):
    """The packing as a list of (selector, integers in the word)."""
    words, i = [], 0
    while i < len(gs):
        for sel, (cnt, w) in enumerate(S9):
            take = gs[i:i + cnt]
            if all(g.bit_length() <= w for g in take):
                words.append((sel, take))
                i += len(take)
                break
        else:
            raise ValueError('gap needs more than 28 bits')
    return words


def s9_encode(gs):
    out = []
    for sel, take in s9_words(gs):
        cnt, w = S9[sel]
        body = ''.join(bits_of(g, w) for g in take)
        out.append(bits_of(sel, 4) + body + '0' * (28 - len(body)))
    return ''.join(out)


def s9_decode(bits, n):
    out = []
    for i in range(0, len(bits), 32):
        cnt, w = S9[int(bits[i:i + 4], 2)]
        for j in range(min(cnt, n - len(out))):
            out.append(int(bits[i + 4 + j * w:i + 4 + (j + 1) * w], 2))
    return out


def s9_bits(gs):
    return 32 * len(s9_words(gs))


# ---- Elias-Fano -------------------------------------------------------------------------------
def ef_low_bits(n, u):
    """max(0, floor(log2(u/n))): the largest l with n * 2**l <= u, or 0."""
    l = 0
    while n * (1 << (l + 1)) <= u:
        l += 1
    return l


def ef_encode(xs, u):
    """(low bits, high bits) of the increasing sequence xs with every x <= u."""
    n = len(xs)
    l = ef_low_bits(n, u)
    low = ''.join(bits_of(x & ((1 << l) - 1), l) for x in xs)
    high, prev = [], 0
    for x in xs:
        h = x >> l
        high.append('0' * (h - prev) + '1')              # the gap between high parts in unary
        prev = h
    return low, ''.join(high)


def ef_decode(low, high, n, u):
    l = ef_low_bits(n, u)
    out, h, i = [], 0, 0
    for bit in high:
        if bit == '0':
            h += 1
        else:
            out.append((h << l) | (int(low[i * l:(i + 1) * l], 2) if l else 0))
            i += 1
    assert i == n
    return out


def ef_bits(xs, u):
    n = len(xs)
    l = ef_low_bits(n, u)
    return n * l + n + (xs[-1] >> l)


def ef_next_geq(low, high, n, u, b):
    """The first element >= b, reading only the part of the high bits that the bucket of b selects.
    Returns (element or None, number of elements whose low bits were read)."""
    l = ef_low_bits(n, u)
    hb = b >> l
    zeros = ones = pos = 0
    while pos < len(high) and zeros < hb:                 # skip hb zeros: all elements with a smaller high part
        if high[pos] == '0':
            zeros += 1
        else:
            ones += 1
        pos += 1
    read, h = 0, hb
    while pos < len(high):
        if high[pos] == '0':
            h += 1
        else:
            x = (h << l) | (int(low[ones * l:(ones + 1) * l], 2) if l else 0)
            read += 1
            if x >= b:
                return x, read
            ones += 1
        pos += 1
    return None, read


def ef_bound(n, u):
    """n * (2 + ceil(log2(u/n))), exactly."""
    c = 0
    while n * (1 << c) < u:
        c += 1
    return n * (2 + c)


def log2_binomial(u, n):
    return math.log2(math.comb(u, n))


# =============================================================================================
# 0. Self-test of every code on random lists
# =============================================================================================
rng = random.Random(7)
for _ in range(1500):
    u = rng.choice([20, 300, 10788, 10 ** 6])
    n = rng.randint(1, min(u, 400))
    xs = sorted(rng.sample(range(1, u + 1), n))
    gs = gaps(xs)
    for B in (8, 32, 128):
        e = bp_encode(gs, B)
        assert bp_decode(e, n, B) == gs and len(e) == bp_bits(gs, B)
        e = patched_encode(gs, B)
        assert patched_decode(e, n, B) == gs and len(e) == patched_bits(gs, B)[0]
        assert patched_bits(gs, B)[0] <= bp_bits(gs, B) + 8 * math.ceil(n / B)
    e = bpvb_encode(gs)
    assert bpvb_decode(e, n) == gs and len(e) == bpvb_bits(gs)
    e = s9_encode(gs)
    assert s9_decode(e, n) == gs and len(e) == s9_bits(gs)
    low, high = ef_encode(xs, u)
    assert ef_decode(low, high, n, u) == xs and len(low) + len(high) == ef_bits(xs, u) <= ef_bound(n, u)
    assert high.count('1') == n and high.count('0') <= 2 * n
    for b in (1, xs[0], xs[n // 2], xs[n // 2] + 1, xs[-1], u):
        want = next((x for x in xs if x >= b), None)
        assert ef_next_geq(low, high, n, u, b)[0] == want
print('self-test: every code round-trips on 1,500 random lists; Elias-Fano within its bound on each')

# =============================================================================================
# 1. The collection and the baseline of /library/index-compression
# =============================================================================================
docs = documents()
N = len(docs)
index = build_index(docs)
terms = sorted(index)
M = len(terms)
P = sum(len(v) for v in index.values())
print(f'\nN={N}, M={M}, P={P}')
assert (N, M, P) == (10788, 29187, 725793)
G = {t: gaps(index[t]) for t in terms}


def bpp(bits):
    return half_up(Fr(bits, P), 2)


def mb(bits):
    return half_up(Fr(bits, 8 * 10 ** 6), 3)


vb_total = 8 * sum(vb_bytes(g) for t in terms for g in G[t])
gamma_total = sum(gamma_bits(g) for t in terms for g in G[t])
delta_total = sum(delta_bits(g) for t in terms for g in G[t])
assert (bpp(vb_total), bpp(gamma_total), bpp(delta_total)) == ('9.57', '8.63', '8.08')
assert (mb(vb_total), mb(gamma_total), mb(delta_total)) == ('0.868', '0.783', '0.733')

# pooled gap entropy, as on /library/index-compression
cnt = Counter(g for t in terms for g in G[t])
H = -math.fsum(c / P * math.log2(c / P) for c in sorted(cnt.values()))
assert f'{H:.2f}' == '7.19'
# entropy of the gaps given the document frequency of their list: what a gap code that may change with
# df (and with nothing else) could at best average
by_df = {}
for t in terms:
    by_df.setdefault(len(G[t]), Counter()).update(G[t])
H_df = math.fsum(-c * math.log2(c / sum(cn.values())) for df in sorted(by_df) for cn in [by_df[df]]
                 for c in sorted(cn.values())) / P
print(f'pooled gap entropy {H:.4f}; entropy of gaps given df {H_df:.4f}')
page.chk(f'{H_df:.2f}', '5.96')


def entropy_given_df(lists):
    """Plug-in entropy of the gaps given the length of their list, in bits per posting."""
    groups, total = {}, 0
    for xs in lists:
        groups.setdefault(len(xs), Counter()).update(gaps(xs))
        total += len(xs)
    return math.fsum(-c * math.log2(c / sum(cn.values())) for n in sorted(groups) for cn in [groups[n]]
                     for c in sorted(cn.values())) / total


assert abs(entropy_given_df([index[t] for t in terms]) - H_df) < 1e-12
# the same computation on lists with no clustering at all: every list replaced by a uniformly random
# list of the same length (seeds 0..29)
H_rand = []
for seed in range(30):
    rr = random.Random(seed)
    H_rand.append(Fr(entropy_given_df([sorted(rr.sample(range(1, N + 1), len(index[t]))) for t in terms])))
m_r, q1_r, q3_r = median_iqr(H_rand)
print(f'entropy of gaps given df on random lists of the same lengths, 30 seeds: median {float(m_r):.4f}, '
      f'quartiles {float(q1_r):.4f} to {float(q3_r):.4f}')
page.need(f'{half_up(m_r, 2)} [{half_up(q1_r, 2)}, {half_up(q3_r, 2)}]')
assert half_up(m_r, 2) == '6.05'
# lists on which Elias-Fano takes fewer bits than log2 C(N, df): the counting bound is about the worst
# list of each length, not about these lists
below = sum(1 for t in terms if ef_bits(index[t], N) < log2_binomial(N, len(index[t])))
print('lists on which Elias-Fano is below log2 C(N, df):', below)
page.chk(str(below), '313')

# =============================================================================================
# 2. Round trip of every list, and the sizes
# =============================================================================================
LONG = [t for t in terms if len(index[t]) >= 128]
P_long = sum(len(index[t]) for t in LONG)
print(f'lists with df >= 128: {len(LONG)} of {M}, holding {P_long} postings ({P_long / P:.1%})')
page.chk(f'{len(LONG):,}', '939')
page.chk(f'{P_long:,}', '513,500')
page.chk(half_up(Fr(P_long, P) * 100, 1), '70.8')
full_blocks = sum(len(index[t]) // 128 for t in terms)
assert full_blocks == 3613
page.chk(half_up(Fr(128 * full_blocks, P) * 100, 1), '63.7')

sizes = {}          # name -> (bits over all lists, bits over the long lists)


def measure(name, enc, dec, size, on_docids=False):
    tot = tot_long = 0
    for t in terms:
        src = index[t] if on_docids else G[t]
        e = enc(src)
        assert dec(e, len(src)) == src, (name, t)
        b = len(e) if isinstance(e, str) else len(e[0]) + len(e[1])
        assert b == size(src), (name, t)
        tot += b
        if len(src) >= 128:
            tot_long += b
    sizes[name] = (tot, tot_long)
    print(f'  {name}: {tot} bits, {bpp(tot)} per posting; long lists {half_up(Fr(tot_long, P_long), 2)}')


print('\nround trips (every list encoded, decoded and compared):')
measure('vb', lambda g: ''.join(bits_of(b, 8) for b in vb_encode(g)),
        lambda e, n: vb_decode([int(e[i:i + 8], 2) for i in range(0, len(e), 8)]),
        lambda g: 8 * sum(vb_bytes(x) for x in g))
measure('gamma', gamma_encode, lambda e, n: gamma_decode(e), lambda g: sum(gamma_bits(x) for x in g))
for B in (128, 32, 8):
    measure(f'bp{B}', lambda g, B=B: bp_encode(g, B), lambda e, n, B=B: bp_decode(e, n, B),
            lambda g, B=B: bp_bits(g, B))
measure('bp128+vb', bpvb_encode, bpvb_decode, bpvb_bits)
for B in (128, 32):
    measure(f'patched{B}', lambda g, B=B: patched_encode(g, B), lambda e, n, B=B: patched_decode(e, n, B),
            lambda g, B=B: patched_bits(g, B)[0])
measure('simple9', s9_encode, s9_decode, s9_bits)
measure('elias-fano', lambda x: ef_encode(x, N), lambda e, n: ef_decode(e[0], e[1], n, N),
        lambda x: ef_bits(x, N), on_docids=True)
assert sizes['vb'][0] == vb_total and sizes['gamma'][0] == gamma_total
delta_long = sum(delta_bits(g) for t in LONG for g in G[t])
sizes['delta'] = (delta_total, delta_long)

# every Elias-Fano list within the bound, and the bound summed
ef_bound_total = sum(ef_bound(len(index[t]), N) for t in terms)
assert all(ef_bits(index[t], N) <= ef_bound(len(index[t]), N) for t in terms)
lower_total = math.fsum(log2_binomial(N, len(index[t])) for t in terms)
lower_long = math.fsum(log2_binomial(N, len(index[t])) for t in LONG)
print(f'Elias-Fano bound summed: {bpp(ef_bound_total)} bits per posting; '
      f'sum of log2 C(N, df): {lower_total / P:.2f} per posting, long lists {lower_long / P_long:.2f}')

NAMES = [('vb', 'Variable byte on gaps'), ('gamma', 'Gamma on gaps'), ('delta', 'Delta on gaps'),
         ('simple9', 'Simple-9 on gaps'),
         ('bp128', 'Binary packing, blocks of 128'), ('bp128+vb', 'Binary packing of full blocks of 128, variable byte for the rest'),
         ('bp32', 'Binary packing, blocks of 32'), ('bp8', 'Binary packing, blocks of 8'),
         ('patched128', 'Patched binary packing, blocks of 128'),
         ('patched32', 'Patched binary packing, blocks of 32'),
         ('elias-fano', 'Elias–Fano on docIDs')]
print()
page.row('Encoding', 'Size', 'Bits per posting', 'Bits per posting, lists of 128 or more')
for key, label in NAMES:
    tot, tl = sizes[key]
    page.row(label, mb(tot) + ' MB', bpp(tot), half_up(Fr(tl, P_long), 2))
page.chk(f'{lower_total / P:.2f}', '6.28')
assert f'{lower_long / P_long:.2f}' == '4.72'
page.chk(bpp(ef_bound_total), '7.52')
ef_tot = sizes['elias-fano'][0]
print(f'Elias-Fano above the sum of log2 C(N, df): {(ef_tot - lower_total) / P:.2f} bits per posting; '
      f'long lists {(sizes["elias-fano"][1] - lower_long) / P_long:.2f}')
page.chk(f'{(ef_tot - lower_total) / P:.2f}', '0.63')
assert f'{(sizes["elias-fano"][1] - lower_long) / P_long:.2f}' == '0.66'

# exceptions in the patched code
exc128 = sum(patched_bits(G[t], 128)[1] for t in terms)
blocks128 = sum(math.ceil(len(G[t]) / 128) for t in terms)
exc_long = sum(patched_bits(G[t], 128)[1] for t in LONG)
print(f'patched128: {exc128} exceptions in {blocks128} blocks; in long lists {exc_long} of {P_long} gaps '
      f'({exc_long / P_long:.2%})')
page.chk(f'{exc_long:,}', '27,939')
page.chk(half_up(Fr(exc_long, P_long) * 100, 1), '5.4')

# =============================================================================================
# 3. By document-frequency band (the figure's data), and the two lists of /library/index-compression
# =============================================================================================
BANDS = [(1, 1), (2, 9), (10, 99), (100, 999), (1000, N)]
BAND_CODES = [('vb', lambda t: 8 * sum(vb_bytes(g) for g in G[t])),
              ('gamma', lambda t: sum(gamma_bits(g) for g in G[t])),
              ('bp128', lambda t: bp_bits(G[t], 128)),
              ('patched128', lambda t: patched_bits(G[t], 128)[0]),
              ('elias-fano', lambda t: ef_bits(index[t], N))]
band_rows = []
print()
page.row('Document frequency', 'Share of postings', 'Variable byte', 'Gamma', 'Binary packing (128)', 'Patched (128)',
         'Elias–Fano')
for lo, hi in BANDS:
    sel = [t for t in terms if lo <= len(index[t]) <= hi]
    pp = sum(len(index[t]) for t in sel)
    vals = [Fr(sum(f(t) for t in sel), pp) for _, f in BAND_CODES]
    label = '1' if hi == 1 else f'{lo:,} or more' if hi == N else f'{lo} to {hi}'
    page.row(label, half_up(Fr(pp, P) * 100, 1) + '%', *[half_up(v, 2) for v in vals])
    band_rows.append((label, float(Fr(pp, P)), [float(v) for v in vals]))

print('\nThe two lists of Index Compression')
pal, oil = index['palladium'], index['oil']
assert pal == [1467, 1521, 1792, 1795, 8079] and len(oil) == 1038
page.row('Code', '*palladium* (5 postings)', '*oil* (1,038 postings)', '*oil*, bits per posting')
for label, f in (('Variable byte', lambda x: 8 * sum(vb_bytes(g) for g in gaps(x))),
                 ('Gamma', lambda x: sum(gamma_bits(g) for g in gaps(x))),
                 ('Delta', lambda x: sum(delta_bits(g) for g in gaps(x))),
                 ('Simple-9', lambda x: s9_bits(gaps(x))),
                 ('Binary packing (128)', lambda x: bp_bits(gaps(x), 128)),
                 ('Patched (128)', lambda x: patched_bits(gaps(x), 128)[0]),
                 ('Elias–Fano', lambda x: ef_bits(x, N))):
    page.row(label, f(pal), f'{f(oil):,}', half_up(Fr(f(oil), 1038), 2))
assert 8 * sum(vb_bytes(g) for g in gaps(pal)) == 64 and sum(gamma_bits(g) for g in gaps(pal)) == 77
assert sum(gamma_bits(g) for g in gaps(oil)) == 5728

# ---- palladium in Elias-Fano, bit by bit -----------------------------------------------------
l = ef_low_bits(5, N)
low, high = ef_encode(pal, N)
print(f'\npalladium: u/n = {N / 5:.1f}, l = {l}; high = {high}; low = {" ".join(low[i:i + l] for i in range(0, len(low), l))}')
page.chk(str(l), '11')
page.chk(f'{N / 5:.1f}', '2157.6')
page.need('`00001111001` `00011000001` `00100101011` `00100101110` `01001000100`'
          if False else ' '.join(f'`{low[i:i + l]}`' for i in range(0, len(low), l)))
page.need(f'`{high}`')
page.row('docID', 'Binary (14 bits)', 'High part', 'Low 11 bits')
for x in pal:
    page.row(x, f'`{x:014b}`', x >> l, f'`{x & ((1 << l) - 1):011b}`')
page.chk(str(len(low) + len(high)), '63')
page.chk(str(ef_bound(5, N)), '70')
print('bound', ef_bound(5, N), 'log2 C(N,5) =', f'{log2_binomial(N, 5):.2f}')
page.chk(f'{log2_binomial(N, 5):.1f}', '60.1')
x, read = ef_next_geq(low, high, 5, N, 1700)
print('next_geq(1700):', x, 'low parts read', read)
assert (x, read) == (1792, 3)
x, read = ef_next_geq(low, high, 5, N, 5000)
print('next_geq(5000):', x, 'low parts read', read)
assert (x, read) == (8079, 1)

# ---- oil: Elias-Fano parameters, first block in binary packing and patched -------------------
lo_oil = ef_low_bits(1038, N)
print(f'\noil: u/n = {N / 1038:.2f}, l = {lo_oil}, last = {oil[-1]}, high zeros = {oil[-1] >> lo_oil}, '
      f'bits = {ef_bits(oil, N)}, bound = {ef_bound(1038, N)}, log2 C = {log2_binomial(N, 1038):.0f}')
page.chk(f'{N / 1038:.2f}', '10.39')
page.chk(str(lo_oil), '3')
page.chk(f'{ef_bits(oil, N):,}', '5,499')
page.chk(f'{ef_bound(1038, N):,}', '6,228')
page.chk(f'{log2_binomial(N, 1038):,.0f}', '4,923')
g_oil = gaps(oil)
blk = g_oil[:128]
wcount = Counter(g.bit_length() for g in blk)
print('oil, first block of 128 gaps: widths', sorted(wcount.items()), 'max gap', max(blk))
page.row('Bits needed', 'Gaps in the block')
for w in sorted(wcount):
    page.row(w, wcount[w])
maxw = max(blk).bit_length()
print()
page.row('Width $w$', 'Exceptions', 'Packed part', 'Header and patches', 'Block size in bits')
for w in range(maxw, 1, -1):
    cost, c = patched_cost(blk, w, maxw)
    page.row(w, c, 128 * w, cost - 128 * w, cost)
wbest, _ = patched_width(blk)
page.chk(str(wbest), '5')
print('best width', wbest, 'binary packing', 8 + 128 * maxw)
page.chk(str(8 + 128 * maxw), '776')
print('the same block: gamma', sum(gamma_bits(g) for g in blk), 'vb', 8 * sum(vb_bytes(g) for g in blk),
      'docIDs', oil[0], 'to', oil[127])
page.chk(str(sum(gamma_bits(g) for g in blk)), '714')
page.chk(f'{8 * sum(vb_bytes(g) for g in blk):,}', '1,024')
page.chk(str(max(blk)), '62')
page.chk(str(oil[127]), '1364')
assert oil[0] == 3 and (oil[127] - oil[0]).bit_length() == 11
page.chk(f'{128 * (oil[127] - oil[0]).bit_length():,}', '1,408')
page.chk(half_up(Fr(776, 128), 2), '6.06')
page.chk(f'{math.log2(N):.2f}', '13.40')
page.chk(f'{M - len(LONG):,}', '28,248')
page.chk(half_up(Fr(sizes['delta'][0] - sizes['elias-fano'][0], P), 2), '1.18')
ten = g_oil[:10]
assert ten == [3, 36, 41, 11, 3, 1, 6, 18, 2, 5]
print('oil first ten gaps: Simple-9 words', [(S9[s], take) for s, take in s9_words(ten)], 'bp', bp_bits(ten, 128))
assert [(S9[s], take) for s, take in s9_words(ten)] == [((4, 7), [3, 36, 41, 11]), ((5, 5), [3, 1, 6, 18, 2]),
                                                         ((9, 3), [5])]
page.chk(str(bp_bits(ten, 128)), '68')
page.chk(str(s9_bits(ten)), '96')

# =============================================================================================
# 4. DocID order: the shuffle of /library/index-compression (seeds 0..29)
# =============================================================================================
print('\nshuffling docIDs, seeds 0..29 (about two minutes)')
SHUF = [('gamma', lambda xs: sum(gamma_bits(g) for g in gaps(xs))),
        ('bp128', lambda xs: bp_bits(gaps(xs), 128)),
        ('patched128', lambda xs: patched_bits(gaps(xs), 128)[0]),
        ('elias-fano', lambda xs: ef_bits(xs, N))]
shuf = {name: [] for name, _ in SHUF}
ids = list(range(1, N + 1))
for seed in range(30):
    perm = ids[:]
    random.Random(seed).shuffle(perm)
    tot = {name: 0 for name, _ in SHUF}
    for t in terms:
        xs = sorted(perm[d - 1] for d in index[t])
        for name, f in SHUF:
            tot[name] += f(xs)
    for name in tot:
        shuf[name].append(Fr(tot[name], P))
med_gamma = median_iqr([v * P / (8 * 10 ** 6) for v in shuf['gamma']])
assert half_up(med_gamma[0], 3) == '0.815'             # /library/index-compression's median for gamma, in MB
print()
page.row('Encoding', 'Filing order', 'Random order, median [quartiles] of 30')
for name, label in (('gamma', 'Gamma on gaps'), ('bp128', 'Binary packing, blocks of 128'),
                    ('patched128', 'Patched binary packing, blocks of 128'), ('elias-fano', 'Elias–Fano on docIDs')):
    m, q1, q3 = median_iqr(shuf[name])
    page.row(label, bpp(sizes[name][0]), f'{half_up(m, 2)} [{half_up(q1, 2)}, {half_up(q3, 2)}]')

# =============================================================================================
# 5. Worked problems
# =============================================================================================
print('\n== Worked problems ==')
# Problem 1: Elias-Fano by hand on a short list adapted from Manning, Raghavan and Schuetze (2008), Exercise 5.6,
# with new numbers
ex = [3, 5, 6, 8, 9, 40, 41, 43, 210, 212, 213, 300]
u1 = 300
l1 = ef_low_bits(len(ex), u1)
low1, high1 = ef_encode(ex, u1)
print(f'P1: n={len(ex)}, u={u1}, u/n={u1 / len(ex):.2f}, l={l1}, high={high1} ({len(high1)} bits), '
      f'low={" ".join(low1[i:i + l1] for i in range(0, len(low1), l1))}, total {len(low1) + len(high1)}, '
      f'bound {ef_bound(len(ex), u1)}, gamma {sum(gamma_bits(g) for g in gaps(ex))}, '
      f'vb {8 * sum(vb_bytes(g) for g in gaps(ex))}, log2C {log2_binomial(u1, len(ex)):.1f}')
assert ef_decode(low1, high1, len(ex), u1) == ex
page.chk(str(l1), '4')
page.need(f'`{high1}`')
page.need(' '.join(f'`{low1[i:i + l1]}`' for i in range(0, len(low1), l1)))
page.chk(str(len(low1) + len(high1)), '78')
page.chk(str(ef_bound(len(ex), u1)), '84')
page.chk(f'{log2_binomial(u1, len(ex)):.1f}', '69.6')
assert sum(gamma_bits(g) for g in gaps(ex)) == 56 and 8 * sum(vb_bytes(g) for g in gaps(ex)) == 104
page.chk(str(sum(gamma_bits(g) for g in gaps(ex))), '56')
assert u1 == 25 * len(ex) and high1.count('1') == 12 and high1.count('0') == 18 and len(high1) == 30
page.chk(str(math.floor(log2_binomial(u1, len(ex)))), '69')
page.row('docID', 'High part ($\\lfloor x / 16 \\rfloor$)', 'Low 4 bits')
for x in ex:
    page.row(x, x >> l1, f'`{x & 15:04b}`')
x, read = ef_next_geq(low1, high1, len(ex), u1, 100)
assert (x, read) == (210, 1)
# the hand trace: the 6th zero of the upper bits is bit 14, with 8 ones before it
assert [i + 1 for i, b in enumerate(high1) if b == '0'][5] == 14 and high1[:14].count('1') == 8

# Problem 2: the same list in binary packing, patched (one block of 12) and Simple-9
g1 = gaps(ex)
assert g1 == [3, 2, 1, 2, 1, 31, 1, 2, 167, 2, 1, 87]
maxw1 = max(g1).bit_length()
print('P2: gaps', g1, 'widths', [g.bit_length() for g in g1])
page.row('Width $w$', 'Exceptions', 'Block size in bits')
for w in range(maxw1, 1, -1):
    cost, c = patched_cost(g1, w, maxw1)
    page.row(w, c, cost)
assert [patched_cost(g1, w, maxw1)[0] for w in (1, 0)] == [156, 216]
wb, _ = patched_width(g1)
page.chk(str(wb), '2')
page.chk(str(bp_bits(g1, 128)), '104')
page.chk(str(patched_bits(g1, 128)[0]), '90')
assert [S9[s] for s, _ in s9_words(g1)] == [(5, 5), (3, 9), (3, 9), (4, 7)]
print('P2 simple9', [(S9[s], take) for s, take in s9_words(g1)], s9_bits(g1))
page.chk(str(s9_bits(g1)), '128')

# Problem 3: where Elias-Fano beats a gamma code on evenly spaced lists and where it loses
# evenly spaced: n docIDs with gap g in a universe u = n * g
print('P3:')
page.row('Gap $g$', 'Gamma bits per posting', 'Elias–Fano bits per posting')
for g in (1, 2, 3, 4, 8, 10, 16, 100, 1000):
    n = 1000
    xs = [g * (i + 1) for i in range(n)]
    e = ef_bits(xs, n * g)
    page.row(f'{g:,}', gamma_bits(g), half_up(Fr(e, n), 2))
# clustered: 1,000 consecutive docIDs at the end of a universe of 1,000,000
xs = list(range(999001, 1000001))
gam = sum(gamma_bits(g) for g in gaps(xs))
print('clustered run: gamma', gam, 'EF', ef_bits(xs, 10 ** 6), 'bp128', bp_bits(gaps(xs), 128),
      'patched', patched_bits(gaps(xs), 128)[0])
page.chk(f'{gam:,}', '1,038')
page.chk(f'{ef_bits(xs, 10 ** 6):,}', '11,953')
page.chk(f'{patched_bits(gaps(xs), 128)[0]:,}', '1,163')
page.chk(f'{bp_bits(gaps(xs), 128):,}', '3,496')

# Problem 4: a bitmap of N bits against Elias-Fano for dense lists
print('P4:')
page.row('$u/n$', 'Elias–Fano bound, bits per element', 'Bitmap, bits per element')
for ratio in (1, 2, 3, 4, 5, 8, 16):
    c = 0
    while (1 << c) < ratio:
        c += 1
    page.row(ratio, 2 + c, ratio)
dense = [t for t in terms if ef_bits(index[t], N) > N]
hybrid = sum(min(ef_bits(index[t], N), N) for t in terms)
print(f'lists where a bitmap of N bits is smaller than Elias-Fano: {len(dense)} '
      f'(smallest df {min(len(index[t]) for t in dense)}), holding {sum(len(index[t]) for t in dense)} postings; '
      f'hybrid total {bpp(hybrid)} bits per posting; N/4 = {N / 4}')
page.chk(str(len(dense)), '32')
page.chk(f'{min(len(index[t]) for t in dense):,}', '2,804')
page.chk(bpp(hybrid), '6.78')
page.chk(f"{sum(len(index[t]) for t in dense):,}", '139,976')
the = index['the']
print(f'the: df {len(the)}, EF {ef_bits(the, N)}, bitmap {N}, gamma {sum(gamma_bits(g) for g in gaps(the))}')
page.chk(f'{len(the):,}', '6,951')
page.chk(f'{ef_bits(the, N):,}', '17,739')
page.chk(f'{sum(gamma_bits(g) for g in gaps(the)):,}', '12,099')

# =============================================================================================
# 6. This site's index: Python objects against coded postings
# =============================================================================================
if '--no-site' not in sys.argv:
    print('\n== This site, commit', Q.SITE_COMMIT, '==')
    S = Q.site_index()
    Q.site_check(S, 679, 26905, 472168)
    ix = S['index']
    Ns = S['N']
    seen = set()

    def deep(o):
        """Bytes of a Python object and everything it holds (each object counted once)."""
        if id(o) in seen:
            return 0
        seen.add(id(o))
        b = sys.getsizeof(o)
        if isinstance(o, dict):
            b += sum(deep(k) + deep(v) for k, v in o.items())
        elif isinstance(o, (list, tuple, set, frozenset)):
            b += sum(deep(x) for x in o)
        return b

    def nested(ix):
        """The postings in the layout app/search.py used until it packed positions (PR #285, 2026-11-17),
        term -> {doc: {field: [positions]}}, rebuilt in the order it was built (pages in turn, fields
        in FIELDS order, positions appended one at a time), so its Python objects are those measured here."""
        from collections import defaultdict
        S_, _ = Q._app_modules()
        old = defaultdict(dict)
        for t, by_field in ix.postings.items():
            for d in sorted(ix._docs_with(t)):
                for f, by_doc in by_field.items():
                    if d in by_doc:
                        plist = old[t].setdefault(d, {}).setdefault(f, [])
                        for x in S_.unpack(by_doc[d]):
                            plist.append(x)
        return old

    postings = nested(ix)
    py_bytes = deep(dict(postings))
    n_post = n_pos = 0
    doc_gamma = doc_ef = pos_bits = 0
    for t, p in postings.items():
        ds = sorted(d + 1 for d in p)
        n_post += len(ds)
        doc_gamma += sum(gamma_bits(g) for g in gaps(ds))
        doc_ef += min(ef_bits(ds, Ns), Ns)
        for d, fp in p.items():
            pos_bits += 3 * len(fp) + 5                   # which fields are present: a 5-bit mask
            for f, plist in fp.items():
                n_pos += len(plist)
                pos_bits += gamma_bits(len(plist))         # the count
                pos_bits += sum(gamma_bits(g) for g in gaps([x + 1 for x in plist]))
            pos_bits -= 3 * len(fp)
    print(f'postings {n_post}, positions {n_pos}; Python objects {py_bytes / 1e6:.1f} MB; docIDs gamma '
          f'{doc_gamma / 8e6:.3f} MB, Elias-Fano or bitmap {doc_ef / 8e6:.3f} MB; field masks, counts and '
          f'positions (gamma) {pos_bits / 8e6:.3f} MB')
    assert (Ns, n_post) == (S['N'], S['postings'])
    page.row('Representation of the postings', 'Size')
    page.row('Nested Python dictionaries and lists, as `app/search.py` held them before November 2026', f'{py_bytes / 1e6:.0f} MB')
    page.row('DocIDs: gamma codes on gaps', f'{doc_gamma / 8e6:.2f} MB')
    page.row('DocIDs: Elias–Fano, or a bitmap where smaller', f'{doc_ef / 8e6:.2f} MB')
    page.row('Field masks, counts and positions: gamma codes', f'{pos_bits / 8e6:.2f} MB')
    print(f'docIDs {float(Fr(doc_ef, n_post)):.3f} bits per posting; positions with masks and counts '
          f'{float(Fr(pos_bits, n_pos)):.3f} bits per position; coded total {(doc_ef + pos_bits) / 8e6:.2f} MB; '
          f'ratio {py_bytes * 8 / (doc_ef + pos_bits):.1f}')
    page.chk(f'{n_pos:,}', '1,678,311')
    page.chk(half_up(Fr(doc_ef, n_post), 2), '3.96')
    page.chk(half_up(Fr(pos_bits, n_pos), 2), '17.24')
    assert 3.5e6 < (doc_ef + pos_bits) / 8 < 4e6 and 50 < py_bytes * 8 / (doc_ef + pos_bits) < 56
else:
    print('\n(site index skipped: --no-site)')

# =============================================================================================
# 7. Added checks (appended; earlier output unchanged)
# =============================================================================================
print('\n== Added checks ==')
# per list: where the gamma code is smaller than Elias-Fano
g_lt = [t for t in terms if sum(gamma_bits(g) for g in G[t]) < ef_bits(index[t], N)]
g_lt_rare = [t for t in g_lt if len(index[t]) < 1000]
print(f'lists where gamma < Elias-Fano: {len(g_lt)}, of which {len(g_lt_rare)} have df < 1000')
page.chk(str(len(g_lt)), '344')
page.chk(str(len(g_lt_rare)), '275')
for t, df, gb, eb in (('nine', '931', '4,863', '5,072'), ('japan', '661', '3,715', '3,979')):
    got = (f'{len(index[t]):,}', f'{sum(gamma_bits(g) for g in G[t]):,}', f'{ef_bits(index[t], N):,}')
    print(t, *got)
    assert got == (df, gb, eb), (t, got)
    for v in got:
        page.need(v)
# by band: delta against Elias-Fano (delta is not in the band table)
for lo, hi in BANDS:
    sel = [t for t in terms if lo <= len(index[t]) <= hi]
    pp = sum(len(index[t]) for t in sel)
    dv = Fr(sum(delta_bits(g) for t in sel for g in G[t]), pp)
    ev = Fr(sum(ef_bits(index[t], N) for t in sel), pp)
    print(f'band {lo}-{hi}: delta {float(dv):.4f}, Elias-Fano {float(ev):.4f}')
    assert (dv < ev) == (lo == 1000)
    if lo == 1000:
        page.chk(dv, '3.73')
# filing order against the full range of the 30 shuffles
for name in ('gamma', 'bp128', 'patched128', 'elias-fano'):
    filing = Fr(sizes[name][0], P)
    lo_, hi_ = min(shuf[name]), max(shuf[name])
    print(f'{name}: filing {float(filing):.4f}, shuffles {float(lo_):.4f} to {float(hi_):.4f}')
    assert filing < lo_ or filing > hi_
if '--no-site' not in sys.argv:
    print('site terms with postings:', len(postings))
    page.chk(f'{len(postings):,}', '26,905')

# Cross-page checks (appended; one line of output). Block-Max Indexes quotes this script's range of codes and
# Index Compression's shuffle, which section 4 repeats; this page quotes Index Compression's entropy and shuffle,
# which this script computes too.
xbm = Page('block-max-indexes')
code_bpp = {name: Fr(bits, P) for name, (bits, _) in sizes.items()}
assert min(code_bpp, key=code_bpp.get) == 'elias-fano' and max(code_bpp, key=code_bpp.get) == 'vb'
xbm.chk(f"{bpp(sizes['elias-fano'][0])} bits (Elias–Fano) to {bpp(sizes['vb'][0])} bits (variable byte)",
        '6.91 bits (Elias–Fano) to 9.57 bits (variable byte)')
g_file, g_med = Fr(sizes['gamma'][0], P), median_iqr(shuf['gamma'])[0]
xbm.chk(half_up((1 - g_file / g_med) * 100), '4')
xbm.need('makes its gamma-coded gaps about 4 percent smaller than a random order does')
xmp = Page('modern-postings-compression')
xmp.chk(f'{H:.2f}', '7.19')
xmp.need('computes the entropy of the pooled gap distribution of this index, 7.19 bits')
xmp.chk(half_up((g_med / g_file - 1) * 100), '4')
xmp.need('found the gamma-coded size rising by about 4 percent')
Q.cross_done(xbm, xmp)

# figure data
import json  # noqa: E402
out = Q.ROOT / 'tools' / 'experiments' / 'query-processing' / 'data'
out.mkdir(exist_ok=True)
(out / 'compression_bands.json').write_text(json.dumps(
    {'codes': [c for c, _ in BAND_CODES], 'bands': [{'label': a, 'share': round(b, 6), 'bits': [round(x, 6) for x in c]}
                                                    for a, b, c in band_rows]}, indent=1) + '\n', encoding='utf-8')
page.done()
