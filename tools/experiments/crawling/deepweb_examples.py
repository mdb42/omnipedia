"""Arithmetic for the page The Deep Web (/library/deep-web). Standard library only.

A hypothetical used-car search form with three menus and a text box:
    make (40 options), body style (8), year (20), and a zip-code text box.
Counts the submissions each query template generates, the time to submit them at a polite
rate of one request every 10 seconds, and the number of templates of each dimension.
The signature counts in the informativeness example are hypothetical, chosen to illustrate
the test of Madhavan et al. (2008, section 4.1) with their threshold of 0.25.

Run:  python deepweb_examples.py
"""
from itertools import combinations
from math import comb, prod

MENUS = {"make": 40, "style": 8, "year": 20}
DELAY = 10  # seconds between requests to the site
TAU = 0.25

if __name__ == "__main__":
    print("== submissions per template (menus only)")
    for d in (1, 2, 3):
        for t in combinations(MENUS, d):
            n = prod(MENUS[i] for i in t)
            print(f"  {'+'.join(t):18s} {n:6d} submissions, {n * DELAY / 3600:6.1f} hours at one per {DELAY} s")
    full = prod(MENUS.values())
    print(f"  all three menus: {full} submissions = {full * DELAY / 86400:.1f} days")
    print("== templates to test: all non-empty subsets of the inputs")
    for k in (3, 4, 5, 6):
        print(f"  {k} inputs: {2 ** k - 1} templates;  dimension <= 3: {sum(comb(k, d) for d in (1, 2, 3))}")
    print(f"== informativeness, threshold {TAU}")
    # 'year' (check question): like 'style', the default make returns no records, so all 20
    # submissions give the same "no results" page and one signature
    for name, g, s in (("make", 40, 37), ("style", 8, 1), ("make+style", 320, 251), ("year", 20, 1)):
        print(f"  {name:12s} |G| = {g:4d}, distinct signatures |S| = {s:4d}, ratio {s / g:.3f} -> "
              f"{'informative' if s / g >= TAU else 'uninformative'}")

    # ------------------------------------------------------------------------------------------
    print('\n== Reference pass (Nov 2026)')
    import math
    import random
    import statistics
    # numbers restated in the article
    assert prod(MENUS.values()) == 6400 and round(6400 * DELAY / 3600, 1) == 17.8 and round(800 * DELAY / 3600, 1) == 2.2
    assert 2 ** 6 - 1 == 63 and sum(comb(6, d) for d in (1, 2, 3)) == 41
    assert [sum(comb(n, d) for d in (1, 2, 3)) for n in (4, 5, 7, 8)] == [14, 25, 63, 92]      # Madhavan et al., Table 3
    assert (37 / 40, 1 / 8, round(251 / 320, 3), 1 / 20) == (0.925, 0.125, 0.784, 0.05)

    # --- capture-recapture (Manning, Raghavan and Schutze, 2008, section 19.5): |E1| / |E2| = y / x
    # Exercise 19.7: x = 0.30 of A's pages are in B, y = 0.50 of B's pages are in A
    print(f"  Exercise 19.7: |A| / |B| = 0.50 / 0.30 = {0.5 / 0.3:.3f}")
    assert round(0.5 / 0.3, 2) == 1.67
    # a seeded check: a web of 1,000,000 pages, E1 indexes 300,000 and E2 180,000, independently at random;
    # 1,000 pages sampled from each index; 30 runs, median and IQR of the estimates
    W, n1, n2, S = 1_000_000, 300_000, 180_000, 1000
    ratios, webs = [], []
    for seed in range(30):
        rng = random.Random(seed)
        E1 = set(rng.sample(range(W), n1)); E2 = set(rng.sample(range(W), n2))
        x = sum(p in E2 for p in rng.sample(sorted(E1), S)) / S      # fraction of E1's sample found in E2
        y = sum(p in E1 for p in rng.sample(sorted(E2), S)) / S
        ratios.append(y / x); webs.append(n1 / y)
    q = lambda v: (statistics.median(v), *[statistics.quantiles(v, n=4, method='inclusive')[i] for i in (0, 2)])
    mr, lr, hr = q(ratios); mw, lw, hw = q(webs)
    print(f"  true |E1|/|E2| = {n1 / n2:.3f}; estimate y/x: median {mr:.3f} [{lr:.3f}, {hr:.3f}]")
    print(f"  true web size {W}; estimate |E1|/y: median {mw:,.0f} [{lw:,.0f}, {hw:,.0f}]")
    print(f"  expected x = |E2|/W = {n2 / W:.2f}, y = |E1|/W = {n1 / W:.2f}")
    assert abs(mr - n1 / n2) < 0.08 and abs(mw - W) < 0.05 * W

    # --- the informativeness test and ISIT run on a synthetic form (seeded), not on invented counts.
    # 3,000 cars; make is skewed (a few makes are common); the form's default make matches no record,
    # the defaults of style and year mean "any". A result page lists up to 10 records; its signature is that list.
    rng = random.Random(7)
    makes, styles, years = range(40), range(8), range(20)
    weights = [1 / (i + 1) for i in makes]
    cars = [(rng.choices(makes, weights)[0], rng.choice(styles), rng.choice(years)) for _ in range(3000)]

    def page(make=None, style=None, year=None):
        if make is None:
            return ()                                   # default make: the "no results" page
        hit = [i for i, c in enumerate(cars) if c[0] == make and (style is None or c[1] == style) and (year is None or c[2] == year)]
        return tuple(hit[:10])

    DOM = {"make": makes, "style": styles, "year": years}
    def distinctness(template):
        subs = [dict(zip(template, vals)) for vals in __import__("itertools").product(*(DOM[i] for i in template))]
        sigs = {page(**s) for s in subs}
        return len(subs), len(sigs)

    tested, informative = [], []
    cands = [("make",), ("style",), ("year",)]
    while cands:
        nxt = set()
        for t in cands:
            g, s = distinctness(t)
            ok = s / g >= TAU and g <= 10_000
            tested.append(t)
            print(f"  {'+'.join(t):16s} |G| = {g:5d}, |S| = {s:5d}, ratio {s / g:.3f} -> {'informative' if ok else 'uninformative'}")
            if ok:
                informative.append(t)
                for extra in DOM:
                    if extra not in t and len(t) < 3:
                        nxt.add(tuple(sorted(t + (extra,), key=list(DOM).index)))
        cands = sorted(nxt, key=lambda t: [list(DOM).index(i) for i in t])
    print(f"  ISIT tested {len(tested)} of 7 templates and found {len(informative)} informative: {['+'.join(t) for t in informative]}")
    RES = {t: distinctness(t) for t in tested}
    print("  ", RES)

    # --- sitemap arithmetic
    files = math.ceil(2_300_000 / 50_000)
    print(f"  2.3 million URLs need {files} sitemap files; one index can list {50_000 * 50_000:,} URLs")
    assert files == 46 and 50_000 * 50_000 == 2_500_000_000
    assert RES == {("make",): (40, 40), ("style",): (8, 1), ("year",): (20, 1), ("make", "style"): (320, 310),
                   ("make", "year"): (800, 652), ("make", "style", "year"): (6400, 1781)}
    assert len(tested) == 6 and len(informative) == 4 and ("style", "year") not in tested
    assert [round(s / g, 3) for g, s in RES.values()] == [1.0, 0.125, 0.05, 0.969, 0.815, 0.278]
    urls = 40 + 310 + 652 + 1781
    print(f"  distinct result pages of the informative templates: {urls}; submissions made: {sum(g for g, _ in RES.values())}")
    assert urls == 2783 and sum(g for g, _ in RES.values()) == 7588
    assert (round(mr, 3), round(lr, 3), round(hr, 3)) == (1.665, 1.541, 1.744)
    assert (round(mw), round(lw), round(hw)) == (1003356, 963872, 1055411)

    # ------------------------------------------------------------------------------------------
    print('\n== Worked problems and source arithmetic (revision of 21 Dec 2026)')
    # Problem 1 (adapted from Exercise 19.7, new numbers): 40% of A's sample in B, 60% of B's in A; |B| = 60 million
    xa, yb, B = 0.40, 0.60, 60
    ratio = yb / xa; A = ratio * B; shared = yb * B; web = A * B / shared
    print(f"  Problem 1: |A|/|B| = {ratio:.2f}; |A| = {A:.0f} M; shared {shared:.0f} M; W = {web:.0f} M; |B|/W = {B / web:.2f}")
    assert round(ratio, 10) == 1.5 and round(A, 10) == 90 and round(shared, 10) == 36 == round(xa * A, 10)
    assert round(web, 10) == 150 and round(B / web, 10) == 0.40
    # Problem 2: templates of an 8-input form; Problem 3: at least 6,400 - 3,000 empty combinations
    assert 2 ** 8 - 1 == 255 and comb(8, 1) + comb(8, 2) + comb(8, 3) == 92
    assert 40 * 8 * 20 - 3000 == 3400
    print(f"  Problem 2: 8 inputs, {2 ** 8 - 1} templates; Problem 3: at least {6400 - 3000} empty combinations")
    # Bergman (2001), Table 5: overlap estimates N = na * nb / n0 for the three directory pairs
    t5 = {("Lycos", "Internets"): (5081, 3449, 256), ("Lycos", "Infomine"): (5081, 2969, 156),
          ("Internets", "Infomine"): (3449, 2969, 234)}
    est = {k: round(a * b / n0) for k, (a, b, n0) in t5.items()}
    print("  Bergman Table 5 overlap estimates:", est)
    assert est == {("Lycos", "Internets"): 68455, ("Lycos", "Infomine"): 96702, ("Internets", "Infomine"): 43761}
    assert 50 / (25 / 50) == 100                      # Bergman's illustration
    assert abs((2 / 4) / (2 / 12) - 3) < 1e-12        # Bharat and Broder's sets of 4 and 12 sharing 2
    # note 44: the totals correspond to 100,000 sites; 5.43 million records of 13.7 KB (1000 KB = 1 MB) per site
    records = 5.43e6 * 100_000; gb_per_site = 5.43e6 * 13.7 / 1e6; tb = gb_per_site * 100_000 / 1000
    print(f"  Bergman: {records / 1e9:.0f} billion records; {gb_per_site:.1f} GB per site; {74.4 * 100_000 / 1000:,.0f} TB at 74.4 GB over 100,000 sites (unrounded {tb:,.0f})")
    assert round(records) == 543 * 10 ** 9 and round(gb_per_site, 1) == 74.4 and round(74.4 * 100_000 / 1000) == 7440
    # Chang, He and Zhang's 307,000 sites against Bergman's judged 200,000
    assert round(307_000 / 200_000, 1) == 1.5
