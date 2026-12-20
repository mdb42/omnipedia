"""Worked examples for /library/spelling-correction.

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

    print('\n== Reference pass (Nov 2026)')
    import itertools
    import random

    # -- the recurrence gives the true edit distance: compare with a breadth-first search over
    #    single edits on short strings (an independent definition of the distance)
    def bfs_distance(a, b, alphabet, limit=6):
        seen, frontier, d = {a}, [a], 0
        while frontier:
            if b in seen:
                return d
            nxt = []
            for s in frontier:
                cands = [s[:i] + s[i + 1:] for i in range(len(s))]
                cands += [s[:i] + c + s[i:] for i in range(len(s) + 1) for c in alphabet]
                cands += [s[:i] + c + s[i + 1:] for i in range(len(s)) for c in alphabet]
                for t in cands:
                    if t not in seen and len(t) <= limit:
                        seen.add(t)
                        nxt.append(t)
            frontier, d = nxt, d + 1
        raise AssertionError

    words = ["".join(w) for k in range(0, 4) for w in itertools.product("ab", repeat=k)]
    for a, b in itertools.product(words, repeat=2):
        assert lev(a, b) == bfs_distance(a, b, "ab"), (a, b)
    rng = random.Random(0)
    for _ in range(300):
        a = "".join(rng.choice("abc") for _ in range(rng.randint(0, 6)))
        b = "".join(rng.choice("abc") for _ in range(rng.randint(0, 6)))
        d = lev(a, b)
        assert d == lev(b, a) and abs(len(a) - len(b)) <= d <= max(len(a), len(b))
        assert sum(1 for o in backtrace(lev_table(a, b), a, b) if o[0] != "keep") == d   # an alignment of that cost

    # -- numbers in the text
    K = lev_table("kitten", "sitting")
    assert K[-1][-1] == 3 and K[5][5] == 2 and (K[4][5], K[5][4], K[4][4]) == (2, 2, 1)
    assert lev("artic", "arctic") == 1 and lev("cat", "cut") == 1
    assert lev("retreival", "retrieval") == 2 and lev_table("retreival", "retrieval", True)[-1][-1] == 1

    # restricted (optimal string alignment) against unrestricted Damerau-Levenshtein on ca / abc
    def damerau(a, b):
        """Unrestricted Damerau-Levenshtein distance (Lowrance and Wagner's algorithm)."""
        INF = len(a) + len(b)
        da = {}
        d = [[INF] * (len(b) + 2) for _ in range(len(a) + 2)]
        for i in range(len(a) + 1):
            d[i + 1][1] = i
        for j in range(len(b) + 1):
            d[1][j + 1] = j
        for i in range(1, len(a) + 1):
            db = 0
            for j in range(1, len(b) + 1):
                k, l = da.get(b[j - 1], 0), db
                cost = 1
                if a[i - 1] == b[j - 1]:
                    cost, db = 0, j
                d[i + 1][j + 1] = min(d[i][j] + cost, d[i + 1][j] + 1, d[i][j + 1] + 1,
                                      d[k][l] + (i - k - 1) + 1 + (j - l - 1))
            da[a[i - 1]] = i
        return d[-1][-1]

    osa = lev_table("ca", "abc", True)
    assert osa == [[0, 1, 2, 3], [1, 1, 2, 2], [2, 1, 2, 3]] and osa[-1][-1] == 3
    assert damerau("ca", "abc") == 2 and lev("ca", "abc") == 3
    # the same by breadth-first search over insertions, deletions, substitutions and adjacent transpositions
    def bfs_damerau(x, y, alphabet, limit=5):
        seen, frontier, d = {x}, [x], 0
        while y not in seen:
            nxt = []
            for w in frontier:
                cands = [w[:i] + w[i + 1:] for i in range(len(w))]
                cands += [w[:i] + c + w[i:] for i in range(len(w) + 1) for c in alphabet]
                cands += [w[:i] + c + w[i + 1:] for i in range(len(w)) for c in alphabet]
                cands += [w[:i] + w[i + 1] + w[i] + w[i + 2:] for i in range(len(w) - 1)]
                for t in cands:
                    if t not in seen and len(t) <= limit:
                        seen.add(t)
                        nxt.append(t)
            frontier, d = nxt, d + 1
        return d

    assert bfs_damerau("ca", "abc", "abc") == 2
    for x, y in itertools.product(words, repeat=2):
        assert bfs_damerau(x, y, "ab") == damerau(x, y), (x, y)
    assert damerau("retreival", "retrieval") == 1
    for a, b in itertools.product(words, repeat=2):
        assert damerau(a, b) <= lev_table(a, b, True)[-1][-1] <= lev(a, b)

    # -- the bord table, set by set
    qg = bigrams("bord")
    assert qg == {"$b", "bo", "or", "rd", "d$"}
    expect = {"board": (4, 7, 0.571, 1), "bored": (4, 7, 0.571, 1), "border": (4, 8, 0.500, 2),
              "lord": (3, 7, 0.429, 1), "boardroom": (3, 12, 0.250, 5), "abroad": (1, 11, 0.091, 3)}
    for t, (inter, union, jac, dist) in expect.items():
        tg = bigrams(t)
        assert (len(qg & tg), len(qg | tg), round(len(qg & tg) / len(qg | tg), 3), lev("bord", t)) == \
               (inter, union, jac, dist), t
    assert bigrams("board") == {"$b", "bo", "oa", "ar", "rd", "d$"}
    assert qg & bigrams("board") == {"$b", "bo", "rd", "d$"} and len(bigrams("board")) == 6
    assert len(qg) + len(bigrams("board")) - len(qg & bigrams("board")) == len(qg | bigrams("board")) == 7
    assert (cf["board"], cf["bored"], cf["lord"], cf["border"]) == (1159, 0, 28, 31)
    eg = bigrams("exprot") & bigrams("export")
    assert eg == {"$e", "ex", "xp", "t$"} and len(bigrams("exprot") | bigrams("export")) == 10
    assert cf["export"] == 1067 and (cf["goverment"], cf["government"]) == (8, 1730)
    odds = cf["government"] / cf["goverment"]
    assert odds == 216.25 and round(odds * 0.001, 2) == 0.22 and round(1 / odds, 4) == 0.0046
    # the survivors of the 0.4 threshold for bord: 33 terms, 21 of them at edit distance 1
    surv = [(len(qg & bigrams(t)) / len(qg | bigrams(t)), t) for t in vocab]
    surv = [(j, t) for j, t in surv if j >= 0.4]
    d1 = sorted((t for _, t in surv if lev("bord", t) == 1), key=lambda t: -cf[t])
    print("bord survivors:", len(surv), "at distance 1:", len(d1), [(t, cf[t]) for t in d1[:8]])
    assert len(surv) == 33 and len(d1) == 21
    assert [(t, cf[t]) for t in d1[:5]] == [("board", 1159), ("bond", 260), ("borg", 140), ("ford", 46), ("lord", 28)]
    in_table = ["borad", "baord", "ord", "brd", "bor"]
    assert set(in_table) <= set(d1) and max(cf[t] for t in in_table) == 17 and len(d1) - 1 - len(in_table) == 15
    assert all(round(len(qg & bigrams(t)) / len(qg | bigrams(t)), 3) == 0.429 for t in ("bond", "borg", "ford", "lord"))
    assert cf["board"] / cf["bond"] > 4

    # -- Soundex, the common American version described in the article
    CODES = {c: d for d, cs in {"1": "bfpv", "2": "cgjkqsxz", "3": "dt", "4": "l", "5": "mn", "6": "r"}.items()
             for c in cs}

    def soundex(name):
        s = name.lower()
        out, prev = s[0].upper(), CODES.get(s[0], "")
        for ch in s[1:]:
            code = CODES.get(ch, "")
            if code and code != prev:
                out += code
            if ch not in "hw":
                prev = code          # a vowel resets; h and w do not separate equal codes
        return (out + "000")[:4]

    table = {"Robert": "R163", "Rupert": "R163", "Muller": "M460", "Mueller": "M460", "Smith": "S530",
             "Smyth": "S530", "Herman": "H655", "Hermann": "H655", "Lee": "L000", "Leigh": "L200",
             "Chebyshev": "C121", "Tchebycheff": "T212"}
    for name, code in table.items():
        assert soundex(name) == code, (name, soundex(name))

    # -- context-sensitive correction counted on Reuters: the query 'fell form'
    big = Counter()
    for _, toks in documents():
        big.update(zip(toks, toks[1:]))

    def variants(w):
        """Dictionary terms within one edit of w, a transposition counting as one edit (w itself included)."""
        return [t for t in vocab if abs(len(t) - len(w)) <= 1 and lev_table(w, t, True)[-1][-1] <= 1]

    VA, VB = variants('fell'), variants('form')
    ranked = sorted(((big[(x, y)], x, y) for x in VA for y in VB), reverse=True)
    print('fell form:', len(VA), len(VB), ranked[:5], 'cf form/from', cf['form'], cf['from'])
    assert (len(VA), len(VB), len(VA) * len(VB)) == (18, 19, 342) and big[('fell', 'form')] == 0
    assert ranked[:4] == [(15, 'fell', 'from'), (8, 'well', 'for'), (6, 'sell', 'for'), (6, 'fall', 'from')]
    assert (cf['form'], cf['from']) == (183, 8217)
    print('phrases that occur at all:', sum(1 for c, _, _ in ranked if c > 0))
    assert sum(1 for c, _, _ in ranked if c > 0) == 9

    print('\n== Worked problems')
    # 1. Exercise 3.8 of Manning, Raghavan and Schütze (2008): paris / alice
    PA = lev_table("paris", "alice")
    for row in PA:
        print("  ", row)
    assert PA == [[0, 1, 2, 3, 4, 5], [1, 1, 2, 3, 4, 5], [2, 1, 2, 3, 4, 5], [3, 2, 2, 3, 4, 5],
                  [4, 3, 3, 2, 3, 4], [5, 4, 4, 3, 3, 4]]
    ops = [(o, x, y) for o, x, y, _, _ in backtrace(PA, "paris", "alice") if o != "keep"]
    assert ops == [("del", "p", ""), ("sub", "r", "l"), ("ins", "", "c"), ("sub", "s", "e")]
    # 2. Exercise 3.7: the distance never exceeds the longer length (checked above on random pairs)
    # 3. Exercise 3.10: Jaccard coefficients of bord with the terms that contain the bigram or
    #    (bigrams without boundary markers, as in the text's figure)
    def plain(w):
        return {w[i:i + 2] for i in range(len(w) - 1)}

    assert plain("bord") == {"bo", "or", "rd"}
    for t, (inter, union) in {"border": (3, 5), "lord": (2, 4), "morbid": (1, 7), "sordid": (2, 6)}.items():
        assert (len(plain("bord") & plain(t)), len(plain("bord") | plain(t))) == (inter, union), t
    assert len(plain("boardroom")) == 8 and len(plain("bord") & plain("boardroom")) == 2
    assert len(plain("bord") | plain("boardroom")) == 9
    assert [round(len(plain("bord") & plain(t)) / len(plain("bord") | plain(t)), 3)
            for t in ("border", "lord", "morbid", "sordid")] == [0.6, 0.5, 0.143, 0.333]
    # 4. Exercise 3.11
    alts = {w: [w] + [f"{w}{i}" for i in range(5)] for w in "catched in the rye".split()}   # six variants each
    assert len(list(itertools.product(*alts.values()))) == 1296
    # 5. Soundex by hand: Tchebycheff and Ashcraft
    assert soundex("Tchebycheff") == "T212" and soundex("Ashcraft") == "A261" and soundex("Pfister") == "P236"
    # Problem 2's bounds for paris / alice: 0 and 5, with the distance 4 between them
    assert abs(len("paris") - len("alice")) == 0 and max(len("paris"), len("alice")) == 5 and lev("paris", "alice") == 4

    # -- further claims of the page (Dec 2026)
    # the kitten table in full, and its backtrace: diagonal to row n, column n, then one step right
    assert K == [[0, 1, 2, 3, 4, 5, 6, 7], [1, 1, 2, 3, 4, 5, 6, 7], [2, 2, 1, 2, 3, 4, 5, 6], [3, 3, 2, 1, 2, 3, 4, 5],
                 [4, 4, 3, 2, 1, 2, 3, 4], [5, 5, 4, 3, 2, 2, 3, 4], [6, 6, 5, 4, 3, 3, 2, 3]]
    kb = backtrace(K, "kitten", "sitting")
    assert [(o, x, y) for o, x, y, _, _ in kb if o != "keep"] == [("sub", "k", "s"), ("sub", "e", "i"), ("ins", "", "g")]
    assert [(i, j) for *_, i, j in kb] == [(1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6), (6, 7)]
    # retreival: two substitutions without transpositions; with them, row i, column e takes D[4][4] + 1 = 1
    R, RT = lev_table("retreival", "retrieval"), lev_table("retreival", "retrieval", True)
    assert [(o, x, y) for o, x, y, _, _ in backtrace(R, "retreival", "retrieval") if o != "keep"] == \
        [("sub", "e", "i"), ("sub", "i", "e")]
    assert ("retreival"[5], "retrieval"[5]) == ("i", "e") and RT[4][4] == 0 and RT[6][6] == 1 and R[6][6] == 2
    # recieve: 4 occurrences; one plain edit away only relieve (12) and recieved (1); receive (227) is two
    # plain edits but one transposition away
    assert cf["recieve"] == 4 and cf["receive"] == 227
    assert lev_table("recieve", "receive", True)[-1][-1] == 1 and lev("recieve", "receive") == 2
    near1 = {t: cf[t] for t in vocab if t != "recieve" and abs(len(t) - 7) <= 1 and lev("recieve", t) == 1}
    assert near1 == {"recieved": 1, "relieve": 12}
    osa1 = {t for t in vocab if t != "recieve" and abs(len(t) - 7) <= 1 and lev_table("recieve", t, True)[-1][-1] == 1}
    assert osa1 == {"receive", "recieved", "relieve"}
    # the Reuters dictionary: 29,187 terms from 10,788 stories; 6,031 terms share a bigram with bord
    assert len(vocab) == 29187 and len(documents()) == 10788
    assert sum(1 for t in vocab if qg & bigrams(t)) == 6031
    top = {t: (round(j, 3), lev("bord", t), cf[t]) for j, t in surv if j >= 0.5}
    assert top == {"borad": (0.571, 1, 1), "board": (0.571, 1, 1159), "baord": (0.571, 1, 1), "ord": (0.5, 1, 1),
                   "brd": (0.5, 1, 1), "bor": (0.5, 1, 17), "border": (0.5, 2, 31), "borden": (0.5, 2, 9),
                   "boasrd": (0.5, 2, 1)}
    # exprot: seven bigrams each, four shared, Jaccard exactly 0.4; one transposition from export
    assert len(bigrams("exprot")) == len(bigrams("export")) == 7 and len(eg) / 10 == 0.4
    assert lev_table("exprot", "export", True)[-1][-1] == 1
    # the noisy channel on goverment, normalized over the terms within two edits
    T = sum(cf.values())
    near = [(d, t) for d, t in ((lev("goverment", t), t) for t in vocab if abs(len(t) - 9) <= 2) if d <= 2]
    for eps, p_gov, p_typed in ((0.01, 0.683, 0.316), (0.001, 0.178, 0.822)):
        post = {t: (eps ** d) * cf[t] / T for d, t in near}
        tot = sum(post.values())
        assert (round(post["government"] / tot, 3), round(post["goverment"] / tot, 3)) == (p_gov, p_typed), eps
        # each other candidate is at most 0.001 (together they hold 0.0018 at eps = 0.01)
        assert all(v / tot <= 0.001 for t, v in post.items() if t not in ("government", "goverment"))
    # fell from: one transposition from fell form
    assert lev_table("form", "from", True)[-1][-1] == 1 and lev("form", "from") == 2
    # Croft, Metzler and Strohman's poiner / pointer under this procedure
    assert soundex("poiner") == "P560" and soundex("pointer") == "P536"
    print("reference-pass checks ok")
