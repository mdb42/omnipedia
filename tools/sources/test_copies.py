"""Tests of the source copies (tools/sources/copies.py): no network and no Azure, a directory in place of the container.

    python tools/sources/test_copies.py
"""
import hashlib
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import copies  # noqa: E402
import monitor  # noqa: E402

FIELDS = 'status,etag,last_modified,content_length'


def row(url='https://data.example.org/a.csv', check='head', compare=FIELDS, classification='copy OK', length='5'):
    r = dict.fromkeys(monitor.COLUMNS, '')
    r.update(url=url, check=check, compare=compare, classification=classification, content_length=length)
    return r


class Selection(unittest.TestCase):
    def test_classes_checks_and_skips(self):
        rows = [row('https://a.org/1'), row('https://a.org/2', classification='copy OK, private only'),
                row('https://a.org/3', classification='needs agreement/check'),
                row('https://a.org/4', check='none'),
                row('https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv', compare='status'),
                row(copies.WEEKLY_URL, compare='status')]
        take, left = copies.selected(rows)
        self.assertEqual([r['url'] for r in take], ['https://a.org/1', 'https://a.org/2', copies.WEEKLY_URL])
        self.assertEqual([r['url'] for r, _ in left],
                         ['https://a.org/4', 'https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv'])

    def test_committed_list_selection(self):
        take, left = copies.selected(monitor.read_list())
        self.assertFalse([r for r in take if r['classification'] not in copies.COPY_CLASSES])
        self.assertIn(copies.WEEKLY_URL, [r['url'] for r in take])

    def test_pin_matches_distdata(self):
        src = (Path(__file__).parents[1] / 'experiments' / 'applied-statistics' / 'distdata.py').read_text('utf-8')
        pinned = re.search(r"^WEEKLY_BYTES_SHA = '([0-9a-f]{64})'", src, re.M).group(1)
        self.assertEqual(copies.WEEKLY_BYTES_SHA, pinned)


class Copying(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.store = copies.DirStore(base / 'store')
        self.work = base / 'work'
        self.work.mkdir()
        self.cache = base / 'cache'
        self.cache.mkdir()
        self.bodies = {}
        self.logs = []

    def tearDown(self):
        self.tmp.cleanup()

    def fetch(self, url, dest):
        body = self.bodies[url]
        if isinstance(body, Exception):
            raise body
        dest.write_bytes(body)

    def run_copy(self, rows, record=(), **kw):
        return copies.copy_all(rows, self.store, list(record), self.work, fetch=self.fetch, tmp=self.cache,
                               today='2026-12-29', log=self.logs.append, **kw)

    def test_copy_is_content_addressed_and_recorded(self):
        self.bodies['https://a.org/1'] = b'hello'
        record, failures = self.run_copy([row('https://a.org/1')])
        sha = hashlib.sha256(b'hello').hexdigest()
        self.assertEqual(failures, [])
        self.assertEqual(record, [{'url': 'https://a.org/1', 'sha256': sha, 'bytes': '5', 'origin': 'download',
                                   'copied': '2026-12-29'}])
        self.assertEqual(self.store.size(f'objects/{sha}'), 5)
        self.assertEqual(list(self.work.iterdir()), [])  # the download is removed

    def test_recorded_copy_is_kept_without_fetching(self):
        self.bodies['https://a.org/1'] = b'hello'
        record, _ = self.run_copy([row('https://a.org/1')])
        self.bodies['https://a.org/1'] = OSError('must not fetch')
        again, failures = self.run_copy([row('https://a.org/1')], record)
        self.assertEqual((again, failures), (record, []))

    def test_changed_length_is_refused(self):
        self.bodies['https://a.org/1'] = b'hello world'
        record, failures = self.run_copy([row('https://a.org/1', length='5')])
        self.assertEqual(record, [])
        self.assertEqual(len(failures), 1)
        self.assertIn('recorded 5', failures[0])

    def test_length_not_compared_is_not_checked(self):
        self.bodies['https://a.org/1'] = b'hello world'
        _, failures = self.run_copy([row('https://a.org/1', compare='status', length='5')])
        self.assertEqual(failures, [])

    def test_changed_source_gets_a_second_row_and_keeps_the_first(self):
        self.bodies['https://a.org/1'] = b'hello'
        record, _ = self.run_copy([row('https://a.org/1')])
        self.bodies['https://a.org/1'] = b'HELLO'
        record, failures = self.run_copy([row('https://a.org/1')], record, refresh=True)
        self.assertEqual(failures, [])
        self.assertEqual(len(record), 2)
        for body in (b'hello', b'HELLO'):
            self.assertEqual(self.store.size(f'objects/{hashlib.sha256(body).hexdigest()}'), 5)

    def test_local_cache_must_match_the_pin(self):
        r = row(copies.WEEKLY_URL, compare='status')
        name, _ = copies.LOCAL[copies.WEEKLY_URL]
        _, failures = self.run_copy([r])
        self.assertIn('no local cache', failures[0])
        (self.cache / name).write_bytes(b'not the pinned bytes')
        _, failures = self.run_copy([r])
        self.assertIn('not the pinned', failures[0])

    def test_local_cache_with_the_pinned_bytes_is_copied(self):
        r = row(copies.WEEKLY_URL, compare='status')
        name, _ = copies.LOCAL[copies.WEEKLY_URL]
        (self.cache / name).write_bytes(b'weekly')
        saved = copies.LOCAL[copies.WEEKLY_URL]
        copies.LOCAL[copies.WEEKLY_URL] = (name, hashlib.sha256(b'weekly').hexdigest())
        try:
            record, failures = self.run_copy([r])
        finally:
            copies.LOCAL[copies.WEEKLY_URL] = saved
        self.assertEqual(failures, [])
        self.assertEqual(record[0]['origin'], 'cache')
        self.assertTrue((self.cache / name).exists())  # the cache is not removed

    def test_failure_of_one_does_not_stop_the_rest(self):
        self.bodies['https://a.org/1'] = OSError('connection reset')
        self.bodies['https://b.org/2'] = b'hello'
        record, failures = self.run_copy([row('https://a.org/1'), row('https://b.org/2')])
        self.assertEqual([r['url'] for r in record], ['https://b.org/2'])
        self.assertTrue(failures[0].startswith('a.org: OSError'))

    def test_record_text_is_sorted_and_round_trips(self):
        rows = [{'url': 'b', 'sha256': '2', 'bytes': '1', 'origin': 'download', 'copied': '2026-12-29'},
                {'url': 'a', 'sha256': '1', 'bytes': '1', 'origin': 'cache', 'copied': '2026-12-29'}]
        path = Path(self.tmp.name) / 'copies.tsv'
        path.write_text(copies.record_text(rows), encoding='utf-8', newline='')
        self.assertEqual([r['url'] for r in copies.read_record(path)], ['a', 'b'])


if __name__ == '__main__':
    unittest.main()
