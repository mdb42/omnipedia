-- 0009: a review hash beside the source hash (docs/design/tree-migration.md, release 2). Additive only.
--
-- content_sha256 (the SHA-256 of the whole file) keeps its meaning everywhere: it is the suppression key, the
-- store's object key, the warehouse's redaction key and a revision's identity. Moving a page in the tree changes
-- its frontmatter (`topic:` to `parent:`, `course:` and `order:`), and so its content_sha256, without changing a
-- word a reviewer read. The review hash (app/review_status.py, review_sha256) is the SHA-256 of the file with the
-- lines of the keys topic, parent, course and order removed from its frontmatter block; NULL for a file with a
-- malformed block or duplicate keys. It answers one question: has the text a reviewer read changed?
--
--   content.page.review_sha256              the current file's review hash (the loader stages it)
--   content.page_revision.review_sha256     each revision's (the loader fills it for revisions loaded before)
--   content.page_revision.mechanical        a revision made by a mechanical commit (release 3 lists them in
--                                           app/content/.mechanical-commits); nothing sets it yet
--   review.ledger.recorded_review_sha256    the review hash the row itself carries (docs/review-ledger.tsv,
--                                           column review_sha256; NULL for older rows and unmatched backfills)
--   review.ledger.reviewed_review_sha256    the review hash of what was reviewed: the recorded one, else the
--                                           matched revision's
--   stage.*                                 the same staged columns
--
-- review.page_review_status compares review hashes when the review and the page both have one, else content
-- hashes, as before. Matching a ledger row to its revision does the same (app/warehouse_load.py).
--
-- Older loaders (a rollback, or an old worker during a deploy) still write content_sha256 and the ledger's source
-- hashes but know nothing of the review hashes, which would then describe an older text and could call a changed page
-- current. Two triggers clear a review hash whenever a statement changes its row's source hash without also setting the
-- review hash (UPDATE(col) is true when the statement's SET names the column); the view then falls back to the source
-- hashes, and the next new-style load restores them. The loader in app/warehouse_load.py always sets both together.
--
-- Columns are added with ALTER TABLE ... ADD, which keeps every row. A NOT NULL column needs a default for the
-- rows already there: DEFAULT 0 gives every existing revision mechanical = 0, and names its constraint so a later
-- migration can find it.

ALTER TABLE content.page ADD review_sha256 binary(32) NULL;
ALTER TABLE content.page_revision ADD review_sha256 binary(32) NULL;
ALTER TABLE content.page_revision ADD mechanical bit NOT NULL
    CONSTRAINT DF_page_revision_mechanical DEFAULT 0;
ALTER TABLE review.ledger ADD recorded_review_sha256 binary(32) NULL,
                              reviewed_review_sha256 binary(32) NULL;
ALTER TABLE stage.page ADD review_sha256 binary(32) NULL;
ALTER TABLE stage.page_revision ADD review_sha256 binary(32) NULL;
ALTER TABLE stage.ledger ADD recorded_review_sha256 binary(32) NULL;
GO

CREATE TRIGGER content.TR_page_review_hash ON content.page AFTER UPDATE AS
BEGIN
    SET NOCOUNT ON;   -- the statement's own row count stays what its caller sees
    IF UPDATE(content_sha256) AND NOT UPDATE(review_sha256)
        UPDATE p
        SET    review_sha256 = NULL
        FROM   content.page AS p
        JOIN   inserted AS i ON i.page_id = p.page_id
        JOIN   deleted AS d ON d.page_id = p.page_id
        WHERE  p.review_sha256 IS NOT NULL
          AND  EXISTS (SELECT i.content_sha256 EXCEPT SELECT d.content_sha256);
END;
GO

-- A ledger row: its recorded review hash goes stale when an old loader rewrites the row (row_text, and with it the
-- recorded content hash), and its reviewed review hash when an old loader re-resolves the reviewed revision.
CREATE TRIGGER review.TR_ledger_review_hash ON review.ledger AFTER UPDATE AS
BEGIN
    SET NOCOUNT ON;
    IF (UPDATE(row_text) OR UPDATE(recorded_content_sha256)) AND NOT UPDATE(recorded_review_sha256)
        UPDATE l
        SET    recorded_review_sha256 = NULL
        FROM   review.ledger AS l
        JOIN   inserted AS i ON i.ledger_id = l.ledger_id
        JOIN   deleted AS d ON d.ledger_id = l.ledger_id
        WHERE  l.recorded_review_sha256 IS NOT NULL
          AND  EXISTS (SELECT i.row_text, i.recorded_content_sha256 EXCEPT SELECT d.row_text, d.recorded_content_sha256);
    IF (UPDATE(reviewed_content_sha256) OR UPDATE(reviewed_revision_id)) AND NOT UPDATE(reviewed_review_sha256)
        UPDATE l
        SET    reviewed_review_sha256 = NULL
        FROM   review.ledger AS l
        JOIN   inserted AS i ON i.ledger_id = l.ledger_id
        JOIN   deleted AS d ON d.ledger_id = l.ledger_id
        WHERE  l.reviewed_review_sha256 IS NOT NULL
          AND  EXISTS (SELECT i.reviewed_content_sha256, i.reviewed_revision_id
                       EXCEPT SELECT d.reviewed_content_sha256, d.reviewed_revision_id);
END;
GO

-- The view of 0005 with one change: 'outdated' compares the review hashes when both are known (a page moved in the
-- tree is not outdated), else the content hashes as before. CREATE OR ALTER keeps any permissions granted on it.
CREATE OR ALTER VIEW review.page_review_status AS
WITH ranked AS (
    SELECT l.*,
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
            WHEN r.reviewed_review_sha256 IS NOT NULL AND p.review_sha256 IS NOT NULL
                 AND r.reviewed_review_sha256 <> p.review_sha256 THEN 'outdated'
            WHEN (r.reviewed_review_sha256 IS NULL OR p.review_sha256 IS NULL)
                 AND r.reviewed_content_sha256 <> p.content_sha256 THEN 'outdated'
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
