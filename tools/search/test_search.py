"""Behavior tests for the site search query language and spelling correction.
Run from the repository root: python tools/search/test_search.py
Runs in CI (.github/workflows/main_omniverse.yml); needs only the production packages."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.query import parse
from app.routes import search_index as s, wiki

failures = []


def check(name, cond):
    if not cond:
        failures.append(name)


def slugs(q, **kw):
    return [h["slug"] for h in s.search(q, limit=100, **kw)["hits"]]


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
check("math names do not outrank prose", slugs("delta")[:1] == ["index-compression"])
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

# --- matching semantics
all_bm25 = set(slugs("bm25"))
check("exclusion removes", "bm25f" in all_bm25 and "bm25f" not in slugs("bm25 -bm25f"))
phrase = [s._stems("inverted"), s._stems("index")]
docnum = {x["slug"]: i for i, x in enumerate(s.docs)}
hits = slugs('"inverted index"')
check("phrase is required", hits and all(s._phrase_ok(phrase, docnum[d]) for d in hits))
check("phrase is narrower", set(hits) < set(slugs("inverted index")))
check("title field", slugs("title:pagerank") == ["pagerank"])
check("prefix", {"web-crawling", "what-a-web-crawler-does", "crawler-architecture"} <= set(slugs("title:crawl*")))
both = set(slugs("stemming")) & set(slugs("lemmatization"))
check("AND is intersection", set(slugs("stemming AND lemmatization")) == both)
check("OR is union", set(slugs("stemming OR lemmatization")) == set(slugs("stemming")) | set(slugs("lemmatization")))
check("NOT", "porter-stemmer" not in slugs("stemming AND NOT porter"))
check("stop words only", s.search("the of and")["total"] == 0)
check("accent folding", s.search("Schütze")["total"] == s.search("schutze")["total"] > 0)

# --- spelling
r = s.search("Porter stemer")
check("unknown word auto-corrected", r["corrected_from"] == "Porter stemer" and r["hits"][0]["slug"] == "porter-stemmer")
check("exact turns correction off", s.search("Porter stemer", correct=False)["corrected_from"] is None)
check("rare word gets suggestion", s.search("retreival")["suggestion"] == "retrieval")
check("split suggestion", s.search("kmeans")["suggestion"] == "k means")
check("pagernak", slugs("pagernak")[:1] == ["pagerank"])
check("known word untouched", s.search("pagerank")["suggestion"] is None)

# --- every article is first for its own title
for a in wiki.all():
    if slugs(a["title"])[:1] != [a["slug"]]:
        failures.append("title: " + a["slug"])

print(f"{s.N} articles; {len(failures)} failures")
for f in failures:
    print("  FAIL", f)
sys.exit(1 if failures else 0)
