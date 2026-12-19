"""Figures for the home page's counts and the statistics page (/stats).

Two sources:

* `content_counts` counts the pages the site has loaded (app/wiki.py): articles, units, and articles by listed
  collection. No database; always available. The works cited come from the bibliography app/bibliography.py
  builds at startup, also in memory.
* `Warehouse` keeps figures from the Azure SQL warehouse (tools/db): recently changed pages, review
  coverage, the bibliography's verification, search evaluation, and when the warehouse last loaded.
  The queries are in home_stats.sql.

The site never queries the database during a request. A background thread fetches every warehouse
figure in one connection when the app starts and again every six hours, and requests read the cached
result. Without the connection setting, or when a fetch fails, there are no warehouse figures and the
statistics page leaves that part out; a failed refresh keeps the last good figures (they carry their own
"as of" date). Each gunicorn worker keeps its own cache.
"""
import logging
import os
import re
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger(__name__)

SETTING = 'APPSETTING_SQL_CONNECTION_STRING'
# Set to 0 to keep the thread from starting (tests, tools that import the app).
ENABLE = 'HOME_STATS_WAREHOUSE'
REFRESH_SECONDS = 6 * 3600
# After a deploy the warehouse is loading this commit (app/warehouse_load.py), in this worker or another.
# Until the figures come from that load, look again this often, for at most this many looks.
CATCH_UP_SECONDS = 120
CATCH_UP_TRIES = 30
CONNECT_TIMEOUT = 10   # seconds to log in
QUERY_TIMEOUT = 30     # seconds per query
SQL_FILE = Path(__file__).with_name('home_stats.sql')


# ---------------------------------------------------------------------------------------------------------
# In-memory counts
# ---------------------------------------------------------------------------------------------------------

def content_counts(articles):
    """Counts from the loaded pages. articles: slug -> article (Wiki.articles). Every page counts in the totals; the
    per-collection table holds the listed collections only (an unlisted one, `listed: false`, describes the site
    itself), each with the articles and the units anywhere under it (a collection may hold articles directly, units,
    or both, and a unit may hold units)."""
    pages = list(articles.values())
    by_collection = Counter()

    def collection_of(page):
        """The collection a page sits in: the root its chain of parents reaches."""
        seen = {page['slug']}
        while page['parent'] in articles and page['parent'] not in seen:
            seen.add(page['parent'])
            page = articles[page['parent']]
        return page

    units = Counter()
    for a in pages:
        if not a['parent']:
            continue
        if a['type'] == 'article':
            by_collection[collection_of(a)['slug']] += 1
        elif a['type'] == 'topic':
            units[collection_of(a)['slug']] += 1   # a unit at any depth (a unit may hold units)
    roots = sorted((t for t in pages if t['type'] == 'topic' and not t['parent']),
                   key=lambda t: (t['order'], t['title'].lower()))
    return {
        'articles': sum(1 for a in pages if a['type'] == 'article'),
        'topics': sum(1 for a in pages if a['type'] == 'topic' and a['parent']),
        'collections': [{'slug': t['slug'], 'title': t['title'], 'articles': by_collection[t['slug']],
                         'units': units[t['slug']]}
                        for t in roots if t['listed']],
    }


def plural(n, word):
    """'1 unit', '3 units'."""
    return f'{n:,} {word}' + ('' if n == 1 else 's')


def size_line(entry):
    """The /library panel's line for a collection: "N units · M articles", or "M articles" without units."""
    parts = [plural(entry['units'], 'unit')] if entry['units'] else []
    return ' · '.join(parts + [plural(entry['articles'], 'article')])


# ---------------------------------------------------------------------------------------------------------
# Warehouse figures
# ---------------------------------------------------------------------------------------------------------

def load_queries(path=SQL_FILE):
    """The named queries of home_stats.sql, in file order: {name: sql}."""
    queries, name, lines = {}, None, []
    for line in path.read_text(encoding='utf-8').splitlines():
        m = re.match(r'--\s*name:\s*(\w+)\s*$', line)
        if m:
            if name:
                queries[name] = '\n'.join(lines).strip()
            name, lines = m.group(1), []
        elif name:
            lines.append(line)
    if name:
        queries[name] = '\n'.join(lines).strip()
    return queries


QUERIES = load_queries()
REVIEW_STATES = ('current', 'outdated', 'incomplete', 'never reviewed', 'unknown')


def _utc(value):
    """A datetime from the database as an aware UTC datetime (datetimeoffset comes back aware,
    datetime2 naive in UTC)."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def figures(run):
    """The warehouse figures, from run(name) -> the rows of QUERIES[name] as dicts. None if the warehouse
    has never loaded successfully."""
    rows = {name: run(name) for name in QUERIES}
    if not rows['last_load']:
        return None
    load = rows['last_load'][0]
    states = {r['review_state']: int(r['pages']) for r in rows['review_states']}
    bib = rows['bibliography'][0]
    per_set = {r['name']: int(r['judgments']) for r in rows['judgments']}
    runs = rows['latest_run']
    run_ = _run(runs) if runs else None
    shown = {s['name'] for s in run_['sets'] if s['comparable']} if run_ else set()
    return {
        'as_of': _utc(load['finished_at']),
        'git_sha': load['git_sha'],
        'recent': [{'section': r['section'], 'slug': r['slug'], 'title': r['title'],
                    'date': _utc(r['committed_at'])} for r in rows['recent_pages']],
        'reviews': {s: states.get(s, 0) for s in REVIEW_STATES},
        'pages_tracked': sum(states.values()),
        'works': int(bib['works'] or 0),
        'works_verified': int(bib['verified'] or 0),
        'judgments': sum(per_set.values()),
        'judgment_sets': len(per_set),
        'run': run_,
        # Sets whose nDCG is not shown, as judgment counts only: [{'label', 'judgments'}]
        'other_sets': [{'label': SET_LABELS.get(name, name), 'judgments': n}
                       for name, n in per_set.items() if name not in shown and n],
    }


# nDCG@10 is shown only for a set that has judged most of the run's top ten. Below that, unjudged pages
# count as grade 0 and the figure is a lower bound, not comparable with a set that judged nearly everything.
MIN_J10 = 0.9
# How the statistics page names judgment sets (any other set by its name).
SET_LABELS = {'mdb': 'owner', 'claude-sonnet-5-5-full': 'model judges, full-read calibration',
              'claude-sonnet-5-5-skim': 'model judges, skim protocol'}


def _run(rows):
    """The latest run: one row per judgment set; 'comparable' marks the sets whose nDCG@10 is shown."""
    first = rows[0]
    sets = []
    for r in rows:
        ndcg = None if r['ndcg10'] is None else float(r['ndcg10'])
        j10 = None if r['j10'] is None else float(r['j10'])
        sets.append({'name': r['judgment_set'], 'label': SET_LABELS.get(r['judgment_set'], r['judgment_set']),
                     'judge': r['judge'], 'queries': int(r['queries']),
                     'ndcg10': ndcg, 'j10': j10,
                     'comparable': ndcg is not None and j10 is not None and j10 >= MIN_J10})
    return {'run_id': first['run_id'], 'ranker': first['ranker'], 'date': _utc(first['finished_at']),
            'sets': sets}


def fetch(url):
    """All warehouse figures in one connection to the database at a SQLAlchemy URL."""
    from sqlalchemy import create_engine, text   # imported here so the app runs without the driver
    from sqlalchemy.pool import NullPool
    engine = create_engine(url, poolclass=NullPool, connect_args={'timeout': CONNECT_TIMEOUT})
    try:
        with engine.connect() as conn:
            conn.connection.dbapi_connection.timeout = QUERY_TIMEOUT   # pyodbc: per-statement timeout
            return figures(lambda name: [dict(r._mapping) for r in conn.execute(text(QUERIES[name]))])
    finally:
        engine.dispose()


def _describe(error):
    """One line about a failure for the log: the exception's type and the first line of its message,
    shortened (never a stack trace, never the connection string, which no message here contains)."""
    first = (str(error).strip().splitlines() or [''])[0]
    return f'{type(error).__name__}: {first[:300]}'


class Warehouse:
    """The cached warehouse figures, refreshed by a background thread every `interval` seconds."""

    def __init__(self, fetcher, interval=REFRESH_SECONDS, expect_sha=None, catch_up=CATCH_UP_SECONDS):
        self.fetcher = fetcher     # None: no warehouse (start() does nothing)
        self.interval = interval
        self.expect_sha = expect_sha   # the commit whose load the figures should come from, if known
        self.catch_up = catch_up
        self.figures = None        # the last good fetch, or None
        self.fetched_at = None     # when that fetch ran (time.time())
        self.last_seconds = None   # how long it took
        self._failing = False      # set after a logged failure, so a run of failures is logged once
        self._lock = threading.Lock()
        self._pid = None
        self._stop = threading.Event()

    def refresh(self):
        """Fetch once. Returns True on success; a failure is logged once and keeps the last good figures."""
        start = time.perf_counter()
        try:
            got = self.fetcher()
        except Exception as e:   # noqa: BLE001 - any failure leaves the statistics page without these figures
            if not self._failing:
                log.warning('site statistics: warehouse fetch failed (%s); showing site counts only',
                            _describe(e))
            self._failing = True
            return False
        with self._lock:
            self.figures, self.fetched_at = got, time.time()
            self.last_seconds = time.perf_counter() - start
        if self._failing:
            log.warning('site statistics: warehouse fetch succeeded again')
        self._failing = False
        return True

    def behind(self):
        """True while the figures are not from the load of the expected commit."""
        with self._lock:
            return bool(self.expect_sha) and (self.figures is None or self.figures.get('git_sha') != self.expect_sha)

    def _loop(self):
        tries = 0
        while True:
            self.refresh()
            wait = self.interval
            if self.behind() and tries < CATCH_UP_TRIES:
                tries, wait = tries + 1, self.catch_up
            if self._stop.wait(wait):
                return

    def start(self):
        """Start the refresh thread for this process, once. Called at startup and again by the statistics page,
        so a worker forked after startup (gunicorn --preload) starts its own."""
        if self.fetcher is None:
            return False
        with self._lock:
            if self._pid == os.getpid():
                return False
            self._pid = os.getpid()
        threading.Thread(target=self._loop, name='home-stats-warehouse', daemon=True).start()
        return True

    def stop(self):
        self._stop.set()

    def get(self):
        with self._lock:
            return self.figures


def start_from_settings(expect_sha=None):
    """The app's Warehouse, its thread started when the connection setting is present and
    HOME_STATS_WAREHOUSE is not 0. Otherwise it never fetches and get() stays None. expect_sha: the commit
    being loaded at startup, so the figures are refreshed soon after that load instead of hours later."""
    url = os.environ.get(SETTING)
    enabled = url and os.environ.get(ENABLE, '1') != '0'
    warehouse = Warehouse((lambda: fetch(url)) if enabled else None, expect_sha=expect_sha)
    warehouse.start()
    return warehouse
