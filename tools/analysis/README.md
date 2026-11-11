# Content analysis tools

Local, read-only tools that map the site's content (`app/content/wiki/` and `app/content/library/`) for
review: what exists, how it connects, where it is thin, duplicated or inconsistent, and what each page
cites. Not deployed, not imported by `app/`, not part of CI. Standard library plus the packages the
app already uses (`markdown`, `markupsafe`).

Run from the repository root with the project venv:

    .venv/Scripts/python.exe -m tools.analysis all          # everything below, about 25 s
    .venv/Scripts/python.exe -m tools.analysis inventory    # or links, refs, lint, corpus
    .venv/Scripts/python.exe -m tools.analysis refs --check-urls --url-limit 50
    .venv/Scripts/python.exe -m unittest discover -s tools/analysis -t .   # parser tests, < 1 s

Outputs go to `tools/analysis/out/` (gitignored; `--out DIR` to change). Every command writes JSON for
tools and agents plus a short Markdown report for people. Output is deterministic: the same tree gives
byte-identical files (except the URL cache).

## The corpus model (`corpus.py`)

Every tool reads one model of the site, built from `app.wiki.Wiki` so it sees exactly what the server
renders. (`app/wiki.py` is loaded from its file rather than imported as `app.wiki`, which would create
the Flask app and read the environment.) Loading takes about 11 seconds.

For each page: frontmatter (slug, section, url, title, summary, tags, type, topic, course, order, date,
authors, source, and the keys as written); sections (heading, level, anchor, Markdown line, word count);
paragraphs, list items, captions and table cells as plain text with math kept as TeX; links;
math spans; figures, videos, demos and artifacts with captions and whether the file exists; code blocks;
tables; the raw References entries; the "Corrections" heading if any; counts and reading statistics;
the date of the file's last commit.

Links come from the rendered HTML (`a.wikilink` hrefs), so a `[[...]]` inside code or math is not a
link. Planned (unwritten) targets come from the Markdown with code and math masked the way `app/wiki.py`
masks them. `links_raw_only` lists what `Wiki.links`, which reads the raw body, counts but the page does
not render. `list_links` is the first link of each list item: a topic page's curated article list.

Word counts exclude code blocks, math, headings and the References section; inline code counts as words.

    from tools.analysis import corpus
    c = corpus.load()
    c.pages['okapi-bm25']['counts']
    c.raw['okapi-bm25']['masked']      # Markdown body with code and math blanked, offsets preserved

`corpus` writes `corpus.json` (all pages, about 18 MB with paragraph text; `--no-text` drops the text).

## inventory

`inventory.csv` / `.json`: one row per page with words, sections, paragraphs, visuals (figures, videos,
demos, artifacts) and words per visual, code blocks and the share of text in code, math spans, tables,
reference entries, links in and out, planned links, sentence statistics, summary length, last commit.
`fk_grade_rough` is a Flesch-Kincaid grade from a heuristic syllable count: a rough signal for comparing
pages, not a reading level.

`inventory.md`: totals and medians by section, by course and by topic, then outliers: wiki articles
outside the style guide's 2,000 to 6,000 words, long articles with no visuals (wiki and library apart,
since reading notes do not reproduce papers' figures), most words per visual, highest share of
sentences over 30 words, code-heavy pages, pages with no references.

Use it to choose where to start: long, visual-free, long-sentence pages are the first candidates for
the pedagogical pass.

## links

`links.json` / `.md`: orphans (no backlinks and not an entry point; entry points are topic pages and
pages the templates link by slug), pages unreachable from the entry points, dead ends, planned links
and who points to them, each topic page against the articles whose `topic:` names it (articles missing
from its curated list, and listed articles that name another topic), one-way links between articles of
the same topic, the most linked pages, links between groups (each course, the library), and
connected components overall and within each group.

## refs

`references.json` holds the future bibliography's data:

- `works`: one record per cited work with a stable `id` (`<first-author>-<year>-<first title words>`),
  authors, year, title, container and its type (journal, proceedings, chapter, book, website, preprint,
  dataset, thesis, other), volume, issue, pages, edition, DOI, arXiv id, URLs, citing pages, every
  variant rendering with its pages, the locators cited (chapter 4, §7.1), and any stated read status
  (not read, abstract only, secondary).
- `entries`: every parsed entry with its page, line and work id; `notes`: entries that are not
  citations ("Code for this article: ...", "Studies cited above only as the paper describes them ...").
- `near_matches`, `venue_conflicts`, `unparsed`, `citations` (see below).

Entries are clustered by DOI, arXiv id, or first author + year + main title (the title before a
subtitle colon when that leaves four or more words). The report lists, for human review, works that may
be the same (same first author and similar title with a different year, or the same title under a
different first author), works whose renderings disagree on year, venue, volume, issue or pages, and
entries the parser could not read.

The in-text check finds author-year citations in the prose ((Ray, 1991); Eiben and Smith (2015);
Toy Models of Superposition (2022)) and matches them to the same page's entries by surname or title
words and year. It reports citations whose author is listed under another year, citations with no
entry (a citation named in a note entry, or a title of a page on this site, is not reported), and
entries never cited, marking those whose first author is not named anywhere in the text. It is a
heuristic: read the report, do not enforce it.

`--check-urls` resolves every DOI and URL, one request at a time with `--url-delay` seconds (default 1)
between requests to a host, User-Agent `omnipedia-link-check`, HEAD then GET. Results are cached in
`out/url-cache.json`, so later runs only check new URLs; `--url-limit N` caps the number checked per
run. Off by default; it is the only command that uses the network.

## lint

`lint.json` / `.md`: findings grouped by rule, each with a severity: `error` (broken: missing asset,
unexpanded shortcode, control characters, missing summary, a `topic:` that names no topic page),
`warn` (a site convention: em-dashes, the style guide's banned words, lists indented 1 to 3 spaces,
heading-level jumps, duplicate headings, a level-1 heading in the body, missing or misnamed References,
captions, `$` that the server will not read as math, stray `[[`, text swallowed as an HTML tag such as
`<r^4, s>` in a caption, "Corrections" heading variants, frontmatter keys, mixed spellings) or `info`
(worth a look: literal dollar amounts, nested lists, summary length outliers, `[[` inside code, raw
HTML, plain Markdown links to site pages).

Prose checks run with code and math masked, and skip the References section, where cited titles are
quoted as published. "Fitness landscape" and "adaptive landscape" are allowed, as is a bare
"landscape" on a page that discusses them. The spelling groups for `term-variant` are in
`lint_terms.json`; a form that differs only in its capital is not counted at a sentence start. The
summary table counts every form across the site, which is the input for choosing a house spelling.

## Review ledger

`docs/review-ledger.tsv` records review passes: one row per page per pass, with `date`, `page` (slug),
`pass` (a name such as `prose-1`, `citations-1`), `reviewer` (`agent` or `human`, optionally
`:name`), `checks` (semicolon-separated), `verdict` (`pass`, `revise`, `fail`, `skip`) and `notes`. It is
plain tab-separated text, committed, editable by hand or by an agent; git keeps its history.

    python -m tools.analysis ledger add --page okapi-bm25 --pass prose-1 --reviewer agent:claude \
        --verdict revise --checks "voice; worked example; figures" --notes "split the IDF section"
    python -m tools.analysis ledger coverage                 # every pass in the ledger
    python -m tools.analysis ledger coverage --pass prose-1  # pages that pass has not reached

`add` validates the slug, reviewer and verdict and replaces tabs and newlines in free text.
`coverage` uses each page's latest row per pass.

## Modules

| File | Contents |
|---|---|
| `corpus.py` | the corpus model and `corpus.json` |
| `textstats.py` | words, sentences, syllables, quartiles |
| `inventory.py`, `links.py`, `refs.py`, `lint.py`, `ledger.py` | one command each |
| `run.py` | the command line (`python -m tools.analysis`) |
| `lint_terms.json` | spelling groups for lint |
| `test_*.py` | unit tests on fixture strings |
