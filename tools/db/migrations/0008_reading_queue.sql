-- 0008: bib.reading_queue points at reading gaps: papers, not textbooks, datasets or reference pages.
--
-- The 0004 view listed every work cited by two or more active pages with no note of ours. Its top rows were
-- the course textbooks (Manning et al. 2008, cited by 80 pages; Hungerford; Judson; Eiben and Smith;
-- Pagano et al.), data sources (NHANES, cited by 45 pages; the Wisconsin breast cancer and wine datasets)
-- and handbooks and manuals (the NIST/SEMATECH e-Handbook, SQLite and PostgreSQL documentation). Those are
-- consulted, not read through, and no reading note on them is missing. The rule, from the 333 rows of the
-- old view on Nov 14 2026:
--
--   * Only research-paper types are queued: journal articles, proceedings papers, preprints and theses
--     (bib.work.container_type, as app/bibliography.py settles it). That leaves 229 of the 333 works.
--   * Out: book and chapter (the textbooks and edited volumes), dataset, website (data portals, manuals,
--     software documentation, videos, and also some blog posts: a post worth a note can still be found on
--     /bibliography) and other (entries the parser could not classify, e.g. the Reuters-21578 collection).
--   * Citing pages are not filtered by section. Papers cited only by course pages (Robertson and Zaragoza
--     on BM25, Deb et al. on NSGA-II) are real gaps: the library has no note on them. Excluding works
--     cited mainly by course pages would drop these; the textbooks it targets are books, already out.
--
-- The queue is ranked by citing_pages, the number of distinct active pages that cite the work. A view
-- cannot promise an order (SQL Server ignores ORDER BY in a view unless TOP is used, and even then the
-- outer query decides), so the view carries the rank as a column instead and readers sort by it:
--
--     SELECT queue_rank, citing_pages, work_key, title FROM bib.reading_queue ORDER BY queue_rank, work_key;
--
-- RANK() is a window function: it numbers rows by the ORDER BY inside OVER (...) without grouping them away.
-- Works with the same number of citing pages share a rank, and the next rank skips (1, 2, 2, 4), so the
-- rank says how many works are cited more often. It is computed after GROUP BY, so COUNT(DISTINCT ...) can
-- appear inside it.
--
-- CREATE OR ALTER VIEW replaces the view in place, keeping any permissions granted on it (DROP and CREATE
-- would lose them). It must still be the only statement in its batch.

CREATE OR ALTER VIEW bib.reading_queue AS
SELECT w.work_id,
       w.work_key,
       w.title,
       w.year,
       w.container_type,
       COUNT(DISTINCT c.page_id) AS citing_pages,
       RANK() OVER (ORDER BY COUNT(DISTINCT c.page_id) DESC) AS queue_rank
FROM   bib.work AS w
JOIN   bib.citation AS c ON c.work_id = w.work_id
JOIN   content.page AS p ON p.page_id = c.page_id AND p.publication_status = 'active'
WHERE  w.publication_status = 'active'
  -- A NULL container_type fails IN (...) too (NULL IN (...) is unknown, not true), so untyped works stay out.
  AND  w.container_type IN ('journal', 'proceedings', 'preprint', 'thesis')
  -- "We have a note on it", exactly as in 0004 (Bibliography._match_notes in app/bibliography.py).
  AND  NOT EXISTS (
           SELECT 1
           FROM   bib.note_source AS n
           JOIN   content.page AS np ON np.page_id = n.page_id AND np.publication_status = 'active'
           WHERE  EXISTS (SELECT 1 FROM bib.work_url AS u
                          WHERE u.work_id = w.work_id AND u.norm_url_sha256 = n.norm_url_sha256)
              OR  n.arxiv = w.arxiv COLLATE Latin1_General_100_BIN2
              OR  n.doi = w.doi COLLATE Latin1_General_100_BIN2)
GROUP BY w.work_id, w.work_key, w.title, w.year, w.container_type
HAVING COUNT(DISTINCT c.page_id) >= 2;
