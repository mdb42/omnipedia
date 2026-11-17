"""Numbers for the library article `mutual-information` (Information Theory unit).

Data
- Reuters-21578, ModApte training stories through NLTK, with the text processing of
  ../reuters/reuters_nb.py (infotheory.reuters_train(); NLTK_DATA_DIR names the folder holding
  corpora/reuters.zip, default <system temp>/nltk_data). Loading takes about 20 seconds.
- The seventeen documents of the clustering evaluation article (table copied from that page).
- The Tiny Shakespeare text (infotheory.shakespeare()).
Every number the article shows is recomputed here, asserted, and searched for on the page.

Sections
  1. The definition as a divergence; pointwise values; the three forms; bounds
  2. Conditional mutual information and the chain rule (wheat and corn); exclusive or
  3. Data processing: counts of wheat against presence; the case of equality; random Markov chains
  4. Information gain (Challenger flights); merging clusters (seventeen documents)
  5. Characters at a distance; shuffled text (30 seeds: 0..29; median and IQR); the size of the bias
  6. Worked problems

Writes data/mutual-information.json for tools/figures/mutual-information.py.

Run (system Python 3.13 or the repository environment, 3.11; needs NLTK; about 5 minutes):
    python tools/experiments/statistics/mutual-information.py
"""
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import infotheory as it  # noqa: E402

page = it.Page('mutual-information')
chk = page.chk
E = math.e
close = lambda a, b, tol=1e-9: abs(a - b) <= tol  # noqa: E731

train_ids, tokens, labels = it.reuters_train()
N = len(train_ids)
assert N == 7769
grain = {d: 'grain' in labels[d] for d in train_ids}
cnt = {d: Counter(tokens[d]) for d in train_ids}


def tab(f):
    c = Counter()
    for d in train_ids:
        c[f(d)] += 1
    return c


def cond_mi(table3, base=2.0):
    """I(X; Y | Z) of a table {(x, y, z): count} from its definition: the average over z of the
    mutual information within z."""
    n = sum(table3.values())
    by_z = {}
    for (x, y, z), v in table3.items():
        by_z.setdefault(z, Counter())[(x, y)] += v
    return math.fsum(sum(t.values()) / n * it.mutual_information(t, base) for _, t in sorted(by_z.items(), key=repr))


# ---------------------------------------------------------------- 1. definition, forms, bounds
print('== 1. Definition and forms')
W = tab(lambda d: (cnt[d]['wheat'] > 0, grain[d]))
assert (W[(True, True)], W[(True, False)], W[(False, True)], W[(False, False)]) == (227, 16, 206, 7320)
assert sum(grain.values()) == 433 and W[(True, True)] + W[(True, False)] == 243
J = it.joint_entropies(W, 2)
chk(J['I'], '0.124'); chk(J['I'], '0.1239'); chk(J['I'], '0.12395'); chk(J['HY'], '0.310'); chk(J['HY'], '0.3103')
chk(J['HX'], '0.2008'); chk(J['HXY'], '0.3871')
assert close(J['HX'] + J['HY'] - J['HXY'], J['I'], 1e-12) and close(J['HY'] - J['HY_X'], J['I'], 1e-12)
assert close(J['HX'] - J['HX_Y'], J['I'], 1e-12) and J['I'] <= min(J['HX'], J['HY'])
mx, my = it.marginal(W, 0), it.marginal(W, 1)
pmi = {k: math.log2(v * N / (mx[k[0]] * my[k[1]])) for k, v in W.items()}
chk(243 * 433 / N, '13.5'); chk(227 / (243 * 433 / N), '16.8'); chk(pmi[(True, True)], '4.07')
chk(pmi[(True, False)], '-3.84'); chk(pmi[(False, True)], '-1.03'); chk(pmi[(False, False)], '0.04')
assert close(math.fsum(W[k] / N * pmi[k] for k in sorted(W)), J['I'], 1e-12)
LT = tab(lambda d: (cnt[d]['lt'] > 0, grain[d]))
assert LT[(True, True)] == 2
chk(it.mutual_information(LT, 2), '0.066')
# properties on seeded random tables
rnd = random.Random(1951)
for _ in range(5000):
    r, c = rnd.randint(2, 5), rnd.randint(2, 5)
    T = {(i, j): rnd.randint(0, 9) for i in range(r) for j in range(c)}
    if sum(T.values()) == 0:
        continue
    T = {k: v for k, v in T.items() if v}
    j = it.joint_entropies(T, 2)
    assert j['I'] >= -1e-12 and j['I'] <= min(j['HX'], j['HY']) + 1e-12
    assert close(j['I'], j['HX'] - j['HX_Y'], 1e-9) and close(j['I'], j['HX'] + j['HY'] - j['HXY'], 1e-9)
    assert close(j['I'], it.mutual_information({(b, a): v for (a, b), v in T.items()}, 2), 1e-12)
    assert close(j['HXY'], j['HX_Y'] + j['I'] + j['HY_X'], 1e-9)
    tot = sum(T.values())
    a, b = it.marginal(T, 0), it.marginal(T, 1)
    indep = all(T.get((x, y), 0) * tot == a[x] * b[y] for x in a for y in b)
    assert (j['I'] < 1e-12) == indep
# I(X; X) = H(X)
assert close(it.mutual_information({(k, k): v for k, v in mx.items()}, 2), it.entropy(mx, 2), 1e-12)
# the running examples of the other two articles
text = it.shakespeare()
n = len(text)
pairs = Counter(zip(text[:-1], text[1:]))
Jc = it.joint_entropies(pairs, 2)
chk(Jc['I'], '1.2410'); chk(Jc['HX'], '4.7794'); chk(Jc['HY'], '4.7793'); chk(Jc['HXY'], '8.3177'); chk(Jc['HY_X'], '3.5383')
chk(Jc['HX_Y'], '3.5383'); chk(Jc['I'] / Jc['HY'], '0.26'); chk(it.mutual_information(pairs, E), '0.8602')
DOCS = {(1, 'x'): 5, (1, 'o'): 1, (2, 'x'): 1, (2, 'o'): 4, (2, 'd'): 1, (3, 'x'): 2, (3, 'd'): 3}
Jd = it.joint_entropies(DOCS, E)
chk(Jd['I'], '0.3919'); chk(Jd['HX'], '1.0951'); chk(Jd['HY'], '1.0551'); chk(Jd['I'] / ((Jd['HX'] + Jd['HY']) / 2), '0.365')
print(f'  wheat: I {J["I"]:.5f}, H(U) {J["HX"]:.4f}, H(C) {J["HY"]:.4f}, H(U,C) {J["HXY"]:.4f} bits')

# ---------------------------------------------------------------- 2. chain rule
print('== 2. Conditional mutual information and the chain rule')
WK = tab(lambda d: ((cnt[d]['wheat'] > 0, cnt[d]['corn'] > 0), grain[d]))
for key, shown in (((True, True), (60, 4)), ((True, False), (167, 12)), ((False, True), (81, 28)), ((False, False), (125, 7292))):
    assert (WK[(key, True)], WK[(key, False)]) == shown
K = tab(lambda d: (cnt[d]['corn'] > 0, grain[d]))
i_joint, i_w, i_k = it.mutual_information(WK, 2), J['I'], it.mutual_information(K, 2)
chk(i_joint, '0.1700'); chk(i_k, '0.0650'); chk(i_k, '0.065'); chk(i_w + i_k, '0.1890'); chk(i_w + i_k, '0.189')
T3 = tab(lambda d: (grain[d], cnt[d]['corn'] > 0, cnt[d]['wheat'] > 0))      # (C, K, W): I(C; K | W)
i_k_given_w = cond_mi(T3, 2)
chk(i_k_given_w, '0.0460')
assert close(i_joint, i_w + i_k_given_w, 1e-12)
T3b = tab(lambda d: (grain[d], cnt[d]['wheat'] > 0, cnt[d]['corn'] > 0))     # (C, W, K): I(C; W | K)
assert close(i_joint, i_k + cond_mi(T3b, 2), 1e-12)
within_wheat = Counter({(k[0][1], k[1]): v for k, v in WK.items() if k[0][0]})
assert sum(within_wheat.values()) == 243
chk(it.mutual_information(within_wheat, 2), '0.00005'); chk(60 / 64, '0.94'); chk(167 / 179, '0.93')
WKtab = tab(lambda d: (cnt[d]['wheat'] > 0, cnt[d]['corn'] > 0))
chk(it.mutual_information(WKtab, 2), '0.0222')
assert (WKtab[(True, True)], WKtab[(False, True)], WKtab[(True, True)] + WKtab[(True, False)]) == (64, 109, 243)
assert WKtab[(False, True)] + WKtab[(False, False)] == 7526
chk(100 * 64 / 243, '26'); chk(100 * 109 / 7526, '1.4')
# H(X | Z) - H(X | Y, Z) agrees with the definition, on random three-way tables; chain rule
for _ in range(3000):
    T = {(x, y, z): rnd.randint(0, 6) for x in range(2) for y in range(3) for z in range(2)}
    T = {k: v for k, v in T.items() if v}
    if len(T) < 2:
        continue
    xz = Counter(); x_yz = Counter(); x_all = Counter(); xy = Counter()
    for (x, y, z), v in T.items():
        xz[(x, z)] += v; x_yz[(x, (y, z))] += v; xy[(x, y)] += v
    cmi = cond_mi(T, 2)
    assert cmi >= -1e-12
    assert close(cmi, it.joint_entropies(xz, 2)['HX_Y'] - it.joint_entropies(x_yz, 2)['HX_Y'], 1e-9)
    assert close(it.mutual_information(x_yz, 2), it.mutual_information(xz, 2) + cmi, 1e-9)
# exclusive or
XOR = {(x, y, x ^ y): 1 for x in (0, 1) for y in (0, 1)}
xy = Counter(); xz = Counter(); x_yz = Counter()
for (x, y, z), v in XOR.items():
    xy[(x, y)] += v; xz[(x, z)] += v; x_yz[(x, (y, z))] += v
assert it.mutual_information(xy, 2) == 0 and it.mutual_information(xz, 2) == 0
assert cond_mi(XOR, 2) == 1 and it.mutual_information(x_yz, 2) == 1
assert cond_mi({(x, z, y): v for (x, y, z), v in XOR.items()}, 2) == 1          # I(X; Z | Y) = 1: not a Markov chain
print(f'  I(C; W, K) {i_joint:.5f} = {i_w:.5f} + {i_k_given_w:.5f}; I(C; K) {i_k:.5f}')

# ---------------------------------------------------------------- 3. data processing
print('== 3. Data processing')
full = tab(lambda d: (cnt[d]['wheat'], grain[d]))
assert max(k[0] for k in full) == 19
capped = tab(lambda d: (min(cnt[d]['wheat'], 3), grain[d]))
for k, shown in ((0, (206, 7320)), (1, (42, 13)), (2, (62, 3)), (3, (123, 0))):
    assert (capped[(k, True)], capped[(k, False)]) == shown
i_full, i_cap = it.mutual_information(full, 2), it.mutual_information(capped, 2)
chk(i_full, '0.1271'); chk(i_cap, '0.1271'); chk(i_full - i_w, '0.0031'); chk(100 * (i_full - i_w) / i_w, '2.5')
assert close(i_full, i_cap, 1e-12) and i_w < i_full
assert all(not k[1] or True for k in full) and all(k[1] for k in full if k[0] >= 3)        # 3 or more: always grain
assert i_w < it.mutual_information(tab(lambda d: (min(cnt[d]['wheat'], 2), grain[d])), 2) < i_full
# random Markov chains X -> Y -> Z: I(X; Z) <= I(X; Y) and <= I(Y; Z); equality iff I(X; Y | Z) = 0
for _ in range(3000):
    nx, ny, nz = rnd.randint(2, 4), rnd.randint(2, 4), rnd.randint(2, 4)
    px = [rnd.randint(1, 5) for _ in range(nx)]
    py_x = [[rnd.randint(0, 4) for _ in range(ny)] for _ in range(nx)]
    pz_y = [[rnd.randint(0, 4) for _ in range(nz)] for _ in range(ny)]
    if any(sum(r) == 0 for r in py_x) or any(sum(r) == 0 for r in pz_y):
        continue
    T = {}
    for x in range(nx):
        for y in range(ny):
            for z in range(nz):
                # integer weights proportional to p(x) p(y|x) p(z|y)
                w = px[x] * py_x[x][y] * math.prod(sum(r) for i, r in enumerate(py_x) if i != x) \
                    * pz_y[y][z] * math.prod(sum(r) for i, r in enumerate(pz_y) if i != y)
                if w:
                    T[(x, y, z)] = w
    xy = Counter(); xz = Counter(); yz = Counter()
    for (x, y, z), v in T.items():
        xy[(x, y)] += v; xz[(x, z)] += v; yz[(y, z)] += v
    assert cond_mi({(x, z, y): v for (x, y, z), v in T.items()}, 2) < 1e-12          # I(X; Z | Y) = 0
    ixy, ixz, iyz = (it.mutual_information(t, 2) for t in (xy, xz, yz))
    assert ixz <= ixy + 1e-12 and ixz <= iyz + 1e-12
    assert close(ixy - ixz, cond_mi(T, 2), 1e-9)
    # a function of Y
    g = [rnd.randint(0, 1) for _ in range(ny)]
    xg = Counter()
    for (x, y), v in xy.items():
        xg[(x, g[y])] += v
    assert it.mutual_information(xg, 2) <= ixy + 1e-12
print(f'  I(C; count) {i_full:.5f}, capped at 3 {i_cap:.5f}, presence {i_w:.5f} bits')

# ---------------------------------------------------------------- 4. information gain; merging clusters
print('== 4. Information gain; merging clusters')
CH = {('cold', 1): 4, ('warm', 1): 3, ('warm', 0): 16}
jc = it.joint_entropies(CH, 2)
chk(jc['HY'], '0.8865'); chk(it.entropy([3, 16], 2), '0.6292'); chk(jc['HY_X'], '0.5198'); chk(jc['I'], '0.3667')
assert close(jc['HY_X'], 19 / 23 * it.entropy([3, 16], 2), 1e-12)
merged = {}
for a, b in ((1, 2), (1, 3), (2, 3)):
    M = Counter()
    for (k, j), v in DOCS.items():
        M[(a if k == b else k, j)] += v
    merged[(a, b)] = it.joint_entropies(M, E)
    merged[(a, b)]['rows'] = sorted(tuple(M.get((k, j), 0) for j in 'xod') for k in {key[0] for key in M})
assert merged[(1, 2)]['rows'] == [(2, 0, 3), (6, 5, 1)] and merged[(1, 3)]['rows'] == [(1, 4, 1), (7, 1, 3)]
assert merged[(2, 3)]['rows'] == [(3, 4, 4), (5, 1, 0)]
for key, i_s, h_s, nmi_s in (((1, 2), '0.2089', '0.6058', '0.251'), ((1, 3), '0.1925', '0.6492', '0.226'),
                             ((2, 3), '0.1907', '0.6492', '0.224')):
    m = merged[key]
    chk(m['I'], i_s); chk(m['HX'], h_s); chk(m['I'] / ((m['HX'] + m['HY']) / 2), nmi_s)
    assert m['I'] <= Jd['I'] and close(m['HY'], Jd['HY'], 1e-12)
print('  information gain 0.3667 bits; merges', {k: round(v['I'], 4) for k, v in merged.items()})

# ---------------------------------------------------------------- 5. distance, shuffles, bias
print('== 5. Characters at a distance; shuffled text')
by_d = {d: it.mutual_information(Counter(zip(text[:-d], text[d:])), 2) for d in range(1, 65)}
for d, shown in ((1, '1.2410'), (2, '0.6199'), (3, '0.3521'), (4, '0.2244'), (8, '0.0724'), (16, '0.0114'),
                 (32, '0.0039'), (64, '0.0039')):
    chk(by_d[d], shown)
    print(f'  d = {d}: {by_d[d]:.5f} bits')
sh = []
for seed in range(30):
    L = list(text)
    random.Random(seed).shuffle(L)
    sh.append(it.mutual_information(Counter(zip(L[:-1], L[1:])), 2))


def quantile(xs, f):
    xs = sorted(xs)
    pos = f * (len(xs) - 1)
    lo = int(pos)
    return xs[lo] if lo + 1 == len(xs) else xs[lo] + (pos - lo) * (xs[lo + 1] - xs[lo])


med, q1, q3 = quantile(sh, 0.5), quantile(sh, 0.25), quantile(sh, 0.75)
chk(med, '0.0025'); chk(q1, '0.0025'); chk(q3, '0.0026')
# where the curve meets the floor: the first distance at which the value is below twice the shuffled median,
# and the range of the values from there on
first_low = min(d for d in by_d if by_d[d] < 2 * med)
tail = [by_d[d] for d in range(first_low, 65)]
print(f'  first d below twice the shuffled median: {first_low}; from there on {min(tail):.5f} to {max(tail):.5f} bits; '
      f'lowest value {min(by_d.values()):.5f} at d = {min(by_d, key=by_d.get)}')
assert min(by_d.values()) > max(sh)                 # every distance up to 64 is above every shuffle
(Path(__file__).resolve().parent / 'data' / 'mutual-information.json').write_text(
    json.dumps({'d': list(range(1, 65)), 'mi_bits': [by_d[d] for d in range(1, 65)],
                'shuffled': {'median': med, 'q1': q1, 'q3': q3, 'min': min(sh), 'max': max(sh)}}, indent=1) + '\n',
    encoding='utf-8', newline='\n')
# a case where the count-based value is too LOW: X = Y uniform on 4 values, samples of 2. The true value is
# 2 bits; the value from the sample is the entropy of the two observed values, 0 or 1 bit.
vals2 = []
for a in range(4):
    for b in range(4):
        vals2.append(it.mutual_information(Counter([(a, a), (b, b)]), 2))
assert max(vals2) == 1.0 and close(math.fsum(vals2) / 16, 0.75, 1e-12)
assert close(it.mutual_information({(a, a): 1 for a in range(4)}, 2), 2.0, 1e-12)
# degrees of freedom: (rc - 1) - [(r - 1) + (c - 1)] = (r - 1)(c - 1)
assert all((r * c - 1) - ((r - 1) + (c - 1)) == (r - 1) * (c - 1) for r in range(2, 70) for c in range(2, 70))
dmin = min(by_d, key=by_d.get)
dpeak = max(range(dmin, 65), key=by_d.get)
assert (dmin, dpeak) == (37, 51) and min(d for d in by_d if by_d[d] < 0.01) == 17
hump = [by_d[d] for d in range(45, 53)]
chk(min(hump), '0.0069'); chk(max(hump), '0.0071'); assert max(hump) == by_d[51] and all(by_d[d] > by_d[d - 1] for d in range(38, 45))
assert max(by_d[d] for d in range(53, 65)) < min(hump) and max(by_d[d] for d in range(30, 45)) < min(hump)
chk(by_d[37], '0.0032'); chk(by_d[51], '0.0071'); chk(by_d[17], '0.0097'); chk(by_d[37] - med, '0.0007')
chk(max(sh), '0.0026'); chk(by_d[37] / max(sh), '1.2')
line_lengths = [len(x) for x in text.split('\n') if x]
ll = sorted(line_lengths)
assert len(ll) % 2 == 1 and ll[len(ll) // 2] == 39
assert sorted(k for k, _ in Counter(line_lengths).most_common(5)) == [40, 41, 42, 43, 44]
pred = 64 * 64 / (2 * (n - 1))
chk(pred, '0.0018'); chk(pred / math.log(2), '0.0026'); assert n - 1 == 1115393
chk(1 / (2 * N) / math.log(2), '0.00009'); assert 2 * N == 15538
chk(4 / 34, '0.118'); chk((4 / 34) / Jd['I'], '0.30')
print(f'  shuffled: median {med:.5f}, IQR {q1:.5f} to {q3:.5f} bits; predicted {pred / math.log(2):.5f}')

# ---------------------------------------------------------------- 6. worked problems
print('== 6. Worked problems')
# Problem 1
Hb = lambda t: -t * math.log2(t) - (1 - t) * math.log2(1 - t)  # noqa: E731
BSC = {(0, 0): 0.495, (0, 1): 0.005, (1, 0): 0.005, (1, 1): 0.495}
jb = it.joint_entropies(BSC, 2)
chk(jb['I'], '0.9192'); chk(Hb(0.01), '0.0808'); chk(-0.01 * math.log2(0.01), '0.0664'); chk(-0.99 * math.log2(0.99), '0.0144')
assert close(jb['HY'], 1.0, 1e-12) and close(jb['HY_X'], Hb(0.01), 1e-12) and close(jb['HX_Y'], Hb(0.01), 1e-12)
chk(1000 * Hb(0.01), '81'); chk(1000 * jb['I'], '919')
assert it.mutual_information({(a, b): 0.25 for a in (0, 1) for b in (0, 1)}, 2) == 0
# Problem 3
present = Counter({k: v for k, v in capped.items() if k[0] > 0})
i_present = it.mutual_information(present, 2)
chk(i_present, '0.0995'); chk(243 / N * i_present, '0.0031'); chk(100 * 42 / 55, '76'); chk(100 * 62 / 65, '95')
chk(100 * 243 / N, '3')
T3c = tab(lambda d: (grain[d], cnt[d]['wheat'], cnt[d]['wheat'] > 0))        # (C, N_w, W): I(C; N_w | W)
assert close(cond_mi(T3c, 2), 243 / N * i_present, 1e-12) and close(i_w + cond_mi(T3c, 2), i_full, 1e-12)
# Problem 5
FROM = {(1, 1): 210, (1, 0): 2782, (0, 1): 223, (0, 0): 4554}
WH = {(1, 1): 227, (1, 0): 16, (0, 1): 206, (0, 0): 7320}


def G(T):
    tot = sum(T.values())
    a, b = it.marginal(T, 0), it.marginal(T, 1)
    return 2 * math.fsum(v * math.log(v / (a[k[0]] * b[k[1]] / tot)) for k, v in sorted(T.items()))


def X2(T):
    tot = sum(T.values())
    a, b = it.marginal(T, 0), it.marginal(T, 1)
    return math.fsum((T.get((x, y), 0) - a[x] * b[y] / tot) ** 2 / (a[x] * b[y] / tot) for x in sorted(a) for y in sorted(b))


for T in (WH, FROM):
    assert close(G(T), 2 * N * it.mutual_information(T, E), 1e-8)
chk(it.mutual_information(WH, E), '0.08591'); chk(G(WH), '1,334.9'); chk(it.mutual_information(FROM, 2), '0.00175')
chk(it.mutual_information(FROM, E), '0.001214'); chk(G(FROM), '18.9'); chk(X2(WH), '3,677.9'); chk(X2(FROM), '19.3')
chk(X2(WH) / G(WH), '2.8')
WKg = {(int(a), int(b)): v for (a, b), v in WKtab.items()}
print(f'  G for wheat x corn: {G(WKg):.1f}')
assert G(WH) <= 2 * X2(WH) and G(FROM) <= 2 * X2(FROM)
page.done()
print('all checks passed')
