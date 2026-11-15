-- 0007: widen bib.work.verification (and its stage twin) from varchar(12) to varchar(30).
-- 0004 sized the column for 'unverified', before the lookup (PR #228) added statuses such as
-- 'matched-by-title' (16 characters); a load with those values would fail with a truncation error.
-- ALTER COLUMN must restate NOT NULL, or the column would become nullable. Widening a varchar
-- is a metadata-only change in SQL Server, so it is instant and keeps every row.

ALTER TABLE bib.work   ALTER COLUMN verification varchar(30) NOT NULL;
ALTER TABLE stage.work ALTER COLUMN verification varchar(30) NOT NULL;
