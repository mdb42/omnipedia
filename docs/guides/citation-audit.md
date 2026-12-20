# Citation audit

How to audit a published wiki article for citation accuracy and fix what is wrong. All ten CSC 790
topics went through this in November 2026 (records in `vault-library/citations/citations-N-<topic>.md`). Run
it on every new article or topic before it ships. One topic per branch and PR. The work splits
well across parallel agents at two or three articles each.

## 1. Audit

Read the article in full, and [the style guide](style-guide.md).

- **Bibliography.** Check every entry (authors, year, title, venue, volume and issue, pages,
  edition) against the publisher, Crossref (`https://api.crossref.org/works?query.bibliographic=`),
  DBLP, or the author's page. Crossref metadata is occasionally wrong. For example, it gives
  Robertson and Zaragoza (2009) as volume 4, pages 1 to 174; the paper and the publisher give
  3(4), 333 to 389. When sources disagree, prefer the paper itself.
- **Every reference is cited, and every citation has a reference.** Listed-but-uncited entries
  were the most common finding. Topic landing pages are the exception: their References are a
  reading list.
- **Attributions.** Check that each claim credited to a source is what the source says (the
  abstract at least, and the relevant section when available). Overstated findings were the
  second most common problem. Typical cases:
  - "found X" when the paper found X on three collections;
  - "introduced" when the paper only used something;
  - "proved" when the paper argued.
- **Textbook credits.** Check that examples credited to Manning, Raghavan and Schütze (2008)
  actually appear in the book, and that section numbers are right. Several worked examples
  matched lecture slides rather than the book. Those are presented as our own extension of the
  book's example, and slides are never cited. `nlp.stanford.edu` often refuses connections; the
  Wayback Machine has the IR-book PDFs and HTML.
- **Numbers.** Recompute every worked example, table and figure, and run every code block.
  Re-run the experiment scripts in `tools/experiments/` that produced the article's figures, and
  report any figure that does not reproduce.
- **Precision.** Look for misleading absolutes ("always", "never", "only", "must"), present-tense
  claims about current systems that may be stale (verify against current official documentation),
  and contradictions with the articles it links to.
- **Site-derived figures** (counts of this site's pages and links) go stale as the wiki grows.
  Frame them as dated snapshots ("when the site had 82 pages").

## 2. Decide and edit

Record each finding as APPLY, APPLY MODIFIED, or REJECT, with a short reason.

- Fix real errors, and absolutes a careful expert would object to, with the smallest edit that
  makes the sentence true. Do not add hedging to a correct simplification, do not bloat
  introductions, and keep the article's voice.
- Add a new citation only when it directly supports a sentence. Put it in References in the same
  format, alphabetical. Never put search-result URLs into articles.
- Do not edit the author's personal sections (homework, course lessons, project write-ups). Report
  anything wrong in them under "For the author".
- Never open `reports/term_paper/` or Goodreads reviewer data. Goodreads project claims are checked
  only for agreement between articles. Keep James R. Brown's credit intact.
- Skip diagrams, images and new code; those are separate passes.
- Preserve the file's line endings and frontmatter.
- Afterwards, grep the changed lines for the style guide's hard rules (em-dashes, banned words,
  contractions, reader "you"). Check that any new `[[slug]]` exists.

## 3. Record

Write one record per article, and collect a topic's records into `vault-library/citations/citations-N-<topic>.md`
with the articles separated by `---`. Each record takes this shape:

    # Citation audit: <Title> (/wiki/<slug>)
    ## References checked
    (one line per reference: OK, or FIXED: old -> new, with the evidence)
    ## Findings and decisions
    | # | Finding | Decision | Reason / new wording |
    ## Recomputed
    (examples, numbers and code re-run, and results)
    ## For the author
    (issues in personal sections, and things that could not be verified)

Then run the smoke test and the search tests (see `CLAUDE.md`), and open the PR. The PR description
lists the substantive fixes.
