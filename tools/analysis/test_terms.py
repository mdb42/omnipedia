"""Tests for glossary and keyword extraction, on fixture strings."""
import unittest
from collections import Counter

from tools.analysis import terms, textnorm
from tools.analysis.fixtures import FakeCorpus, fake_page


def bold(html, **kw):
    page = fake_page('p', html, **kw)
    return terms.bold_candidates(page, textnorm.strong_blocks(html))


class Candidates(unittest.TestCase):
    def test_inline_definition_strength(self):
        found = bold('<p>The <strong>dictionary</strong> is the set of terms. Lists are <strong>never</strong> '
                     'empty. A step called <strong>stemming</strong> follows, and <strong>Okapi BM25</strong> '
                     '(Best Match 25) ranks.</p>')
        self.assertEqual([(c['key'], c['kind'], c['strength']) for c in found],
                         [('dictionary', 'inline', 2), ('never', 'inline', 0), ('stemming', 'inline', 2),
                          ('okapi bm25', 'inline', 2)])
        self.assertEqual(found[0]['sentence'], 'The dictionary is the set of terms.')

    def test_labels_and_glossary_section(self):
        found = bold('<ul><li><strong>Term frequency.</strong> A review that uses a word twelve times is '
                     'longer.</li><li><strong>Crosscoder.</strong> A crosscoder is a dictionary trained on two '
                     'models.</li></ul><h2 id="t">Terms used in this note</h2><ul><li><strong>Feature.</strong> '
                     'A direction in activation space.</li></ul>')
        self.assertEqual([(c['key'], c['kind'], c['strength']) for c in found],
                         [('term frequency', 'label', 0), ('crosscoder', 'label', 1), ('feature', 'glossary', 2)])
        self.assertEqual(found[2]['sentence'], 'A direction in activation space.')

    def test_alias_and_shape(self):
        self.assertEqual(terms.split_alias('Sparse autoencoder (SAE)'), ('Sparse autoencoder', 'SAE'))
        self.assertEqual(terms.split_alias('Disempowerment potential (2026)'), ('Disempowerment potential', None))
        self.assertEqual(terms.split_alias('Recall (Section 3)')[1], None)
        self.assertTrue(terms.term_shape_ok('inverted index', 'inverted index'))
        self.assertFalse(terms.term_shape_ok('model is narrow', 'The model is narrow'))
        self.assertFalse(terms.term_shape_ok('what count as ideal', 'What counts as ideal?'))
        self.assertEqual(terms.title_term('Rings: Definition and Examples'), 'Rings')

    def test_count_uses_and_phrases(self):
        toks = {'a': textnorm.term_tokens('Inverted indexes store postings. An inverted index.') + [None],
                'b': textnorm.term_tokens('No index here, inverted') + [None] + textnorm.term_tokens('index')}
        uses = terms.count_uses(toks, {'inverted index', 'posting'})
        self.assertEqual(uses['inverted index'], Counter({'a': 2}))
        self.assertEqual(uses['posting'], Counter({'a': 1}))
        many = {str(i): textnorm.term_tokens('the inverted index of the collection') for i in range(6)}
        self.assertIn('inverted index', terms.recurring_phrases(many, min_pages=5))

    def test_display_case(self):
        counts = Counter({'text': 50, 'Text': 5, 'classification': 9, 'Bayes': 30, 'bayes': 0})
        self.assertEqual(terms._display(Counter({'Text Classification': 1}), 'text classification', counts),
                         'text classification')
        self.assertEqual(terms._display(Counter({'Bayes classifier': 2}), 'bayes classifier', counts),
                         'Bayes classifier')


class Analyze(unittest.TestCase):
    def setUp(self):
        owner = fake_page('inverted-index', '<p>An <strong>inverted index</strong> maps each term to the '
                          'documents that contain it.</p>', title='The Inverted Index', collection='information-retrieval')
        linked = fake_page('postings', '<p>Every inverted index stores postings lists.</p>', collection='information-retrieval',
                           links=['inverted-index'])
        unlinked = fake_page('crawling', '<p>Crawled pages feed the inverted indexes of a search engine.</p>',
                             collection='information-retrieval')
        self.d = terms.analyze(FakeCorpus(owner, linked, unlinked))
        self.by_key = {t['key']: t for t in self.d['terms']}

    def test_term_record(self):
        t = self.by_key['inverted index']
        self.assertEqual(t['canonical'], 'inverted-index')
        self.assertEqual(t['definition'], 'An inverted index maps each term to the documents that contain it.')
        self.assertEqual(t['used_pages'], ['crawling', 'inverted-index', 'postings'])
        self.assertEqual(t['unlinked_uses'], ['crawling'])
        self.assertTrue(t['glossary'])

    def test_glossary_draft(self):
        lines = [x for x in terms.glossary_draft(self.d).splitlines() if x and not x.startswith('#')]
        self.assertIn('inverted index | An inverted index maps each term to the documents that contain it. '
                      '| inverted-index | ', lines)


if __name__ == '__main__':
    unittest.main()
