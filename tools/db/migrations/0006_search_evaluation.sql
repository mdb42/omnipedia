-- 0006: search evaluation (docs/db-schema-draft.md, decisions 8 and 9).
--
-- The search evaluation in tools/search/ (see tools/search/eval/README.md) as tables, so a ranking change
-- can be measured in SQL and every number stays tied to what produced it:
--
--   search.query          one row per query of the three sets: 'known' (known_items.tsv), 'legacy'
--                         (../queries.tsv) and 'topical' (topical.tsv); imported
--   search.query_version  each wording of a query: its text and stated need, hashed; imported, never deleted
--   search.judgment_set   one row per judge and protocol (judgment-sets.tsv); imported
--   search.judgment       one graded judgment (0-3) of one page for one query version, from qrels.tsv, with
--                         the judge's reason from the judging notes where one is given; imported
--   search.run            one ranker run over the queries, tied to a corpus load, a code commit and a
--                         configuration; authoritative
--   search.run_query      each query a run ran, with the version it ran; authoritative
--   search.run_result     each page a run returned for a query, with its rank and score; authoritative
--   search.ndcg10         (view) nDCG@10 and J@10 per run, query and judgment set
--
-- Imported tables are reconciled by tools/db/load.py from files in git on every load, like review.ledger.
-- The run tables are authoritative (decision 1): they are database-native experiment records written only by
-- tools/db/record_run.py, and the loader refuses to touch them. That is why a query is retired, never
-- deleted, when it leaves its file, and why query versions are never deleted: runs reference both.

CREATE SCHEMA search;
GO

------------------------------------------------------------------------------------------------------------
-- Queries and their versions
------------------------------------------------------------------------------------------------------------

-- query_id is the code the files give each query ('T01', 'K042', 'L07'), used as the key itself: it is short,
-- we assign it, and it never changes for a query in known_items.tsv or topical.tsv. (Unlike a URL, decision 12,
-- it is safe as a key.) The legacy ids are made by position, as tools/search/eval/metrics.py makes them, so
-- inserting a line in queries.tsv would shift them; append to that file instead.
--
-- target_slug is a known item's target page as written (NULL for topical queries, which have none);
-- target_page_id is the page it names today, resolved on every load like review.ledger.page_id.
-- current_version_id is the wording the file holds now.
CREATE TABLE search.query (
    query_id            varchar(10)    NOT NULL,
    set_name            varchar(10)    NOT NULL,
    split               varchar(4)     NOT NULL,      -- 'tune' or 'held'
    section             varchar(10)    NULL,          -- the target's section (known, legacy) or the query's (topical)
    stratum             varchar(100)   NULL,          -- known items: the sampling stratum
    source              varchar(100)   NULL,          -- topical: where the query came from, e.g. 'thread:01'
    target_slug         varchar(200)   NULL,
    target_page_id      int            NULL,
    current_version_id  int            NULL,          -- foreign key added below, after query_version
    status              varchar(7)     NOT NULL CONSTRAINT DF_query_status DEFAULT 'active',
    first_load_id       int            NOT NULL,
    last_load_id        int            NOT NULL,
    CONSTRAINT PK_query PRIMARY KEY (query_id),
    CONSTRAINT CK_query_id CHECK (query_id <> '' AND query_id NOT LIKE '%[^A-Za-z0-9]%'),
    CONSTRAINT CK_query_set CHECK (set_name IN ('known', 'legacy', 'topical')),
    CONSTRAINT CK_query_split CHECK (split IN ('tune', 'held')),
    CONSTRAINT CK_query_section CHECK (section IN ('wiki', 'library')),
    -- T-SQL has no boolean type to compare, so "a target exactly when not topical" is spelled out.
    CONSTRAINT CK_query_target CHECK ((set_name = 'topical' AND target_slug IS NULL)
                                      OR (set_name <> 'topical' AND target_slug IS NOT NULL)),
    CONSTRAINT CK_query_status CHECK (status IN ('active', 'retired')),
    CONSTRAINT FK_query_target_page FOREIGN KEY (target_page_id) REFERENCES content.page (page_id),
    CONSTRAINT FK_query_first_load FOREIGN KEY (first_load_id) REFERENCES meta.[load] (load_id),
    CONSTRAINT FK_query_last_load FOREIGN KEY (last_load_id) REFERENCES meta.[load] (load_id)
);

-- Decision 8: a query's wording, hashed. definition_sha256 is SHA-256 (as UTF-8) of the text, a unit
-- separator (U+001F) and the need ('' when the query has none), computed by the loader. A new version is
-- added only when that hash is new for the query; returning to an earlier wording points the query back at
-- its old version. version counts 1, 2, ... per query.
CREATE TABLE search.query_version (
    query_version_id   int             IDENTITY(1, 1) NOT NULL,
    query_id           varchar(10)     NOT NULL,
    version            smallint        NOT NULL,
    query_text         nvarchar(1000)  NOT NULL,
    need               nvarchar(2000)  NULL,          -- the stated information need (topical queries)
    definition_sha256  binary(32)      NOT NULL,
    first_load_id      int             NOT NULL,
    CONSTRAINT PK_query_version PRIMARY KEY (query_version_id),
    CONSTRAINT UQ_query_version_number UNIQUE (query_id, version),
    CONSTRAINT UQ_query_version_definition UNIQUE (query_id, definition_sha256),
    -- For the composite foreign keys below, which prove that a version belongs to the query beside it.
    CONSTRAINT UQ_query_version_id_query UNIQUE (query_version_id, query_id),
    CONSTRAINT CK_query_version_number CHECK (version > 0),
    CONSTRAINT FK_query_version_query FOREIGN KEY (query_id) REFERENCES search.query (query_id),
    CONSTRAINT FK_query_version_first_load FOREIGN KEY (first_load_id) REFERENCES meta.[load] (load_id)
);

-- As with content.page and content.page_revision, one of the two foreign keys between these tables has to
-- wait until both exist. It is composite, so the current version must be one of the query's own.
ALTER TABLE search.query ADD CONSTRAINT FK_query_current_version
    FOREIGN KEY (current_version_id, query_id) REFERENCES search.query_version (query_version_id, query_id);

------------------------------------------------------------------------------------------------------------
-- Judgments
------------------------------------------------------------------------------------------------------------

-- One set per judge and protocol (decision 8), from tools/search/eval/judgment-sets.tsv, whose name is the
-- `judge` column of qrels.tsv: 'claude-sonnet-5-5-skim', 'claude-sonnet-5-5-full', later the owner's.
-- created is the judging date; a judgment's page revision is inferred from it.
CREATE TABLE search.judgment_set (
    judgment_set_id  int             IDENTITY(1, 1) NOT NULL,
    name             varchar(100)    NOT NULL,
    judge            nvarchar(200)   NOT NULL,        -- who judged: a model or a person
    protocol         nvarchar(2000)  NOT NULL,        -- how they judged
    created          date            NOT NULL,
    notes_path       nvarchar(400)   NULL,            -- the judging notes the reasons come from
    CONSTRAINT PK_judgment_set PRIMARY KEY (judgment_set_id),
    CONSTRAINT UQ_judgment_set_name UNIQUE (name),
    CONSTRAINT CK_judgment_set_name CHECK (name <> '' AND name NOT LIKE '%[^a-z0-9-]%')
);

-- One row of qrels.tsv: a grade for a page against one version of a query, in one set. The natural key is
-- the file's own (judge, qid, slug), so two sets judging the same page for the same query are two rows and
-- never overwrite each other, and a provisional set and its later adjudication can sit side by side.
--
-- query_version_id is the version current when the judgment was first loaded; it is never moved afterwards,
-- so changing a query's wording leaves the old judgments on the old version, where they belong (the view
-- below then finds no judgments for runs of the new wording until it is judged again).
--
-- page_slug is the slug as written; page_id the page it names today (NULL if none). judged_revision_id is
-- the page's revision current on the set's date: its last commit on or before that date, marked 'inferred'
-- like the review ledger's (decision 6), never guessed when there is none.
CREATE TABLE search.judgment (
    judgment_id         int             IDENTITY(1, 1) NOT NULL,
    judgment_set_id     int             NOT NULL,
    query_id            varchar(10)     NOT NULL,
    query_version_id    int             NOT NULL,
    page_slug           varchar(200)    NOT NULL,
    page_id             int             NULL,
    judged_revision_id  bigint          NULL,
    revision_match      varchar(12)     NULL,
    grade               tinyint         NOT NULL,
    reason              nvarchar(2000)  NULL,         -- from the set's judging notes, when they name this pair
    CONSTRAINT PK_judgment PRIMARY KEY (judgment_id),
    CONSTRAINT UQ_judgment_pair UNIQUE (judgment_set_id, query_id, page_slug),
    CONSTRAINT CK_judgment_grade CHECK (grade BETWEEN 0 AND 3),
    CONSTRAINT CK_judgment_match CHECK ((judged_revision_id IS NULL AND revision_match IS NULL)
                                        OR (judged_revision_id IS NOT NULL AND page_id IS NOT NULL
                                            AND revision_match IN ('content hash', 'inferred'))),
    CONSTRAINT FK_judgment_set FOREIGN KEY (judgment_set_id) REFERENCES search.judgment_set (judgment_set_id),
    CONSTRAINT FK_judgment_version FOREIGN KEY (query_version_id, query_id)
        REFERENCES search.query_version (query_version_id, query_id),
    CONSTRAINT FK_judgment_page FOREIGN KEY (page_id) REFERENCES content.page (page_id),
    CONSTRAINT FK_judgment_revision FOREIGN KEY (judged_revision_id) REFERENCES content.page_revision (revision_id)
);

-- A filtered unique index: at most one judgment per set, version and page, counting only resolved pages.
-- Two slugs that name the same page (an old one and its rename) would otherwise both match one result
-- and count its gain twice in nDCG; with this index the load fails instead.
CREATE UNIQUE INDEX UX_judgment_set_version_page ON search.judgment (judgment_set_id, query_version_id, page_id)
    WHERE page_id IS NOT NULL;

-- "The judgments of a query version", which the view asks for each run and set. INCLUDE stores the grade in
-- the index's leaf rows, so the view reads it without visiting the table.
CREATE INDEX IX_judgment_version ON search.judgment (query_version_id, judgment_set_id) INCLUDE (grade);

------------------------------------------------------------------------------------------------------------
-- Runs (authoritative)
------------------------------------------------------------------------------------------------------------

-- Decision 8: a run records what it ran on. load_id is the corpus (the pages of that load's commit, which
-- record_run.py checks are the pages the ranker read); code_sha the commit of the site code that ranked,
-- with code_dirty set if that code had uncommitted changes; config_json the ranker's name and settings, and
-- config_sha256 its hash (SHA-256 of the JSON as stored), so runs of one configuration can be grouped.
-- Like meta.[load], a run is inserted as 'running' and committed first, so a crash leaves a trace.
CREATE TABLE search.run (
    run_id          int             IDENTITY(1, 1) NOT NULL,
    load_id         int             NOT NULL,
    ranker          varchar(100)    NOT NULL,
    code_sha        char(40)        NOT NULL,
    code_dirty      bit             NOT NULL,
    config_sha256   binary(32)      NOT NULL,
    config_json     nvarchar(max)   NOT NULL,
    status          varchar(9)      NOT NULL CONSTRAINT DF_run_status DEFAULT 'running',
    created_at      datetime2(0)    NOT NULL CONSTRAINT DF_run_created_at DEFAULT SYSUTCDATETIME(),
    finished_at     datetime2(0)    NULL,
    error           nvarchar(max)   NULL,
    CONSTRAINT PK_run PRIMARY KEY (run_id),
    CONSTRAINT CK_run_status CHECK (status IN ('running', 'succeeded', 'failed')),
    CONSTRAINT CK_run_finished CHECK (status = 'running' OR finished_at IS NOT NULL),
    CONSTRAINT CK_run_code_sha CHECK (code_sha NOT LIKE '%[^0-9a-f]%'),
    CONSTRAINT CK_run_config_json CHECK (ISJSON(config_json) = 1),   -- ISJSON: 1 for well-formed JSON
    CONSTRAINT FK_run_load FOREIGN KEY (load_id) REFERENCES meta.[load] (load_id)
);

-- Each query a run ran, and the wording it ran. A query that returned nothing still has its row here, so it
-- counts (as nDCG 0) instead of silently dropping out of a mean.
CREATE TABLE search.run_query (
    run_id            int          NOT NULL,
    query_id          varchar(10)  NOT NULL,
    query_version_id  int          NOT NULL,
    result_count      int          NOT NULL,
    CONSTRAINT PK_run_query PRIMARY KEY (run_id, query_id),
    CONSTRAINT CK_run_query_count CHECK (result_count >= 0),
    CONSTRAINT FK_run_query_run FOREIGN KEY (run_id) REFERENCES search.run (run_id),
    CONSTRAINT FK_run_query_version FOREIGN KEY (query_version_id, query_id)
        REFERENCES search.query_version (query_version_id, query_id)
);

-- The ranked list. The primary key (run, query, rank) is also the order the view reads the top ten in;
-- a page appears at most once per run and query (decision 8). score is NULL for a ranker that gives none.
CREATE TABLE search.run_result (
    run_id    int          NOT NULL,
    query_id  varchar(10)  NOT NULL,
    rank      smallint     NOT NULL,
    page_id   int          NOT NULL,
    score     float        NULL,
    CONSTRAINT PK_run_result PRIMARY KEY (run_id, query_id, rank),
    CONSTRAINT UQ_run_result_page UNIQUE (run_id, query_id, page_id),
    CONSTRAINT CK_run_result_rank CHECK (rank > 0),
    CONSTRAINT FK_run_result_query FOREIGN KEY (run_id, query_id) REFERENCES search.run_query (run_id, query_id),
    CONSTRAINT FK_run_result_page FOREIGN KEY (page_id) REFERENCES content.page (page_id)
);
GO

------------------------------------------------------------------------------------------------------------
-- search.ndcg10
------------------------------------------------------------------------------------------------------------
-- Decision 9, computed as tools/search/eval/metrics.py computes it. One row per run, query and judgment set
-- that has judged the version of the query the run ran:
--
--   ndcg10       DCG of the run's top 10 over the ideal DCG; NULL when the ideal is 0 (no judged page has a
--                grade above 0), which evaluate.py reports as NaN and leaves out of its means, as AVG
--                leaves out NULL;
--   dcg10        the sum over ranks r = 1..10 of (2^g - 1) / log2(r + 1), g the page's grade in the set;
--   ideal_dcg10  the same sum over the set's judged pages for the query, best grades first: the best a
--                ranker could do with the pages judged, whether or not this run found them;
--   j10          the share of the top 10 that the set has judged (pool coverage, not quality).
--
-- An unjudged page counts as grade 0, so it adds nothing to dcg10. That makes nDCG@10 a lower bound when
-- j10 < 1: read j10 before trusting a comparison of two runs.
--
-- Comments inside the CREATE VIEW are stored with it (OBJECT_DEFINITION or sp_helptext shows them).
CREATE VIEW search.ndcg10 AS
WITH judged_pairs AS (
    -- each run's query with each set that judged the wording the run ran
    SELECT DISTINCT rq.run_id, rq.query_id, rq.query_version_id, j.judgment_set_id
    FROM   search.run_query AS rq
    JOIN   search.judgment AS j ON j.query_version_id = rq.query_version_id
),
top10 AS (
    -- the run's top ten, each with its grade in the set; grade is NULL for an unjudged page
    SELECT jp.run_id, jp.query_id, jp.judgment_set_id, rr.rank, j.grade
    FROM   judged_pairs AS jp
    JOIN   search.run_result AS rr ON rr.run_id = jp.run_id AND rr.query_id = jp.query_id AND rr.rank <= 10
    LEFT JOIN search.judgment AS j ON j.judgment_set_id = jp.judgment_set_id
                                  AND j.query_version_id = jp.query_version_id AND j.page_id = rr.page_id
),
dcg AS (
    -- unjudged = grade 0: COALESCE turns the missing grade into 0, whose gain 2^0 - 1 is 0.
    -- LOG(x, 2) is the base-2 logarithm; POWER on a float keeps the arithmetic in float.
    SELECT run_id, query_id, judgment_set_id,
           SUM((POWER(CAST(2 AS float), COALESCE(grade, 0)) - 1) / LOG(rank + 1.0, 2)) AS dcg10,
           COUNT(grade) AS judged_in_top10                -- COUNT(column) skips NULLs: judged pages only
    FROM   top10
    GROUP BY run_id, query_id, judgment_set_id
),
ideal_ranked AS (
    -- every judged page of the query version in the set, best grade first, numbered 1, 2, ...
    SELECT judgment_set_id, query_version_id, grade,
           ROW_NUMBER() OVER (PARTITION BY judgment_set_id, query_version_id ORDER BY grade DESC) AS position
    FROM   search.judgment
),
ideal AS (
    SELECT judgment_set_id, query_version_id,
           SUM((POWER(CAST(2 AS float), grade) - 1) / LOG(position + 1.0, 2)) AS ideal_dcg10
    FROM   ideal_ranked
    WHERE  position <= 10
    GROUP BY judgment_set_id, query_version_id
)
SELECT jp.run_id,
       jp.query_id,
       jp.query_version_id,
       jp.judgment_set_id,
       js.name                                                         AS judgment_set,
       CASE WHEN i.ideal_dcg10 > 0 THEN COALESCE(d.dcg10, 0) / i.ideal_dcg10 END AS ndcg10,
       COALESCE(d.judged_in_top10, 0) / 10.0                           AS j10,
       COALESCE(d.dcg10, 0)                                            AS dcg10,   -- 0 when the run returned nothing
       i.ideal_dcg10
FROM   judged_pairs AS jp
JOIN   search.judgment_set AS js ON js.judgment_set_id = jp.judgment_set_id
JOIN   ideal AS i ON i.judgment_set_id = jp.judgment_set_id AND i.query_version_id = jp.query_version_id
LEFT JOIN dcg AS d ON d.run_id = jp.run_id AND d.query_id = jp.query_id AND d.judgment_set_id = jp.judgment_set_id;
GO

-- An extended property is a named note attached to an object; SSMS shows MS_Description in the view's
-- properties, so the caveat travels with the view and not only with this file.
EXEC sys.sp_addextendedproperty @name = N'MS_Description',
    @value = N'nDCG@10 (gain 2^g - 1, ideal DCG from all judged pages of the query) with J@10 beside it. Unjudged pages count as grade 0, so nDCG@10 is a lower bound when J@10 < 1.',
    @level0type = N'SCHEMA', @level0name = N'search', @level1type = N'VIEW', @level1name = N'ndcg10';

------------------------------------------------------------------------------------------------------------
-- stage: one load's parse of the query and judgment files
------------------------------------------------------------------------------------------------------------

CREATE TABLE stage.query (
    load_id            int             NOT NULL,
    query_id           varchar(10)     NOT NULL,
    set_name           varchar(10)     NOT NULL,
    split              varchar(4)      NOT NULL,
    section            varchar(10)     NULL,
    stratum            varchar(100)    NULL,
    source             varchar(100)    NULL,
    target_slug        varchar(200)    NULL,
    query_text         nvarchar(1000)  NOT NULL,
    need               nvarchar(2000)  NULL,
    definition_sha256  binary(32)      NOT NULL,
    CONSTRAINT PK_stage_query PRIMARY KEY (load_id, query_id)
);

CREATE TABLE stage.judgment_set (
    load_id     int             NOT NULL,
    name        varchar(100)    NOT NULL,
    judge       nvarchar(200)   NOT NULL,
    protocol    nvarchar(2000)  NOT NULL,
    created     date            NOT NULL,
    notes_path  nvarchar(400)   NULL,
    CONSTRAINT PK_stage_judgment_set PRIMARY KEY (load_id, name)
);

CREATE TABLE stage.judgment (
    load_id            int             NOT NULL,
    judgment_set_name  varchar(100)    NOT NULL,
    query_id           varchar(10)     NOT NULL,
    page_slug          varchar(200)    NOT NULL,
    grade              tinyint         NOT NULL,
    reason             nvarchar(2000)  NULL,
    CONSTRAINT PK_stage_judgment PRIMARY KEY (load_id, judgment_set_name, query_id, page_slug)
);

INSERT INTO meta.table_class (schema_name, table_name, authority, note) VALUES
    ('search', 'query',         'imported',      N'tools/db/load.py, from known_items.tsv, queries.tsv and topical.tsv'),
    ('search', 'query_version', 'imported',      N'tools/db/load.py; versions are added, never deleted'),
    ('search', 'judgment_set',  'imported',      N'tools/db/load.py, from tools/search/eval/judgment-sets.tsv'),
    ('search', 'judgment',      'imported',      N'tools/db/load.py, from qrels.tsv and the judging notes'),
    ('search', 'run',           'authoritative', N'experiment records written by tools/db/record_run.py'),
    ('search', 'run_query',     'authoritative', N'written by tools/db/record_run.py'),
    ('search', 'run_result',    'authoritative', N'written by tools/db/record_run.py'),
    ('stage',  'query',         'derived',       N'scratch for one load'),
    ('stage',  'judgment_set',  'derived',       N'scratch for one load'),
    ('stage',  'judgment',      'derived',       N'scratch for one load');
