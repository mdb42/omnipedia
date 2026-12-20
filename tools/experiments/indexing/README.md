# Indexing experiments

Scripts behind the numbers in the Text Processing and Indexing wiki articles (term-statistics,
inverted-index, index-construction, index-compression, spelling-correction,
building-an-indexing-pipeline). Local only; `tools/` is not deployed.

Setup (once): `pip install nltk numpy`, then download NLTK's `reuters` corpus (and `punkt_tab`
for pipeline_checks.py) and set NLTK_DATA_DIR to the directory that holds `corpora/reuters`.

    python codes.py                 # self-test of the gap, VB, gamma and delta codes
    python reuters_laws.py          # Zipf and Heaps fits, spectrum, shuffled and i.i.d. Zipf simulations (30 seeds)
    python toy_index.py             # four Arctic sentences: index, binary search, BSBI, SPIMI, MapReduce traces
    python reuters_construction.py  # SPIMI block dictionaries; auxiliary vs logarithmic merge cost
    python reuters_compression.py   # postings sizes, df bands, docID shuffling (30 seeds)
    python dictionary_compression.py  # dictionary-compression: layouts, front-coded blocks, Exercise 5.2
    python compression_examples.py  # palladium and oil encoded bit by bit (PYTHONIOENCODING=utf-8 on Windows)
    python spelling.py              # edit-distance tables, bigram candidates on the Reuters vocabulary, noisy channel
    python pipeline_checks.py       # the plain indexer's filter, double stemming, and index memory on Reuters

`reuters_data.py` is not run on its own: it is the shared loader (Reuters in docID order, letters-only
tokens) that the Reuters scripts above import.

Figure scripts are in tools/figures/ (term-statistics.py, inverted-index.py, index-construction.py,
index-compression.py, spelling-correction.py) and import these modules.
