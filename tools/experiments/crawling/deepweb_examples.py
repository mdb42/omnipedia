"""Arithmetic for the form-surfacing example in /wiki/deep-web. Standard library only.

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
