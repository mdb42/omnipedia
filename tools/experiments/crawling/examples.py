"""Small worked examples for the Web Crawling wiki articles. Standard library only."""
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

print("== RFC 9309 longest match on the example file (no wildcards), for the table in /wiki/crawler-politeness")
STAR_GROUP = [("Disallow", "/private/"), ("Disallow", "/confidential/"), ("Disallow", "/other/"), ("Allow", "/other/public/")]
for path in ("/index.html", "/private/a.html", "/other/b.html", "/other/public/c.html", "/otherwise.html"):
    hits = [(kind, pat) for kind, pat in STAR_GROUP if path.startswith(pat)]
    # longest pattern wins; on equal length, Allow wins
    best = max(hits, key=lambda h: (len(h[1]), h[0] == "Allow")) if hits else None
    verdict = "allowed" if best is None or best[0] == "Allow" else "disallowed"
    print(f"  {path:22s} matches {[f'{k}: {p} ({len(p)})' for k, p in hits]} -> {verdict}")

print("== the same group with 'Disallow: /other/public/c' added (check question in /wiki/crawler-politeness)")
STAR_GROUP_PLUS = STAR_GROUP + [("Disallow", "/other/public/c")]
for path in ("/other/public/c.html", "/other/public/d.html"):
    hits = [(kind, pat) for kind, pat in STAR_GROUP_PLUS if path.startswith(pat)]
    best = max(hits, key=lambda h: (len(h[1]), h[0] == "Allow")) if hits else None
    verdict = "allowed" if best is None or best[0] == "Allow" else "disallowed"
    print(f"  {path:22s} matches {[f'{k}: {p} ({len(p)})' for k, p in hits]} -> {verdict}")
