"""Tests for lint helpers and the review ledger, on fixture strings and temporary files."""
import tempfile
import unittest
from pathlib import Path

from tools.analysis import corpus, ledger, lint

W = corpus.load_wiki_module()


def raw_for(body):
    code, masked, _ = corpus.mask(body, W)
    return {'body': body, 'masked': masked, 'masked_code': code, 'line_offset': 0, 'text': body, 'html': ''}


class LintRules(unittest.TestCase):
    def test_zones_and_lines(self):
        raw = raw_for('Intro.\n\n## Part\n\ntext\n\n## References\n\n- A — B (2000).\n')
        self.assertEqual(lint.zones(raw), [False, False, False, False, False, False, True, True, True, True])
        found = list(lint.check_language({}, raw, {}))
        self.assertEqual([(r, s) for r, s, _, _ in found], [('em-dash', 'info')])

    def test_banned_words_and_exceptions(self):
        raw = raw_for('Moreover, the fitness landscape is a "tapestry" here. A crucial point.\n')
        found = [m for _, _, _, m in lint.check_language({}, raw, {})]
        self.assertEqual(len(found), 2)
        self.assertTrue(found[0].startswith('"Moreover"'))
        self.assertTrue(found[1].startswith('"crucial"'))

    def test_math_not_recognised(self):
        raw = raw_for('Costs $5 and $x $ is broken; $y$ is fine and `$z` is code.\n')
        ctx = {'wiki_module': W}
        page = {'links_raw_only': [], 'other_internal_links': []}
        rules = [r for r, _, _, _ in lint.check_math_and_links(page, raw, ctx)]
        self.assertEqual(rules, ['literal-dollar', 'unrecognised-math', 'unrecognised-math'])

    def test_term_variants(self):
        groups = lint.load_terms()
        ctx = {'terms': groups, 'term_counts': {}}
        raw = raw_for('K-means is first. Then k-means runs; data sets and a dataset.\n')
        found = [m for _, _, _, m in lint.check_terms({'slug': 'x'}, raw, ctx)]
        self.assertEqual(len(found), 1)  # K-means at a sentence start is not a variant
        self.assertTrue(found[0].startswith('dataset'))

    def test_term_variants_skip_link_targets(self):
        ctx = {'terms': lint.load_terms(), 'term_counts': {}}
        raw = raw_for('Weights such as [[tf-idf|TF-IDF]] and TF-IDF again.\n')
        self.assertEqual(list(lint.check_terms({'slug': 'x'}, raw, ctx)), [])

    def test_shortcode_alone(self):
        raw = raw_for('{{figure: a.svg | Fine.}}\nText {{figure: b.svg | Not alone.}}\n')
        page = {'figures': [], 'videos': [], 'demos': [], 'artifacts': []}
        ctx = {'shortcode': W.SHORTCODE}
        found = [(r, ln) for r, _, ln, _ in lint.check_shortcodes(page, raw, ctx)]
        self.assertEqual(found, [('unexpanded-shortcode', 2)])


class Ledger(unittest.TestCase):
    def test_add_and_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            for section, slug in (('wiki', 'a'), ('wiki', 'b'), ('library', 'c')):
                d = repo / 'app' / 'content' / section
                d.mkdir(parents=True, exist_ok=True)
                (d / f'{slug}.md').write_text('---\ntitle: X\n---\n', encoding='utf-8')
            path = repo / 'docs' / 'review-ledger.tsv'
            ledger.add('a', 'prose-1', 'agent', 'pass', checks='voice; math', notes='tab\there',
                       date='2026-11-11', path=path, repo=repo)
            ledger.add('c', 'prose-1', 'human:mdb', 'revise', date='2026-11-11', path=path, repo=repo)
            rows = ledger.read(path)
            self.assertEqual(rows[0]['notes'], 'tab here')
            report = ledger.coverage(path=path, repo=repo)['passes']['prose-1']
            self.assertEqual(report['reviewed'], 2)
            self.assertEqual(report['never_reviewed'], {'wiki': ['b'], 'library': []})
            self.assertEqual(report['needs_revision'], ['c'])
            with self.assertRaises(ValueError):
                ledger.add('zzz', 'prose-1', 'agent', 'pass', path=path, repo=repo)
            with self.assertRaises(ValueError):
                ledger.add('a', 'prose-1', 'robot', 'pass', path=path, repo=repo)


if __name__ == '__main__':
    unittest.main()
