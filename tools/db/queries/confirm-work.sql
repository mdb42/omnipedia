SELECT TOP 10 slug, title, word_count
FROM content.page
WHERE publication_status = 'active'
ORDER BY word_count DESC;
