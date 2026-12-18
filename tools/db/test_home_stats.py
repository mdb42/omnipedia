"""Tests for the home page's statistics (app/home_stats.py), with no database: the figures built from fake
query results, the cache and its refresh thread, and the home page with and without warehouse figures.

    .venv\\Scripts\\python.exe tools\\db\\test_home_stats.py

The queries themselves are tested against a local SQL Server in test_load.py (class HomeStats).
"""
import logging
import os
import sys
import threading
import time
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


def _run_row(name, judge, queries, ndcg10, j10):
    return {'run_id': 4, 'ranker': 'baseline', 'finished_at': LOADED, 'judgment_set': name, 'judge': judge,
            'queries': queries, 'ndcg10': ndcg10, 'j10': j10}


ROWS = {
    'last_load': [{'load_id': 7, 'git_sha': 'a' * 40, 'finished_at': LOADED}],
    'recent_pages': [{'section': 'wiki', 'slug': 'pagerank', 'title': 'PageRank', 'committed_at': COMMITTED},
                     {'section': 'library', 'slug': 'gone-page', 'title': 'A retired title', 'committed_at': COMMITTED}],
    'review_states': [{'review_state': 'current', 'pages': 300}, {'review_state': 'incomplete', 'pages': 200},
                      {'review_state': 'outdated', 'pages': 5}, {'review_state': 'never reviewed', 'pages': 80}],
    'bibliography': [{'works': 2000, 'verified': 1500}],
    'judgments': [{'name': 'claude-sonnet-5-5-full', 'judge': 'Model', 'judgments': 150},
                  {'name': 'claude-sonnet-5-5-skim', 'judge': 'Model', 'judgments': 1199},
                  {'name': 'judge-b', 'judge': 'Judge B (person)', 'judgments': 0},
                  {'name': 'mdb', 'judge': 'Owner', 'judgments': 150}],
    'latest_run': [_run_row('claude-sonnet-5-5-full', 'Model', 25, 0.8774, 0.5),
                   _run_row('claude-sonnet-5-5-skim', 'Judge S (model)', 60, 0.7618, 0.9983),
                   _run_row('judge-b', 'Judge B (person)', 2, None, None),
                   _run_row('mdb', 'Owner', 25, 0.8505, 0.5)],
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
        self.assertEqual((f['works'], f['works_verified'], f['judgments'], f['judgment_sets']), (2000, 1500, 1499, 4))
        self.assertEqual(f['run']['ranker'], 'baseline')
        self.assertEqual([(s['name'], s['comparable']) for s in f['run']['sets']],
                         [('claude-sonnet-5-5-full', False), ('claude-sonnet-5-5-skim', True), ('judge-b', False),
                          ('mdb', False)])
        # Sets without a comparable nDCG are named only by their judgment counts; empty sets not at all.
        self.assertEqual(f['other_sets'], [{'label': 'model judges, full-read calibration', 'judgments': 150},
                                           {'label': 'owner', 'judgments': 150}])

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

    def test_looks_again_soon_until_the_figures_are_from_this_commit(self):
        done = threading.Event()
        calls = []

        def fetcher():
            calls.append(1)
            if len(calls) == 3:
                done.set()
            return {'git_sha': 'old' if len(calls) < 3 else 'new'}
        w = H.Warehouse(fetcher, interval=3600, expect_sha='new', catch_up=0.01)
        self.assertTrue(w.behind())
        w.start()
        self.assertTrue(done.wait(5))                # two quick looks while the old load's figures show
        time.sleep(0.2)
        w.stop()
        self.assertEqual(len(calls), 3)              # then back to the long interval
        self.assertFalse(w.behind())
        self.assertFalse(H.Warehouse(lambda: None, expect_sha=None).behind())

    def test_catch_up_is_bounded(self):
        calls = []
        w = H.Warehouse(lambda: calls.append(1) or {'git_sha': 'old'}, interval=3600, expect_sha='new', catch_up=0.001)
        with mock.patch.object(H, 'CATCH_UP_TRIES', 4):
            w.start()
            time.sleep(0.5)
            w.stop()
        self.assertEqual(len(calls), 5)              # the first look and four more, then the long interval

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



def _text(html):
    """The page's text with tags removed and whitespace collapsed."""
    import re
    return ' '.join(re.sub(r'<[^>]+>', ' ', html).split())


class HomePage(unittest.TestCase):
    """The home page: three in-memory counts and a link to /stats; never the warehouse figures."""

    def test_counts_and_link(self):
        with mock.patch.object(routes.warehouse, 'figures', H.figures(fake_run())):
            html = app.test_client().get('/').get_data(as_text=True)
        c = routes.SITE_COUNTS
        pages = routes.wiki.all()
        self.assertEqual(c['articles'], sum(1 for a in pages if a['type'] == 'article'))
        self.assertEqual(c['topics'], sum(1 for a in pages if a['type'] == 'topic' and a['parent']))
        self.assertLessEqual(sum(x['articles'] for x in c['collections']), c['articles'])
        listed = {a['slug'] for a in pages if a['type'] == 'topic' and not a['parent'] and a['listed']}
        self.assertEqual({x['slug'] for x in c['collections']}, listed)
        self.assertNotIn('about-this-site', listed)

if __name__ == '__main__':
    unittest.main(verbosity=2)
