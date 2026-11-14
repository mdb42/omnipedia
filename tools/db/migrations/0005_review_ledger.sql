-- 0005: the review ledger (docs/db-schema-draft.md, decisions 6 and 7).
--
-- docs/review-ledger.tsv records review passes: one row per page per pass, with the date, the page, the
-- pass, the reviewer, the checks made, a verdict and notes. tools/db/load.py imports it from the same
-- commit as the pages, and settles which revision of the page each row reviewed:
--
--   * Rows written by `python -m tools.analysis ledger add` from now on carry the SHA-256 of the page's file
--     in a trailing content_sha256 column. Such a row names its revision exactly: the page's revision with
--     that hash ('content hash').
--   * The 685 earlier rows say only the date. For them the revision is inferred as the page's last commit
--     on or before the review date ('inferred'). The date has no time, so a commit made later on the same
--     day counts as reviewed: that is why the match is marked inferred. A row with no such commit (its page
--     cannot be found, or had no commit by that date) is left NULL, never guessed.
--
--   review.ledger              one row per ledger line, with its line number and original text
--   review.page_review_status  (view) each active page: never reviewed, outdated, incomplete or current
--
-- Imported (decision 1): historical records loaded from a file in git. The loader reconciles the table
-- with the file on every load, keyed by line number.

CREATE SCHEMA review;
GO

------------------------------------------------------------------------------------------------------------
-- review.ledger
------------------------------------------------------------------------------------------------------------

-- Provenance first (decision 6): source_line is the row's line in the file (the header is line 1, so the
-- first row is line 2), and row_text the line exactly as written, tabs included, so every row can be
-- recovered from the table alone. The parsed columns are the row's fields as written; page_slug stays as
-- written even when the page was renamed later, and page_id is the page it names today (resolved through
-- content.page_alias), NULL when no page matches.
--
-- recorded_content_sha256 is the hash the row itself carries (NULL for the old rows). reviewed_content_sha256
-- is the hash of what was reviewed: the recorded one, or else the inferred revision's. revision_match says
-- how reviewed_revision_id was found: 'content hash', 'inferred', or NULL for no revision.
CREATE TABLE review.ledger (
    ledger_id                int            IDENTITY(1, 1) NOT NULL,
    source_line              int            NOT NULL,
    row_text                 nvarchar(max)  NOT NULL,
    review_date              date           NOT NULL,
    page_slug                varchar(200)   NOT NULL,
    pass_name                nvarchar(100)  NOT NULL,
    reviewer                 nvarchar(200)  NOT NULL,
    checks                   nvarchar(max)  NOT NULL,
    verdict                  varchar(10)    NOT NULL,
    notes                    nvarchar(max)  NOT NULL,
    recorded_content_sha256  binary(32)     NULL,
    page_id                  int            NULL,
    reviewed_revision_id     bigint         NULL,
    reviewed_content_sha256  binary(32)     NULL,
    revision_match           varchar(12)    NULL,
    CONSTRAINT PK_ledger PRIMARY KEY (ledger_id),
    CONSTRAINT UQ_ledger_source_line UNIQUE (source_line),
    CONSTRAINT CK_ledger_source_line CHECK (source_line > 1),
    CONSTRAINT CK_ledger_verdict CHECK (verdict IN ('pass', 'revise', 'fail', 'skip')),
    -- A revision is named only with how it was found, and only for a resolved page.
    CONSTRAINT CK_ledger_match CHECK ((reviewed_revision_id IS NULL AND revision_match IS NULL)
                                      OR (reviewed_revision_id IS NOT NULL AND page_id IS NOT NULL
                                          AND revision_match IN ('content hash', 'inferred'))),
    CONSTRAINT FK_ledger_page FOREIGN KEY (page_id) REFERENCES content.page (page_id),
    CONSTRAINT FK_ledger_revision FOREIGN KEY (reviewed_revision_id) REFERENCES content.page_revision (revision_id)
);

-- "The reviews of a page, newest first", which the view below asks for every page.
CREATE INDEX IX_ledger_page_date ON review.ledger (page_id, review_date, source_line);
GO

------------------------------------------------------------------------------------------------------------
-- review.page_review_status
------------------------------------------------------------------------------------------------------------
-- One row per active page, with its latest review (the latest review_date, ties broken by the later line
-- in the file) and a state:
--
--   'never reviewed'  no ledger row names the page (rows with verdict 'skip' do not count: a skip records
--                     that a pass left the page alone);
--   'outdated'        the page's content has changed since the reviewed text (its content_sha256 differs
--                     from the review's reviewed_content_sha256);
--   'unknown'         the review's text is not known (no recorded hash and no inferred revision), so whether
--                     the page changed since cannot be told; never assumed either way;
--   'incomplete'      the content is what was reviewed, but the verdict was not a pass;
--   'current'         the content is what was reviewed, and the verdict was a pass.
--
-- The checks run in that order, so a page that changed after a 'revise' verdict is 'outdated': it needs a
-- new review either way.
--
-- Which verdicts count as a pass: only 'pass'. The ledger uses 'pass' (433 rows) and 'revise' (252);
-- ledger.py also allows 'fail' and 'skip'. 'revise' does not count: in this ledger it records that the pass
-- found problems and the reviewer revised the page, so the text after those edits has not itself been
-- passed by a review (ledger.py's coverage report lists such pages as needing revision too). 'fail' is not a
-- pass, and 'skip' is not a review at all. So 'incomplete' mostly means "revised, not yet re-reviewed".
--
-- Passes are not told apart here (a prose pass and a research pass both count as the page's latest review);
-- filter review.ledger by pass_name for one pass.
CREATE VIEW review.page_review_status AS
WITH ranked AS (
    SELECT l.*,
           -- ROW_NUMBER numbers each page's rows from the newest; rn = 1 is the latest review.
           ROW_NUMBER() OVER (PARTITION BY l.page_id ORDER BY l.review_date DESC, l.source_line DESC) AS rn,
           COUNT(*) OVER (PARTITION BY l.page_id) AS reviews
    FROM   review.ledger AS l
    WHERE  l.page_id IS NOT NULL AND l.verdict <> 'skip'
)
SELECT p.page_id,
       p.section,
       p.slug,
       CASE WHEN r.ledger_id IS NULL                            THEN 'never reviewed'
            WHEN r.reviewed_content_sha256 IS NULL              THEN 'unknown'
            WHEN r.reviewed_content_sha256 <> p.content_sha256  THEN 'outdated'
            WHEN r.verdict <> 'pass'                            THEN 'incomplete'
            ELSE 'current' END                                  AS review_state,
       COALESCE(r.reviews, 0)                                   AS reviews,
       r.ledger_id                                              AS last_ledger_id,
       r.review_date                                            AS last_review_date,
       r.pass_name                                              AS last_pass,
       r.verdict                                                AS last_verdict,
       r.reviewed_revision_id,
       r.revision_match,
       p.current_revision_id
FROM   content.page AS p
LEFT JOIN ranked AS r ON r.page_id = p.page_id AND r.rn = 1
WHERE  p.publication_status = 'active';
GO

------------------------------------------------------------------------------------------------------------
-- stage.ledger: one load's parse of the file
------------------------------------------------------------------------------------------------------------

CREATE TABLE stage.ledger (
    load_id                  int            NOT NULL,
    source_line              int            NOT NULL,
    row_text                 nvarchar(max)  NOT NULL,
    review_date              date           NOT NULL,
    page_slug                varchar(200)   NOT NULL,
    pass_name                nvarchar(100)  NOT NULL,
    reviewer                 nvarchar(200)  NOT NULL,
    checks                   nvarchar(max)  NOT NULL,
    verdict                  varchar(10)    NOT NULL,
    notes                    nvarchar(max)  NOT NULL,
    recorded_content_sha256  binary(32)     NULL,
    CONSTRAINT PK_stage_ledger PRIMARY KEY (load_id, source_line)
);

INSERT INTO meta.table_class (schema_name, table_name, authority, note) VALUES
    ('review', 'ledger', 'imported', N'tools/db/load.py, from docs/review-ledger.tsv'),
    ('stage',  'ledger', 'derived',  N'scratch for one load');
