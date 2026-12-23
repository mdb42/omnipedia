"""Tests for lint helpers and the review ledger, on fixture strings and temporary files."""
import hashlib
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

    def test_eponym_dash(self):
        body = ('Kruskal-Wallis and Mann–Whitney; Shalev-Shwartz is one person; "the Gauss-Markov result" is quoted;'
                ' `Box-Cox` is code.\n\n## References\n\n- Kruskal-Wallis (1952).\n')
        found = list(lint.check_eponym_dash({}, raw_for(body), {}))
        self.assertEqual([(r, ln) for r, _, ln, _ in found], [('eponym-dash', 1)])
        self.assertIn('Kruskal-Wallis', found[0][3])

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

    def test_control_characters(self):
        # \to mangled by a shell: a tab inside math. CRLF line ends are fine; a lone CR is not.
        data = 'Line one.\r\nThe map $f: A \x09o B$.\r\nOK.\n$\\lvert x \x0dvert$ and \x08eta.\n'.encode('utf-8')
        self.assertEqual(lint.control_characters(data), [(2, 0x09), (4, 0x0d), (4, 0x08)])
        self.assertEqual(lint.control_characters(b'Clean\r\ntext\n'), [])
        raw = raw_for('Fine.\nThe map $f: A \x09o B$.\n')
        found = [(r, s, ln) for r, s, ln, _ in lint.check_control_chars({}, raw, {})]
        self.assertEqual(found, [('control-characters', 'error', 2)])
        self.assertIn('tab (0x09)', next(lint.check_control_chars({}, raw, {}))[3])

    def split_lines(self, body):
        raw = raw_for(body)
        return [ln for _, _, ln, _ in lint.check_split_math({}, raw, {'wiki_module': W})]

    def test_split_math_ignores_currency_escapes_and_code(self):
        self.assertEqual(self.split_lines('It costs $5, or $3.50 with $x$ off.\n'), [])
        self.assertEqual(self.split_lines('A price of \\$12 and $y$ here.\n'), [])
        self.assertEqual(self.split_lines('Shell `echo $HOME` and `$` alone, then $z$.\n'), [])
        self.assertEqual(self.split_lines('```\nprice=$1; x=$y\n```\n$$\na $ b\n$$\n'), [])

    def test_split_math_finds_a_split_formula(self):
        # \neq mangled into a newline: one inline formula across two lines.
        body = 'Fine $a$ here.\nWe need $x \neq y$ always.\n'
        self.assertEqual(body.count('\n'), 3)
        self.assertEqual(self.split_lines(body), [2, 3])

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
            # Each new row records the hash of the page as git would store it (CRLF read as LF).
            self.assertEqual(rows[0]['content_sha256'],
                             hashlib.sha256(b'---\ntitle: X\n---\n').hexdigest())

    def test_hash_column_keeps_older_rows(self):
        """An older ledger (seven columns) gains the header name; its rows are left byte for byte."""
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            d = repo / 'app' / 'content' / 'wiki'
            d.mkdir(parents=True)
            (d / 'a.md').write_bytes(b'---\r\ntitle: X\r\n---\r\n')
            path = repo / 'docs' / 'review-ledger.tsv'
            path.parent.mkdir()
            old_row = '2026-11-11\ta\tprose-1\tagent\tvoice\tpass\tolder row'
            path.write_bytes(('\t'.join(ledger.OLD_FIELDS) + '\r\n' + old_row + '\r\n').encode('utf-8'))
            ledger.add('a', 'prose-1', 'agent', 'revise', date='2026-11-12', path=path, repo=repo)
            lines = path.read_bytes().split(b'\n')
            self.assertEqual(lines[0], '\t'.join(ledger.FIELDS).encode('utf-8') + b'\r')
            self.assertEqual(lines[1], old_row.encode('utf-8') + b'\r')
            rows = ledger.read(path)
            self.assertIsNone(rows[0]['content_sha256'])
            self.assertEqual(rows[1]['content_sha256'], hashlib.sha256(b'---\ntitle: X\n---\n').hexdigest())
            self.assertEqual(ledger.coverage(path=path, repo=repo)['passes']['prose-1']['reviewed'], 1)


if __name__ == '__main__':
    unittest.main()
