-- The warehouse figures on the statistics page, /stats (app/home_stats.py).
--
-- Read-only queries, run together in one connection by a background thread at startup and every six hours,
-- never during a request. Each starts at a `-- name:` line; home_stats.py splits the file there and runs
-- the queries in this order. Tables and views: tools/db/migrations/0002 to 0009.

-- name: last_load
-- When the warehouse last loaded the site's pages: the newest load that succeeded. meta.[load] is
-- bracketed because LOAD is a reserved word. TOP (1) with ORDER BY ... DESC is T-SQL's "the latest row".
SELECT TOP (1) load_id, git_sha, finished_at
FROM   meta.[load]
WHERE  status = 'succeeded'
ORDER BY load_id DESC;

-- name: recent_pages
-- The articles changed most recently, by their latest revision that is not mechanical. content.page_revision holds
-- one row per git commit that changed the page's file; a mechanical revision (0009: a commit listed in
-- app/content/.mechanical-commits, such as the tree migration's move and structure commits) changed no word a reader
-- sees, so it is passed over. CROSS APPLY runs the subquery once per page: TOP (1) ... ORDER BY DESC is the latest
-- such revision, and a page with none drops out. Topic and collection pages are left out (they change whenever an
-- article is added to them), and so are retired pages. Ties (one commit that changed many pages) are broken by title.
SELECT TOP (6) p.section, p.slug, p.title, r.committed_at
FROM   content.page AS p
CROSS APPLY (SELECT TOP (1) x.committed_at
             FROM   content.page_revision AS x
             WHERE  x.page_id = p.page_id AND x.mechanical = 0
             ORDER BY x.committed_at DESC) AS r
WHERE  p.publication_status = 'active' AND p.type = 'article'
ORDER BY r.committed_at DESC, p.title;

-- name: review_states
-- Review coverage: active pages counted by their state in review.page_review_status (0005): 'current'
-- (the latest review passed and the page is unchanged since), 'outdated' (changed since its latest review),
-- 'incomplete' (the latest verdict was not a pass, usually 'revise'), 'never reviewed', and 'unknown'
-- (the reviewed text is not known).
SELECT review_state, COUNT(*) AS pages
FROM   review.page_review_status
GROUP BY review_state;

-- name: bibliography
-- Works cited by active pages, and how many have been checked against an outside record. 'verified' and
-- 'matched-by-title' are the statuses app/bibliography.py counts as verified (its VERIFIED tuple).
-- SUM(CASE ...) counts the rows that meet a condition inside an aggregate query.
SELECT COUNT(*)                                                                     AS works,
       SUM(CASE WHEN verification IN ('verified', 'matched-by-title') THEN 1 ELSE 0 END) AS verified
FROM   bib.work
WHERE  publication_status = 'active';

-- name: judgments
-- The search evaluation's relevance judgments, counted per judgment set (one per judge and protocol).
-- LEFT JOIN keeps a set with no judgments yet, and COUNT(column) counts it as 0 (COUNT skips NULLs).
SELECT js.name, js.judge, COUNT(j.judgment_id) AS judgments
FROM   search.judgment_set AS js
LEFT JOIN search.judgment AS j ON j.judgment_set_id = js.judgment_set_id
GROUP BY js.name, js.judge
ORDER BY js.name;

-- name: latest_run
-- The latest search run that finished, with its mean nDCG@10 and J@10 per judgment set from the
-- search.ndcg10 view (0006). AVG skips the NULLs the view returns where a query's ideal DCG is 0, as
-- evaluate.py leaves its NaNs out of the mean; COUNT(ndcg10) counts the queries that were averaged.
-- j10 is a decimal (judged / 10.0), cast to float so both means come back as floats. The judgment set's
-- row gives who judged (its judge column), shown beside the set's name.
WITH latest AS (
    SELECT TOP (1) run_id, ranker, finished_at
    FROM   search.run
    WHERE  status = 'succeeded'
    ORDER BY run_id DESC
)
SELECT l.run_id, l.ranker, l.finished_at, n.judgment_set, js.judge,
       COUNT(n.ndcg10)              AS queries,
       AVG(n.ndcg10)                AS ndcg10,
       AVG(CAST(n.j10 AS float))    AS j10
FROM   latest AS l
JOIN   search.ndcg10 AS n ON n.run_id = l.run_id
JOIN   search.judgment_set AS js ON js.judgment_set_id = n.judgment_set_id
GROUP BY l.run_id, l.ranker, l.finished_at, n.judgment_set, js.judge
ORDER BY n.judgment_set;
