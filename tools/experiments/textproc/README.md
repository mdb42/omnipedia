# Text processing experiments

Scripts behind the worked examples and figures in the text-processing wiki articles
(document-delineation, tokenization, token-normalization, stop-words,
stemming-and-lemmatization, porter-stemmer, wildcard-queries). Local only; `tools/` is not deployed.

Which Python: the scripts need `nltk` and `regex`. The NLTK numbers on the pages are from NLTK 3.9.1
(the system python here). The repository `.venv` (`c:\Dropbox\omniverse-web\.venv\Scripts\python.exe`)
has NLTK 3.10.4, whose `word_tokenize` gives slightly different counts on Reuters; tokenizers.py holds
the expected counts for both versions and asserts the one that matches the NLTK it runs with.
tokenizers.py imports the site's own tokenizer (`app.search.tokens`) when it is run with the `.venv`,
where the site's dependencies are installed. With any other Python it uses the copy in the script,
which the `.venv` run checks against the original on every Reuters story.

Setup (once):

    python -c "import nltk; [nltk.download(p, download_dir='nltk_data') for p in ['reuters', 'udhr', 'stopwords', 'wordnet', 'omw-1.4', 'words', 'punkt_tab']]"

Run from this directory with NLTK_DATA_DIR pointing at that download:

    python delineation.py     # UTF-8 bit layout, decoding failures, Reuters &lt; entities, n-gram language ID
    python tokenizers.py      # four tokenizers on edge cases and on Reuters; maximum matching
    python normalization.py   # Unicode forms, case folding, asymmetric expansion, Reuters vocabulary by rule
    python stopwords.py       # Reuters top terms, stop-list savings, IDF, example queries
    python stemming.py        # conflation by six methods, WordNet comparison, one sentence through the pipeline
    python porter_trace.py [words]   # Porter (1980) with a step-by-step trace
    python porter_stats.py <outdir>  # checks against app/porter.py and NLTK; step and idempotence statistics
    node porter_js_check.js <outdir>/porter_words.txt   # the demo's JavaScript port against app/porter.py
    python wildcard_queries.py   # wildcard-queries: trees, permuterm and k-gram indexes on 20 terms and on the Reuters vocabulary (seed 790; about 2 minutes)

The figure scripts in `tools/figures/` for these articles import these modules.
