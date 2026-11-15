"""Tests for the home page's statistics (app/home_stats.py), with no database: the figures built from fake
query results, the cache and its refresh thread, and the home page with and without warehouse figures.

    .venv\\Scripts\\python.exe tools\\db\\test_home_stats.py

The queries themselves are tested against a local SQL Server in test_load.py (class HomeStats).
"""
import logging
import os
import sys
import threading
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
# The app must never reach a database from these tests: no .env (a stand-in dotenv), no setting.
os.environ.pop('APPSETTING_SQL_CONNECTION_STRING', None)
_saved_dotenv = sys.modules.get('dotenv')
sys.modules['dotenv'] = types.SimpleNamespace(load_dotenv=lambda *a, **k: False)
try:
    from app import app, home_stats as H, routes
finally:
    if _saved_dotenv is None:
        del sys.modules['dotenv']
    else:
        sys.modules['dotenv'] = _saved_dotenv

LOADED = datetime(2026, 11, 15, 3, 32, 21)                                  # datetime2: naive UTC
COMMITTED = datetime(2026, 11, 14, 21, 19, tzinfo=timezone(timedelta(hours=-5)))   # datetimeoffset

ROWS = {
    'last_load': [{'load_id': 7, 'git_sha': 'a' * 40, 'finished_at': LOADED}],
    'recent_pages': [{'section': 'wiki', 'slug': 'pagerank', 'title': 'PageRank', 'committed_at': COMMITTED},
                     {'section': 'library', 'slug': 'gone-page', 'title': 'A retired title', 'committed_at': COMMITTED}],
    'review_states': [{'review_state': 'current', 'pages': 300}, {'review_state': 'incomplete', 'pages': 200},
                      {'review_state': 'outdated', 'pages': 5}, {'review_state': 'never reviewed', 'pages': 80}],
    'bibliography': [{'works': 2000, 'verified': 1500}],
    'judgments': [{'judgments': 1499, 'judgment_sets': 3}],
    'latest_run': [{'run_id': 4, 'ranker': 'baseline', 'finished_at': LOADED, 'judgment_set': 'judge-a',
                    'judge': 'Judge A (model)', 'queries': 25, 'ndcg10': 0.8774, 'j10': 0.5},
                   {'run_id': 4, 'ranker': 'baseline', 'finished_at': LOADED, 'judgment_set': 'judge-b',
                    'judge': 'Judge B (person)', 'queries': 2, 'ndcg10': None, 'j10': None}],
}


def fake_run(rows=ROWS):
    """A stand-in for one database connection: run(name) gives the rows of that query."""
    calls = []

    def run(name):
        calls.append(name)
        return [dict(r) for r in rows[name]]
    run.calls = calls
    return run


class Queries(unittest.TestCase):
    def test_file_has_every_query(self):
        self.assertEqual(list(H.QUERIES), ['last_load', 'recent_pages', 'review_states', 'bibliography',
                                           'judgments', 'latest_run'])
        for name, sql in H.QUERIES.items():
            self.assertTrue(sql.rstrip().endswith(';'), name)
            code = '\n'.join(line for line in sql.splitlines() if not line.lstrip().startswith('--'))
            self.assertNotRegex(code.upper(), r'\b(INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|CREATE|EXEC)\b', name)


class Figures(unittest.TestCase):
    def test_figures_from_rows(self):
        run = fake_run()
        f = H.figures(run)
        self.assertEqual(run.calls, list(H.QUERIES))      # every query, once
        self.assertEqual(f['as_of'], LOADED.replace(tzinfo=timezone.utc))
        self.assertEqual(f['recent'][0]['date'], datetime(2026, 11, 15, 2, 19, tzinfo=timezone.utc))
        self.assertEqual(f['reviews'], {'current': 300, 'outdated': 5, 'incomplete': 200, 'never reviewed': 80,
                                        'unknown': 0})
        self.assertEqual(f['pages_tracked'], 585)
        self.assertEqual((f['works'], f['works_verified'], f['judgments'], f['judgment_sets']), (2000, 1500, 1499, 3))
        self.assertEqual(f['run']['ranker'], 'baseline')
        self.assertEqual([s['ndcg10'] for s in f['run']['sets']], [0.8774, None])

    def test_never_loaded_and_empty_tables(self):
        self.assertIsNone(H.figures(fake_run(dict(ROWS, last_load=[]))))
        f = H.figures(fake_run(dict(ROWS, recent_pages=[], review_states=[], latest_run=[],
                                    bibliography=[{'works': 0, 'verified': None}])))
        self.assertEqual((f['recent'], f['pages_tracked'], f['works_verified'], f['run']), ([], 0, 0, None))


class Cache(unittest.TestCase):
    def test_refresh_keeps_last_good_and_logs_a_failure_once(self):
        results = [{'n': 1}, RuntimeError('login timeout\nsecond line'), RuntimeError('again'), {'n': 2}]

        def fetcher():
            r = results.pop(0)
            if isinstance(r, Exception):
                raise r
            return r
        w = H.Warehouse(fetcher)
        self.assertIsNone(w.get())
        self.assertTrue(w.refresh())
        self.assertEqual(w.get(), {'n': 1})
        with self.assertLogs(H.log, logging.WARNING) as logs:
            self.assertFalse(w.refresh())
            self.assertFalse(w.refresh())
        self.assertEqual(len(logs.output), 1)                                   # logged once
        self.assertIn('RuntimeError: login timeout', logs.output[0])
        self.assertNotIn('second line', logs.output[0])
        self.assertNotIn('Traceback', logs.output[0])
        self.assertEqual(w.get(), {'n': 1})                                     # last good kept
        with self.assertLogs(H.log, logging.WARNING):
            self.assertTrue(w.refresh())
        self.assertEqual(w.get(), {'n': 2})

    def test_thread_fetches_at_start_then_on_its_interval(self):
        fetched = threading.Event()
        calls = []

        def fetcher():
            calls.append(1)
            fetched.set()
            return {'n': len(calls)}
        w = H.Warehouse(fetcher, interval=3600)
        self.assertTrue(w.start())
        self.assertTrue(fetched.wait(5))
        self.assertFalse(w.start())                  # one thread per process
        w.stop()
        self.assertEqual(calls, [1])
        self.assertEqual(w.get(), {'n': 1})

    def test_no_setting_no_thread(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(H.SETTING, None)
            w = H.start_from_settings()
        self.assertIsNone(w.fetcher)
        self.assertFalse(w.start())
        self.assertIsNone(w.get())
        with mock.patch.dict(os.environ, {H.SETTING: 'mssql+pyodbc://x', H.ENABLE: '0'}):
            self.assertIsNone(H.start_from_settings().fetcher)

    def test_missing_driver_is_a_failed_fetch(self):
        """pyodbc is imported only inside fetch, so without it the app runs and the fetch just fails."""
        with mock.patch.dict(sys.modules, {'pyodbc': None}):
            w = H.Warehouse(lambda: H.fetch('mssql+pyodbc:///?odbc_connect=DRIVER%3Dx'))
            with self.assertLogs(H.log, logging.WARNING):
                self.assertFalse(w.refresh())
        self.assertIsNone(w.get())


class HomePage(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_without_warehouse_figures(self):
        with mock.patch.object(routes.warehouse, 'figures', None):
            r = self.client.get('/')
        self.assertEqual(r.status_code, 200)
        html = r.get_data(as_text=True)
        self.assertIn('The site in numbers', html)
        self.assertIn(f"{routes.SITE_COUNTS['wiki_articles']:,}</span> wiki articles", html)
        self.assertIn('library notes', html)
        self.assertNotIn('works cited', html)
        self.assertNotIn('as of', html)

    def test_with_warehouse_figures(self):
        with mock.patch.object(routes.warehouse, 'figures', H.figures(fake_run())):
            r = self.client.get('/')
        self.assertEqual(r.status_code, 200)
        html = r.get_data(as_text=True)
        for text in ('300</span> of 585 pages reviewed', '205 revised or edited', '80 never reviewed',
                     '2,000</span> works cited', '75%', '1,499</span> search relevance judgments',
                     '0.88</span> judge-a', 'Judge A (model); 25 queries, J@10&nbsp;0.50', 'Recently updated',
                     '<a href="/wiki/pagerank">PageRank</a>', 'Nov 15, 2026', 'as of'):
            self.assertIn(text, html)
        self.assertNotIn('Judge B', html)                         # a set with no nDCG is left out
        self.assertIn('A retired title', html)
        self.assertNotIn('/library/gone-page', html)              # not on the site: plain text, no link

    def test_counts_match_the_site(self):
        c = routes.SITE_COUNTS
        articles = [a for a in routes.wiki.all() if a['type'] == 'article']
        self.assertEqual(c['wiki_articles'] + c['library_notes'], len(articles))
        self.assertLessEqual(sum(x['articles'] for x in c['courses']), c['wiki_articles'])
        self.assertEqual({x['slug'] for x in c['courses']} <= {x['slug'] for x in routes.COURSES}, True)
        self.assertTrue(c['collections'] and c['wiki_topics'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
