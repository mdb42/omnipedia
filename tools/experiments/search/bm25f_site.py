"""BM25F on this site's own search index (app/search.py), for the bm25f article.

- the parameters and the average field lengths of the live index, and the k1 rescaling rule of
  Robertson and Zaragoza (2009, eq. 5.1) applied to them;
- a full trace of one query: each field's frequency, length and normalizer B_f, the pseudo
  frequency, BM25F's term score, and what per-field summing would give instead;
- the known-item queries of tools/search/queries.tsv ranked by three scoring functions (BM25F as
  deployed, per-field BM25 scores summed with the same weights, and BM25 on the fields
  concatenated into one), with the title-match rule of SearchIndex.search switched off so that only
  the scoring function differs.

The index is rebuilt from the current articles, so the numbers move as the wiki changes.
Run from the repository root with the project's virtual environment:
    .venv/Scripts/python.exe tools/experiments/search/bm25f_site.py [query]
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
import app.search as S  # noqa: E402
from app.routes import wiki  # noqa: E402

index = S.SearchIndex(wiki.all())
F = S.FIELDS


def norm(f, doc):
    return 1 - S.B[f] + S.B[f] * index.length[f][doc] / index.avg[f]


def bm25f_term(t, doc):
    return index._bm25f([t], doc)


def perfield_term(t, doc):
    """Per-field BM25 (same idf, k1, b_f), multiplied by the field weight and summed."""
    fp = index.postings.get(t, {}).get(doc, {})
    s = 0.0
    for f, p in fp.items():
        x = len(p) / norm(f, doc)
        s += S.WEIGHTS[f] * index.idf(t) * x / (S.K1 + x)
    return s


def concat_term(t, doc, b=0.5):
    """Plain BM25 on the four fields joined into one text (weights 1, one length)."""
    fp = index.postings.get(t, {}).get(doc, {})
    tf = sum(len(p) for p in fp.values())
    if not tf:
        return 0.0
    L = sum(index.length[f][doc] for f in F)
    avg = sum(index.avg[f] for f in F)
    x = tf / (1 - b + b * L / avg)
    return index.idf(t) * x / (S.K1 + x)


def ranking(scorer, query):
    tree, _ = S.parse_query(query)
    terms = list(dict.fromkeys(index.positive_terms(tree))) if tree else []
    docs = index.match(tree)
    res = sorted(((sum(scorer(t, d) for t in terms), d) for d in docs),
                 key=lambda x: (-x[0], index.docs[x[1]]['title'].lower()))
    return [index.docs[d]['slug'] for _, d in res], terms


def trace(query, top=6):
    slugs, terms = ranking(lambda t, d: bm25f_term(t, d), query)
    print(f"\nquery {query!r} -> terms {terms}")
    for t in terms:
        print(f"  {t}: df {index.df.get(t)} idf {index.idf(t):.4f}")
    by_slug = {d['slug']: i for i, d in enumerate(index.docs)}
    for slug in slugs[:top]:
        d = by_slug[slug]
        print(f"  {slug}: BM25F {sum(bm25f_term(t, d) for t in terms):.4f}  per-field sum "
              f"{sum(perfield_term(t, d) for t in terms):.4f}  concatenated {sum(concat_term(t, d) for t in terms):.4f}")
        for t in terms:
            fp = index.postings.get(t, {}).get(d, {})
            parts = []
            pseudo = 0.0
            for f in F:
                tf = len(fp.get(f, []))
                B = norm(f, d)
                pseudo += S.WEIGHTS[f] * tf / B
                parts.append(f"{f} tf {tf} len {index.length[f][d]} B {B:.3f} -> {S.WEIGHTS[f] * tf / B:.3f}")
            print(f"     {t}: " + "; ".join(parts))
            print(f"        pseudo tf {pseudo:.3f}  saturation {pseudo / (S.K1 + pseudo):.4f}  "
                  f"term score {bm25f_term(t, d):.4f}  per-field {perfield_term(t, d):.4f}")
    for name, sc in (("per-field sum", perfield_term), ("concatenated", concat_term)):
        print(f"  top 5 by {name}: {ranking(sc, query)[0][:5]}")
    print(f"  top 5 by BM25F: {slugs[:5]}")


def known_items():
    rows = [l.split("\t") for l in (ROOT / "tools/search/queries.tsv").read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")]
    for name, sc in (("BM25F (deployed)", bm25f_term), ("per-field BM25 summed", perfield_term),
                     ("BM25, fields concatenated", concat_term)):
        rr, s1, misses = [], 0, []
        for q, target in rows:
            slugs = ranking(sc, q)[0]
            r = slugs.index(target) + 1 if target in slugs else None
            rr.append(1 / r if r else 0)
            s1 += r == 1
            if r != 1:
                misses.append((q, r, slugs[0] if slugs else None))
        print(f"{name:28s} MRR {sum(rr) / len(rr):.3f}  first {s1}/{len(rows)}")
        for m in misses:
            print("     miss", m)


if __name__ == "__main__":
    print("articles", index.N, "weights", S.WEIGHTS, "b", S.B, "k1", S.K1)
    print("average field lengths (tokens, stop words counted):", {f: round(index.avg[f], 1) for f in F})
    sv = sum(S.WEIGHTS[f] * index.avg[f] for f in F)
    sa = sum(index.avg[f] for f in F)
    print(f"weighted average length {sv:.1f} / unweighted {sa:.1f} = {sv / sa:.3f}; "
          f"eq. 5.1 suggests k1 about {S.K1 * sv / sa:.2f} if BM25's k1 were {S.K1}")
    trace("pagerank")
    query = sys.argv[1] if len(sys.argv) > 1 else "watch a web page for changes"
    trace(query)
    known_items()
    # per-term contributions for the figure in tools/figures/bm25f.py
    import json
    slugs, terms = ranking(bm25f_term, query)
    by_slug = {d['slug']: i for i, d in enumerate(index.docs)}
    pick = list(dict.fromkeys(slugs[:1] + ranking(perfield_term, query)[0][:1]))
    data = {"query": query, "terms": terms, "docs": {}}
    for slug in pick:
        d = by_slug[slug]
        data["docs"][slug] = {"bm25f": [round(bm25f_term(t, d), 4) for t in terms],
                              "perfield": [round(perfield_term(t, d), 4) for t in terms]}
    out = Path(__file__).resolve().parent / "data"
    out.mkdir(exist_ok=True)
    (out / "bm25f_site.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
