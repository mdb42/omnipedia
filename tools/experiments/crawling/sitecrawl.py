"""A small polite crawler, run against a local copy of this site.

Local only; not deployed. Requires requests and beautifulsoup4.
Start the site first, for example:
    python -c "from app import app; app.run(port=5057)"
then run:
    python sitecrawl.py http://127.0.0.1:5057/

It should only be pointed at a site you run or have permission to crawl.

A dated record: --save PATH writes a JSON summary of the run (every number printed, the fetched paths,
the URLs refused by robots.txt); --label names the run, for example "2026-12-21 a436370c" (date and
commit); --commit-root DIR, a checkout of the site at that commit, adds its library slugs and the
bibliography's work ids for --check to compare against. --check PATH loads such a record, prints the
numbers the library pages publish and asserts each one; it needs no network and no running site.
    python sitecrawl.py http://127.0.0.1:5058/ --save run.json --label "2026-12-21 a436370c" --commit-root DIR
    python sitecrawl.py --check sitecrawl-2026-12-21.json
"""
import argparse, collections, hashlib, itertools, json, math, os, random, sys, time
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

AGENT = "omnipedia-sitecrawl/0.1 (local experiment)"
DELAY = 0.1  # seconds between requests to the same host


def normalize(base, href):
    """Resolve a link against its page and reduce it to a canonical form."""
    url = urljoin(base, href.strip())
    p = urlsplit(url)
    if p.scheme not in ("http", "https"):
        return None
    host = (p.hostname or "").lower()
    port = p.port
    if port and not ((p.scheme == "http" and port == 80) or (p.scheme == "https" and port == 443)):
        host = f"{host}:{port}"
    return urlunsplit((p.scheme.lower(), host, p.path or "/", p.query, ""))  # fragment dropped


def shingles(text, k=4):
    w = text.lower().split()
    return {" ".join(w[i:i + k]) for i in range(len(w) - k + 1)}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a | b else 1.0


def minhash(s, seeds):
    h = lambda seed, x: int.from_bytes(hashlib.blake2b(f"{seed}|{x}".encode(), digest_size=8).digest(), "big")
    return [min(h(seed, x) for x in s) for seed in seeds]


def pagerank(out, d=0.85, tol=1e-10):
    nodes = sorted(out); n = len(nodes); idx = {u: i for i, u in enumerate(nodes)}
    r = [1 / n] * n
    for it in itertools.count(1):
        new = [(1 - d) / n] * n
        for u in nodes:
            targets = out[u]
            if targets:
                share = d * r[idx[u]] / len(targets)
                for v in targets: new[idx[v]] += share
            else:  # dangling page: spread its rank evenly
                for i in range(n): new[i] += d * r[idx[u]] / n
        diff = sum(abs(a - b) for a, b in zip(new, r)); r = new
        if diff < tol:
            return {u: r[idx[u]] for u in nodes}, it


def crawl(seed):
    s = requests.Session(); s.headers["User-Agent"] = AGENT
    root = normalize(seed, "/")
    rp = RobotFileParser(); robots = s.get(urljoin(root, "/robots.txt"))
    if robots.status_code >= 500:  # RFC 9309: unreachable means disallow everything
        rp.disallow_all = True
    else:
        rp.parse(robots.text.splitlines() if robots.status_code == 200 else [])
    print(f"robots.txt status {robots.status_code}; all allowed: {400 <= robots.status_code < 500}")

    frontier = collections.deque([(root, 0)]); seen = {root}
    host = urlsplit(root).netloc; last = 0.0
    pages, out, depth_of = {}, {}, {}
    stats = collections.Counter()
    blocked = []                      # URLs refused by robots.txt, in the order they left the frontier
    while frontier:
        url, depth = frontier.popleft()
        if not rp.can_fetch(AGENT, url):
            stats["blocked by robots.txt"] += 1; blocked.append(url); continue
        wait = DELAY - (time.monotonic() - last)
        if wait > 0: time.sleep(wait)
        r = s.get(url, timeout=10); last = time.monotonic(); stats["requests"] += 1
        if r.history: stats["redirected"] += 1
        stats[f"status {r.status_code}"] += 1
        if r.status_code != 200 or "text/html" not in r.headers.get("Content-Type", ""):
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        main = soup.find("main")
        pages[url] = {"full": soup.get_text(" ", strip=True), "main": main.get_text(" ", strip=True) if main else ""}
        depth_of[url] = depth
        links = set()
        for a in soup.find_all("a", href=True):
            stats["links found"] += 1
            v = normalize(r.url, a["href"])
            if v is None: stats["non-http links"] += 1; continue
            if urlsplit(v).netloc != host: stats["external links"] += 1; continue
            links.add(v)
            if v in seen: stats["already seen"] += 1; continue
            seen.add(v); frontier.append((v, depth + 1))
        out[url] = links
    crawl.robots_status = robots.status_code
    crawl.blocked = blocked
    return pages, out, depth_of, stats, s


def path_of(url):
    p = urlsplit(url)
    return p.path + ("?" + p.query if p.query else "")


def prefix_of(path):
    """Group a refused path: '/bibliography' itself, '/bibliography/' for a work page, else its first segment."""
    first = "/" + path.lstrip("/").split("/", 1)[0].split("?", 1)[0]
    return first + "/" if path.startswith(first + "/") else first


def commit_tree(root):
    """Library slugs and bibliography work ids of a checkout of the site (the commit the crawl served)."""
    lib = os.path.join(root, "app", "content", "library")
    slugs = sorted(f[:-3] for f in os.listdir(lib) if f.endswith(".md"))
    with open(os.path.join(root, "app", "content", "bibliography", "ids.lock.json"), encoding="utf-8") as f:
        works = sorted(json.load(f)["works"])
    return {"library_slugs": slugs, "bibliography_works": len(works),
            "bibliography_works_sha256": hashlib.sha256("\n".join(works).encode()).hexdigest()}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("seed", nargs="?", default="http://127.0.0.1:5057/")
    ap.add_argument("--save", metavar="PATH", help="write a JSON summary of the run")
    ap.add_argument("--label", default="", help='the run\'s date and commit, e.g. "2026-12-21 a436370c"')
    ap.add_argument("--commit-root", metavar="DIR", help="checkout of the site at the crawled commit")
    ap.add_argument("--check", metavar="PATH", help="assert the published numbers against a saved summary")
    args = ap.parse_args()
    if args.check:
        check(args.check)
        return
    seed = args.seed
    rec = {"format": 1, "label": args.label, "seed": seed, "agent": AGENT, "delay_s": DELAY}
    if len(args.label.split()) == 2:
        rec["date"], rec["commit"] = args.label.split()
    t0 = time.time()
    pages, out, depth_of, stats, s = crawl(seed)
    rec["elapsed_s"] = round(time.time() - t0, 3)
    print(f"crawled {len(pages)} pages in {time.time() - t0:.1f} s")
    for k, v in sorted(stats.items()): print(f"  {k}: {v}")
    print("pages by depth:", sorted(collections.Counter(depth_of.values()).items()))
    rec["robots_status"] = crawl.robots_status
    rec["stats"] = dict(sorted(stats.items()))
    rec["pages_fetched"] = len(pages)
    rec["paths"] = sorted(path_of(u) for u in pages)
    rec["depths"] = {str(d): c for d, c in sorted(collections.Counter(depth_of.values()).items())}
    blocked_paths = [path_of(u) for u in crawl.blocked]
    rec["blocked_by_prefix"] = dict(sorted(collections.Counter(prefix_of(p) for p in blocked_paths).items()))
    rec["blocked_paths"] = sorted(blocked_paths)

    # link graph restricted to fetched pages
    out = {u: {v for v in vs if v in pages and v != u} for u, vs in out.items()}
    inl = collections.Counter(v for vs in out.values() for v in vs)
    edges = sum(len(v) for v in out.values())
    print(f"internal links (distinct, between fetched pages): {edges}; mean out-degree {edges / len(out):.1f}")
    print("most in-links:", [(urlsplit(u).path, c) for u, c in inl.most_common(5)])
    print("pages with no in-links except the seed:", [urlsplit(u).path for u in pages if inl[u] == 0])
    rec["internal_links"] = edges
    rec["mean_out_degree"] = edges / len(out)
    rec["in_links"] = {urlsplit(u).path: c for u, c in inl.most_common()}
    rec["no_in_links"] = [urlsplit(u).path for u in pages if inl[u] == 0]

    pr, iters = pagerank(out)
    print(f"PageRank (d=0.85) converged in {iters} iterations; top 10:")
    for u, v in sorted(pr.items(), key=lambda x: -x[1])[:10]: print(f"  {v:.4f} {urlsplit(u).path}")
    print(f"  uniform share would be {1 / len(pr):.4f}")
    rec["pagerank"] = {"d": 0.85, "iterations": iters, "uniform": 1 / len(pr),
                       "top": [[urlsplit(u).path, v] for u, v in sorted(pr.items(), key=lambda x: -x[1])[:10]]}

    # duplicates: exact fingerprints and shingle overlap, whole page versus main content
    fp = collections.Counter(hashlib.sha256(p["full"].encode()).hexdigest() for p in pages.values())
    print("exact duplicate pages (same full-text fingerprint):", sum(c - 1 for c in fp.values()))
    rec["exact_duplicates"] = sum(c - 1 for c in fp.values())
    rec["jaccard"] = {"seed": 0, "sample_pairs": 2000, "shingle_k": 4}
    urls = sorted(pages); rng = random.Random(0)
    sample = rng.sample(list(itertools.combinations(urls, 2)), 2000)
    for part in ("full", "main"):
        sh = {u: shingles(pages[u][part]) for u in urls}
        js = [jaccard(sh[a], sh[b]) for a, b in sample]
        print(f"{part:4s}: mean pairwise 4-shingle Jaccard {sum(js) / len(js):.3f}, max {max(js):.3f}")
        rec["jaccard"][part] = {"mean": sum(js) / len(js), "max": max(js)}
    sh = {u: shingles(pages[u]["main"]) for u in urls}
    a, b = max(sample, key=lambda p: jaccard(sh[p[0]], sh[p[1]]))
    seeds = list(range(200))
    ma, mb = minhash(sh[a], seeds), minhash(sh[b], seeds)
    est = sum(x == y for x, y in zip(ma, mb)) / len(seeds)
    print(f"most similar sampled pair {urlsplit(a).path} {urlsplit(b).path}: Jaccard {jaccard(sh[a], sh[b]):.3f}, 200-hash MinHash estimate {est:.3f}")
    rec["jaccard"]["most_similar_main"] = {"pair": [urlsplit(a).path, urlsplit(b).path], "jaccard": jaccard(sh[a], sh[b]),
                                           "minhash_hashes": len(seeds),
                                           "minhash_agree": sum(x == y for x, y in zip(ma, mb)), "minhash_estimate": est}
    rec["conditional_get"] = []

    # conditional GET
    for path in ("/static/css/style.css", "/"):
        r1 = s.get(urljoin(seed, path))
        h = {}
        if "ETag" in r1.headers: h["If-None-Match"] = r1.headers["ETag"]
        if "Last-Modified" in r1.headers: h["If-Modified-Since"] = r1.headers["Last-Modified"]
        r2 = s.get(urljoin(seed, path), headers=h)
        print(f"{path}: first {r1.status_code} {len(r1.content)} bytes, validators {sorted(h)}; repeat {r2.status_code} {len(r2.content)} bytes")
        rec["conditional_get"].append({"path": path, "first_status": r1.status_code, "first_bytes": len(r1.content),
                                       "validators": sorted(h), "repeat_status": r2.status_code,
                                       "repeat_bytes": len(r2.content)})
    if args.save:
        if args.commit_root:
            rec["commit_tree"] = commit_tree(args.commit_root)
        with open(args.save, "w", encoding="utf-8", newline="\n") as f:
            json.dump(rec, f, indent=1, ensure_ascii=False)
            f.write("\n")


def check(path):
    """Print the numbers the library pages take from a saved crawl and assert each one (no network)."""
    with open(path, encoding="utf-8") as f:
        r = json.load(f)
    st = r["stats"]
    def show(name, value):
        print(f"  {name}: {value}")
    print(f"== {path}: {r['label']}")

    # what-a-web-crawler-does, crawler-architecture, distributed-crawling, near-duplicate-detection, crawl-freshness
    n = r["pages_fetched"]
    show("pages fetched, requests, status 200", (n, st["requests"], st["status 200"]))
    assert n == 900 and st["requests"] == 900 and st["status 200"] == 900 and len(r["paths"]) == 900
    show("robots.txt status", r["robots_status"])
    assert r["robots_status"] == 200
    for key, want in (("blocked by robots.txt", 3220), ("links found", 57309), ("already seen", 48763),
                      ("external links", 4426), ("non-http links", 1)):
        show(key, st[key])
        assert st[key] == want, key
    assert set(st) == {"already seen", "blocked by robots.txt", "external links", "links found", "non-http links",
                       "requests", "status 200"}           # no redirect, no other status
    # crawler-architecture's arithmetic on the table
    new_urls = st["links found"] - st["already seen"] - st["external links"] - st["non-http links"]
    show("links bringing a new URL; with the seed", (new_urls, new_urls + 1))
    assert new_urls == 4119 and new_urls + 1 == 4120 == n + st["blocked by robots.txt"]
    assert round(st["links found"] / n, 1) == 63.7 and round(st["links found"] / n) == 64
    assert round(100 * st["already seen"] / st["links found"]) == 85
    assert round(100 * st["blocked by robots.txt"] / 4120) == 78 and st["blocked by robots.txt"] / 4120 > 0.75
    gaps = (st["requests"] - 1) * r["delay_s"]
    show("enforced delay floor (s); this run's time (s)", (round(gaps, 1), r["elapsed_s"]))
    assert r["delay_s"] == 0.1 and round(gaps, 1) == 89.9 and r["elapsed_s"] >= gaps
    # depths
    depths = {int(d): c for d, c in r["depths"].items()}
    show("pages by depth", depths)
    assert depths == {0: 1, 1: 5, 2: 62, 3: 616, 4: 216}
    # link graph
    show("distinct internal links; mean out-degree", (r["internal_links"], round(r["mean_out_degree"], 1)))
    assert r["internal_links"] == 22563 and round(r["mean_out_degree"], 1) == 25.1
    inl = r["in_links"]
    top4 = {p for p, c in inl.items() if c == 899}
    show("pages linked from all 899 others", sorted(top4))
    assert top4 == {"/contact", "/privacy", "/library", "/"} and max(inl.values()) == 899
    assert inl["/library/anthropic-research"] == 332 and sorted(inl.values())[-5] == 332
    assert 4 * 899 == 3596 and round(100 * 3596 / r["internal_links"]) == 16
    assert r["no_in_links"] == []
    # PageRank
    pg = r["pagerank"]
    top = [(p, round(v, 4)) for p, v in pg["top"]]
    show("PageRank iterations; top 10", (pg["iterations"], top))
    assert pg["iterations"] == 49 and round(pg["uniform"], 4) == 0.0011
    assert top == [("/library", 0.0699), ("/", 0.0640), ("/contact", 0.0584), ("/privacy", 0.0584),
                   ("/library/anthropic-research", 0.0141), ("/library/how-this-search-works", 0.0130),
                   ("/library/statistics", 0.0112), ("/library/information-retrieval", 0.0112), ("/stats", 0.0110),
                   ("/library/machine-learning", 0.0082)]
    # near-duplicate-detection
    jc = r["jaccard"]
    show("exact duplicates", r["exact_duplicates"])
    assert r["exact_duplicates"] == 0
    show("Jaccard full mean/max, main mean/max", (round(jc["full"]["mean"], 3), round(jc["full"]["max"], 3),
                                                  round(jc["main"]["mean"], 3), round(jc["main"]["max"], 3)))
    assert (round(jc["full"]["mean"], 3), round(jc["full"]["max"], 3)) == (0.005, 0.041)
    assert (round(jc["main"]["mean"], 3), round(jc["main"]["max"], 3)) == (0.002, 0.030)
    ms = jc["most_similar_main"]
    se = math.sqrt(ms["jaccard"] * (1 - ms["jaccard"]) / ms["minhash_hashes"])
    show("most similar pair; Jaccard; MinHash (agreeing of 200); standard error",
         (ms["pair"], round(ms["jaccard"], 3), round(ms["minhash_estimate"], 3), ms["minhash_agree"], round(se, 3)))
    assert ms["pair"] == ["/library/describing-data", "/library/hypothesis-testing"]
    assert round(ms["jaccard"], 3) == 0.030 and round(ms["minhash_estimate"], 3) == 0.035
    assert ms["minhash_agree"] == 7 and ms["minhash_hashes"] == 200
    assert round(se, 3) == 0.012 and abs(ms["minhash_estimate"] - ms["jaccard"]) < se
    pairs = n * (n - 1) // 2
    assert pairs == 404550 and jc["sample_pairs"] == 2000 and round(pairs / 2000) in (200, 202)
    # crawl-freshness: conditional GET
    cg = {c["path"]: c for c in r["conditional_get"]}
    show("conditional GET", [(p, c["first_bytes"], c["validators"], c["repeat_status"], c["repeat_bytes"])
                             for p, c in cg.items()])
    css, home = cg["/static/css/style.css"], cg["/"]
    assert (css["first_status"], css["first_bytes"], css["repeat_status"], css["repeat_bytes"]) == (200, 32802, 304, 0)
    assert css["validators"] == ["If-Modified-Since", "If-None-Match"]
    assert (home["first_status"], home["first_bytes"], home["repeat_status"], home["repeat_bytes"]) == (200, 4082, 304, 0)
    assert home["validators"] == ["If-None-Match"]

    # the crawl's makeup, from the saved paths
    paths = set(r["paths"])
    others = {p for p in paths if not p.startswith("/library/")}
    show("fetched paths outside /library/", sorted(others))
    assert others == {"/", "/library", "/stats", "/contact", "/privacy"}
    lib = {p[len("/library/"):] for p in paths if p.startswith("/library/")}
    assert len(lib) == 895
    tree = r.get("commit_tree")
    if tree:
        missed = set(tree["library_slugs"]) - lib
        show("library pages at the commit; not fetched", (len(tree["library_slugs"]), sorted(missed)))
        assert len(tree["library_slugs"]) == 895 and not missed and lib == set(tree["library_slugs"])
    assert "/sitemap.xml" not in paths and "/llms.txt" not in paths
    assert not any(p.startswith("/bibliography") for p in paths)
    # the URLs refused by robots.txt: the bibliography's index and its work pages
    show("refused by robots.txt, by prefix", r["blocked_by_prefix"])
    assert r["blocked_by_prefix"] == {"/bibliography": 1, "/bibliography/": 3219}
    assert len(r["blocked_paths"]) == 3220 == len(set(r["blocked_paths"]))
    if tree:
        works = sorted(p[len("/bibliography/"):] for p in r["blocked_paths"] if p.startswith("/bibliography/"))
        digest = hashlib.sha256("\n".join(works).encode()).hexdigest()
        show("bibliography works at the commit; refused work pages are exactly those works",
             (tree["bibliography_works"], digest == tree["bibliography_works_sha256"]))
        assert tree["bibliography_works"] == 3219 and digest == tree["bibliography_works_sha256"]
    print("all checks passed")


if __name__ == "__main__":
    main()
