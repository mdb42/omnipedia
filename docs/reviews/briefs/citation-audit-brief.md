# Brief: citation audit of one unit, after the reference pass

You audit the citations of one unit of course pages on a personal reference website (Markdown in
`app/content/wiki/`), and rerun its experiments. The pages were just rewritten in a "reference" style and
independently reviewed for their mathematics. That review could not open many sources, so references were
often cut back to "book and chapter", some attributions rest on a writer's or reviewer's memory, and long
seeded experiments were mostly not rerun. Your job is to close that gap for your unit.

The governing procedure is `docs/citation-audit.md` in the worktree. Read it in full first, and
`docs/wiki-style-guide.md` (sections "Reference over instruction" and "Sources and accuracy"). Where this
brief and that document differ, this brief wins.

## Where you work

A shared git worktree for the course; your prompt names it, the branch, your unit's topic page and
articles, and your unit's review findings file(s). Other auditors work on OTHER units there at the same
time. Therefore:
- Edit ONLY your unit's pages and the experiment scripts and data that belong to them.
- Every git command names its paths: `git commit -m "..." -- <paths>` (`git add <path>` first for a new
  file). Never `git add -A`, `git add .`, `git stash`, `git checkout`, `git reset`, `git merge`, `git rebase`,
  never amend, never push. If git reports `index.lock`, wait and retry.
- Do not touch `docs/review-ledger.tsv`, `app/content/pages.lock.json`, `app/content/bibliography/`,
  `app/static/wiki/blob-manifest.json`, or anything in the main checkout `c:\Dropbox\omniverse-web`.
  Never search recursively from that checkout or inside its `vault-*` folders (private files).
- Mind the working directory of every shell command (one command per run, absolute paths). Run
  experiments on a COPY of the scripts folder in a scratch directory outside the worktree, so that no data
  file in the worktree is rewritten by accident.
- Files have CRLF line endings: use the Edit tool for page edits and keep line endings.
- Requests to outside services must carry no information about this project or its owner (no names,
  no email address in a User-Agent or `mailto` parameter).

## What to do

1. **Start from what is known to be unverified.** Read your unit's review findings file(s): each ends with a
   "Could not verify" or "Not verified" list, and the findings mark statements written "from memory". Read
   the unit's commits (`git log --oneline -- <your pages>`) for what the writers said they could not
   confirm. Make a list; it is your minimum.

2. **Every reference entry** on every page of your unit: check authors, year, title, venue, volume, issue,
   pages and edition against the publisher's page, Crossref
   (`https://api.crossref.org/works?query.bibliographic=...`), DBLP, or the author's own page. Prefer the
   paper itself when sources disagree. Fix what is wrong, with the evidence in your record.

3. **Cited and listed.** Every in-text citation has a reference entry, and every reference entry is cited
   in the text (topic pages are exempt: their References are a reading list). Fix by adding the missing
   entry (only for a real, confirmed work) or by removing an uncited one.

4. **Attributions.** For every claim credited to a source (what a paper found, introduced, proved,
   recommended; a quoted figure; a quotation), open the source: the full text when it is openly available
   (author copies, arXiv, institutional repositories, publisher open access, the Wayback Machine), otherwise
   the abstract. Confirm that the source says it, to the stated strength. Typical faults: "found X" when it
   was found on some collections; "introduced" when the paper only used it; "proved" when it argued; a
   number that is not in the paper. Fix with the smallest edit that makes the sentence true.
   - The course texts are available: Manning, Raghavan and Schütze, *Introduction to Information Retrieval*
     (2008), through the Wayback Machine (`nlp.stanford.edu/IR-book/`, PDF and HTML); Grinstead and Snell,
     *Introduction to Probability*, free from the AMS and Dartmouth; Poli, Langdon and McPhee, *A Field Guide
     to Genetic Programming*; Leskovec, Rajaraman and Ullman, *Mining of Massive Datasets*; Boyd and
     Vandenberghe, *Convex Optimization*; Hansen's CMA-ES tutorial on arXiv. Use them.
   - **Restore precision where you can confirm it.** The reference pass removed theorem, section, equation,
     exercise and page numbers that nobody had confirmed. Where you open the source and find the exact
     location, put it back (in the text and, if the entry carries one, in the reference). Where you cannot
     open the source, leave the citation at book-and-chapter level and record it as unverified. Never
     state a number from memory.
   - Quotations: a verbatim quotation must be confirmed from the source or turned into a paraphrase.

5. **Precision and staleness** as in `docs/citation-audit.md`: misleading absolutes; present-tense claims
   about current systems (check current official documentation); contradictions with linked articles;
   counts of this site's own pages framed as dated snapshots.

6. **Rerun the experiments.** List the scripts of your unit (the pages name them; each unit has a folder
   under `tools/experiments/`, with a README). Copy the folder to a scratch directory outside the worktree
   and run EVERY script of the unit there in full (system `python`, or
   `c:\Dropbox\omniverse-web\.venv\Scripts\python.exe` when a script needs `ir_datasets` or the site's own
   code; NLTK data for Reuters and others is at
   `C:\Users\mdelb\AppData\Local\Temp\claude\fd4543406a0af893\af94ea68-bddd-418a-a812-76c5e9873ded\scratchpad\nltk_data`:
   set `NLTK_DATA` to it). Scripts that take long run in the background while you do the rest; give any
   single script up to 90 minutes, and say which you stopped. Do not run scripts that fetch from the live
   web (crawlers, monitors) or that need hardware timing; list them as not run. Then:
   - compare each regenerated data file with the committed one (parse and diff values; byte-identical is
     the goal for seeded scripts);
   - compare the printed tables with the numbers on the pages;
   - for every disagreement decide which is right. If the script is deterministic and the page is stale,
     update the page (and the committed data file) to the rerun's value and say so; if the script is not
     reproducible (differs between two runs), find the cause (unseeded randomness, hash ordering, thread
     timing), fix it at the source if the fix is small and safe, and report; otherwise report without
     changing the page.
   Do not regenerate figures (SVG files); if a figure's printed numbers no longer match its data, report it.

7. **Decide and edit** as in section 2 of `docs/citation-audit.md` (APPLY, APPLY MODIFIED, REJECT with a
   reason; smallest edit; no hedging of correct statements; keep the article's voice). The project and
   course-work sections describe the site owner's own work: describe it by context, never as bugs or
   failures, and report anything doubtful in them under "For the author" instead of rewriting them.
   Add a new reference only when it directly supports a sentence and you have confirmed it exists as cited.
   Do not cut content for length.

8. **Record.** Write one record per article, in the shape given in section 3 of `docs/citation-audit.md`
   (References checked; Findings and decisions; Recomputed; For the author), all of the unit's records in
   one file, articles separated by `---`, at the path your prompt names (outside the repository). Under
   "References checked" give the evidence for each (the URL or identifier you checked it against). End the
   file with a list "Still unverified" (source, what is claimed, why it could not be checked).

9. **Checks before committing:** your pages render through the site's loader (`app/wiki.py`) with no new
   unresolved links, tables intact, `$` balanced, nothing after References; the scripts you changed pass;
   run `c:\Dropbox\omniverse-web\.venv\Scripts\python.exe tools/search/test_search.py` from the worktree and
   report its last line.

Commit your unit in one commit (two if you changed data files: pages and scripts first, data second):

    <COURSE CODE> <unit title>: citation audit

    <the substantive fixes, one line each>

    Written-by: Claude Fable 5.2 (agent)
    Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>

## Report (compact; the detail is in the record file)

The commit hash(es); counts (references checked / fixed / added / removed; attributions checked / changed;
locations restored; items still unverified); every factual error you fixed, one line each; every number
that changed with old and new values; the experiment reruns (scripts run, reproduced or not, time taken,
not run and why); references added, removed or changed (the bibliography lock is refreshed later); anything
for the author; anything in another unit's files that needs attention.

## Practical notes from earlier auditors

- The Wayback Machine, Crossref and Semantic Scholar return HTTP 429 intermittently, and DBLP's API sits
  behind a bot check. OpenAlex (`https://api.openalex.org/works/doi:<doi>`) gives metadata and abstracts
  reliably. WebFetch reaches some author-page PDFs that curl cannot (it saves the binary; extract the text
  with a PDF library).
- An interpreter that has both `ir_datasets` and scipy: the repository `.venv` Python with scipy installed
  by `pip install --target <a scratch folder>` and that folder put on `PYTHONPATH`. Add nothing to the
  `.venv` itself.
- Do not fetch the site owner's own GitHub repositories: the request would carry the owner's account name.
  Check course-work sections against the scripts in this repository instead.
