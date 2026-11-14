-- 0004: the bibliography (docs/db-schema-draft.md, decisions 12 and 15; bib.work_note stays deferred).
--
-- Every work the site's pages cite, and every entry of every page's References section, as the site's own
-- module builds them (app/bibliography.py; tools/db/load.py calls it on the same pages it loads), so these
-- tables hold what /bibliography shows: the same works under the same public ids, the same citations.
--
--   bib.work              one row per work; work_key is its public id (/bibliography/<id>), fixed by the
--                         committed lock file app/content/bibliography/ids.lock.json
--   bib.work_author       its authors, as ordered strings (decision 15)
--   bib.work_url          its URLs, with surrogate keys and a hash for lookups (decision 12)
--   bib.work_alias        former ids that redirect to a current one
--   bib.citation          each References entry of each page: a citation of a work, or a note about the list
--   bib.citation_locator  the chapters, sections or pages an entry points to, one row each
--   bib.note_source       the source of each page that has one, in the keys the module matches notes by
--   bib.reading_queue     (view) works cited by two or more active pages that we have no note on
--
-- All derived, rebuilt on every load. A work that is no longer cited is retired, like a page, so its public
-- id keeps a row; everything else is reconciled like content.link.

CREATE SCHEMA bib;
GO

------------------------------------------------------------------------------------------------------------
-- Works
------------------------------------------------------------------------------------------------------------

-- The module's record of a work: the fields it settled on from all the entries that cite the work (the
-- most common value of each). work_key is varchar because ids are built from [a-z0-9-] only. Free text is
-- nvarchar; none of it is part of a key (decision 12). page_range is the module's `pages` field, renamed
-- so it is not confused with the site's pages.
CREATE TABLE bib.work (
    work_id             int             IDENTITY(1, 1) NOT NULL,
    work_key            varchar(200)    NOT NULL,
    title               nvarchar(1000)  NOT NULL,      -- '' when the parser found none
    year                smallint        NULL,          -- NULL for n.d.
    container           nvarchar(1000)  NULL,          -- journal, proceedings, book, site
    container_type      varchar(20)     NULL,          -- journal, proceedings, book, website, ...
    volume              nvarchar(100)   NULL,
    issue               nvarchar(100)   NULL,
    page_range          nvarchar(100)   NULL,
    edition             nvarchar(100)   NULL,
    doi                 nvarchar(300)   NULL,          -- lowercased by the parser
    arxiv               varchar(20)     NULL,          -- e.g. 2212.08073, without a version
    et_al               bit             NOT NULL,
    verification        varchar(12)     NOT NULL,      -- 'unverified' until records are checked (M3)
    publication_status  varchar(7)      NOT NULL CONSTRAINT DF_work_status DEFAULT 'active',
    first_load_id       int             NOT NULL,
    last_load_id        int             NOT NULL,
    CONSTRAINT PK_work PRIMARY KEY (work_id),
    CONSTRAINT UQ_work_key UNIQUE (work_key),
    CONSTRAINT CK_work_key CHECK (work_key <> '' AND work_key NOT LIKE '%[^a-z0-9-]%'),
    CONSTRAINT CK_work_status CHECK (publication_status IN ('active', 'retired')),
    CONSTRAINT FK_work_first_load FOREIGN KEY (first_load_id) REFERENCES meta.[load] (load_id),
    CONSTRAINT FK_work_last_load FOREIGN KEY (last_load_id) REFERENCES meta.[load] (load_id)
);

-- Authors in the order the work lists them, as written (decision 15: no author entity, no name parsing).
-- The natural key (work_id, ordinal) is the primary key: there is nothing else to identify a row by.
CREATE TABLE bib.work_author (
    work_id  int            NOT NULL,
    ordinal  smallint       NOT NULL,
    author   nvarchar(400)  NOT NULL,
    CONSTRAINT PK_work_author PRIMARY KEY (work_id, ordinal),
    CONSTRAINT CK_work_author_ordinal CHECK (ordinal > 0),
    CONSTRAINT FK_work_author_work FOREIGN KEY (work_id) REFERENCES bib.work (work_id)
);

-- A URL can pass the 1,700-byte limit of an index key (nvarchar(2000) is up to 4,000 bytes), so it is never
-- a key itself (decision 12). Lookups go through url_sha256 instead: SHA-256 of the URL as UTF-8, computed
-- by the loader. norm_url_sha256 is the hash of the URL as app/bibliography.py normalizes it for matching
-- (no scheme, www, query, fragment, index.html or trailing slash); bib.reading_queue matches notes by it.
CREATE TABLE bib.work_url (
    work_url_id      int             IDENTITY(1, 1) NOT NULL,
    work_id          int             NOT NULL,
    ordinal          smallint        NOT NULL,
    url              nvarchar(2000)  NOT NULL,
    url_sha256       binary(32)      NOT NULL,
    norm_url_sha256  binary(32)      NOT NULL,
    CONSTRAINT PK_work_url PRIMARY KEY (work_url_id),
    CONSTRAINT UQ_work_url_work_ordinal UNIQUE (work_id, ordinal),
    CONSTRAINT CK_work_url_ordinal CHECK (ordinal > 0),
    CONSTRAINT FK_work_url_work FOREIGN KEY (work_id) REFERENCES bib.work (work_id)
);

-- "Which work has this URL?" Not unique: two works can share a site's front page.
CREATE INDEX IX_work_url_sha256 ON bib.work_url (url_sha256);
CREATE INDEX IX_work_url_norm_sha256 ON bib.work_url (norm_url_sha256);

-- Former public ids (from the lock's "retired" map and from merged works) and the work each now names.
CREATE TABLE bib.work_alias (
    work_alias_id  int           IDENTITY(1, 1) NOT NULL,
    old_key        varchar(200)  NOT NULL,
    work_id        int           NOT NULL,
    CONSTRAINT PK_work_alias PRIMARY KEY (work_alias_id),
    CONSTRAINT UQ_work_alias_old_key UNIQUE (old_key),
    CONSTRAINT FK_work_alias_work FOREIGN KEY (work_id) REFERENCES bib.work (work_id)
);

------------------------------------------------------------------------------------------------------------
-- Citations
------------------------------------------------------------------------------------------------------------

-- Every entry of a page's References section, in page order (ordinal 1, 2, ...). Most cite a work
-- (work_id set); is_note marks entries that describe the list instead ("Code for this article: ..."),
-- which cite nothing. An entry the parser failed on keeps its text, with work_id NULL and the error in
-- parse_error, as the site shows it as plain text. read_status is what the entry itself says about our
-- reading of the source ('not read', 'abstract only', 'secondary'), NULL when it says nothing.
-- entry_text is the Markdown as written (continuation lines joined); body_line is where it starts, counted
-- from 1 at the first line after the frontmatter, as the module counts.
CREATE TABLE bib.citation (
    citation_id  int             IDENTITY(1, 1) NOT NULL,
    page_id      int             NOT NULL,
    ordinal      int             NOT NULL,
    work_id      int             NULL,
    entry_text   nvarchar(4000)  NOT NULL,
    read_status  varchar(20)     NULL,
    is_note      bit             NOT NULL,
    parse_error  nvarchar(1000)  NULL,
    subsection   nvarchar(500)   NULL,             -- a heading below References that groups entries
    body_line    int             NOT NULL,
    CONSTRAINT PK_citation PRIMARY KEY (citation_id),
    CONSTRAINT UQ_citation_page_ordinal UNIQUE (page_id, ordinal),
    CONSTRAINT CK_citation_ordinal CHECK (ordinal > 0),
    -- A note cites no work. (A reference the parser failed on cites none either, so the converse is not
    -- required.)
    CONSTRAINT CK_citation_note CHECK (is_note = 0 OR work_id IS NULL),
    CONSTRAINT CK_citation_read_status CHECK (read_status IN ('not read', 'abstract only', 'secondary')),
    CONSTRAINT FK_citation_page FOREIGN KEY (page_id) REFERENCES content.page (page_id),
    CONSTRAINT FK_citation_work FOREIGN KEY (work_id) REFERENCES bib.work (work_id)
);

-- "Who cites this work?" Filtered: notes have no work.
CREATE INDEX IX_citation_work ON bib.citation (work_id) WHERE work_id IS NOT NULL;

-- The locators of one entry ("Chapter 3; §3.1 and 3.2" is two), in the order written. A locator is free
-- text, so the key is a surrogate plus (citation_id, ordinal), never the text (decision 12).
CREATE TABLE bib.citation_locator (
    citation_locator_id  int            IDENTITY(1, 1) NOT NULL,
    citation_id          int            NOT NULL,
    ordinal              smallint       NOT NULL,
    locator              nvarchar(400)  NOT NULL,
    CONSTRAINT PK_citation_locator PRIMARY KEY (citation_locator_id),
    CONSTRAINT UQ_citation_locator_ordinal UNIQUE (citation_id, ordinal),
    CONSTRAINT CK_citation_locator_ordinal CHECK (ordinal > 0),
    CONSTRAINT FK_citation_locator_citation FOREIGN KEY (citation_id) REFERENCES bib.citation (citation_id)
);

-- The `source:` of each page that has one (reading notes, mostly), in the three keys app/bibliography.py
-- matches a work to "our notes" by: the normalized URL, an arXiv id, a DOI. This is not the deferred
-- bib.work_note mapping (nothing here can be corrected by hand); it only lets SQL reproduce the module's
-- match. source_url stays on content.page.
CREATE TABLE bib.note_source (
    page_id          int           NOT NULL,
    norm_url_sha256  binary(32)    NOT NULL,
    arxiv            varchar(20)   NULL,
    doi              nvarchar(300) NULL,
    CONSTRAINT PK_note_source PRIMARY KEY (page_id),
    CONSTRAINT FK_note_source_page FOREIGN KEY (page_id) REFERENCES content.page (page_id)
);

CREATE INDEX IX_note_source_norm_url ON bib.note_source (norm_url_sha256);
GO

------------------------------------------------------------------------------------------------------------
-- bib.reading_queue
------------------------------------------------------------------------------------------------------------
-- Works cited by two or more active pages that no active page of ours is a note on: the papers most worth
-- reading next. "A note on the work" is the module's own rule (Bibliography._match_notes): a page whose
-- source has the same normalized URL as one of the work's URLs, or the same arXiv id, or the same DOI. The
-- comparisons use a binary collation, because the module compares Python strings exactly and the database's
-- default collation would ignore case.
--
-- CREATE VIEW must be the only statement in its batch, hence the GO above. A view stores no rows: the
-- query runs each time the view is read, so it is never out of step with the tables.
CREATE VIEW bib.reading_queue AS
SELECT w.work_id,
       w.work_key,
       w.title,
       w.year,
       COUNT(DISTINCT c.page_id) AS citing_pages
FROM   bib.work AS w
JOIN   bib.citation AS c ON c.work_id = w.work_id
JOIN   content.page AS p ON p.page_id = c.page_id AND p.publication_status = 'active'
WHERE  w.publication_status = 'active'
  AND  NOT EXISTS (
           SELECT 1
           FROM   bib.note_source AS n
           JOIN   content.page AS np ON np.page_id = n.page_id AND np.publication_status = 'active'
           WHERE  EXISTS (SELECT 1 FROM bib.work_url AS u
                          WHERE u.work_id = w.work_id AND u.norm_url_sha256 = n.norm_url_sha256)
              OR  n.arxiv = w.arxiv COLLATE Latin1_General_100_BIN2
              OR  n.doi = w.doi COLLATE Latin1_General_100_BIN2)
GROUP BY w.work_id, w.work_key, w.title, w.year
HAVING COUNT(DISTINCT c.page_id) >= 2;
GO

------------------------------------------------------------------------------------------------------------
-- stage: one load's bibliography, keyed by load_id; works by work_key and pages by page_uid
------------------------------------------------------------------------------------------------------------

CREATE TABLE stage.work (
    load_id         int             NOT NULL,
    work_key        varchar(200)    NOT NULL,
    title           nvarchar(1000)  NOT NULL,
    year            smallint        NULL,
    container       nvarchar(1000)  NULL,
    container_type  varchar(20)     NULL,
    volume          nvarchar(100)   NULL,
    issue           nvarchar(100)   NULL,
    page_range      nvarchar(100)   NULL,
    edition         nvarchar(100)   NULL,
    doi             nvarchar(300)   NULL,
    arxiv           varchar(20)     NULL,
    et_al           bit             NOT NULL,
    verification    varchar(12)     NOT NULL,
    CONSTRAINT PK_stage_work PRIMARY KEY (load_id, work_key)
);

CREATE TABLE stage.work_author (
    load_id   int            NOT NULL,
    work_key  varchar(200)   NOT NULL,
    ordinal   smallint       NOT NULL,
    author    nvarchar(400)  NOT NULL,
    CONSTRAINT PK_stage_work_author PRIMARY KEY (load_id, work_key, ordinal)
);

CREATE TABLE stage.work_url (
    load_id          int             NOT NULL,
    work_key         varchar(200)    NOT NULL,
    ordinal          smallint        NOT NULL,
    url              nvarchar(2000)  NOT NULL,
    url_sha256       binary(32)      NOT NULL,
    norm_url_sha256  binary(32)      NOT NULL,
    CONSTRAINT PK_stage_work_url PRIMARY KEY (load_id, work_key, ordinal)
);

CREATE TABLE stage.work_alias (
    load_id   int           NOT NULL,
    old_key   varchar(200)  NOT NULL,
    work_key  varchar(200)  NOT NULL,
    CONSTRAINT PK_stage_work_alias PRIMARY KEY (load_id, old_key)
);

CREATE TABLE stage.citation (
    load_id      int               NOT NULL,
    page_uid     uniqueidentifier  NOT NULL,
    ordinal      int               NOT NULL,
    work_key     varchar(200)      NULL,
    entry_text   nvarchar(4000)    NOT NULL,
    read_status  varchar(20)       NULL,
    is_note      bit               NOT NULL,
    parse_error  nvarchar(1000)    NULL,
    subsection   nvarchar(500)     NULL,
    body_line    int               NOT NULL,
    CONSTRAINT PK_stage_citation PRIMARY KEY (load_id, page_uid, ordinal)
);

CREATE TABLE stage.citation_locator (
    load_id           int               NOT NULL,
    page_uid          uniqueidentifier  NOT NULL,
    citation_ordinal  int               NOT NULL,
    ordinal           smallint          NOT NULL,
    locator           nvarchar(400)     NOT NULL,
    CONSTRAINT PK_stage_citation_locator PRIMARY KEY (load_id, page_uid, citation_ordinal, ordinal)
);

CREATE TABLE stage.note_source (
    load_id          int               NOT NULL,
    page_uid         uniqueidentifier  NOT NULL,
    norm_url_sha256  binary(32)        NOT NULL,
    arxiv            varchar(20)       NULL,
    doi              nvarchar(300)     NULL,
    CONSTRAINT PK_stage_note_source PRIMARY KEY (load_id, page_uid)
);

INSERT INTO meta.table_class (schema_name, table_name, authority, note) VALUES
    ('bib',   'work',             'derived', N'tools/db/load.py, from app/bibliography.py and ids.lock.json'),
    ('bib',   'work_author',      'derived', N'tools/db/load.py, from app/bibliography.py'),
    ('bib',   'work_url',         'derived', N'tools/db/load.py, from app/bibliography.py'),
    ('bib',   'work_alias',       'derived', N'tools/db/load.py, from ids.lock.json and overrides.json'),
    ('bib',   'citation',         'derived', N'tools/db/load.py, from each page''s References section'),
    ('bib',   'citation_locator', 'derived', N'tools/db/load.py, from each References entry'),
    ('bib',   'note_source',      'derived', N'tools/db/load.py, from the source: of each page'),
    ('stage', 'work',             'derived', N'scratch for one load'),
    ('stage', 'work_author',      'derived', N'scratch for one load'),
    ('stage', 'work_url',         'derived', N'scratch for one load'),
    ('stage', 'work_alias',       'derived', N'scratch for one load'),
    ('stage', 'citation',         'derived', N'scratch for one load'),
    ('stage', 'citation_locator', 'derived', N'scratch for one load'),
    ('stage', 'note_source',      'derived', N'scratch for one load');
