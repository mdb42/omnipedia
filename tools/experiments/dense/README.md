# Dense retrieval experiments

Scripts behind the numbers in the library unit Text Embeddings and Dense Retrieval
(`text-embeddings-and-dense-retrieval`). Local only; `tools/` is not deployed.

One pretrained bi-encoder serves the whole unit, pinned in `encode.py`:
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

