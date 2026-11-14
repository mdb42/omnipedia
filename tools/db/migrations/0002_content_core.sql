-- 0002: the content core of the warehouse (docs/db-schema-draft.md, "Schema to build first").
--
-- Pages, their former routes, their git history, their sections, tags and links, all derived from the
-- Markdown in git by tools/db/load.py, plus the bookkeeping the loader needs:
--   meta.table_class   the authority class of every table (decision 1);
--   meta.load          one row per load attempt, failed ones included (decision 4);
--   stage.*            where a load is parsed and validated before it touches content.* (decision 4).
--
-- Conventions used throughout:
--   * Constraints are named (PK_, UQ_, FK_, CK_, DF_, IX_). Unnamed constraints get generated names such as
--     PK__page__3213E83F0B1C, which differ between databases and make later migrations harder to write.
--   * Times are UTC from SYSUTCDATETIME(). datetime2(0) keeps whole seconds; git dates use datetimeoffset(0)
--     so the author's own UTC offset is kept as git recorded it.
--   * Text that can hold any language is nvarchar (UTF-16); identifiers we control (slugs, sections, SHAs)
--     are varchar or char, which take half the space.
--   * No ON DELETE CASCADE anywhere: pages are retired, never deleted (decision 5), so a DELETE that would
--     cascade is a bug we want to see as an error.
--
-- migrate.py runs the whole file in one transaction, so it applies completely or not at all. Batches are
-- separated by GO because CREATE SCHEMA must be the only statement in its batch.

CREATE SCHEMA content;
GO
CREATE SCHEMA stage;
GO

------------------------------------------------------------------------------------------------------------
-- meta
------------------------------------------------------------------------------------------------------------

-- Decision 1. The loader reads this before it writes anything and refuses to touch a table that is
-- missing here or classed 'authoritative'. sysname is SQL Server's type for object names (nvarchar(128)).
CREATE TABLE meta.table_class (
    schema_name  sysname       NOT NULL,
    table_name   sysname       NOT NULL,
    authority    varchar(13)   NOT NULL,
    note         nvarchar(400) NULL,
    CONSTRAINT PK_table_class PRIMARY KEY (schema_name, table_name),
    CONSTRAINT CK_table_class_authority CHECK (authority IN ('derived', 'imported', 'authoritative'))
);

-- One row per load attempt. The loader inserts the row as 'running' and commits it before doing any work,
-- so a load that crashes still leaves a trace; it then ends as 'succeeded' or 'failed' (with the error).
CREATE TABLE meta.[load] (                       -- LOAD is a reserved word, so the name is bracketed
    load_id         int            IDENTITY(1, 1) NOT NULL,
    git_sha         char(40)       NOT NULL,
    parser_version  varchar(64)    NOT NULL,
    started_at      datetime2(0)   NOT NULL CONSTRAINT DF_load_started_at DEFAULT SYSUTCDATETIME(),
    finished_at     datetime2(0)   NULL,
    status          varchar(9)     NOT NULL CONSTRAINT DF_load_status DEFAULT 'running',
    pages_seen      int            NULL,
    pages_changed   int            NULL,
    pages_retired   int            NULL,
    error           nvarchar(max)  NULL,
    CONSTRAINT PK_load PRIMARY KEY (load_id),
    CONSTRAINT CK_load_status CHECK (status IN ('running', 'succeeded', 'failed')),
    -- LIKE with a character class: no character outside 0-9 and a-f. Together with char(40) this
    -- accepts exactly a full lowercase hex SHA-1.
    CONSTRAINT CK_load_git_sha CHECK (git_sha NOT LIKE '%[^0-9a-f]%'),
    CONSTRAINT CK_load_finished CHECK (status = 'running' OR finished_at IS NOT NULL)
);

------------------------------------------------------------------------------------------------------------
-- content
------------------------------------------------------------------------------------------------------------

-- One row per page that has ever existed. page_id is the join key; page_uid is the permanent identity from
-- app/content/pages.lock.json (decision 2), so a rebuilt database gives the same page the same uid even
-- though page_id may differ. Slugs are unique across the wiki and the library (a site rule), so slug is
-- unique on its own, and (section, slug) is unique as well.
CREATE TABLE content.page (
    page_id              int               IDENTITY(1, 1) NOT NULL,
    page_uid             uniqueidentifier  NOT NULL,
    section              varchar(10)       NOT NULL,
    slug                 varchar(200)      NOT NULL,
    type                 varchar(10)       NOT NULL,
    title                nvarchar(300)     NOT NULL,
    summary              nvarchar(2000)    NULL,
    topic_page_id        int               NULL,
    course               varchar(50)       NULL,
    sort_order           int               NULL,       -- the `order:` key of a library topic page
    note_date            date              NULL,       -- `date:` of a reading note
    authors_text         nvarchar(1000)    NULL,       -- `authors:` as written (decision 15)
    source_url           nvarchar(2000)    NULL,       -- never part of a key (decision 12)
    word_count           int               NOT NULL,
    publication_status   varchar(7)        NOT NULL CONSTRAINT DF_page_status DEFAULT 'active',
    current_revision_id  bigint            NULL,       -- foreign key added below, after page_revision
    content_sha256       binary(32)        NOT NULL,   -- SHA-256 of the file's bytes as committed
    first_load_id        int               NOT NULL,   -- the load that created the row
    last_load_id         int               NOT NULL,   -- the last load that changed the row
    CONSTRAINT PK_page PRIMARY KEY (page_id),
    CONSTRAINT UQ_page_uid UNIQUE (page_uid),
    CONSTRAINT UQ_page_slug UNIQUE (slug),
    CONSTRAINT UQ_page_section_slug UNIQUE (section, slug),
    CONSTRAINT CK_page_section CHECK (section IN ('wiki', 'library')),
    CONSTRAINT CK_page_slug CHECK (slug <> '' AND slug NOT LIKE '%[^a-z0-9-]%'),
    CONSTRAINT CK_page_type CHECK (type IN ('article', 'topic')),
    CONSTRAINT CK_page_status CHECK (publication_status IN ('active', 'retired')),
    CONSTRAINT CK_page_word_count CHECK (word_count >= 0),
    CONSTRAINT FK_page_topic FOREIGN KEY (topic_page_id) REFERENCES content.page (page_id),
    CONSTRAINT FK_page_first_load FOREIGN KEY (first_load_id) REFERENCES meta.[load] (load_id),
    CONSTRAINT FK_page_last_load FOREIGN KEY (last_load_id) REFERENCES meta.[load] (load_id)
);

-- Former routes of a page (a renamed slug, a move between sections, the old /research/ prefix), so old
-- URLs in the review ledger or elsewhere still find their page. nvarchar(400) is 800 bytes, under the
-- 1,700-byte limit for a nonclustered index key, so it can carry the UNIQUE constraint (decision 12).
CREATE TABLE content.page_alias (
    alias_id    int            IDENTITY(1, 1) NOT NULL,
    page_id     int            NOT NULL,
    old_route   nvarchar(400)  NOT NULL,
    created_at  datetime2(0)   NOT NULL CONSTRAINT DF_page_alias_created_at DEFAULT SYSUTCDATETIME(),
    CONSTRAINT PK_page_alias PRIMARY KEY (alias_id),
    CONSTRAINT UQ_page_alias_route UNIQUE (old_route),
    CONSTRAINT CK_page_alias_route CHECK (old_route LIKE '/%'),
    CONSTRAINT FK_page_alias_page FOREIGN KEY (page_id) REFERENCES content.page (page_id)
);

-- Decision 3: history comes from git. One row per commit that changed the page's file (following renames).
-- The commit's author is the account that committed, not necessarily the page's writer; the role
-- trailers say who wrote and who reviewed, once commits carry them. bigint because revisions only grow.
CREATE TABLE content.page_revision (
    revision_id     bigint             IDENTITY(1, 1) NOT NULL,
    page_id         int                NOT NULL,
    git_commit_sha  char(40)           NOT NULL,
    git_blob_sha    char(40)           NOT NULL,   -- `git show <blob>` gives the file's text at this commit
    source_path     nvarchar(400)      NOT NULL,   -- the file's path at this commit
    authored_at     datetimeoffset(0)  NOT NULL,
    committed_at    datetimeoffset(0)  NOT NULL,
    author_name     nvarchar(200)      NOT NULL,
    commit_message  nvarchar(max)      NOT NULL,
    written_by      nvarchar(400)      NULL,       -- Written-by: trailers, joined with '; '
    reviewed_by     nvarchar(400)      NULL,       -- Reviewed-by: trailers, joined with '; '
    content_sha256  binary(32)         NOT NULL,   -- SHA-256 of the blob, comparable with page.content_sha256
    CONSTRAINT PK_page_revision PRIMARY KEY (revision_id),
    CONSTRAINT UQ_page_revision_commit UNIQUE (page_id, git_commit_sha),
    CONSTRAINT CK_page_revision_shas CHECK (git_commit_sha NOT LIKE '%[^0-9a-f]%'
                                            AND git_blob_sha NOT LIKE '%[^0-9a-f]%'),
    CONSTRAINT FK_page_revision_page FOREIGN KEY (page_id) REFERENCES content.page (page_id)
);

-- "A page's history in order" is the common question, so the index leads with page_id and sorts by date.
CREATE INDEX IX_page_revision_page_committed ON content.page_revision (page_id, committed_at);

-- page and page_revision reference each other, so one of the two foreign keys has to come after both
-- tables exist.
ALTER TABLE content.page ADD CONSTRAINT FK_page_current_revision
    FOREIGN KEY (current_revision_id) REFERENCES content.page_revision (revision_id);

-- A page split at its h2 and h3 headings, as the site splits it for search and the API (app/wiki.py).
-- Ordinal 0 is the text before the first heading: it has no heading of its own, and level 1 stands for
-- the page title above it.
CREATE TABLE content.section (
    section_id  int            IDENTITY(1, 1) NOT NULL,
    page_id     int            NOT NULL,
    ordinal     smallint       NOT NULL,
    heading     nvarchar(500)  NULL,
    level       tinyint        NOT NULL,
    word_count  int            NOT NULL,
    CONSTRAINT PK_section PRIMARY KEY (section_id),
    -- This UNIQUE constraint is also the day-one (page_id, ordinal) index: SQL Server enforces a UNIQUE
    -- constraint with a unique index, so a separate CREATE INDEX would only duplicate it.
    CONSTRAINT UQ_section_page_ordinal UNIQUE (page_id, ordinal),
    -- Redundant as a key (section_id is already unique), but a composite foreign key must reference a
    -- unique set of columns. It lets content.link prove that a link's section belongs to the link's page.
    CONSTRAINT UQ_section_id_page UNIQUE (section_id, page_id),
    CONSTRAINT CK_section_shape CHECK ((ordinal = 0 AND heading IS NULL AND level = 1)
                                       OR (ordinal > 0 AND heading IS NOT NULL AND level IN (2, 3))),
    CONSTRAINT CK_section_word_count CHECK (word_count >= 0),
    CONSTRAINT FK_section_page FOREIGN KEY (page_id) REFERENCES content.page (page_id)
);

-- Tags are soft labels, flat by design (decision 15). The binary collation makes the name compare
-- byte for byte, so 'LLM judges' and 'llm judges' stay two tags, as they are two spellings on the site.
-- (The database's default collation is case-insensitive and would merge them, or reject the second.)
CREATE TABLE content.tag (
    tag_id  int            IDENTITY(1, 1) NOT NULL,
    name    nvarchar(100)  COLLATE Latin1_General_100_BIN2 NOT NULL,
    CONSTRAINT PK_tag PRIMARY KEY (tag_id),
    CONSTRAINT UQ_tag_name UNIQUE (name)
);

CREATE TABLE content.page_tag (
    page_id  int  NOT NULL,
    tag_id   int  NOT NULL,
    CONSTRAINT PK_page_tag PRIMARY KEY (page_id, tag_id),
    CONSTRAINT FK_page_tag_page FOREIGN KEY (page_id) REFERENCES content.page (page_id),
    CONSTRAINT FK_page_tag_tag FOREIGN KEY (tag_id) REFERENCES content.tag (tag_id)
);

-- [[target]] and [[target|anchor]] links, in the order they appear on the page (decision 11). raw_target
-- is the text between the brackets exactly as written; to_page_id is the active page it resolves to, or
-- NULL for a page not written yet (which the site shows as plain text). The loader re-resolves every link
-- on every load, so a link starts resolving as soon as its page appears.
CREATE TABLE content.link (
    link_id          int            IDENTITY(1, 1) NOT NULL,
    from_page_id     int            NOT NULL,
    from_section_id  int            NOT NULL,
    ordinal          int            NOT NULL,
    raw_target       nvarchar(400)  NOT NULL,
    to_page_id       int            NULL,
    anchor_text      nvarchar(1000) NULL,          -- NULL when the link shows the target's title
    CONSTRAINT PK_link PRIMARY KEY (link_id),
    -- The natural key, and the day-one "links from a page" index.
    CONSTRAINT UQ_link_from_ordinal UNIQUE (from_page_id, ordinal),
    CONSTRAINT CK_link_ordinal CHECK (ordinal > 0),
    CONSTRAINT FK_link_from_page FOREIGN KEY (from_page_id) REFERENCES content.page (page_id),
    CONSTRAINT FK_link_from_section FOREIGN KEY (from_section_id, from_page_id)
        REFERENCES content.section (section_id, page_id),
    CONSTRAINT FK_link_to_page FOREIGN KEY (to_page_id) REFERENCES content.page (page_id)
);

-- The day-one "links to a page" index (backlinks). The filter leaves out unresolved links, which never
-- answer "what links here", so the index stays smaller.
CREATE INDEX IX_link_to_page ON content.link (to_page_id) WHERE to_page_id IS NOT NULL;

------------------------------------------------------------------------------------------------------------
-- stage: scratch space for one load (decision 4)
------------------------------------------------------------------------------------------------------------
-- The loader parses the repository into these tables, keyed by load_id, validates the result, and only
-- then reconciles content.* from them in one short transaction. Each load clears the rows of earlier
-- loads, so at most one load's rows remain (handy for inspecting a failed load). Pages are keyed by
-- page_uid here, because page_id does not exist yet for a new page. Few constraints: validation happens
-- in the loader and in the constraints of content.*.

CREATE TABLE stage.page (
    load_id           int               NOT NULL,
    page_uid          uniqueidentifier  NOT NULL,
    section           varchar(10)       NOT NULL,
    slug              varchar(200)      NOT NULL,
    type              varchar(10)       NOT NULL,
    title             nvarchar(300)     NOT NULL,
    summary           nvarchar(2000)    NULL,
    topic_slug        varchar(200)      NULL,
    course            varchar(50)       NULL,
    sort_order        int               NULL,
    note_date         date              NULL,
    authors_text      nvarchar(1000)    NULL,
    source_url        nvarchar(2000)    NULL,
    word_count        int               NOT NULL,
    content_sha256    binary(32)        NOT NULL,
    head_commit_sha   char(40)          NOT NULL,      -- the last commit that changed the file
    CONSTRAINT PK_stage_page PRIMARY KEY (load_id, page_uid),
    CONSTRAINT UQ_stage_page_slug UNIQUE (load_id, slug)
);

CREATE TABLE stage.page_tag (
    load_id   int               NOT NULL,
    page_uid  uniqueidentifier  NOT NULL,
    tag_name  nvarchar(100)     COLLATE Latin1_General_100_BIN2 NOT NULL,
    CONSTRAINT PK_stage_page_tag PRIMARY KEY (load_id, page_uid, tag_name)
);

CREATE TABLE stage.section (
    load_id     int               NOT NULL,
    page_uid    uniqueidentifier  NOT NULL,
    ordinal     smallint          NOT NULL,
    heading     nvarchar(500)     NULL,
    level       tinyint           NOT NULL,
    word_count  int               NOT NULL,
    CONSTRAINT PK_stage_section PRIMARY KEY (load_id, page_uid, ordinal)
);

CREATE TABLE stage.link (
    load_id          int               NOT NULL,
    page_uid         uniqueidentifier  NOT NULL,
    ordinal          int               NOT NULL,
    section_ordinal  smallint          NOT NULL,
    raw_target       nvarchar(400)     NOT NULL,
    anchor_text      nvarchar(1000)    NULL,
    CONSTRAINT PK_stage_link PRIMARY KEY (load_id, page_uid, ordinal)
);

CREATE TABLE stage.page_revision (
    load_id         int                NOT NULL,
    page_uid        uniqueidentifier   NOT NULL,
    git_commit_sha  char(40)           NOT NULL,
    git_blob_sha    char(40)           NOT NULL,
    source_path     nvarchar(400)      NOT NULL,
    authored_at     datetimeoffset(0)  NOT NULL,
    committed_at    datetimeoffset(0)  NOT NULL,
    author_name     nvarchar(200)      NOT NULL,
    commit_message  nvarchar(max)      NOT NULL,
    written_by      nvarchar(400)      NULL,
    reviewed_by     nvarchar(400)      NULL,
    content_sha256  binary(32)         NOT NULL,
    CONSTRAINT PK_stage_page_revision PRIMARY KEY (load_id, page_uid, git_commit_sha)
);

CREATE TABLE stage.page_alias (
    load_id    int               NOT NULL,
    old_route  nvarchar(400)     NOT NULL,
    page_uid   uniqueidentifier  NOT NULL,
    CONSTRAINT PK_stage_page_alias PRIMARY KEY (load_id, old_route)
);

------------------------------------------------------------------------------------------------------------
-- Authority classes for every table above (decision 1)
------------------------------------------------------------------------------------------------------------
-- meta.load is the loader's own log: it appends to it but never reconciles it, so it is authoritative
-- (the loader's guard covers only the tables it reconciles). meta.schema_migrations is written only by
-- migrate.py. The stage tables are rebuilt by every load, so they count as derived.

INSERT INTO meta.table_class (schema_name, table_name, authority, note) VALUES
    ('meta',    'schema_migrations', 'authoritative', N'written by tools/db/migrate.py'),
    ('meta',    'table_class',       'authoritative', N'written by migrations'),
    ('meta',    'load',              'authoritative', N'log of load attempts, appended by tools/db/load.py'),
    ('content', 'page',              'derived',       N'tools/db/load.py, from app/content and pages.lock.json'),
    ('content', 'page_alias',        'derived',       N'tools/db/load.py, from SLUG_ALIASES and file history'),
    ('content', 'page_revision',     'derived',       N'tools/db/load.py, from git log --follow'),
    ('content', 'section',           'derived',       N'tools/db/load.py'),
    ('content', 'tag',               'derived',       N'tools/db/load.py'),
    ('content', 'page_tag',          'derived',       N'tools/db/load.py'),
    ('content', 'link',              'derived',       N'tools/db/load.py'),
    ('stage',   'page',              'derived',       N'scratch for one load'),
    ('stage',   'page_tag',          'derived',       N'scratch for one load'),
    ('stage',   'section',           'derived',       N'scratch for one load'),
    ('stage',   'link',              'derived',       N'scratch for one load'),
    ('stage',   'page_revision',     'derived',       N'scratch for one load'),
    ('stage',   'page_alias',        'derived',       N'scratch for one load');
