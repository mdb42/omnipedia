"""Acceptance tests for the warehouse loader (tools/db/load.py, migrations 0002 onwards), tests 1-8 of
docs/db-schema-draft.md plus the passages (0003) and the bibliography (0004), against a LOCAL throwaway database, never Azure.

    .venv\\Scripts\\python.exe tools\\db\\test_load.py

Needs SQL Server on this machine (localhost\\SQLEXPRESS, Windows authentication, ODBC Driver 18; set
DB_TEST_SERVER for another instance). It creates the database omni_test, applies every migration with
migrate.py, runs the tests and drops the database. Without sqlalchemy, pyodbc or a reachable server (as in
CI) every test is skipped. Most tests build small git repositories in a temporary folder; the
RealRepository tests load this repository's HEAD (about a minute per load).
"""
import contextlib
import hashlib
import io
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from urllib.parse import quote_plus

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
DB_NAME = 'omni_test'
SERVER = os.environ.get('DB_TEST_SERVER', r'localhost\SQLEXPRESS')

try:
    import pyodbc
    from sqlalchemy import create_engine, text
except ImportError:  # CI installs only the production packages
    pyodbc = None

import update_page_lock as L  # noqa: E402

ENGINE = None


def _odbc(database):
    return (f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={SERVER};DATABASE={database};'
            'Trusted_Connection=yes;TrustServerCertificate=yes')


def setUpModule():
    global ENGINE, load, migrate
    if pyodbc is None:
        raise unittest.SkipTest('sqlalchemy or pyodbc is not installed')
    try:
        master = pyodbc.connect(_odbc('master'), timeout=5, autocommit=True)
    except pyodbc.Error as e:
        raise unittest.SkipTest(f'no local SQL Server at {SERVER}: {e.args[0]}')
    # Point every tool at the throwaway database, before common.py is imported: with DB_URL set, it does
    # not read .env at all.
    os.environ['DB_URL'] = 'mssql+pyodbc:///?odbc_connect=' + quote_plus(_odbc(DB_NAME))
    _drop(master)
    master.execute(f'CREATE DATABASE {DB_NAME}')
    master.close()
    import load
    import migrate
    migrate.main(apply=True)
    ENGINE = create_engine(os.environ['DB_URL'])
    assert ENGINE.url.query['odbc_connect'].find(f'DATABASE={DB_NAME};') > 0


def _drop(master):
    master.execute(f"IF DB_ID('{DB_NAME}') IS NOT NULL BEGIN "
                   f'ALTER DATABASE {DB_NAME} SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE {DB_NAME}; END')


def tearDownModule():
    if ENGINE is not None:
        ENGINE.dispose()
        master = pyodbc.connect(_odbc('master'), timeout=5, autocommit=True)
        _drop(master)
        master.close()


# ---------------------------------------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------------------------------------

# Every table the loader writes, children before parents, so they can be emptied in this order.
LOADED = ['bib.citation_locator', 'bib.citation', 'bib.note_source', 'bib.work_alias', 'bib.work_url',
          'bib.work_author', 'bib.work',
          'content.passage', 'content.link', 'content.section', 'content.page_tag', 'content.tag',
          'content.page_alias', 'content.page_revision', 'content.page']
STAGED = ['stage.page', 'stage.page_tag', 'stage.section', 'stage.link', 'stage.page_revision', 'stage.page_alias',
          'stage.passage', 'stage.work', 'stage.work_author', 'stage.work_url', 'stage.work_alias', 'stage.citation',
          'stage.citation_locator', 'stage.note_source']


def reset():
    """Empty every table the loader writes, as before a clean rebuild."""
    with ENGINE.begin() as c:
        c.execute(text('UPDATE content.page SET current_revision_id = NULL, topic_page_id = NULL'))
        for t in LOADED + STAGED + ['meta.[load]']:
            c.execute(text(f'DELETE FROM {t}'))


def rows(sql, **params):
    with ENGINE.connect() as c:
        return [tuple(r) for r in c.execute(text(sql), params)]


def one(sql, **params):
    return rows(sql, **params)[0][0]


def snapshot():
    """Every row of every table the loader reconciles, ids included."""
    return {t: rows(f'SELECT * FROM {t} ORDER BY 1, 2') for t in LOADED}


def logical():
    """content.* with integer ids replaced by natural keys (uids, commits, ordinals, names)."""
    return {
        'page': rows("""SELECT p.page_uid, p.section, p.slug, p.type, p.title, p.summary, t.page_uid, p.course,
                               p.sort_order, p.note_date, p.authors_text, p.source_url, p.word_count,
                               p.publication_status, r.git_commit_sha, p.content_sha256
                        FROM content.page p LEFT JOIN content.page t ON t.page_id = p.topic_page_id
                        LEFT JOIN content.page_revision r ON r.revision_id = p.current_revision_id
                        ORDER BY p.page_uid"""),
        'alias': rows("""SELECT a.old_route, p.page_uid FROM content.page_alias a
                         JOIN content.page p ON p.page_id = a.page_id ORDER BY a.old_route"""),
        'revision': rows("""SELECT p.page_uid, r.git_commit_sha, r.git_blob_sha, r.source_path, r.authored_at,
                                   r.committed_at, r.author_name, r.commit_message, r.written_by, r.reviewed_by,
                                   r.content_sha256
                            FROM content.page_revision r JOIN content.page p ON p.page_id = r.page_id
                            ORDER BY p.page_uid, r.git_commit_sha"""),
        'section': rows("""SELECT p.page_uid, s.ordinal, s.heading, s.level, s.word_count FROM content.section s
                           JOIN content.page p ON p.page_id = s.page_id ORDER BY p.page_uid, s.ordinal"""),
        'tag': rows("""SELECT p.page_uid, t.name FROM content.page_tag pt JOIN content.tag t ON t.tag_id = pt.tag_id
                       JOIN content.page p ON p.page_id = pt.page_id ORDER BY p.page_uid, t.name"""),
        'link': rows("""SELECT f.page_uid, l.ordinal, s.ordinal, l.raw_target, t.page_uid, l.anchor_text
                        FROM content.link l JOIN content.page f ON f.page_id = l.from_page_id
                        JOIN content.section s ON s.section_id = l.from_section_id
                        LEFT JOIN content.page t ON t.page_id = l.to_page_id ORDER BY f.page_uid, l.ordinal"""),
        'passage': rows("""SELECT p.page_uid, x.ordinal, s.ordinal, x.text, x.word_count, x.text_sha256,
                                  x.chunker_version, x.source_start_offset, x.source_end_offset
                           FROM content.passage x JOIN content.page p ON p.page_id = x.page_id
                           JOIN content.section s ON s.section_id = x.section_id
                           ORDER BY p.page_uid, x.ordinal"""),
        'work': rows("""SELECT work_key, title, year, container, container_type, volume, issue, page_range, edition,
                               doi, arxiv, et_al, verification, publication_status FROM bib.work ORDER BY work_key"""),
        'work_author': rows("""SELECT w.work_key, a.ordinal, a.author FROM bib.work_author a
                               JOIN bib.work w ON w.work_id = a.work_id ORDER BY w.work_key, a.ordinal"""),
        'work_url': rows("""SELECT w.work_key, u.ordinal, u.url, u.url_sha256, u.norm_url_sha256 FROM bib.work_url u
                            JOIN bib.work w ON w.work_id = u.work_id ORDER BY w.work_key, u.ordinal"""),
        'work_alias': rows("""SELECT a.old_key, w.work_key FROM bib.work_alias a
                              JOIN bib.work w ON w.work_id = a.work_id ORDER BY a.old_key"""),
        'citation': rows("""SELECT p.page_uid, c.ordinal, w.work_key, c.entry_text, c.read_status, c.is_note,
                                   c.parse_error, c.subsection, c.body_line
                            FROM bib.citation c JOIN content.page p ON p.page_id = c.page_id
                            LEFT JOIN bib.work w ON w.work_id = c.work_id ORDER BY p.page_uid, c.ordinal"""),
        'citation_locator': rows("""SELECT p.page_uid, c.ordinal, l.ordinal, l.locator FROM bib.citation_locator l
                                    JOIN bib.citation c ON c.citation_id = l.citation_id
                                    JOIN content.page p ON p.page_id = c.page_id
                                    ORDER BY p.page_uid, c.ordinal, l.ordinal"""),
        'note_source': rows("""SELECT p.page_uid, n.norm_url_sha256, n.arxiv, n.doi FROM bib.note_source n
                               JOIN content.page p ON p.page_id = n.page_id ORDER BY p.page_uid"""),
    }


def page(slug):
    return rows('SELECT page_id, page_uid, publication_status, content_sha256, current_revision_id, last_load_id '
                'FROM content.page WHERE slug = :s', s=slug)[0]


def last_load():
    return rows('SELECT TOP 1 status, error, pages_seen, pages_changed, pages_retired '
                'FROM meta.[load] ORDER BY load_id DESC')[0]


class Repo:
    """A throwaway git repository shaped like the site: app/routes.py, app/content/<section>/<slug>.md and
    app/content/pages.lock.json (kept up to date by update_page_lock.py on every commit)."""

    def __init__(self):
        self.root = Path(tempfile.mkdtemp(prefix='omni-load-'))
        self.git('init', '-q', '-b', 'main')
        for k, v in (('user.name', 'Test Owner'), ('user.email', 'owner@example.com'), ('core.autocrlf', 'false')):
            self.git('config', k, v)
        self.aliases({})

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=self.root, check=True, capture_output=True).stdout

    def aliases(self, mapping):
        (self.root / 'app').mkdir(exist_ok=True)
        (self.root / 'app' / 'routes.py').write_text(f'SLUG_ALIASES = {mapping!r}\n', encoding='utf-8')

    def write(self, slug, body, section='wiki', **meta):
        meta.setdefault('title', slug.replace('-', ' ').title())
        path = self.root / 'app' / 'content' / section / f'{slug}.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        front = ''.join(f'{k}: {v}\n' for k, v in meta.items())
        path.write_text(f'---\n{front}---\n{body}', encoding='utf-8', newline='\n')

    def remove(self, slug, section='wiki'):
        self.git('rm', '-q', f'app/content/{section}/{slug}.md')

    def move(self, old, new, section='wiki', new_section=None):
        (self.root / 'app' / 'content' / (new_section or section)).mkdir(parents=True, exist_ok=True)
        self.git('mv', f'app/content/{section}/{old}.md', f'app/content/{new_section or section}/{new}.md')

    def commit(self, message, retire=(), lock=True):
        if lock:
            args = [a for s in retire for a in ('--retire', s)]
            with contextlib.redirect_stdout(io.StringIO()):
                assert L.main(args, self.root) == 0
        self.git('add', '-A')
        self.git('commit', '-q', '-m', message)
        return self.git('rev-parse', 'HEAD').decode().strip()

    def close(self):
        def writable(func, path, _):
            os.chmod(path, stat.S_IWRITE)   # git makes its object files read-only
            func(path)
        shutil.rmtree(self.root, onerror=writable)


TOPIC = 'An overview.\n\n## Articles\n\n- [[alpha]]\n- [[beta]]\n'
ALPHA = ('Alpha links to [[beta]] and [[gamma|a page not written yet]].\n\n## First part\n\n'
         'Some text with $x_1 + y$ math.\n\n```\n[[not-a-link]]\n## not a heading\n```\n\n'
         '### A subsection\n\nBack to [[topic-page|the topic]].\n')
BETA = 'Beta is short. It links to [[alpha]].\n\n## Only part\n\nThe end.\n'


def base_repo():
    r = Repo()
    r.write('topic-page', TOPIC, type='topic', course='csc-000', summary='Topic summary.')
    r.write('alpha', ALPHA, summary='First.', tags='x, Y, y', topic='topic-page')
    r.write('beta', BETA, section='library', date='2024-05-01', authors='A. Author; B. Author',
            source='https://example.com/paper', tags='y')
    r.commit('Add three pages\n\nWritten-by: Claude Fable 5\nReviewed-by: Test Owner')
    return r


class LoaderTest(unittest.TestCase):
    def setUp(self):
        reset()
        self.repo = base_repo()

    def tearDown(self):
        self.repo.close()

    def load(self, **kw):
        return load.load(ENGINE, self.repo.root, quiet=True, **kw)


# ---------------------------------------------------------------------------------------------------------
# Acceptance tests 1-8 on small repositories
# ---------------------------------------------------------------------------------------------------------

class Acceptance(LoaderTest):
    def test_0_parse(self):
        """What a load records: sections, links in their sections, tags as spelled, metadata, trailers."""
        self.load()
        self.assertEqual(rows('SELECT slug, section, type FROM content.page ORDER BY slug'),
                         [('alpha', 'wiki', 'article'), ('beta', 'library', 'article'),
                          ('topic-page', 'wiki', 'topic')])
        self.assertEqual(rows("""SELECT s.ordinal, s.heading, s.level FROM content.section s
                                 JOIN content.page p ON p.page_id = s.page_id WHERE p.slug = 'alpha'
                                 ORDER BY s.ordinal"""),
                         [(0, None, 1), (1, 'First part', 2), (2, 'A subsection', 3)])
        self.assertEqual(rows("""SELECT l.ordinal, s.ordinal, l.raw_target, t.slug, l.anchor_text
                                 FROM content.link l JOIN content.page p ON p.page_id = l.from_page_id
                                 JOIN content.section s ON s.section_id = l.from_section_id
                                 LEFT JOIN content.page t ON t.page_id = l.to_page_id
                                 WHERE p.slug = 'alpha' ORDER BY l.ordinal"""),
                         [(1, 0, 'beta', 'beta', None), (2, 0, 'gamma', None, 'a page not written yet'),
                          (3, 2, 'topic-page', 'topic-page', 'the topic')])
        self.assertEqual(rows("""SELECT t.name FROM content.tag t ORDER BY t.name"""), [('Y',), ('x',), ('y',)])
        self.assertEqual(rows("""SELECT p.note_date, p.authors_text, p.source_url, p.summary
                                 FROM content.page p WHERE p.slug = 'beta'""")[0][1:],
                         ('A. Author; B. Author', 'https://example.com/paper', None))
        self.assertEqual(one("""SELECT t.slug FROM content.page p JOIN content.page t ON t.page_id = p.topic_page_id
                                WHERE p.slug = 'alpha'"""), 'topic-page')
        self.assertEqual(rows("""SELECT DISTINCT written_by, reviewed_by, author_name FROM content.page_revision"""),
                         [('Claude Fable 5', 'Test Owner', 'Test Owner')])
        self.assertEqual(rows("SELECT authority FROM meta.table_class WHERE schema_name = 'content' "
                              "GROUP BY authority"), [('derived',)])

    def test_1_same_commit_twice_changes_nothing(self):
        self.load()
        before = snapshot()
        result = self.load()
        self.assertEqual(snapshot(), before)
        self.assertEqual((result['pages_seen'], result['pages_changed'], result['pages_retired']), (3, 0, 0))

    def test_2_renamed_page_keeps_identity_revisions_and_links(self):
        self.load()
        old = page('alpha')
        revisions = rows('SELECT revision_id, git_commit_sha FROM content.page_revision WHERE page_id = :p',
                         p=old[0])
        outbound = rows('SELECT link_id, ordinal, raw_target, to_page_id FROM content.link WHERE from_page_id = :p',
                        p=old[0])
        self.repo.move('alpha', 'alpha-renamed')
        self.repo.aliases({'alpha': 'alpha-renamed'})
        self.repo.write('beta', BETA.replace('[[alpha]]', '[[alpha-renamed]]'), section='library',
                        date='2024-05-01', authors='A. Author; B. Author', source='https://example.com/paper',
                        tags='y')
        self.repo.commit('Rename alpha')
        self.load()
        new = page('alpha-renamed')
        self.assertEqual(new[:2], old[:2])                      # same page_id and page_uid
        self.assertEqual(new[2], 'active')
        after = rows('SELECT revision_id, git_commit_sha FROM content.page_revision WHERE page_id = :p', p=new[0])
        self.assertTrue(set(revisions) < set(after))            # old revisions kept, the rename added
        self.assertEqual(len(after), 2)
        self.assertEqual(rows('SELECT source_path FROM content.page_revision WHERE page_id = :p '
                              'ORDER BY committed_at, revision_id', p=new[0]),
                         [('app/content/wiki/alpha.md',), ('app/content/wiki/alpha-renamed.md',)])
        self.assertEqual(rows('SELECT link_id, ordinal, raw_target, to_page_id FROM content.link '
                              'WHERE from_page_id = :p', p=new[0]), outbound)
        self.assertEqual(rows("SELECT a.old_route, a.page_id FROM content.page_alias a"), [('/wiki/alpha', new[0])])
        inbound = rows("""SELECT l.to_page_id FROM content.link l JOIN content.page p ON p.page_id = l.from_page_id
                          WHERE p.slug = 'beta'""")
        self.assertEqual(inbound, [(new[0],)])

    def test_3_retire_and_restore_keeps_history(self):
        self.load()
        beta = page('beta')
        history = rows('SELECT * FROM content.page_revision WHERE page_id = :p', p=beta[0])
        self.repo.remove('beta', 'library')
        self.repo.commit('Retire beta', retire=['beta'])
        result = self.load(allow_mass_retire=True)
        self.assertEqual(result['pages_retired'], 1)
        self.assertEqual(page('beta')[:3], (beta[0], beta[1], 'retired'))
        self.assertEqual(rows('SELECT * FROM content.page_revision WHERE page_id = :p', p=beta[0]), history)
        self.assertIsNone(one("""SELECT l.to_page_id FROM content.link l JOIN content.page p
                                 ON p.page_id = l.from_page_id WHERE p.slug = 'alpha' AND l.raw_target = 'beta'"""))
        self.repo.git('checkout', 'HEAD~1', '--', 'app/content/library/beta.md')
        self.repo.commit('Restore beta')
        self.load()
        restored = page('beta')
        self.assertEqual(restored[:3], (beta[0], beta[1], 'active'))
        after = rows('SELECT * FROM content.page_revision WHERE page_id = :p', p=beta[0])
        self.assertTrue(set(history) < set(after))
        self.assertEqual(len(after), 2)                          # the first commit and the restore
        self.assertEqual(one("""SELECT l.to_page_id FROM content.link l JOIN content.page p
                                ON p.page_id = l.from_page_id WHERE p.slug = 'alpha' AND l.raw_target = 'beta'"""),
                         beta[0])

    def test_3b_mass_retirement_needs_the_flag(self):
        self.load()
        before = snapshot()
        self.repo.remove('beta', 'library')
        self.repo.commit('Retire beta', retire=['beta'])
        with self.assertRaises(load.LoadError):
            self.load()
        self.assertEqual(snapshot(), before)
        self.assertEqual(last_load()[0], 'failed')
        self.assertIn('--allow-mass-retire', last_load()[1])

    def test_4_changing_one_page_changes_only_that_page(self):
        """The basis of 'outdated' reviews (decision 7): only the edited page gets a new content hash and
        current revision, so only its reviews can go out of date."""
        self.load()
        before = {s: page(s) for s in ('alpha', 'beta', 'topic-page')}
        self.repo.write('topic-page', TOPIC + '\nOne more line.\n', type='topic', course='csc-000',
                        summary='Topic summary.')
        self.repo.commit('Edit the topic page')
        result = self.load()
        self.assertEqual((result['pages_changed'], result['pages_retired']), (1, 0))
        after = {s: page(s) for s in before}
        self.assertEqual(after['alpha'], before['alpha'])
        self.assertEqual(after['beta'], before['beta'])
        self.assertNotEqual(after['topic-page'][3], before['topic-page'][3])
        self.assertNotEqual(after['topic-page'][4], before['topic-page'][4])

    def test_5_failed_load_keeps_previous_state_and_is_recorded(self):
        self.load()
        before = snapshot()
        # a) Validation: a page without a lock entry.
        self.repo.write('delta', 'New.\n')
        self.repo.commit('Add delta without locking it', lock=False)
        with self.assertRaises(load.LoadError):
            self.load()
        self.assertEqual(snapshot(), before)
        self.assertEqual(last_load()[0], 'failed')
        self.assertIn('delta: no active entry', last_load()[1])
        # b) A failure in the middle of the apply transaction, after real changes were made.
        self.repo.commit('Lock delta')

        def boom(conn):
            # Inside the transaction the new page exists; the rollback must remove it.
            assert conn.execute(text("SELECT COUNT(*) FROM content.page WHERE slug = 'delta'")).scalar() == 1
            raise RuntimeError('injected failure')
        with self.assertRaises(RuntimeError):
            self.load(fail_hook=boom)
        self.assertEqual(snapshot(), before)
        self.assertEqual(last_load()[:2], ('failed', 'RuntimeError: injected failure'))
        # c) A table classed authoritative is refused.
        with ENGINE.begin() as c:
            c.execute(text("UPDATE meta.table_class SET authority = 'authoritative' "
                           "WHERE schema_name = 'content' AND table_name = 'link'"))
        try:
            with self.assertRaises(load.LoadError):
                self.load()
            self.assertIn('content.link (authoritative)', last_load()[1])
        finally:
            with ENGINE.begin() as c:
                c.execute(text("UPDATE meta.table_class SET authority = 'derived' "
                               "WHERE schema_name = 'content' AND table_name = 'link'"))
        self.assertEqual(snapshot(), before)
        # The next good load goes through.
        self.assertEqual(self.load()['pages_changed'], 1)

    def test_6_link_to_unwritten_page_resolves_when_it_appears(self):
        self.load()
        link = rows("SELECT link_id, to_page_id FROM content.link WHERE raw_target = 'gamma'")
        self.assertEqual(len(link), 1)
        self.assertIsNone(link[0][1])
        self.repo.write('gamma', 'Now written.\n')
        self.repo.commit('Write gamma')
        self.load()
        self.assertEqual(rows("SELECT link_id, to_page_id FROM content.link WHERE raw_target = 'gamma'"),
                         [(link[0][0], page('gamma')[0])])

    def test_7_revisions_reproduce_the_text(self):
        self.repo.write('beta', BETA + '\nEdited.\n', section='library', tags='y')
        self.repo.commit('Edit beta')
        self.repo.move('beta', 'beta', section='library', new_section='wiki')
        self.repo.commit('Move beta to the wiki')
        self.load()
        revisions = rows('SELECT git_commit_sha, git_blob_sha, source_path, content_sha256 FROM content.page_revision')
        self.assertEqual(len(revisions), 5)
        check_revisions(self, self.repo.root, revisions)
        self.assertEqual(rows('SELECT old_route FROM content.page_alias'), [('/library/beta',)])

    def test_8_clean_rebuild_gives_the_same_logical_data(self):
        self.load()
        self.repo.move('alpha', 'alpha-two')
        self.repo.aliases({'alpha': 'alpha-two'})
        self.repo.write('gamma', 'Gamma, linking [[alpha-two]].\n', tags='Y')
        self.repo.commit('Rename alpha, write gamma')
        self.load()
        self.repo.write('beta', BETA + '\n## Another\n\nMore [[gamma]].\n', section='library', tags='z')
        self.repo.commit('Edit beta')
        self.load()
        incremental, ids = logical(), snapshot()
        reset()
        self.load()
        self.assertEqual(logical(), incremental)
        self.assertNotEqual(snapshot(), ids)    # the same data under different integer ids


# ---------------------------------------------------------------------------------------------------------
# Passages (migration 0003)
# ---------------------------------------------------------------------------------------------------------

def _para(word, n):
    return ' '.join(f'{word}{i}' for i in range(n))


# A page built to tempt the chunker: long paragraphs that force cuts, fenced code holding blank lines and a
# line that looks like a heading, display math across a blank line, a table, and a long list of references.
LONG = ('Intro paragraph. ' + _para('intro', 120) + '\n\n' + _para('more', 120) + '\n\n'
        '## Code and math\n\n' + _para('lead', 140) + '\n\n'
        '```python\nx = 1\n\n## not a heading\n\ny = 2\n' + '\n'.join(f'z{i} = {i}' for i in range(60)) + '\n```\n\n'
        + _para('mid', 200) + '\n\n$$\na = b\n\n+ c\n$$\n\n' + _para('after', 200) + '\n\n'
        '| a | b |\n|---|---|\n' + '\n'.join(f'| r{i} | {_para("cell", 5)} |' for i in range(40)) + '\n\n'
        '## References\n\n' + '\n'.join(f'- Author, A. ({2000 + i}). *Title number {i}*. '
                                        + _para(f'ref{i}x', 25) for i in range(30)) + '\n')


def check_passages(test, blob_text_by_uid):
    """Every passage is its file's text between its offsets, hashes to text_sha256, and keeps fenced code,
    display math and tables whole."""
    passages = rows("""SELECT p.page_uid, x.ordinal, x.text, x.text_sha256, x.source_start_offset,
                              x.source_end_offset, x.word_count, x.chunker_version
                       FROM content.passage x JOIN content.page p ON p.page_id = x.page_id
                       WHERE p.publication_status = 'active' ORDER BY p.page_uid, x.ordinal""")
    test.assertTrue(passages)
    for uid, ordinal, txt, sha, start, end, words, version in passages:
        test.assertEqual(blob_text_by_uid[uid][start:end], txt, (uid, ordinal))
        test.assertEqual(hashlib.sha256(txt.encode('utf-8')).digest(), sha)
        test.assertEqual(len(txt.split()), words)
        test.assertEqual(version, load.chunker.CHUNKER_VERSION)
        fences = sum(1 for line in txt.split('\n') if line.startswith('```'))
        test.assertEqual(fences % 2, 0, f'{uid} passage {ordinal} splits a fenced block')
        masked, _ = load.chunker.mask(txt)
        test.assertNotIn('$$', masked, f'{uid} passage {ordinal} splits display math')
    return passages


class Passages(LoaderTest):
    def test_passages_keep_blocks_whole(self):
        self.repo.write('long', LONG)
        self.repo.commit('Add a long page')
        self.load()
        file_text = (self.repo.root / 'app/content/wiki/long.md').read_bytes().decode('utf-8')
        uid = page('long')[1]
        texts = {u: (self.repo.root / f'app/content/{s}/{slug}.md').read_bytes().decode('utf-8')
                 for u, s, slug in rows('SELECT page_uid, section, slug FROM content.page')}
        check_passages(self, texts)
        got = rows("""SELECT s.ordinal, x.text, x.word_count FROM content.passage x
                      JOIN content.section s ON s.section_id = x.section_id
                      JOIN content.page p ON p.page_id = x.page_id WHERE p.page_uid = :u ORDER BY x.ordinal""", u=uid)
        self.assertEqual([g[0] for g in got][:2], [0, 1])          # section 0 has its own passage
        self.assertTrue(all(g[2] <= load.chunker.MAX_WORDS for g in got if '|' not in g[1]))
        code = [g[1] for g in got if '```python' in g[1]]
        self.assertEqual(len(code), 1)
        self.assertIn('## not a heading', code[0])
        self.assertIn('z59 = 59\n```', code[0])
        table = [g[1] for g in got if '| r0 |' in g[1]]
        self.assertEqual(len(table), 1)
        self.assertIn('| r39 |', table[0])
        refs = [g[1] for g in got if g[0] == 2]
        self.assertGreater(len(refs), 1)                             # the long list is cut ...
        for r in refs:                                               # ... only between entries
            self.assertTrue(r.startswith('- Author'))
            self.assertTrue(r.rstrip().endswith('x24'))
        self.assertFalse(any(g[1].lstrip().startswith('## ') for g in got))   # headings stay in sections
        self.assertEqual(file_text.count('ref29x24'), 1)

    def test_passages_follow_edits(self):
        self.repo.write('long', LONG)
        self.repo.commit('Add a long page')
        self.load()
        before = rows('SELECT passage_id, ordinal, text_sha256 FROM content.passage x JOIN content.page p '
                      "ON p.page_id = x.page_id WHERE p.slug = 'long' ORDER BY ordinal")
        self.repo.write('long', LONG.replace('## References', 'Added line.\n\n## References'))
        self.repo.commit('Edit the long page')
        self.load()
        after = rows('SELECT passage_id, ordinal, text_sha256 FROM content.passage x JOIN content.page p '
                     "ON p.page_id = x.page_id WHERE p.slug = 'long' ORDER BY ordinal")
        self.assertEqual(len(after), len(before))
        self.assertEqual([a[0] for a in after], [b[0] for b in before])   # same rows, updated in place
        self.assertEqual(sum(1 for a, b in zip(after, before) if a[2] != b[2]), 1)   # only the edited one
        # Removing the page's text removes its passages.
        self.repo.write('long', 'Short now.\n')
        self.repo.commit('Shorten the long page')
        self.load()
        self.assertEqual(rows("""SELECT x.ordinal, x.text FROM content.passage x JOIN content.page p
                                 ON p.page_id = x.page_id WHERE p.slug = 'long'"""), [(1, 'Short now.')])


# ---------------------------------------------------------------------------------------------------------
# Bibliography (migration 0004)
# ---------------------------------------------------------------------------------------------------------

REFS = ('Text.\n\n## References\n\n'
        '- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework. *Foundations and Trends '
        'in Information Retrieval*, 3(4), 333–389. Chapter 3; §3.1 and 3.2. https://doi.org/10.1561/1500000019\n'
        '- Vaswani, A., et al. (2017). Attention is all you need. *Advances in Neural Information Processing '
        'Systems*, 30. https://arxiv.org/abs/1706.03762 (not read)\n'
        '- Code for this article: https://github.com/example/code\n')
REFS_2 = ('Other.\n\n## References\n\n'
          '- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework. *Foundations and '
          'Trends in Information Retrieval*, 3(4), 333–389. https://doi.org/10.1561/1500000019\n'
          '- Vaswani, A., et al. (2017). Attention is all you need. *Advances in Neural Information Processing '
          'Systems*, 30. https://arxiv.org/abs/1706.03762\n')


def site_bibliography(repo_root):
    """The bibliography app/bibliography.py builds from a checkout's pages, as the site does at startup."""
    W, _ = load._wiki_module()
    B, _ = load._app_module('bibliography')
    W.SECTIONS = {s: Path(repo_root) / 'app' / 'content' / s for s in load.SECTIONS}
    bib_dir = Path(repo_root) / 'app' / 'content' / 'bibliography'
    return B.Bibliography(W.Wiki().articles, overrides_path=bib_dir / 'overrides.json',
                          lock_path=bib_dir / 'ids.lock.json')


def import_site():
    """The site itself (the `app` package of this checkout), for its /api/bibliography. app/__init__.py calls
    dotenv.load_dotenv(); a stand-in module makes that a no-op, so these tests never read .env."""
    saved = sys.modules.get('dotenv')
    sys.modules['dotenv'] = types.SimpleNamespace(load_dotenv=lambda *a, **k: False)
    sys.path.insert(0, str(load.REPO))
    try:
        from app import app, routes
    finally:
        sys.path.remove(str(load.REPO))
        if saved is None:
            del sys.modules['dotenv']
        else:
            sys.modules['dotenv'] = saved
    return app, routes


def reading_queue_of(bib):
    return sorted(w['id'] for w in bib.works.values() if len(w['citing_pages']) >= 2 and not w['notes'])


class Bibliography(LoaderTest):
    def test_bibliography_matches_the_module(self):
        self.repo.write('ir-one', REFS)
        self.repo.write('ir-two', REFS_2)
        self.repo.commit('Add pages with references')
        self.load()
        bib = site_bibliography(self.repo.root)
        self.assertEqual(rows("SELECT work_key FROM bib.work WHERE publication_status = 'active' ORDER BY work_key"),
                         [(k,) for k in sorted(bib.works)])
        self.assertEqual(one('SELECT COUNT(*) FROM bib.citation WHERE is_note = 0'), len(bib.entries))
        self.assertEqual(one('SELECT COUNT(*) FROM bib.citation WHERE is_note = 1'), len(bib.notes))
        self.assertEqual(rows("""SELECT c.ordinal, l.ordinal, l.locator FROM bib.citation_locator l
                                 JOIN bib.citation c ON c.citation_id = l.citation_id ORDER BY 1, 2"""),
                         [(1, 1, 'Chapter 3'), (1, 2, '§3.1 and 3.2')])
        self.assertEqual(rows("""SELECT p.slug, c.ordinal, c.read_status, c.is_note FROM bib.citation c
                                 JOIN content.page p ON p.page_id = c.page_id
                                 WHERE p.slug = 'ir-one' ORDER BY c.ordinal"""),
                         [('ir-one', 1, None, False), ('ir-one', 2, 'not read', False), ('ir-one', 3, None, True)])
        vaswani = [w for w in bib.works.values() if w['arxiv'] == '1706.03762'][0]
        self.assertEqual(rows("""SELECT a.ordinal, a.author FROM bib.work_author a JOIN bib.work w
                                 ON w.work_id = a.work_id WHERE w.work_key = :k ORDER BY a.ordinal""", k=vaswani['id']),
                         [(i, a) for i, a in enumerate(vaswani['authors'], 1)])
        # Both works are cited by two pages and have no note of ours: both are in the queue.
        self.assertEqual(rows('SELECT work_key FROM bib.reading_queue ORDER BY work_key'),
                         [(k,) for k in reading_queue_of(bib)])
        self.assertEqual(len(reading_queue_of(bib)), 2)
        # A reading note on the arXiv paper (matched through its source's arXiv id) takes it off the queue.
        self.repo.write('attention-note', 'Our notes.\n', section='library', date='2024-01-01',
                        source='https://arxiv.org/pdf/1706.03762v7')
        self.repo.commit('Add a note on the transformer paper')
        self.load()
        bib = site_bibliography(self.repo.root)
        self.assertEqual(bib.works[vaswani['id']]['notes'], ['attention-note'])
        self.assertEqual(rows('SELECT work_key FROM bib.reading_queue ORDER BY work_key'),
                         [(k,) for k in reading_queue_of(bib)])
        self.assertNotIn(vaswani['id'], reading_queue_of(bib))

    def test_bibliography_reconciles(self):
        self.repo.write('ir-one', REFS)
        self.repo.write('ir-two', REFS_2)
        self.repo.commit('Add pages with references')
        self.load()
        before = snapshot()
        self.load()
        self.assertEqual(snapshot(), before)                        # idempotent
        work_ids = dict(rows('SELECT work_key, work_id FROM bib.work'))
        # Drop the transformer paper from both pages: its work is retired, not deleted; the other keeps its row.
        self.repo.write('ir-one', REFS.replace(REFS.split('\n')[5] + '\n', ''))
        self.repo.write('ir-two', REFS_2.replace(REFS_2.split('\n')[5] + '\n', ''))
        self.repo.commit('Drop a reference')
        self.load()
        status = dict(rows('SELECT work_key, publication_status FROM bib.work'))
        self.assertEqual(sorted(status.values()), ['active', 'retired'])
        self.assertEqual(dict(rows('SELECT work_key, work_id FROM bib.work')), work_ids)
        self.assertEqual(one("""SELECT COUNT(*) FROM bib.citation c JOIN bib.work w ON w.work_id = c.work_id
                                WHERE w.publication_status = 'retired'"""), 0)
        bib = site_bibliography(self.repo.root)
        self.assertEqual(rows("SELECT work_key FROM bib.work WHERE publication_status = 'active'"),
                         [(k,) for k in bib.works])


def check_revisions(test, repo, revisions):
    """Each revision's blob is the file at that commit and path, and hashes to the stored SHA-256."""
    for commit, blob, path, sha in revisions:
        test.assertEqual(subprocess.run(['git', 'rev-parse', f'{commit}:{path}'], cwd=repo, check=True,
                                        capture_output=True).stdout.decode().strip(), blob)
        text_at_commit = subprocess.run(['git', 'show', blob], cwd=repo, check=True, capture_output=True).stdout
        test.assertEqual(hashlib.sha256(text_at_commit).digest(), sha, (commit, path))


# ---------------------------------------------------------------------------------------------------------
# Tests 1, 7 and 8 on this repository's HEAD
# ---------------------------------------------------------------------------------------------------------

class RealRepository(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reset()
        cls.first = load.load(ENGINE, quiet=True)

    def test_1_real_same_commit_twice(self):
        before = snapshot()
        result = load.load(ENGINE, quiet=True)
        self.assertEqual(snapshot(), before)
        self.assertEqual((result['pages_changed'], result['pages_retired']), (0, 0))
        self.assertEqual(result['pages_seen'], self.first['pages_seen'])

    def test_7_real_revisions_reproduce_the_text(self):
        revisions = rows('SELECT git_commit_sha, git_blob_sha, source_path, content_sha256 FROM content.page_revision')
        current = rows("""SELECT r.content_sha256, p.content_sha256 FROM content.page p
                          JOIN content.page_revision r ON r.revision_id = p.current_revision_id""")
        self.assertEqual(len(current), self.first['pages_seen'])
        self.assertTrue(all(a == b for a, b in current))
        blobs = load.blobs(load.REPO, {r[1] for r in revisions})
        for commit, blob, path, sha in revisions:
            self.assertEqual(hashlib.sha256(blobs[blob]).digest(), sha, (commit, path))
        check_revisions(self, load.REPO, revisions[::50])     # git show and rev-parse on a sample

    def test_passages_real(self):
        """Every passage of every page is the committed file's text between its offsets, and none splits a
        fenced block or display math; every page with text has passages."""
        current = rows("""SELECT p.page_uid, r.git_blob_sha FROM content.page p
                          JOIN content.page_revision r ON r.revision_id = p.current_revision_id""")
        blobs = load.blobs(load.REPO, {b for _, b in current})
        passages = check_passages(self, {u: blobs[b].decode('utf-8') for u, b in current})
        self.assertEqual(len({p[0] for p in passages}), len(current))

    def test_bibliography_real(self):
        """The warehouse holds the bibliography /bibliography shows: the same works (the total of
        /api/bibliography), citations, notes and reading queue as the site's own object."""
        app, routes = import_site()
        total = app.test_client().get('/api/bibliography').get_json()['total']
        site = routes.bibliography
        self.assertEqual(one("SELECT COUNT(*) FROM bib.work WHERE publication_status = 'active'"), total)
        self.assertEqual(total, len(site.works))
        self.assertEqual(rows("SELECT work_key FROM bib.work WHERE publication_status = 'active' ORDER BY work_key"),
                         [(k,) for k in sorted(site.works)])
        active = "JOIN content.page p ON p.page_id = c.page_id AND p.publication_status = 'active'"
        self.assertEqual(one(f'SELECT COUNT(*) FROM bib.citation c {active} WHERE c.is_note = 0'), len(site.entries))
        self.assertEqual(one(f'SELECT COUNT(*) FROM bib.citation c {active} WHERE c.is_note = 1'), len(site.notes))
        cited_by = dict(rows(f"""SELECT w.work_key, COUNT(DISTINCT c.page_id) FROM bib.citation c {active}
                                 JOIN bib.work w ON w.work_id = c.work_id GROUP BY w.work_key"""))
        self.assertEqual(cited_by, {k: len(w['citing_pages']) for k, w in site.works.items()})
        self.assertEqual(rows('SELECT work_key FROM bib.reading_queue ORDER BY work_key'),
                         [(k,) for k in reading_queue_of(site)])

    def test_8_real_clean_rebuild(self):
        before = logical()
        reset()
        load.load(ENGINE, quiet=True)
        self.assertEqual(logical(), before)


if __name__ == '__main__':
    unittest.main(verbosity=2)
