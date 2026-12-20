"""The page outline ("Contents") built from rendered headings: app/outline.py and the article template."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import outline  # noqa: E402

HTML = ('<p>Intro</p><h2 id="one">One</h2><h3 id="one-a">One <a href="/x">A</a></h3>'
        '<h2 id="two">Two $x^2$</h2><h3 id="two-a">Two A</h3><h3 id="two-b">Two B</h3>'
        '<h2 id="three">Three</h2><h4 id="deep">Deep</h4>')


class PageOutline(unittest.TestCase):
    def test_nesting_and_anchors(self):
        o = outline.page_outline(HTML)
        self.assertEqual([e['anchor'] for e in o], ['one', 'two', 'three'])
        self.assertEqual([c['anchor'] for c in o[1]['children']], ['two-a', 'two-b'])
        self.assertEqual(o[2]['children'], [])        # h4 is not listed

    def test_links_removed_math_kept(self):
        o = outline.page_outline(HTML)
        self.assertEqual(str(o[0]['children'][0]['html']), 'One A')
        self.assertEqual(str(o[1]['html']), 'Two $x^2$')

    def test_short_pages_have_none(self):
        self.assertEqual(outline.page_outline('<h2 id="a">A</h2><h2 id="b">B</h2>'), [])

    def test_h3_before_any_h2_is_dropped(self):
        o = outline.page_outline('<h3 id="z">Z</h3>' + HTML)
        self.assertEqual(o[0]['anchor'], 'one')


class OnTheSite(unittest.TestCase):
    """Every page renders; a long article shows the outline, with links to anchors that exist on the page."""

    @classmethod
    def setUpClass(cls):
        from app import app
        from app import routes  # noqa: F401  (registers the routes)
        cls.client = app.test_client()
        cls.wiki = routes.site().wiki

    def test_long_article_has_outline_with_live_anchors(self):
        a = self.wiki.get('detecting-outliers')
        body = self.client.get(a['url']).get_data(as_text=True)
        self.assertIn('class="page-outline"', body)
        start = body.index('class="page-outline"')
        nav = body[start:body.index('</nav>', start)]
        import re
        anchors = re.findall(r'href="#([^"]+)"', nav)
        self.assertGreaterEqual(len(anchors), 3)
        for anchor in anchors:
            self.assertIn(f'id="{anchor}"', body, anchor)

    def test_outline_only_where_three_sections(self):
        missing = []
        for slug, a in self.wiki.articles.items():
            want = bool(outline.page_outline(a['html']))
            body = self.client.get(a['url']).get_data(as_text=True)
            if want != ('class="page-outline"' in body):
                missing.append(slug)
        self.assertEqual(missing, [])


if __name__ == '__main__':
    unittest.main()
