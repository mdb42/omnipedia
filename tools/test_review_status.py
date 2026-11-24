"""Unit tests for the review status (app/review_status.py), the pass registry (docs/review-passes.tsv) and its
check in `ledger add` (tools/analysis/ledger.py), the revision counts (app/lastmod.py) and the opening-length
lint (tools/analysis/lint.py). No site build, no git history needed.

    python tools/test_review_status.py
"""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.analysis import corpus, ledger, lint  # noqa: E402

RS = corpus.load_app_module('review_status')
LASTMOD = corpus.load_app_module('lastmod')
HEADER = 'date\tpage\tpass\treviewer\tchecks\tverdict\tnotes\tcontent_sha256\n'
REGISTRY = ('pass\tkind\tchecks\tsince\tsource\n'
            'research-1\tsource-checked\tagainst the source\t2026-11-12\tdocs/x.md\n'
            'review-2\tverified\tproofs and numbers\t2026-11-15\tdocs/y.md\n'
            'review-2@agent:orchestrator\teditorial\thousekeeping\t2026-11-22\tledger\n'
            'edit-1\teditorial\tlinks\t2026-11-15\tledger\n')


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


class Registry(unittest.TestCase):
    def test_site_registry_defines_every_ledger_pass(self):
        reg = RS.read_registry(RS.REGISTRY)
        used = {r['pass'] for r in ledger.read(ledger.LEDGER)}
        self.assertEqual(sorted(used - RS.pass_names(reg)), [], 'define these passes in docs/review-passes.tsv')
        for key, row in reg.items():
            self.assertIn(row['kind'], RS.KINDS, key)
            if '@' in key:
                self.assertIn(key.split('@', 1)[0], reg, f'{key} overrides a pass that is not defined')

    def test_malformed_registry(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'r.tsv'
            p.write_text('pass\tkind\tchecks\tsince\tsource\nx-1\tthorough\tall\t2026-11-01\tdoc\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'kind'):
                RS.read_registry(p)
            p.write_text('pass\tkind\tchecks\tsince\tsource\nx-1\teditorial\t\t2026-11-01\tdoc\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'needs a value'):
                RS.read_registry(p)

    def test_override_by_reviewer(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'r.tsv'
            p.write_text(REGISTRY, encoding='utf-8')
            reg = RS.read_registry(p)
        self.assertEqual(RS.definition(reg, 'review-2', 'agent:claude-opus-5.5')['kind'], 'verified')
        self.assertEqual(RS.definition(reg, 'review-2', 'agent:orchestrator')['kind'], 'editorial')
        self.assertIsNone(RS.definition(reg, 'nope-1', 'agent'))
        self.assertEqual(RS.pass_names(reg), {'research-1', 'review-2', 'edit-1'})


class LedgerAdd(unittest.TestCase):
    def test_add_refuses_a_pass_not_in_the_registry(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            (repo / 'app' / 'content' / 'wiki').mkdir(parents=True)
            (repo / 'app' / 'content' / 'wiki' / 'a.md').write_text('---\ntitle: A\n---\nText.\n', encoding='utf-8')
            reg = repo / 'review-passes.tsv'
            reg.write_text(REGISTRY, encoding='utf-8')
            path = repo / 'docs' / 'review-ledger.tsv'
            with self.assertRaises(ValueError) as cm:
                ledger.add('a', 'made-up-1', 'agent', 'pass', path=path, repo=repo, registry_path=reg)
            msg = str(cm.exception)
            self.assertIn("unknown pass 'made-up-1'", msg)
            self.assertIn('kind is one of', msg)          # says how to add one
            self.assertIn(str(reg), msg)
            self.assertFalse(path.exists(), 'nothing written')
            ledger.add('a', 'research-1', 'agent', 'pass', path=path, repo=repo, registry_path=reg)
            self.assertEqual([r['pass'] for r in ledger.read(path)], ['research-1'])
            with self.assertRaises(ValueError):        # an override's full key is not a pass name
                ledger.add('a', 'review-2@agent:orchestrator', 'agent', 'pass', path=path, repo=repo,
                           registry_path=reg)


class Status(unittest.TestCase):
    def build(self, ledger_rows, files, registry=REGISTRY, revisions=None, ledger_text=None):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        root = Path(d.name)
        pages = {}
        for slug, text in files.items():
            p = root / 'content' / 'wiki' / f'{slug}.md'
            p.parent.mkdir(parents=True, exist_ok=True)
            if text is not None:
                p.write_bytes(text.encode('utf-8'))
            pages[slug] = p
        led = root / 'ledger.tsv'
        if ledger_text is not False:
            led.write_text(ledger_text or HEADER + ''.join('\t'.join(r) + '\n' for r in ledger_rows), encoding='utf-8')
        reg = root / 'passes.tsv'
        if registry is not None:
            reg.write_text(registry, encoding='utf-8')
        return RS.ReviewStatus(pages, led, reg, revisions)

    def test_hash_matched_changed_unknown_and_missing(self):
        text = '---\ntitle: A\n---\nBody.\n'
        rows = [
            ('2026-11-12', 'same', 'research-1', 'agent', '', 'pass', '', sha(text)),
            ('2026-11-12', 'edited', 'research-1', 'agent', '', 'pass', '', sha('older text\n')),
            ('2026-11-12', 'nohash', 'research-1', 'agent', '', 'pass', ''),          # a seven-field row
            ('2026-11-12', 'gone', 'research-1', 'agent', '', 'pass', '', sha(text)),
        ]
        crlf = text.replace('\n', '\r\n')   # a Windows checkout: hashed as git stores it
        st = self.build(rows, {'same': crlf, 'edited': text, 'nohash': text, 'gone': None, 'never': text})
        self.assertIs(st.get('same')['changed_since_review'], False)
        self.assertIs(st.get('edited')['changed_since_review'], True)
        self.assertIsNone(st.get('nohash')['changed_since_review'])
        self.assertIsNone(st.get('gone')['changed_since_review'])
        self.assertEqual(st.get('never')['reviews'], [])
        self.assertIsNone(st.get('never')['last_reviewed'])
        self.assertIn('unchanged since its last review', st.get('same')['summary'])
        self.assertIn('changed since its last review', st.get('edited')['summary'])
        self.assertIn('not known whether', st.get('nohash')['summary'])
        self.assertTrue(st.get('never')['summary'].startswith('No review recorded'))

    def test_kinds_latest_row_and_summary(self):
        text = 'x\n'
        rows = [
            ('2026-11-12', 'p', 'research-1', 'agent:a', '', 'revise', '', sha('old\n')),
            ('2026-11-15', 'p', 'review-2', 'agent:b', '', 'revise', '', sha('old\n')),
            ('2026-11-15', 'p', 'review-2', 'agent:b', '', 'pass', '', sha(text)),     # later in the file wins
            ('2026-11-22', 'p', 'review-2', 'agent:orchestrator', '', 'pass', '', sha(text)),
            ('2026-11-20', 'p', 'unregistered-1', 'agent', '', 'pass', '', sha(text)),  # counts for nothing
        ]
        st = self.build(rows, {'p': text}, revisions={'app/content/wiki/p.md': {'revisions': 6, 'first': '2026-11-09'}})
        s = st.get('p')
        self.assertEqual([r['kind'] for r in s['reviews']], ['verified', 'source-checked', 'editorial'])
        verified = s['reviews'][0]
        self.assertEqual((verified['date'], verified['verdict'], verified['passes']), ('2026-11-15', 'pass', ['review-2']))
        self.assertEqual(s['reviews'][2]['passes'], ['review-2'])      # the orchestrator's rows, as editorial
        self.assertEqual(s['last_reviewed'], '2026-11-22')
        self.assertIs(s['changed_since_review'], False)
        self.assertEqual((s['revisions'], s['first_published']), (6, '2026-11-09'))
        self.assertEqual(s['summary'], 'Mathematics and numbers verified independently (15 Nov 2026); checked against '
                                       'its sources (12 Nov 2026); editorial review (22 Nov 2026); unchanged since '
                                       'its last review; 6 revisions.')
        self.assertEqual(s['line'], 'Reviewed: verified, 15 Nov 2026 · checked against sources, 12 Nov 2026 · '
                                    'editorial review, 22 Nov 2026 · 6 revisions')
        self.assertNotIn('line', st.public('p'))

    def test_missing_files_give_nulls_not_errors(self):
        rows = [('2026-11-12', 'p', 'research-1', 'agent', '', 'pass', '', sha('x\n'))]
        no_ledger = self.build(rows, {'p': 'x\n'}, ledger_text=False)
        self.assertIsNone(no_ledger.get('p')['reviews'])
        self.assertIsNone(no_ledger.get('p')['revisions'])
        self.assertEqual(no_ledger.get('p')['summary'], 'Review record unavailable.')
        self.assertIsNone(no_ledger.get('p')['line'])
        no_registry = self.build(rows, {'p': 'x\n'}, registry=None,
                                 revisions={'app/content/wiki/p.md': {'revisions': 1, 'first': '2026-11-01'}})
        self.assertIsNone(no_registry.get('p')['reviews'])
        self.assertEqual(no_registry.get('p')['summary'], 'Review record unavailable; 1 revision.')
        self.assertEqual(no_registry.get('p')['line'], '1 revision')
        no_revisions = self.build(rows, {'p': 'x\n'})
        self.assertIsNone(no_revisions.get('p')['revisions'])
        self.assertNotIn('revision', no_revisions.get('p')['summary'])
        self.assertIsNone(RS.build({'p': {'section': 'wiki'}}, ledger=Path('/no/such/ledger.tsv'), registry=None,
                                   revisions={}).get('p')['reviews'])

    def test_aliases_follow_renamed_slugs(self):
        rows = [('2026-11-12', 'old-name', 'research-1', 'agent', '', 'pass', '', sha('x\n'))]
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        p = Path(d.name) / 'new-name.md'
        p.write_text('x\n', encoding='utf-8')
        led, reg = Path(d.name) / 'l.tsv', Path(d.name) / 'r.tsv'
        led.write_text(HEADER + '\t'.join(rows[0]) + '\n', encoding='utf-8')
        reg.write_text(REGISTRY, encoding='utf-8')
        st = RS.ReviewStatus({'new-name': p}, led, reg, None, aliases={'old-name': 'new-name'})
        self.assertIs(st.get('new-name')['changed_since_review'], False)


class Revisions(unittest.TestCase):
    def test_parse_follows_renames_and_counts_commits(self):
        log = ('\x00c4 2026-11-20\nM\tapp/content/library/b.md\nM\tapp/content/wiki/a.md\n'
               '\x00c3 2026-11-15\nR097\tapp/content/research/b.md\tapp/content/library/b.md\n'
               '\x00c2 2026-11-10\nM\tapp/content/research/b.md\n'
               '\x00c1 2026-11-09\nA\tapp/content/research/b.md\nA\tapp/content/wiki/a.md\n')
        out = LASTMOD.parse_revisions(log)
        self.assertEqual(out['app/content/library/b.md'], {'revisions': 4, 'first': '2026-11-09'})
        self.assertEqual(out['app/content/wiki/a.md'], {'revisions': 2, 'first': '2026-11-09'})
        self.assertNotIn('app/content/research/b.md', out)

    def test_load_missing_or_corrupt(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(LASTMOD.load_revisions(Path(d) / 'none.json'), {})
            bad = Path(d) / 'bad.json'
            bad.write_text('{', encoding='utf-8')
            self.assertEqual(LASTMOD.load_revisions(bad), {})
            good = Path(d) / 'good.json'
            good.write_text(json.dumps({'app/content/wiki/a.md': {'revisions': 2, 'first': '2026-11-09'}}))
            self.assertEqual(LASTMOD.load_revisions(good)['app/content/wiki/a.md']['revisions'], 2)


class OpeningLength(unittest.TestCase):
    def test_first_paragraph_skips_headings_figures_tables_lists_and_code(self):
        body = ('## Overview\n\n{{figure: a.svg | Caption}}\n\n{{video: abcdefghijk | Talk}}\n\n'
                '{{demo: walk | Demo}}\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n- one\n- two\n\n1. first\n\n'
                '```\ncode here\n\nmore code\n```\n\nThe opening paragraph\ncontinues here.\n\nSecond paragraph.\n')
        text, i = lint.opening_paragraph(body)
        self.assertEqual(text, 'The opening paragraph\ncontinues here.')
        self.assertEqual(body.split('\n')[i], 'The opening paragraph')

    def test_math_spans_count_as_one_word(self):
        self.assertEqual(lint.opening_words('The mean $\\bar x = \\sum_i x_i / n$ is unbiased.'), 5)
        self.assertEqual(lint.opening_words('So $$\\operatorname{Var}(\\bar x) = \\sigma^2 / n,$$ which shrinks.'), 4)
        self.assertEqual(lint.opening_words('See [[standard-error|the standard error]] and [this note](https://x.org/a-b).'), 7)
        self.assertEqual(lint.opening_words("It costs 1,000 words; don't count -- dashes."), 7)

    def test_check_flags_over_130_words_only(self):
        def run(n_words, maths=0):
            body = '# Title\n\n' + ' '.join(['word'] * n_words + ['$x^2 + y^2$'] * maths) + '\n'
            raw = {'body': body, 'line_offset': 4}
            return list(lint.check_opening({}, raw, {}))
        self.assertEqual(run(130), [])
        self.assertEqual(run(120, maths=10), [])           # ten formulas are ten words, not forty
        found = run(125, maths=6)
        self.assertEqual([(r, s, line) for r, s, line, _ in found], [('opening-length', 'warn', 7)])
        self.assertIn('131 words', found[0][3])


if __name__ == '__main__':
    unittest.main(verbosity=1)
