# Knowledge stores experiments

Scripts for the pages under `knowledge-stores-and-memory` (collection `information-retrieval`). Unless a line
says otherwise, run with the system Python (3.13) from the repository root.

<!-- one line per script: name - what it computes - which page it serves -->

- `sitegraph.py` - (module) this site's pages as a knowledge graph, read from a pinned commit with `git cat-file`
  (pages, links, topics, tags, bibliography works and authors; standard library only, also runs under 3.11);
  `python sitegraph.py` prints its sizes. Used by every page under `knowledge-stores-and-memory`.
- `knowledge-graphs.py` - every number of `knowledge-graphs` (sizes, schema checks, degrees, graph patterns, path
  queries, completeness, identity, neighborhoods, worked problems); reads `data/link-sample.tsv`, the 40 judged
  unlinked title mentions. About a minute.
- `wn18rr.py` - (module) WN18RR from the ConvE repository at a pinned commit, cached in the temp folder and checked by
  SHA-256.
- `kge.py` - (module) TransE and DistMult in NumPy with hand-written gradients, and filtered, tie-aware link
  prediction measures.
- `kge_runs.py` - the 30-seed training runs of `knowledge-graph-embeddings` on WN18RR and on the site graph, and the
  site graph's two rule baselines, written to `data/kge-*.json` (`data/kge-wn18rr-transe-tuning.json` holds the
  validation grid that chose TransE's settings). About an hour per WN18RR configuration.
- `knowledge-graph-embeddings.py` - every number of `knowledge-graph-embeddings`: medians and quartiles of the recorded
  runs, dataset statistics, one TransE retraining for relation norms, numerical checks of the theorems, worked problems.
- `entity-linking.py` - every number of `entity-linking`: this site's `[[links]]` (pages read through `sitegraph.py` at its
  pinned commit) as gold mentions; 30 seeded splits (test 20%, unknown entities 10%, training 70%); commonness, Milne and
  Witten relatedness, GLOW-style context, the pinned MiniLM bi-encoder of tools/experiments/dense and a dictionary-then-bi-encoder fallback; end-to-end
  bag-of-titles; running example and worked problems; asserts every number on the page. Run with the repository `.venv`
  or the rag-venv (needs `tools/experiments/dense/encode.py` and sentence-transformers); about 5 minutes once the
  mention vectors are cached (about 9 the first time). Writes `data/entity-linking.json`.
- `entity-oriented-search.py` - every number of `entity-oriented-search`: BM25 and BM25F over BEIR's DBpedia-Entity v2
  (Hugging Face `BeIR/dbpedia-entity` @ 557e61a1, qrels @ c81f61ac; 4,635,922 entities; downloaded to
  `<temp>/entity-search-cache/`, SHA-256 checked), tuned on the 67 dev queries, scored on the 400 test queries, paired
  randomization tests (30 seeds). System Python with NumPy. First run about 30 minutes (one pass over the corpus builds
  a postings cache of the query terms), later runs about 17; `--check` checks the page against
  `data/entity-oriented-search.json`, `--example` recomputes only the running example.
- `agentmem.py` - (module) LongMemEval_S cleaned (Hugging Face `xiaowu0162/longmemeval-cleaned` @ 98d7416c, MIT;
  277,383,467 bytes, SHA-256 checked) cached in `<temp>/agent-memory-cache/`. Per-session BM25 terms, exact-match
  words and capitalized-run entities; the site's MiniLM (`app/dense.py`, model files read from `app/content/.dense/`)
  over every turn in 254-piece windows; tie-aware Recall@k, MRR and all-in-top-k.
- `memory-for-language-model-agents.py` - every number of `memory-for-language-model-agents`: exact match, BM25 and
  dense relevance with exponential and ACT-R (power-law) recency, combined by min-max or rank fusion; personalized
  PageRank over entity and nearest-neighbour session graphs, with and without fan normalization; RM3 and a second hop;
  supersession on the knowledge-update questions; 30 seeded 30/70 dev/test splits, sign-flip tests with Holm, and a
  control rerun on the simulated-user sessions only. The design and hypotheses were registered before any full run:
  `prereg/memory-for-language-model-agents.md` (SHA-256 4710fdbc...) and, for the small model that searches its own
  memory, `prereg/memory-for-language-model-agents-q4.md` (68abccb0...); they are kept unchanged. Repository `.venv`
  with `PYTHONIOENCODING=utf-8`; `--check` checks the page against `data/memory-for-language-model-agents.json` and
  `data/memory-for-language-model-agents-q4.json`; `--smoke 20` runs 20 questions. The first run takes about 75
  minutes, almost all of it encoding about 276,000 turn windows on four threads; later runs about 90 seconds; peak
  memory 2.5 GB. `--q4` runs the agent: qwen3-4b-instruct-2507 through `tools/vllm` (start
  `python tools/vllm/run.py serve qwen3-4b-instruct-2507 -- --max-model-len 16384 --gpu-memory-utilization 0.88`
  first) searches and reads each question's sessions, temperature 0; about 50 minutes on the 16 GB card for both arms.
  Episodes are cached in `<temp>/agent-memory-cache/q4-1-<arm>.jsonl`; a rerun reads the cache and needs no server.
- `dsi.py` - (module, and the training commands) a small differentiable search index on Cranfield for
  `generative-retrieval`: `google-t5/t5-small` @ df1b051c, atomic, naive and semantic (hierarchical k-means, k = c = 10,
  over the pinned MiniLM vectors) identifiers, indexing by each abstract's first 32 tokens and five generated queries
  from `doc2query/msmarco-t5-small-v1` @ eb043060 (committed in `data/generated-queries.json.gz`), constrained beam
  search over a trie, exact best-first search, evaluation cached per run. Repository `.venv` or the rag-venv, run from
  this folder with `PYTHONIOENCODING=utf-8`. `python dsi.py train SCHEME qg SEED` (about an hour each on four threads
  of the shared laptop; nine runs: atomic, naive, semantic x seeds 0, 1, 2; `DSI_SAVE_AT=4,8` keeps the checkpoints
  of seed 0's learning curve), `python dsi.py train-d0` (the 1,300-abstract atomic index of the forgetting test),
  `python dsi.py eval SCHEME SEED [EPOCH]`. Weights and runs live in `<temp>/generative-retrieval-cache/`.
- `generative-retrieval.py` - every number of `generative-retrieval` from the cached runs (it never trains a main run):
  identifier statistics, BM25 and dense baselines, the nine runs (medians, quartiles, paired tests), learning curves,
  beam against best-first search, unconstrained decoding, the two short continuations of the forgetting test (trained
  here, about 15 minutes the first time), query 185, worked problems; asserts every value and that the page shows it.
  Same Python as `dsi.py`; about 40 seconds once every evaluation is cached. Writes `data/generative-retrieval.json`.
