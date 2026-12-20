# Brief: site-wide pass for agent use (opening-1, changes-1)

The site's main readers are AI agents. They reach it through search and through an API and MCP tools that
return a page section by section, together with the page's review status. A blind pilot of 15 random pages
(`docs/reviews/2026-11-23-second-opinion-pilot.md`) found few errors: 14, all minor. But on every page the
first paragraph introduced the topic instead of stating what the page establishes. This pass fixes that across
the site, adds useful links, and checks what changed since each page's last review.

Your prompt names a batch file. It lists:
- your pages, each with its review status;
- link candidates for them.

## Where things are

**Worktree.** `C:\Users\mdelb\AppData\Local\Temp\claude\fd4543406a0af893\af94ea68-bddd-418a-a812-76c5e9873ded\scratchpad\wt-pass`
(branch `site-pass-1`). Other agents are editing their own batches in it at the same time.

**Pages.** `app/content/library/<slug>.md` and `app/content/wiki/<slug>.md`.

**Read first:**
- `docs/wiki-style-guide.md`, including its rule on first paragraphs;
- for reading notes on papers, `docs/anthropic-library-review.md`: the verb ladder, numbers with their
  conditions, observation versus interpretation, and our own work labeled as ours;
- `docs/reviews/briefs/opening-rule.md`.

**Examples of finished openings** (from the pilot):
- `red-teaming-language-models-to-reduce-harms`;
- `claude-haiku-5-5-system-card`;
- `tracing-attention-computation-through-feature-interactions`;
- `confidence-intervals-for-a-mean`.

## For each page, in order

### 1. Changes since the last review (pass `changes-1`)

Your batch file gives, for each page, the date of its last review and the number of commits that touched the
page on or after that date. A count of 0 means skip this step. Otherwise do it, whatever the review status
says; a status of "unknown" is not "unchanged". Ignore the commit that recorded the review itself: the same
date, with a message naming the review. Ignore commits that only touched links, tags, whitespace or the
References formatting.

Run `git log --since="<last reviewed date> 00:00" -p -- <file>` (the time matters: without it, commits made earlier on the review day are missed) in the worktree to see what changed after the page's
last review. Your batch file gives that date. These git commands only read, and are allowed.

If anything other than links, tags or whitespace changed:
- check each changed claim, number and quotation against the cited source (fetch it), or recompute it;
- fix what is wrong;
- record `changes-1` for the page.

If nothing substantive changed, skip this step and record nothing for it.

### 2. The opening (pass `opening-1`)

**Paragraph 1: the answer**
- At most about 120 words, counting each `$...$` math span as one word.
- States what the page establishes: its main results, stated concretely, and when they apply.
- For a reading note:
  - who, what venue and when;
  - the main findings at the paper's strength, with numbers and their conditions;
  - the main limits.

**Paragraph 2: everything else.** The old hook, background, caveats and quotations, in the same order as
before.

**Do not cut, only split.** Every sentence of the old opening stays or moves.

**Check paragraph 1.**
- Every claim in it must match the page body.
- For a reading note, also check the numbers in paragraph 1 against the source itself. Fetch the
  `source:` URL, or the version of record the note names.
- If the body itself turns out to be wrong, fix the body too.

**Keep the summary consistent.** The frontmatter `summary:` must not contradict paragraph 1. Fix it if it does,
keeping it about the same length.

**When to leave it alone.** If the page already opens with a short paragraph that states its results, do not
rewrite it. Record `opening-1` anyway, with the note "already conforming".

### 3. Links

For each link candidate in your batch file, open the target page and decide:
- **Accept** if the target genuinely explains something your page relies on or mentions. Add the link with
  a sentence of real content, in the passage named, or where it fits best.
- **Reject** filler.

Also add any clearly useful link you notice yourself, especially from a reading note to the course or library
page that explains a method it uses (a statistic, a retrieval method, an algorithm).

Rules for links:
- Use only slugs that exist.
- Add links only on your own pages.
- Add at most about 5 new links per page.

### 4. A read-through

Read the whole page once. Fix any obvious error you notice: a number that disagrees with itself elsewhere on
the page, a broken sentence, broken Markdown or math, a wrong section reference.

You are not asked to re-review the page in full. Do not rewrite sections that are correct.

### 5. Stop and ask instead of editing

Do not edit these pages; if one is in your batch, report it instead:
- `claudes-constitution`;
- `written-principles-and-model-behavior` (the evidence map);
- collection or unit pages (`type: topic`);
- pages tagged `unreviewed` (the owner's rule for biology-design posts: a short findings report with the
  "Not reviewed" disclaimer at the top, nothing beyond the post). Skip them entirely and record nothing.

Write a note in your report instead of editing when either of these happens:
- a fix would change a page's findings at the level of its conclusion;
- you cannot verify something.

## Rules

**Git**
- No git commands that change state: no add, commit, stash, reset, checkout, merge or push.
- Read-only git (`log`, `show`, `diff`) is fine.
- Edit only your batch's pages.

**Sources and the network**
- Allowed for sources. Requests must carry no identifying information.
- Third-party copies of papers are fine for checking. Name the copy.
- For topics with governmental, legal or safety implications (including AI-safety results and system cards),
  check against the official release.
- Never use pirated copies, and never work around a refused request.
- If a tool or a safety classifier refuses a source or an analysis, stop work on that page. Do not retry, use
  another tool (curl and the like), rephrase, or narrow the request to get past it. Leave the page unedited,
  record nothing for it, and report it.

**Files and folders**
- Never run anything in, or search recursively from, `c:\Dropbox\omniverse-web`.
- No `vault-*` folders, and never read `.env`.
- Search only named subfolders of the worktree.

**Editing pages.** Edit pages with the Edit tool or a Python script saved to a file. Never pass page text, and above all LaTeX, through shell-quoted strings (sed, echo, python -c, heredocs): escapes such as \t, \r, \n, \b and \f in commands like \to, \rvert, \nabla, \beta and \frac turn into control characters. Before finishing, check that your pages contain no tab or other control character.

**Scratch files.** Keep every scratch file (copies, downloads, helper scripts) in your own folder `scratchpadNN\` (NN = your batch number), never in the scratchpad root, where other agents work.

**Python.** Use `c:\Dropbox\omniverse-web\.venv\Scripts\python.exe` if you need it.

**House style.** No em-dashes in our prose. Never cut for length. Describe Anthropic and every author neutrally.

## Records

Write a file named exactly `ledger-batch-NN.tsv` (NN = your batch number) next to your batch file, with one line per page per pass that applies. Each
line has three tab-separated fields: `slug`, then `pass` (`opening-1` or `changes-1`), then `notes`. The notes
field is one line: what changed, and anything checked against the source.

## Report

Your final report, under 250 words, gives:
- the pages done;
- the number of openings rewritten, or found already conforming;
- links added and rejected;
- `changes-1` checks done, and the errors they found;
- any other errors fixed;
- anything left for the orchestrator: pages not edited and why, and doubts you could not resolve.

## Addendum: course articles and library explainers (no `authors:` field)

These pages explain a method rather than summarize a paper. The steps are the same, with these differences.

**Step 2, paragraph 1**
- State what the page establishes: the definitions and results it proves or derives (give the key formula), the
  main numbers from its experiments with their conditions (collection, settings, seeds), and when the method
  applies or fails.
- For a course article from the owner's coursework, keep the course framing in paragraph 2. Do not drop it.

**Checking paragraph 1**
- Every claim must match the page body. Every number must match the page's experiment output.
- The script is named in the page's text or found under `tools/experiments/`. Search for the slug only inside
  that folder.
- Prefer the script's saved output (a JSON or text file next to it). Run the script on a copy in the
  scratchpad only if it is quick (under about two minutes), using the Python its README names.
- Do not re-derive the whole page.

**Step 1, changes since the last review**
- For a changed derivation, check it line by line.
- For a changed number, recompute it or find it in the script output.
- For a changed citation, check it against the source.

**Links.** Prefer links from these pages to the library and reading notes that use or extend the method, for
example a ranking method used in a paper that the library notes.

**Batches.** Batches of these pages hold at most 6 pages, because the pages are long.
