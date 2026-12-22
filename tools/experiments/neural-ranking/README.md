# Neural ranking and hybrid retrieval experiments

Scripts behind the numbers in the part Neural Ranking and Hybrid Retrieval (`neural-ranking-and-hybrid-retrieval`)
and its six pages: Cross-Encoder Re-ranking, Multi-Stage Ranking, Late Interaction and ColBERT, Learned Sparse
Retrieval, Hybrid Retrieval and Result Diversification, one script each. Local only; `tools/` is not deployed.

The scripts reuse the bi-encoder and data of the part Text Embeddings and Dense Retrieval
(`tools/experiments/dense/encode.py`: the pinned `sentence-transformers/all-MiniLM-L6-v2`, Cranfield, and this site's
11,264 passages from the snapshot at commit 643484d) and add one pinned cross-encoder, in `xenc.py`:
`cross-encoder/ms-marco-MiniLM-L6-v2` at revision `233902d25c440f23af6f7d6e94d2946bac0bee0a`
(weights SHA-256 `821d1aa6...aeb0ae`), the checkpoint that Hard Negatives and Distillation used as its teacher.
Weights, vectors and cross-encoder scores are cached in `<system temp>/dense-retrieval-cache/` and never committed.

Each page script asserts every number it computes against its own page. A number that one page quotes from another
page's results is asserted by the script that computes it, against the quoting page (the line "cross-page checks
passed: N" before the final summary).

Scripts need the repository environment (PyTorch CPU, sentence-transformers, ir_datasets):
`c:\Dropbox\omniverse-web\.venv\Scripts\python.exe`. Run them from this directory.

    python xenc.py                                  # (module) the pinned cross-encoder with a per-pair score cache;
                                                    # run it to download the model and print its parameter count
    python nr_common.py                             # (module, nothing to run) Cranfield runs (BM25, dense), the site's
                                                    # BM25F top pages with their passages, cross-encoder scoring of both,
                                                    # metrics and paired tests (from dense/siteruns.py), page checks
    python cross-encoder-reranking.py               # cross-encoder-reranking: the input, the pointwise loss and its
                                                    # gradient in exact arithmetic, parameter and operation counts,
                                                    # timings, BM25 top 50 re-ranked on Cranfield, BM25F top 20 re-ranked
                                                    # on the site (topical and known-item), MaxP against FirstP;
                                                    # writes data/cross-encoder-reranking.json. About 1.5 minutes with
                                                    # a warm cache; scoring the 34,755 Cranfield and 23,851 site pairs
                                                    # from cold took about 2 hours on four threads of a loaded machine
    python multi-stage-ranking.py                   # multi-stage-ranking: the recall ceiling and the oracle ceiling of
                                                    # nDCG@10 by depth, depth against cost on Cranfield, three-stage
                                                    # cascades (BM25, bi-encoder, cross-encoder), BM25 score kept, depth
                                                    # and passages per page on the site, duoBERT and sliding-window
                                                    # arithmetic (window theorem simulated, seeds 0..29); writes
                                                    # data/multi-stage-ranking.json; about 1.5 minutes (warm cache)
    python result-diversification.py                # result-diversification: MMR traced, coverage objectives, the
                                                    # greedy bound checked by enumeration, MMR on passages of the site's
                                                    # pages for a five-passage context, the page-cap rule; writes
                                                    # data/result-diversification.json; about 30 s (warm cache)
    python ../../figures/multi-stage-ranking.py     # (system Python, matplotlib) figure ceilings.svg from the JSON above

    python lsr_models.py                            # (module; run it to download and cache) two more pinned models:
                                                    # colbert-ir/colbertv2.0 at c1e84128e85ef755c096a95bdb06b47793b13acf
                                                    # (our transcription of the reference encoder, ColBERT repo commit
                                                    # cc4f3dc) and naver/splade-cocondenser-ensembledistil at
                                                    # 49cf4c7b0db5b870a401ddf5e2669993ef3699c7; cached Cranfield encodings
                                                    # (ColBERT 10 minutes, SPLADE 13 minutes on a loaded machine)
    python nr2common.py                             # (module) BM25 scores, dense scores, measures and paired tests for the
                                                    # three scripts below
    python fusion.py                                # (module, NumPy only) exact step functions of a convex combination in
                                                    # its weight: dominance filter, crossing weights, means over queries
    python sitedense.py                             # (module) the dense retriever on the CURRENT site pages, for the
                                                    # rankers dense-minilm and hybrid-rrf in tools/search/eval/rankers.py
    python late-interaction-and-colbert.py          # late-interaction-and-colbert: MaxSim by hand on query 185, exhaustive
                                                    # ColBERTv2 on Cranfield, query-time variants, 512-position documents,
                                                    # MiniLM token MaxSim, residual compression as the released code does it
                                                    # (unit centroids, dot-product assignment, renormalized reconstructions)
                                                    # over 30 k-means seeds (fill first: --kmeans 0 30, about 25 s per seed);
                                                    # about 10 minutes; writes data/late-interaction-and-colbert.json
    python learned-sparse-retrieval.py              # learned-sparse-retrieval: SPLADE on Cranfield through an inverted
                                                    # index, expansion measured and masked, the FLOPS identity in exact
                                                    # arithmetic, quantized impacts, DeepCT's query term recall; about 1
                                                    # minute after the encodings exist; writes data/learned-sparse-retrieval.json
    python hybrid-retrieval.py [--site]             # hybrid-retrieval: overlap, RRF, CombSUM/MNZ, exact interpolation
                                                    # analysis with cross-validation and oracle on Cranfield (about 1 minute);
                                                    # --site adds the pages of commit 5abda21 (rebuilt from git) through the rankers: the judged
                                                    # topical comparison (evaluate.py's measures and bootstrap), known items,
                                                    # overlap (about 2 minutes); writes data/hybrid-retrieval.json

