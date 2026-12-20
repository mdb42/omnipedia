"""The warehouse load's APPLY half: a snapshot of the parsed source, staged and reconciled into the Azure SQL
warehouse (content.*, bib.*, review.ledger and the imported search.* tables; docs/design/warehouse-schema.md).

A load has two halves.

* PARSE needs the git history (page revisions come from `git log --follow`), so it runs where the
  repository is: tools/db/load.py parses a commit and writes a SNAPSHOT, a gzipped file holding every row
  the load stages, keyed by the commit. The deploy job writes SNAPSHOT_PATH (gitignored, like the render
  cache) before it removes tools/ and .git, so the snapshot ships with the app.
* APPLY needs only the database, so it lives here, under app/, which is deployed. `run` records the attempt
  in meta.[load], stages the rows into stage.* and reconciles in one transaction, exactly as the loader
  always has: idempotent, pages retired and never deleted, more than 5% retired refused, only tables classed
  derived or imported touched. Any failure rolls back and is recorded as a failed load.

tools/db/load.py runs both halves in one command (the snapshot passing through memory), so the local
workflow is unchanged.

At App Service startup, `start_from_settings` starts one background thread per process that applies the
shipped snapshot once per commit (`autoload`): it does nothing when the commit already has a succeeded load,
when the database's schema is behind the snapshot's (migrations stay a reviewed manual step), or when the
commit has already failed MAX_ATTEMPTS times; it takes a database-wide application lock (sp_getapplock) so
that one worker of one instance applies while the others give up at once. Once migration 0010 is applied, the
database keeps a commit-depth watermark (`check_watermark`): a load of a commit older than the latest successful load's
is refused under that lock ('older than loaded'), whichever worker finishes first; going back is tools/db/load.py
--allow-rollback. Every outcome is one log line, and nothing it does can stop the site from serving.

Standard library only at import (sqlalchemy is imported where it is used): tools/db/load.py loads this file
by path, without importing the `app` package.
"""
import datetime as dt
import gzip
import json
import logging
import os
import re
import threading
import time
from contextlib import contextmanager
from pathlib import Path

log = logging.getLogger(__name__)

SNAPSHOT_PATH = Path(__file__).parent / 'content' / '.warehouse-snapshot.json.gz'
FORMAT = 1
SETTING = 'APPSETTING_SQL_CONNECTION_STRING'
# '1' or '0' forces the startup load on or off; unset, it runs only on App Service (WEBSITE_SITE_NAME is set
# there), so a local run of the site with .env never writes to the warehouse.
ENABLE = 'WAREHOUSE_AUTOLOAD'
LOCK_RESOURCE = 'omnipedia-warehouse-load'
# A second lock, owned by each writing transaction (see `write_lock`): the session lock above says who is
# loading; this one makes the writes themselves exclusive even if that session is lost mid-load.
WRITE_LOCK_RESOURCE = 'omnipedia-warehouse-load-write'
WRITE_LOCK_WAIT_MS = 60_000
# Startup: seconds to wait before trying again when the database cannot be reached (it may be resuming, or
# the network may not be up yet). After the last wait the load is left to the next restart or to load.py.
RETRY_DELAYS = (30, 120, 300, 900)
AUTO_LOCK_WAIT_MS = 2000        # startup: another worker holds the lock, so it is loading; give up quickly
LOCAL_LOCK_WAIT_MS = 600_000    # tools/db/load.py: wait up to ten minutes for a load in progress
MAX_ATTEMPTS = 3                # startup: stop retrying a commit after this many failed or abandoned loads
CONNECT_TIMEOUT = 15            # seconds to log in
STATEMENT_TIMEOUT = 1800        # seconds per statement (staging the passages on Basic tier takes minutes)

RETIRE_LIMIT = 0.05
# The tables the load reconciles; each must be classed derived or imported in meta.table_class.
TABLES = [('content', t) for t in ('page', 'page_alias', 'page_revision', 'section', 'tag', 'page_tag', 'link',
                                   'passage')]
TABLES += [('bib', t) for t in ('work', 'work_author', 'work_url', 'work_alias', 'citation', 'citation_locator',
                               'note_source')]
TABLES += [('review', 'ledger')]
# search.run, run_query and run_result (0006) are authoritative and deliberately absent: the loader never
# writes them (tools/db/record_run.py does).
TABLES += [('search', t) for t in ('query', 'query_version', 'judgment_set', 'judgment')]
TABLES += [('stage', t) for t in ('page', 'page_tag', 'section', 'link', 'page_revision', 'page_alias', 'passage',
                                 'work', 'work_author', 'work_url', 'work_alias', 'citation', 'citation_locator',
                                 'note_source', 'ledger', 'query', 'judgment_set', 'judgment')]
STAGE_TABLES = ['stage.' + t for s, t in TABLES if s == 'stage']


# The schema this loader writes, whatever the commit it loads: APPLY names the columns of migration 0009 (the review
# hashes), so a database below it is 'schema behind' even for a snapshot of an older commit. A snapshot records the
# higher of this and its commit's latest migration (tools/db/load.py, build_snapshot), so older loaders wait too.
MIN_SCHEMA = 9
# The commit-depth watermark (migration 0010, `check_watermark`) switches on when the database has this migration:
# below it a load behaves exactly as before 0010 (MIN_SCHEMA stays 9, so this code deploys before 0010 is applied).
WATERMARK_SCHEMA = 10
# Migrations a snapshot never waits for (tools/db/load.py, schema_version): this loader works with or without them.
OPTIONAL_SCHEMA = frozenset({WATERMARK_SCHEMA})
DEPTH_PATH = Path(__file__).parent / 'content' / '.commit-depth'   # the deployed commit's depth (the deploy job)


class LoadError(Exception):
    pass


class SuppressionUnknown(LoadError):
    """Raised by a suppression callable while the authoritative record is not known (the blob record unread): the
    load waits rather than risk loading a redacted text."""


_STAGE_COLUMNS = {
    'stage.page': ['page_uid', 'section', 'slug', 'type', 'title', 'summary', 'topic_slug', 'course',
                   'sort_order', 'note_date', 'authors_text', 'source_url', 'word_count', 'content_sha256',
                   'head_commit_sha', 'review_sha256'],
    'stage.page_tag': ['page_uid', 'tag_name'],
    'stage.section': ['page_uid', 'ordinal', 'heading', 'level', 'word_count'],
    'stage.link': ['page_uid', 'ordinal', 'section_ordinal', 'raw_target', 'anchor_text'],
    'stage.page_revision': ['page_uid', 'git_commit_sha', 'git_blob_sha', 'source_path', 'authored_at',
                            'committed_at', 'author_name', 'commit_message', 'written_by', 'reviewed_by',
                            'content_sha256', 'review_sha256'],
    'stage.page_alias': ['page_uid', 'old_route'],
    'stage.passage': ['page_uid', 'ordinal', 'section_ordinal', 'text', 'word_count', 'text_sha256',
                      'chunker_version', 'source_start_offset', 'source_end_offset'],
    'stage.work': ['work_key', 'title', 'year', 'container', 'container_type', 'volume', 'issue', 'page_range',
                   'edition', 'doi', 'arxiv', 'et_al', 'verification'],
    'stage.work_author': ['work_key', 'ordinal', 'author'],
    'stage.work_url': ['work_key', 'ordinal', 'url', 'url_sha256', 'norm_url_sha256'],
    'stage.work_alias': ['old_key', 'work_key'],
    'stage.citation': ['page_uid', 'ordinal', 'work_key', 'entry_text', 'read_status', 'is_note', 'parse_error',
                       'subsection', 'body_line'],
    'stage.citation_locator': ['page_uid', 'citation_ordinal', 'ordinal', 'locator'],
    'stage.note_source': ['page_uid', 'norm_url_sha256', 'arxiv', 'doi'],
    'stage.ledger': ['source_line', 'row_text', 'review_date', 'page_slug', 'pass_name', 'reviewer', 'checks',
                     'verdict', 'notes', 'recorded_content_sha256', 'recorded_review_sha256'],
    'stage.query': ['query_id', 'set_name', 'split', 'section', 'stratum', 'source', 'target_slug', 'query_text',
                    'need', 'definition_sha256'],
    'stage.judgment_set': ['name', 'judge', 'protocol', 'created', 'notes_path'],
    'stage.judgment': ['judgment_set_name', 'query_id', 'page_slug', 'grade', 'reason'],
}
# Columns added after a snapshot layout was in use, by table: a snapshot without them (written by an older loader)
# is read with None in their place, as the rows of a database migrated before they existed would hold.
_ADDED_COLUMNS = {'stage.page': ['review_sha256'], 'stage.page_revision': ['review_sha256'],
                  'stage.ledger': ['recorded_review_sha256']}   # 0009
_STAGE_SOURCE = {'stage.page': 'pages', 'stage.page_tag': 'tags', 'stage.section': 'sections',
                 'stage.link': 'links', 'stage.page_revision': 'revisions', 'stage.page_alias': 'aliases',
                 'stage.passage': 'passages', 'stage.work': 'works', 'stage.work_author': 'work_authors',
                 'stage.work_url': 'work_urls', 'stage.work_alias': 'work_aliases', 'stage.citation': 'citations',
                 'stage.citation_locator': 'citation_locators', 'stage.note_source': 'note_sources',
                 'stage.ledger': 'ledger', 'stage.query': 'queries', 'stage.judgment_set': 'judgment_sets',
                 'stage.judgment': 'judgments'}

# Text comparisons in the change checks below use a binary collation. The database's default collation is
# case-insensitive, so under it 'PageRank' = 'pagerank', and a heading whose only change is its case would
# never be updated. Slug lookups use it too, because the site's own lookup (a Python dict) is exact.
BIN = 'COLLATE Latin1_General_100_BIN2'

# The reconciling statements, in order, run in one transaction with :lid = this load's id. Each UPDATE has
# a WHERE EXISTS (SELECT <current> EXCEPT SELECT <new>) test: EXCEPT treats two NULLs as equal, which
# `a <> b` does not, so this is the compact NULL-safe way to write "some column differs". Rows that match
# are not touched, which is what makes a second load of the same commit change nothing.
APPLY = [
    ('update changed pages (and reactivate restored ones)', f"""
UPDATE p
SET    section = s.section, slug = s.slug, type = s.type, title = s.title, summary = s.summary,
       course = s.course, sort_order = s.sort_order, note_date = s.note_date,
       authors_text = s.authors_text, source_url = s.source_url, word_count = s.word_count,
       content_sha256 = s.content_sha256, review_sha256 = s.review_sha256, publication_status = 'active',
       last_load_id = :lid
FROM   content.page AS p
JOIN   stage.page AS s ON s.load_id = :lid AND s.page_uid = p.page_uid
WHERE  EXISTS (SELECT p.section, p.slug {BIN}, p.type, p.title {BIN}, p.summary {BIN}, p.course,
                      p.sort_order, p.note_date, p.authors_text {BIN}, p.source_url {BIN}, p.word_count,
                      p.content_sha256, p.review_sha256, p.publication_status
               EXCEPT
               SELECT s.section, s.slug {BIN}, s.type, s.title {BIN}, s.summary {BIN}, s.course,
                      s.sort_order, s.note_date, s.authors_text {BIN}, s.source_url {BIN}, s.word_count,
                      s.content_sha256, s.review_sha256, 'active')"""),
    ('insert new pages', """
INSERT INTO content.page (page_uid, section, slug, type, title, summary, course, sort_order, note_date,
                          authors_text, source_url, word_count, content_sha256, review_sha256, first_load_id,
                          last_load_id)
SELECT s.page_uid, s.section, s.slug, s.type, s.title, s.summary, s.course, s.sort_order, s.note_date,
       s.authors_text, s.source_url, s.word_count, s.content_sha256, s.review_sha256, :lid, :lid
FROM   stage.page AS s
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.page AS p WHERE p.page_uid = s.page_uid)"""),
    ('retire pages missing from the source', """
UPDATE p
SET    publication_status = 'retired', last_load_id = :lid
FROM   content.page AS p
WHERE  p.publication_status = 'active'
  AND  NOT EXISTS (SELECT 1 FROM stage.page AS s WHERE s.load_id = :lid AND s.page_uid = p.page_uid)"""),
    ('insert new revisions', """
INSERT INTO content.page_revision (page_id, git_commit_sha, git_blob_sha, source_path, authored_at,
                                   committed_at, author_name, commit_message, written_by, reviewed_by,
                                   content_sha256, review_sha256)
SELECT p.page_id, r.git_commit_sha, r.git_blob_sha, r.source_path, r.authored_at, r.committed_at,
       r.author_name, r.commit_message, r.written_by, r.reviewed_by, r.content_sha256, r.review_sha256
FROM   stage.page_revision AS r
JOIN   content.page AS p ON p.page_uid = r.page_uid
WHERE  r.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.page_revision AS x
                   WHERE x.page_id = p.page_id AND x.git_commit_sha = r.git_commit_sha)"""),
    # Revisions are otherwise never updated; their review hash (0009) is derived from their text, so the first load
    # after 0009 fills it for every revision loaded before, and a later change to the hash's rule updates it.
    ('set revision review hashes', """
UPDATE x
SET    review_sha256 = r.review_sha256
FROM   content.page_revision AS x
JOIN   content.page AS p ON p.page_id = x.page_id
JOIN   stage.page_revision AS r ON r.load_id = :lid AND r.page_uid = p.page_uid
                               AND r.git_commit_sha = x.git_commit_sha
WHERE  EXISTS (SELECT x.review_sha256 EXCEPT SELECT r.review_sha256)"""),
    # A topic resolves only to an active page, as the site's breadcrumb does. Both columns are set after
    # the inserts above, because the topic page or the revision may be new in this load.
    ('set topic pages and current revisions', f"""
UPDATE p
SET    topic_page_id = t.page_id, current_revision_id = r.revision_id, last_load_id = :lid
FROM   content.page AS p
JOIN   stage.page AS s ON s.load_id = :lid AND s.page_uid = p.page_uid
LEFT JOIN content.page AS t ON t.slug = s.topic_slug {BIN} AND t.publication_status = 'active'
LEFT JOIN content.page_revision AS r ON r.page_id = p.page_id AND r.git_commit_sha = s.head_commit_sha
WHERE  EXISTS (SELECT p.topic_page_id, p.current_revision_id EXCEPT SELECT t.page_id, r.revision_id)"""),
    ('insert new tags', """
INSERT INTO content.tag (name)
SELECT DISTINCT st.tag_name
FROM   stage.page_tag AS st
WHERE  st.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.tag AS t WHERE t.name = st.tag_name)"""),
    ('insert new page tags', """
INSERT INTO content.page_tag (page_id, tag_id)
SELECT p.page_id, t.tag_id
FROM   stage.page_tag AS st
JOIN   content.page AS p ON p.page_uid = st.page_uid
JOIN   content.tag AS t ON t.name = st.tag_name
WHERE  st.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.page_tag AS x WHERE x.page_id = p.page_id AND x.tag_id = t.tag_id)"""),
    ('delete removed page tags', """
DELETE pt
FROM   content.page_tag AS pt
JOIN   content.page AS p ON p.page_id = pt.page_id
JOIN   stage.page AS s ON s.load_id = :lid AND s.page_uid = p.page_uid
WHERE  NOT EXISTS (SELECT 1 FROM stage.page_tag AS st
                   JOIN content.tag AS t ON t.name = st.tag_name
                   WHERE st.load_id = :lid AND st.page_uid = p.page_uid AND t.tag_id = pt.tag_id)"""),
    ('delete unused tags', """
DELETE t FROM content.tag AS t
WHERE  NOT EXISTS (SELECT 1 FROM content.page_tag AS pt WHERE pt.tag_id = t.tag_id)"""),
    ('update changed sections', f"""
UPDATE c
SET    heading = s.heading, level = s.level, word_count = s.word_count
FROM   content.section AS c
JOIN   content.page AS p ON p.page_id = c.page_id
JOIN   stage.section AS s ON s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = c.ordinal
WHERE  EXISTS (SELECT c.heading {BIN}, c.level, c.word_count
               EXCEPT
               SELECT s.heading {BIN}, s.level, s.word_count)"""),
    ('insert new sections', """
INSERT INTO content.section (page_id, ordinal, heading, level, word_count)
SELECT p.page_id, s.ordinal, s.heading, s.level, s.word_count
FROM   stage.section AS s
JOIN   content.page AS p ON p.page_uid = s.page_uid
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.section AS c WHERE c.page_id = p.page_id AND c.ordinal = s.ordinal)"""),
    ('update changed links', f"""
UPDATE l
SET    from_section_id = c.section_id, raw_target = s.raw_target, anchor_text = s.anchor_text
FROM   content.link AS l
JOIN   content.page AS p ON p.page_id = l.from_page_id
JOIN   stage.link AS s ON s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = l.ordinal
JOIN   content.section AS c ON c.page_id = p.page_id AND c.ordinal = s.section_ordinal
WHERE  EXISTS (SELECT l.from_section_id, l.raw_target {BIN}, l.anchor_text {BIN}
               EXCEPT
               SELECT c.section_id, s.raw_target {BIN}, s.anchor_text {BIN})"""),
    ('insert new links', """
INSERT INTO content.link (from_page_id, from_section_id, ordinal, raw_target, anchor_text)
SELECT p.page_id, c.section_id, s.ordinal, s.raw_target, s.anchor_text
FROM   stage.link AS s
JOIN   content.page AS p ON p.page_uid = s.page_uid
JOIN   content.section AS c ON c.page_id = p.page_id AND c.ordinal = s.section_ordinal
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.link AS l WHERE l.from_page_id = p.page_id AND l.ordinal = s.ordinal)"""),
    # Passages (0003) are reconciled like links, by (page, ordinal). The change test compares the text's hash
    # rather than the text: equal hashes mean equal text, and the hash is 32 bytes instead of a long string.
    ('update changed passages', """
UPDATE ps
SET    section_id = c.section_id, text = s.text, word_count = s.word_count, text_sha256 = s.text_sha256,
       chunker_version = s.chunker_version, source_start_offset = s.source_start_offset,
       source_end_offset = s.source_end_offset
FROM   content.passage AS ps
JOIN   content.page AS p ON p.page_id = ps.page_id
JOIN   stage.passage AS s ON s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = ps.ordinal
JOIN   content.section AS c ON c.page_id = p.page_id AND c.ordinal = s.section_ordinal
WHERE  EXISTS (SELECT ps.section_id, ps.word_count, ps.text_sha256, ps.chunker_version,
                      ps.source_start_offset, ps.source_end_offset
               EXCEPT
               SELECT c.section_id, s.word_count, s.text_sha256, s.chunker_version,
                      s.source_start_offset, s.source_end_offset)"""),
    ('insert new passages', """
INSERT INTO content.passage (page_id, section_id, ordinal, text, word_count, text_sha256, chunker_version,
                             source_start_offset, source_end_offset)
SELECT p.page_id, c.section_id, s.ordinal, s.text, s.word_count, s.text_sha256, s.chunker_version,
       s.source_start_offset, s.source_end_offset
FROM   stage.passage AS s
JOIN   content.page AS p ON p.page_uid = s.page_uid
JOIN   content.section AS c ON c.page_id = p.page_id AND c.ordinal = s.section_ordinal
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.passage AS x WHERE x.page_id = p.page_id AND x.ordinal = s.ordinal)"""),
    ('delete removed passages', """
DELETE ps
FROM   content.passage AS ps
JOIN   content.page AS p ON p.page_id = ps.page_id
JOIN   stage.page AS sp ON sp.load_id = :lid AND sp.page_uid = p.page_uid
WHERE  NOT EXISTS (SELECT 1 FROM stage.passage AS s
                   WHERE s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = ps.ordinal)"""),
    # Links and passages before sections: their rows reference a section, so it can go only after them.
    ('delete removed links', """
DELETE l
FROM   content.link AS l
JOIN   content.page AS p ON p.page_id = l.from_page_id
JOIN   stage.page AS sp ON sp.load_id = :lid AND sp.page_uid = p.page_uid
WHERE  NOT EXISTS (SELECT 1 FROM stage.link AS s
                   WHERE s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = l.ordinal)"""),
    ('delete removed sections', """
DELETE c
FROM   content.section AS c
JOIN   content.page AS p ON p.page_id = c.page_id
JOIN   stage.page AS sp ON sp.load_id = :lid AND sp.page_uid = p.page_uid
WHERE  NOT EXISTS (SELECT 1 FROM stage.section AS s
                   WHERE s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = c.ordinal)"""),
    # Every link, on every load: a link to an unwritten page starts resolving when the page appears, and a
    # link to a retired page stops (the site then shows it as plain text). The site strips the target.
    ('resolve link targets', f"""
UPDATE l
SET    to_page_id = t.page_id
FROM   content.link AS l
LEFT JOIN content.page AS t ON t.slug = LTRIM(RTRIM(l.raw_target)) {BIN} AND t.publication_status = 'active'
WHERE  EXISTS (SELECT l.to_page_id EXCEPT SELECT t.page_id)"""),
    ('delete aliases no longer derived', """
DELETE a
FROM   content.page_alias AS a
WHERE  NOT EXISTS (SELECT 1 FROM stage.page_alias AS s
                   JOIN content.page AS p ON p.page_uid = s.page_uid
                   WHERE s.load_id = :lid AND s.old_route = a.old_route AND p.page_id = a.page_id)"""),
    ('insert new aliases', """
INSERT INTO content.page_alias (page_id, old_route)
SELECT p.page_id, s.old_route
FROM   stage.page_alias AS s
JOIN   content.page AS p ON p.page_uid = s.page_uid
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM content.page_alias AS a WHERE a.old_route = s.old_route)"""),
    # The bibliography (0004). Works are matched by their public id, work_key, and retired rather than deleted
    # when no page cites them any more, so the id keeps its row. Their authors, URLs, citations and locators
    # are reconciled by (parent, ordinal), like sections and links.
    ('update changed works (and reactivate cited ones)', f"""
UPDATE w
SET    title = s.title, year = s.year, container = s.container, container_type = s.container_type,
       volume = s.volume, issue = s.issue, page_range = s.page_range, edition = s.edition, doi = s.doi,
       arxiv = s.arxiv, et_al = s.et_al, verification = s.verification, publication_status = 'active',
       last_load_id = :lid
FROM   bib.work AS w
JOIN   stage.work AS s ON s.load_id = :lid AND s.work_key = w.work_key
WHERE  EXISTS (SELECT w.title {BIN}, w.year, w.container {BIN}, w.container_type, w.volume {BIN},
                      w.issue {BIN}, w.page_range {BIN}, w.edition {BIN}, w.doi {BIN}, w.arxiv, w.et_al,
                      w.verification, w.publication_status
               EXCEPT
               SELECT s.title {BIN}, s.year, s.container {BIN}, s.container_type, s.volume {BIN},
                      s.issue {BIN}, s.page_range {BIN}, s.edition {BIN}, s.doi {BIN}, s.arxiv, s.et_al,
                      s.verification, 'active')"""),
    ('insert new works', """
INSERT INTO bib.work (work_key, title, year, container, container_type, volume, issue, page_range, edition,
                      doi, arxiv, et_al, verification, first_load_id, last_load_id)
SELECT s.work_key, s.title, s.year, s.container, s.container_type, s.volume, s.issue, s.page_range,
       s.edition, s.doi, s.arxiv, s.et_al, s.verification, :lid, :lid
FROM   stage.work AS s
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM bib.work AS w WHERE w.work_key = s.work_key)"""),
    ('retire works no longer cited', """
UPDATE w
SET    publication_status = 'retired', last_load_id = :lid
FROM   bib.work AS w
WHERE  w.publication_status = 'active'
  AND  NOT EXISTS (SELECT 1 FROM stage.work AS s WHERE s.load_id = :lid AND s.work_key = w.work_key)"""),
    ('update changed work authors', f"""
UPDATE a
SET    author = s.author
FROM   bib.work_author AS a
JOIN   bib.work AS w ON w.work_id = a.work_id
JOIN   stage.work_author AS s ON s.load_id = :lid AND s.work_key = w.work_key AND s.ordinal = a.ordinal
WHERE  a.author <> s.author {BIN}"""),
    ('insert new work authors', """
INSERT INTO bib.work_author (work_id, ordinal, author)
SELECT w.work_id, s.ordinal, s.author
FROM   stage.work_author AS s
JOIN   bib.work AS w ON w.work_key = s.work_key
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM bib.work_author AS a WHERE a.work_id = w.work_id AND a.ordinal = s.ordinal)"""),
    ('delete removed work authors', """
DELETE a
FROM   bib.work_author AS a
JOIN   bib.work AS w ON w.work_id = a.work_id
JOIN   stage.work AS sw ON sw.load_id = :lid AND sw.work_key = w.work_key
WHERE  NOT EXISTS (SELECT 1 FROM stage.work_author AS s
                   WHERE s.load_id = :lid AND s.work_key = w.work_key AND s.ordinal = a.ordinal)"""),
    ('update changed work URLs', f"""
UPDATE u
SET    url = s.url, url_sha256 = s.url_sha256, norm_url_sha256 = s.norm_url_sha256
FROM   bib.work_url AS u
JOIN   bib.work AS w ON w.work_id = u.work_id
JOIN   stage.work_url AS s ON s.load_id = :lid AND s.work_key = w.work_key AND s.ordinal = u.ordinal
WHERE  EXISTS (SELECT u.url_sha256, u.norm_url_sha256 EXCEPT SELECT s.url_sha256, s.norm_url_sha256)"""),
    ('insert new work URLs', """
INSERT INTO bib.work_url (work_id, ordinal, url, url_sha256, norm_url_sha256)
SELECT w.work_id, s.ordinal, s.url, s.url_sha256, s.norm_url_sha256
FROM   stage.work_url AS s
JOIN   bib.work AS w ON w.work_key = s.work_key
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM bib.work_url AS u WHERE u.work_id = w.work_id AND u.ordinal = s.ordinal)"""),
    ('delete removed work URLs', """
DELETE u
FROM   bib.work_url AS u
JOIN   bib.work AS w ON w.work_id = u.work_id
JOIN   stage.work AS sw ON sw.load_id = :lid AND sw.work_key = w.work_key
WHERE  NOT EXISTS (SELECT 1 FROM stage.work_url AS s
                   WHERE s.load_id = :lid AND s.work_key = w.work_key AND s.ordinal = u.ordinal)"""),
    ('delete work aliases no longer derived', """
DELETE a
FROM   bib.work_alias AS a
WHERE  NOT EXISTS (SELECT 1 FROM stage.work_alias AS s
                   JOIN bib.work AS w ON w.work_key = s.work_key
                   WHERE s.load_id = :lid AND s.old_key = a.old_key AND w.work_id = a.work_id)"""),
    ('insert new work aliases', """
INSERT INTO bib.work_alias (old_key, work_id)
SELECT s.old_key, w.work_id
FROM   stage.work_alias AS s
JOIN   bib.work AS w ON w.work_key = s.work_key
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM bib.work_alias AS a WHERE a.old_key = s.old_key)"""),
    # The work is looked up by key with a LEFT JOIN: a note (and an entry the parser failed on) has none.
    ('update changed citations', f"""
UPDATE c
SET    work_id = w.work_id, entry_text = s.entry_text, read_status = s.read_status, is_note = s.is_note,
       parse_error = s.parse_error, subsection = s.subsection, body_line = s.body_line
FROM   bib.citation AS c
JOIN   content.page AS p ON p.page_id = c.page_id
JOIN   stage.citation AS s ON s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = c.ordinal
LEFT JOIN bib.work AS w ON w.work_key = s.work_key
WHERE  EXISTS (SELECT c.work_id, c.entry_text {BIN}, c.read_status, c.is_note, c.parse_error {BIN},
                      c.subsection {BIN}, c.body_line
               EXCEPT
               SELECT w.work_id, s.entry_text {BIN}, s.read_status, s.is_note, s.parse_error {BIN},
                      s.subsection {BIN}, s.body_line)"""),
    ('insert new citations', """
INSERT INTO bib.citation (page_id, ordinal, work_id, entry_text, read_status, is_note, parse_error,
                          subsection, body_line)
SELECT p.page_id, s.ordinal, w.work_id, s.entry_text, s.read_status, s.is_note, s.parse_error,
       s.subsection, s.body_line
FROM   stage.citation AS s
JOIN   content.page AS p ON p.page_uid = s.page_uid
LEFT JOIN bib.work AS w ON w.work_key = s.work_key
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM bib.citation AS c WHERE c.page_id = p.page_id AND c.ordinal = s.ordinal)"""),
    ('update changed citation locators', f"""
UPDATE l
SET    locator = s.locator
FROM   bib.citation_locator AS l
JOIN   bib.citation AS c ON c.citation_id = l.citation_id
JOIN   content.page AS p ON p.page_id = c.page_id
JOIN   stage.citation_locator AS s ON s.load_id = :lid AND s.page_uid = p.page_uid
                                  AND s.citation_ordinal = c.ordinal AND s.ordinal = l.ordinal
WHERE  l.locator <> s.locator {BIN}"""),
    ('insert new citation locators', """
INSERT INTO bib.citation_locator (citation_id, ordinal, locator)
SELECT c.citation_id, s.ordinal, s.locator
FROM   stage.citation_locator AS s
JOIN   content.page AS p ON p.page_uid = s.page_uid
JOIN   bib.citation AS c ON c.page_id = p.page_id AND c.ordinal = s.citation_ordinal
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM bib.citation_locator AS l
                   WHERE l.citation_id = c.citation_id AND l.ordinal = s.ordinal)"""),
    # Locators before citations: a locator row references its citation.
    ('delete removed citation locators', """
DELETE l
FROM   bib.citation_locator AS l
JOIN   bib.citation AS c ON c.citation_id = l.citation_id
JOIN   content.page AS p ON p.page_id = c.page_id
JOIN   stage.page AS sp ON sp.load_id = :lid AND sp.page_uid = p.page_uid
WHERE  NOT EXISTS (SELECT 1 FROM stage.citation_locator AS s
                   WHERE s.load_id = :lid AND s.page_uid = p.page_uid
                     AND s.citation_ordinal = c.ordinal AND s.ordinal = l.ordinal)"""),
    ('delete removed citations', """
DELETE c
FROM   bib.citation AS c
JOIN   content.page AS p ON p.page_id = c.page_id
JOIN   stage.page AS sp ON sp.load_id = :lid AND sp.page_uid = p.page_uid
WHERE  NOT EXISTS (SELECT 1 FROM stage.citation AS s
                   WHERE s.load_id = :lid AND s.page_uid = p.page_uid AND s.ordinal = c.ordinal)"""),
    ('update changed note sources', f"""
UPDATE n
SET    norm_url_sha256 = s.norm_url_sha256, arxiv = s.arxiv, doi = s.doi
FROM   bib.note_source AS n
JOIN   content.page AS p ON p.page_id = n.page_id
JOIN   stage.note_source AS s ON s.load_id = :lid AND s.page_uid = p.page_uid
WHERE  EXISTS (SELECT n.norm_url_sha256, n.arxiv {BIN}, n.doi {BIN}
               EXCEPT
               SELECT s.norm_url_sha256, s.arxiv {BIN}, s.doi {BIN})"""),
    ('insert new note sources', """
INSERT INTO bib.note_source (page_id, norm_url_sha256, arxiv, doi)
SELECT p.page_id, s.norm_url_sha256, s.arxiv, s.doi
FROM   stage.note_source AS s
JOIN   content.page AS p ON p.page_uid = s.page_uid
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM bib.note_source AS n WHERE n.page_id = p.page_id)"""),
    ('delete removed note sources', """
DELETE n
FROM   bib.note_source AS n
JOIN   content.page AS p ON p.page_id = n.page_id
JOIN   stage.page AS sp ON sp.load_id = :lid AND sp.page_uid = p.page_uid
WHERE  NOT EXISTS (SELECT 1 FROM stage.note_source AS s WHERE s.load_id = :lid AND s.page_uid = p.page_uid)"""),
    # The review ledger (0005), imported from docs/review-ledger.tsv and keyed by line number. Rows are
    # updated when their line changed and deleted when the file no longer has the line.
    ('update changed ledger rows', f"""
UPDATE l
SET    row_text = s.row_text, review_date = s.review_date, page_slug = s.page_slug, pass_name = s.pass_name,
       reviewer = s.reviewer, checks = s.checks, verdict = s.verdict, notes = s.notes,
       recorded_content_sha256 = s.recorded_content_sha256, recorded_review_sha256 = s.recorded_review_sha256
FROM   review.ledger AS l
JOIN   stage.ledger AS s ON s.load_id = :lid AND s.source_line = l.source_line
WHERE  EXISTS (SELECT l.row_text {BIN}, l.review_date, l.page_slug {BIN}, l.pass_name {BIN}, l.reviewer {BIN},
                      l.checks {BIN}, l.verdict, l.notes {BIN}, l.recorded_content_sha256, l.recorded_review_sha256
               EXCEPT
               SELECT s.row_text {BIN}, s.review_date, s.page_slug {BIN}, s.pass_name {BIN}, s.reviewer {BIN},
                      s.checks {BIN}, s.verdict, s.notes {BIN}, s.recorded_content_sha256, s.recorded_review_sha256)"""),
    ('insert new ledger rows', """
INSERT INTO review.ledger (source_line, row_text, review_date, page_slug, pass_name, reviewer, checks, verdict,
                           notes, recorded_content_sha256, recorded_review_sha256)
SELECT s.source_line, s.row_text, s.review_date, s.page_slug, s.pass_name, s.reviewer, s.checks, s.verdict,
       s.notes, s.recorded_content_sha256, s.recorded_review_sha256
FROM   stage.ledger AS s
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM review.ledger AS l WHERE l.source_line = s.source_line)"""),
    ('delete ledger rows no longer in the file', """
DELETE l
FROM   review.ledger AS l
WHERE  NOT EXISTS (SELECT 1 FROM stage.ledger AS s WHERE s.load_id = :lid AND s.source_line = l.source_line)"""),
    # Which page and which revision each row reviewed, settled again on every load (like link targets), and
    # written only where the answer changed. The page: the one with the slug as written, else the page a
    # former route of that name now leads to (a renamed page). The revision, in order of preference:
    #   'content hash'  the row records a hash: the page's latest revision with exactly that content, compared by
    #                   the review hash (0009) when the row and the revision both have one, so a later revision
    #                   that changed only tree keys (topic, parent, course, order) still counts as the text reviewed;
    #   'inferred'      no hash: the page's last revision committed on or before the review date, taking the
    #                   commit's date in its own time zone (CAST of a datetimeoffset to date keeps its local
    #                   date), as the reviewer's date was written in theirs;
    #   NULL            neither exists. Nothing is guessed: a recorded hash with no matching revision (the
    #                   text was reviewed before it was committed, then changed) gets no revision, though the
    #                   hash itself is kept as what was reviewed.
    # reviewed_review_sha256 (0009) is the review hash of what was reviewed: the recorded one, else the revision's.
    # OUTER APPLY runs the TOP 1 subquery once per ledger row; it is the T-SQL way to join each row to
    # "the latest matching row" elsewhere, and keeps the ledger row when there is no match (like a LEFT JOIN).
    ('resolve reviewed pages and revisions', f"""
UPDATE l
SET    page_id = pg.page_id,
       reviewed_revision_id = rv.revision_id,
       reviewed_content_sha256 = COALESCE(l.recorded_content_sha256, rv.content_sha256),
       reviewed_review_sha256 = COALESCE(l.recorded_review_sha256, rv.review_sha256),
       revision_match = rv.how
FROM   review.ledger AS l
OUTER APPLY (SELECT TOP 1 p.page_id
             FROM   content.page AS p
             WHERE  p.slug = l.page_slug {BIN}
                OR  p.page_id IN (SELECT a.page_id FROM content.page_alias AS a
                                  WHERE a.old_route IN ('/wiki/' + l.page_slug, '/library/' + l.page_slug))
             ORDER BY CASE WHEN p.slug = l.page_slug {BIN} THEN 0 ELSE 1 END) AS pg
OUTER APPLY (SELECT TOP 1 r.revision_id, r.content_sha256, r.review_sha256,
                    CASE WHEN l.recorded_content_sha256 IS NULL THEN 'inferred' ELSE 'content hash' END AS how
             FROM   content.page_revision AS r
             WHERE  r.page_id = pg.page_id
               AND  (   (l.recorded_content_sha256 IS NULL AND CAST(r.committed_at AS date) <= l.review_date)
                     OR (l.recorded_review_sha256 IS NOT NULL AND r.review_sha256 = l.recorded_review_sha256)
                     OR ((l.recorded_review_sha256 IS NULL OR r.review_sha256 IS NULL)
                         AND r.content_sha256 = l.recorded_content_sha256))
             ORDER BY r.committed_at DESC, r.git_commit_sha DESC) AS rv
WHERE  EXISTS (SELECT l.page_id, l.reviewed_revision_id, l.reviewed_content_sha256, l.reviewed_review_sha256,
                      l.revision_match
               EXCEPT
               SELECT pg.page_id, rv.revision_id, COALESCE(l.recorded_content_sha256, rv.content_sha256),
                      COALESCE(l.recorded_review_sha256, rv.review_sha256), rv.how)"""),
    # Search evaluation (0006), imported from tools/search. Queries are keyed by their id and retired, never
    # deleted, when they leave their file: search.run_query (authoritative) references them. A query row is
    # inserted before its first version (the version's foreign key needs it), and its current version is set
    # after (the query's foreign key needs the version).
    ('insert new queries', """
INSERT INTO search.query (query_id, set_name, split, section, stratum, source, target_slug, first_load_id,
                          last_load_id)
SELECT s.query_id, s.set_name, s.split, s.section, s.stratum, s.source, s.target_slug, :lid, :lid
FROM   stage.query AS s
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM search.query AS q WHERE q.query_id = s.query_id)"""),
    # A wording is new when no version of the query has its hash. Its number is one more than the query's
    # highest; ISNULL gives 0 for a query with no versions yet. Versions are never updated or deleted.
    ('insert new query versions', """
INSERT INTO search.query_version (query_id, version, query_text, need, definition_sha256, first_load_id)
SELECT s.query_id,
       ISNULL((SELECT MAX(v.version) FROM search.query_version AS v WHERE v.query_id = s.query_id), 0) + 1,
       s.query_text, s.need, s.definition_sha256, :lid
FROM   stage.query AS s
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM search.query_version AS v
                   WHERE v.query_id = s.query_id AND v.definition_sha256 = s.definition_sha256)"""),
    ('update changed queries (and point them at their current wording)', f"""
UPDATE q
SET    set_name = s.set_name, split = s.split, section = s.section, stratum = s.stratum, source = s.source,
       target_slug = s.target_slug, current_version_id = v.query_version_id, status = 'active', last_load_id = :lid
FROM   search.query AS q
JOIN   stage.query AS s ON s.load_id = :lid AND s.query_id = q.query_id
JOIN   search.query_version AS v ON v.query_id = s.query_id AND v.definition_sha256 = s.definition_sha256
WHERE  EXISTS (SELECT q.set_name, q.split, q.section, q.stratum {BIN}, q.source {BIN}, q.target_slug {BIN},
                      q.current_version_id, q.status
               EXCEPT
               SELECT s.set_name, s.split, s.section, s.stratum {BIN}, s.source {BIN}, s.target_slug {BIN},
                      v.query_version_id, 'active')"""),
    ('retire queries missing from the files', """
UPDATE q
SET    status = 'retired', last_load_id = :lid
FROM   search.query AS q
WHERE  q.status = 'active'
  AND  NOT EXISTS (SELECT 1 FROM stage.query AS s WHERE s.load_id = :lid AND s.query_id = q.query_id)"""),
    # A known item's target page, found like a ledger row's page: by slug, else by a former route.
    ('resolve query targets', f"""
UPDATE q
SET    target_page_id = pg.page_id
FROM   search.query AS q
OUTER APPLY (SELECT TOP 1 p.page_id
             FROM   content.page AS p
             WHERE  p.slug = q.target_slug {BIN}
                OR  p.page_id IN (SELECT a.page_id FROM content.page_alias AS a
                                  WHERE a.old_route IN ('/wiki/' + q.target_slug, '/library/' + q.target_slug))
             ORDER BY CASE WHEN p.slug = q.target_slug {BIN} THEN 0 ELSE 1 END) AS pg
WHERE  EXISTS (SELECT q.target_page_id EXCEPT SELECT pg.page_id)"""),
    ('update changed judgment sets', f"""
UPDATE js
SET    judge = s.judge, protocol = s.protocol, created = s.created, notes_path = s.notes_path
FROM   search.judgment_set AS js
JOIN   stage.judgment_set AS s ON s.load_id = :lid AND s.name = js.name
WHERE  EXISTS (SELECT js.judge {BIN}, js.protocol {BIN}, js.created, js.notes_path {BIN}
               EXCEPT
               SELECT s.judge {BIN}, s.protocol {BIN}, s.created, s.notes_path {BIN})"""),
    ('insert new judgment sets', """
INSERT INTO search.judgment_set (name, judge, protocol, created, notes_path)
SELECT s.name, s.judge, s.protocol, s.created, s.notes_path
FROM   stage.judgment_set AS s
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM search.judgment_set AS js WHERE js.name = s.name)"""),
    # Judgments are keyed by (set, query, slug as written), the file's own key, so each set's rows are
    # reconciled against that set's lines only: one set's changes never touch another's judgments. A grade or
    # reason is updated in place; the version judged is never changed (see 0006).
    ('update changed judgments', f"""
UPDATE j
SET    grade = s.grade, reason = s.reason
FROM   search.judgment AS j
JOIN   search.judgment_set AS js ON js.judgment_set_id = j.judgment_set_id
JOIN   stage.judgment AS s ON s.load_id = :lid AND s.judgment_set_name = js.name AND s.query_id = j.query_id
                          AND s.page_slug = j.page_slug {BIN}
WHERE  EXISTS (SELECT j.grade, j.reason {BIN} EXCEPT SELECT s.grade, s.reason {BIN})"""),
    ('insert new judgments (against the current wording)', f"""
INSERT INTO search.judgment (judgment_set_id, query_id, query_version_id, page_slug, grade, reason)
SELECT js.judgment_set_id, s.query_id, q.current_version_id, s.page_slug, s.grade, s.reason
FROM   stage.judgment AS s
JOIN   search.judgment_set AS js ON js.name = s.judgment_set_name
JOIN   search.query AS q ON q.query_id = s.query_id
WHERE  s.load_id = :lid
  AND  NOT EXISTS (SELECT 1 FROM search.judgment AS j
                   WHERE j.judgment_set_id = js.judgment_set_id AND j.query_id = s.query_id
                     AND j.page_slug = s.page_slug {BIN})"""),
    ('delete judgments no longer in the file', f"""
DELETE j
FROM   search.judgment AS j
JOIN   search.judgment_set AS js ON js.judgment_set_id = j.judgment_set_id
WHERE  NOT EXISTS (SELECT 1 FROM stage.judgment AS s
                   WHERE s.load_id = :lid AND s.judgment_set_name = js.name AND s.query_id = j.query_id
                     AND s.page_slug = j.page_slug {BIN})"""),
    ('delete judgment sets no longer in the file', """
DELETE js
FROM   search.judgment_set AS js
WHERE  NOT EXISTS (SELECT 1 FROM stage.judgment_set AS s WHERE s.load_id = :lid AND s.name = js.name)"""),
    # The page each judgment names and the revision judged, settled on every load like the ledger's: the
    # page by slug or former route; the revision inferred as the page's last commit on or before the set's
    # date (in the commit's own time zone), NULL when there is none.
    ('resolve judged pages and revisions', f"""
UPDATE j
SET    page_id = pg.page_id, judged_revision_id = rv.revision_id,
       revision_match = CASE WHEN rv.revision_id IS NOT NULL THEN 'inferred' END
FROM   search.judgment AS j
JOIN   search.judgment_set AS js ON js.judgment_set_id = j.judgment_set_id
OUTER APPLY (SELECT TOP 1 p.page_id
             FROM   content.page AS p
             WHERE  p.slug = j.page_slug {BIN}
                OR  p.page_id IN (SELECT a.page_id FROM content.page_alias AS a
                                  WHERE a.old_route IN ('/wiki/' + j.page_slug, '/library/' + j.page_slug))
             ORDER BY CASE WHEN p.slug = j.page_slug {BIN} THEN 0 ELSE 1 END) AS pg
OUTER APPLY (SELECT TOP 1 r.revision_id
             FROM   content.page_revision AS r
             WHERE  r.page_id = pg.page_id AND CAST(r.committed_at AS date) <= js.created
             ORDER BY r.committed_at DESC, r.git_commit_sha DESC) AS rv
WHERE  EXISTS (SELECT j.page_id, j.judged_revision_id, j.revision_match
               EXCEPT
               SELECT pg.page_id, rv.revision_id, CASE WHEN rv.revision_id IS NOT NULL THEN 'inferred' END)"""),
]

# Revisions of the commits listed in app/content/.mechanical-commits (app/lastmod.py) are marked mechanical (0009's
# column): they changed no word a reader sees, and "Recently updated" on /stats passes over them (app/home_stats.sql).
# The list is the loaded commit's, so the marks follow it: a revision not listed is unmarked. OPENJSON turns the JSON
# array into rows (one `value` per commit id); the LEFT JOIN leaves m.value NULL for a revision not listed.
MARK_MECHANICAL = """
UPDATE x
SET    mechanical = CASE WHEN m.value IS NULL THEN 0 ELSE 1 END
FROM   content.page_revision AS x
LEFT JOIN OPENJSON(:m) AS m ON m.value = x.git_commit_sha
WHERE  x.mechanical <> CASE WHEN m.value IS NULL THEN 0 ELSE 1 END"""


def _commit_ids(values):
    """Full lowercase commit ids, or LoadError (a malformed list fails the load before anything is written)."""
    out = []
    for v in values:
        if not isinstance(v, str) or not re.fullmatch(r'[0-9a-f]{40}', v):
            raise LoadError(f'mechanical commits: {v!r} is not a full commit id')
        out.append(v)
    return out


_FINISH = """
UPDATE meta.[load]
SET    status = 'succeeded', finished_at = SYSUTCDATETIME(),
       pages_seen    = (SELECT COUNT(*) FROM stage.page WHERE load_id = :lid),
       pages_changed = (SELECT COUNT(*) FROM content.page WHERE last_load_id = :lid AND publication_status = 'active'),
       pages_retired = (SELECT COUNT(*) FROM content.page WHERE last_load_id = :lid AND publication_status = 'retired')
WHERE  load_id = :lid"""

# ---------------------------------------------------------------------------------------------------------
# The snapshot: one gzipped file of JSON lines. The first is the header (commit, parser version, schema
# version, row counts), so a startup that finds the commit already loaded reads only that line; then one line
# per stage table, its rows as lists in column order, typed by column: bytes as hex, dates as ISO strings.
# ---------------------------------------------------------------------------------------------------------

def tables(src):
    """The parse (tools/db/load.py, `parse`) as {stage table: [row tuple in _STAGE_COLUMNS order]}."""
    return {t: [tuple(r[c] for c in cols) for r in src[_STAGE_SOURCE[t]]] for t, cols in _STAGE_COLUMNS.items()}


_ENCODE = {'bytes': bytes.hex, 'date': dt.date.isoformat}
_DECODE = {'bytes': bytes.fromhex, 'date': dt.date.fromisoformat}


def _encode_table(columns, rows):
    kinds = {}
    for i, column in enumerate(columns):
        seen = {type(r[i]) for r in rows if r[i] is not None}
        if seen - {str, int, bool}:
            if seen == {bytes}:
                kinds[column] = 'bytes'
            elif seen == {dt.date}:
                kinds[column] = 'date'
            else:
                raise LoadError(f'{column}: a snapshot cannot hold {sorted(t.__name__ for t in seen)} values')
    fns = [_ENCODE.get(kinds.get(c)) for c in columns]
    return {'columns': columns, 'types': kinds,
            'rows': [[v if f is None or v is None else f(v) for f, v in zip(fns, r)] for r in rows]}


def _decode_table(table, data):
    columns = _STAGE_COLUMNS[table]
    older = [c for c in columns if c not in _ADDED_COLUMNS.get(table, ())]
    if data.get('columns') not in (columns, older):
        raise LoadError(f'snapshot: {table} has columns {data.get("columns")}, not {columns}')
    fns = [_DECODE.get(data['types'].get(c)) for c in data['columns']]
    rows = [tuple(v if f is None or v is None else f(v) for f, v in zip(fns, r)) for r in data['rows']]
    if data['columns'] != columns:   # an older layout: the added columns read as None
        at = {c: i for i, c in enumerate(data['columns'])}
        rows = [tuple(r[at[c]] if c in at else None for c in columns) for r in rows]
    return rows


def header(git_sha, parser_version, schema_version, rows, compatibility_version=1, mechanical_commits=None,
           hash_predecessors=None, commit_depth=None):
    """compatibility_version: the commit's app/content/COMPATIBILITY (app/manifest.py); a header without one counts
    as 1. mechanical_commits: the commit's app/content/.mechanical-commits (app/lastmod.py), whose revisions the load
    marks `mechanical`; None (a header without it, written by an older loader) leaves the marks as they are.
    hash_predecessors: the commit's app/content/hash-predecessors.json ({new hash: previous hash}, app/suppression.py),
    so a redaction of a rewritten page's previous text refuses its new text too (`with_successors`).
    commit_depth: the commit's first-parent depth on main (tools/db/load.py, main_depth), which the watermark compares
    (`check_watermark`); None (a commit not on main, or a header written by an older loader) leaves it out."""
    head = {'format': FORMAT, 'git_sha': git_sha, 'parser_version': parser_version,
            'schema_version': schema_version, 'compatibility_version': compatibility_version,
            'built_at': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),
            'rows': {t: len(r) for t, r in rows.items()}}
    if mechanical_commits is not None:
        head['mechanical_commits'] = sorted(mechanical_commits)
    if hash_predecessors:
        head['hash_predecessors'] = dict(sorted(hash_predecessors.items()))
    if _is_depth(commit_depth):
        head['commit_depth'] = commit_depth
    return head


def _is_depth(value):
    return type(value) is int and value >= 0


def snapshot_depth(head, hint=None):
    """The commit depth a load of this snapshot records and is compared by: the header's, else `hint` (the published
    pointer's `commit_depth`, or the deploy's .commit-depth for the shipped snapshot), else None (unknown)."""
    for value in (head.get('commit_depth'), hint):
        if _is_depth(value):
            return value
    return None


def deployed_depth(path=DEPTH_PATH):
    """The deployed commit's first-parent depth (app/content/.commit-depth, written by the deploy job), or None."""
    try:
        value = int(Path(path).read_text(encoding='utf-8').strip())
    except (OSError, ValueError):
        return None
    return value if value >= 0 else None


def supported_compatibility():
    """SUPPORTED_COMPATIBILITY of this code (app/manifest.py), read from its source: this file is loaded without the
    `app` package by tools/db/load.py."""
    import ast
    source = (Path(__file__).parent / 'manifest.py').read_text(encoding='utf-8')
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'SUPPORTED_COMPATIBILITY'
                                                for t in node.targets):
            return ast.literal_eval(node.value)
    raise RuntimeError('SUPPORTED_COMPATIBILITY not found in app/manifest.py')


def incompatible(head):
    """Why this code may not load a snapshot whose content needs newer code, or None. A snapshot without
    `compatibility_version` (written before it was recorded) counts as 1."""
    need = head.get('compatibility_version', 1)
    supported = supported_compatibility()
    if not isinstance(need, int) or need > supported:
        return f'its content needs compatibility {need!r}, this code supports {supported}'
    return None


def _lines(head, rows):
    yield json.dumps(head, ensure_ascii=False, separators=(',', ':')) + '\n'
    for t, cols in _STAGE_COLUMNS.items():
        yield json.dumps(dict(table=t, **_encode_table(cols, rows[t])), ensure_ascii=False, separators=(',', ':')) + '\n'


def snapshot_bytes(head, rows):
    return gzip.compress(''.join(_lines(head, rows)).encode('utf-8'), compresslevel=6)


def _check_header(head):
    if not isinstance(head, dict) or head.get('format') != FORMAT:
        raise LoadError(f'snapshot: format {head.get("format") if isinstance(head, dict) else head!r}, '
                        f'not {FORMAT}')
    for key in ('git_sha', 'parser_version', 'schema_version', 'rows'):
        if key not in head:
            raise LoadError(f'snapshot: no {key} in the header')
    return head


def _read(lines):
    """(header, rows) from the snapshot's lines, read one table at a time (so only one table's JSON is in
    memory at once), every table checked against this loader's columns and the header's counts."""
    head = _check_header(json.loads(next(lines)))
    rows = {}
    for line in lines:
        if not line.strip():
            continue
        data = json.loads(line)
        table = data.get('table')
        if table not in _STAGE_COLUMNS or table in rows:
            raise LoadError(f'snapshot: unexpected table {table!r}')
        rows[table] = _decode_table(table, data)
    if set(rows) != set(_STAGE_COLUMNS):
        raise LoadError(f'snapshot: tables {sorted(rows)} are not the loader\'s {sorted(_STAGE_COLUMNS)}')
    if {t: len(r) for t, r in rows.items()} != head['rows']:
        raise LoadError('snapshot: the row counts differ from its header')
    return head, rows


def read_snapshot_bytes(data):
    return _read(iter(gzip.decompress(data).decode('utf-8').splitlines()))


def write_snapshot(path, head, rows):
    """Write the snapshot atomically; returns its size in bytes."""
    path = Path(path)
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_bytes(snapshot_bytes(head, rows))
    os.replace(tmp, path)
    return path.stat().st_size


def read_snapshot(path):
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        return _read(iter(f))


def read_header(path):
    """The snapshot's header alone (its first line), without decoding the rows."""
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        return _check_header(json.loads(f.readline()))


# ---------------------------------------------------------------------------------------------------------
# Apply
# ---------------------------------------------------------------------------------------------------------

def check_authority(conn):
    from sqlalchemy import text
    rows = dict(((s, t), a) for s, t, a in conn.execute(text(
        'SELECT schema_name, table_name, authority FROM meta.table_class')))
    bad = [f'{s}.{t} ({rows.get((s, t), "not classified")})' for s, t in TABLES
           if rows.get((s, t)) not in ('derived', 'imported')]
    if bad:
        raise LoadError('refusing to touch tables that are not derived or imported: ' + ', '.join(bad))


def write_lock(conn):
    """Take the write lock for the current transaction (released when it commits or rolls back, so it cannot
    outlive the work it protects). Raises LoadError if another load's transaction holds it too long."""
    from sqlalchemy import text
    result = conn.execute(text(
        "SET NOCOUNT ON; DECLARE @r int; EXEC @r = sp_getapplock @Resource = :res, @LockMode = 'Exclusive', "
        "@LockOwner = 'Transaction', @LockTimeout = :ms; SELECT @r"),
        {'res': WRITE_LOCK_RESOURCE, 'ms': WRITE_LOCK_WAIT_MS}).scalar()
    if result is None or result < 0:
        raise LoadError('another load is writing; this one stopped without changing anything')


def check_still_ours(conn, load_id, rows):
    """Inside the reconcile transaction, with the write lock held: this load is still the newest and its
    staged rows are all there. If its session lock was lost, another load may have started and cleared them
    (`stage` removes other loads' rows); reconciling against an emptied stage would retire every page."""
    from sqlalchemy import text
    newest = conn.execute(text('SELECT MAX(load_id) FROM meta.[load]')).scalar()
    if newest != load_id:
        raise LoadError(f'load {newest} started after this one (load {load_id}); stopped without changing anything')
    for table in _STAGE_COLUMNS:
        staged = conn.execute(text(f'SELECT COUNT(*) FROM {table} WHERE load_id = :lid'), {'lid': load_id}).scalar()
        if staged != len(rows[table]):
            raise LoadError(f'{table} holds {staged} of the {len(rows[table])} rows this load staged; '
                            'stopped without changing anything')


# Imported tables and where their rows are staged. A source file missing at the commit reads as no rows,
# and reconciling would then empty the table; that is refused unless the caller says it is intended.
IMPORTS = [('review.ledger', 'SELECT COUNT(*) FROM review.ledger', 'stage.ledger'),
           ('search.query', "SELECT COUNT(*) FROM search.query WHERE status = 'active'", 'stage.query'),
           ('search.judgment', 'SELECT COUNT(*) FROM search.judgment', 'stage.judgment')]


def check_imports(conn, rows, allow):
    from sqlalchemy import text
    for table, count_sql, staged in IMPORTS:
        if rows[staged]:
            continue
        have = conn.execute(text(count_sql)).scalar()
        if have and not allow:
            raise LoadError(f'the source has no rows for {table}, which holds {have}: a missing or empty file '
                            'would empty it; pass --allow-mass-retire if that is intended')


def stage(eng, load_id, rows):
    from sqlalchemy import text
    with eng.begin() as conn:
        write_lock(conn)
        for table in STAGE_TABLES:      # clear earlier loads; at most one load's rows stay for inspection
            conn.execute(text(f'DELETE FROM {table} WHERE load_id <> :lid'), {'lid': load_id})
        cursor = conn.connection.cursor()
        cursor.fast_executemany = True  # one round trip per batch instead of one per row
        for table, columns in _STAGE_COLUMNS.items():
            batch = [(load_id, *r) for r in rows[table]]
            if batch:
                marks = ', '.join('?' * (len(columns) + 1))
                cursor.executemany(f'INSERT INTO {table} (load_id, {", ".join(columns)}) VALUES ({marks})', batch)


@contextmanager
def applock(eng, wait_ms):
    """Hold the database-wide load lock (sp_getapplock, owned by a session of its own) while the block runs;
    yields False, holding nothing, when another session keeps it for longer than wait_ms. The lock is
    released when the block ends, or by the server if the process dies."""
    from sqlalchemy import text
    conn = eng.connect().execution_options(isolation_level='AUTOCOMMIT')
    got = False
    try:
        result = conn.execute(text(
            "SET NOCOUNT ON; DECLARE @r int; EXEC @r = sp_getapplock @Resource = :res, @LockMode = 'Exclusive', "
            "@LockOwner = 'Session', @LockTimeout = :ms; SELECT @r"), {'res': LOCK_RESOURCE, 'ms': int(wait_ms)}).scalar()
        got = result is not None and result >= 0
        yield got
    finally:
        try:
            if got:
                conn.execute(text("EXEC sp_releaseapplock @Resource = :res, @LockOwner = 'Session'"),
                             {'res': LOCK_RESOURCE})
        except Exception:   # noqa: BLE001 - a broken session: drop it, which releases the lock
            conn.invalidate()
        finally:
            conn.close()


def close_abandoned(eng):
    """Mark loads still 'running' as failed. Called with the lock held, when no load can be running, so these
    are loads whose process ended before they finished (their work was rolled back with the connection)."""
    from sqlalchemy import text
    with eng.begin() as conn:
        return conn.execute(text(
            "UPDATE meta.[load] SET status = 'failed', finished_at = SYSUTCDATETIME(), "
            "error = 'abandoned: the process ended before the load finished' WHERE status = 'running'")).rowcount


# ---------------------------------------------------------------------------------------------------------
# Redacted pages (content store step 4; docs/design/content-store.md, section 10): the loader refuses the text
# of a page whose committed hash is suppressed. Its page row stays (so the load still owns it and deletes what it
# derived before: sections, passages, links, citations, tags), with its text fields blanked; revisions keep only
# commit metadata and stay.
# ---------------------------------------------------------------------------------------------------------

REDACTED_TITLE = '(redacted)'
_PAGE_CHILDREN = ('stage.page_tag', 'stage.section', 'stage.link', 'stage.passage', 'stage.citation',
                  'stage.citation_locator', 'stage.note_source')


def with_successors(suppressed, predecessors):
    """The suppressed hashes (hex) and every hash whose chain of predecessors ({new: previous}, app/suppression.py)
    reaches one of them: a mechanical rewrite (the tree migration) does not end a redaction of the text before it."""
    out = set(suppressed)
    if not predecessors:
        return frozenset(out)
    for new in predecessors:
        seen, h = {new}, new
        while h in predecessors and predecessors[h] not in seen:
            h = predecessors[h]
            seen.add(h)
            if h in out:
                out.add(new)
                break
    return frozenset(out)


def deployed_predecessors():
    """The predecessors of the tree this code was deployed with (app/content/hash-predecessors.json beside it; {}
    without the file; unreadable raises LoadError). A historical commit or an older snapshot may lack the map, or hold
    less of it: the load unites both (`refusal_set`), so a redaction of a pre-migration text is never bypassed."""
    from . import suppression
    try:
        return suppression.load_predecessors(Path(__file__).resolve().parent.parent)
    except ValueError as e:
        raise LoadError(str(e)) from None


def refusal_set(suppressed, predecessors=None):
    """The hashes a load refuses and scrubs: the suppressed ones and their successors under the snapshot's (or
    commit's) map and the deployed tree's, followed through both until nothing is added."""
    maps = [{str(k).lower(): str(v).lower() for k, v in m.items()}
            for m in (predecessors or {}, deployed_predecessors()) if m]
    out = frozenset(str(h).lower() for h in suppressed)
    while True:
        grown = out
        for m in maps:
            grown = with_successors(grown, m)
        if grown == out:
            return out
        out = grown


def without_redacted(rows, suppressed):
    """(rows without the text of pages whose content_sha256 is in `suppressed` (hex), their page_uids). The works
    only those pages cite leave with their citations (`stage.work*`), so APPLY retires them (and `SCRUB` blanks
    them)."""
    if not suppressed:
        return rows, []
    cols = _STAGE_COLUMNS['stage.page']
    uid, sha = cols.index('page_uid'), cols.index('content_sha256')
    gone = {r[uid] for r in rows['stage.page'] if r[sha] is not None and r[sha].hex() in suppressed}
    if not gone:
        return rows, []
    blank = {'title': REDACTED_TITLE, 'summary': None, 'authors_text': None, 'source_url': None, 'word_count': 0}
    out = dict(rows)
    out['stage.page'] = [tuple(blank.get(c, v) if r[uid] in gone else v for c, v in zip(cols, r))
                         for r in rows['stage.page']]
    for t in _PAGE_CHILDREN:
        out[t] = [r for r in rows[t] if r[0] not in gone]
    key = _STAGE_COLUMNS['stage.citation'].index('work_key')
    cited = {r[key] for r in out['stage.citation'] if r[key] is not None}
    for t, col in (('stage.work', 'work_key'), ('stage.work_author', 'work_key'), ('stage.work_url', 'work_key'),
                   ('stage.work_alias', 'work_key')):
        i = _STAGE_COLUMNS[t].index(col)
        out[t] = [r for r in rows[t] if r[i] in cited]
    return out, sorted(gone)


# Run before APPLY, in its transaction, once per suppressed hash (:h, binary): whatever an earlier load derived from
# a redacted text goes, whether the page is still in the source (blanked by without_redacted) or not (a fix commit
# removed it, so APPLY would only retire it, keeping its rows). Works cited by nothing else lose their text too
# (title blanked, the rest emptied); their keys stay, as a retired work's do.
_REDACTED = 'SELECT page_id FROM content.page WHERE content_sha256 = :h'
SCRUB = [
    ('redacted: works cited by nothing else', f"""
UPDATE w
SET    title = :title, container = NULL, container_type = NULL, volume = NULL, issue = NULL, page_range = NULL,
       edition = NULL, doi = NULL, arxiv = NULL
FROM   bib.work AS w
WHERE  EXISTS (SELECT 1 FROM bib.citation AS c WHERE c.work_id = w.work_id AND c.page_id IN ({_REDACTED}))
  AND  NOT EXISTS (SELECT 1 FROM bib.citation AS c WHERE c.work_id = w.work_id AND c.page_id NOT IN ({_REDACTED}))
  AND  NOT EXISTS (SELECT 1 FROM stage.work AS s WHERE s.load_id = :lid AND s.work_key = w.work_key)"""),
    ('redacted: their work authors', f"""
DELETE a FROM bib.work_author AS a JOIN bib.work AS w ON w.work_id = a.work_id
WHERE  w.title = :title AND NOT EXISTS (SELECT 1 FROM stage.work AS s WHERE s.load_id = :lid AND s.work_key = w.work_key)
  AND  EXISTS (SELECT 1 FROM bib.citation AS c WHERE c.work_id = w.work_id AND c.page_id IN ({_REDACTED}))"""),
    ('redacted: their work URLs', f"""
DELETE u FROM bib.work_url AS u JOIN bib.work AS w ON w.work_id = u.work_id
WHERE  w.title = :title AND NOT EXISTS (SELECT 1 FROM stage.work AS s WHERE s.load_id = :lid AND s.work_key = w.work_key)
  AND  EXISTS (SELECT 1 FROM bib.citation AS c WHERE c.work_id = w.work_id AND c.page_id IN ({_REDACTED}))"""),
    ('redacted: citation locators', f"""
DELETE l FROM bib.citation_locator AS l JOIN bib.citation AS c ON c.citation_id = l.citation_id
WHERE  c.page_id IN ({_REDACTED})"""),
    ('redacted: citations', f'DELETE FROM bib.citation WHERE page_id IN ({_REDACTED})'),
    ('redacted: note sources', f'DELETE FROM bib.note_source WHERE page_id IN ({_REDACTED})'),
    ('redacted: passages', f'DELETE FROM content.passage WHERE page_id IN ({_REDACTED})'),
    ('redacted: links', f'DELETE FROM content.link WHERE from_page_id IN ({_REDACTED})'),
    ('redacted: sections', f'DELETE FROM content.section WHERE page_id IN ({_REDACTED})'),
    ('redacted: page tags', f'DELETE FROM content.page_tag WHERE page_id IN ({_REDACTED})'),
    ('redacted: page text', """
UPDATE content.page
SET    title = :title, summary = NULL, authors_text = NULL, source_url = NULL, word_count = 0
WHERE  content_sha256 = :h
  AND  (title <> :title OR summary IS NOT NULL OR authors_text IS NOT NULL OR source_url IS NOT NULL
        OR word_count <> 0)"""),
]


def suppressed_hashes(path):
    """(version, hashes) of a suppression record file (app/content/suppressed.json; (0, none) without the file).
    Raises LoadError when it cannot be read: a load never proceeds without knowing what it must refuse."""
    from . import suppression
    try:
        return suppression.load(path)
    except ValueError as e:
        raise LoadError(str(e)) from None


def keyed(parser_version, suppression_version):
    """The parser version a load records: the snapshot's, plus the suppression version it applied (a redaction
    makes the same commit load again, deleting what it derived from the redacted text)."""
    if not suppression_version:
        return parser_version
    tag = f' s{suppression_version}'
    return parser_version[:64 - len(tag)] + tag


_KEYED = re.compile(r' s(\d+)$')


def suppression_version_of(parser_version):
    """The suppression version a load's recorded parser version carries (`keyed`; 0 without one)."""
    m = _KEYED.search(parser_version or '')
    return int(m.group(1)) if m else 0


def _floor(conn):
    from sqlalchemy import text
    versions = conn.execute(text("SELECT DISTINCT parser_version FROM meta.[load] WHERE status = 'succeeded'"))
    return max((suppression_version_of(v) for (v,) in versions), default=0)


def suppression_floor(eng):
    """The highest suppression version any successful load applied: the record only grows, so a load under a lower
    version would apply a stale set and could bring back the text of a page a later load scrubbed."""
    with eng.connect() as conn:
        return _floor(conn)


class StaleSuppression(LoadError):
    """A load whose suppression version is below one a successful load applied: refused before it is recorded, or,
    if a newer load overtook it after that (its session lock lost), inside its reconciling transaction before it
    changes anything."""


def check_suppression_floor(conn, parser_version):
    """Raise StaleSuppression unless the load's suppression version (`keyed`) is at least the floor, read on `conn`.
    run() calls it twice: early, and again inside the reconciling transaction once the write lock is held, where no
    other load can commit in between; the session lock alone does not guarantee that (its connection can be lost)."""
    have, floor = suppression_version_of(parser_version), _floor(conn)
    if have < floor:
        raise StaleSuppression(f'its suppression version {have} is below {floor}, which a successful load already '
                               'applied; read the suppression record again')


# ---------------------------------------------------------------------------------------------------------
# The commit-depth watermark (migration 0010; Codex, #376, finding 3). Each load records the first-parent depth on main
# of its commit in meta.[load].commit_depth; the watermark is the depth and commit of the latest succeeded load that
# recorded one. A load of an older commit is refused under the load lock, before anything is recorded, and again inside
# its reconciling transaction once the write lock is held (like the suppression floor), so an older worker can never
# overwrite a newer load whichever finishes first. A refusal is a final outcome: no failed row, no attempt counted.
# Going back is an explicit operation (tools/db/load.py --allow-rollback), whose load then becomes the watermark.
# ---------------------------------------------------------------------------------------------------------

class NotNewer(LoadError):
    """A load refused by the watermark. `status`: 'older than loaded' (a smaller commit depth) or 'not comparable'
    (the same depth with a different commit, or a load whose depth is unknown while the warehouse has one)."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def _schema(conn):
    from sqlalchemy import text
    return conn.execute(text('SELECT MAX(id) FROM meta.schema_migrations')).scalar() or 0


def watermark(conn):
    """(git_sha, commit_depth) of the latest succeeded load that recorded a depth, or None: none has, or the database
    is below WATERMARK_SCHEMA (then nothing is checked or recorded, as before 0010)."""
    from sqlalchemy import text
    if _schema(conn) < WATERMARK_SCHEMA:
        return None
    row = conn.execute(text(
        "SELECT TOP 1 git_sha, commit_depth FROM meta.[load] WHERE status = 'succeeded' AND commit_depth IS NOT NULL "
        'ORDER BY load_id DESC')).first()
    return (row[0], row[1]) if row else None


def check_watermark(conn, sha, depth, allow_rollback=False):
    """Raise NotNewer unless a load of commit `sha` at first-parent depth `depth` (None: unknown) may replace what the
    warehouse holds (`watermark`, read on `conn`):
    - a greater depth, or the same commit (a new suppression version or parser version reloads it), loads;
    - a smaller depth is 'older than loaded';
    - the same depth with a different commit is 'not comparable': on first-parent main every commit has its own depth,
      so this means one of them is not on main (a branch or a local commit) or history was rewritten, and the
      warehouse cannot tell which is right; it keeps what it has;
    - an unknown depth while the warehouse has one is 'not comparable' too.
    allow_rollback (tools/db/load.py --allow-rollback) loads whatever it is."""
    if allow_rollback:
        return
    mark = watermark(conn)
    if mark is None:
        return
    have_sha, have = mark
    if sha == have_sha:
        return
    if depth is None:
        raise NotNewer('not comparable', f'its commit depth is unknown; the warehouse holds {have_sha[:7]} at commit '
                       f'depth {have} (load it with tools/db/load.py --allow-rollback if intended)')
    if depth < have:
        raise NotNewer('older than loaded', f'commit depth {depth} is below {have}, the loaded commit {have_sha[:7]} '
                       '(a rollback is tools/db/load.py --allow-rollback)')
    if depth == have:
        raise NotNewer('not comparable', f'commit depth {depth} is that of the loaded commit {have_sha[:7]}, a '
                       'different commit (load it with tools/db/load.py --allow-rollback if intended)')


def watermark_allows(eng, sha, depth, allow_rollback=False):
    """check_watermark on a connection of its own (autoload's early check, under the load lock)."""
    with eng.connect() as conn:
        check_watermark(conn, sha, depth, allow_rollback)


def schema_of(eng):
    """The database's latest applied migration (0 for none)."""
    from sqlalchemy import text
    with eng.connect() as conn:
        return conn.execute(text('SELECT MAX(id) FROM meta.schema_migrations')).scalar() or 0


def require_schema(eng, need=MIN_SCHEMA):
    """Raise LoadError, before any load is recorded, when the database is below the schema the load writes."""
    have = schema_of(eng)
    if have < need:
        raise LoadError(f'the database has migrations up to {have:04d}, this load needs {need:04d}; apply them with '
                        'tools/db/migrate.py, then load')


def run(eng, sha, parser_version, source, allow_mass_retire=False, fail_hook=None, say=print, suppressed=frozenset(),
        mechanical=None, predecessors=None, commit_depth=None, allow_rollback=False):
    """Load one commit; call with the lock held (`applock`). source() gives the rows (`tables`) and may raise.
    suppressed: hashes whose pages' text is refused (`without_redacted`), with their successors under the commit's
    `predecessors` ({new: previous}) and the deployed tree's map (`refusal_set`), so both a page's old and new text
    are refused and scrubbed.
    mechanical: the commit ids whose revisions are marked mechanical (every other revision is unmarked); None leaves
    the marks as they are.
    commit_depth: the commit's first-parent depth on main (None: unknown), recorded with the load and compared with the
    watermark (`check_watermark`) unless allow_rollback; a refusal raises NotNewer and leaves no row behind.
    Returns the meta.[load] row as a dict; raises (after recording the failure)."""
    from sqlalchemy import text
    t0 = time.perf_counter()
    commit_depth = commit_depth if _is_depth(commit_depth) else None
    with eng.connect() as conn:          # under the caller's lock, before anything is recorded
        check_suppression_floor(conn, parser_version)
        check_watermark(conn, sha, commit_depth, allow_rollback)
        depths = _schema(conn) >= WATERMARK_SCHEMA   # 0010 applied: the load records its depth
    close_abandoned(eng)
    with eng.begin() as conn:
        if depths:
            load_id = conn.execute(text(
                'INSERT INTO meta.[load] (git_sha, parser_version, commit_depth) OUTPUT inserted.load_id '
                'VALUES (:sha, :pv, :depth)'), {'sha': sha, 'pv': parser_version, 'depth': commit_depth}).scalar()
        else:
            load_id = conn.execute(text(
                'INSERT INTO meta.[load] (git_sha, parser_version) OUTPUT inserted.load_id VALUES (:sha, :pv)'),
                {'sha': sha, 'pv': parser_version}).scalar()
    say(f'load {load_id}: {sha}')
    try:
        with eng.connect() as conn:
            check_authority(conn)
        suppressed = frozenset(str(h).lower() for h in suppressed)
        for h in suppressed:
            bytes.fromhex(h)   # a malformed hash fails the load before anything is written
        suppressed = refusal_set(suppressed, predecessors)
        rows, gone = without_redacted(source(), suppressed)
        if gone:
            say(f'  {len(gone)} redacted pages: their text refused')
        stage(eng, load_id, rows)
        with eng.begin() as conn:
            write_lock(conn)
            # Again, now that no other load can commit: a newer commit may have loaded since the early check (this
            # load's session lock lost). First, so that the outcome is the refusal rather than a failure.
            check_watermark(conn, sha, commit_depth, allow_rollback)
            check_still_ours(conn, load_id, rows)
            check_suppression_floor(conn, parser_version)   # again, likewise
            check_imports(conn, rows, allow_mass_retire)
            active = conn.execute(text(
                "SELECT COUNT(*) FROM content.page WHERE publication_status = 'active'")).scalar()
            leaving = conn.execute(text(
                "SELECT COUNT(*) FROM content.page AS p WHERE p.publication_status = 'active' AND NOT EXISTS "
                "(SELECT 1 FROM stage.page AS s WHERE s.load_id = :lid AND s.page_uid = p.page_uid)"),
                {'lid': load_id}).scalar()
            if leaving > RETIRE_LIMIT * active and not allow_mass_retire:
                raise LoadError(f'this load would retire {leaving} of {active} active pages (more than '
                                f'{RETIRE_LIMIT:.0%}); pass --allow-mass-retire if that is intended')
            for h in sorted(suppressed):
                for name, sql in SCRUB:
                    n = conn.execute(text(sql), {'lid': load_id, 'h': bytes.fromhex(h),
                                                 'title': REDACTED_TITLE}).rowcount
                    if n:
                        say(f'  {name}: {n}')
            for name, sql in APPLY:
                n = conn.execute(text(sql), {'lid': load_id}).rowcount
                if n:
                    say(f'  {name}: {n}')
            if mechanical is not None:
                n = conn.execute(text(MARK_MECHANICAL), {'m': json.dumps(sorted(_commit_ids(mechanical)))}).rowcount
                if n:
                    say(f'  mark mechanical revisions: {n}')
            if fail_hook:
                fail_hook(conn)
            conn.execute(text(_FINISH), {'lid': load_id})
    except NotNewer:
        # Overtaken by a newer load while this one staged (its session lock lost): a refusal, not a failure. Its row
        # goes (nothing references it: the reconciling transaction rolled back), so it counts as no attempt; unless
        # the newer load, finding it 'running' without the lock, already closed it as abandoned.
        with eng.begin() as conn:
            conn.execute(text("DELETE FROM meta.[load] WHERE load_id = :lid AND status = 'running'"), {'lid': load_id})
        raise
    except Exception as e:
        # Only a load still 'running' is marked failed: if the commit reached the server but its reply was lost, the
        # row already says 'succeeded', and keeping it keeps the suppression floor a stale load is checked against.
        with eng.begin() as conn:
            conn.execute(text("UPDATE meta.[load] SET status = 'failed', finished_at = SYSUTCDATETIME(), "
                              "error = :e WHERE load_id = :lid AND status = 'running'"),
                         {'e': f'{type(e).__name__}: {e}', 'lid': load_id})
        raise
    with eng.connect() as conn:
        row = conn.execute(text('SELECT * FROM meta.[load] WHERE load_id = :lid'), {'lid': load_id}).mappings().one()
    say(f'  {row["status"]}: {row["pages_seen"]} pages seen, {row["pages_changed"]} changed, '
        f'{row["pages_retired"]} retired, {time.perf_counter() - t0:.1f} s')
    return dict(row)


# ---------------------------------------------------------------------------------------------------------
# The load at startup
# ---------------------------------------------------------------------------------------------------------

def _describe(error):
    """One line about a failure: its type and the first line of its message, shortened (never a stack trace,
    and never the connection string, which no message here contains)."""
    first = (str(error).strip().splitlines() or [''])[0]
    return f'{type(error).__name__}: {first[:300]}'


def _state(eng, sha, parser_version=None):
    """(schema version, succeeded loads of the commit, failed or unfinished loads of the commit; both with this
    parser version, if given: a new suppression version or parser starts its own count)."""
    from sqlalchemy import text
    with eng.connect() as conn:
        schema = conn.execute(text('SELECT MAX(id) FROM meta.schema_migrations')).scalar() or 0
        done, bad = conn.execute(text(
            "SELECT COUNT(CASE WHEN status = 'succeeded' AND (:pv IS NULL OR parser_version = :pv) THEN 1 END), "
            "COUNT(CASE WHEN status <> 'succeeded' AND (:pv IS NULL OR parser_version = :pv) THEN 1 END) "
            'FROM meta.[load] WHERE git_sha = :sha'), {'sha': sha, 'pv': parser_version}).one()
    return schema, done, bad


# Failures reading a snapshot that say nothing about the file: 'failed' (retried by the published loads), never the
# final 'unreadable', which would stop the process from loading that snapshot at all.
READ_TRANSIENT = (MemoryError,)


def autoload(eng, path=SNAPSHOT_PATH, on_success=None, lock_wait_ms=AUTO_LOCK_WAIT_MS, fail_hook=None,
             suppression=None, depth=None):
    """Apply the snapshot at `path` unless its commit is loaded already (under the same suppression version).
    suppression: () -> (version, hashes), read when the load runs (the site's suppression floor). depth: the commit's
    first-parent depth when the snapshot's header lacks it (`snapshot_depth`). Never raises.
    Returns
    (status, detail): status is 'loaded', 'already loaded', 'busy' (another session holds the lock),
    'schema behind', 'incompatible' (its content needs newer code), 'gave up' (MAX_ATTEMPTS failures), 'unreachable'
    (the database did not answer the first question, so nothing was attempted and trying again later is safe),
    'waiting' (the suppression record is not known yet; also safe to retry), 'unreadable' (the snapshot file is not
    one this code reads), 'older than loaded' or 'not comparable' (refused by the watermark, `check_watermark`) or
    'failed'. One log line per outcome that matters."""
    sha = '?'
    try:
        try:
            head = read_header(path)
        except READ_TRANSIENT as e:  # this process ran short, not the file: retried, never final for the snapshot
            detail = _describe(e)
            log.warning('warehouse load: the snapshot could not be read now (%s); tried again later', detail)
            return 'failed', detail
        except Exception as e:  # noqa: BLE001 - a missing, corrupt or newer snapshot: retrying the same file is futile
            detail = _describe(e)
            log.warning('warehouse load: the snapshot cannot be read (%s)', detail)
            return 'unreadable', detail
        sha = head['git_sha']
        why = incompatible(head)
        if why:   # content for newer code: a later deploy loads it
            log.warning('warehouse load: %s refused: %s', sha[:7], why)
            return 'incompatible', why
        try:
            version, suppressed = suppression() if suppression else (0, frozenset())
        except SuppressionUnknown as e:
            return 'waiting', str(e)
        pv = keyed(head['parser_version'], version)
        try:
            schema, done, bad = _state(eng, sha, pv)
        except Exception as e:  # noqa: BLE001
            detail = _describe(e)
            log.warning('warehouse load: %s not attempted, the database is unreachable (%s)', sha[:7], detail)
            return 'unreachable', detail
        need = max(head['schema_version'], MIN_SCHEMA)
        if schema < need:
            detail = (f'the database has migrations up to {schema:04d}, the snapshot needs '
                      f'{need:04d}; apply them with tools/db/migrate.py, then load')
            log.warning('warehouse load: %s skipped: %s', sha[:7], detail)
            return 'schema behind', detail
        if done:
            return 'already loaded', None
        if bad >= MAX_ATTEMPTS:
            detail = f'{bad} failed or unfinished loads of this commit; load it with tools/db/load.py'
            log.warning('warehouse load: %s skipped: %s', sha[:7], detail)
            return 'gave up', detail
        depth = snapshot_depth(head, depth)
        with applock(eng, lock_wait_ms) as got:
            if not got:
                return 'busy', None
            watermark_allows(eng, sha, depth)   # under the lock, before the file is read: an older commit stops here
            # Every table is read and checked against this loader's layout before a load is recorded, so a snapshot
            # this code cannot read is refused once, as 'unreadable', and never counts as a failed load.
            try:
                rows = read_snapshot(path)[1]
            except READ_TRANSIENT as e:  # memory short at a busy moment (startup): not the file's fault, retried
                detail = _describe(e)
                log.warning('warehouse load: %s not loaded now, the snapshot could not be read (%s); tried again '
                            'later', sha[:7], detail)
                return 'failed', detail
            except Exception as e:  # noqa: BLE001
                detail = _describe(e)
                log.warning('warehouse load: %s refused, the snapshot cannot be read (%s)', sha[:7], detail)
                return 'unreadable', detail
            # The suppression record may have grown while this worker waited for the lock or read the file (and
            # another worker may have loaded under the newer record): read it again, under the lock, and key the
            # load by what it reads now. A version below one already applied never loads (`run` refuses it).
            try:
                version, suppressed = suppression() if suppression else (0, frozenset())
            except SuppressionUnknown as e:
                return 'waiting', str(e)
            pv = keyed(head['parser_version'], version)
            _, done, bad = _state(eng, sha, pv)
            if done:                         # another worker finished it while this one waited
                return 'already loaded', None
            if bad >= MAX_ATTEMPTS:          # counted again for the key read under the lock
                detail = f'{bad} failed or unfinished loads of this commit; load it with tools/db/load.py'
                log.warning('warehouse load: %s skipped: %s', sha[:7], detail)
                return 'gave up', detail
            floor = suppression_floor(eng)
            if version < floor:
                detail = f'suppression version {version} is below {floor}, which a successful load applied'
                log.warning('warehouse load: %s not loaded: %s', sha[:7], detail)
                return 'waiting', detail
            t0 = time.perf_counter()
            row = run(eng, sha, pv, lambda: rows, fail_hook=fail_hook, say=lambda *a: None, suppressed=suppressed,
                      mechanical=head.get('mechanical_commits'), predecessors=head.get('hash_predecessors'),
                      commit_depth=depth)
        detail = (f'load {row["load_id"]}: {row["pages_seen"]} pages, {row["pages_changed"]} changed, '
                  f'{row["pages_retired"]} retired in {time.perf_counter() - t0:.0f} s')
        log.warning('warehouse load: %s loaded (%s)', sha[:7], detail)
    except NotNewer as e:   # final: a newer commit is loaded; nothing recorded, no attempt counted
        log.warning('warehouse load: %s refused: %s', sha[:7], e)
        return e.status, str(e)
    except Exception as e:  # noqa: BLE001 - the site serves on whatever happens here
        detail = _describe(e)
        log.warning('warehouse load: %s failed (%s)', sha[:7], detail)
        return 'failed', detail
    if on_success:
        try:
            on_success()
        except Exception as e:  # noqa: BLE001
            log.warning('warehouse load: refresh after the load failed (%s)', _describe(e))
    return 'loaded', detail


def make_engine(url):
    """An engine for the startup load: no pool (each step opens and closes its connection), a login timeout,
    and a per-statement timeout on every connection."""
    from sqlalchemy import create_engine, event
    from sqlalchemy.pool import NullPool
    eng = create_engine(url, poolclass=NullPool, connect_args={'timeout': CONNECT_TIMEOUT})

    @event.listens_for(eng, 'connect')
    def _statement_timeout(dbapi_connection, _record):
        dbapi_connection.timeout = STATEMENT_TIMEOUT   # pyodbc: seconds per statement
    return eng


def enabled(environ=os.environ):
    flag = environ.get(ENABLE)
    return flag == '1' or (flag is None and bool(environ.get('WEBSITE_SITE_NAME')))


_started = {'pid': None}
_start_lock = threading.Lock()


def _background(url, path, on_success, delays=RETRY_DELAYS, sleep=time.sleep, suppression=None):
    try:
        eng = make_engine(url)
    except Exception as e:  # noqa: BLE001
        log.warning('warehouse load: no engine (%s)', _describe(e))
        _record_outcome('failed', _describe(e), path, 'startup', phrase='no database engine')
        return
    try:
        for delay in (*delays, None):
            _note(running={'since': _iso(time.time()), 'key': 'startup', 'fallback': None})
            status, detail = autoload(eng, path, on_success, suppression=suppression,
                                      depth=deployed_depth() if Path(path) == SNAPSHOT_PATH else None)
            _record_outcome(status, detail, path, 'startup')
            if status not in RETRIED:
                break
            if delay is None:
                why = ('the database stayed unreachable' if status == 'unreachable'
                       else f'still {status} ({detail})')
                log.warning('warehouse load: %s; left to the next restart or tools/db/load.py', why)
                break
            _note(retry={'key': 'startup', 'next_at': _iso(time.time() + delay), 'delay_s': delay})
            sleep(delay)
    finally:
        _note(running=None, retry=None)
        eng.dispose()


def shipped_sha(path=SNAPSHOT_PATH, environ=os.environ):
    """The commit of the snapshot this process will load at startup, or None when it will not load one
    (so the statistics know which load to wait for; app/home_stats.py)."""
    try:
        if environ.get(SETTING) and enabled(environ) and Path(path).is_file():
            return read_header(path)['git_sha']
    except Exception:  # noqa: BLE001 - a bad snapshot is reported by the load itself
        pass
    return None


def configure(on_success=None, environ=os.environ, suppression=None):
    """Record the settings `apply_published` loads with, when the connection setting is set and the load is enabled
    (`enabled`). Returns whether it is."""
    url = environ.get(SETTING)
    if not (url and enabled(environ)):
        return False
    _settings.update(url=url, on_success=on_success, suppression=suppression)
    return True


def start_from_settings(on_success=None, path=SNAPSHOT_PATH, environ=os.environ, suppression=None, defer=False):
    """Start the startup load in a background thread, once per process, when the load is configured (`configure`)
    and a snapshot was shipped. Returns the thread, or None. defer: only configure; with a content store,
    reconciliation chooses between the shipped snapshot and the published one (app/reconcile.py, _warehouse) and
    hands it to `apply_published`, so two loads never race."""
    if not configure(on_success, environ, suppression):
        return None
    if defer:
        _note(path='store')
        return None
    _note(path='startup')
    if not Path(path).is_file():
        note_handoff('no snapshot', 'deployed')
        return None
    url = _settings['url']
    with _start_lock:
        if _started['pid'] == os.getpid():
            return None
        _started['pid'] = os.getpid()
    thread = threading.Thread(target=_background, args=(url, path, on_success), name='warehouse-load', daemon=True,
                              kwargs={'suppression': suppression})
    thread.start()
    return thread


# Published snapshots (content store step 4): reconciliation hands each snapshot to load here (app/reconcile.py).
_settings = {'url': None, 'on_success': None, 'suppression': None}
_published = {'done': None, 'thread': None, 'retry': None, 'path': None,   # retry: (key, not before, delay)
              'final': {}, 'fallbacks': {}}   # final: key -> its final status (replaced whole, newest FINAL_KEPT);
# fallbacks: key -> {from, status}, the published snapshot whose unusable outcome made reconciliation hand this one
# Not retried for the same key:
FINAL = ('loaded', 'already loaded', 'schema behind', 'gave up', 'unreadable', 'incompatible', 'older than loaded',
         'not comparable')
RETRIED = ('unreachable', 'waiting')   # the startup thread tries these again after RETRY_DELAYS
UNUSABLE = ('unreadable', 'incompatible')   # final for the snapshot itself: reconciliation may fall back to the deployed one
SUCCESS = ('loaded', 'already loaded')
FINAL_KEPT = 64


def outcome(key):
    """The final status of a published load of `key` in this process, or None (never handed, running or retried)."""
    return _published['final'].get(key)


def is_done(key):
    """Whether `key` has a final outcome in this process (it is never handed again)."""
    return _published['done'] == key or key in _published['final']


def note_fallback(key, fallback):
    """Record that `key` (the deployed snapshot) is handed because the published one ended unusable: fallback is
    {'from': its key label, 'status': its outcome}, or None to clear it."""
    rest = {k: v for k, v in _published['fallbacks'].items() if k != key}
    _published['fallbacks'] = {**rest, key: fallback} if fallback else rest
PUBLISHED_RETRY_S, PUBLISHED_RETRY_MAX_S = 30, 3600


def apply_published(path, key, now=time.time, depth=None):
    """Apply a snapshot (fetched from the store, or the shipped one) in the background, with the configured settings,
    until it has a final outcome for `key` (the snapshot and the suppression version). Nothing when the load is not
    configured in this process, a load is still running, or a failed attempt for the same key is backing off (30 s,
    doubling to an hour); the caller asks again on its next pass. depth: the snapshot's commit depth as the caller knows
    it (the pointer's, or the deploy's), used when its header lacks one. Returns the thread, or None."""
    if not _settings['url']:
        return None
    snapshot = ('deployed' if key[0] == 'deployed' else 'published') if isinstance(key, tuple) and key else None
    if is_done(key):
        note_handoff('already done', snapshot)
        return None
    running = _published['thread']
    if running is not None and running.is_alive():
        note_handoff('load running', snapshot)
        return None
    retry = _published['retry']
    if retry is not None and retry[0] == key and now() < retry[1]:
        note_handoff('backing off', snapshot)
        return None
    label = key_label(key)
    fallback = _published['fallbacks'].get(key)

    def go():
        status = 'failed'
        _note(running={'since': _iso(now()), 'key': label, 'fallback': _safe_fallback(fallback)}, handoff=None)
        try:
            try:
                eng = make_engine(_settings['url'])
            except Exception as e:  # noqa: BLE001
                log.warning('warehouse load: no engine (%s)', _describe(e))
                _record_outcome('failed', _describe(e), path, label, phrase='no database engine', fallback=fallback)
            else:
                try:
                    status, detail = autoload(eng, path, _settings['on_success'], suppression=_settings['suppression'],
                                              depth=depth)
                    _record_outcome(status, detail, path, label, fallback=fallback)
                finally:
                    eng.dispose()
        finally:
            if status in FINAL:
                final = {k: v for k, v in _published['final'].items() if k != key}
                final = dict(list(final.items())[-(FINAL_KEPT - 1):])
                _published.update(done=key, retry=None, final={**final, key: status})
                _note(running=None, retry=None)
            else:
                last = _published['retry']
                delay = min(last[2] * 2, PUBLISHED_RETRY_MAX_S) if last and last[0] == key else PUBLISHED_RETRY_S
                _published['retry'] = (key, now() + delay, delay)
                _note(running=None, retry={'key': label, 'next_at': _iso(now() + delay), 'delay_s': delay})
    thread = threading.Thread(target=go, name='warehouse-published', daemon=True)
    _published.update(thread=thread, path=Path(path))
    thread.start()
    return thread


def busy_with():
    """The snapshot file a published load is still reading, or None (reconciliation keeps it)."""
    t = _published['thread']
    return _published['path'] if t is not None and t.is_alive() else None


# ---------------------------------------------------------------------------------------------------------
# What this process's load did, for /api/version
# ---------------------------------------------------------------------------------------------------------
# Written by the startup thread, the published loads and reconciliation's hand-off (app/reconcile.py, _warehouse);
# read by requests. The dict is replaced whole under the lock and never changed in place, nor are the dicts in it.
_view_lock = threading.Lock()
_view = {'path': None, 'handoff': None, 'last': None, 'running': None, 'retry': None}
DETAIL_MAX = 120
HANDOFF_REASONS = ('record unknown', 'older than handed', 'already done', 'no snapshot', 'load running',
                   'backing off', 'published unusable', 'error')
# The only details reported: our own messages, matched whole and rebuilt from their numbers. Anything else (a driver
# error, which may name the server, the database or the user) is reported as its class name and a fixed phrase.
_SAFE_DETAILS = (
    ('loaded', r'(load \d+: \d+ pages, \d+ changed, \d+ retired in \d+ s)', '{0}'),
    ('schema behind', r'the database has migrations up to (\d{1,6}), the snapshot needs (\d{1,6});.*',
     'database schema {0}, snapshot needs {1}'),
    ('gave up', r'(\d{1,6}) failed or unfinished loads of this commit;.*', '{0} failed or unfinished loads of this commit'),
    ('incompatible', r'its content needs compatibility (\d{1,6}), this code supports (\d{1,6})',
     'needs compatibility {0}, this code supports {1}'),
    ('waiting', r'suppression version (\d{1,9}) is below (\d{1,9}),.*', "suppression version {0} is below the warehouse's {1}"),
    ('waiting', r'the blob suppression record has not been read', 'the suppression record has not been read'),
    ('older than loaded', r'commit depth (\d{1,9}) is below (\d{1,9}), the loaded commit ([0-9a-f]{7}) .*',
     'commit depth {0} is below {1}, the loaded commit {2}'),
    ('not comparable', r'commit depth (\d{1,9}) is that of the loaded commit ([0-9a-f]{7}), a different commit.*',
     'commit depth {0} is that of the loaded commit {1}, a different commit'),
    ('not comparable', r'its commit depth is unknown; the warehouse holds ([0-9a-f]{7}) at commit depth (\d{1,9}).*',
     'commit depth unknown; the warehouse holds {0} at depth {1}'),
)
_PHRASES = {'loaded': 'loaded', 'unreachable': 'the database did not answer', 'failed': 'the load failed',
            'unreadable': 'the snapshot cannot be read', 'incompatible': 'its content needs newer code',
            'waiting': 'waiting for the suppression record', 'schema behind': 'the database schema is behind',
            'gave up': 'too many failed loads of this commit',
            'older than loaded': 'a newer commit is loaded', 'not comparable': 'not comparable with the loaded commit'}
_ERRORS = ('unreachable', 'failed', 'unreadable')   # details that come from an exception (`_describe`)


def _iso(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def _note(**fields):
    global _view
    with _view_lock:
        _view = {**_view, **fields}


def safe_detail(status, detail, phrase=None):
    """A short detail for /api/version that cannot carry a connection string, a server, database or user name, a SAS
    URL or a driver's message: one of our own messages rebuilt from its numbers, or for an exception its class name
    and a fixed phrase. None when there is nothing to say."""
    detail = '' if detail is None else str(detail)
    for st, pattern, out in _SAFE_DETAILS:
        m = re.fullmatch(pattern, detail, flags=re.S) if st == status else None
        if m:
            return out.format(*m.groups())[:DETAIL_MAX]
    phrase = phrase or _PHRASES.get(status)
    if status in _ERRORS:
        cls = detail.split(':', 1)[0].strip() if ':' in detail else ''
        return f'{cls}: {phrase}' if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,59}', cls) else phrase
    return phrase if detail else None


def key_label(key):
    """A load key as /api/version shows it: '<snapshot digest, 12> s<suppression version>', 'deployed s<N>' or
    'startup'; anything else 'other'."""
    if key == 'startup':
        return key
    if isinstance(key, tuple) and len(key) == 2 and type(key[1]) is int and isinstance(key[0], str):
        if key[0] == 'deployed':
            return f'deployed s{key[1]}'
        if re.fullmatch(r'[0-9a-f]{64}', key[0]):
            return f'{key[0][:12]} s{key[1]}'
    return 'other'


def _snapshot_commit(path):
    try:
        sha = read_header(path)['git_sha']
    except Exception:  # noqa: BLE001 - an unreadable snapshot has no commit to report
        return None
    return sha if isinstance(sha, str) and re.fullmatch(r'[0-9a-f]{40}', sha) else None


def _record_outcome(status, detail, path, label, phrase=None, fallback=None):
    _note(last={'status': status if status in FINAL + RETRIED + ('busy', 'failed') else 'failed',
                'detail': safe_detail(status, detail, phrase), 'commit': _snapshot_commit(path), 'key': label,
                'at': _iso(time.time()), 'fallback': _safe_fallback(fallback)})


def _safe_fallback(fallback):
    if not isinstance(fallback, dict):
        return None
    return {'from': str(fallback.get('from'))[:40], 'status': fallback.get('status') if fallback.get('status') in UNUSABLE
            else None}


def note_handoff(reason, snapshot=None, error=None):
    """Record why the hand-off (app/reconcile.py, _warehouse) or `apply_published` did not start a load: one of
    HANDOFF_REASONS, which snapshot it considered ('published' or 'deployed'), and for 'error' the exception's class.
    `since` is when this reason was first given in a row."""
    reason = reason if reason in HANDOFF_REASONS else 'error'
    snapshot = snapshot if snapshot in ('published', 'deployed') else None
    error = error if error and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,59}', error) else None
    with _view_lock:
        old = _view['handoff']
    if old and (old['reason'], old['snapshot'], old.get('error')) == (reason, snapshot, error):
        return
    entry = {'reason': reason, 'snapshot': snapshot, 'since': _iso(time.time())}
    if error:
        entry['error'] = error
    _note(handoff=entry)


def status():
    """This process's warehouse load, for /api/version. {"configured": false} when this process does not load the
    warehouse (no connection setting, or not enabled: every local run). Otherwise:

    - configured: true;
    - path: 'startup' (the shipped snapshot, by the startup thread) or 'store' (reconciliation hands it the newer of
      the shipped and the published snapshot), or null before either was chosen;
    - handoff: why the last hand-off since the last load started did not start one, or null: {reason (one of
      HANDOFF_REASONS; 'published unusable': the published snapshot ended unreadable or incompatible and the deployed
      one cannot replace it, being absent or not newer than a successful load), snapshot ('published', 'deployed' or
      null), since (UTC ISO, when this reason was first given in a row), error (the exception's class name, for reason 'error' only)};
    - last: the last load attempt's outcome, or null: {status (autoload's: loaded, already loaded, busy, schema
      behind, incompatible, gave up, older than loaded, not comparable, unreachable, waiting, unreadable, failed),
      detail (at most DETAIL_MAX
      characters, see `safe_detail`; may be null), commit (the snapshot's git commit, or null), key (`key_label`),
      at (UTC ISO), fallback (null, or {from, status} when this was the deployed snapshot handed because the published
      one `from` ended `status`, unreadable or incompatible)};
    - running: {since (UTC ISO), key, fallback (as in last)} while a load runs, else null;
    - retry: {key, next_at (UTC ISO), delay_s} while a failed attempt waits to be tried again, else null.

    Never a connection string, server, database or user name, SAS URL or driver message."""
    if not _settings['url']:
        return {'configured': False}
    with _view_lock:
        view = _view
    return {'configured': True, **view}
