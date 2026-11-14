-- 0001: remove the tables left by the SQL-backed wiki (git tag archive/sql-wiki).
-- Owner approved 2026-11-14. Backed up and test-restored first: backups/sql/2026-11-14T100737Z/
-- (16 tables, 1,454 rows, 14 foreign keys; every row verified after restore).
-- Drops, in order: every view in dbo, every foreign key between dbo tables, then every dbo table.
-- Built as dynamic SQL from the catalog so it removes exactly what exists, nothing outside dbo.

DECLARE @sql nvarchar(max);

SELECT @sql = STRING_AGG(CONVERT(nvarchar(max), 'DROP VIEW ' + QUOTENAME(s.name) + '.' + QUOTENAME(v.name)), ';')
FROM sys.views v JOIN sys.schemas s ON s.schema_id = v.schema_id
WHERE s.name = 'dbo';
IF @sql IS NOT NULL EXEC sp_executesql @sql;

SET @sql = NULL;
SELECT @sql = STRING_AGG(CONVERT(nvarchar(max),
    'ALTER TABLE ' + QUOTENAME(s.name) + '.' + QUOTENAME(t.name) + ' DROP CONSTRAINT ' + QUOTENAME(fk.name)), ';')
FROM sys.foreign_keys fk
JOIN sys.tables t ON t.object_id = fk.parent_object_id
JOIN sys.schemas s ON s.schema_id = t.schema_id
WHERE s.name = 'dbo';
IF @sql IS NOT NULL EXEC sp_executesql @sql;

SET @sql = NULL;
SELECT @sql = STRING_AGG(CONVERT(nvarchar(max), 'DROP TABLE ' + QUOTENAME(s.name) + '.' + QUOTENAME(t.name)), ';')
FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id
WHERE s.name = 'dbo';
IF @sql IS NOT NULL EXEC sp_executesql @sql;
