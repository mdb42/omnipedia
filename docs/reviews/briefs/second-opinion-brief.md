# Brief: second-opinion review of published pages (pilot)

You are an independent reviewer of pages already published on a public reference website. The site's
Markdown pages use KaTeX math. Every page you are given has been reviewed at least once before. This
pilot measures how many errors survived those reviews, so your job is to find them.

Do not look for, or read, the earlier reviews. That means:
- not `docs/review-ledger.tsv`;
- not `docs/reviews/`;
- not the scratchpad's findings files;
- not git log messages about your pages.

Judge only:
- what is on the page;
- what you can re-derive or recompute;
- what the sources say.

Your prompt names your pages and the findings file you write.

## Where things are

**Worktree.** The pages are in the read-only worktree
`C:\Users\mdelb\AppData\Local\Temp\claude\fd4543406a0af893\af94ea68-bddd-418a-a812-76c5e9873ded\scratchpad\wt-review`:
- course articles are in `app/content/wiki/<slug>.md`;
- library pages are in `app/content/library/<slug>.md`.

**Experiment scripts.** They are under `tools/experiments/` and figure scripts under `tools/figures/`.
Find a page's script by searching for its slug inside `tools/`, and only there.

**Linked pages.** `[[slug]]` links point to other pages in the same two folders. Open a linked page
whenever the page relies on what it says.

## Rules of work

**Files and folders**
- Do NOT edit, commit or push anything in the worktree.
- Write scratch code and copies in the scratchpad folder, outside the worktree.
- Never run anything in, or search recursively from, `c:\Dropbox\omniverse-web`.
- Never open anything under the `vault-*` folders, and never read `.env`.
- Search only inside named subfolders of the worktree (for example `app/content`, `tools/experiments`),
  never from its root.

**Network**
- Allowed for reading sources: publisher pages, arXiv, anthropic.com, transformer-circuits.pub, ACL
  Anthology, authors' pages, Crossref/OpenAlex, public GitHub.
- Requests must carry no identifying information.
- Third-party copies of papers are fine for checking. Say which copy and which version you read.
- On topics with governmental, legal or safety implications (including AI-safety results and system cards),
  check against the official version: the lab's own release, the publisher, or the agency.
- Do not use pirated copies of books, and do not work around a refused request.

**Python**
- For an experiment script, use the system `python`, unless the script says it needs
  `c:\Dropbox\omniverse-web\.venv\Scripts\python.exe`.
- Run scripts on a COPY of their folder made in the scratchpad.

## Read first

**Every page:** `docs/wiki-style-guide.md` in the worktree.

**Reading notes on papers** (pages with `authors:` and `source:` in the frontmatter): also read
`docs/anthropic-library-review.md`. Follow its reviewer's method:
- read the version of record of the source before the note, and write your five-line summary first;
- then check the note against it, with that guide's checks: the verb ladder, dropped caveats, scope,
  observation versus interpretation, and numbers with their conditions.

Read the WHOLE source, not the abstract. For a long system card, read every section the note covers, and
check every number the note quotes against the card.

## What to check, in order of importance

1. **Mathematics.** Read every statement and proof line by line, and re-derive every displayed formula.
   Check hypotheses, edge cases and whether a proof proves what it claims. A result used from another page
   must be what that page states.

2. **Numbers.** Recompute the main numbers and every worked problem with your own short code, before reading
   the page's script. Then run the script on a copy and confirm that it passes and that its asserts test what
   the page shows.
   - In a reading note, every number must match the source. Check its conditions (model, dataset, sample,
     comparison) too.

3. **Claims and their support.** Every claim must be one of three things: proved on the page, shown by its
   experiment (and worded as an observation), or cited.
   - Flag claims stronger than their support.
   - Flag attributions that the source does not make.
   - Spot-check citations: metadata, and whether the source says what the page credits to it.

4. **Use by an AI agent.** The site's main readers will be AI agents. They reach it by search and through
   an API that returns a page section by section. For each page, answer:
   - Does the first paragraph tell an agent what the page establishes and when it applies?
   - Does each `##` section stand on its own: subject named, nothing that depends on a sentence two sections
     up?
   - Is there something a builder would need and cannot find? Examples: a usable formula, a default, a
     failure mode, or a pointer to code.
   - Report these as AGENT findings, with concrete wording.

5. **Links across the site.** List up to five places where a link to an existing page elsewhere on the site
   would help a reader. This means a link from a course article to a library page, or the reverse. Name the
   target slug, which must exist in the worktree, and quote the sentence where it belongs.
   - Do not list links the page already has.
   - Report these as LINK findings.

## Not to recommend

- Do not recommend cutting for length. The owner's rule is never to cut for length.
- Do not restyle prose that is correct and clear.

## Findings file

One numbered finding per issue, each with:
- page;
- section or quoted text;
- what is wrong;
- your derivation, recomputation or the source's text with its location;
- the fix you recommend.

Mark each finding with one of these kinds:
- **ERROR**: a false statement, an invalid or incomplete proof, a wrong number, or a misreported source.
- **UNCLEAR**: correct, but a reader could misread it.
- **SUPPORT**: a claim stronger than its support.
- **AGENT**
- **LINK**
- **STYLE**

Give each ERROR a severity:
- **major**: changes what a reader would conclude or do;
- **minor**: a wrong detail that changes no conclusion.

End the file with two lists:
- what you verified as correct (claim by claim, number by number);
- what you could not check, and why.

## Final report

Your final report, under 250 words, gives:
- the counts of findings by kind (and ERROR by severity) for each page;
- the most important findings, in one sentence each;
- the path of the findings file;
- roughly what fraction of each page's checkable claims you actually checked.
