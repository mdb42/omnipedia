"""Check that the browser's instant results rank like the server's BM25F ranking.

The instant results are BM25F alone; the full results page fuses BM25F with a dense
ranking (app/hybrid.py), so the comparison is with the server's lexical path,
searcher.lexical (SearchIndex.search), which is what the site serves with
SEARCH_HYBRID off. tools/search/test_hybrid.py tests the fused ranking.

Exports the index, runs app/static/js/search-core.js under Node on a set of
queries, and compares with SearchIndex.search on the same query, where text
being typed corresponds to the server query `words lastword*`. Every article
title, cut off at several lengths, is used as a query, plus the known-item
queries in queries.tsv. Requires Node; runs in CI.

Also checks that the instant results group topic landing pages with their
listed pages exactly as the results page does (group_hits in app/search.py,
Index.group in search-core.js): on the server's own result lists for these
and longer queries, and on lists built around every landing page.
"""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1].parent
sys.path.insert(0, str(ROOT))
from app.routes import search_index as s, searcher, wiki
from app.search import group_hits
from app.query import strip_possessive

node = shutil.which("node")
if not node:
    sys.exit("node not found")

queries = set()
for a in wiki.all():
    t = a["title"]
    for n in (3, 6, 10, len(t)):
        queries.add(t[:n])
for line in (ROOT / "tools/search/queries.tsv").read_text(encoding="utf-8").splitlines():
    if line.strip() and not line.startswith("#"):
        q = line.split("\t")[0]
        queries.add(q); queries.add(q[:max(3, len(q) // 2)])
# Greek letters, capitals, and words with parentheses inside them.
queries |= {"μ", "μ λ", "Σ", "sigma", "(1+1)-ES", "(μ,λ)-ES", "f(x)", "bm25", "BM25 okapi"}
# Possessives, which both sides drop ("Porter's" is "Porter").
queries |= {"Porter's", "Porter's stemmer", "Schütze's book", "Fisher’s exact test", "Zipf's law"}
# Long topical queries on which a library collection page used to crowd its notes.
REALISTIC = ["reward hacking generalize deception evaluator manipulation misaligned behavior",
             "evaluation awareness model recognizes being tested strategic behavior",
             "causal faithfulness reasoning traces chain of thought hidden cues",
             "automated red teaming jailbreak search human red teams",
             "constitutional classifiers jailbreak adaptive attacks false refusals",
             "detecting hidden objectives interpretability auditing backdoors"]
queries |= set(REALISTIC)
queries = sorted(q for q in queries if q.strip())

# Ranked lists for the grouping check: the server's results pages (top 8 and
# top 20) for every query and landing-page title, and small lists built
# around each landing page.
ranked = {}   # key -> {"docs": ranked docs, "keep": title matches}
for q in queries + [a["title"] for a in wiki.all() if a["type"] == "topic"]:
    for n in (8, 20):
        r = searcher.lexical(q, limit=n, correct=False)
        docs = [h["doc"] for h in r["hits"]]
        ranked[f"{n}:{q}"] = {"docs": docs, "keep": [d for d in docs if s.title_match(r["terms"], d)]}
for c, listed in sorted(s.members.items()):
    m = sorted(listed)
    others = [d for d in s.members if d != c][:2]
    ranked[f"alone:{c}"] = {"docs": [c], "keep": []}
    ranked[f"first:{c}"] = {"docs": [c] + m[:3], "keep": []}
    ranked[f"kept:{c}"] = {"docs": [c] + m[:3], "keep": [c]}
    ranked[f"after:{c}"] = {"docs": m[:1] + [c] + m[1:4], "keep": []}
    ranked[f"mixed:{c}"] = {"docs": others + m[-2:] + [c], "keep": others[:1]}


def server_query(text):
    """Typing 'porter ste' means the server query 'porter ste*': the words as
    typed, with the last one open if it is still being typed."""
    words = re.findall(r"[0-9]+(?:\.[0-9]+)+|[^\W_]+", strip_possessive(text))   # a decimal is one word, as in app/query.py
    if text and text[-1].isalnum() and len(words[-1]) >= 2:
        return " ".join(words[:-1] + [words[-1] + "*"])
    return " ".join(words)


with tempfile.TemporaryDirectory() as tmp:
    ip, qp = os.path.join(tmp, "index.json"), os.path.join(tmp, "queries.json")
    Path(ip).write_text(json.dumps(s.export()), encoding="utf-8")
    Path(qp).write_text(json.dumps(queries), encoding="utf-8")
    rp = os.path.join(tmp, "ranked.json")
    Path(rp).write_text(json.dumps(ranked), encoding="utf-8")
    js = json.loads(subprocess.run([node, str(ROOT / "tools/search/parity.js"), ip, qp, rp],
                                   capture_output=True, text=True, encoding="utf-8", check=True).stdout)

bad, server_terms = [], {}
for q in queries:
    # A deep list, so that near-tied candidates just past the top 8 still have
    # their server scores for the near-tie comparison below.
    res = searcher.lexical(server_query(q), limit=500, correct=False)
    py, server_terms[q] = res["hits"], res["terms"]
    py_slugs = [h["slug"] for h in py if h["score"] > 0][:8]
    js_slugs = [slug for slug, _ in js["results"][q]]
    if py_slugs == js_slugs:
        continue
    # Same ranking up to near-ties: at every position the browser's article has
    # (by the server's score) the same score as the server's article there.
    # Rounding the exported weights can swap results whose scores differ by less.
    py_scores = {h["slug"]: h["score"] for h in py}
    if len(py_slugs) == len(js_slugs) and all(
            abs(py_scores.get(b, -9) - py_scores[a]) < 0.005 for a, b in zip(py_slugs, js_slugs)):
        continue
    bad.append((q, py_slugs, js_slugs, py_scores))

print(f"{len(queries)} typed queries compared; {len(bad)} differ")
for q, a, b, sc in bad[:20]:
    print(f"  {q!r}:")
    print(f"      server  {[(x, sc[x]) for x in a]}")
    print(f"      browser {[(x, round(dict(js['results'][q])[x], 3)) for x in b]}")


def as_list(groups):
    return [[d, [list(x) for x in ins]] for d, ins in groups]


# Grouping: the same ranked list must be grouped identically on both sides.
def py_group(x):
    return as_list(group_hits(x["docs"], s.members, set(x["keep"])))


bad_groups = [k for k, x in ranked.items() if py_group(x) != js["given"][k]]
# And the instant results as the browser shows them, with the server's terms
# for the same typed text deciding which titles match.
num = {d["slug"]: i for i, d in enumerate(s.docs)}
for q in queries:
    js_docs = [num[slug] for slug, _ in js["results"][q]]
    terms = server_terms[q]
    if py_group({"docs": js_docs, "keep": [d for d in js_docs if s.title_match(terms, d)]}) != js["groups"][q]:
        bad_groups.append(q)
folding = sum(1 for x in ranked.values() if len(py_group(x)) < len(x["docs"]))
print(f"{len(ranked)} ranked lists ({folding} fold a landing page) and {len(queries)} instant results "
      f"grouped; {len(bad_groups)} differ")
for k in bad_groups[:20]:
    print(f"  {k!r}")
sys.exit(1 if bad or bad_groups else 0)
