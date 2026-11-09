"""Mutual information and chi-square worked cell by cell for two terms of the Reuters category grain.

The counts are the training-set contingency tables printed by reuters_more.py (section 4).
Prints every intermediate value shown in the feature selection article.  Run: python fs_worked.py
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
