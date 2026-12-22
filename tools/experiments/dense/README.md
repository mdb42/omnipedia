# Dense retrieval experiments

Scripts behind the numbers in the articles of the part Text Embeddings and Dense Retrieval
(`text-embeddings-and-dense-retrieval`). Local only; `tools/` is not deployed.

One pretrained bi-encoder serves every article of the part, pinned in `encode.py`:
`sentence-transformers/all-MiniLM-L6-v2` at revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`
(384 dimensions, unit-length output, 256 word pieces). Its weights and every vector are cached in
`<system temp>/dense-retrieval-cache/` and never committed; see the docstring of `encode.py`.

Scripts that use the encoder need the repository environment (PyTorch CPU, sentence-transformers,
ir_datasets): `c:\Dropbox\omniverse-web\.venv\Scripts\python.exe`. Run them from this directory.

    python encode.py              # shared module; run it to download the model and build every vector cache
                                  # (Cranfield: 1,400 documents and 225 queries; this site: 11,264 passages of 679
                                  # pages and the 60 topical queries). About 10 minutes the first time, seconds after.
    python encode.py --snapshot   # rewrite data/site_snapshot.json (the fixed list of pages the passages come from)

Add one line per script below.

    python siteruns.py                              # (module, nothing to run) helpers of the three scripts below: the site's
                                                    # BM25F index on the snapshot, page ranking by best passage, known-item
                                                    # queries, Cranfield metrics with fsum, bootstrap and randomization tests,
                                                    # and Checks, which ties each number to the string shown on the page
    python hard-negatives-and-distillation.py       # hard-negatives-and-distillation: contrastive loss on query 185, gradient
                                                    # length for random, BM25-mined and encoder-mined negatives (30 seeds x 4
                                                    # queries, cached per seed), false negatives under one label per query, a
                                                    # cross-encoder teacher (cross-encoder/ms-marco-MiniLM-L6-v2 at revision
                                                    # 233902d25c440f23af6f7d6e94d2946bac0bee0a), a linear layer trained on the
                                                    # frozen vectors, Margin-MSE in exact arithmetic; writes data/hard-negatives.json
    python limits-of-single-vector-retrieval.py     # limits-of-single-vector-retrieval: BM25 as a dot product, Gaussian
                                                    # projections (exact t law, the bound of Luan et al., 30 seeds per dimension),
                                                    # the counting bound of Weller et al., crowding, BM25F against the dense run
                                                    # on the known-item and topical queries, a containing-passage test (30 seeds),
                                                    # BEIR's Table 2 retyped; writes data/limits.json
    python evaluating-embedding-models.py           # evaluating-embedding-models: two pinned models (the part's and
                                                    # mixedbread-ai/mxbai-embed-xsmall-v1 at e6ac24e5d6efb8782b59de1647b3ececb4ece94e)
                                                    # on Cranfield and on this site, paired tests, shortened vectors (truncation,
                                                    # principal components, random projection), queries needed; downloads the
                                                    # second model on first use; writes data/evaluating.json
    python brown_sgns.py                            # (module, nothing to run; NumPy and SciPy only, no encoder) Brown corpus
                                                    # word-context pairs with subsampling, PMI and shifted positive PMI, a dense
                                                    # skip-gram negative-sampling trainer, WordSim-353 and SimLex-999 (hash-pinned)
    python word-embeddings.py                       # word-embeddings: gradient check, a three-word corpus maximized exactly,
                                                    # SGNS on the 2,000 most frequent Brown words (30 seeds, cached per seed in the
                                                    # system temp folder; `--train A B` fills seeds A to B in a second process),
                                                    # explicit SPPMI and SVD on 2,000 and 10,000 words; system Python is the
                                                    # reference for the trained numbers; writes data/word-embeddings.json
    python similarity-measures-for-embeddings.py    # similarity-measures-for-embeddings: dot product, cosine and distance on the
                                                    # 10,000 SVD word vectors (deterministic), hubness, the reductions between the
                                                    # three searches, rescaling and centring; writes
                                                    # data/similarity-measures-for-embeddings.json

Set DENSE_DRAFT=1 to make the three scripts report a value that differs from the string the page shows instead of
stopping at it (for drafting only; a normal run asserts every value and that the page shows it).


    python sentence-and-passage-encoders.py         # sentence-and-passage-encoders: query 185 token by token, pooling rules,
                                                    # three pinned networks as retrievers on Cranfield (the part's model, the
                                                    # MiniLM checkpoint it started from, bert-base-uncased), cosine geometry,
                                                    # joined abstracts, exact pooling problems; about 12 minutes the first time
                                                    # (pools every token vector once per network), 3 minutes after
    python dense-passage-retrieval.py               # dense-passage-retrieval: arithmetic on the DPR paper's tables, the dense
                                                    # retriever against BM25 on Cranfield and BM25F on this site (topical and
                                                    # known-item queries), every paired test, fusion, 256 against 512 word
                                                    # pieces; about 5 minutes; writes data/dense-passage-retrieval.json
    python toytrain.py                              # (module and command) the toy contrastive training runs of
                                                    # contrastive-training-for-retrieval: 3 conditions x 30 seeds, about 1.5 hours
                                                    # in all; results kept in data/toytrain.json, which the article's script reads
    python contrastive-training-for-retrieval.py    # contrastive-training-for-retrieval: the three-passage batch in exact
                                                    # arithmetic, gradients checked by finite differences and autograd,
                                                    # temperature, number of negatives (30 seeds), false negatives, the toy runs
