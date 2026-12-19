"""Tests for the tree validator (app/tree_rules.py; docs/design/tree-migration.md).

    python tools/test_tree_rules.py

Each rule on a small tree written to a temporary directory, in the parent layout (since release 3 of the migration);
then this repository's own tree, which must pass.
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if 'app' not in sys.modules:   # a bare package: app/__init__.py would build the whole site
    import types
    _pkg = types.ModuleType('app')
    _pkg.__path__ = [str(ROOT / 'app')]
    sys.modules['app'] = _pkg

from app import tree_rules as T  # noqa: E402


def page(**meta):
    return meta


# The shape: a collection with a unit and a note in it, a second collection with an article directly under it, and an
# unlisted collection.
TREE = {
    ('library', 'collection'): page(title='A collection', type='topic', order='1'),
    ('library', 'unit'): page(title='A unit', type='topic', parent='collection'),
    ('library', 'note'): page(title='A note', parent='unit'),
    ('library', 'other'): page(title='Another collection', type='topic', order='2'),
    ('library', 'article'): page(title='An article', parent='other'),
    ('library', 'about'): page(title='About', type='topic', listed='false'),
    ('library', 'how'): page(title='How it works', parent='about'),
}


class Rules(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)

    def tree(self, pages, raw=None):
        """Write the pages ({(section, slug): meta}) and any raw files ({(section, slug): text}) into a new tree;
        returns its root."""
        root = Path(tempfile.mkdtemp(dir=self.dir))
        for section in ('wiki', 'library'):
            (root / 'app' / 'content' / section).mkdir(parents=True)
        for (section, slug), meta in pages.items():
            front = ''.join(f'{k}: {v}\n' for k, v in meta.items())
            (root / 'app' / 'content' / section / f'{slug}.md').write_text(f'---\n{front}---\nBody.\n',
                                                                           encoding='utf-8')
        for (section, slug), text in (raw or {}).items():
            (root / 'app' / 'content' / section / f'{slug}.md').write_bytes(text.encode('utf-8'))
        return root

    def problems(self, pages, raw=None, aliases=()):
        return T.check_tree(self.tree(pages, raw), aliases)

    def assertOne(self, problems, words):
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(words, problems[0])

    def test_the_shape_passes(self):
        self.assertEqual(self.problems(TREE), [])

    def test_duplicate_keys(self):
        """wiki.py would keep the last; the validator reads the raw block."""
        text = '---\ntitle: A note\nparent: unit\nparent: collection\n---\nBody.\n'
        self.assertOne(self.problems(TREE, raw={('library', 'note'): text}), "duplicate frontmatter keys ['parent']")

    def test_crlf_and_no_frontmatter(self):
        text = '---\r\ntitle: A note\r\nparent: unit\r\n---\r\nBody.\r\n'
        self.assertEqual(self.problems(TREE, raw={('library', 'note'): text}), [])
        self.assertOne(self.problems(TREE, raw={('library', 'note'): 'No frontmatter.\n'}),
                       'has no parent and is not a type: topic page')

    def test_the_old_keys_are_refused(self):
        alone = {**TREE, ('library', 'note'): page(title='A note', topic='unit')}
        problems = self.problems(alone)
        self.assertEqual(len(problems), 2, problems)   # topic: refused, and the page reaches no root
        self.assertIn('topic: belongs to the old layout', problems[0])
        both = {**TREE, ('library', 'note'): page(title='A note', topic='unit', parent='unit')}
        self.assertOne(self.problems(both), 'topic: belongs to the old layout')
        course = {**TREE, ('library', 'unit'): page(title='A unit', type='topic', parent='collection',
                                                     course='csc-790')}
        self.assertOne(self.problems(course), 'course: belongs to the old layout')

    def test_an_empty_parent(self):
        empty = {**TREE, ('library', 'note'): page(title='A note', parent='')}
        problems = self.problems(empty)
        self.assertTrue(any('an empty parent:' in p for p in problems), problems)

    def test_the_parent_must_exist_be_a_topic_and_not_an_alias(self):
        missing = {**TREE, ('library', 'note'): page(title='A note', parent='nowhere')}
        self.assertOne(self.problems(missing), "its parent 'nowhere' does not exist")
        article = {**TREE, ('library', 'note'): page(title='A note', parent='article')}
        self.assertOne(self.problems(article), "its parent 'article' is not a type: topic page")
        old = {**TREE, ('library', 'old-unit'): page(title='Old', type='topic', parent='collection'),
               ('library', 'note'): page(title='A note', parent='old-unit')}
        self.assertOne(self.problems(old, aliases={'old-unit': 'unit'}), 'is an old slug (SLUG_ALIASES)')

    def test_cycles(self):
        pages = {**TREE, ('library', 'a'): page(title='A', type='topic', parent='b'),
                 ('library', 'b'): page(title='B', type='topic', parent='a'),
                 ('library', 'c'): page(title='C', parent='a')}
        self.assertOne(self.problems(pages), 'cycle: a -> b -> a')   # once, however many pages lead into it

    def test_every_page_reaches_a_root(self):
        loose = {**TREE, ('library', 'loose'): page(title='Loose')}
        self.assertOne(self.problems(loose), 'loose: has no parent and is not a type: topic page')

    def test_collections_have_distinct_integer_orders(self):
        no_order = {**TREE, ('library', 'collection'): page(title='A collection', type='topic')}
        self.assertOne(self.problems(no_order), 'needs an integer order: (has None)')
        for bad in ('two', '1.5', '-1', ''):
            with self.subTest(bad):
                pages = {**TREE, ('library', 'collection'): page(title='A collection', type='topic', order=bad)}
                self.assertOne(self.problems(pages), 'needs an integer order')
        twins = {**TREE, ('library', 'second'): page(title='Second', type='topic', order='1')}
        self.assertOne(self.problems(twins), "collections ['collection', 'second'] share order 1")
        # A unit's order is not a collection's.
        unit = {**TREE, ('library', 'unit'): page(title='A unit', type='topic', parent='collection', order='1')}
        self.assertEqual(self.problems(unit), [])

    def test_listed_only_false_and_only_on_a_root(self):
        on_unit = {**TREE, ('library', 'unit'): page(title='A unit', type='topic', parent='collection',
                                                      listed='false')}
        self.assertOne(self.problems(on_unit), 'listed: is allowed only on a collection')
        on_article = {**TREE, ('library', 'note'): page(title='A note', parent='unit', listed='false')}
        self.assertOne(self.problems(on_article), 'listed: is allowed only on a collection')
        true = {**TREE, ('library', 'other'): page(title='Another', type='topic', order='2', listed='true')}
        self.assertOne(self.problems(true), 'listed: takes only the value false')

    def test_an_unlisted_collection_needs_no_order(self):
        self.assertEqual(self.problems(TREE), [])   # `about` has none
        ordered = {**TREE, ('library', 'about'): page(title='About', type='topic', listed='false', order='9')}
        self.assertEqual(self.problems(ordered), [])
        clash = {**TREE, ('library', 'about'): page(title='About', type='topic', listed='false', order='1')}
        self.assertOne(self.problems(clash), 'share order 1')
        bad = {**TREE, ('library', 'about'): page(title='About', type='topic', listed='false', order='x')}
        self.assertOne(self.problems(bad), 'needs an integer order')

    def test_one_slug_in_both_directories(self):
        twice = {**TREE, ('wiki', 'note'): page(title='A note', parent='unit')}
        problems = self.problems(twice)
        self.assertTrue(any('one slug in several files' in p for p in problems), problems)

    def test_the_wiki_directory_is_refused(self):
        pages = {**TREE, ('wiki', 'stray'): page(title='A stray page', parent='collection')}
        self.assertOne(self.problems(pages), 'outside the library directory (wiki)')


class ThisTree(unittest.TestCase):
    def test_this_repository_passes(self):
        pages = T.read_pages(ROOT)
        self.assertGreater(len(pages), 800)
        self.assertEqual(T.check(pages, T.code_aliases()), [])
        self.assertTrue(all(p['section'] == 'library' for p in pages.values()))


class MigrationGate(unittest.TestCase):
    """tools/migrate_tree.py refuses first when a current page is redacted (Codex review of #376)."""

    def setUp(self):
        import hashlib
        import os
        from unittest import mock
        sys.path.insert(0, str(ROOT / 'tools'))
        import migrate_tree as MT
        self.MT = MT
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        lib = self.dir / 'app' / 'content' / 'library'
        lib.mkdir(parents=True)
        data = b'---\ntitle: X\n---\nText.\n'
        (lib / 'x.md').write_bytes(data)
        self.digest = hashlib.sha256(data).hexdigest()
        for name, value in (('ROOT', self.dir), ('LIBRARY', lib), ('WIKI', self.dir / 'app' / 'content' / 'wiki')):
            p = mock.patch.object(MT, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.env = {k: v for k, v in os.environ.items() if k not in ('STORE', 'STORE_DIR', 'STORE_SAS_URL')}
        self.store = self.dir / 'store'
        self.mock, self.os = mock, os

    def record(self, *hashes):
        blob = self.store / 'visibility' / 'suppressed.json'
        blob.parent.mkdir(parents=True, exist_ok=True)
        blob.write_text('{"format": 1, "version": 1, "hashes": %s}' % str(sorted(hashes)).replace("'", '"'))

    def refuse(self, **env):
        with self.mock.patch.dict(self.os.environ, {**self.env, **env}, clear=True):
            self.MT.refuse_first()

    def test_a_redaction_only_in_the_blob_refuses_even_with_store_off(self):
        self.record(self.digest)
        self.refuse()   # no store named: the (empty) git mirror only
        for env in ({'STORE_DIR': str(self.store)}, {'STORE': 'off', 'STORE_DIR': str(self.store)}):
            with self.subTest(**env), self.assertRaises(self.MT.Refused) as e:
                self.refuse(**env)
            self.assertIn('redacted', str(e.exception))

    def test_a_redaction_of_a_previous_text_refuses(self):
        old = 'ab' * 32
        self.record(old)
        self.refuse(STORE='off', STORE_DIR=str(self.store))
        (self.dir / 'app' / 'content' / 'hash-predecessors.json').write_text(
            '{"format": 1, "predecessors": {"%s": "%s"}}' % (self.digest, old))
        with self.assertRaises(self.MT.Refused):
            self.refuse(STORE='off', STORE_DIR=str(self.store))


    def test_the_map_tooling_refuses_conflicts_and_git_failures(self):
        a, b, c = 'a' * 64, 'b' * 64, 'c' * 64
        self.assertEqual(self.MT.write_predecessors({b: a}, root=self.dir), 1)
        self.assertEqual(self.MT.write_predecessors({b: a, c: b}, root=self.dir), 1)   # the same entry again: kept
        with self.assertRaises(self.MT.Refused):
            self.MT.write_predecessors({b: c}, root=self.dir)                          # a different predecessor
        with self.assertRaises(self.MT.Refused):   # an unknown commit is a failure, never an absent page
            self.MT.predecessors_between('no-such-commit', 'HEAD', root=ROOT)
        with self.assertRaises(self.MT.Refused):
            self.MT.page_hashes_at('HEAD', root=self.dir)                              # not a repository

    def test_a_conflicting_map_refuses_before_any_page_is_written(self):
        page = self.dir / 'app' / 'content' / 'library' / 'x.md'
        before = page.read_bytes()
        rewritten = before.replace(b'title: X', b'title: X\nparent: y')
        new = self.MT.source_hash(rewritten)
        self.MT.save_predecessors({new: 'f' * 64}, root=self.dir)   # a different predecessor for the new hash
        with self.assertRaises(self.MT.Refused):
            self.MT.apply_changes({page: (rewritten, ['parent'])}, root=self.dir)
        self.assertEqual(page.read_bytes(), before)
        page2 = self.dir / 'app' / 'content' / 'library' / 'y.md'
        page2.write_bytes(b'---\ntitle: Y\n---\nOther.\n')
        old2 = self.MT.source_hash(page2.read_bytes())
        out2 = page2.read_bytes() + b'More.\n'
        self.assertEqual(self.MT.apply_changes({page2: (out2, ['x'])}, root=self.dir), 1)
        self.assertEqual(page2.read_bytes(), out2)
        self.assertEqual(self.MT.plan_predecessors({}, root=self.dir)[0][self.MT.source_hash(out2)], old2)

if __name__ == '__main__':
    unittest.main(verbosity=2)
