"""The toy crawl traced on the library page what-a-web-crawler-does (and reused by crawler-architecture).
Standard library only (mpmath, if installed, cross-checks the zeta values).

A six-page web on two hosts, plus a calendar on cal.org whose every month links to the next,
so it has no last page (a spider trap). The crawl is breadth-first (FIFO frontier) from one seed,
with a limit of MAX_PER_HOST URLs admitted to the frontier per host.

Run:  python crawl_trace.py
"""
from collections import deque

LINKS = {
    "uni.edu/":          ["uni.edu/courses", "uni.edu/news", "lib.org/"],
    "uni.edu/courses":   ["uni.edu/", "uni.edu/seminar"],
    "uni.edu/news":      ["uni.edu/courses", "cal.org/?m=1"],
    "lib.org/":          ["lib.org/catalog", "uni.edu/"],
    "uni.edu/seminar":   ["lib.org/catalog"],
    "lib.org/catalog":   [],
}
MAX_PER_HOST = 4


def links(url):
    if url.startswith("cal.org/?m="):
        m = int(url.split("=")[1])
        return [f"cal.org/?m={m + 1}", "uni.edu/news"]   # "next month", and a link back
    return LINKS[url]


def host(url):
    return url.split("/")[0]


def crawl(seed="uni.edu/", max_per_host=MAX_PER_HOST, max_fetches=50):
    frontier = deque([(seed, 0)])
    seen = {seed}
    per_host = {host(seed): 1}
    rows = []
    while frontier and len(rows) < max_fetches:
        url, depth = frontier.popleft()
        found = links(url)
        added, refused = [], []
        for v in found:
            if v in seen:
                continue
            if per_host.get(host(v), 0) >= max_per_host:
                refused.append(v)
                continue
            seen.add(v)
            per_host[host(v)] = per_host.get(host(v), 0) + 1
            frontier.append((v, depth + 1))
            added.append(v)
        rows.append(dict(url=url, depth=depth, found=len(found), added=added, refused=refused,
                         frontier=[u for u, _ in frontier]))
    return rows


if __name__ == "__main__":
    for lim in (MAX_PER_HOST, 3, 10 ** 9):
        rows = crawl(max_per_host=lim, max_fetches=12 if lim > 100 else 50)
        print(f"== per-host limit {lim if lim < 100 else 'none'}: {len(rows)} fetches")
        for i, r in enumerate(rows, 1):
            print(f"  {i:2d} d{r['depth']} {r['url']:16s} found {r['found']}  added {r['added']}  refused {r['refused']}")
            print(f"      frontier: {r['frontier']}")

    # ------------------------------------------------------------------------------------------
    print('\n== Reference pass (Nov 2026)')
    # Checks restated as examples: the three limits.
    r4, r3 = crawl(max_per_host=4), crawl(max_per_host=3)
    assert len(r4) == 10 and [r['url'] for r in r4][:7] == [
        "uni.edu/", "uni.edu/courses", "uni.edu/news", "lib.org/", "uni.edu/seminar", "cal.org/?m=1", "lib.org/catalog"]
    assert r4[-1]['refused'] == ["cal.org/?m=5"]
    assert len(r3) == 8 and "uni.edu/seminar" not in {r['url'] for r in r3} and r3[-1]['url'] == "cal.org/?m=3"
    rinf = crawl(max_per_host=10 ** 9, max_fetches=12)
    assert rinf[-1]['depth'] == 7 and rinf[-1]['url'].startswith("cal.org")

    # --- Worked problem: the same crawl seeded at the library's home page (limit 4)
    rl = crawl(seed="lib.org/", max_per_host=4)
    print("seed lib.org/, limit 4:", len(rl), "fetches")
    for i, r in enumerate(rl, 1):
        print(f"  {i:2d} d{r['depth']} {r['url']:16s} added {r['added']} refused {r['refused']}")
    order_l = [r['url'] for r in rl]
    assert order_l == ["lib.org/", "lib.org/catalog", "uni.edu/", "uni.edu/courses", "uni.edu/news",
                       "uni.edu/seminar", "cal.org/?m=1", "cal.org/?m=2", "cal.org/?m=3", "cal.org/?m=4"]
    assert [r['depth'] for r in rl] == [0, 1, 1, 2, 2, 3, 3, 4, 5, 6]

    # --- The shape of the toy web: strongly connected core, IN, OUT (calendar cut at month M)
    def graph(M):
        g = {u: list(v) for u, v in LINKS.items()}
        for m in range(1, M + 1):
            g[f"cal.org/?m={m}"] = ([f"cal.org/?m={m + 1}"] if m < M else []) + ["uni.edu/news"]
        return g

    def reach(g, s):
        seen, stack = {s}, [s]
        while stack:
            for v in g[stack.pop()]:
                if v not in seen:
                    seen.add(v); stack.append(v)
        return seen

    for M in (4, 12):
        g = graph(M)
        R = {u: reach(g, u) for u in g}
        core = {u for u in g if "uni.edu/" in R[u] and u in R["uni.edu/"]}
        out = R["uni.edu/"] - core
        inn = {u for u in g if "uni.edu/" in R[u]} - core
        print(f"calendar cut at m={M}: {len(g)} pages; core {len(core)}, OUT {sorted(out)}, IN {sorted(inn)}")
        assert out == {"uni.edu/seminar", "lib.org/catalog"} and inn == set()
        assert len(core) == 4 + M          # home, courses, news, library home and every calendar page
        pairs = sum(len(R[u]) - 1 for u in g)          # ordered pairs (u, v), u != v, with a path u -> v
        print(f"  ordered pairs with a path: {pairs} of {len(g) * (len(g) - 1)} = {pairs / (len(g) * (len(g) - 1)):.3f}")
    g = graph(4)
    R = {u: reach(g, u) for u in g}
    pairs = sum(len(R[u]) - 1 for u in g)
    assert (len(g), pairs) == (10, 8 * 9 + 1) and round(pairs / 90, 3) == 0.811
    assert R["uni.edu/seminar"] == {"uni.edu/seminar", "lib.org/catalog"} and R["lib.org/catalog"] == {"lib.org/catalog"}

    # --- After Exercises 19.1, 19.2 of Manning, Raghavan and Schuetze (2008): in-degree i (i >= 1) with frequency proportional to i^-2.1
    def zeta(s, n=100_000):
        # direct sum to n-1, then the Euler-Maclaurin tail
        return sum(i ** -s for i in range(1, n)) + n ** (1 - s) / (s - 1) + n ** -s / 2 + s * n ** (-s - 1) / 12
    z21, z11 = zeta(2.1), zeta(1.1)
    print(f"zeta(2.1) = {z21:.4f}, zeta(1.1) = {z11:.4f}; P(in-degree 1) = {1 / z21:.4f}; mean in-degree = {z11 / z21:.3f}")
    assert abs(z21 - 1.5602) < 1e-4 and abs(z11 - 10.5844) < 1e-4
    assert round(1 / z21, 3) == 0.641 and round(z11 / z21, 2) == 6.78
    assert round(2 ** -2.1 / z21, 3) == 0.150
    # Exercise 19.3: with a largest in-degree M the share of in-degree 1 is 1 / H_M(2.1), falling toward 1/zeta(2.1)
    shares = [1 / sum(i ** -2.1 for i in range(1, M + 1)) for M in (1, 2, 10, 100, 10_000)]
    print("share of in-degree 1 for largest in-degree 1, 2, 10, 100, 10000:", [round(x, 4) for x in shares])
    assert all(a > b for a, b in zip(shares, shares[1:])) and shares[-1] > 1 / z21
    assert [round(x, 3) for x in shares] == [1.0, 0.811, 0.670, 0.643, 0.641]

    # --- Crawl ordering (section "Ordering by links seen so far" of the page crawler-architecture)
    def ordered_crawl(seed="uni.edu/", max_per_host=4, focus=None):
        """Frontier ordered by backlink count: fetch next the URL that the pages fetched so far link to most
        often (ties: the URL discovered first). focus(url) -> bool marks relevant pages; when given, the
        links of a page judged irrelevant are not followed (the hard-focus rule), and no host limit is used."""
        frontier, seen, back, per_host = [seed], {seed}, {seed: 0}, {host(seed): 1}
        order = []
        while frontier and len(order) < 50:
            url = max(frontier, key=lambda u: (back[u], -frontier.index(u)))
            frontier.remove(url)
            order.append(url)
            if focus is not None and not focus(url):
                continue
            for v in links(url):
                back[v] = back.get(v, 0) + 1
                if v in seen:
                    continue
                if focus is None and per_host.get(host(v), 0) >= max_per_host:
                    continue
                seen.add(v); per_host[host(v)] = per_host.get(host(v), 0) + 1
                frontier.append(v)
        return order

    bfs = [r['url'] for r in r4]
    bl = ordered_crawl()
    print("breadth-first order:   ", bfs)
    print("backlink-count order:  ", bl)
    real = [u for u in LINKS]
    pos = lambda order, u: order.index(u) + 1
    for u in real:
        print(f"  {u:16s} breadth-first step {pos(bfs, u)}, backlink order step {pos(bl, u)}")
    assert bl == ["uni.edu/", "uni.edu/courses", "uni.edu/news", "lib.org/", "uni.edu/seminar", "lib.org/catalog",
                  "cal.org/?m=1", "cal.org/?m=2", "cal.org/?m=3", "cal.org/?m=4"]
    assert pos(bfs, "lib.org/catalog") == 7 and pos(bl, "lib.org/catalog") == 6
    assert max(pos(bl, u) for u in real) == 6 and max(pos(bfs, u) for u in real) == 7
    # hard focus: pages on cal.org are judged irrelevant, so their links are not followed; no host limit
    foc = ordered_crawl(focus=lambda u: host(u) != "cal.org")
    print("focused (calendar pages irrelevant, no host limit):", foc)
    assert len(foc) == 7 and foc[-1] == "cal.org/?m=1" and set(real) <= set(foc)

    # share of pages and of in-links held by pages with more than 100 (or 1,000) in-links under the same law
    for cut in (100, 1000):
        pages_above = 1 - sum(i ** -2.1 for i in range(1, cut + 1)) / z21
        links_above = 1 - sum(i ** -1.1 for i in range(1, cut + 1)) / z11
        print(f"in-degree above {cut}: {100 * pages_above:.2f}% of pages, {100 * links_above:.0f}% of in-links")
    assert round(100 * (1 - sum(i ** -2.1 for i in range(1, 101)) / z21), 1) == 0.4
    assert round(100 * (1 - sum(i ** -1.1 for i in range(1, 101)) / z11)) == 60
    assert round(100 * (1 - sum(i ** -1.1 for i in range(1, 1001)) / z11)) == 47

    # ------------------------------------------------------------------------------------------
    # Checks added for the page what-a-web-crawler-does (21 December 2026). Each page number is the
    # unrounded value rounded as the page prints it.
    # In-degree section: P(2) = 0.641 / 2^2.1 = 0.641 / 4.287 = 0.150
    assert round(2 ** 2.1, 3) == 4.287
    # The toy crawl: the six real pages within the first seven steps (seed uni.edu/), within six (seed lib.org/);
    # without a limit, still in the calendar after 12 fetches at depth 7
    assert max(pos([r['url'] for r in rl], u) for u in real) == 6 and rl[-1]['depth'] == 6
    assert len(rinf) == 12 and rinf[-1]['url'] == "cal.org/?m=6"
    # quota of three: the seminar page is refused at step 2
    assert r3[1]['url'] == "uni.edu/courses" and r3[1]['refused'] == ["uni.edu/seminar"]
    # closing: a seed at the fourth calendar month reaches other months; a seed at the catalog fetches one page
    rcal = crawl(seed="cal.org/?m=4")
    months = {r['url'] for r in rcal if r['url'].startswith("cal.org/")}
    print(f"seed cal.org/?m=4, limit 4: {len(rcal)} fetches, calendar pages {sorted(months)}")
    assert months - {"cal.org/?m=4"} and len(crawl(seed="lib.org/catalog")) == 1
    # bow-tie arithmetic (Broder et al. 2000, section 3 counts): about 49 percent each side
    print(f"Broder et al.: core+IN {99_807_161 / 203_549_046:.3f}, core+OUT {99_630_178 / 203_549_046:.3f} of 203,549,046")
    assert round(99_807_161 / 203_549_046, 2) == 0.49 and round(99_630_178 / 203_549_046, 2) == 0.49

    # --- Worked problems 2 and 3: out-degree j with frequency proportional to j^-2.72
    z272, z172 = zeta(2.72), zeta(1.72)
    try:                                     # independent check of the series when mpmath is installed
        import mpmath
        assert abs(z272 - float(mpmath.zeta(2.72))) < 1e-9 and abs(z172 - float(mpmath.zeta(1.72))) < 1e-9
        assert abs(z21 - float(mpmath.zeta(2.1))) < 1e-9 and abs(z11 - float(mpmath.zeta(1.1))) < 1e-9
        print("zeta values agree with mpmath to 1e-9")
    except ImportError:
        pass
    p1, p2, mean_out = 1 / z272, 2 ** -2.72 / z272, z172 / z272
    print(f"zeta(2.72) = {z272:.4f}, zeta(1.72) = {z172:.4f}; P(1) = {p1:.4f}; 2^2.72 = {2 ** 2.72:.3f}; "
          f"P(2) = {p2:.4f}; mean out-degree = {mean_out:.4f}")
    assert round(z272, 4) == 1.2685 and round(z172, 4) == 2.0159
    assert round(p1, 3) == 0.788 and round(100 * p1, 1) == 78.8
    assert round(2 ** 2.72, 3) == 6.589 and round(p2, 3) == 0.120
    assert round(mean_out, 2) == 1.59
    # Problem 3: the share of out-degree 1 when the largest out-degree is M
    shares272 = [1 / sum(k ** -2.72 for k in range(1, M + 1)) for M in (1, 2, 10, 100, 10_000)]
    print("share of out-degree 1 (exponent 2.72) for largest out-degree 1, 2, 10, 100, 10000:",
          [round(x, 5) for x in shares272])
    assert [round(x, 3) for x in shares272] == [1.0, 0.868, 0.795, 0.788, 0.788]
    assert all(a > b for a, b in zip(shares272, shares272[1:])) and shares272[-1] > p1
    assert [round(x, 3) for x in shares[:2]] == [1.0, 0.811]
    # at M = 10, excess over the limit: within 1 percent at 2.72, about 5 percent at 2.1
    ex272, ex21 = shares272[2] * z272 - 1, shares[2] * z21 - 1
    print(f"excess over the limit at M = 10: {100 * ex272:.2f}% (2.72), {100 * ex21:.2f}% (2.1)")
    assert round(100 * ex272, 2) == 0.81 and round(100 * ex21, 2) == 4.58 and ex272 < 0.01
    # Problem 4: both laws in one graph need 6.784 a = 1.589 b
    mean_in = z11 / z21
    ratio = mean_out / mean_in
    print(f"Problem 4: means {mean_in:.3f} (in) and {mean_out:.3f} (out); a/b = {ratio:.4f}; 1 - a/b = {1 - ratio:.4f}")
    assert round(mean_in, 3) == 6.784 and round(mean_out, 3) == 1.589
    assert round(ratio, 3) == 0.234 and round(1.589 / 6.784, 3) == 0.234
    assert round(1 - ratio, 3) == 0.766 and round(100 * (1 - ratio), 1) == 76.6
