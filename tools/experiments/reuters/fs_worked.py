"""Mutual information and chi-square worked cell by cell for two terms of the Reuters category grain.

The grain counts are the training-set contingency tables printed by reuters_more.py (section 4); the worked
problems add the textbook's export/poultry example and four terms of the Reuters category coffee, which are recounted
from the corpus. Prints and asserts every number the feature selection page takes from it.
Run: python fs_worked.py   (set NLTK_DATA_DIR if the Reuters data is elsewhere)
"""
import math

N = 7769
TABLES = {"wheat": (227, 16, 206, 7320), "lt": (2, 4316, 431, 3020)}   # N11, N10, N01, N00

for term, (N11, N10, N01, N00) in TABLES.items():
    assert N11 + N10 + N01 + N00 == N
    N1_, N0_, N_1, N_0 = N11 + N10, N01 + N00, N11 + N01, N10 + N00
    print(f"\n{term}: N11 {N11} N10 {N10} N01 {N01} N00 {N00}; term in {N1_}, absent {N0_}; class {N_1}, not {N_0}")
    mi = 0.0
    for name, n, r, c in (("11", N11, N1_, N_1), ("10", N10, N1_, N_0), ("01", N01, N0_, N_1), ("00", N00, N0_, N_0)):
        ratio = N * n / (r * c)
        contrib = n / N * math.log2(ratio)
        mi += contrib
        print(f"  MI cell {name}: P = {n}/{N} = {n/N:.4f}; N*n/(row*col) = {ratio:.4f}; log2 = {math.log2(ratio):+.4f};"
              f" contribution {contrib:+.5f}")
    print(f"  MI = {mi:.5f} bits")
    x2 = 0.0
    for name, n, r, c in (("11", N11, N1_, N_1), ("10", N10, N1_, N_0), ("01", N01, N0_, N_1), ("00", N00, N0_, N_0)):
        E = r * c / N
        part = (n - E) ** 2 / E
        x2 += part
        print(f"  chi2 cell {name}: observed {n}, expected {r}*{c}/{N} = {E:.2f}; (O-E)^2/E = {part:.1f}")
    direct = N * (N11 * N00 - N10 * N01) ** 2 / (N_1 * N1_ * N_0 * N0_)
    print(f"  chi2 = {x2:.1f} (direct formula {direct:.1f})")

print('\n== Reference pass (Nov 2026)')
import itertools
import random


def close(x, y, tol):
    return abs(x - y) < tol


def H(p):
    """Entropy in bits of a two-valued variable with probabilities p and 1 - p."""
    return 0.0 if p in (0, 1) else -p * math.log2(p) - (1 - p) * math.log2(1 - p)


def cells(N11, N10, N01, N00):
    """Per cell, in the order 11, 10, 01, 00: (P, ratio, log2 ratio, MI contribution, expected, chi2 part)."""
    n = N11 + N10 + N01 + N00
    out = []
    for c, r, k in ((N11, N11 + N10, N11 + N01), (N10, N11 + N10, N10 + N00),
                    (N01, N01 + N00, N11 + N01), (N00, N01 + N00, N10 + N00)):
        E = r * k / n
        ratio = n * c / (r * k) if c else None
        out.append((c / n, ratio, math.log2(ratio) if c else None, c / n * math.log2(ratio) if c else 0.0, E, (c - E) ** 2 / E))
    return n, out


def mi(*t):
    return sum(x[3] for x in cells(*t)[1])


def chi2(*t):
    return sum(x[5] for x in cells(*t)[1])


def chi2_direct(N11, N10, N01, N00):
    n = N11 + N10 + N01 + N00
    return n * (N11 * N00 - N10 * N01) ** 2 / ((N11 + N01) * (N11 + N10) * (N10 + N00) * (N01 + N00))


WHEAT, LT, FROM = (227, 16, 206, 7320), (2, 4316, 431, 3020), (210, 2782, 223, 4554)
EXPORT = (49, 27652, 141, 774106)

# General claims checked on 20,000 seeded random tables: MI >= 0, MI <= H(C) and <= H(U), the four
# differences O - E have the same magnitude |D|/N with alternating signs, the two chi-square forms agree,
# and information gain equals mutual information.
rnd = random.Random(790)
for _ in range(20000):
    t = tuple(rnd.randint(0, 60) for _ in range(4))
    N11, N10, N01, N00 = t
    n = sum(t)
    if 0 in (N11 + N10, N01 + N00, N11 + N01, N10 + N00):
        continue
    m = mi(*t)
    assert m >= -1e-12 and m <= H((N11 + N01) / n) + 1e-12 and m <= H((N11 + N10) / n) + 1e-12
    D = N11 * N00 - N10 * N01
    c = cells(*t)[1]
    diffs = [obs - x[4] for obs, x in zip(t, c)]
    assert all(close(d, s * D / n, 1e-9) for d, s in zip(diffs, (1, -1, -1, 1)))
    assert close(chi2(*t), chi2_direct(*t), 1e-7 * max(1, chi2(*t)))
    ig = H((N11 + N01) / n) - ((N11 + N10) / n * H(N11 / (N11 + N10)) + (N01 + N00) / n * H(N01 / (N01 + N00)))
    assert close(ig, m, 1e-12)
    if D == 0:
        assert close(m, 0, 1e-12) and chi2(*t) == 0
print("20,000 random tables: 0 <= MI <= min(H(U), H(C)); |O - E| = |D|/N in every cell; chi-square forms agree; IG = MI")

# entropy bounds on the page
Hg = H(433 / 7769)
print(f"H(C) for grain {Hg:.5f} bits; wheat MI / H(C) = {mi(*WHEAT) / Hg:.3f}")
assert close(Hg, 0.310, 5e-4) and close(mi(*WHEAT), 0.12395, 5e-6) and close(mi(*WHEAT) / Hg, 0.40, 5e-3)
Hp = H(190 / 801948)
print(f"H(C) for poultry {Hp:.5f} bits; export MI / H(C) = {mi(*EXPORT) / Hp:.4f}; export MI / wheat MI = {mi(*EXPORT) / mi(*WHEAT):.5f}")
assert close(Hp, 0.00320, 5e-6) and close(mi(*EXPORT) / Hp, 0.035, 5e-4) and close(mi(*EXPORT) / mi(*WHEAT), 0.001, 2e-4)

# the textbook's export/poultry example cell by cell
n, c = cells(*EXPORT)
assert n == 801948 and (49 + 27652, 141 + 774106, 49 + 141, 27652 + 774106) == (27701, 774247, 190, 801758)
for name, x in zip(("11", "10", "01", "00"), c):
    print(f"  export cell {name}: P {x[0]:.7f} ratio {x[1]:.4f} log2 {x[2]:+.4f} contribution {x[3]:+.8f}; expected {x[4]:.1f}, chi2 part {x[5]:.2f}")
want = [(0.0000611, 7.4661, 2.9004, 0.00017722, 6.6, 274.40), (0.0344810, 0.9985, -0.0022, -0.00007629, 27694.4, 0.07),
        (0.0001758, 0.7687, -0.3796, -0.00006674, 183.4, 9.82), (0.9652820, 1.0001, 0.0001, 0.00007635, 774063.6, 0.00)]
for x, wv in zip(c, want):
    assert all(close(a, b, tol) for a, b, tol in zip(x, wv, (5e-8, 5e-5, 5e-5, 5e-9, 0.05, 0.005))), (x, wv)
D = 49 * 774106 - 27652 * 141
print(f"  export MI {mi(*EXPORT):.8f} bits, chi2 {chi2(*EXPORT):.2f} (direct {chi2_direct(*EXPORT):.2f}), D/N {D / n:.2f}")
assert close(mi(*EXPORT), 0.00011054, 5e-9) and close(chi2(*EXPORT), 284.3, 0.05) and close(D / n, 42.44, 0.005)
assert close(49 - c[0][4], 42.44, 0.005) and chi2(*EXPORT) > 10.83

# wheat: the common difference, and the maxima of Problem 2
D = 227 * 7320 - 16 * 206
assert D == 1658344 and close(D / N, 213.46, 0.005) and close(chi2_direct(*WHEAT), 3677.9, 0.05)
assert close(227 - 243 * 433 / N, 213.46, 0.005) and close(243 * 7336 / N - 16, 213.46, 0.005)
perfect = (433, 0, 0, 7336)
assert close(mi(*perfect), Hg, 1e-12) and close(chi2_direct(*perfect), N, 1e-9)
assert close(chi2_direct(0, 7336, 433, 0), N, 1e-9) and close(mi(0, 7336, 433, 0), Hg, 1e-12)
assert close(chi2_direct(*WHEAT) / N, 0.47, 5e-3)
print(f"perfect predictor of grain: MI {mi(*perfect):.3f} bits, chi2 {chi2_direct(*perfect):.0f}; wheat reaches {mi(*WHEAT) / Hg:.2f} and {chi2_direct(*WHEAT) / N:.2f} of them")

# Problem 1, adapted from Manning, Raghavan and Schuetze (2008), Exercise 13.5, with new data: four stems and the
# Reuters-21578 category coffee in the training stories.  The page also notes that the exercise's own table has a row
# (producers) summing to 99,795 rather than 100,000; columns there are N00, N01, N10, N11.
TEXTBOOK_COFFEE = {"brazil": (98012, 102, 1835, 51), "council": (96322, 133, 3525, 20),
                   "producers": (98524, 119, 1118, 34), "roasted": (99824, 143, 23, 10)}
assert [sum(v) for v in TEXTBOOK_COFFEE.values()] == [100000, 100000, 99795, 100000]

# Reuters-21578 coffee counts, (N11, N10, N01, N00), and collection frequency (tokens in coffee stories).
COFFEE = {"brazil": (46, 122, 65, 7536), "council": (22, 146, 89, 7512),
          "produc": (61, 523, 50, 7135), "dauster": (15, 0, 96, 7658)}
CF = {"brazil": 158, "council": 32, "produc": 216, "dauster": 41}
# Recount from the corpus (same text processing as reuters_nb.py), so the hardcoded tables cannot drift.
from reuters_nb import labels, tokens, train_ids  # noqa: E402
assert len(train_ids) == N
in_coffee = [f for f in train_ids if "coffee" in labels[f]]
assert len(in_coffee) == 111
for term, t in COFFEE.items():
    n11 = sum(term in tokens[f] for f in in_coffee)
    n1_ = sum(term in tokens[f] for f in train_ids)
    assert (n11, n1_ - n11, 111 - n11, N - n1_ - 111 + n11) == t, (term, t)
    assert sum(tokens[f].count(term) for f in in_coffee) == CF[term], term
    assert sum(t) == N and t[0] + t[2] == 111
fmt = lambda x, d: f"{x:.{d}f}"
want = {"brazil": ("2.40", "821.2", "0.02023"), "council": ("2.40", "165.9", "0.00599"),
        "produc": ("8.34", "364.5", "0.01635"), "dauster": ("0.21", "1036.9", "0.01203")}
score = {}
for term, t in COFFEE.items():
    e11, x2, m = cells(*t)[1][0][4], chi2_direct(*t), mi(*t)
    score[term] = (x2, m, t[0], CF[term])
    print(f"  coffee {term:8s} N11 {t[0]} N10 {t[1]} N01 {t[2]} N00 {t[3]}  E11 {e11:.4f} chi2 {x2:.3f} MI {m:.7f} cf {CF[term]}")
    assert (fmt(e11, 2), fmt(x2, 1), fmt(m, 5)) == want[term], (term, e11, x2, m)
    assert close(chi2(*t), x2, 1e-9 * x2)
D = 46 * 7536 - 122 * 65
assert D == 338726 and (111, 168, 7658, 7601) == (46 + 65, 46 + 122, 122 + 7536, 65 + 7536)
assert fmt(N * D ** 2 / (111 * 168 * 7658 * 7601), 1) == "821.2"
top2 = lambda i: sorted(sorted(COFFEE, key=lambda k: -score[k][i])[:2])
assert top2(0) == ["brazil", "dauster"] and top2(1) == ["brazil", "produc"]
assert top2(2) == ["brazil", "produc"] and top2(3) == ["brazil", "produc"]
assert COFFEE["dauster"][2] == 96   # coffee stories without dauster
print(f"  coffee: D(brazil) {D}; top two by chi2 {top2(0)}, MI {top2(1)}, N11 {top2(2)}, cf {top2(3)}")

# Problem 3 (Exercise 13.13): information gain for wheat
h1, h0 = H(227 / 243), H(206 / 7526)
wavg = (243 * h1 + 7526 * h0) / N
print(f"IG wheat: H(C) {Hg:.5f}, H with wheat {h1:.5f}, without {h0:.5f}, weighted {wavg:.5f}, IG {Hg - wavg:.5f}")
assert close(Hg, 0.31027, 5e-6) and close(h1, 0.35022, 5e-6) and close(h0, 0.18104, 5e-6) and close(wavg, 0.18633, 5e-6)
assert close(Hg - wavg, 0.12395, 5e-6) and close(round(Hg, 5) - round(wavg, 5), 0.12394, 1e-9)

# Problem 4 (Exercise 13.16): the sign of D
assert 227 * 7320 - 16 * 206 == 1658344 and 2 * 3020 - 4316 * 431 == -1854156
for t in (WHEAT, LT, FROM):
    N11, N10, N01, N00 = t
    assert (N11 / (N11 + N01) > N10 / (N10 + N00)) == (N11 * N00 > N10 * N01) == (N11 > (N11 + N10) * (N11 + N01) / N)

# Problem 5: from
n, c = cells(*FROM)
assert n == N and (210 + 2782, 223 + 4554, 433 - 210, 7336 - 2782) == (2992, 4777, 223, 4554)
for name, x in zip(("11", "10", "01", "00"), c):
    print(f"  from cell {name}: ratio {x[1]:.4f} log2 {x[2]:+.4f} contribution {x[3]:+.5f}; expected {x[4]:.1f}, chi2 part {x[5]:.2f}")
want = [(1.2593, 0.3326, 0.00899, 166.8, 11.21), (0.9847, -0.0223, -0.00797, 2825.2, 0.66),
        (0.8376, -0.2557, -0.00734, 266.2, 7.02), (1.0096, 0.0138, 0.00807, 4510.8, 0.41)]
for x, wv in zip(c, want):
    assert all(close(a, b, tol) for a, b, tol in zip(x[1:], wv, (5e-5, 5e-5, 5e-6, 0.05, 0.005))), (x, wv)
assert close(mi(*FROM), 0.00175, 5e-6) and close(chi2(*FROM), 19.3, 0.05) and chi2(*FROM) > 10.83
assert close((210 * 4554 - 2782 * 223) / N, 43.24, 0.005) and mi(*FROM) / Hg < 0.01
# 10.83 is the 0.001 critical value of chi-square with one degree of freedom: P(X2 > x) = erfc(sqrt(x / 2))
assert close(math.erfc(math.sqrt(10.83 / 2)), 0.001, 5e-6)
print("reference pass: all checks passed")
