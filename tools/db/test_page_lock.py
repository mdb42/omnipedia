"""Tests for the page lock (app/content/pages.lock.json, tools/db/update_page_lock.py).
Run from the repository root: python tools/db/test_page_lock.py
Runs in CI; needs only the standard library."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import update_page_lock as L  # noqa: E402


class RepositoryLock(unittest.TestCase):
    def test_every_page_has_a_lock_entry(self):
        """Every page has a uid, and no locked page disappeared without a rename or retirement."""
        pages = L.read_lock(L.lock_path(L.REPO).read_text(encoding='utf-8'))
        slugs = L.content_slugs(L.REPO)
        self.assertEqual(L.problems(pages, slugs), [])
        print(f'\npage lock: {len(slugs)} pages, all locked')

    def test_aliases_point_at_live_pages(self):
        aliases = L.slug_aliases((L.REPO / 'app' / 'routes.py').read_text(encoding='utf-8'))
        slugs = L.content_slugs(L.REPO)
        self.assertTrue(aliases)
        for old, new in aliases.items():
            self.assertIn(new, slugs, old)
            self.assertNotIn(old, slugs, old)


class Rules(unittest.TestCase):
    def setUp(self):
        self.pages = {'a': {'uid': 'u-a'}, 'b': {'uid': 'u-b'}}

    def test_new_page_gets_a_uid(self):
        new = L.update(self.pages, {'a', 'b', 'c'}, {})
        self.assertEqual(new['a']['uid'], 'u-a')
        self.assertEqual(len(new['c']['uid']), 36)

    def test_rename_moves_the_uid(self):
        new = L.update(self.pages, {'a', 'b2'}, {'b': 'b2'})
        self.assertEqual(new['b2'], {'uid': 'u-b'})
        self.assertNotIn('b', new)

    def test_disappearing_page_is_refused(self):
        with self.assertRaises(ValueError):
            L.update(self.pages, {'a'}, {})
        self.assertIn('locked page has no file (rename it via SLUG_ALIASES, or --retire it): b',
                      L.problems(self.pages, {'a'}))

    def test_retire_and_restore(self):
        retired = L.update(self.pages, {'a'}, {}, retire={'b'})
        self.assertEqual(retired['b'], {'uid': 'u-b', 'retired': True})
        self.assertEqual(L.problems(retired, {'a'}), [])
        self.assertEqual(L.update(retired, {'a', 'b'}, {})['b'], {'uid': 'u-b'})
        self.assertEqual(L.problems(retired, {'a', 'b'}), ['retired page has a file again: b'])

    def test_main_on_a_tree(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'app' / 'content' / 'wiki').mkdir(parents=True)
            (root / 'app' / 'routes.py').write_text("SLUG_ALIASES = {'x': 'y'}\n", encoding='utf-8')
            (root / 'app' / 'content' / 'wiki' / 'x.md').write_text('# x\n', encoding='utf-8')
            self.assertEqual(L.main([], root), 0)
            self.assertEqual(L.main(['--check'], root), 0)
            uid = L.read_lock(L.lock_path(root).read_text(encoding='utf-8'))['x']['uid']
            (root / 'app' / 'content' / 'wiki' / 'x.md').rename(root / 'app' / 'content' / 'wiki' / 'y.md')
            self.assertEqual(L.main(['--check'], root), 1)
            self.assertEqual(L.main([], root), 0)
            self.assertEqual(L.read_lock(L.lock_path(root).read_text(encoding='utf-8')), {'y': {'uid': uid}})


if __name__ == '__main__':
    unittest.main(verbosity=1)
