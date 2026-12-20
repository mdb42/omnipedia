-- 0010: the commit-depth watermark (docs/plan.md, 6a; Codex, #376, finding 3). Additive only.
--
--   meta.[load].commit_depth   the first-parent depth on main of the loaded commit (`git rev-list --count
--                              --first-parent <commit>`, the count the deploy writes to app/content/.commit-depth and
--                              the publisher to the store's pointer); NULL when unknown: every load before this
--                              migration, a commit not on main's first-parent line, or a load by a loader older than
--                              this migration.
--
-- The watermark is the depth and commit of the latest succeeded load that recorded a depth (app/warehouse_load.py,
-- check_watermark). Under the load lock, a load of a commit with a smaller depth is refused ('older than loaded'), and
-- one at the same depth with a different commit, or of unknown depth, is refused as 'not comparable'; neither writes a
-- row. A rollback is explicit: tools/db/load.py --allow-rollback, whose load becomes the watermark.
--
-- Loaders that predate this migration name their columns and leave the new one NULL; the loader of the release that
-- adds it records depths only once the database has this migration, and checks nothing before, so it can be deployed
-- first. Existing loads keep NULL until `tools/db/load.py --backfill-depth` fills them from git (optional: while no
-- load has a depth, the watermark is off).
--
-- The column is nullable and has no default, so ALTER TABLE ... ADD keeps every row as it is. Its CHECK allows NULL
-- (a CHECK passes when it evaluates to unknown) and names its constraint so a later migration can find it.

ALTER TABLE meta.[load] ADD commit_depth int NULL
    CONSTRAINT CK_load_commit_depth CHECK (commit_depth >= 0);
