"""Tests for the corpus model and text statistics, on small fixture pages.

Run from the repository root:  python -m unittest discover -s tools/analysis -t .
"""
import tempfile
import unittest
from pathlib import Path

from tools.analysis import corpus, textstats

W = corpus.load_wiki_module()

PAGE = """---
title: Fixture Page
summary: A page for the tests.
tags: testing
parent: fixture-topic
---
Intro with $x^2$ and a [[fixture-topic|link]] and a [[not-written]] link. It costs $5 today.

## First section

Text with `code $b` and `d$` in it. See [[fixture-topic]].

```python
x = [[1, 2]]
```

{{figure: plot.svg | A plot of $y$. Look at the peak.}}

$$
a + b
$$

### Sub

- [[fixture-topic|Item one]]: listed.
- Item two.

## References

- Doe, J. (2020). A title. *A Journal*, 1(2), 3–4.
  Continued line.
- Roe, R. (2019). *A Book*. Press.
"""

TOPIC = """---
title: Fixture Topic
summary: The topic.
tags: testing
type: topic
order: 1
---
Overview.

## References

- Nobody, N. (2001). Something. *Journal*, 2, 1–2.
"""


class FixtureCorpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        content = root / 'app' / 'content' / 'library'
        content.mkdir(parents=True)
        (content / 'fixture-page.md').write_text(PAGE, encoding='utf-8')
        (content / 'fixture-topic.md').write_text(TOPIC, encoding='utf-8')
        (root / 'app' / 'static' / 'wiki' / 'fixture-page').mkdir(parents=True)
        wiki = W.Wiki(sections={'library': content})
        cls.page, cls.raw = corpus.build_page(wiki.articles['fixture-page'], W, wiki.articles, root)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_frontmatter(self):
        self.assertEqual(self.page['title'], 'Fixture Page')
        self.assertEqual(self.page['parent'], 'fixture-topic')
        self.assertEqual(self.page['frontmatter_keys'], ['title', 'summary', 'tags', 'parent'])

    def test_links_from_html_not_code(self):
        self.assertEqual(self.page['links'], ['fixture-topic'])
        self.assertEqual(self.page['planned_links'], ['not-written'])
        # [[1, 2]] is inside a code block: Wiki.links counts it, the rendered page does not.
        self.assertEqual(self.page['links_raw_only'], ['1, 2'])
        self.assertEqual(self.page['list_links'], ['fixture-topic'])

    def test_math_code_and_dollars(self):
        kinds = [m['kind'] for m in self.page['math']]
        self.assertEqual(kinds.count('display'), 1)
        self.assertEqual(kinds.count('inline'), 2)  # $x^2$ and the caption's $y$; `$b` is code
        self.assertIn('$', self.raw['masked'])  # the literal $5 survives masking
        self.assertEqual(self.page['code_blocks'][0]['language'], 'python')
        self.assertEqual(self.page['code_blocks'][0]['lines'], 1)

    def test_figure_and_asset(self):
        fig = self.page['figures'][0]
        self.assertEqual(fig['name'], 'plot.svg')
        self.assertFalse(fig['exists'])
        self.assertTrue(fig['caption'].startswith('A plot of $y$'))
        self.assertEqual(fig['line'], 17)

    def test_sections_and_references(self):
        heads = [(s['level'], s['heading']) for s in self.page['sections']]
        self.assertEqual(heads, [(1, None), (2, 'First section'), (3, 'Sub'), (2, 'References')])
        self.assertTrue(self.page['sections'][3]['references'])
        self.assertEqual(self.page['sections'][1]['line'], 9)
        self.assertEqual(len(self.page['references']), 2)
        self.assertTrue(self.page['references'][0]['raw'].endswith('3–4. Continued line.'))
        self.assertEqual(self.page['counts']['references'], 2)

    def test_words_exclude_math_code_references(self):
        intro = [p for p in self.page['paragraphs'] if p['section'] == 0][0]
        self.assertNotIn('x^2', ' '.join(textstats.words(intro['text'])))
        ref_words = sum(p['words'] for p in self.page['paragraphs'] if p['kind'] == 'reference')
        self.assertGreater(ref_words, 0)
        self.assertEqual(self.page['counts']['words'], self.page['counts']['words_all'] - ref_words)


class TextStats(unittest.TestCase):
    def test_words(self):
        self.assertEqual(textstats.words('k-means and e.g. $x + y$ done'), ['k-means', 'and', 'e.g', 'done'])

    def test_sentences(self):
        s = textstats.sentences('Robertson et al. (2004) built it. Then $x$ grew. See Fig. 2 for more. Done!')
        self.assertEqual(len(s), 4)
        self.assertEqual(s[2], 'See Fig. 2 for more.')
        self.assertTrue(s[0].startswith('Robertson et al. (2004)'))

    def test_quartiles(self):
        self.assertEqual(textstats.quartiles([1, 2, 3, 4, 5, 6, 7, 8]), (2.5, 4.5, 6.5))


if __name__ == '__main__':
    unittest.main()
