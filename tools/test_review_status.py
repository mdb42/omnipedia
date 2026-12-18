"""Unit tests for the review status (app/review_status.py), the review hash (review_sha256), the pass registry
(docs/review-passes.tsv) and its check in `ledger add` (tools/analysis/ledger.py), the ledger's review_sha256
column and its backfill (tools/analysis/rehash_ledger.py, on a temporary git repository), the revision counts
(app/lastmod.py) and the opening-length lint (tools/analysis/lint.py). No site build.

    python tools/test_review_status.py
"""
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.analysis import corpus, ledger, lint, rehash_ledger  # noqa: E402

RS = corpus.load_app_module('review_status')
LASTMOD = corpus.load_app_module('lastmod')
HEADER = 'date\tpage\tpass\treviewer\tchecks\tverdict\tnotes\tcontent_sha256\n'
HEADER9 = 'date\tpage\tpass\treviewer\tchecks\tverdict\tnotes\tcontent_sha256\treview_sha256\n'
REGISTRY = ('pass\tkind\tchecks\tsince\tsource\n'
            'research-1\tsource-checked\tagainst the source\t2026-11-12\tdocs/x.md\n'
            'review-2\tverified\tproofs and numbers\t2026-11-15\tdocs/y.md\n'
            'review-2@agent:orchestrator\teditorial\thousekeeping\t2026-11-22\tledger\n'
            'edit-1\teditorial\tlinks\t2026-11-15\tledger\n')


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def rsha(text):
    return RS.review_sha256(text.encode('utf-8'))


PAGE = ('---\ntitle: Alpha\nsummary: The first.\ntags: a, b\ntype: article\ntopic: unit-1\ncourse: csc-1\n'
        'order: 3\n---\nAlpha links to [[beta]].\n\ntopic: not frontmatter\n')


class ReviewHash(unittest.TestCase):
    def test_tree_keys_do_not_count(self):
        h = rsha(PAGE)
        self.assertRegex(h, r'^[0-9a-f]{64}$')
        moved = PAGE.replace('topic: unit-1', 'parent: unit-1').replace('course: csc-1\n', '')
        for edit in (moved, PAGE.replace('order: 3', 'order: 4'), PAGE.replace('topic: unit-1\n', ''),
                     PAGE.replace('topic: unit-1', 'topic: unit-2'), PAGE.replace('topic: unit-1', 'topic:unit-1')):
            self.assertEqual(rsha(edit), h, edit)
        # The same as hashing the text with those lines gone.
        stripped = '---\ntitle: Alpha\nsummary: The first.\ntags: a, b\ntype: article\n---\n' + PAGE.split('---\n', 2)[2]
        self.assertEqual(h, sha(stripped))
        self.assertNotEqual(h, sha(PAGE))       # the source hash is a different thing

    def test_what_a_reader_sees_counts(self):
        h = rsha(PAGE)
        for old, new in (('title: Alpha', 'title: Alpha!'), ('The first.', 'The first one.'), ('tags: a, b', 'tags: a'),
                         ('type: article', 'type: topic'), ('[[beta]]', '[[gamma]]'), ('links to', 'points to'),
                         ('topic: not frontmatter', 'topic: changed in the body')):
            self.assertNotEqual(rsha(PAGE.replace(old, new)), h, (old, new))
        self.assertNotEqual(rsha(PAGE.replace('tags: a, b\n', 'tags: a, b\ndate: 2026-01-01\n')), h)

    def test_body_lines_like_keys_stay(self):
        a = '---\ntitle: A\n---\nBody.\ntopic: x\n'
        b = '---\ntitle: A\n---\nBody.\ntopic: y\n'
        self.assertNotEqual(rsha(a), rsha(b))
        self.assertEqual(rsha(a), sha(a))       # nothing to remove: the review hash is the source hash

    def test_crlf_reads_as_lf(self):
        self.assertEqual(rsha(PAGE.replace('\n', '\r\n')), rsha(PAGE))

    def test_no_review_hash(self):
        for text in ('No frontmatter at all.\n',
                     '---\ntitle: A\nBody with no closing line.\n',
                     '--\ntitle: A\n---\nBody.\n',
                     '---\ntitle: A\n---Body.\n',
                     '---\n---\nBody.\n',
                     '---\ntitle: A\ntopic: x\ntopic: y\n---\nBody.\n',     # duplicate keys
                     '---\ntitle: A\ntitle: B\n---\nBody.\n'):
            self.assertIsNone(rsha(text), text)
        self.assertIsNone(RS.review_sha256(b'---\ntitle: \xff\n---\nx\n'))   # not UTF-8

    def test_other_line_breaks_give_no_review_hash(self):
        """The site splits the block with splitlines(): a U+2028 inside a `topic:` line starts a `title:` line there,
        so dropping the "topic line" would drop the title too and hide a title edit (Codex review of #374)."""
        for sep in ('\u2028', '\u2029', '\x85', '\x0b', '\x0c', '\x1c', '\r'):
            text = f'---\ntopic: unit{sep}title: Alpha\n---\nBody.\n'
            self.assertIsNone(rsha(text), repr(sep))
            self.assertIs(RS.changed(text.replace('Alpha', 'Beta').encode('utf-8'), sha(text), 'a' * 64), True)
        self.assertIsNotNone(rsha('---\ntitle: A\n---\nBody\u2028with a separator in the body.\n'))

    def test_empty_block_does_not_reach_into_the_body(self):
        """An empty block's regex match runs to a later `---` (a horizontal rule): no review hash, so an edit to a
        body line that looks like a tree key still counts (Codex review of #374)."""
        text = '---\n---\ntopic: this is body text\n---\nMore body text\n'
        self.assertIsNone(rsha(text))
        self.assertIs(RS.changed(text.replace('this is', 'this was').encode('utf-8'), sha(text), 'a' * 64), True)
        self.assertIsNone(rsha('---\n \n---\nBody.\n'))                   # a blank block
        self.assertIsNotNone(rsha('---\ntitle: A\n---\n---\nBody after a rule.\n'))   # a rule after a real block

    def test_changed(self):
        moved = PAGE.replace('topic: unit-1', 'parent: unit-1').encode('utf-8')
        self.assertIs(RS.changed(moved, sha(PAGE), rsha(PAGE)), False)
        self.assertIs(RS.changed(moved, sha(PAGE), None), True)               # no review hash: the source hash
        self.assertIs(RS.changed(moved, sha(PAGE), ''), True)
        self.assertIsNone(RS.changed(moved, '', None))
        bad = b'no frontmatter\n'
        self.assertIs(RS.changed(bad, sha('no frontmatter\n'), 'a' * 64), False)   # the file has none: source hash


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
    def build(self, ledger_rows, files, registry=REGISTRY, revisions=None, ledger_text=None, header=HEADER,
              source_only=False):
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
            led.write_text(ledger_text or header + ''.join('\t'.join(r) + '\n' for r in ledger_rows), encoding='utf-8')
        reg = root / 'passes.tsv'
        if registry is not None:
            reg.write_text(registry, encoding='utf-8')
        return RS.ReviewStatus(pages, led, reg, revisions, source_only=source_only)

    def test_review_hash_compared_when_the_row_has_one(self):
        moved = PAGE.replace('topic: unit-1', 'parent: unit-1')
        retitled = moved.replace('title: Alpha', 'title: Beta')
        rows = [
            ('2026-11-12', 'moved', 'research-1', 'agent', '', 'pass', '', sha(PAGE), rsha(PAGE)),
            ('2026-11-12', 'retitled', 'research-1', 'agent', '', 'pass', '', sha(PAGE), rsha(PAGE)),
            ('2026-11-12', 'old-row', 'research-1', 'agent', '', 'pass', '', sha(PAGE)),          # eight fields
            ('2026-11-12', 'older-row', 'research-1', 'agent', '', 'pass', ''),                  # seven fields
            ('2026-11-12', 'same', 'research-1', 'agent', '', 'pass', '', sha(PAGE), rsha(PAGE)),
            ('2026-11-12', 'broken', 'research-1', 'agent', '', 'pass', '', sha(PAGE), rsha(PAGE)),
        ]
        files = {'moved': moved, 'retitled': retitled, 'old-row': moved, 'older-row': moved, 'same': PAGE,
                 'broken': PAGE.replace('title: Alpha', 'title: Alpha\ntitle: Alpha')}
        st = self.build(rows, files, header=HEADER9)
        got = {s: st.get(s)['changed_since_review'] for s in files}
        self.assertEqual(got, {'moved': False, 'retitled': True, 'old-row': True, 'older-row': None, 'same': False,
                               'broken': True})
        self.assertIn('unchanged since its last review', st.get('moved')['summary'])
        before = self.build(rows, files, header=HEADER9, source_only=True)   # as before release 2
        self.assertEqual({s: before.get(s)['changed_since_review'] for s in files},
                         dict(got, moved=True))
        self.assertEqual({s: before.get(s)['reviews'] for s in files}, {s: st.get(s)['reviews'] for s in files})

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


class LedgerColumns(unittest.TestCase):
    def repo(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        repo = Path(d.name)
        (repo / 'app' / 'content' / 'wiki').mkdir(parents=True)
        (repo / 'app' / 'content' / 'wiki' / 'a.md').write_bytes(PAGE.replace('\n', '\r\n').encode('utf-8'))
        reg = repo / 'review-passes.tsv'
        reg.write_text(REGISTRY, encoding='utf-8')
        return repo, reg, repo / 'docs' / 'review-ledger.tsv'

    def test_add_writes_both_hashes(self):
        repo, reg, path = self.repo()
        row = ledger.add('a', 'research-1', 'agent', 'pass', path=path, repo=repo, registry_path=reg)
        self.assertEqual((row['content_sha256'], row['review_sha256']), (sha(PAGE), rsha(PAGE)))
        self.assertEqual(path.read_text(encoding='utf-8').split('\n')[0], '\t'.join(ledger.FIELDS))
        (r,) = ledger.read(path)
        self.assertEqual((r['content_sha256'], r['review_sha256']), (sha(PAGE), rsha(PAGE)))

    def test_add_reads_the_page_once(self):
        """Both hashes come from one read, so a save between them cannot pair two versions (Codex review of #374)."""
        repo, reg, path = self.repo()
        reads = []
        real = Path.read_bytes

        def counting(self_):
            if self_.suffix == '.md':
                reads.append(self_.name)
            return real(self_)
        from unittest import mock
        with mock.patch.object(Path, 'read_bytes', counting):
            ledger.add('a', 'research-1', 'agent', 'pass', path=path, repo=repo, registry_path=reg)
        self.assertEqual(reads, ['a.md'])

    def test_add_without_a_review_hash_leaves_it_empty(self):
        repo, reg, path = self.repo()
        (repo / 'app' / 'content' / 'wiki' / 'a.md').write_text('no frontmatter\n', encoding='utf-8')
        row = ledger.add('a', 'research-1', 'agent', 'pass', path=path, repo=repo, registry_path=reg)
        self.assertEqual(row['review_sha256'], '')
        self.assertEqual(ledger.read(path)[0]['review_sha256'], '')

    def test_older_headers_gain_the_column_and_keep_their_rows(self):
        for old in (ledger.FIELDS[:7], ledger.FIELDS[:8]):
            repo, reg, path = self.repo()
            path.parent.mkdir()
            rows = ['2026-11-11\ta\tresearch-1\tagent\tv\tpass\tseven',
                    '2026-11-11\ta\tresearch-1\tagent\tv\tpass\teight\t' + sha(PAGE)][:len(old) - 6]
            path.write_bytes(('\t'.join(old) + '\r\n' + ''.join(r + '\r\n' for r in rows)).encode('utf-8'))
            ledger.add('a', 'research-1', 'agent', 'pass', date='2026-11-12', path=path, repo=repo, registry_path=reg)
            lines = path.read_bytes().split(b'\n')
            self.assertEqual(lines[0], '\t'.join(ledger.FIELDS).encode('utf-8') + b'\r')
            self.assertEqual(lines[1:1 + len(rows)], [r.encode('utf-8') + b'\r' for r in rows])
            got = ledger.read(path)
            self.assertIsNone(got[0]['review_sha256'])
            self.assertEqual(got[-1]['review_sha256'], rsha(PAGE))


def _rmtree(path):
    def writable(func, p, _):
        os.chmod(p, stat.S_IWRITE)   # git makes its object files read-only
        func(p)
    shutil.rmtree(path, onerror=writable)


class Backfill(unittest.TestCase):
    """rehash_ledger.py on a temporary git repository: a page edited, moved in the tree, renamed (git mv and
    SLUG_ALIASES) and deleted; rows matched by their content_sha256 anywhere in the page's history."""

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=self.root, check=True, capture_output=True).stdout

    def put(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode('utf-8'))

    def commit(self, message):
        self.git('add', '-A')
        self.git('commit', '-q', '-m', message)

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='omni-rehash-'))
        self.addCleanup(_rmtree, self.root)
        self.git('init', '-q', '-b', 'main')
        for k, v in (('user.name', 'Test'), ('user.email', 't@example.com'), ('core.autocrlf', 'false')):
            self.git('config', k, v)
        self.put('app/routes.py', 'SLUG_ALIASES = {}\n')
        v1 = PAGE
        self.put('app/content/wiki/old-name.md', v1)
        self.put('app/content/library/gone.md', '---\ntitle: Gone\n---\nText.\n')
        self.commit('v1')
        v2 = PAGE.replace('Alpha links', 'Alpha now links')
        self.put('app/content/wiki/old-name.md', v2)
        self.commit('v2')
        self.git('mv', 'app/content/wiki/old-name.md', 'app/content/library/new-name.md')
        self.put('app/routes.py', "SLUG_ALIASES = {'old-name': 'new-name'}\n")
        self.commit('rename')
        v3 = v2.replace('topic: unit-1', 'parent: unit-1')
        self.put('app/content/library/new-name.md', v3)
        self.git('rm', '-q', 'app/content/library/gone.md')
        self.commit('move in the tree; delete gone')
        uncommitted = v3.replace('title: Alpha', 'title: Alpha draft')
        self.put('app/content/library/new-name.md', uncommitted)
        self.versions = (v1, v2, v3, uncommitted)
        rows = [
            '2026-11-01\told-name\tprose-1\tagent\tc\tpass\tseven fields',
            '2026-11-02\told-name\tprose-1\tagent\tc\tpass\tv1 by the old slug\t' + sha(v1),
            '2026-11-03\tnew-name\tprose-1\tagent\tc\tpass\tv2 across the rename\t' + sha(v2),
            '2026-11-04\tnew-name\tprose-1\tagent\tc\tpass\tv3\t' + sha(v3),
            '2026-11-05\tnew-name\tprose-1\tagent\tc\tpass\tthe working tree\t' + sha(uncommitted),
            '2026-11-06\tgone\tprose-1\tagent\tc\tpass\ta deleted page\t' + sha('---\ntitle: Gone\n---\nText.\n'),
            '2026-11-07\tnew-name\tprose-1\tagent\tc\tpass\tnever committed\t' + sha('other text\n'),
            '2026-11-08\tnew-name\tprose-1\tagent\tc\tpass\tstale review hash\t' + sha(v1) + '\t' + 'f' * 64,
        ]
        self.ledger = self.root / 'docs' / 'review-ledger.tsv'
        self.ledger.parent.mkdir()
        self.ledger.write_bytes(('\t'.join(ledger.FIELDS[:8]) + '\r\n' + ''.join(r + '\r\n' for r in rows))
                                .encode('utf-8'))
        self.rows = rows

    def test_backfill(self):
        v1, v2, v3, uncommitted = self.versions
        report = rehash_ledger.rehash(self.ledger, self.root)
        self.assertEqual((report['rows'], report['hashed'], report['matched']), (8, 7, 6))
        self.assertEqual(report['unmatched'], [(8, 'new-name', 'no blob with this content_sha256')])
        lines = self.ledger.read_bytes().split(b'\r\n')
        self.assertEqual(lines[0].decode(), '\t'.join(ledger.FIELDS))
        self.assertEqual(lines[1].decode(), self.rows[0])                       # no hash: byte for byte
        self.assertEqual(lines[7].decode(), self.rows[6])                       # unmatched: still eight fields
        self.assertEqual(lines[-1], b'')
        got = [r['review_sha256'] for r in ledger.read(self.ledger)]
        self.assertEqual(got, [None, rsha(v1), rsha(v2), rsha(v3), rsha(uncommitted),
                               rsha('---\ntitle: Gone\n---\nText.\n'), None, rsha(v1)])
        self.assertEqual(rsha(v2), rsha(v3))                                    # a move in the tree only
        before = self.ledger.read_bytes()
        again = rehash_ledger.rehash(self.ledger, self.root)
        self.assertFalse(again['changed'])
        self.assertEqual(self.ledger.read_bytes(), before)                     # idempotent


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
