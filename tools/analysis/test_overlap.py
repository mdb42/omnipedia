"""Tests for text normalization and the overlap finder, on fixture strings."""
import unittest

from tools.analysis import overlap, textnorm
from tools.analysis.fixtures import FakeCorpus, fake_page

BM25 = ('<p>Okapi BM25 scores a document by summing, over the query terms, an inverse document frequency '
        'weight times a saturating function of the term frequency, normalized by the length of the document '
        'relative to the average length of the collection, with the parameters k1 and b.</p>')


class TextNorm(unittest.TestCase):
    def test_stem_and_tokens(self):
        self.assertEqual(textnorm.stem('retrieval'), 'retriev')
        self.assertEqual(textnorm.content_tokens('The $x^2$ of 12 retrieved documents'), ['retriev', 'document'])
        self.assertEqual(textnorm.plain_tokens("Schütze's index"), ['schutze', 'index'])

    def test_singular_and_term_key(self):
        self.assertEqual([textnorm.singular(w) for w in ('indexes', 'matrices', 'classes', 'queries', 'analysis',
                                                         'means', 'bias')],
                         ['index', 'matrix', 'class', 'query', 'analysis', 'means', 'bias'])
        self.assertEqual(textnorm.term_key('the Inverted Indexes'), 'inverted index')
        self.assertEqual(textnorm.term_key('Data sets'), 'dataset')          # lint_terms.json spelling group
        self.assertEqual(textnorm.term_key('Multi-objective optimisation'), 'multiobjective optimisation')
        self.assertEqual(textnorm.term_key('K-means'), textnorm.term_key('k means'))

    def test_strong_blocks(self):
        html = ('<p>The <strong>dictionary</strong>, also called the <strong>lexicon</strong>, lists terms.</p>'
                '<h2 id="parts">Parts</h2><ul><li><strong>Term frequency.</strong> A count.</li></ul>')
        blocks = textnorm.strong_blocks(html)
        self.assertEqual([(b['kind'], b['section']) for b in blocks], [('p', 0), ('item', 1)])
        first = blocks[0]
        self.assertEqual([first['text'][s:e] for s, e in first['strong']], ['dictionary', 'lexicon'])
        self.assertEqual(blocks[1]['text'][slice(*blocks[1]['strong'][0])], 'Term frequency.')

    def test_sentence_at(self):
        text = 'First one. See Fig. 2 for the second, e.g. here. Third.'
        self.assertEqual(textnorm.sentence_at(text, text.index('second')), 'See Fig. 2 for the second, e.g. here.')

    def test_collection_order(self):
        roots = [dict(fake_page(s, '<p>x</p>', type='topic'), order=o) for s, o in (('b', 2), ('a', 1), ('c', None))]
        unit = dict(fake_page('u', '<p>x</p>', type='topic', parent='a'), order=None)
        corpus = FakeCorpus(*roots, unit)
        self.assertEqual(textnorm._collection_order(corpus), ['a', 'b', 'c'])


class Units(unittest.TestCase):
    def test_boilerplate_and_merging(self):
        words = ' '.join(['word'] * 30)
        html = (f'<p>This is the second article of Rings in the notes. {words}</p>'
                f'<p>Real prose {words}.</p><ul><li>One item {words}</li><li>Two item {words}</li></ul>'
                f'<h2 id="r">Research questions</h2><p>Question {words}</p>'
                f'<h2 id="ref">References</h2><ul><li>Smith (2000). {words}</li></ul>')
        page = fake_page('p', html)
        self.assertEqual(overlap.excluded_sections(page), {1, 2})
        units = overlap.paragraph_units(page)
        self.assertEqual(len(units), 2)              # boilerplate opening dropped, list items merged
        self.assertTrue(units[1]['text'].startswith('One item') and 'Two item' in units[1]['text'])

    def test_boilerplate_sentence_removed(self):
        text, n = overlap.strip_boilerplate('A claim. The numbers are computed by tools/experiments/x.py here. Done.')
        self.assertEqual(text, 'A claim. Done.')
        self.assertEqual(n, 3)


class Measures(unittest.TestCase):
    def test_similar_pairs_only_across_owners(self):
        docs = [['bm25', 'saturat', 'length'], ['bm25', 'saturat', 'length', 'idf'], ['bm25', 'saturat', 'length'],
                ['ring', 'ideal'], ['group', 'coset']]
        vecs, _ = overlap.tfidf(docs)
        pairs = overlap.similar_pairs(vecs, ['a', 'b', 'a', 'c', 'd'], 0.4, max_df=10)
        self.assertEqual({(i, j) for i, j, _ in pairs}, {(0, 1), (1, 2)})
        self.assertGreater(overlap.effective_terms(vecs[0], vecs[1]), 2)

    def test_shingles_and_near_duplicate(self):
        a = overlap.shingles('one two three four five six seven eight')
        b = overlap.shingles('one two three four five six seven nine')
        self.assertEqual(len(a), 4)
        near, jac, con = overlap.near_duplicate(len(a & b), len(a), len(b))
        self.assertAlmostEqual(jac, 3 / 5)
        self.assertTrue(near)

    def test_expected_rules(self):
        grp = {'title': 'Groups: Definition and First Examples', 'collection': 'abstract-algebra', 'parent': None}
        ring = {'title': 'Rings: Definition and Examples', 'collection': 'abstract-algebra', 'parent': None}
        sub = {'title': 'Subrings and Direct Products', 'collection': 'abstract-algebra', 'parent': None}
        w = {'heading': 'The definition'}
        self.assertTrue(overlap.analogue(grp, ring, w, w))
        self.assertFalse(overlap.analogue(ring, sub, w, w))
        self.assertEqual(overlap.dataset_of(['insur', 'car', 'idf']), 'car insurance example (Manning et al.)')
        self.assertIsNone(overlap.dataset_of(['chi', 'freedom', 'degre']))
        self.assertTrue(overlap.template_section({'heading': 'In Python'}, {'heading': 'In Python'}))


class Analyze(unittest.TestCase):
    def test_pairs_categories_and_links(self):
        other = ('<p>Bloom filters answer membership queries with a bit array and several hash functions, '
                 'trading a small false positive rate for memory, and they never give false negatives.</p>')
        a = fake_page('okapi-bm25', BM25 + other, collection='information-retrieval', links=['bm25-notes'])
        b = fake_page('bm25-notes', '<h2 id="w">Weighting</h2>' + BM25, collection='information-retrieval')
        c = fake_page('bloom', '<p>Rings and ideals and quotient constructions, nothing about retrieval at all, '
                      'only algebra with cosets of additive subgroups and their products in abstract settings.</p>')
        d = overlap.analyze(FakeCorpus(a, b, c))
        self.assertEqual(len(d['pairs']), 1)
        p = d['pairs'][0]
        self.assertEqual((p['a'], p['b'], p['category'], p['links']), ('bm25-notes', 'okapi-bm25', 'near_duplicate', 'b->a'))
        self.assertEqual(p['paragraphs'][0]['a']['heading'], 'Weighting')
        self.assertEqual(p['paragraphs'][0]['jaccard'], 1.0)


if __name__ == '__main__':
    unittest.main()
