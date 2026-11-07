"""A small polite crawler, run against a local copy of this site.

Local only; not deployed. Requires requests and beautifulsoup4.
Start the site first, for example:
    python -c "from app import app; app.run(port=5057)"
then run:
    python sitecrawl.py http://127.0.0.1:5057/

It should only be pointed at a site you run or have permission to crawl.
"""
import collections, hashlib, itertools, random, sys, time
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
    while frontier:
        url, depth = frontier.popleft()
        if not rp.can_fetch(AGENT, url):
            stats["blocked by robots.txt"] += 1; continue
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
    return pages, out, depth_of, stats, s


if __name__ == "__main__":
    seed = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5057/"
    t0 = time.time()
    pages, out, depth_of, stats, s = crawl(seed)
    print(f"crawled {len(pages)} pages in {time.time() - t0:.1f} s")
    for k, v in sorted(stats.items()): print(f"  {k}: {v}")
    print("pages by depth:", sorted(collections.Counter(depth_of.values()).items()))

    # link graph restricted to fetched pages
    out = {u: {v for v in vs if v in pages and v != u} for u, vs in out.items()}
    inl = collections.Counter(v for vs in out.values() for v in vs)
    edges = sum(len(v) for v in out.values())
    print(f"internal links (distinct, between fetched pages): {edges}; mean out-degree {edges / len(out):.1f}")
    print("most in-links:", [(urlsplit(u).path, c) for u, c in inl.most_common(5)])
    print("pages with no in-links except the seed:", [urlsplit(u).path for u in pages if inl[u] == 0])

    pr, iters = pagerank(out)
    print(f"PageRank (d=0.85) converged in {iters} iterations; top 10:")
    for u, v in sorted(pr.items(), key=lambda x: -x[1])[:10]: print(f"  {v:.4f} {urlsplit(u).path}")
    print(f"  uniform share would be {1 / len(pr):.4f}")

    # duplicates: exact fingerprints and shingle overlap, whole page versus main content
    fp = collections.Counter(hashlib.sha256(p["full"].encode()).hexdigest() for p in pages.values())
    print("exact duplicate pages (same full-text fingerprint):", sum(c - 1 for c in fp.values()))
    urls = sorted(pages); rng = random.Random(0)
    sample = rng.sample(list(itertools.combinations(urls, 2)), 2000)
    for part in ("full", "main"):
        sh = {u: shingles(pages[u][part]) for u in urls}
        js = [jaccard(sh[a], sh[b]) for a, b in sample]
        print(f"{part:4s}: mean pairwise 4-shingle Jaccard {sum(js) / len(js):.3f}, max {max(js):.3f}")
    sh = {u: shingles(pages[u]["main"]) for u in urls}
    a, b = max(sample, key=lambda p: jaccard(sh[p[0]], sh[p[1]]))
    seeds = list(range(200))
    ma, mb = minhash(sh[a], seeds), minhash(sh[b], seeds)
    est = sum(x == y for x, y in zip(ma, mb)) / len(seeds)
    print(f"most similar sampled pair {urlsplit(a).path} {urlsplit(b).path}: Jaccard {jaccard(sh[a], sh[b]):.3f}, 200-hash MinHash estimate {est:.3f}")

    # conditional GET
    for path in ("/static/css/style.css", "/"):
        r1 = s.get(urljoin(seed, path))
        h = {}
        if "ETag" in r1.headers: h["If-None-Match"] = r1.headers["ETag"]
        if "Last-Modified" in r1.headers: h["If-Modified-Since"] = r1.headers["Last-Modified"]
        r2 = s.get(urljoin(seed, path), headers=h)
        print(f"{path}: first {r1.status_code} {len(r1.content)} bytes, validators {sorted(h)}; repeat {r2.status_code} {len(r2.content)} bytes")
