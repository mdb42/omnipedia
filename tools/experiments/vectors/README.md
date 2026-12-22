# Vector Search experiments

Scripts for the library's Vector Search pages (the overview `app/content/library/vector-search.md` and the
seven articles it lists). Every index is
implemented in NumPy from the paper that introduced it. Nothing large is committed: the vector set and
its ground truth are cached in `<system temp>/vector-search-cache/` and re-created on demand.

## Shared data

- `vecdata.py`: the dataset, query set, exact ground truth and recall definition. GloVe word
  vectors (Wikipedia 2014 + Gigaword 5, 400,000 words, 100 dimensions; Public Domain Dedication and
  License), the gensim-data file `glove-wiki-gigaword-100.gz` checked by SHA-256, scaled to unit
  length; 1,000 queries removed from the base (seed 20261117); 399,000 base vectors; the 100 exact
  nearest neighbors of every query. `import vecdata` before NumPy (it caps BLAS threads at 4), then
  `vecdata.dataset()` or `vecdata.dataset(n_base=100000)`. Run the file to build the caches and
  self-check. NumPy only; the ground truth is identical under the system Python and the `.venv`.
- `vsx.py`: exact medians and quartiles over the 30 seeds, half-up rounding, the page checker (`chk`),
  and the two small real sets (Cranfield and this site's passages, through
  `tools/experiments/dense/encode.py`, which needs the `.venv`).

Recall@k everywhere is `vecdata.recall_at_k`: the share of the true k nearest among the first k
returned, mean over the 1,000 queries, denominator always k. The machine-independent cost is the
number of full-dimensional distance computations per query (`index.dist_comps`).

## Index modules (common interface: `build(vectors, **params)`, `index.search(queries, k, **params)`, `index.dist_comps`, `index.nbytes()`, `index.stores_vectors`)

- `kdtree.py`: the optimized k-d tree of Friedman, Bentley and Finkel (1977); exact search, or stopped
  after a number of leaves. Run it for its self-checks.
- `lsh.py`: random-hyperplane locality-sensitive hashing (Charikar 2002; tables as in Har-Peled, Indyk
  and Motwani 2012). Hash bits are exact signs (float64 products, `math.fsum` near zero), so the
  tables do not depend on the BLAS library or its thread count. Run it for its self-checks.

## Article scripts (run with the `.venv` Python from the repository root; each asserts every number its page shows)

Where another page of Vector Search quotes a number from a script's results, the script that computes it
also asserts it in its sentence on that page (rounded as shown there) and prints `cross-page checks passed: N`
before its final line.

- `nearest-neighbor-search-in-high-dimensions.py`: the full scan, the k-d tree on uniform data and on
  the real sets, distance concentration (uniform data, real embeddings), the Johnson-Lindenstrauss
  lemma (tail bounds, a synthetic set, GloVe projected). `--reuse` reads the slow parts from
  `data/nearest-neighbor-search-in-high-dimensions.json`.
- `locality-sensitive-hashing.py`: bit agreement and banding on 200,000 pairs, the index over a grid of
  r and b with 30 seeds against the values predicted from the angles, the small sets, the construction
  of the query-time theorem on 100,000 vectors, the Euclidean family. `--reuse` reads the slow parts
  from `data/locality-sensitive-hashing.json`.

Figures: `tools/figures/nearest-neighbor-search-in-high-dimensions.py` and
`tools/figures/locality-sensitive-hashing.py` (system Python, matplotlib) read the JSON files in `data/`.

## Inverted files, product quantization, benchmarking

- `ivf.py`: Lloyd's k-means (seeds are random training vectors, an empty cluster keeps its centroid) and
  the inverted file index with uncompressed lists (IVF-Flat), after section IV of Jegou, Douze and
  Schmid (2011). `recall_by_probes` gives recall for every number of probed cells from the cell ranks.
- `pq.py`: product quantization after the same paper (codebooks, codes, asymmetric and symmetric
  distance computation with lookup tables, exhaustive search with optional exact re-ranking, IVFADC on
  residuals) and optimized product quantization after Ge, He, Ke and Sun (2013) (orthogonal Procrustes
  step, non-parametric alternation, eigenvalue allocation).
- `inverted-file-indexes-for-vectors.py`: the six documents on a line of the page `cluster-hypothesis`
  (its worked problem 2) read as an index, the cost model, GloVe with K = 158, 632 and 2,528 cells
  and with 632 random leaders (30 seeds each), the two traced queries, the bisector certificate, and
  Cranfield's dense vectors (needs the `.venv` for that part). A full run resumes from `data/inverted-file-indexes-for-vectors.json`;
  `--check` (either Python) only checks the page against it.
- `product-quantization.py`: the eight-vector example in exact arithmetic, then `--part main` (399,000
  vectors, M = 10, k* = 256), `--part sweep` and `--part opq` (50,000 vectors), 30 seeds each, saved to
  `data/product-quantization.json`; with no part it checks the page.
- `benchmarking-vector-indexes.py`: every index of these pages on 5,000 and 50,000 GloVe vectors
  (`--part n5000`, `--part n50000`; HNSW counts are read from `data/hnsw-runs-*.json`), IVF on the two
  small real sets (`--part small`, `.venv`), wall-clock scan against IVF (`--part timing`); with no part
  it checks the page against `data/benchmarking-vector-indexes.json`.

Figures: `tools/figures/inverted-file-indexes-for-vectors.py`, `tools/figures/product-quantization.py`
(its points come from `product-quantization.py --part extra`) and
`tools/figures/benchmarking-vector-indexes.py` (system Python) read the JSON files in `data/`.
`benchmarking-vector-indexes.py --part timing` appends one session of nine alternating rounds per run;
`--part lsh` recomputes the LSH rows with the current `lsh.py`.

## HNSW, on disk and with filters

- `hnsw.py`: Hierarchical Navigable Small World graphs from Algorithms 1 to 5 of Malkov and Yashunin
  (2020), with both neighbor selections and the common index interface; `save` / `load` for the graph.
- `hnsw_check.py`: asserts that `hnsw.py` and a literal set-based transcription of the listings build
  the same graphs and return the same answers in 405 configurations (about two minutes).
- `hnsw_runs.py <config>`: the seeded builds (30 seeds; 5,000 GloVe vectors, 1,000 queries; a synthetic
  clustered set; one 50,000-vector build), integer counts per seed in `data/hnsw-runs-<config>.json`,
  resumable; `--check <config> <seed>` rebuilds one seed and compares. The `base` graphs go to the temp
  cache for `filters_runs.py`.
- `hnsw_article.py`: the article `hnsw`: levels, the twelve-point traces, the demo's data and tests,
  the tables from the seeded runs, the worked problems; asserts every number against the page
  (`--no-rebuild` skips rebuilding seed 0). `node hnsw_demo_test.js` then checks the search in
  `app/static/wiki/demos/hnsw-search.js` against `hnsw.py` on 4,000 searches.
- `filters_runs.py`: filtered search six ways, DiskANN's beam search and anisotropic vector
  quantization on 5,000 GloVe vectors, 100 queries, 30 seeds -> `data/filters-runs.json` (resumable;
  `--check <seed>`).
- `vector-search-on-disk-and-with-filters.py`: the article of that name: RobustPrune and the
  convergence proposition checked, the anisotropic loss checked numerically, tables from
  `filters_runs.py` (seed 0 recomputed and compared with its stored record; `--no-rebuild` skips that),
  the filtered example of the opening (query "epidemic"), the worked problems; asserts every number
  against the page.

Figures: `tools/figures/hnsw.py` and `tools/figures/vector-search-on-disk-and-with-filters.py`.
