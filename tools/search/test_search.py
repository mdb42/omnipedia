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
