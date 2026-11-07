# Crawling experiments

Scripts behind the numbers in the Web Crawling wiki articles. Local only;
`tools/` is not deployed. They crawl a local copy of this site, never an
outside server. Requires `requests` and `beautifulsoup4` (in requirements-dev.txt).

Start the site locally, from the repository root:

    python -c "from app import app; app.run(port=5057)"

Then, from this directory:

    python sitecrawl.py http://127.0.0.1:5057/   # crawl statistics, PageRank, shingle overlap, conditional GET
    python examples.py                           # robots.txt matching, URL normalization, shingles, PageRank, freshness
    python monitor.py URL [CSS_SELECTOR] [STATE_FILE]   # watch one page for changes

Only point sitecrawl.py or monitor.py at sites you run or are permitted to crawl.
