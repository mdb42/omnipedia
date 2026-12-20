# Brief: apply your second-opinion findings

You may now EDIT the pages you reviewed. Work in the same worktree:
`C:\Users\mdelb\AppData\Local\Temp\claude\fd4543406a0af893\af94ea68-bddd-418a-a812-76c5e9873ded\scratchpad\wt-review`
(branch `site-review-pilot`). Other reviewers are editing their own pages in the same worktree at the same time.

## Rules

**Git**
- Do NOT commit, stash, reset, check out, or run any other git command that changes state. The orchestrator
  commits.

**What you may edit**
- Edit only the pages you reviewed.
- You may also edit their experiment or figure scripts and outputs.
- On a page someone else reviewed, only add a link sentence, and only where your LINK finding names that page.
- Never edit `claudes-constitution`.
- Edit `written-principles-and-model-behavior` (the evidence map) only if your prompt says so.

**Unchanged from the review brief**
- Network and copyright rules.
- No running anything in, or searching recursively from, `c:\Dropbox\omniverse-web`.
- No `vault-*` folders, no `.env`.

## What to apply

**Fixes**
- Apply every ERROR, SUPPORT and UNCLEAR finding, after re-checking it against the source or your
  derivation.
- If re-checking shows a finding was wrong, do not apply it. Say why in your report.

**AGENT findings**
- Rewrite the first paragraph so that an agent reading only that paragraph knows what the page establishes,
  its main result or results stated concretely (a formula, a number with its conditions, or the paper's
  finding at the paper's strength), and when it applies.
  - Keep it to one paragraph of plain prose. Do not add a heading.
  - Keep the article's existing opening question or hook if it has one; the statement of results can follow it
    within the paragraph, or be the paragraph's second half.
- Add what a builder would need (a short recipe, a default, a pointer to code) where your finding asked for it.
  Put it in the section it belongs to, or in a short `## In practice` section placed after the main exposition
  and before Worked problems / References.
- Make sections stand alone where you found they do not.

**LINK findings**
- Add each link with a sentence of real content, where the target says what you claim it says (open it).
- Use `[[slug]]` or `[[slug|text]]`.
- A link must earn its place. Skip any that would be filler.

**Scripts**
- Where you found headline numbers printed but not asserted, add asserts.
- Re-run every script you touched, on the worktree copy this time. Use system `python`, or the repo `.venv`
  if the script says so.
- Confirm that the scripts pass and that every number on the page still matches their output.

**Re-read what you changed**
- Before finishing, read your edited pages top to bottom.
- Look for the errors that fixes typically introduce: swapped numbers, a changed number left stale elsewhere
  on the page, broken Markdown or math, links to slugs that do not exist, and a new claim stronger than its
  source.
- Check every `[[slug]]` you added exists in `app/content/wiki/` or `app/content/library/`.

## House style

Follow `docs/wiki-style-guide.md`. In particular, never use em-dashes in our own prose, and never cut for
length.

## Report

Append a section `## Fixes applied` to your findings file. List each finding by number, mark it applied,
partly applied or not applied, and give one line on what changed or why not.

Your final report, under 200 words, gives:
- the counts of findings applied and not applied;
- anything the orchestrator must know, such as changes to other pages, or a script that changed a number.
