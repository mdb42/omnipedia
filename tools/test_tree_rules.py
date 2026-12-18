"""Tests for the tree validator (app/tree_rules.py; docs/design/tree-migration.md, release 1).

    python tools/test_tree_rules.py

Each rule on a small tree written to a temporary directory, in the legacy layout (today's) and the parent layout
(release 3's); then this repository's own tree, which must pass.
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


# Today's shape: a course topic with an article, a library collection with a unit and a reading note.
LEGACY = {
    ('wiki', 'course-topic'): page(title='A course topic', type='topic', course='csc-790'),
    ('wiki', 'article'): page(title='An article', topic='course-topic'),
    ('library', 'collection'): page(title='A collection', type='topic', order='1'),
    ('library', 'unit'): page(title='A unit', type='topic', topic='collection'),
    ('library', 'note'): page(title='A note', topic='unit'),
}


COURSES = T.code_courses()   # the real registry (app/routes.py)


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

    def problems(self, pages, raw=None, aliases=(), layout=T.LEGACY):
        return T.check_tree(self.tree(pages, raw), aliases, layout, courses=COURSES)

    def assertOne(self, problems, words):
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(words, problems[0])

    def test_todays_shape_passes(self):
        self.assertEqual(self.problems(LEGACY), [])

    def test_duplicate_keys(self):
        """wiki.py would keep the last; the validator reads the raw block."""
        text = '---\ntitle: A note\ntopic: unit\ntopic: collection\n---\nBody.\n'
        self.assertOne(self.problems(LEGACY, raw={('library', 'note'): text}), "duplicate frontmatter keys ['topic']")

    def test_crlf_and_no_frontmatter(self):
        text = '---\r\ntitle: A note\r\ntopic: unit\r\n---\r\nBody.\r\n'
        self.assertEqual(self.problems(LEGACY, raw={('library', 'note'): text}), [])
        self.assertOne(self.problems(LEGACY, raw={('library', 'note'): 'No frontmatter.\n'}),
                       'has no parent and is not a type: topic page')

    def test_topic_and_parent(self):
        pages = {**LEGACY, ('library', 'note'): page(title='A note', topic='unit', parent='unit')}
        problems = self.problems(pages)
        self.assertTrue(any('both topic and parent' in p for p in problems), problems)
        pages = {**LEGACY, ('library', 'note'): page(title='A note', parent='unit')}
        self.assertOne(self.problems(pages), 'not read in the legacy layout')

    def test_the_parent_must_exist_be_a_topic_and_not_an_alias(self):
        missing = {**LEGACY, ('library', 'note'): page(title='A note', topic='nowhere')}
        self.assertOne(self.problems(missing), "its parent 'nowhere' does not exist")
        article = {**LEGACY, ('library', 'note'): page(title='A note', topic='article')}
        self.assertOne(self.problems(article), "its parent 'article' is not a type: topic page")
        old = {**LEGACY, ('library', 'old-unit'): page(title='Old', type='topic', topic='collection'),
               ('library', 'note'): page(title='A note', topic='old-unit')}
        self.assertOne(self.problems(old, aliases={'old-unit': 'unit'}), 'is an old slug (SLUG_ALIASES)')

    def test_cycles(self):
        pages = {**LEGACY, ('library', 'a'): page(title='A', type='topic', topic='b'),
                 ('library', 'b'): page(title='B', type='topic', topic='a'),
                 ('library', 'c'): page(title='C', topic='a')}
        problems = self.problems(pages)
        self.assertOne(problems, 'cycle: a -> b -> a')   # once, however many pages lead into it

    def test_every_page_reaches_a_root(self):
        loose = {**LEGACY, ('library', 'loose'): page(title='Loose')}
        self.assertOne(self.problems(loose), 'loose: has no parent and is not a type: topic page')
        # The two pages allowed by name in the legacy layout, and only there.
        allowed = {**LEGACY, ('library', T.UNPARENTED[0]): page(title='How it works')}
        self.assertEqual(self.problems(allowed), [])
        wiki = {**LEGACY, ('wiki', T.UNPARENTED[0]): page(title='How it works')}
        self.assertOne(self.problems(wiki), 'has no parent')
        # A wiki topic without a course is no root in the legacy layout.
        orphan = {**LEGACY, ('wiki', 'stray-topic'): page(title='Stray', type='topic'),
                  ('wiki', 'under'): page(title='Under', topic='stray-topic')}
        problems = self.problems(orphan)
        self.assertEqual(len(problems), 2, problems)
        self.assertTrue(all('wiki topic without a course' in p for p in problems), problems)

    def test_course_only_on_a_wiki_topic_without_a_parent(self):
        for where in ({('wiki', 'article'): page(title='An article', topic='course-topic', course='csc-790')},
                      {('library', 'collection'): page(title='A collection', type='topic', order='1',
                                                       course='csc-790')}):
            with self.subTest(where):
                self.assertOne(self.problems({**LEGACY, **where}), 'course: is allowed only on a wiki topic')

    def test_collections_have_distinct_integer_orders(self):
        no_order = {**LEGACY, ('library', 'collection'): page(title='A collection', type='topic')}
        self.assertOne(self.problems(no_order), 'needs an integer order: (has None)')
        for bad in ('two', '1.5', '-1', ''):
            with self.subTest(bad):
                pages = {**LEGACY, ('library', 'collection'): page(title='A collection', type='topic', order=bad)}
                self.assertOne(self.problems(pages), 'needs an integer order')
        twins = {**LEGACY, ('library', 'second'): page(title='Second', type='topic', order='1')}
        self.assertOne(self.problems(twins), "collections ['collection', 'second'] share order 1")
        # A course topic needs none, and a unit's order is not a collection's.
        unit = {**LEGACY, ('library', 'unit'): page(title='A unit', type='topic', topic='collection', order='1')}
        self.assertEqual(self.problems(unit), [])

    def test_a_course_must_be_in_the_registry(self):
        self.assertIn('csc-790', COURSES)
        made_up = {**LEGACY, ('wiki', 'course-topic'): page(title='A course topic', type='topic', course='csc-000')}
        self.assertOne(self.problems(made_up), "course 'csc-000' is not in COURSES")

    def test_one_slug_in_both_sections(self):
        twice = {**LEGACY, ('wiki', 'note'): page(title='A note', topic='course-topic')}
        problems = self.problems(twice)
        self.assertOne(problems, 'one slug in several files')
        self.assertIn('wiki', problems[0])
        self.assertIn('library', problems[0])

    def test_the_parent_layout(self):
        """Release 3's tree: one directory, parent: for the edge, no course: and no pages allowed by name."""
        pages = {('library', 'collection'): page(title='A collection', type='topic', order='1'),
                 ('library', 'unit'): page(title='A unit', type='topic', parent='collection'),
                 ('library', 'note'): page(title='A note', parent='unit')}
        self.assertEqual(self.problems(pages, layout=T.PARENT), [])
        self.assertTrue(self.problems(LEGACY, layout=T.PARENT))   # course: and an orderless course topic
        course = {**pages, ('library', 'unit'): page(title='A unit', type='topic', parent='collection',
                                                     course='csc-790')}
        self.assertOne(self.problems(course, layout=T.PARENT), 'course: belongs to the legacy layout')
        alone = {**pages, ('library', T.UNPARENTED[0]): page(title='How it works')}
        self.assertOne(self.problems(alone, layout=T.PARENT), 'has no parent')
        with self.assertRaises(ValueError):
            T.check({}, layout='other')

    def test_the_parent_layout_refuses_topic_alone(self):
        pages = {('library', 'collection'): page(title='A collection', type='topic', order='1'),
                 ('library', 'note'): page(title='A note', topic='collection')}
        self.assertOne(self.problems(pages, layout=T.PARENT), 'topic: belongs to the legacy layout')

    def test_the_parent_layout_refuses_the_wiki_directory(self):
        pages = {('library', 'collection'): page(title='A collection', type='topic', order='1'),
                 ('wiki', 'note'): page(title='A note', parent='collection')}
        self.assertOne(self.problems(pages, layout=T.PARENT), 'outside the library directory (wiki)')


class ThisTree(unittest.TestCase):
    def test_this_repository_passes(self):
        pages = T.read_pages(ROOT)
        self.assertGreater(len(pages), 800)
        self.assertEqual(T.check(pages, T.code_aliases(), courses=T.code_courses()), [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
