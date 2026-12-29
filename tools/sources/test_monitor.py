"""Tests of the source monitor (tools/sources/monitor.py): no network, a fake fetcher.

    python tools/sources/test_monitor.py
"""
import ssl
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import monitor  # noqa: E402

FIELDS = 'status,etag,last_modified,content_length'


def row(url='https://data.example.org/a.csv', check='head', compare=FIELDS, scripts='tools/experiments/x.py', **kw):
    r = dict.fromkeys(monitor.COLUMNS, '')
    r.update(url=url, check=check, compare=compare, scripts=scripts, status='200', etag='"abc"',
             last_modified='Thu, 22 May 2014 14:25:43 GMT', content_length='100')
    r.update(kw)
    return r


def seen(**kw):
    s = {'status': '200', 'etag': '"abc"', 'last_modified': 'Thu, 22 May 2014 14:25:43 GMT', 'content_length': '100',
         'deprecation': '', 'sunset': ''}
    s.update(kw)
    return s


class Problems(unittest.TestCase):
    def run_check(self, rows, answers, **kw):
        calls = []

        def fetcher(url):
            calls.append(url)
            a = answers.pop(0) if isinstance(answers, list) else answers
            if isinstance(a, Exception):
                raise a
            return a
        sleeps = []
        lines = monitor.check(rows, fetcher=fetcher, sleep=sleeps.append, today='2026-12-29', **kw)
        return lines, calls, sleeps

    def test_unchanged_source_is_quiet(self):
        lines, calls, _ = self.run_check([row()], seen())
        self.assertEqual(lines, [])
        self.assertEqual(len(calls), 1)

    def test_changed_tag_and_length_one_line_each_with_host_and_scripts(self):
        lines, _, _ = self.run_check([row()], seen(etag='"def"', content_length='120'))
        self.assertEqual(len(lines), 2)
        self.assertTrue(all(l.startswith('data.example.org: ') for l in lines), lines)
        self.assertIn('etag "def" (recorded "abc")', lines[0])
        self.assertIn('content-length 120 (recorded 100)', lines[1])
        self.assertIn('(scripts: 1, e.g. tools/experiments/x.py)', lines[0])

    def test_only_the_fields_compare_names(self):
        lines, _, _ = self.run_check([row(compare='status')], seen(etag='W/"new"', last_modified='today'))
        self.assertEqual(lines, [])

    def test_gone_source_reports_status_not_its_headers(self):
        lines, _, _ = self.run_check([row()], seen(status='410', etag='', content_length=''))
        self.assertEqual(len(lines), 1)
        self.assertIn('status 410 (recorded 200)', lines[0])

    def test_deprecation_and_sunset_always_reported(self):
        lines, _, _ = self.run_check([row(compare='status')], seen(deprecation='true', sunset='Wed, 01 Jul 2026'))
        self.assertEqual(len(lines), 2)
        self.assertIn('Deprecation header true', lines[0])
        self.assertIn('Sunset header Wed, 01 Jul 2026', lines[1])

    def test_rows_not_checked_are_never_fetched(self):
        lines, calls, _ = self.run_check([row(check='none', url='https://wonder.example.gov/q')], seen())
        self.assertEqual((lines, calls), ([], []))

    def test_dropped_connection_retried_once(self):
        lines, calls, sleeps = self.run_check([row()], [urllib.error.URLError('reset'), seen()])
        self.assertEqual(lines, [])
        self.assertEqual((len(calls), sleeps), (2, [monitor.RETRY_AFTER_S]))

    def test_no_answer_twice_is_a_problem(self):
        lines, calls, _ = self.run_check([row()], [TimeoutError(), TimeoutError()])
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(lines), 1)
        self.assertIn('no answer (TimeoutError)', lines[0])

    def test_rate_limit_retried_and_never_recorded(self):
        r = row()
        lines, calls, sleeps = self.run_check([r], [seen(status='429'), seen(status='503')], update=True)
        self.assertEqual((len(calls), sleeps), (2, [monitor.RETRY_AFTER_S]))
        self.assertEqual(len(lines), 1)
        self.assertIn('no answer (status 503)', lines[0])
        self.assertEqual((r['status'], r['checked']), ('200', ''))
        lines, _, _ = self.run_check([row()], [seen(status='429'), seen()])
        self.assertEqual(lines, [])

    def test_certificate_failure_not_retried(self):
        err = urllib.error.URLError(ssl.SSLCertVerificationError('unable to get issuer certificate'))
        lines, calls, sleeps = self.run_check([row()], [err, seen()])
        self.assertEqual((len(calls), sleeps, len(lines)), (1, [], 1))

    def test_update_takes_what_was_seen(self):
        r = row(etag='', content_length='', checked='')
        lines, _, _ = self.run_check([r], seen(etag='"new"', content_length='7'), update=True)
        self.assertEqual(len(lines), 2)  # reported as found, then recorded
        self.assertEqual((r['etag'], r['content_length'], r['checked']), ('"new"', '7', '2026-12-29'))


class SourceList(unittest.TestCase):
    def test_committed_list_reads(self):
        rows = monitor.read_list()
        self.assertGreater(len(rows), 50)
        checked = [r for r in rows if r['check'] == 'head']
        self.assertTrue(all(r['url'].startswith(('http://', 'https://')) and ' ' not in r['url'] for r in checked))
        self.assertTrue(all(r['scripts'] for r in rows), 'every source names its scripts')
        self.assertEqual(len({r['url'] for r in rows}), len(rows), 'no URL twice')

    def test_round_trip_and_refusals(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 's.tsv'
            monitor.write_list([row()], p)
            self.assertEqual(monitor.read_list(p), [row()])
            monitor.write_list([row(check='get')], p)
            with self.assertRaises(SystemExit):
                monitor.read_list(p)
            monitor.write_list([row(compare='status,hash')], p)
            with self.assertRaises(SystemExit):
                monitor.read_list(p)


if __name__ == '__main__':
    unittest.main()
