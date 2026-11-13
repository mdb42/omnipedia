"""Check that the browser's instant results rank like the server.

Exports the index, runs app/static/js/search-core.js under Node on a set of
queries, and compares with SearchIndex.search on the same query, where text
being typed corresponds to the server query `words lastword*`. Every article
title, cut off at several lengths, is used as a query, plus the known-item
queries in queries.tsv. Requires Node; runs in CI.
"""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1].parent
sys.path.insert(0, str(ROOT))
from app.routes import search_index as s, wiki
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
queries = sorted(q for q in queries if q.strip())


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
    js = json.loads(subprocess.run([node, str(ROOT / "tools/search/parity.js"), ip, qp],
                                   capture_output=True, text=True, encoding="utf-8", check=True).stdout)

bad = []
for q in queries:
    # A deep list, so that near-tied candidates just past the top 8 still have
    # their server scores for the near-tie comparison below.
    py = s.search(server_query(q), limit=500, correct=False)["hits"]
    py_slugs = [h["slug"] for h in py if h["score"] > 0][:8]
    js_slugs = [slug for slug, _ in js[q]]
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
    print(f"      browser {[(x, round(dict(js[q])[x], 3)) for x in b]}")
sys.exit(1 if bad else 0)
