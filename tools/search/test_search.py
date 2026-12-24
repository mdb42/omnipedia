"""Behavior tests for the site search query language and spelling correction.
Run from the repository root: python tools/search/test_search.py
Runs in CI (.github/workflows/main_omniverse.yml); needs only the production packages."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.query import parse
from app.routes import search_index as s, searcher, wiki

failures = []


def check(name, cond):
    if not cond:
        failures.append(name)


def slugs(q, limit=100, **kw):
    return [h["slug"] for h in s.search(q, limit=limit, **kw)["hits"]]


# --- parser: precedence, implicit AND, repairs
tree, notes = parse("a OR b c")
check("OR binds loosest", tree == ("or", [("term", "a", None), ("and", [("term", "b", None), ("term", "c", None)])]))
tree, _ = parse("NOT a AND b")
check("NOT binds tightest", tree == ("and", [("not", ("term", "a", None)), ("term", "b", None)]))
tree, notes = parse("(a OR b")
check("missing ) supplied", tree == ("or", [("term", "a", None), ("term", "b", None)]) and notes)
tree, notes = parse("a OR")
check("dangling OR dropped", tree == ("term", "a", None))
tree, _ = parse('-"k-means" title:x crawl* +y z')
check("free-text modifiers", tree == ("free", [("prefix", "crawl", None), ("term", "z", None)],
      [("term", "x", "title"), ("term", "y", None)], [("phrase", ["k", "means"], None)]))

# --- parentheses inside a word are part of the word
tree, _ = parse("(1+1)-ES")
check("(1+1)-ES is one free-text word", tree[0] == "free" and not tree[3])
check("(1+1)-ES finds its article", slugs("(1+1)-ES")[:1] == ["one-fifth-success-rule"])
check("f(x) is free text", parse("f(x)")[0][0] == "free")
check("grouping still works", parse("(a OR b) c")[0] == ("and", [("or", [("term", "a", None), ("term", "b", None)]), ("term", "c", None)]))
check("-( negates a group", parse("-(a OR b) c")[0] == ("and", [("not", ("or", [("term", "a", None), ("term", "b", None)])), ("term", "c", None)]))
r = s.search("(" * 200 + "pagerank")
check("deep nesting is capped, not a crash", r["hits"][:1] and r["hits"][0]["slug"] == "pagerank" and r["notes"])
check("deep nesting keeps NOT", parse("(" * 20 + "NOT a" + ")" * 20)[0] == ("not", ("term", "a", None)))
check("no recursion limit on parentheses", s.search("(" * 5000 + "pagerank")["total"] > 0)
check("NOT after a dropped operator", parse("a AND OR NOT b")[0] == ("and", [("term", "a", None), ("not", ("term", "b", None))]))
ab = ("or", [("term", "a", None), ("term", "b", None)])
check("operator against parentheses", parse("(a)OR(b)")[0] == ab
      and parse("(a OR b)AND NOT c")[0] == ("and", [ab, ("not", ("term", "c", None))]))
check("punctuation after a group", parse("(a OR b), c")[0] == ("and", [ab, ("term", "c", None)]))
check("-word(with)parens is an excluded word", parse("evolution -(1+1)-ES")[0]
      == ("free", [("term", "evolution", None)], [], [("phrase", ["1", "1", "ES"], None)]))

# --- a sign against the ")" of a Boolean group applies to the next word
sm = ("or", [("term", "selection", None), ("term", "mutation", None)])
check("(a OR b)-c is NOT c", parse("(selection OR mutation)-ES")[0] == ("and", [sm, ("not", ("term", "ES", None))]))
check("(a OR b)-c = (a OR b) -c", set(slugs("(selection OR mutation)-ES")) == set(slugs("(selection OR mutation) -ES")))
check("a group without an operator stays in the word", parse("(1+1)-ES")[0][0] == "free")

# --- possessives and short words
check("possessive is dropped", parse("Porter's")[0] == ("free", [("term", "Porter", None)], [], []))
check("possessive matches like the word", set(slugs("Porter's")) == set(slugs("porter")))
check("curly apostrophe too", set(slugs("Porter’s")) == set(slugs("porter")))
check("no empty index term", "" not in s.postings)
check("ES is not the e of e.g.", s._stems("ES") == "es" and len(slugs("evolution -ES")) > len(slugs("evolution")) // 2)

# --- stop words inside a phrase are checked
check("phrase checks its stop words", "bagging" not in slugs('"rate of change"'))
check("phrase with stop words still matches", "pagerank" in slugs('"random surfer"') and slugs('"the random surfer"'))

# --- Greek letters are searched by name, in text and in math
check("mu = μ", slugs("μ") == slugs("mu") and slugs("mu"))
check("Λ = lambda", slugs("Λ") == slugs("lambda"))
check("Greek in math is findable", "mu-lambda-selection-and-self-adaptation" in slugs("mu lambda")[:10])
# The two prose articles about a "delta" (the delta method; delta coding) come before every page
# that only has the Greek letter in its mathematics.
check("math names do not outrank prose", slugs("delta")[:2] == ["delta-method", "index-compression"])
check("accented Greek, micro sign", parse("ά µ")[0] == ("free", [("term", "alpha", None), ("term", "mu", None)], [], []))
check("a word with a Greek letter is not spelling-corrected", s.search("μsec")["corrected_from"] is None)
check("unindexed script matches nothing", s.search("pagerank AND привет")["total"] == 0
      and s.search("привет")["notes"] == [])

# --- stop words are neutral in Boolean queries, and repairs are reported
check("stop word OR term", set(slugs("the OR pagerank")) == set(slugs("pagerank")) and s.search("the OR pagerank")["notes"])
check("stop word AND term", set(slugs("the AND pagerank")) == set(slugs("pagerank")))
check("NOT stop word matches nothing", s.search("NOT the")["total"] == 0)
check("dangling AND reported", any("AND" in n for n in s.search("paper AND")["notes"]))

# --- a title that holds every query word ranks first
check("bm25 -> Okapi BM25", slugs("bm25")[:1] == ["okapi-bm25"])

# --- a decimal or version number is one term: "Opus 4.5" is not "Opus 4 ... 5"
from app.search import tokens
check("decimal token", tokens("Claude Opus 4.5, in 2026.") == ["claude", "opus", "4.5", "in", "2026"])
check("letters NFKD keeps whole", tokens("Straße STRASSE łódź Ærø Þór") == ["strasse", "strasse", "lodz", "aero", "thor"])

# --- matching semantics
all_bm25 = set(slugs("bm25"))
check("exclusion removes", "bm25f" in all_bm25 and "bm25f" not in slugs("bm25 -bm25f"))
phrase = [s._stems("inverted"), s._stems("index")]
docnum = {x["slug"]: i for i, x in enumerate(s.docs)}
hits = slugs('"inverted index"')
check("phrase is required", hits and all(s._phrase_ok(phrase, docnum[d]) for d in hits))
check("phrase is narrower", set(slugs('"inverted index"', limit=10_000)) < set(slugs("inverted index", limit=10_000)))  # whole lists: a top 100 can differ
check("title field", slugs("title:pagerank") == ["pagerank"])
check("prefix", {"web-crawling", "what-a-web-crawler-does", "crawler-architecture"} <= set(slugs("title:crawl*")))
both = set(slugs("stemming")) & set(slugs("lemmatization"))
check("AND is intersection", set(slugs("stemming AND lemmatization")) == both)
check("OR is union", set(slugs("stemming OR lemmatization")) == set(slugs("stemming")) | set(slugs("lemmatization")))
check("NOT", "porter-stemmer" not in slugs("stemming AND NOT porter"))
check("stop words only", s.search("the of and")["total"] == 0)
check("accent folding", s.search("Schütze")["total"] == s.search("schutze")["total"] > 0)
check("query folds as pages do", s.search("Straße")["total"] == s.search("strasse")["total"])

# --- spelling
r = s.search("Porter stemer")
check("unknown word auto-corrected", r["corrected_from"] == "Porter stemer" and r["hits"][0]["slug"] == "porter-stemmer")
check("exact turns correction off", s.search("Porter stemer", correct=False)["corrected_from"] is None)
check("rare word gets suggestion", s.search("retreival")["suggestion"] == "retrieval")
check("split suggestion", s.search("hillclimbing")["suggestion"] == "hill climbing")
check("pagernak", slugs("pagernak")[:1] == ["pagerank"])
check("known word untouched", s.search("pagerank")["suggestion"] is None)

# --- grouping for display: landing pages under their listed pages (ranking unchanged)
from app.search import collection_members, group_hits
toy = [{"slug": "hub", "type": "topic", "links": {"a", "b", "other-hub", "missing"}},
       {"slug": "a"}, {"slug": "b"}, {"slug": "c", "parent": "hub"}, {"slug": "d"},
       {"slug": "other-hub", "type": "topic", "links": {"d"}},
       {"slug": "empty-hub", "type": "topic", "links": set()},
       {"slug": "e", "parent": "a"}]         # parent: names a page that is not a landing page
HUB, A, B, C, D, OTHER, EMPTY, E = range(8)
m = collection_members(toy)
check("members: links and parent:", m[HUB] == {A, B, C})
check("members: no landing page, no unknown slug", OTHER not in m[HUB] and m[OTHER] == {D} and m[EMPTY] == set())
check("members: only landing pages have them", set(m) == {HUB, OTHER, EMPTY})
check("group: landing page above its pages folds under the first",
      group_hits([HUB, D, B, A], m) == [(D, []), (B, [(HUB, 1)]), (A, [])])
check("group: landing page below its page", group_hits([C, HUB], m) == [(C, [(HUB, 0)])])
check("group: landing page alone stays a result", group_hits([HUB, D, E], m) == [(HUB, []), (D, []), (E, [])])
check("group: empty landing page stays", group_hits([EMPTY, A], m) == [(EMPTY, []), (A, [])])
check("group: two landing pages on one article, in rank order",
      group_hits([OTHER, HUB, D], {**m, HUB: {A, D}}) == [(D, [(OTHER, 0), (HUB, 0)])])
check("group: landing pages never fold under each other", group_hits([HUB, OTHER], m) == [(HUB, []), (OTHER, [])])
check("group: a kept landing page (title match) stays a result",
      group_hits([HUB, A, B], m, keep={HUB}) == [(HUB, []), (A, []), (B, [])])
check("group: keep has no effect on other pages", group_hits([A, HUB], m, keep={A}) == [(A, [(HUB, 0)])])
check("group: no landing pages, unchanged", group_hits([A, B, C], m) == [(A, []), (B, []), (C, [])])
check("group: every input doc appears once", sorted([d for d, ins in group_hits([HUB, A, OTHER, D, B], m)]
      + [c for _, ins in group_hits([HUB, A, OTHER, D, B], m) for c, _ in ins]) == sorted([HUB, A, OTHER, D, B]))
# On the site: the library hub is shown under a reading note, ranking untouched.
q = "reward hacking generalize deception evaluator manipulation misaligned behavior"
r = s.search(q)
g = s.group(r)
check("site: hub ranks in the top 20", "anthropic-research" in [h["slug"] for h in r["hits"]])
check("site: hub folded under a listed note", "anthropic-research" not in [x["hit"]["slug"] for x in g]
      and any(c["hit"]["slug"] == "anthropic-research" for x in g for c in x["in"]))
check("site: grouping keeps rank order", [x["hit"]["slug"] for x in g]
      == [h["slug"] for h in r["hits"] if h["slug"] not in {c["hit"]["slug"] for x in g for c in x["in"]}])
check("site: a landing page searched by its title stays a result",
      [x["hit"]["slug"] for x in s.group(s.search("web crawling"))][:1] == ["web-crawling"])
check("site: every landing page member list is real",
      all(s.docs[c]["type"] == "topic" and all(s.docs[d]["type"] != "topic" for d in ms) for c, ms in s.members.items()))

# --- pages of results, the section filter, and limits on what a request can cost
import re
import time
from app import app
from app.search import MAX_SPELLING_LOOKUPS, stem
client = app.test_client()
first, second = s.search("claude", limit=20), s.search("claude", limit=20, offset=20)
check("pages: the second page continues the first", first["total"] > 40 and len(second["hits"]) == 20
      and second["offset"] == 20 and not {h["slug"] for h in first["hits"]} & {h["slug"] for h in second["hits"]}
      and [h["slug"] for h in first["hits"] + second["hits"]] == slugs("claude")[:40])
html = client.get("/search?q=claude&page=2").get_data(as_text=True)
# /search pages through the full results (hybrid where loaded), so page 2 is compared with that ranking, not BM25F's.
full1, full2 = searcher.search("claude", limit=20), searcher.search("claude", limit=20, offset=20)
check("pages: page 2 is served and links both ways", "Page 2 of" in html and 'rel="prev" href="/search?q=claude"' in html
      and 'rel="next" href="/search?q=claude&amp;page=3"' in html and full2["hits"][0]["url"] in html
      and full1["hits"][0]["url"] + '"' not in html.split('<ol class="search-results">')[1].split("</ol>")[0])
last = client.get("/search?q=claude&page=9999").get_data(as_text=True)
m = re.search(r"Page (\d+) of (\d+)<", last)
check("pages: a page past the end shows the last one", m is not None and m.group(1) == m.group(2) and 'rel="next"' not in last)
check("pages: one page of results has no pager", "search-pages" not in client.get("/search?q=pagerank+damping").get_data(as_text=True)
      or s.search("pagerank damping")["total"] > 20)
html = client.get("/search?q=claude&section=library&page=2").get_data(as_text=True)
check("pages: an old section= is ignored, not carried", 'href="/search?q=claude&amp;page=3"' in html and "section=" not in html)
html = client.get("/search?q=porter+stemer&section=wiki").get_data(as_text=True)
check("correction links without a section", 'href="/search?q=Porter+stemmer"' in html.replace("porter", "Porter")
      and "exact=1" in html and "section=" not in html)
html = client.get("/search?q=retreival&section=wiki").get_data(as_text=True)
check("did-you-mean without a section", 'href="/search?q=retrieval"' in html)
check("a word written as a field is not corrected", s.search("foo:bar")["corrected_from"] is None
      and s.suggest("foo:bar") == (None, False))
junk = " ".join("zq%dxw" % i + "vkj" for i in range(25))[:200]
calls = []
real = s._nearest
s._nearest = lambda *a, **k: calls.append(1) or real(*a, **k)
t0 = time.perf_counter()
s.search(junk)
s._nearest = real
check("spelling lookups are capped per query", 0 < len(calls) <= MAX_SPELLING_LOOKUPS)
check("the stem cache is bounded", stem.cache_info().maxsize is not None and stem.cache_info().currsize < stem.cache_info().maxsize / 2)

# --- every article is first for its own title, in BM25F and in the site's full (hybrid) results
for a in wiki.all():
    if slugs(a["title"])[:1] != [a["slug"]]:
        failures.append("title: " + a["slug"])
    if [h["slug"] for h in searcher.search(a["title"], limit=1)["hits"]] != [a["slug"]]:
        failures.append("title (hybrid): " + a["slug"])
print("full results:", "hybrid" if searcher.hybrid else "BM25F alone")

print(f"{s.N} articles; {len(failures)} failures")
for f in failures:
    print("  FAIL", f)
sys.exit(1 if failures else 0)
