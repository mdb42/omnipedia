-- 0003: passages (docs/db-schema-draft.md, decision 10).
--
-- A passage is a run of whole Markdown blocks inside one section of a page, about 150 to 400 words, cut by
-- tools/db/chunker.py and loaded by tools/db/load.py. Passages are the unit later retrieval experiments
-- work on (embeddings will be keyed by passage, model and text hash; decision 13), so each one carries its
-- provenance: the hash of its text, the version of the chunking rules that produced it, and where it sits
-- in the page's Markdown.
--
-- The rules (chunker.py): sections are content.section's (the text before the first heading is section 0);
-- a passage never crosses a section boundary, and never splits fenced code, display math, a table or a list
-- item (reference entries and footnotes are list items). A block longer than 400 words stays whole.
--
-- Derived: rebuilt from git on every load, reconciled like content.link.

------------------------------------------------------------------------------------------------------------
-- content.passage
------------------------------------------------------------------------------------------------------------

-- source_start_offset and source_end_offset locate the passage in the page's file as committed (the git
-- blob, decoded as UTF-8, frontmatter included), counted in Unicode code points, end exclusive. So for the
-- page's current revision, the text is exactly SUBSTRING of the file from start + 1 for end - start
-- characters (T-SQL strings count from 1), except that SQL Server counts a character outside the Basic
-- Multilingual Plane (an emoji, say) as two under the default collation. The loader's tests check offsets
-- against git in Python, where the counts agree.
--
-- text is nvarchar(max): a passage over 400 words (one long table) can pass 4,000 characters, the most a
-- plain nvarchar(n) holds. Large values are stored off the row when needed, so short passages cost nothing
-- extra. text_sha256 is the SHA-256 of the text as UTF-8; comparing hashes is how the loader (and a later
-- embedding job) tells that a passage changed without comparing long strings.
CREATE TABLE content.passage (
    passage_id           int            IDENTITY(1, 1) NOT NULL,
    page_id              int            NOT NULL,
    section_id           int            NOT NULL,
    ordinal              int            NOT NULL,   -- 1, 2, ... in page order, across sections
    text                 nvarchar(max)  NOT NULL,
    word_count           int            NOT NULL,   -- whitespace-separated tokens of the Markdown
    text_sha256          binary(32)     NOT NULL,
    chunker_version      varchar(40)    NOT NULL,
    source_start_offset  int            NOT NULL,
    source_end_offset    int            NOT NULL,
    CONSTRAINT PK_passage PRIMARY KEY (passage_id),
    -- The natural key, and the "passages of a page, in order" index.
    CONSTRAINT UQ_passage_page_ordinal UNIQUE (page_id, ordinal),
    CONSTRAINT CK_passage_ordinal CHECK (ordinal > 0),
    CONSTRAINT CK_passage_word_count CHECK (word_count > 0),
    CONSTRAINT CK_passage_offsets CHECK (source_start_offset >= 0 AND source_end_offset > source_start_offset),
    -- DATALENGTH is the size in bytes; nvarchar takes two per UTF-16 code unit. A cheap guard that the
    -- stored text is not empty; the offsets themselves are checked by the loader's tests against git.
    CONSTRAINT CK_passage_text CHECK (DATALENGTH(text) > 0),
    CONSTRAINT FK_passage_page FOREIGN KEY (page_id) REFERENCES content.page (page_id),
    -- The same composite key as content.link: the passage's section must belong to the passage's page.
    CONSTRAINT FK_passage_section FOREIGN KEY (section_id, page_id)
        REFERENCES content.section (section_id, page_id)
);

-- "The passages of a section" (and the foreign key's own lookups when a section is deleted).
CREATE INDEX IX_passage_section ON content.passage (section_id);

------------------------------------------------------------------------------------------------------------
-- stage.passage
------------------------------------------------------------------------------------------------------------
-- As in 0002: keyed by load_id and page_uid, placed in its section by the section's ordinal, since neither
-- page_id nor section_id exists yet for a new page.
CREATE TABLE stage.passage (
    load_id              int               NOT NULL,
    page_uid             uniqueidentifier  NOT NULL,
    ordinal              int               NOT NULL,
    section_ordinal      smallint          NOT NULL,
    text                 nvarchar(max)     NOT NULL,
    word_count           int               NOT NULL,
    text_sha256          binary(32)        NOT NULL,
    chunker_version      varchar(40)       NOT NULL,
    source_start_offset  int               NOT NULL,
    source_end_offset    int               NOT NULL,
    CONSTRAINT PK_stage_passage PRIMARY KEY (load_id, page_uid, ordinal)
);

INSERT INTO meta.table_class (schema_name, table_name, authority, note) VALUES
    ('content', 'passage', 'derived', N'tools/db/load.py, cut by tools/db/chunker.py'),
    ('stage',   'passage', 'derived', N'scratch for one load');
