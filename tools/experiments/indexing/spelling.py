"""Worked examples for /wiki/spelling-correction.

Run:  NLTK_DATA_DIR=<dir with corpora/reuters> python spelling.py
1. Levenshtein and restricted Damerau (optimal string alignment) tables with a backtrace.
2. A bigram index over the Reuters-21578 vocabulary: candidates for a typo by Jaccard overlap,
   then edit distance, then collection frequency.
3. A noisy-channel ranking with an explicitly assumed channel model P(q|w) = eps^d.
"""
import sys
from collections import Counter

from reuters_data import documents


def lev_table(a, b, transpose=False):
    D = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        D[i][0] = i
    for j in range(len(b) + 1):
        D[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            D[i][j] = min(D[i - 1][j] + 1, D[i][j - 1] + 1, D[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
            if transpose and i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                D[i][j] = min(D[i][j], D[i - 2][j - 2] + 1)
    return D


def backtrace(D, a, b):
    """One optimal alignment, preferring a diagonal move, then deletion, then insertion."""
    i, j, ops = len(a), len(b), []
    while i > 0 or j > 0:
        if i > 0 and j > 0 and D[i][j] == D[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            ops.append(("keep" if a[i - 1] == b[j - 1] else "sub", a[i - 1], b[j - 1], i, j))
            i, j = i - 1, j - 1
        elif i > 0 and D[i][j] == D[i - 1][j] + 1:
            ops.append(("del", a[i - 1], "", i, j))
            i -= 1
        else:
            ops.append(("ins", "", b[j - 1], i, j))
            j -= 1
    return ops[::-1]


def lev(a, b):
    return lev_table(a, b)[-1][-1]


def show(a, b, transpose=False):
    D = lev_table(a, b, transpose)
    print(f"\n{'OSA' if transpose else 'Levenshtein'} {a} -> {b}: {D[-1][-1]}")
    print("     " + "  ".join(" " + c for c in "-" + b))
    for i, row in enumerate(D):
        print(f"  {('-' + a)[i]}  " + "  ".join(f"{x:2d}" for x in row))
    if not transpose:
        print("  path:", [(o, x, y) for o, x, y, _, _ in backtrace(D, a, b) if o != "keep"],
              "cells:", [(i, j) for *_, i, j in backtrace(D, a, b)])
    return D


def bigrams(w):
    w = "$" + w + "$"
    return {w[i:i + 2] for i in range(len(w) - 1)}


if __name__ == "__main__":
    show("kitten", "sitting")
    show("retreival", "retrieval")
    show("retreival", "retrieval", transpose=True)
    print("ca/abc OSA:", lev_table("ca", "abc", True)[-1][-1], "Levenshtein:", lev("ca", "abc"))
    # The opening example: a query for the Arctic sentences typed without its first c.
    print("artic/arctic Levenshtein:", lev("artic", "arctic"),
          "path:", [(o, x, y) for o, x, y, _, _ in backtrace(lev_table("artic", "arctic"), "artic", "arctic") if o != "keep"])

    cf = Counter(t for _, toks in documents() for t in toks)
    vocab = sorted(cf)
    kindex = {}
    for t in vocab:
        for g in bigrams(t):
            kindex.setdefault(g, []).append(t)
    for q in sys.argv[1:] or ["bord", "goverment", "recieve", "comission", "exprot"]:
        qg = bigrams(q)
        shared = Counter()
        for g in qg:
            for t in kindex.get(g, []):
                shared[t] += 1
        scored = []
        for t, s in shared.items():
            jac = s / len(qg | bigrams(t))
            scored.append((jac, t))
        scored.sort(reverse=True)
        print(f"\n{q}: bigrams {sorted(qg)}; terms sharing at least one: {len(shared)}; "
              f"with Jaccard >= 0.4: {sum(1 for j, _ in scored if j >= 0.4)}")
        for jac, t in scored[:12]:
            print(f"   {t:14s} Jaccard {jac:.3f}  edit {lev(q, t)}  cf {cf[t]}")
        # noisy channel with P(q|w) = eps^d over the candidates within distance 2 (all vocab)
        T = sum(cf.values())
        near = [(lev(q, t), t) for t in vocab if abs(len(t) - len(q)) <= 2]
        near = [(d, t) for d, t in near if d <= 2]
        for eps in (0.01, 0.001):
            sc = sorted(((eps ** d) * cf[t] / T, d, t) for d, t in near)[::-1][:6]
            tot = sum(s for s, _, _ in sorted(((eps ** d) * cf[t] / T, d, t) for d, t in near))
            print(f"   noisy channel eps={eps}: " + "; ".join(
                f"{t} (d={d}, cf={cf[t]}, P(w|q)={s / tot:.3f})" for s, d, t in sc))
