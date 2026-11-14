-- query the content.* tables. 
-- exercise: the "most-linked pages" query, 
-- a join of content.link to content.page with GROUP BY. 

SELECT p.page_id, p.slug, COUNT(l.link_id) AS link_count
FROM content.page p
JOIN content.link l ON l.to_page_id = p.page_id
GROUP BY p.page_id, p.slug
ORDER BY link_count DESC