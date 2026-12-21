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

The worked examples of the articles need no running site (standard library only, unless noted):

    python crawl_trace.py          # what-a-web-crawler-does: breadth-first crawl of a six-page web with a spider trap
    python frontier_sim.py         # crawler-architecture, crawler-politeness: Mercator frontier trace (matches the demo)
    python host_assignment.py      # distributed-crawling: modular and consistent hashing (30 seeds), gap-encoded adjacency lists
    python nearduplicate_math.py   # near-duplicate-detection: shingles, MinHash (30 seeds), simhash, banding
    python pagerank_math.py        # pagerank: every number on the five-page web (numpy)
    python hits_math.py            # hits: hub and authority iteration, eigenvectors, SVD, SALSA, worked problems (numpy)
    python freshness_math.py       # crawl-freshness: freshness and age, simulation (30 seeds), allocation of visits (numpy, scipy)
    python deepweb_examples.py     # deep-web: query templates and submissions for the form-surfacing example
    python monitor_schedule.py     # monitoring-websites: the check-interval table, with simulated delays (30 seeds)
    python monitor_test.py         # monitoring-websites: monitor.py against a test server on 127.0.0.1 (five runs, script-filled and whitespace cases; requests, beautifulsoup4)
