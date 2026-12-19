"""Collections of any depth (docs/design/tree-migration.md): a collection may hold articles directly (2 deep), units (3
deep), both side by side, and a unit may hold a unit (4 deep). A small fixture tree, built as a generation and
activated: the /library panels' counts, breadcrumbs, /api/browse reading order, the sitemap and the tree rules.

    python tools/test_tree_depth.py

Also: every listed collection of this site has a summary of at most 40 words (the /library panels).
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import app, ratelimit, routes, tree_rules  # noqa: E402
from app import home_stats  # noqa: E402
from app import site as S  # noqa: E402

ENV = {'SEARCH_HYBRID': '0'}

# slug: (frontmatter, body). Bodies list members in reading order, as collection pages do.
TREE = {
    # 2 deep: articles directly under the collection
    'flat': ('title: Flat\ntype: topic\norder: 1', '- [[flat-b]]\n- [[flat-a]]'),
    'flat-a': ('title: Flat A\nparent: flat', 'Text.'),
    'flat-b': ('title: Flat B\nparent: flat', 'Text.'),
    # mixed: an article and a unit side by side
    'mixed': ('title: Mixed\ntype: topic\norder: 2', '- [[mixed-article]]\n- [[mixed-unit]]'),
    'mixed-article': ('title: Mixed Article\nparent: mixed', 'Text.'),
    'mixed-unit': ('title: Mixed Unit\ntype: topic\nparent: mixed', '- [[mixed-unit-article]]'),
    'mixed-unit-article': ('title: Mixed Unit Article\nparent: mixed-unit', 'Text.'),
    # 4 deep: collection / unit / unit / article
    'deep': ('title: Deep\ntype: topic\norder: 3', '- [[deep-one]]'),
    'deep-one': ('title: Deep One\ntype: topic\nparent: deep', '- [[deep-two]]'),
    'deep-two': ('title: Deep Two\ntype: topic\nparent: deep-one', '- [[deep-leaf]]\n- [[deep-leaf-2]]'),
    'deep-leaf': ('title: Deep Leaf\nparent: deep-two', 'Text.'),
    'deep-leaf-2': ('title: Deep Leaf Two\nparent: deep-two', 'Text.'),
}


def write_tree(directory):
    for slug, (front, body) in TREE.items():
        (Path(directory) / f'{slug}.md').write_text(
            f'---\n{front}\nsummary: {slug} in brief.\ntags: alpha, beta\n---\n\n{body}\n', encoding='utf-8')


class Depth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = S.current()
        with tempfile.TemporaryDirectory() as tmp:
            write_tree(tmp)
            cls.site = routes.build_site(content_dir=tmp, cache=None, environ=ENV)
        S.activate(cls.site)
        cls.client = app.test_client()

    @classmethod
    def tearDownClass(cls):
        S.activate(cls.saved)

    def setUp(self):
        ratelimit._hits.clear()

    def test_counts_and_the_library_panels(self):
        by = {c['slug']: c for c in self.site.counts['collections']}
        self.assertEqual({s: (c['units'], c['articles']) for s, c in by.items()},
                         {'flat': (0, 2), 'mixed': (1, 2), 'deep': (2, 2)})
        self.assertEqual([home_stats.size_line(by[s]) for s in ('flat', 'mixed', 'deep')],
                         ['2 articles', '1 unit · 2 articles', '2 units · 2 articles'])
        self.assertEqual(home_stats.size_line({'units': 1, 'articles': 1}), '1 unit · 1 article')
        html = self.client.get('/library').get_data(as_text=True)
        metas = re.findall(r'<div class="card-meta">([^<]*)</div>', html)
        self.assertEqual(metas, ['2 articles', '1 unit · 2 articles', '2 units · 2 articles'])
        self.assertNotIn('alpha · beta', html)   # the tags line is gone; tags stay in the frontmatter
        self.assertEqual(self.site.wiki.get('flat')['tags'], ['alpha', 'beta'])

    def test_breadcrumbs_at_every_depth(self):
        def trail(slug):
            html = self.client.get(f'/library/{slug}').get_data(as_text=True)
            nav = html.split('class="breadcrumb', 1)[1].split('</nav>', 1)[0] if 'class="breadcrumb' in html else html
            return [t for t in ('Library', 'Flat', 'Mixed', 'Mixed Unit', 'Deep', 'Deep One', 'Deep Two')
                    if f'>{t}<' in nav]
        self.assertEqual(trail('flat-a'), ['Library', 'Flat'])
        self.assertEqual(trail('mixed-article'), ['Library', 'Mixed'])
        self.assertEqual(trail('mixed-unit-article'), ['Library', 'Mixed', 'Mixed Unit'])
        self.assertEqual(trail('deep-leaf'), ['Library', 'Deep', 'Deep One', 'Deep Two'])

    def test_browse_reading_order(self):
        def pages(slug):
            out = self.client.get(f'/api/browse/{slug}').get_json()
            return out['kind'], [(p['slug'], p['type']) for p in out['pages']]
        self.assertEqual(pages('flat'), ('collection', [('flat-b', 'article'), ('flat-a', 'article')]))
        self.assertEqual(pages('mixed'), ('collection', [('mixed-article', 'article'), ('mixed-unit', 'topic')]))
        self.assertEqual(pages('deep-one'), ('unit', [('deep-two', 'topic')]))
        self.assertEqual(pages('deep-two'), ('unit', [('deep-leaf', 'article'), ('deep-leaf-2', 'article')]))
        leaf = self.client.get('/api/browse/deep-leaf').get_json()
        self.assertEqual(leaf['parent']['slug'], 'deep-two')
        root = self.client.get('/api/browse').get_json()
        self.assertEqual([c['slug'] for c in root['collections']], ['flat', 'mixed', 'deep'])

    def test_sitemap_lists_every_page(self):
        xml = self.client.get('/sitemap.xml').get_data(as_text=True)
        for slug in TREE:
            self.assertIn(f'/library/{slug}</loc>', xml)

    def test_the_tree_rules_accept_every_depth(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib = Path(tmp) / 'app' / 'content' / 'library'
            lib.mkdir(parents=True)
            write_tree(lib)
            self.assertEqual(tree_rules.check_tree(tmp), [])


class ListedSummaries(unittest.TestCase):
    def test_every_listed_collection_has_a_short_summary(self):
        """The /library panels show each listed collection's summary: one sentence, at most 40 words."""
        from app import assistant
        listed = [a for a in assistant.collections(S.current().wiki) if a['listed']]
        self.assertTrue(listed)
        long = {a['slug']: len(a['summary'].split()) for a in listed if len(a['summary'].split()) > 40}
        self.assertEqual(long, {})


if __name__ == '__main__':
    unittest.main(verbosity=2)
