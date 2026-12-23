# Content analysis tools

Local, read-only tools that map the site's content (`app/content/wiki/` and `app/content/library/`) for
review: what exists, how it connects, where it is thin, duplicated or inconsistent, and what each page
cites. Not deployed, not imported by `app/`, not part of CI, except `check_text.py` (lint's `control-characters` and
`split-inline-math`; either fails the build), the first step after the install. Standard library plus the packages the
app already uses (`markdown`, `markupsafe`).

Run from the repository root with the project venv:

    .venv/Scripts/python.exe -m tools.analysis all          # everything below, about 50 s
    .venv/Scripts/python.exe -m tools.analysis inventory    # or links, refs, lint, overlap, terms, corpus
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

The parsing, work grouping, id lock and overrides live in the site's own `app/bibliography.py`
(served at `/bibliography`); this command is a report over it, so the two never disagree.

`references.json` holds the bibliography's data:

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
`warn` (a site convention: em-dashes, two people's names joined by a hyphen (`eponym-dash`: Kruskal-Wallis
for Kruskal–Wallis, from a list of known pairs), the style guide's banned words, lists indented 1 to 3 spaces,
heading-level jumps, duplicate headings, a level-1 heading in the body, missing or misnamed References,
captions, `$` that the server will not read as math, stray `[[`, text swallowed as an HTML tag such as
`<r^4, s>` in a caption, "Corrections" heading variants, frontmatter keys, mixed spellings) or `info`
(worth a look: literal dollar amounts, nested lists, summary length outliers, `[[` inside code, raw
HTML, plain Markdown links to site pages).

`opening-length` (warn) flags a page whose first body paragraph, the first that is not a heading, figure,
video, demo, table, list or code block, is over 150 words, each `$...$` or `$$...$$` span counting as one
word (style guide: the first paragraph states what the page establishes). Most pages predate the rule, so
it reports counts and fails nothing.

Prose checks run with code and math masked, and skip the References section, where cited titles are
quoted as published. "Fitness landscape" and "adaptive landscape" are allowed, as is a bare
"landscape" on a page that discusses them. The spelling groups for `term-variant` are in
`lint_terms.json`; a form that differs only in its capital is not counted at a sentence start. The
summary table counts every form across the site, which is the input for choosing a house spelling.

## overlap

Finds the same concept explained in depth on more than one page, so the review can keep one canonical
explanation and replace the others with a summary and a link (the style guide's "explain each concept
fully once"). About 13 s after the corpus loads.

Units come from the corpus model: prose paragraphs (consecutive list items of one section merged into
one unit, at least 30 words) and sections (each h2 or h3 with its subsections, and the introduction, at
least 80 words), each keeping its heading and anchor. Left out: References, "Corrections ..." sections,
the navigation and reading-note sections ("How it connects", "Research questions", "Terms used in this
note", "Articles", "Related topics" ...), captions, table cells and code; stock paragraphs ("This is the
second article of ...") and the reproducibility sentences that name a script in `tools/experiments/`.
All of these are in `overlap_config.json`.

Two measures:

- cosine similarity of TF-IDF vectors over stemmed words (the site's Porter stemmer, `app/porter.py`,
  loaded from its file), with stop words, numbers, mathematics and the words of argument ("proof",
  "hence", "suppose", "element") removed; IDF is computed per unit level;
- shared word 5-shingles (all words kept): Jaccard and containment. The sets are compared exactly
  through an inverted index; at this corpus size that is cheaper than MinHash and gives the true values
  rather than estimates.

Thresholds (top of `overlap.py`): paragraph cosine 0.55, section cosine 0.45, near-duplicate when
Jaccard >= 0.35 or containment >= 0.5 with at least 12 shared shingles. A match below cosine 0.65 that
rests on fewer than 4.5 effective shared words (a measure of how many words carry the cosine) is
"thin"; a pair whose matches are all thin is `weak`.

Each page pair gets a category:

- `near_duplicate`: a paragraph repeated nearly word for word;
- `parallel`: the same concept explained on both pages (the review list);
- `expected`: overlap by design, with the reason: a topic page and one of its articles; MTH 532
  analogues (pages about different structures, such as the first isomorphism theorem for groups and for
  rings, or Bezout's identity for integers and for polynomials, judged from the titles of the pages and
  their topic pages, or a heading that announces the parallel); a template section a series repeats
  (`template_headings`); two notes on one series of documents (`series`: the system cards, Circuits
  Updates); or a match carried by the words of one dataset or running example (`datasets`: the car
  insurance and ship/ocean examples from Manning et al., Student's sleep data, NHANES, the scikit-learn
  breast cancer and diabetes data ...);
- `weak`: see above.

`overlap.json` holds `pairs` (both slugs and titles, groups, category and reasons, whether either page
links the other, a score, the matched words, and the evidence: section and paragraph matches with
headings, anchors, cosine, effective shared words, Jaccard, containment and excerpts) and `clusters`
(section units joined by cosine >= 0.5 across pages, expected pairs left out, labelled by their
heaviest shared words). `overlap.md` lists near-duplicates, clusters, the parallel pairs with
excerpts, the parallel pairs that do not link each other, weak matches, and the expected pairs.

Observed precision (November 2026, reading samples of the output): of 40 randomly sampled `parallel`
pairs, about 26 are the same idea explained twice, 8 are borderline (a related result restated, or the
same example reused), and 6 are not overlap (mostly proofs that share vocabulary); so roughly two thirds
to four fifths are worth a reviewer's minute. The `weak` category is mostly noise. Expected parallels
are reliable as labelled. When a new dataset, series or template section shows up as a false
`parallel`, add it to `overlap_config.json` rather than raising thresholds.

Using it:

- A reviewer starts with `overlap.md`: clusters over three or more pages first (one concept in several
  places), then the parallel list from the top. For each pair, decide which page owns the concept
  (usually the one the course reaches first, or the one titled with it), and note the other page for
  a "summarize and link" edit. The unlinked list is the quick win: add the missing links. Expected pairs
  only need a glance to confirm the overview or the analogue is still short.
- A writing agent revising page X reads `pairs` where `a` or `b` is X, with the evidence anchors. For a
  `parallel` pair, keep the full explanation on the owning page; on the other, cut the passage to a
  sentence or two with a `[[link]]` to the owning page's anchor. Never merge across an `expected` pair
  without a human decision. Before writing a new section, check that its concept does not already
  appear in a cluster.

## terms

Glossary and keyword candidates. About 16 s after the corpus loads.

Sources, from prose outside References and the navigation and question sections:

- bold text (`**term**`, rendered `<strong>`). A bold run inside a sentence is an inline use and its
  sentence the candidate definition, graded by how it reads: 2 for "called **X**", "**X** (abbr.)" or a
  sentence that opens "(A|The) **X** is"; 1 for a looser "**X**, ..., is"; 0 for emphasis. A bold run
  that opens a paragraph or list item and ends in a full stop or colon is a label ("**Term frequency.**
  A review that ..."), defining only when the text after it opens like a definition ("A crosscoder is
  a ..."). Entries of a "Terms used in this note" section are glossary entries;
- page titles, the part before a colon ("Rings: Definition and Examples" names rings), except reading
  notes (pages with `authors` or `source`), whose titles are papers', and title heads several pages
  share (series such as "System Card");
- section headings that other pages use as phrases;
- recurring phrases of two to four words on at least five pages, without stop words at either end.

Terms are normalized with `textnorm.term_key`: case, plurals, hyphens and slashes, possessives, and the
spelling groups of `lint_terms.json` ("Data sets" and "dataset" are one term; "K-means" and "k means"
are one term). A parenthesized abbreviation becomes the term's alias ("Sparse autoencoder (SAE)").
Acronyms and names written with inner capitals (QuALITY, MAP, SAE) are matched case-sensitively, so the
word "quality" is not a use of the benchmark.

For each term, `terms.json` gives the display form, the key, the alias, the surface variants, the
sources, the pages that define it (with the kind, the strength, how directly the page owns the term,
the section and anchor, and the sentence), the canonical page, the definition, the pages that bold it
or use it as a heading, the pages that use it, and `unlinked_uses`. The canonical page is chosen by
ownership (a page titled with the term, then one tagged with it, then one whose slug contains it), then
definition strength, then course order: the courses in the order of `COURSES` in `app/routes.py`, each
course's topic outline, each topic page's article list, then the library, where reading notes go
oldest first so the note on the paper that introduced an idea leads.

A term is a glossary candidate (`glossary: true`) when it has a defining sentence and is used on at
least two pages or defined on two. A single word needs more: a title, a glossary entry, a defining label
or a strength-2 definition; and if more than 25 pages use it, a defining page whose title, tag or slug
names it (more than 60 pages: title or tag). `unlinked_uses` lists the pages that use the term but link
no page that defines it; it is filled only when the canonical page is titled with the term (or, for a
phrase, has it in its slug), so suggestions always point at the page that owns the concept.

Outputs: `terms.json`; `terms.md` (the most used glossary candidates, terms defined on several pages,
phrases used on ten or more pages that nothing defines, candidate links by page, sample entries); and
`glossary-draft.txt`, one candidate per line:

    term (ALIAS) | definition sentence | defining slug | related slugs

The definition is the defining page's own sentence with math as TeX (a `|` in it is written `\|`),
sometimes cut where a display formula follows; the related slugs are the other defining pages and pages that use the term as a
heading. The draft is not committed: a later step curates it into `app/content`.

Observed quality (November 2026): 746 glossary candidates (536 phrases, 210 single words; 398 owned by
library pages, 348 by course pages). In a random sample of 50 draft lines about 40 were usable as they
stand or with light editing; the rest had a defining sentence that does not define (a bold word in a
long sentence) or were section-label phrases. Candidate links: 790, almost all correct targets.

Using it:

- A reviewer curating the glossary works through `glossary-draft.txt` (or `terms.json` filtered on
  `glossary`), rewrites each definition in the house voice, and drops entries that are not terms. "Defined
  on several pages" in `terms.md` shows where pages give competing definitions: pick one wording and
  have the others link to the canonical page. "Used widely, defined nowhere" lists glossary gaps.
- A writing agent revising page X looks up the terms whose `unlinked_uses` contain X and links the
  first use of each to its canonical page (`[[canonical|term]]`), unless the page defines the term
  itself. When introducing a term, it checks `terms.json` for an existing definition and canonical page,
  links there instead of redefining, and bolds a term only where the page is its canonical home.

## Review ledger

`docs/review-ledger.tsv` records review passes: one row per page per pass, with `date`, `page` (slug),
`pass` (a name such as `prose-1`, `citations-1`), `reviewer` (`agent` or `human`, optionally
`:name`), `checks` (semicolon-separated), `verdict` (`pass`, `revise`, `fail`, `skip`) and `notes`. It is
plain tab-separated text, committed, editable by hand or by an agent; git keeps its history.

    python -m tools.analysis ledger add --page okapi-bm25 --pass prose-1 --reviewer agent:claude \
        --verdict revise --checks "voice; worked example; figures" --notes "split the IDF section"
    python -m tools.analysis ledger coverage                 # every pass in the ledger
    python -m tools.analysis ledger coverage --pass prose-1  # pages that pass has not reached

`add` validates the slug, reviewer and verdict and replaces tabs and newlines in free text. It also
records `content_sha256`, the SHA-256 of the page's file as git stores it (CRLF read as LF), so the row names
the exact text reviewed; the warehouse (`tools/db`, `review.ledger`) matches it to the page's revision. Rows
from before that column have seven fields and stay valid; `add` updates an older header line by itself.
`coverage` uses each page's latest row per pass.

**Pass registry.** Every pass is defined once in `docs/review-passes.tsv`: `pass`, `kind`, `checks` (what it
verified, one line), `since` (first date used) and `source` (the memo or doc that defines it). The kinds are
`verified` (mathematics re-derived, numbers recomputed independently), `source-checked` (claims and numbers
against the cited sources), `citations` (references and quotations), `editorial` (prose, structure or links, no
verification) and `second-opinion` (a blind re-review of reviewed pages). One kind per pass: the stronger when
a pass did two kinds of check (say so in `checks`), and `editorial` with "scope not recorded" when the evidence
does not show the scope. A row `pass@reviewer` (e.g. `review-2@agent:orchestrator`) overrides the pass for that
reviewer's rows, where one name was used for work of a different scope. `add` refuses a pass the registry does
not define. The registry and the ledger together give each page's review status on the site
(`app/review_status.py`).

## Modules

| File | Contents |
|---|---|
| `corpus.py` | the corpus model and `corpus.json` |
| `textstats.py` | words, sentences, syllables, quartiles |
| `inventory.py`, `links.py`, `refs.py`, `lint.py`, `overlap.py`, `terms.py`, `ledger.py` | one command each |
| `textnorm.py` | stemming (app/porter.py), term normalization, bold spans, course reading order |
| `run.py` | the command line (`python -m tools.analysis`) |
| `lint_terms.json` | spelling groups for lint (also used by `terms` to normalize) |
| `overlap_config.json` | boilerplate, template headings, series and datasets for `overlap` |
| `test_*.py`, `fixtures.py` | unit tests on fixture strings and small in-memory corpora |
