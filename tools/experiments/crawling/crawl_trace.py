"""The toy crawl traced in /wiki/what-a-web-crawler-does. Standard library only.

A six-page web on two hosts, plus a calendar on cal.org whose every month links to the next,
so it has no last page (a spider trap). The crawl is breadth-first (FIFO frontier) from one seed,
with a limit of MAX_PER_HOST URLs admitted to the frontier per host.

Run:  python crawl_trace.py
"""
from collections import deque

LINKS = {
    "uni.edu/":          ["uni.edu/courses", "uni.edu/news", "lib.org/"],
    "uni.edu/courses":   ["uni.edu/", "uni.edu/csc790"],
    "uni.edu/news":      ["uni.edu/courses", "cal.org/?m=1"],
    "lib.org/":          ["lib.org/catalog", "uni.edu/"],
    "uni.edu/csc790":    ["lib.org/catalog"],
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
