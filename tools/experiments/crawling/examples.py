"""Small worked examples for the library pages on web crawling. Standard library only."""
import sys
from urllib.robotparser import RobotFileParser
from sitecrawl import normalize, pagerank, shingles, jaccard

print("== robots.txt (example from Croft, Metzler and Strohman 2010, Fig. 3.3), Python's urllib.robotparser")
rules = """User-agent: *
Disallow: /private/
Disallow: /confidential/
Disallow: /other/
Allow: /other/public/

User-agent: FavoredCrawler
Disallow:
""".splitlines()
rp = RobotFileParser(); rp.parse(rules)
for agent in ("AnyBot", "FavoredCrawler"):
    for path in ("/index.html", "/private/a.html", "/other/b.html", "/other/public/c.html"):
        print(f"  {agent:15s} {path:22s} {'allowed' if rp.can_fetch(agent, 'http://mysite.com' + path) else 'disallowed'}")
# RFC 9309: the most specific (longest) matching rule wins, so /other/public/ is allowed.
rp2 = RobotFileParser(); rp2.parse(["User-agent: *", "Allow: /other/public/", "Disallow: /other/"])
print("  with Allow listed first:", "allowed" if rp2.can_fetch("AnyBot", "http://mysite.com/other/public/c.html") else "disallowed")

print("== URL normalization")
for base, href in [("http://Example.COM:80/a/b.html", "../c.html#sec2"),
                   ("https://example.com/a/", "HTTPS://EXAMPLE.com:443/a/?q=1"),
                   ("http://example.com/a/b.html", "mailto:x@example.com"),
                   ("http://example.com", "")]:
    print(f"  {base} + {href!r} -> {normalize(base, href)}")

print("== shingles")
d1 = "a rose is a rose is a rose"
d2 = "a rose is a flower which is a rose"
for k in (2, 3):
    s1, s2 = shingles(d1, k), shingles(d2, k)
    print(f"  k={k}: |S1|={len(s1)} |S2|={len(s2)} shared={len(s1 & s2)} union={len(s1 | s2)} Jaccard={jaccard(s1, s2):.3f}")
    print("   ", sorted(s1), sorted(s2))

print("== PageRank on four pages")
out = {"A": {"B", "C"}, "B": {"C"}, "C": {"A"}, "D": {"C"}}
for d in (0.85, 1.0 - 1e-12):
    pr, it = pagerank(out, d=d)
    print(f"  d={d:.2f}: " + ", ".join(f"{u} {v:.3f}" for u, v in sorted(pr.items())) + f" ({it} iterations)")

print("== freshness: two pages changing as Poisson processes, 10 visits a day in total")
import math
F = lambda lam, visits: (1 - math.exp(-lam / visits)) / (lam / visits) if visits else 0.0
lams = (9.0, 1.0)
for name, alloc in (("uniform", (5, 5)), ("proportional", (9, 1))):
    f = [F(l, v) for l, v in zip(lams, alloc)]
    print(f"  {name:12s} visits {alloc}: freshness {f[0]:.3f} and {f[1]:.3f}, mean {sum(f) / 2:.3f}")
best = max(((x / 100, 10 - x / 100) for x in range(1, 1000)), key=lambda a: F(9, a[0]) + F(1, a[1]))
print(f"  best split {best[0]:.2f} / {best[1]:.2f} visits: mean {(F(9, best[0]) + F(1, best[1])) / 2:.3f}")

print(f"== cases where urllib.robotparser (before Python 3.13.14 / 3.14.5; this is {sys.version.split()[0]}) is more permissive than RFC 9309")
def can(lines, path, agent="Bot"):
    r = RobotFileParser(); r.parse(lines); return r.can_fetch(agent, "http://x.com" + path)
print("  Allow /a/ then Disallow /a/b/, path /a/b/x allowed:", can(["User-agent: *", "Allow: /a/", "Disallow: /a/b/"], "/a/b/x"))
print("  Disallow /*.pdf, path /f.pdf allowed:", can(["User-agent: *", "Disallow: /*.pdf"], "/f.pdf"))
print("  two groups for Bot, second disallows /b/, path /b/1 allowed:", can(["User-agent: Bot", "Disallow: /a/", "", "User-agent: Bot", "Disallow: /b/"], "/b/1"))

print("== RFC 9309 longest match on the example file (no wildcards), for the table in /library/crawler-politeness")
STAR_GROUP = [("Disallow", "/private/"), ("Disallow", "/confidential/"), ("Disallow", "/other/"), ("Allow", "/other/public/")]
for path in ("/index.html", "/private/a.html", "/other/b.html", "/other/public/c.html", "/otherwise.html"):
    hits = [(kind, pat) for kind, pat in STAR_GROUP if path.startswith(pat)]
    # longest pattern wins; on equal length, Allow wins
    best = max(hits, key=lambda h: (len(h[1]), h[0] == "Allow")) if hits else None
    verdict = "allowed" if best is None or best[0] == "Allow" else "disallowed"
    print(f"  {path:22s} matches {[f'{k}: {p} ({len(p)})' for k, p in hits]} -> {verdict}")

print("== the same group with 'Disallow: /other/public/c' added (example in /library/crawler-politeness)")
STAR_GROUP_PLUS = STAR_GROUP + [("Disallow", "/other/public/c")]
for path in ("/other/public/c.html", "/other/public/d.html"):
    hits = [(kind, pat) for kind, pat in STAR_GROUP_PLUS if path.startswith(pat)]
    best = max(hits, key=lambda h: (len(h[1]), h[0] == "Allow")) if hits else None
    verdict = "allowed" if best is None or best[0] == "Allow" else "disallowed"
    print(f"  {path:22s} matches {[f'{k}: {p} ({len(p)})' for k, p in hits]} -> {verdict}")

# ----------------------------------------------------------------------------------------------
print('\n== Reference pass (Nov 2026)')
import re

# --- page crawler-politeness: the share and rate under a wait of k times the last fetch
def share(k):          # fraction of the server's time taken by the crawler
    return 1 / (k + 1)
def per_day(d, k=10):  # fetches a day from a host that answers in d seconds
    return 86400 / ((k + 1) * d)
assert abs(share(10) - 1 / 11) < 1e-12 and round(share(10), 3) == 0.091
assert round(per_day(0.1), -2) == 78500 and round(per_day(0.5), -2) == 15700
print(f"  fetch 0.25 s, k = 10: cycle {11 * 0.25} s, {per_day(0.25):.0f} fetches a day, share {share(10):.4f}")
assert 11 * 0.25 == 2.75 and round(per_day(0.25)) == 31418
# smallest whole k with share at most 5%: 1/(k+1) <= 0.05  <=>  k >= 19
assert min(k for k in range(1, 100) if share(k) <= 0.05) == 19
print(f"  k = 19: share {share(19):.3f}, {per_day(0.25, 19):.0f} fetches a day at 0.25 s")
assert round(per_day(0.25, 19)) == 17280
# Croft, Metzler and Strohman's scale: rate x minimum gap between requests to one host

# --- RFC 9309 matching with the wildcards * and $ (longest pattern wins; Allow wins a tie)
def rfc_match(pattern, path):
    """True if the pattern matches the path from its start; * is any run of characters, a final $ anchors the end."""
    anchored = pattern.endswith("$")
    body = pattern[:-1] if anchored else pattern
    rx = "".join(".*" if ch == "*" else re.escape(ch) for ch in body) + ("$" if anchored else "")
    return re.match(rx, path) is not None

def rfc_verdict(group, path):
    hits = [(kind, pat) for kind, pat in group if rfc_match(pat, path)]
    best = max(hits, key=lambda h: (len(h[1]), h[0] == "Allow")) if hits else None
    return ("allowed" if best is None or best[0] == "Allow" else "disallowed"), hits

# the article's table and example, again, through the wildcard-aware matcher
for path, want in (("/index.html", "allowed"), ("/private/a.html", "disallowed"), ("/other/b.html", "disallowed"),
                   ("/other/public/c.html", "allowed"), ("/otherwise.html", "allowed")):
    assert rfc_verdict(STAR_GROUP, path)[0] == want
assert rfc_verdict(STAR_GROUP_PLUS, "/other/public/c.html")[0] == "disallowed"
assert rfc_verdict(STAR_GROUP_PLUS, "/other/public/d.html")[0] == "allowed"
assert [len(p) for _, p in STAR_GROUP_PLUS] == [9, 14, 7, 14, 15]

print("  worked problem: a group with wildcards")
WILD = [("Disallow", "/search"), ("Allow", "/search/about"), ("Disallow", "/*.pdf$"), ("Allow", "/docs/")]
want = {"/search/about/team": "allowed", "/searching": "disallowed", "/docs/manual.pdf": "disallowed",
        "/docs/manual.pdf?download=1": "allowed", "/docs/manual.html": "allowed", "/a/b/report.pdf": "disallowed",
        "/index.html": "allowed"}
for path, w in want.items():
    v, hits = rfc_verdict(WILD, path)
    print(f"    {path:30s} {[f'{k}: {p} ({len(p)})' for k, p in hits]} -> {v}")
    assert v == w, path
assert [len(p) for _, p in WILD] == [7, 13, 7, 6]

# --- What the status of the robots.txt request allows (RFC 9309, section 2.3.1), and Python's parser
def rfc_status(code):
    if 200 <= code < 300: return "parse and obey"
    if 400 <= code < 500: return "no rules: everything allowed"
    if 500 <= code < 600: return "everything disallowed"
    return "redirect: follow (at least five hops)"
for code in (200, 301, 403, 404, 429, 503):
    print(f"    status {code}: {rfc_status(code)}")
# What this Python's parser does with the status of the robots.txt request (no network: urlopen is replaced)
import urllib.error
from unittest import mock
def parser_on_status(code):
    r = RobotFileParser("http://x.com/robots.txt")
    err = urllib.error.HTTPError("http://x.com/robots.txt", code, "status", {}, None)
    with mock.patch("urllib.request.urlopen", side_effect=err):
        r.read()
    return r.can_fetch("Bot", "http://x.com/a")
for code in (401, 403, 404):
    print(f"    urllib.robotparser after status {code}: /a {'allowed' if parser_on_status(code) else 'disallowed'}")
assert parser_on_status(404) is True and parser_on_status(401) is False and parser_on_status(403) is False

# --- page crawler-architecture: worked problems
print("  URL normalization problems")
NORM = [("https://News.Example.ORG:443/world/", "../sport/index.html#top", "https://news.example.org/sport/index.html"),
        ("http://example.com/a/b/c.html", "/x?id=7#frag", "http://example.com/x?id=7"),
        ("http://example.com:8080/a/", "b.html", "http://example.com:8080/a/b.html"),
        ("https://example.com/a/b.html", "HTTP://EXAMPLE.COM:80", "http://example.com/"),
        ("https://example.com/a/b.html", "javascript:void(0)", None)]
for base, href, want_ in NORM:
    got = normalize(base, href)
    print(f"    {base} + {href!r} -> {got}")
    assert got == want_, (base, href, got)

# the set of URLs seen: ten billion URLs as strings and as 64-bit fingerprints
n = 10 ** 10
assert n * 80 == 800 * 10 ** 9 and n * 8 == 80 * 10 ** 9
pairs = n * (n - 1) / 2 / 2 ** 64
print(f"  expected colliding pairs among {n:.0e} random 64-bit fingerprints: {pairs:.2f}; with 32 bits: {n * (n - 1) / 2 / 2 ** 32:.3g}")
assert round(pairs, 2) == 2.71
assert round(n * (n - 1) / 2 / 2 ** 32 / 1e10, 2) == 1.16

# ----------------------------------------------------------------------------------------------
# Checks added for the pages crawler-politeness and crawler-architecture (21 December 2026).
# Each page number is the unrounded value rounded as the page prints it. The parser checks describe
# urllib.robotparser as released in Python 3.11 and run only there; another Python skips them.
PY311 = sys.version_info[:2] == (3, 11)

# Values printed above (shingles, the four-page PageRank, the freshness split)
assert [round(jaccard(shingles(d1, k), shingles(d2, k)), 3) for k in (2, 3)] == [0.5, 0.429]
pr85, _ = pagerank(out, d=0.85)
assert [round(pr85[u], 3) for u in "ABCD"] == [0.373, 0.196, 0.394, 0.038]
fu, fp_ = [F(l, v) for l, v in zip(lams, (5, 5))], [F(l, v) for l, v in zip(lams, (9, 1))]
assert [round(x, 3) for x in fu + [sum(fu) / 2]] == [0.464, 0.906, 0.685]
assert [round(x, 3) for x in fp_ + [sum(fp_) / 2]] == [0.632, 0.632, 0.632]
split = max(((x / 100, 10 - x / 100) for x in range(1, 1000)), key=lambda a: F(9, a[0]) + F(1, a[1]))
assert (round(split[0], 2), round(split[1], 2), round((F(9, split[0]) + F(1, split[1])) / 2, 3)) == (6.89, 3.11, 0.707)

# Matching, independent of the Python version: lengths the page states, and the made-up file
assert len("/docs/manual.pdf") == 16 and len("/page.ph") == 8 and len("/*.html") == 7 and len("/") == 1
MADE_UP = [("Allow", "/*.html"), ("Disallow", "/")]
assert rfc_verdict(MADE_UP, "/a.html")[0] == "allowed"

# The other way to count "most octets" for a wildcard rule: the length of the path it matched
# (CPython's main-branch source, read 21 December 2026), where Google counts the rule's own length.
def matched_len(pattern, path):
    anchored = pattern.endswith("$")
    body = pattern[:-1] if anchored else pattern
    rx = "".join(".*" if ch == "*" else re.escape(ch) for ch in body) + ("$" if anchored else "")
    m = re.match(rx, path)
    return None if m is None else m.end()

def matched_verdict(group, path):
    hits = [(kind, matched_len(pat, path)) for kind, pat in group if matched_len(pat, path) is not None]
    best_ = max(hits, key=lambda h: (h[1], h[0] == "Allow")) if hits else None
    return "allowed" if best_ is None or best_[0] == "Allow" else "disallowed"

# the two counts agree on every path of both tables and of Problem 2 ...
for group, paths in ((STAR_GROUP, ("/index.html", "/private/a.html", "/other/b.html", "/other/public/c.html",
                                   "/otherwise.html")),
                     (STAR_GROUP_PLUS, ("/other/public/c.html", "/other/public/d.html")),
                     (WILD, tuple(want))):
    for path in paths:
        assert matched_verdict(group, path) == rfc_verdict(group, path)[0], path
# ... and on the made-up file (7 against 1 by either count), but not on Google's sample /page.php5
assert matched_len("/*.html", "/a.html") == 7 and matched_len("/", "/a.html") == 1
assert matched_verdict(MADE_UP, "/a.html") == "allowed"
GOOGLE = [("Allow", "/page"), ("Disallow", "/*.ph")]
assert rfc_verdict(GOOGLE, "/page.php5")[0] == "allowed"          # pattern lengths 5 and 5: a tie, Allow wins
assert (matched_len("/page", "/page.php5"), matched_len("/*.ph", "/page.php5")) == (5, 8)
assert matched_verdict(GOOGLE, "/page.php5") == "disallowed"
print("  /page.php5 under Allow /page, Disallow /*.ph: by pattern length", rfc_verdict(GOOGLE, "/page.php5")[0],
      "; by matched length", matched_verdict(GOOGLE, "/page.php5"))

# This site's robots.txt rules at commit a436370c (app/crawlers.py, DISALLOW, as served on 21 December 2026),
# copied here as a dated record; the live file may differ.
DISALLOW_A436370C = ("/search", "/search-index.json", "/api/", "/mcp", "/bibliography.bib", "/bibliography?",
                     "/bibliography/*.bib$")
SITE_A436370C = ["User-agent: *"] + [f"Disallow: {p}" for p in DISALLOW_A436370C] + ["Allow: /"]
SITE_GROUP = [("Disallow", p) for p in DISALLOW_A436370C] + [("Allow", "/")]
# under RFC 9309 the rule /bibliography? matches the paged listing and not a work's page
assert rfc_verdict(SITE_GROUP, "/bibliography?page=2")[0] == "disallowed"
assert rfc_verdict(SITE_GROUP, "/bibliography/aalen-1978-nonparametric-inference-family-counting-processes")[0] == "allowed"
assert rfc_verdict(SITE_GROUP, "/library/x")[0] == "allowed"

if PY311:
    # first match: Allow /a/ before Disallow /a/b/ allows /a/b/x; the example file disallows /other/public/c.html
    assert can(["User-agent: *", "Allow: /a/", "Disallow: /a/b/"], "/a/b/x") is True
    assert rp.can_fetch("AnyBot", "http://mysite.com/other/public/c.html") is False
    # no wildcards: /*.pdf does not block /f.pdf; no merging: the second group's /b/ rule is ignored
    assert can(["User-agent: *", "Disallow: /*.pdf"], "/f.pdf") is True
    assert can(["User-agent: Bot", "Disallow: /a/", "", "User-agent: Bot", "Disallow: /b/"], "/b/1") is True
    # the made-up file: the 3.11 parser forbids /a.html, which RFC 9309 allows
    assert can(["User-agent: *", "Allow: /*.html", "Disallow: /"], "/a.html") is False
    # Crawl-delay is reported, and can_fetch does not apply it
    rcd = RobotFileParser(); rcd.parse(["User-agent: *", "Crawl-delay: 10"])
    assert rcd.crawl_delay("Bot") == 10 and rcd.can_fetch("Bot", "http://x.com/a") is True
    # the site's rules at a436370c: /bibliography? is read as /bibliography, which disallows the index and
    # every work page; library pages stay allowed
    rsite = RobotFileParser(); rsite.parse(SITE_A436370C)
    paths_read = [str(line).split(": ", 1)[1] for line in rsite.default_entry.rulelines]
    assert "/bibliography" in paths_read and "/bibliography?" not in paths_read
    site_can = lambda path: rsite.can_fetch("omnipedia-sitecrawl/0.1 (local experiment)", "http://127.0.0.1:5057" + path)
    for path in ("/bibliography", "/bibliography/aalen-1978-nonparametric-inference-family-counting-processes",
                 "/bibliography/any-id", "/bibliography?page=2"):
        assert site_can(path) is False, path
    for path in ("/library/x", "/library/pagerank", "/stats", "/"):
        assert site_can(path) is True, path
    print("  Python 3.11 parser on the site's rules at a436370c: /bibliography? read as", 
          [p for p in paths_read if p.startswith("/bibliography")])
else:
    print(f"  (parser checks skipped: they describe Python 3.11, this is {sys.version.split()[0]})")
