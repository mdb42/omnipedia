"""Tests for the reference parser, work clustering and in-text citation check."""
import unittest

from tools.analysis import refs


class ParseEntry(unittest.TestCase):
    def test_journal_article(self):
        r = refs.parse_entry('Zitzler, E., Deb, K., and Thiele, L. (2000). Comparison of multiobjective evolutionary '
                             'algorithms: Empirical results. *Evolutionary Computation*, 8(2), 173–195. '
                             'https://doi.org/10.1162/106365600568202')
        self.assertEqual(r['authors'], ['Zitzler, E.', 'Deb, K.', 'Thiele, L.'])
        self.assertEqual(r['year'], 2000)
        self.assertEqual(r['title'], 'Comparison of multiobjective evolutionary algorithms: Empirical results')
        self.assertEqual((r['container'], r['container_type']), ('Evolutionary Computation', 'journal'))
        self.assertEqual((r['volume'], r['issue'], r['pages']), ('8', '2', '173–195'))
        self.assertEqual(r['doi'], '10.1162/106365600568202')
        self.assertEqual(r['problems'], [])

    def test_book_with_locator_and_edition(self):
        r = refs.parse_entry('Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information '
                             'Retrieval*, section 6.1. Cambridge University Press.')
        self.assertEqual(r['title'], 'Introduction to Information Retrieval')
        self.assertEqual(r['container_type'], 'book')
        self.assertEqual(r['locator'], 'section 6.1')
        r = refs.parse_entry('Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* '
                             '(3rd ed.). CRC Press. The course text.')
        self.assertEqual(r['edition'], '3rd')

    def test_proceedings(self):
        r = refs.parse_entry('Lv, Y., and Zhai, C. (2011b). Lower-bounding term frequency normalization. '
                             'In *Proceedings of CIKM 2011*, 7–16.')
        self.assertEqual((r['year'], r['year_label']), (2011, '2011b'))
        self.assertEqual(r['container_type'], 'proceedings')
        self.assertEqual(r['pages'], '7–16')

    def test_preprint_and_et_al(self):
        r = refs.parse_entry('Engels, J., et al. (2024). Not All Language Model Features Are Linear. arXiv:2405.14860.')
        self.assertTrue(r['et_al'])
        self.assertEqual(r['authors'], ['Engels, J.'])
        self.assertEqual(r['title'], 'Not All Language Model Features Are Linear')
        self.assertEqual((r['arxiv'], r['container_type']), ('2405.14860', 'preprint'))

    def test_undated_corporate(self):
        r = refs.parse_entry('NIST/SEMATECH. *e-Handbook of Statistical Methods*, §7.2.2. National Institute of '
                             'Standards and Technology. https://www.itl.nist.gov/div898/handbook/')
        self.assertEqual(r['authors'], ['NIST/SEMATECH'])
        self.assertEqual(r['title'], 'e-Handbook of Statistical Methods')
        self.assertIn('no year', r['problems'])
        r = refs.parse_entry('SQLite (n.d.-b). Quirks, caveats, and gotchas in SQLite. https://sqlite.org/quirks.html')
        self.assertEqual((r['year'], r['year_label']), (None, 'n.d.-b'))
        self.assertEqual(r['container_type'], 'website')

    def test_notes_and_read_status(self):
        self.assertEqual(refs.parse_entry('Code for this article: [x](https://github.com/a/b)')['kind'], 'note')
        self.assertEqual(refs.parse_entry('Studies cited above only as the paper describes them (Wei et al., 2023) '
                                          'are listed in full in the paper\'s references.')['kind'], 'note')
        r = refs.parse_entry('Mitchell, M. (2019). Model cards for model reporting. In *Proceedings of FAT*. '
                             '(cited by the card as its reference [1]; not read for this note)')
        self.assertEqual((r['kind'], r['read_status']), ('reference', 'not read'))

    def test_split_authors(self):
        self.assertEqual(refs.split_authors('Huang, P.-S., Wagner, A. Z., and Anthropic.'),
                         ['Huang, P.-S.', 'Wagner, A. Z.', 'Anthropic'])
        self.assertEqual(refs.split_authors('National Institute of Standards and Technology'),
                         ['National Institute of Standards and Technology'])


class Works(unittest.TestCase):
    def entry(self, raw, page, line=1):
        e = refs.parse_entry(raw)
        e.update(page=page, line=line)
        return e

    def test_cluster_and_near_match(self):
        a = self.entry('Eiben, A. E., and Smith, J. E. (2015). *Introduction to Evolutionary Computing*, chapter 4. Springer.', 'p1')
        b = self.entry('Eiben, A. E., and Smith, J. E. (2015). *Introduction to Evolutionary Computing* (2nd ed.). Springer.', 'p2')
        c = self.entry('Eiben, A. E., and Smith, J. E. (2003). *Introduction to Evolutionary Computing*. Springer.', 'p3')
        works = refs.cluster([a, b, c])
        self.assertEqual(len(works), 2)
        w2015 = next(w for w in works if w['year'] == 2015)
        self.assertEqual(w2015['id'], 'eiben-2015-introduction-evolutionary-computing')
        self.assertEqual(w2015['citing_pages'], ['p1', 'p2'])
        self.assertEqual(len(w2015['variants']), 2)
        near = refs.near_matches(works)
        self.assertEqual(len(near), 1)
        self.assertEqual(near[0]['reason'], 'different year')

    def test_doi_merges_different_renderings(self):
        a = self.entry('Codd, E. F. (1970). A relational model of data. *CACM*, 13(6), 377–387. https://doi.org/10.1145/362384.362685', 'p1')
        b = self.entry('Codd, E. (1970). A Relational Model of Data for Large Shared Data Banks. *Communications of the ACM*, 13(6), 377–387. doi:10.1145/362384.362685', 'p2')
        works = refs.cluster([a, b])
        self.assertEqual(len(works), 1)
        self.assertIn('container', works[0]['field_values'])


class Citations(unittest.TestCase):
    def test_forms(self):
        text = ('BM25 (Robertson and Walker, 1994; Robertson et al., 1995) and Eiben and Smith (2015) agree. '
                'Abel (1802 to 1829) was Norwegian. In March 2020 it rained. Toy Models of Superposition (2022) says so.')
        found = {(c[0], c[1], c[2]) for c in refs.citations_in(text)}
        self.assertIn(('Robertson and Walker', '1994', 'parenthetical'), found)
        self.assertIn(('Robertson et al.', '1995', 'parenthetical'), found)
        self.assertIn(('Eiben and Smith', '2015', 'narrative'), found)
        self.assertIn(('Toy Models of Superposition', '2022', 'title'), found)
        self.assertFalse(any(c[0].startswith(('Abel', 'March')) for c in found))

    def test_check_against_page(self):
        entries = [refs.parse_entry('Fisher, R. A. (1925). *Statistical Methods for Research Workers*. Oliver and Boyd.'),
                   refs.parse_entry('Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scand. J. Stat.*, 6(2), 65–70.')]
        page = {'paragraphs': [{'kind': 'p', 'text': 'Fisher (1928) disagreed with (Holm, 1979) and (Wald, 1945).'}]}
        unmatched, mismatch, uncited = refs.check_citations(page, entries)
        self.assertEqual([m['citation'] for m in mismatch], ['Fisher, 1928'])
        self.assertEqual([u['citation'] for u in unmatched], ['Wald, 1945'])
        self.assertEqual([u['first_author'] for u in uncited], ['Fisher, R. A.'])
        self.assertTrue(uncited[0]['surname_mentioned'])


if __name__ == '__main__':
    unittest.main()
