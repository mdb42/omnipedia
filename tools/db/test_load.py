"""Acceptance tests for the warehouse loader (tools/db/load.py, migrations 0002 onwards), tests 1-8 of
docs/design/warehouse-schema.md plus the passages (0003), the bibliography (0004), the review ledger (0005: tests 4
and 9) and search evaluation (0006, with tools/db/record_run.py: test 10), against a LOCAL throwaway
database, never Azure.

    .venv\\Scripts\\python.exe tools\\db\\test_load.py

Needs SQL Server on this machine (localhost\\SQLEXPRESS, Windows authentication, ODBC Driver 18; set
DB_TEST_SERVER for another instance). It creates the database omni_test, applies every migration with
migrate.py, runs the tests and drops the database. Without sqlalchemy, pyodbc or a reachable server (as in
CI) every test is skipped. Most tests build small git repositories in a temporary folder; the
RealRepository tests load this repository's HEAD (about a minute per load). AutoLoad tests the load at
startup (app/warehouse_load.py) from a snapshot file; tools/db/test_snapshot.py tests it without a database.
"""
import contextlib
import datetime as dt
import hashlib
import io
import math
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import types
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock
from urllib.parse import quote_plus

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
DB_NAME = os.environ.get('DB_TEST_NAME', 'omni_test')   # another name lets two worktrees test at once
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
    global ENGINE, load, migrate, record_run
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
    import record_run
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
LOADED = ['search.judgment', 'search.judgment_set', 'search.query_version', 'search.query',
          'review.ledger', 'bib.citation_locator', 'bib.citation', 'bib.note_source', 'bib.work_alias', 'bib.work_url',
          'bib.work_author', 'bib.work',
          'content.passage', 'content.link', 'content.section', 'content.page_tag', 'content.tag',
          'content.page_alias', 'content.page_revision', 'content.page']
STAGED = ['stage.page', 'stage.page_tag', 'stage.section', 'stage.link', 'stage.page_revision', 'stage.page_alias',
          'stage.passage', 'stage.work', 'stage.work_author', 'stage.work_url', 'stage.work_alias', 'stage.citation',
          'stage.citation_locator', 'stage.note_source', 'stage.ledger', 'stage.query', 'stage.judgment_set',
          'stage.judgment']
# The authoritative run tables (0006): the loader never writes them; record_run.py and these tests do.
RUNS = ['search.run_result', 'search.run_query', 'search.run']


def reset():
    """Empty every table the loader writes (and the runs that reference them), as before a clean rebuild."""
    with ENGINE.begin() as c:
        c.execute(text('UPDATE content.page SET current_revision_id = NULL, topic_page_id = NULL'))
        c.execute(text('UPDATE search.query SET current_version_id = NULL'))
        for t in RUNS + LOADED + STAGED + ['meta.[load]']:
            c.execute(text(f'DELETE FROM {t}'))


def run_snapshot():
    return {t: rows(f'SELECT * FROM {t} ORDER BY 1, 2, 3') for t in RUNS}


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
                               p.publication_status, r.git_commit_sha, p.content_sha256, p.review_sha256
                        FROM content.page p LEFT JOIN content.page t ON t.page_id = p.topic_page_id
                        LEFT JOIN content.page_revision r ON r.revision_id = p.current_revision_id
                        ORDER BY p.page_uid"""),
        'alias': rows("""SELECT a.old_route, p.page_uid FROM content.page_alias a
                         JOIN content.page p ON p.page_id = a.page_id ORDER BY a.old_route"""),
        'revision': rows("""SELECT p.page_uid, r.git_commit_sha, r.git_blob_sha, r.source_path, r.authored_at,
                                   r.committed_at, r.author_name, r.commit_message, r.written_by, r.reviewed_by,
                                   r.content_sha256, r.review_sha256, r.mechanical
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
        'ledger': rows("""SELECT l.source_line, l.row_text, p.page_uid, r.git_commit_sha, l.reviewed_content_sha256,
                                 l.revision_match, l.recorded_review_sha256, l.reviewed_review_sha256
                          FROM review.ledger l LEFT JOIN content.page p ON p.page_id = l.page_id
                          LEFT JOIN content.page_revision r ON r.revision_id = l.reviewed_revision_id
                          ORDER BY l.source_line"""),
        'note_source': rows("""SELECT p.page_uid, n.norm_url_sha256, n.arxiv, n.doi FROM bib.note_source n
                               JOIN content.page p ON p.page_id = n.page_id ORDER BY p.page_uid"""),
        'query': rows("""SELECT q.query_id, q.set_name, q.split, q.section, q.stratum, q.source, q.target_slug,
                                t.page_uid, v.version, q.status
                         FROM search.query q LEFT JOIN content.page t ON t.page_id = q.target_page_id
                         LEFT JOIN search.query_version v ON v.query_version_id = q.current_version_id
                         ORDER BY q.query_id"""),
        'query_version': rows("""SELECT query_id, version, query_text, need, definition_sha256
                                 FROM search.query_version ORDER BY query_id, version"""),
        'judgment_set': rows("""SELECT name, judge, protocol, created, notes_path FROM search.judgment_set
                                ORDER BY name"""),
        'judgment': rows("""SELECT js.name, j.query_id, v.version, j.page_slug, p.page_uid, r.git_commit_sha,
                                   j.revision_match, j.grade, j.reason
                            FROM search.judgment j JOIN search.judgment_set js ON js.judgment_set_id = j.judgment_set_id
                            JOIN search.query_version v ON v.query_version_id = j.query_version_id
                            LEFT JOIN content.page p ON p.page_id = j.page_id
                            LEFT JOIN content.page_revision r ON r.revision_id = j.judged_revision_id
                            ORDER BY js.name, j.query_id, j.page_slug"""),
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
        # Content of this code's compatibility: the parser refuses compatibility 1 (load.MIN_SOURCE_COMPATIBILITY).
        (self.root / 'app' / 'content').mkdir(parents=True, exist_ok=True)
        (self.root / 'app' / 'content' / 'COMPATIBILITY').write_text('2\n', encoding='utf-8')

    def git(self, *args, env=None):
        return subprocess.run(['git', *args], cwd=self.root, check=True, capture_output=True,
                              env=dict(os.environ, **(env or {}))).stdout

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

    def commit(self, message, retire=(), lock=True, date=None):
        """Commit everything; date (a datetime.date) dates the commit at noon that day, local time."""
        if lock:
            args = [a for s in retire for a in ('--retire', s)]
            with contextlib.redirect_stdout(io.StringIO()):
                assert L.main(args, self.root) == 0
        self.git('add', '-A')
        stamp = f'{date.isoformat()}T12:00:00' if date else None
        self.git('commit', '-q', '-m', message,
                 env={'GIT_AUTHOR_DATE': stamp, 'GIT_COMMITTER_DATE': stamp} if stamp else None)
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
    r.write('topic-page', TOPIC, type='topic', summary='Topic summary.')
    r.write('alpha', ALPHA, summary='First.', tags='x, Y, y', parent='topic-page')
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
        self.repo.write('topic-page', TOPIC + '\nOne more line.\n', type='topic',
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


BOOK = ('- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*. '
        'Cambridge University Press.\n')
QUEUE_TYPES = ('journal', 'proceedings', 'preprint', 'thesis')   # 0008: papers only


def reading_queue_of(bib):
    """bib.reading_queue (0008) from the module: papers cited by two or more pages that we have no note on."""
    return sorted(w['id'] for w in bib.works.values()
                  if len(w['citing_pages']) >= 2 and not w['notes'] and w['container_type'] in QUEUE_TYPES)


def reading_queue_ranks(bib):
    """The queue's (work_key, citing_pages, queue_rank): RANK() by citing pages, most first."""
    counts = {k: len(bib.works[k]['citing_pages']) for k in reading_queue_of(bib)}
    return sorted((k, n, 1 + sum(1 for m in counts.values() if m > n)) for k, n in counts.items())


class Bibliography(LoaderTest):
    def test_bibliography_matches_the_module(self):
        self.repo.write('ir-one', REFS + BOOK)
        self.repo.write('ir-two', REFS_2 + BOOK)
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
                         [('ir-one', 1, None, False), ('ir-one', 2, 'not read', False), ('ir-one', 3, None, True),
                          ('ir-one', 4, None, False)])
        vaswani = [w for w in bib.works.values() if w['arxiv'] == '1706.03762'][0]
        self.assertEqual(rows("""SELECT a.ordinal, a.author FROM bib.work_author a JOIN bib.work w
                                 ON w.work_id = a.work_id WHERE w.work_key = :k ORDER BY a.ordinal""", k=vaswani['id']),
                         [(i, a) for i, a in enumerate(vaswani['authors'], 1)])
        # All three works are cited by two pages and have no note of ours; the two papers are in the queue,
        # the textbook is not (0008), and both papers share rank 1.
        self.assertEqual(rows('SELECT work_key, citing_pages, queue_rank FROM bib.reading_queue ORDER BY work_key'),
                         reading_queue_ranks(bib))
        self.assertEqual(len(reading_queue_of(bib)), 2)
        book = [w for w in bib.works.values() if w['container_type'] == 'book'][0]
        self.assertEqual(len(book['citing_pages']), 2)
        self.assertNotIn(book['id'], reading_queue_of(bib))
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


# ---------------------------------------------------------------------------------------------------------
# Review ledger (migration 0005): acceptance tests 4 and 9
# ---------------------------------------------------------------------------------------------------------

LEDGER_HEADER = 'date\tpage\tpass\treviewer\tchecks\tverdict\tnotes'


def write_ledger(repo, lines, header=LEDGER_HEADER):
    path = repo.root / 'docs' / 'review-ledger.tsv'
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(('\n'.join([header] + lines) + '\n').encode('utf-8'))


def states():
    return dict(rows('SELECT slug, review_state FROM review.page_review_status'))


def check_ledger_rows(test, file_text):
    """Acceptance test 9: every row of the file is in review.ledger, under its line number, with its exact
    text and the fields that text holds; nothing else is there."""
    lines = file_text.split('\n')
    if lines[-1] == '':
        lines.pop()
    got = rows("""SELECT source_line, row_text, CONVERT(char(10), review_date, 23), page_slug, pass_name, reviewer,
                         checks, verdict, notes, recorded_content_sha256, recorded_review_sha256
                  FROM review.ledger ORDER BY source_line""")
    test.assertEqual([g[0] for g in got], list(range(2, len(lines) + 1)))
    for g in got:
        test.assertEqual(g[1], lines[g[0] - 1])
        fields = g[1].split('\t')
        test.assertEqual(list(g[2:9]), fields[:7])
        test.assertEqual(g[9].hex() if g[9] else '', fields[7] if len(fields) > 7 else '')
        test.assertEqual(g[10].hex() if g[10] else '', fields[8] if len(fields) > 8 else '')
    return got


class Redaction(LoaderTest):
    """A redacted text (content store step 4, design section 10) leaves the warehouse whether its page is still in
    the source (blanked) or a fix commit removed it (retired): page text, sections, passages, links, tags,
    citations and the text of works nothing else cites. Loads are keyed by the suppression version."""

    def setUp(self):
        super().setUp()
        self.repo.write('ir-one', REFS + BOOK + '\nSee [[alpha]].\n', tags='x', summary='Secret summary.')
        self.repo.write('ir-two', REFS_2)
        self.repo.commit('Add pages with references')
        self.digest = hashlib.sha256((self.repo.root / 'app' / 'content' / 'wiki' / 'ir-one.md').read_bytes()).hexdigest()
        self.load()
        self.page_id = page('ir-one')[0]
        self.book = one("SELECT work_key FROM bib.work WHERE container_type = 'book'")
        self.assertIsNotNone(self.book)

    def redact(self, version=1):
        (self.repo.root / 'app' / 'content' / 'suppressed.json').write_text(
            '{"format": 1, "version": %d, "hashes": ["%s"]}' % (version, self.digest), encoding='utf-8')

    def assert_scrubbed(self, status):
        self.assertEqual(rows('SELECT title, summary, word_count, publication_status FROM content.page '
                              'WHERE page_id = :p', p=self.page_id), [(load.WL.REDACTED_TITLE, None, 0, status)])
        for table, col in (('content.section', 'page_id'), ('content.passage', 'page_id'),
                           ('content.link', 'from_page_id'), ('content.page_tag', 'page_id'),
                           ('bib.citation', 'page_id'), ('bib.note_source', 'page_id')):
            self.assertEqual(one(f'SELECT COUNT(*) FROM {table} WHERE {col} = :p', p=self.page_id), 0, table)
        # The book only this page cited: retired, its text gone, its key kept.
        self.assertEqual(rows('SELECT title, container, publication_status FROM bib.work WHERE work_key = :k',
                              k=self.book), [(load.WL.REDACTED_TITLE, None, 'retired')])
        self.assertEqual(one('SELECT COUNT(*) FROM bib.work_author a JOIN bib.work w ON w.work_id = a.work_id '
                             'WHERE w.work_key = :k', k=self.book), 0)
        # The papers the other page cites keep everything.
        self.assertEqual(one("SELECT COUNT(*) FROM bib.work WHERE publication_status = 'active' "
                             "AND title <> :t AND title <> ''", t=load.WL.REDACTED_TITLE), 2)
        self.assertGreater(one("SELECT COUNT(*) FROM bib.citation c JOIN content.page p ON p.page_id = c.page_id "
                               "WHERE p.slug = 'ir-two'"), 0)
        self.assertEqual(last_load()[0], 'succeeded')
        self.assertEqual(one('SELECT TOP 1 parser_version FROM meta.[load] ORDER BY load_id DESC')[-3:], ' s1')

    def test_a_redacted_page_still_in_the_source_is_blanked(self):
        self.redact()
        self.load()
        self.assert_scrubbed('active')
        before = snapshot()
        self.load()
        self.assertEqual(snapshot(), before)    # a second load changes nothing

    def test_a_redacted_page_a_fix_commit_removed_is_scrubbed(self):
        self.repo.remove('ir-one')
        self.repo.commit('Remove the redacted page', retire=['ir-one'])
        self.redact()
        self.load(allow_mass_retire=True)
        self.assert_scrubbed('retired')

    def test_a_redaction_reloads_the_same_commit_at_startup(self):
        path = Path(tempfile.mkdtemp(prefix='omni-snap-')) / 'snapshot.json.gz'
        self.addCleanup(shutil.rmtree, path.parent)
        head, rows_ = load.build_snapshot(self.repo.root, 'HEAD', say=lambda *a: None)
        load.WL.write_snapshot(path, head, rows_)
        self.assertEqual(load.WL.autoload(ENGINE, path), ('already loaded', None))
        with self.assertLogs(load.WL.log):
            status, _ = load.WL.autoload(ENGINE, path, suppression=lambda: (1, frozenset([self.digest])))
        self.assertEqual(status, 'loaded')
        self.assert_scrubbed('active')


    def test_a_load_under_an_older_suppression_version_never_applies(self):
        """Codex recheck of #374: once a load under suppression version 2 has scrubbed the page, a worker or a manual
        load still holding version 1 (which lacks the hash) must not load and bring the text back."""
        path = Path(tempfile.mkdtemp(prefix='omni-snap-')) / 'snapshot.json.gz'
        self.addCleanup(shutil.rmtree, path.parent)
        head, rows_ = load.build_snapshot(self.repo.root, 'HEAD', say=lambda *a: None)
        load.WL.write_snapshot(path, head, rows_)
        with self.assertLogs(load.WL.log):
            status, _ = load.WL.autoload(ENGINE, path, suppression=lambda: (2, frozenset([self.digest])))
        self.assertEqual(status, 'loaded')
        loads = one('SELECT COUNT(*) FROM meta.[load]')
        with self.assertLogs(load.WL.log):
            status, detail = load.WL.autoload(ENGINE, path, suppression=lambda: (1, frozenset()))
        self.assertEqual((status, 'below 2' in detail), ('waiting', True))
        with self.assertRaises(load.WL.StaleSuppression):
            load._locked_run(ENGINE, head['git_sha'], head['parser_version'], lambda: rows_, False, None,
                             lambda *a: None, record=(1, frozenset()))
        self.assertEqual(one('SELECT COUNT(*) FROM meta.[load]'), loads)       # nothing recorded
        self.assertEqual(one("SELECT title FROM content.page WHERE slug = 'ir-one'"), load.WL.REDACTED_TITLE)


class Ledger(LoaderTest):
    def setUp(self):
        super().setUp()
        self.today = dt.date.today()
        self.later = self.today + dt.timedelta(days=3)

    def row(self, slug, verdict='pass', date=None, pass_name='prose-1', digest=None, review=None):
        fields = [(date or self.today).isoformat(), slug, pass_name, 'agent:test', 'checks', verdict, 'notes']
        return '\t'.join(fields + ([digest] if digest is not None else []) + ([review] if review is not None else []))

    def hashes(self, slug, section='wiki'):
        """(source hash, review hash) of a page's file, as `ledger add` records them."""
        data = (self.repo.root / 'app' / 'content' / section / f'{slug}.md').read_bytes()
        return hashlib.sha256(data).hexdigest(), load._app_module('review_status')[0].review_sha256(data)

    def test_review_hash_ignores_moves_in_the_tree(self):
        """Release 2 (0009): a review recorded with a review hash stays current when only tree keys change (topic,
        course, order), matches the latest revision with that review hash, and goes out of date on a title edit.
        Rows without a review hash compare source hashes as before."""
        digest, review = self.hashes('alpha')
        beta_digest, _ = self.hashes('beta', 'library')
        lines = [self.row('alpha', digest=digest, review=review), self.row('beta', digest=beta_digest)]
        write_ledger(self.repo, lines, header=LEDGER_HEADER + '\tcontent_sha256\treview_sha256')
        self.repo.commit('Review alpha and beta')
        self.load()
        self.assertEqual(states(), {'alpha': 'current', 'beta': 'current', 'topic-page': 'never reviewed'})
        alpha_id = page('alpha')[0]
        self.assertEqual(one('SELECT review_sha256 FROM content.page WHERE page_id = :p', p=alpha_id).hex(), review)
        self.assertEqual(one('SELECT COUNT(*) FROM content.page_revision WHERE mechanical = 1'), 0)

        # Only tree keys change: a new source hash, the same review hash, still current; the reviewed revision is
        # the latest with that review hash. beta's tags change: its row has no review hash, so it is outdated.
        self.repo.write('alpha', ALPHA, summary='First.', tags='x, Y, y', parent='beta-unit', order='5')
        self.repo.write('beta-unit', 'A unit.\n', type='topic')
        self.repo.write('beta', BETA, section='library', date='2024-05-01', authors='A. Author; B. Author',
                        source='https://example.com/paper', tags='y, z')
        moved = self.repo.commit('Move alpha in the tree', date=self.later)
        self.load()
        new_digest, new_review = self.hashes('alpha')
        self.assertNotEqual(new_digest, digest)
        self.assertEqual(new_review, review)
        self.assertEqual(states()['alpha'], 'current')
        self.assertEqual(states()['beta'], 'outdated')
        self.assertEqual(rows("""SELECT r.git_commit_sha, l.revision_match, l.reviewed_content_sha256,
                                        l.reviewed_review_sha256 FROM review.ledger l
                                 JOIN content.page_revision r ON r.revision_id = l.reviewed_revision_id
                                 WHERE l.source_line = 2"""),
                         [(moved, 'content hash', bytes.fromhex(digest), bytes.fromhex(review))])

        # A title edit changes the review hash: outdated.
        self.repo.write('alpha', ALPHA, title='Alpha Renamed', summary='First.', tags='x, Y, y', parent='beta-unit',
                        order='5')
        self.repo.commit('Retitle alpha', date=self.later)
        self.load()
        self.assertEqual(states()['alpha'], 'outdated')

        # Revisions loaded before 0009 (review hash NULL) get theirs on the next load; nothing else changes.
        snap = snapshot()
        with ENGINE.begin() as c:
            c.execute(text('UPDATE content.page_revision SET review_sha256 = NULL'))
        self.load()
        self.assertEqual(snapshot(), snap)
        check_ledger_rows(self, (self.repo.root / 'docs/review-ledger.tsv').read_text(encoding='utf-8'))

    def test_an_older_loader_cannot_leave_stale_review_hashes(self):
        """After 0009, a loader from before it (a rollback, or an old worker during a deploy) writes source hashes
        only; the triggers of 0009 clear the review hashes it would leave stale, so a changed page is never called
        current (Codex review of #374). The statements are the old loader's, as it ran them."""
        digest, review = self.hashes('alpha')
        write_ledger(self.repo, [self.row('alpha', digest=digest, review=review)],
                     header=LEDGER_HEADER + '\tcontent_sha256\treview_sha256')
        self.repo.commit('Review alpha')
        self.load()
        self.assertEqual(states()['alpha'], 'current')
        other = hashlib.sha256(b'another text').digest()
        with ENGINE.begin() as c:
            # The new loader's own statement sets both: nothing is cleared.
            n = c.execute(text("UPDATE content.page SET content_sha256 = content_sha256, review_sha256 = review_sha256 "
                               "WHERE slug = 'alpha'")).rowcount
            self.assertEqual(n, 1)
        self.assertIsNotNone(one("SELECT review_sha256 FROM content.page WHERE slug = 'alpha'"))
        with ENGINE.begin() as c:
            # An old loader's page update (0002's columns only): the review hash goes, the view compares source hashes.
            n = c.execute(text("UPDATE content.page SET content_sha256 = :h, title = title WHERE slug = 'alpha'"),
                          {'h': other}).rowcount
            self.assertEqual(n, 1)                           # the trigger keeps the caller's row count
        self.assertIsNone(one("SELECT review_sha256 FROM content.page WHERE slug = 'alpha'"))
        self.assertEqual(states()['alpha'], 'outdated')
        # An old loader rewriting the ledger row and re-resolving it: both review hashes of the row go.
        with ENGINE.begin() as c:
            c.execute(text("UPDATE review.ledger SET row_text = row_text + 'x', recorded_content_sha256 = :h "
                           "WHERE source_line = 2"), {'h': other})
        self.assertEqual(rows('SELECT recorded_review_sha256, reviewed_review_sha256 FROM review.ledger '
                              'WHERE source_line = 2'), [(None, bytes.fromhex(review))])
        with ENGINE.begin() as c:
            c.execute(text('UPDATE review.ledger SET reviewed_content_sha256 = :h, reviewed_revision_id = NULL, '
                           'revision_match = NULL WHERE source_line = 2'), {'h': other})
        self.assertEqual(rows('SELECT recorded_review_sha256, reviewed_review_sha256 FROM review.ledger '
                              'WHERE source_line = 2'), [(None, None)])
        # The next new-style load restores everything.
        self.load()
        self.assertEqual(one("SELECT review_sha256 FROM content.page WHERE slug = 'alpha'").hex(), review)
        self.assertEqual(rows('SELECT recorded_review_sha256, reviewed_review_sha256 FROM review.ledger '
                              'WHERE source_line = 2'), [(bytes.fromhex(review), bytes.fromhex(review))])
        self.assertEqual(states()['alpha'], 'current')

    def test_a_database_below_this_loaders_schema_is_refused_before_recording_a_load(self):
        loads = one('SELECT COUNT(*) FROM meta.[load]')
        with ENGINE.begin() as c:
            saved = rows('SELECT id, name, sha256, applied_at FROM meta.schema_migrations WHERE id >= 9')   # 0009 on
            c.execute(text('DELETE FROM meta.schema_migrations WHERE id >= 9'))
        try:
            with self.assertRaisesRegex(load.LoadError, 'needs 0009'):
                self.load()
            self.assertEqual(one('SELECT COUNT(*) FROM meta.[load]'), loads)
        finally:
            with ENGINE.begin() as c:
                for row in saved:
                    c.execute(text('INSERT INTO meta.schema_migrations (id, name, sha256, applied_at) '
                                   'VALUES (:i, :n, :s, :a)'), dict(zip('insa', row)))

    def test_review_hash_view_falls_back_to_source_hashes(self):
        """A page whose file has no review hash (duplicate keys are refused by the site, so a page row is set to NULL
        here as a stand-in) is compared by source hash."""
        digest, review = self.hashes('alpha')
        write_ledger(self.repo, [self.row('alpha', digest=digest, review=review)],
                     header=LEDGER_HEADER + '\tcontent_sha256\treview_sha256')
        self.repo.commit('Review alpha')
        self.load()
        with ENGINE.begin() as c:
            c.execute(text("UPDATE content.page SET review_sha256 = NULL, content_sha256 = 0x00 WHERE slug = 'alpha'"))
        self.assertEqual(states()['alpha'], 'outdated')
        with ENGINE.begin() as c:
            c.execute(text("UPDATE content.page SET content_sha256 = :h WHERE slug = 'alpha'"),
                      {'h': bytes.fromhex(digest)})
        self.assertEqual(states()['alpha'], 'current')

    def test_4_changed_page_marks_only_its_reviews_outdated(self):
        lines = [self.row('alpha'), self.row('beta'), self.row('beta', 'revise'), self.row('topic-page'),
                 self.row('alpha', date=dt.date(2000, 1, 1)),           # before the page existed
                 self.row('no-such-page')]
        write_ledger(self.repo, lines)
        self.repo.commit('Add the review ledger')
        self.load()
        self.assertEqual(states(), {'alpha': 'current', 'beta': 'incomplete', 'topic-page': 'current'})
        matched = rows('SELECT source_line, page_id, reviewed_revision_id, revision_match FROM review.ledger '
                       'ORDER BY source_line')
        self.assertEqual([m[3] for m in matched], ['inferred'] * 4 + [None, None])
        self.assertIsNotNone(matched[4][1])                             # the page is known ...
        self.assertIsNone(matched[4][2])                                # ... but no revision is made up
        self.assertEqual(matched[5][1:], (None, None, None))
        before = rows('SELECT * FROM review.ledger ORDER BY source_line')

        # Edit the topic page on a later day: only its review goes out of date.
        self.repo.write('topic-page', TOPIC + '\nOne more line.\n', type='topic',
                        summary='Topic summary.')
        self.repo.commit('Edit the topic page', date=self.later)
        self.load()
        self.assertEqual(states(), {'alpha': 'current', 'beta': 'incomplete', 'topic-page': 'outdated'})
        self.assertEqual(rows('SELECT * FROM review.ledger ORDER BY source_line'), before)

        # A new review that records the content hash names the edited revision exactly.
        digest = hashlib.sha256((self.repo.root / 'app/content/wiki/topic-page.md').read_bytes()).hexdigest()
        write_ledger(self.repo, lines + [self.row('topic-page', date=self.later, digest=digest)],
                     header=LEDGER_HEADER + '\tcontent_sha256')
        self.repo.write('delta', 'A new page.\n')
        self.repo.commit('Review the topic page; add delta', date=self.later)
        self.load()
        self.assertEqual(states(), {'alpha': 'current', 'beta': 'incomplete', 'topic-page': 'current',
                                    'delta': 'never reviewed'})
        self.assertEqual(rows("""SELECT l.revision_match, r.git_commit_sha FROM review.ledger l
                                 JOIN content.page_revision r ON r.revision_id = l.reviewed_revision_id
                                 WHERE l.source_line = 8"""),
                         [('content hash', self.repo.git('rev-parse', 'HEAD~1').decode().strip())])
        check_ledger_rows(self, (self.repo.root / 'docs/review-ledger.tsv').read_text(encoding='utf-8'))
        # Idempotent with the ledger too.
        snap = snapshot()
        self.load()
        self.assertEqual(snapshot(), snap)

    def test_ledger_follows_renames_and_edits_to_the_file(self):
        write_ledger(self.repo, [self.row('alpha'), self.row('beta')])
        self.repo.commit('Add the review ledger')
        self.load()
        alpha = page('alpha')[0]
        self.repo.move('alpha', 'alpha-renamed')
        self.repo.aliases({'alpha': 'alpha-renamed'})
        self.repo.commit('Rename alpha', date=self.later)
        self.load()
        # The row keeps the slug as written and still finds its page through the former route.
        self.assertEqual(rows('SELECT page_slug, page_id, revision_match FROM review.ledger WHERE source_line = 2'),
                         [('alpha', alpha, 'inferred')])
        self.assertEqual(states()['alpha-renamed'], 'current')   # a rename keeps the content hash
        # A row removed from the file leaves the table; a changed row is updated in place.
        ledger_id = one('SELECT ledger_id FROM review.ledger WHERE source_line = 2')
        write_ledger(self.repo, [self.row('alpha', 'revise')])
        self.repo.commit('Edit the ledger', date=self.later)
        self.load()
        self.assertEqual(rows('SELECT ledger_id, source_line, verdict FROM review.ledger'), [(ledger_id, 2, 'revise')])

    def test_bad_ledger_row_fails_the_load(self):
        self.load()
        before = snapshot()
        write_ledger(self.repo, [self.row('alpha'), 'not\ta\trow'])
        self.repo.commit('Add a broken ledger')
        with self.assertRaises(load.LoadError):
            self.load()
        self.assertIn('review-ledger.tsv line 3', last_load()[1])
        self.assertEqual(snapshot(), before)


# ---------------------------------------------------------------------------------------------------------
# Search evaluation (migration 0006)
# ---------------------------------------------------------------------------------------------------------

SETS_HEADER = 'name\tjudge\tcreated\tnotes\tprotocol'


def write_search(repo, topical=(), known=(), legacy=(), qrels=(), sets=('judge-a', 'judge-b'), notes=None,
                 created=None):
    """The files tools/search/eval reads, in a test repository. topical: (qid, split, query, need); known:
    (qid, split, slug, query); legacy: (query, slug); qrels: (qid, slug, grade, judge)."""
    ev = repo.root / 'tools' / 'search' / 'eval'
    ev.mkdir(parents=True, exist_ok=True)

    def put(path, lines):
        path.write_bytes(('\n'.join(lines) + '\n').encode('utf-8'))
    put(ev / 'topical.tsv', ['# comment line', 'qid\tsplit\tsection\tsource\tquery\tneed']
        + [f'{q}\t{s}\twiki\tthread:01\t{text_}\t{need}' for q, s, text_, need in topical])
    put(ev / 'known_items.tsv', ['qid\tsplit\tsection\tstratum\tslug\tquery']
        + [f'{q}\t{s}\twiki\twiki:csc-000\t{slug}\t{text_}' for q, s, slug, text_ in known])
    put(ev.parent / 'queries.tsv', ['# query\tbest article'] + [f'{q}\t{slug}' for q, slug in legacy])
    put(ev / 'qrels.tsv', ['qid\tslug\tgrade\tjudge'] + ['\t'.join(map(str, r)) for r in qrels])
    day = (created or dt.date.today()).isoformat()
    put(ev / 'judgment-sets.tsv', [SETS_HEADER] + [f'{s}\tTest judge {s}\t{day}\ttools/search/eval/{s}.md\t'
                                                   f'Protocol of {s}.' for s in sets])
    for s in sets:
        put(ev / f'{s}.md', (notes or {}).get(s, ['Method note: nothing to attach.']))


def judgments():
    return rows("""SELECT js.name, j.query_id, j.page_slug, j.grade, j.reason, v.version, p.slug, j.revision_match
                   FROM search.judgment j JOIN search.judgment_set js ON js.judgment_set_id = j.judgment_set_id
                   JOIN search.query_version v ON v.query_version_id = j.query_version_id
                   LEFT JOIN content.page p ON p.page_id = j.page_id ORDER BY 1, 2, 3""")


def add_run(results):
    """A run written the way record_run.py writes one, from {query_id: [slug, ...]} (the results in rank
    order), tied to the latest succeeded load. Returns its run_id."""
    with ENGINE.begin() as c:
        rid = c.execute(text("""INSERT INTO search.run (load_id, ranker, code_sha, code_dirty, config_sha256, config_json)
                                OUTPUT inserted.run_id
                                SELECT MAX(load_id), 'test', REPLICATE('0', 40), 0, HASHBYTES('SHA2_256', '{}'), '{}'
                                FROM meta.[load] WHERE status = 'succeeded'""")).scalar()
        for qid, slugs in results.items():
            c.execute(text("""INSERT INTO search.run_query (run_id, query_id, query_version_id, result_count)
                              SELECT :r, query_id, current_version_id, :n FROM search.query WHERE query_id = :q"""),
                      {'r': rid, 'q': qid, 'n': len(slugs)})
            for rank, slug in enumerate(slugs, 1):
                c.execute(text("""INSERT INTO search.run_result (run_id, query_id, rank, page_id, score)
                                  SELECT :r, :q, :k, page_id, 1.0 / :k FROM content.page WHERE slug = :s"""),
                          {'r': rid, 'q': qid, 'k': rank, 's': slug})
        c.execute(text("UPDATE search.run SET status = 'succeeded', finished_at = SYSUTCDATETIME() "
                       'WHERE run_id = :r'), {'r': rid})
    return rid


def eval_metrics():
    """tools/search/eval/metrics.py, the reference the view is checked against."""
    path = str(load.REPO / 'tools' / 'search' / 'eval')
    if path not in sys.path:
        sys.path.insert(0, path)
    import metrics
    return metrics


TOPICAL = [('T01', 'tune', 'alpha and beta', 'Pages about alpha.'), ('T02', 'held', 'beta things', 'About beta.')]
KNOWN = [('K001', 'held', 'alpha', 'the first page')]
LEGACY = [('beta query', 'beta'), ('topic query', 'topic-page')]


class SearchEval(LoaderTest):
    def test_queries_versions_and_judgments(self):
        qrels = [('T01', 'alpha', 3, 'judge-a'), ('T01', 'beta', 1, 'judge-a'), ('T02', 'gamma', 0, 'judge-a'),
                 ('T01', 'alpha', 2, 'judge-b')]
        notes = {'judge-a': ['T01 alpha: strong on alpha.', 'Method note: pages skimmed.',
                             'T01/T02 beta / gamma: a shared reason.']}
        write_search(self.repo, TOPICAL, KNOWN, LEGACY, qrels, notes=notes)
        self.repo.commit('Add the search evaluation')
        self.load()
        self.assertEqual(rows("""SELECT q.query_id, q.set_name, q.split, q.target_slug, p.slug, q.status
                                 FROM search.query q LEFT JOIN content.page p ON p.page_id = q.target_page_id
                                 ORDER BY q.query_id"""),
                         [('K001', 'known', 'held', 'alpha', 'alpha', 'active'),
                          ('L01', 'legacy', 'tune', 'beta', 'beta', 'active'),
                          ('L02', 'legacy', 'held', 'topic-page', 'topic-page', 'active'),
                          ('T01', 'topical', 'tune', None, None, 'active'),
                          ('T02', 'topical', 'held', None, None, 'active')])
        self.assertEqual(rows('SELECT query_id, version, query_text, need, definition_sha256 FROM search.query_version '
                              "WHERE query_id = 'T01'"),
                         [('T01', 1, 'alpha and beta', 'Pages about alpha.',
                           load.definition_sha256('alpha and beta', 'Pages about alpha.'))])
        self.assertEqual(judgments(), [
            ('judge-a', 'T01', 'alpha', 3, 'strong on alpha.', 1, 'alpha', 'inferred'),
            ('judge-a', 'T01', 'beta', 1, 'a shared reason.', 1, 'beta', 'inferred'),
            ('judge-a', 'T02', 'gamma', 0, 'a shared reason.', 1, None, None),     # an unwritten page: no revision
            ('judge-b', 'T01', 'alpha', 2, None, 1, 'alpha', 'inferred')])
        # The revision judged is the page's revision current on the set's date.
        self.assertEqual(rows("""SELECT DISTINCT r.git_commit_sha FROM search.judgment j
                                 JOIN content.page_revision r ON r.revision_id = j.judged_revision_id"""),
                         [(self.repo.git('rev-parse', 'HEAD~1').decode().strip(),)])
        before = snapshot()
        self.load()
        self.assertEqual(snapshot(), before)                                    # idempotent

        # A new wording makes version 2; the old judgments stay on version 1, a new one goes to version 2.
        reworded = [('T01', 'tune', 'alpha versus beta', 'Pages about alpha.')] + TOPICAL[1:]
        write_search(self.repo, reworded, KNOWN, LEGACY, qrels + [('T01', 'topic-page', 1, 'judge-a')], notes=notes)
        self.repo.commit('Reword T01')
        self.load()
        self.assertEqual(rows("SELECT version FROM search.query_version WHERE query_id = 'T01' ORDER BY version"),
                         [(1,), (2,)])
        self.assertEqual(one("""SELECT v.version FROM search.query q JOIN search.query_version v
                                ON v.query_version_id = q.current_version_id WHERE q.query_id = 'T01'"""), 2)
        self.assertEqual([(j[0], j[2], j[5]) for j in judgments() if j[1] == 'T01'],
                         [('judge-a', 'alpha', 1), ('judge-a', 'beta', 1), ('judge-a', 'topic-page', 2),
                          ('judge-b', 'alpha', 1)])
        # A change to the need alone is a new wording too; returning to an old wording reuses its version.
        write_search(self.repo, [('T01', 'tune', 'alpha and beta', 'Pages about alpha.')] + TOPICAL[1:], [], LEGACY,
                     qrels, notes=notes)
        self.repo.commit('Restore T01, drop the known item')
        self.load()
        self.assertEqual(one("""SELECT v.version FROM search.query q JOIN search.query_version v
                                ON v.query_version_id = q.current_version_id WHERE q.query_id = 'T01'"""), 1)
        self.assertEqual(one('SELECT COUNT(*) FROM search.query_version'), 6)    # no version 3
        # A query that leaves its file is retired, with its versions kept.
        self.assertEqual(rows("SELECT status FROM search.query WHERE query_id = 'K001'"), [('retired',)])
        self.assertEqual(one("SELECT COUNT(*) FROM search.query_version WHERE query_id = 'K001'"), 1)

    def test_judgment_sets_never_overwrite_each_other(self):
        """Two sets grading the same pairs keep separate rows; changing, removing or adding one set's rows
        leaves the other set's rows exactly as they were, ids included."""
        both = [('T01', 'alpha', 3, 'judge-a'), ('T01', 'beta', 1, 'judge-a'),
                ('T01', 'alpha', 1, 'judge-b'), ('T01', 'beta', 2, 'judge-b')]
        write_search(self.repo, TOPICAL, qrels=both)
        self.repo.commit('Two judges')
        self.load()
        set_b = "SELECT j.* FROM search.judgment j JOIN search.judgment_set s ON s.judgment_set_id = j.judgment_set_id " \
                "WHERE s.name = :n ORDER BY j.judgment_id"
        b_rows, a_rows = rows(set_b, n='judge-b'), rows(set_b, n='judge-a')
        self.assertEqual(len(b_rows), 2)
        self.assertEqual([(j[0], j[1], j[2], j[3]) for j in judgments()],
                         [('judge-a', 'T01', 'alpha', 3), ('judge-a', 'T01', 'beta', 1),
                          ('judge-b', 'T01', 'alpha', 1), ('judge-b', 'T01', 'beta', 2)])
        # Set a regrades one pair and drops the other; set b is untouched.
        write_search(self.repo, TOPICAL, qrels=[('T01', 'alpha', 2, 'judge-a')] + both[2:])
        self.repo.commit('Judge a regrades')
        self.load()
        self.assertEqual(rows(set_b, n='judge-b'), b_rows)
        self.assertEqual(rows(set_b, n='judge-a'), [a_rows[0][:8] + (2,) + a_rows[0][9:]])    # updated in place
        # A third set (the owner's, say) judges the same pairs: nothing of a or b changes.
        a_rows = rows(set_b, n='judge-a')
        write_search(self.repo, TOPICAL, qrels=[('T01', 'alpha', 2, 'judge-a')] + both[2:]
                     + [('T01', 'alpha', 0, 'owner'), ('T01', 'beta', 0, 'owner')],
                     sets=('judge-a', 'judge-b', 'owner'))
        self.repo.commit('The owner judges')
        self.load()
        self.assertEqual((rows(set_b, n='judge-a'), rows(set_b, n='judge-b')), (a_rows, b_rows))
        self.assertEqual(len(rows(set_b, n='owner')), 2)
        # Removing set b removes only its rows and its set.
        write_search(self.repo, TOPICAL, qrels=[('T01', 'alpha', 2, 'judge-a'), ('T01', 'alpha', 0, 'owner'),
                                                ('T01', 'beta', 0, 'owner')], sets=('judge-a', 'owner'))
        self.repo.commit('Drop judge b')
        self.load()
        self.assertEqual(rows(set_b, n='judge-a'), a_rows)
        self.assertEqual(rows('SELECT name FROM search.judgment_set ORDER BY name'), [('judge-a',), ('owner',)])
        # A judge with no judgment set, or a grade off the scale, fails the load and changes nothing.
        before = snapshot()
        write_search(self.repo, TOPICAL, qrels=[('T01', 'alpha', 2, 'judge-a'), ('T01', 'beta', 4, 'owner'),
                                                ('T02', 'beta', 1, 'stranger')], sets=('judge-a', 'owner'))
        self.repo.commit('Bad judgments')
        with self.assertRaises(load.LoadError):
            self.load()
        self.assertIn("judge 'stranger' has no row", last_load()[1])
        self.assertIn("grade '4'", last_load()[1])
        self.assertEqual(snapshot(), before)

    def test_loader_never_touches_runs(self):
        write_search(self.repo, TOPICAL, KNOWN, qrels=[('T01', 'alpha', 3, 'judge-a'), ('T02', 'beta', 2, 'judge-a')])
        self.repo.commit('Add the search evaluation')
        self.load()
        add_run({'T01': ['alpha', 'beta'], 'T02': ['beta'], 'K001': ['alpha']})
        runs = run_snapshot()
        self.assertEqual(dict(rows("SELECT table_name, authority FROM meta.table_class WHERE schema_name = 'search' "
                                   "AND table_name LIKE 'run%'")),
                         {'run': 'authoritative', 'run_query': 'authoritative', 'run_result': 'authoritative'})
        self.assertFalse({('search', t) for t in ('run', 'run_query', 'run_result')} & set(load.TABLES))
        # Reword a query, drop another with its judgments, drop the known item: the run keeps its rows, and the
        # queries it ran are retired, not deleted.
        write_search(self.repo, [('T01', 'tune', 'alpha only', 'Pages about alpha.')],
                     qrels=[('T01', 'alpha', 3, 'judge-a')])
        self.repo.commit('Change the queries')
        self.load()
        self.assertEqual(run_snapshot(), runs)
        self.assertEqual(rows("SELECT query_id, status FROM search.query WHERE query_id IN ('K001', 'T02') ORDER BY 1"),
                         [('K001', 'retired'), ('T02', 'retired')])
        # A loader that listed a run table would be refused before touching anything.
        with mock.patch.object(load.WL, 'TABLES', load.WL.TABLES + [('search', 'run_result')]):
            with self.assertRaises(load.LoadError):
                self.load()
        self.assertIn('search.run_result (authoritative)', last_load()[1])
        self.assertEqual(run_snapshot(), runs)
        # And record_run.py writes only tables classed authoritative.
        with ENGINE.begin() as c:
            c.execute(text("UPDATE meta.table_class SET authority = 'imported' "
                           "WHERE schema_name = 'search' AND table_name = 'run'"))
        try:
            with ENGINE.connect() as c, self.assertRaises(record_run.RunError):
                record_run.check_authority(c)
        finally:
            with ENGINE.begin() as c:
                c.execute(text("UPDATE meta.table_class SET authority = 'authoritative' "
                               "WHERE schema_name = 'search' AND table_name = 'run'"))

    def test_ndcg10_view_matches_metrics(self):
        """search.ndcg10 against metrics.topical, the function evaluate.py uses, on cases that matter: more
        than ten results, unjudged pages in the top ten, a judged page no run found and one that does not
        exist, a set that graded everything 0, and a query that returned nothing."""
        slugs = [f'page-{i:02d}' for i in range(1, 15)]
        for s in slugs:
            self.repo.write(s, f'Page {s}.\n')
        qrels = ([('T01', s, g, 'judge-a') for s, g in zip(slugs, [3, 0, 2, 1, 3, 2, 1, 1, 0, 2, 3, 3])]
                 + [('T01', 'never-written', 3, 'judge-a'), ('T02', 'page-01', 0, 'judge-a'),
                    ('T01', 'page-02', 3, 'judge-b'), ('T02', 'page-03', 2, 'judge-b')])
        topical = TOPICAL + [('T03', 'tune', 'nothing here', 'A need.')]
        write_search(self.repo, topical, qrels=qrels + [('T03', 'page-01', 2, 'judge-a')])
        self.repo.commit('Pages and judgments')
        self.load()
        ranked = {'T01': ['page-14', 'page-02', 'page-01', 'page-13', 'page-05', 'page-03', 'page-04', 'page-09',
                          'page-06', 'page-12', 'page-11', 'page-07'],
                  'T02': ['page-01', 'page-03', 'page-02'], 'T03': []}
        rid = add_run(ranked)
        M = eval_metrics()
        got = {(q, s): (n, j) for q, s, n, j in rows(
            'SELECT query_id, judgment_set, ndcg10, j10 FROM search.ndcg10 WHERE run_id = :r', r=rid)}
        expected = {}
        for judge in ('judge-a', 'judge-b'):
            judged = {}
            for q, slug, g, j in qrels + [('T03', 'page-01', 2, 'judge-a')]:
                if j == judge:
                    judged.setdefault(q, {})[slug] = float(g)
            for q, d in judged.items():
                m = M.topical(ranked[q], d)
                expected[(q, judge)] = (None if m['nDCG@10'] != m['nDCG@10'] else m['nDCG@10'], m['J@10'])
        self.assertEqual(set(got), set(expected))
        for key, (n, j) in expected.items():
            if n is None:
                self.assertIsNone(got[key][0], key)                  # ideal DCG 0: NULL, as evaluate.py's NaN
            else:
                self.assertAlmostEqual(got[key][0], n, places=12, msg=key)
            self.assertAlmostEqual(float(got[key][1]), j, places=12, msg=key)
        self.assertEqual(got[('T03', 'judge-a')], (0.0, 0))           # ran, returned nothing: 0, not missing
        self.assertIsNone(got[('T02', 'judge-a')][0])                 # everything graded 0


# ---------------------------------------------------------------------------------------------------------
# The load at startup (app/warehouse_load.py): a snapshot file applied once per commit, under a lock
# ---------------------------------------------------------------------------------------------------------

def staged():
    """The rows of every stage table without their load_id (the first column), sorted."""
    return {t: sorted(r[1:] for r in rows(f'SELECT * FROM {t}')) for t in STAGED}


def load_count():
    return one('SELECT COUNT(*) FROM meta.[load]')


class AutoLoad(LoaderTest):
    def setUp(self):
        super().setUp()
        self.tmp = Path(tempfile.mkdtemp(prefix='omni-snap-'))
        self.path = self.tmp / 'snapshot.json.gz'
        self.snap()

    def tearDown(self):
        shutil.rmtree(self.tmp)
        super().tearDown()

    def snap(self, **header):
        head, rows_ = load.build_snapshot(self.repo.root, 'HEAD', say=lambda *a: None)
        load.WL.write_snapshot(self.path, dict(head, **header), rows_)
        return head

    def auto(self, **kw):
        return load.WL.autoload(ENGINE, self.path, **kw)

    def test_snapshot_file_stages_what_the_loader_stages_once_per_commit(self):
        refreshed = []
        with self.assertLogs(load.WL.log) as cm:
            status, _ = self.auto(on_success=lambda: refreshed.append(1))
        self.assertEqual((status, refreshed, len(cm.output)), ('loaded', [1], 1))
        via_file, staged_via_file = logical(), staged()
        reset()
        self.load()                          # tools/db/load.py: parse and apply in one command
        self.assertEqual(staged(), staged_via_file)
        self.assertEqual(logical(), via_file)
        # The commit has a succeeded load now: nothing more happens, however often a worker starts.
        before, n = snapshot(), load_count()
        for _ in range(3):
            self.assertEqual(self.auto(on_success=lambda: refreshed.append(1)), ('already loaded', None))
        self.assertEqual((snapshot(), load_count(), refreshed), (before, n, [1]))

    def test_one_loader_at_a_time(self):
        with load.WL.applock(ENGINE, 0) as got:
            self.assertTrue(got)
            self.assertEqual(self.auto(lock_wait_ms=200), ('busy', None))     # another worker is loading
            with mock.patch.object(load.WL, 'LOCAL_LOCK_WAIT_MS', 200), self.assertRaises(load.LoadError) as e:
                self.load()                                                    # and so does load.py wait
            self.assertIn('load lock', str(e.exception))
        self.assertEqual(load_count(), 0)
        self.assertEqual(self.auto()[0], 'loaded')                             # the lock was released

    def test_schema_behind_skips_without_a_trace(self):
        self.snap(schema_version=99)
        with self.assertLogs(load.WL.log) as cm:
            status, detail = self.auto()
        self.assertEqual(status, 'schema behind')
        self.assertIn('0099', detail)
        self.assertEqual(len(cm.output), 1)
        self.assertEqual(load_count(), 0)
        latest = one('SELECT MAX(id) FROM meta.schema_migrations')
        self.snap(schema_version=latest)
        self.assertEqual(self.auto()[0], 'loaded')

    def test_failure_is_recorded_soft_and_retried_a_few_times(self):
        self.load()
        self.repo.write('beta', BETA + '\nOne more line.\n', section='library', date='2024-05-01',
                        authors='A. Author; B. Author', source='https://example.com/paper', tags='y')
        self.repo.commit('Edit beta')
        self.snap()
        before = snapshot()

        def boom(conn):
            raise RuntimeError('injected failure')
        for attempt in range(load.WL.MAX_ATTEMPTS):
            with self.assertLogs(load.WL.log) as cm:
                self.assertEqual(self.auto(fail_hook=boom), ('failed', 'RuntimeError: injected failure'))
            self.assertEqual(len(cm.output), 1)
            self.assertEqual(snapshot(), before)
            self.assertEqual(last_load()[:2], ('failed', 'RuntimeError: injected failure'))
        n = load_count()
        with self.assertLogs(load.WL.log):
            self.assertEqual(self.auto()[0], 'gave up')                        # no endless retries
        self.assertEqual(load_count(), n)
        self.assertEqual(self.load()['pages_changed'], 1)                     # the owner's load goes through

    def test_abandoned_load_is_closed(self):
        """A worker killed mid-load leaves its row 'running'; the next load (holding the lock) closes it."""
        sha = self.repo.git('rev-parse', 'HEAD').decode().strip()
        with ENGINE.begin() as c:
            c.execute(text("INSERT INTO meta.[load] (git_sha, parser_version) VALUES (:s, 'killed')"), {'s': sha})
        self.assertEqual(self.auto()[0], 'loaded')
        self.assertEqual(rows("SELECT status, error FROM meta.[load] WHERE parser_version = 'killed'"),
                         [('failed', 'abandoned: the process ended before the load finished')])


# ---------------------------------------------------------------------------------------------------------
# The commit-depth watermark (migration 0010; docs/plan.md 6a; Codex, #376, finding 3)
# ---------------------------------------------------------------------------------------------------------

class Watermark(LoaderTest):
    """Two loader processes (tools/db/load.py) of two commits of main, in both completion orders, and with a
    suppression-version change: the warehouse never ends at the older commit unless a rollback is asked for, and a
    refused load leaves no row (so it counts as no failed attempt)."""

    def setUp(self):
        super().setUp()
        self.older = self.repo.git('rev-parse', 'HEAD').decode().strip()          # depth 1
        self.repo.write('beta', BETA + '\nA newer line.\n', section='library', date='2024-05-01',
                        authors='A. Author; B. Author', source='https://example.com/paper', tags='y')
        self.newer = self.repo.commit('Edit beta')                                 # depth 2
        self.newer_beta = hashlib.sha256((self.repo.root / 'app' / 'content' / 'library' / 'beta.md')
                                         .read_bytes()).hexdigest()

    def process(self, sha, *extra):
        """Start tools/db/load.py in a process of its own (DB_URL, set by setUpModule, points it at omni_test)."""
        return subprocess.Popen([sys.executable, str(HERE / 'load.py'), '--repo', str(self.repo.root),
                                 '--commit', sha, *extra], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding='utf-8', errors='replace')

    def finish(self, proc):
        out, _ = proc.communicate(timeout=300)
        return proc.returncode, out

    def loads(self):
        return rows('SELECT git_sha, status, commit_depth, parser_version FROM meta.[load] ORDER BY load_id')

    def beta(self):
        return one("SELECT content_sha256 FROM content.page WHERE slug = 'beta'").hex()

    def assert_newer_held(self):
        self.assertEqual(self.beta(), self.newer_beta)
        self.assertEqual(one("SELECT TOP 1 git_sha FROM meta.[load] WHERE status = 'succeeded' ORDER BY load_id DESC"),
                         self.newer)

    def test_newer_finishing_first_then_older_is_refused(self):
        code, out = self.finish(self.process(self.newer))
        self.assertEqual(code, 0, out)
        before, n = snapshot(), load_count()
        code, out = self.finish(self.process(self.older))
        self.assertEqual(code, 1)
        self.assertIn('load refused (older than loaded): commit depth 1 is below 2', out)
        self.assertEqual((snapshot(), load_count()), (before, n))                 # nothing written, no failed row
        self.assert_newer_held()
        self.assertEqual(self.loads(), [(self.newer, 'succeeded', 2, load.parser_version())])

    def test_older_finishing_first_then_newer_loads(self):
        for sha in (self.older, self.newer):
            code, out = self.finish(self.process(sha))
            self.assertEqual(code, 0, out)
        self.assert_newer_held()
        self.assertEqual([r[:3] for r in self.loads()], [(self.older, 'succeeded', 1), (self.newer, 'succeeded', 2)])

    def waiters(self):
        return one("SELECT COUNT(*) FROM sys.dm_tran_locks WHERE resource_type = 'APPLICATION' "
                   "AND request_status = 'WAIT' AND resource_database_id = DB_ID()")

    def concurrently(self, first, second):
        """Both processes started while the load lock is held, `first` queued before `second`; then released. SQL
        Server grants the waiting requests in the order they queued."""
        with load.WL.applock(ENGINE, 0) as got:
            self.assertTrue(got)
            procs = []
            for i, sha in enumerate((first, second), 1):
                procs.append(self.process(sha))
                deadline = time.time() + 120          # the process parses the commit before it asks for the lock
                while self.waiters() < i:
                    self.assertLess(time.time(), deadline, 'the loader never queued for the lock')
                    self.assertIsNone(procs[-1].poll(), procs[-1].communicate()[0] if procs[-1].poll() else '')
                    time.sleep(0.2)
        return [self.finish(p) for p in procs]

    def test_two_processes_at_once_newer_first(self):
        (c1, o1), (c2, o2) = self.concurrently(self.newer, self.older)
        self.assertEqual(c1, 0, o1)
        self.assertEqual(c2, 1, o2)
        self.assertIn('older than loaded', o2)
        self.assert_newer_held()
        self.assertEqual([r[:2] for r in self.loads()], [(self.newer, 'succeeded')])

    def test_two_processes_at_once_older_first(self):
        (c1, o1), (c2, o2) = self.concurrently(self.older, self.newer)
        self.assertEqual((c1, c2), (0, 0), o1 + o2)
        self.assert_newer_held()
        self.assertEqual([r[:2] for r in self.loads()], [(self.older, 'succeeded'), (self.newer, 'succeeded')])

    def test_an_older_load_overtaken_while_it_staged_changes_nothing(self):
        """The older load passed its early check with nothing loaded; its session lock was lost (simulated: it held
        none) and the newer load, another process, committed while it staged. Inside its reconciling transaction it
        reads the watermark again and stops, refused, before any change. (The newer load, taking the lock, had closed
        the older's row as abandoned, as it closes any 'running' row; that record stays.)"""
        real_stage = load.WL.stage
        newer = []

        def stage_then_overtaken(eng, load_id, rows_):
            real_stage(eng, load_id, rows_)
            newer.append(self.finish(self.process(self.newer)))

        @contextlib.contextmanager
        def lost(eng, wait_ms):
            yield True
        with mock.patch.object(load.WL, 'applock', lost), mock.patch.object(load.WL, 'stage', stage_then_overtaken):
            with self.assertRaises(load.WL.NotNewer) as e:
                load.load(ENGINE, self.repo.root, self.older, quiet=True)
        self.assertEqual(e.exception.status, 'older than loaded')
        self.assertEqual(newer[0][0], 0, newer[0][1])
        self.assert_newer_held()
        self.assertEqual([r[:2] for r in self.loads()], [(self.older, 'failed'), (self.newer, 'succeeded')])
        self.assertEqual(one('SELECT TOP 1 error FROM meta.[load] ORDER BY load_id'),
                         'abandoned: the process ended before the load finished')

    def redact(self, version):
        digest = hashlib.sha256((self.repo.root / 'app' / 'content' / 'wiki' / 'alpha.md').read_bytes()).hexdigest()
        (self.repo.root / 'app' / 'content' / 'suppressed.json').write_text(
            '{"format": 1, "version": %d, "hashes": ["%s"]}' % (version, digest), encoding='utf-8')

    def test_a_suppression_version_change_reloads_the_newer_commit_and_never_the_older(self):
        """Finding 3's case: after a redaction raises the suppression version, an old worker's older snapshot is not
        loaded under the new version, while the newer commit loads again under it."""
        code, out = self.finish(self.process(self.newer))
        self.assertEqual(code, 0, out)
        self.redact(1)
        code, out = self.finish(self.process(self.older))                       # the older commit under s1
        self.assertEqual(code, 1)
        self.assertIn('older than loaded', out)
        code, out = self.finish(self.process(self.newer))                       # the same commit under s1: loads
        self.assertEqual(code, 0, out)
        self.assertEqual(one("SELECT title FROM content.page WHERE slug = 'alpha'"), load.WL.REDACTED_TITLE)
        self.assert_newer_held()
        self.assertEqual([(r[0], r[1], r[3][-3:]) for r in self.loads()],
                         [(self.newer, 'succeeded', load.parser_version()[-3:]), (self.newer, 'succeeded', ' s1')])
        # And the snapshot path the site takes: the older commit's snapshot under s1 is a final refusal.
        path = Path(tempfile.mkdtemp(prefix='omni-snap-')) / 'snapshot.json.gz'
        self.addCleanup(shutil.rmtree, path.parent)
        head, rows_ = load.build_snapshot(self.repo.root, self.older, say=lambda *a: None)
        self.assertEqual(head['commit_depth'], 1)
        load.WL.write_snapshot(path, head, rows_)
        n = load_count()
        with self.assertLogs(load.WL.log):
            status, detail = load.WL.autoload(ENGINE, path, suppression=lambda: (1, frozenset()))
        self.assertEqual(status, 'older than loaded')
        self.assertEqual(load.WL.safe_detail(status, detail),
                         f'commit depth 1 is below 2, the loaded commit {self.newer[:7]}')
        self.assertEqual(load_count(), n)

    def test_a_rollback_is_explicit(self):
        load.load(ENGINE, self.repo.root, self.newer, quiet=True)
        with self.assertRaises(load.WL.NotNewer):
            load.load(ENGINE, self.repo.root, self.older, quiet=True)
        code, out = self.finish(self.process(self.older, '--allow-rollback'))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.loads()[-1][:3], (self.older, 'succeeded', 1))   # the watermark is now the rollback's
        self.assertNotEqual(self.beta(), self.newer_beta)
        load.load(ENGINE, self.repo.root, self.newer, quiet=True)             # and moving forward again loads
        self.assert_newer_held()

    def without_0010(self):
        """The database as before 0010 is applied (the column stays; the loader goes by the migration record)."""
        saved = rows('SELECT id, name, sha256, applied_at FROM meta.schema_migrations WHERE id = 10')
        self.assertEqual(len(saved), 1)
        with ENGINE.begin() as c:
            c.execute(text('DELETE FROM meta.schema_migrations WHERE id = 10'))

        def restore():
            with ENGINE.begin() as c:
                c.execute(text('IF NOT EXISTS (SELECT 1 FROM meta.schema_migrations WHERE id = :i) '
                               'INSERT INTO meta.schema_migrations (id, name, sha256, applied_at) '
                               'VALUES (:i, :n, :s, :a)'), dict(zip('insa', saved[0])))
        self.addCleanup(restore)
        return restore

    def test_below_0010_the_loader_behaves_as_before_and_backfill_switches_it_on(self):
        restore = self.without_0010()
        load.load(ENGINE, self.repo.root, self.newer, quiet=True)
        load.load(ENGINE, self.repo.root, self.older, quiet=True)             # as before 0010: nothing refused
        self.assertEqual([r[2] for r in self.loads()], [None, None])          # and no depth recorded
        with self.assertRaisesRegex(load.LoadError, 'needs 0010'):
            load.backfill_depth(ENGINE, self.repo.root, say=lambda *a: None)
        restore()
        self.assertEqual(load.backfill_depth(ENGINE, self.repo.root, say=lambda *a: None), 2)
        self.assertEqual([r[2] for r in self.loads()], [2, 1])                # the latest load is the older commit
        load.load(ENGINE, self.repo.root, self.newer, quiet=True)
        with self.assertRaises(load.WL.NotNewer):
            load.load(ENGINE, self.repo.root, self.older, quiet=True)
        self.assertEqual(self.loads()[-1][:3], (self.newer, 'succeeded', 2))


# ---------------------------------------------------------------------------------------------------------
# The statistics page's warehouse queries (app/home_stats.sql), on a migrated and loaded database
# ---------------------------------------------------------------------------------------------------------

class Hardening(LoaderTest):
    """The write lock, the check that a load still owns its staged rows, and the guard on imported tables
    (docs/reviews/2026-11-15-code-review.md, database findings)."""

    def ledger_row(self, slug):
        return '\t'.join([dt.date.today().isoformat(), slug, 'prose-1', 'agent:test', 'checks', 'pass', 'notes'])

    def test_a_missing_ledger_file_does_not_empty_the_table(self):
        write_ledger(self.repo, [self.ledger_row('alpha'), self.ledger_row('beta')])
        self.repo.commit('Add the review ledger')
        self.load()
        self.assertEqual(one('SELECT COUNT(*) FROM review.ledger'), 2)
        before = snapshot()
        (self.repo.root / 'docs' / 'review-ledger.tsv').unlink()
        self.repo.commit('Lose the ledger')
        with self.assertRaises(load.LoadError) as e:
            self.load()
        self.assertIn('review.ledger, which holds 2', str(e.exception))
        self.assertEqual(snapshot(), before)
        self.assertEqual(last_load()[0], 'failed')
        self.assertIn('--allow-mass-retire', last_load()[1])
        self.load(allow_mass_retire=True)                        # said to be intended: the table empties
        self.assertEqual(one('SELECT COUNT(*) FROM review.ledger'), 0)
        self.load()                                              # and an empty table needs no flag again
        self.assertEqual(last_load()[0], 'succeeded')

    def interfere(self, sql):
        """Run a load during which, between staging and reconciling, another session runs `sql` (as a
        second loader would if this one's session lock were lost)."""
        real = load.WL.stage

        def stage_then_interfere(eng, load_id, rows_):
            real(eng, load_id, rows_)
            with eng.begin() as c:
                c.execute(text(sql), {'lid': load_id})
        with mock.patch.object(load.WL, 'stage', stage_then_interfere):
            return self.load()

    def test_a_load_whose_staged_rows_were_cleared_changes_nothing(self):
        self.load()
        before = snapshot()
        self.repo.write('alpha', 'Changed text.\n', title='Alpha')
        self.repo.commit('Change alpha')
        with self.assertRaises(load.LoadError) as e:
            self.interfere('DELETE FROM stage.page WHERE load_id = :lid')
        self.assertIn('stage.page holds 0 of', str(e.exception))
        self.assertEqual(snapshot(), before)                     # no page retired, nothing changed
        self.assertEqual(last_load()[0], 'failed')
        self.load()
        self.assertEqual(last_load()[0], 'succeeded')

    def test_a_load_overtaken_by_a_newer_one_changes_nothing(self):
        self.load()
        before = snapshot()
        self.repo.write('alpha', 'Changed text.\n', title='Alpha')
        self.repo.commit('Change alpha')
        with self.assertRaises(load.LoadError) as e:
            self.interfere("INSERT INTO meta.[load] (git_sha, parser_version, status, finished_at) "
                           "VALUES (REPLICATE('b', 40), 'other', 'failed', SYSUTCDATETIME())")
        self.assertIn('started after this one', str(e.exception))
        self.assertEqual(snapshot(), before)

    def test_writes_wait_for_the_write_lock(self):
        with ENGINE.begin() as c:
            load.WL.write_lock(c)                                # another load's transaction is writing
            with mock.patch.object(load.WL, 'WRITE_LOCK_WAIT_MS', 200), self.assertRaises(load.LoadError) as e:
                self.load()
            self.assertIn('another load is writing', str(e.exception))
        self.assertEqual(one("SELECT COUNT(*) FROM content.page"), 0)
        self.load()                                              # released with that transaction
        self.assertEqual(last_load()[0], 'succeeded')


class HomeStats(LoaderTest):
    def test_home_page_queries(self):
        """Every query in app/home_stats.sql runs, through the app's own fetch (one connection, timeouts
        set), and gives the figures the loaded fixtures imply."""
        import_site()                  # without .env, so the app starts no warehouse thread of its own
        from app import home_stats
        today = dt.date.today().isoformat()
        write_ledger(self.repo, [f'{today}\talpha\tprose-1\tagent:test\tchecks\tpass\tnotes',
                                 f'{today}\tbeta\tprose-1\tagent:test\tchecks\trevise\tnotes'])
        write_search(self.repo, TOPICAL, KNOWN, LEGACY,
                     qrels=[('T01', 'alpha', 3, 'judge-a'), ('T01', 'beta', 1, 'judge-a'), ('T02', 'beta', 2, 'judge-b')])
        self.repo.commit('Ledger and judgments')
        self.load()
        rid = add_run({'T01': ['beta', 'alpha'], 'T02': ['beta']})

        f = home_stats.fetch(os.environ['DB_URL'])
        self.assertEqual(f['git_sha'], self.repo.git('rev-parse', 'HEAD').decode().strip())
        self.assertIsNotNone(f['as_of'].tzinfo)
        self.assertEqual(sorted(p['slug'] for p in f['recent']), ['alpha', 'beta'])   # topic pages left out
        self.assertEqual(f['reviews'], {'current': 1, 'outdated': 0, 'incomplete': 1, 'never reviewed': 1,
                                        'unknown': 0})
        self.assertEqual(f['pages_tracked'], 3)
        self.assertEqual((f['works'], f['works_verified']),
                         (one("SELECT COUNT(*) FROM bib.work WHERE publication_status = 'active'"), 0))
        self.assertEqual((f['judgments'], f['judgment_sets']), (3, 2))
        self.assertEqual(f['run']['run_id'], rid)
        sets = {s['name']: s for s in f['run']['sets']}
        ideal = 7 + 1 / math.log2(3)
        self.assertAlmostEqual(sets['judge-a']['ndcg10'], (1 + 7 / math.log2(3)) / ideal, places=9)
        self.assertAlmostEqual(sets['judge-a']['j10'], 0.2, places=9)
        self.assertEqual((sets['judge-b']['ndcg10'], sets['judge-b']['queries']), (1.0, 1))
        # J@10 is 0.2 and 0.1 here, so neither nDCG is shown: both sets appear only as judgment counts.
        self.assertEqual([s['comparable'] for s in f['run']['sets']], [False, False])
        self.assertEqual(f['other_sets'], [{'label': 'judge-a', 'judgments': 2}, {'label': 'judge-b', 'judgments': 1}])
        self.assertEqual(sets['judge-b']['judge'], 'Test judge judge-b')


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
        self.assertEqual(rows('SELECT work_key, citing_pages, queue_rank FROM bib.reading_queue ORDER BY work_key'),
                         reading_queue_ranks(site))

    def test_9_real_ledger_rows_recoverable_with_no_fabricated_revision(self):
        """Acceptance test 9 on the real ledger: every row is recoverable from the table, and each inferred
        revision is the one git's own history gives (the page's last commit on or before the review date, by
        the commit's local date); a row without one really has none."""
        file_text = load.git(load.REPO, 'show', 'HEAD:docs/review-ledger.tsv').decode('utf-8')
        got = check_ledger_rows(self, file_text)
        self.assertEqual(len(got), file_text.count('\n') - 1)
        ledger = rows("""SELECT l.source_line, CONVERT(char(10), l.review_date, 23), p.section, p.slug,
                                r.git_commit_sha, l.revision_match, l.reviewed_content_sha256, r.content_sha256,
                                l.recorded_content_sha256
                         FROM review.ledger l LEFT JOIN content.page p ON p.page_id = l.page_id
                         LEFT JOIN content.page_revision r ON r.revision_id = l.reviewed_revision_id""")
        pages = {(s, slug) for _, _, s, slug, *_ in ledger if slug}
        with ThreadPoolExecutor(max_workers=8) as pool:
            history = dict(zip(pages, pool.map(
                lambda p: load.file_history(load.REPO, 'HEAD', f'app/content/{p[0]}/{p[1]}.md'), pages)))
        unmatched = 0
        for line, date, section, slug, commit, match, reviewed, rev_sha, recorded in ledger:
            if recorded is not None:
                continue                      # a recorded hash is matched by content, not by date
            # committed_at is 'YYYY-MM-DD HH:MM:SS+hh:mm' in the committer's zone: its first ten characters
            # are the local date. The latest such commit by its absolute time.
            candidates = [(dt.datetime.fromisoformat(h['committed_at']), h['git_commit_sha'])
                          for h in history.get((section, slug), []) if h['committed_at'][:10] <= date]
            expected = max(candidates)[1] if candidates else None
            self.assertEqual(commit, expected, f'ledger line {line}')
            self.assertEqual(match, 'inferred' if expected else None, f'ledger line {line}')
            self.assertEqual(reviewed, rev_sha, f'ledger line {line}')
            unmatched += expected is None
        print(f'\n  ledger: {len(got)} rows, {len(got) - unmatched} with an inferred revision, {unmatched} without',
              file=sys.stderr)
        self.assertEqual(sum(1 for s in rows('SELECT review_state FROM review.page_review_status')),
                         one("SELECT COUNT(*) FROM content.page WHERE publication_status = 'active'"))

    def test_8_real_clean_rebuild(self):
        before = logical()
        reset()
        load.load(ENGINE, quiet=True)
        self.assertEqual(logical(), before)

    def test_snapshot_file_real(self):
        """A clean rebuild through the deploy's path: this repository's snapshot written to a file (as the
        deploy job does), then applied as the site does at startup, with the site's own engine settings."""
        before = logical()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'snapshot.json.gz'
            t0 = time.perf_counter()
            head, rows_ = load.build_snapshot(load.REPO, 'HEAD', say=lambda *a: None)
            size = load.WL.write_snapshot(path, head, rows_)
            parsed = time.perf_counter() - t0
            reset()
            eng = load.WL.make_engine(os.environ['DB_URL'])
            try:
                t0 = time.perf_counter()
                status, detail = load.WL.autoload(eng, path)
                applied = time.perf_counter() - t0
                self.assertEqual(load.WL.autoload(eng, path), ('already loaded', None))
            finally:
                eng.dispose()
        self.assertEqual(status, 'loaded', detail)
        self.assertEqual(logical(), before)
        print(f'\n  snapshot: {size // 1024} KB, parsed in {parsed:.0f} s, applied in {applied:.0f} s ({detail})',
              file=sys.stderr)

    def test_search_real(self):
        """Every query and judgment in tools/search is in the warehouse, each judgment with the page it names
        and the revision current on its set's date."""
        src, problems = load.parse_search(load.REPO, 'HEAD')
        self.assertEqual(problems, [])
        # Expected counts come from the query files at HEAD, so adding or removing a query does not make
        # this test stale.
        per_set = {}
        for q in src['queries']:
            per_set[q['set_name']] = per_set.get(q['set_name'], 0) + 1
        self.assertEqual(set(per_set), {'known', 'legacy', 'topical'})
        self.assertEqual(rows("SELECT set_name, COUNT(*) FROM search.query WHERE status = 'active' "
                              'GROUP BY set_name ORDER BY set_name'), sorted(per_set.items()))
        self.assertEqual(one('SELECT COUNT(*) FROM search.query_version'), len(src['queries']))
        self.assertEqual(one("SELECT COUNT(*) FROM search.query WHERE set_name <> 'topical' AND target_page_id IS NULL"), 0)
        by_set = dict(rows('SELECT s.name, COUNT(*) FROM search.judgment j JOIN search.judgment_set s '
                           'ON s.judgment_set_id = j.judgment_set_id GROUP BY s.name'))
        # Expected counts come from qrels.tsv itself, so a new judgment set (e.g. the owner's 'mdb')
        # does not make this test stale.
        qrels = (load.REPO / 'tools' / 'search' / 'eval' / 'qrels.tsv').read_text(encoding='utf-8').splitlines()
        expected = {}
        for line in qrels[1:]:
            if line.strip():
                judge = line.split('\t')[3]
                expected[judge] = expected.get(judge, 0) + 1
        self.assertEqual(by_set, expected)
        self.assertGreater(expected.get('claude-sonnet-5-5-skim', 0), 1000)     # the skim set is present in full
        stats = rows("""SELECT COUNT(*), COUNT(page_id), COUNT(judged_revision_id), COUNT(reason),
                               SUM(CASE WHEN revision_match = 'inferred' THEN 1 ELSE 0 END)
                        FROM search.judgment""")[0]
        self.assertEqual(stats[0], len(src['judgments']))
        self.assertEqual(stats[2], stats[4])                 # every revision found is marked inferred
        self.assertGreater(stats[3], 0)
        print(f'\n  search: {stats[0]} judgments, {stats[1]} with a page, {stats[2]} with an inferred revision, '
              f'{stats[3]} with a reason', file=sys.stderr)
        # The inferred revision is never after the judging date.
        self.assertEqual(one("""SELECT COUNT(*) FROM search.judgment j
                                JOIN search.judgment_set s ON s.judgment_set_id = j.judgment_set_id
                                JOIN content.page_revision r ON r.revision_id = j.judged_revision_id
                                WHERE CAST(r.committed_at AS date) > s.created"""), 0)

    def test_ndcg10_real_matches_evaluate(self):
        """A recorded baseline run gives, through search.ndcg10, the numbers evaluate.py prints for
        `--set topical --judge claude-sonnet-5-5-skim`, and query by query those of metrics.topical; loading
        again leaves the run alone. (The value itself moves as pages are added, so it is printed, not pinned.)"""
        judge = 'claude-sonnet-5-5-skim'
        rid = record_run.record(ENGINE, 'baseline', allow_dirty=True, quiet=True)
        self.assertEqual(rows('SELECT status, ranker FROM search.run WHERE run_id = :r', r=rid), [('succeeded', 'baseline')])
        src, problems = load.parse_search(load.REPO, 'HEAD')
        self.assertEqual(problems, [])
        expected = sum(1 for q in src['queries'] if q['set_name'] in record_run.SETS)   # every query, from the files
        self.assertEqual(one('SELECT COUNT(*) FROM search.run_query WHERE run_id = :r', r=rid), expected)
        runs = run_snapshot()
        load.load(ENGINE, quiet=True)
        self.assertEqual(run_snapshot(), runs)

        view = {q: (n, float(j)) for q, n, j in rows(
            'SELECT query_id, ndcg10, j10 FROM search.ndcg10 WHERE run_id = :r AND judgment_set = :j', r=rid, j=judge)}
        M = eval_metrics()
        R = record_run.rankers_module()
        search, judged = R.build('baseline'), M.qrels(judge)
        topical = [q for q in M.topical_set() if q['qid'] in judged]
        self.assertEqual(set(view), {q['qid'] for q in topical})
        for q in topical:
            m = M.topical(search(q['query'], 100), judged[q['qid']])
            if m['nDCG@10'] != m['nDCG@10']:                     # NaN: no judged page above grade 0
                self.assertIsNone(view[q['qid']][0], q['qid'])
            else:
                self.assertAlmostEqual(view[q['qid']][0], m['nDCG@10'], places=9, msg=q['qid'])
            self.assertAlmostEqual(view[q['qid']][1], m['J@10'], places=9, msg=q['qid'])

        # evaluate.py itself, in this process (its site import must not read .env either).
        sys.path.insert(0, str(load.REPO / 'tools' / 'search'))
        import evaluate
        out = io.TextIOWrapper(io.BytesIO(), encoding='utf-8')
        saved = sys.modules.get('dotenv')
        sys.modules['dotenv'] = types.SimpleNamespace(load_dotenv=lambda *a, **k: False)
        try:
            with contextlib.redirect_stdout(out):
                evaluate.main(['--set', 'topical', '--judge', judge, '--resamples', '200'])
        finally:
            if saved is None:
                del sys.modules['dotenv']
            else:
                sys.modules['dotenv'] = saved
        out.flush()
        printed = out.buffer.getvalue().decode('utf-8')
        line = [x for x in printed.splitlines() if x.strip().startswith('all ')][0]
        cells = line.split()
        printed_ndcg = float(cells[cells.index('nDCG@10') + 1])
        printed_j10 = float(cells[cells.index('J@10') + 1])
        sql_ndcg, sql_j10 = rows('SELECT AVG(ndcg10), AVG(j10) FROM search.ndcg10 WHERE run_id = :r '
                                 'AND judgment_set = :j', r=rid, j=judge)[0]
        self.assertEqual(f'{sql_ndcg:.3f}', f'{printed_ndcg:.3f}')
        self.assertEqual(f'{float(sql_j10):.3f}', f'{printed_j10:.3f}')
        print(f'\n  ndcg10: run {rid}, {judge}: nDCG@10 {sql_ndcg:.4f} (evaluate.py {printed_ndcg:.3f}), '
              f'J@10 {float(sql_j10):.4f} (evaluate.py {printed_j10:.3f}), {len(view)} queries', file=sys.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
