# Information Retrieval part 18, Queries and Conversations (2026-12-23)

Part 18 has a part page and six articles.

- **Revised under the revised style guide:** Query Performance Prediction, Deciding Whether to Retrieve and Rewriting Questions in a Conversation.
- **Written for the first time, at the owner's request** (2026-12-23, "I'd love to prepare the new pages as well"): Asking Clarifying Questions, Query Intent and Segmentation and Query Autocompletion. They had been planned since the part was laid out.

## Method

1. **Baseline.** The main session ran the three existing scripts from a detached checkout of main (4cc2c637). Each passed its page check, and every tracked JSON file reproduced byte for byte.
2. **Revisions.** Each existing article went through these steps, as in parts 2 to 17:
   - a writer under the shared brief;
   - a fact diff against the live page and a spot check by the main session;
   - an independent reviewer, who reran the page's script from its own checkout and checked the sources;
   - a fix round by the writer;
   - a re-check whenever the fix round added results.
3. **New articles.** Each new page went through these phases:
   - **Phase 1 (design).** A writer read widely, then wrote a plan: sources with locations, outline, proofs and an experiment design with predictions.
   - **Design review.** The main session reviewed each design against how its data were built:
     - **Clarifying questions:** a "best question" chosen on the judgments it was scored on became an upper bound, and a held-out choice became the comparison.
     - **Query intent:** the ORCAS-I gold labels drew on the clicked page in doubtful cases, and the page states that where its results are.
     - **Autocompletion:** this site's links were written by the site's writers, not typed by searchers. A link's date is not its page's creation date, so the time split was dropped.
   - **Freezing.** Each writer froze the amended design in `tools/experiments/queries-and-conversations/prereg/`, with its SHA-256 recorded, before running:

     | Design | SHA-256 | Frozen (UTC) |
     |---|---|---|
     | `asking-clarifying-questions.md` | `743ae654…` | 13:46:39 |
     | `query-autocompletion.md` | `57883222…` | 13:47:56 |
     | `query-intent-and-segmentation.md` | `bd8ddfb1…` | 13:49:41 |

     Each script now asserts its design file's hash. `.gitattributes` keeps these files byte for byte.
   - **Phase 2.** The writer built the script and the page. Then came an independent review, a fix round and a re-check.
4. **The part page** was rewritten last, against the six final articles, and reviewed sentence by sentence against them.

## What the reviews found

| Page | Must-fixes (first review) | Further rounds |
|---|---|---|
| Query Performance Prediction | 4 | none |
| Deciding Whether to Retrieve | 5 | re-check 4, re-check 2 none |
| Rewriting Questions in a Conversation | 2 | re-check none (two optional fixes applied) |
| Asking Clarifying Questions | 8 | re-check none |
| Query Intent and Segmentation | 6 | re-check none |
| Query Autocompletion | 9 | re-check 1 (wording), final none |
| Queries and Conversations (part page) | 2 | none |

- **Claims made without tests.** Two revised pages compared gates or rewrites with no test, or with uncorrected p-values. Once paired tests and Holm's correction per stated family were added, "significant" results on Deciding Whether to Retrieve fell from 11 to 2 gate gains plus one per-relation loss. On Rewriting Questions, "all history was worse than none" became a small average loss over 30 seeds. A new assert caught a p-value misrounded by writer and reviewer alike (0.0074996 printed as 0.008; the page now says p < 0.01).
- **Old claims corrected against their papers.**
  - The 2002 clarity paper proposed setting weak queries aside "for special treatment", not selective expansion.
  - Mallen et al.: the metric is in §3.1, and GPT-3 was zero-shot.
  - FLARE and Kadavath et al. had been stated above their strength.
- **New pages: design changes after the run.**
  - **Query intent:** a tokenizer reading of "www" was chosen after the first run. It now sits beside the registered reading, which is primary.
  - **Query autocompletion:** a frozen check failed as worded (349 events). It is reported, together with its replacement.
- **New pages: universals and missing conditions.** Most of the remaining must-fixes were claims made universal or stripped of conditions in openings and closings.
- **Predictions on the new pages.** Every outcome is reported, including those that failed.
  - **Clarifying questions:** 8 of 13 held.
  - **Query intent:** most Cranfield and ORCAS-I predictions failed.
  - **Autocompletion:**
    - Alphabetical order beat the most popular completion on the per-page test.
    - The keystroke optimum was 18.7% below it, against a predicted 5%.

## Found on the site

- **Instant search** hid its list for any query with a colon after a word (`\w:` in `app/static/js/search-ui.js`). That covered 316 of the 1,101 titles that links use unchanged, for example "Constitutional AI: Harmlessness from AI Feedback". It was fixed in #415. The autocompletion page dates its numbers to commit 4cc2c637.
- **The bibliography parser** read a title beginning "In" ("In a few words: …") as an "In" clause and filed the work as untitled. It is fixed in this PR, with no locked id changed. The part page's note under its References had been parsed as a work, both the old note and its rewrite. The note is gone, and the old id is recorded as removed (not a work).

## Left for later

- **A citation not consulted.** DeLong, DeLong and Clarke-Pearson (1988) could not be read. Deciding Whether to Retrieve describes the paired AUROC computation without crediting it.
- **A run tied to one commit.** The autocompletion script reads the working tree, and its page's numbers are those of commit 4cc2c637's library. The README says how to rerun it there.
- **Instant search and the last word.** A fully typed last word is matched as a prefix until a space follows: 745 of 783 visible titles were listed without the space. This is unchanged and recorded on the autocompletion page.
- **Untested causes.** The pages mark their untested causes as the site's reading, and the memos list them. They join `vault-claude/open-causes.md` for the audit pass.
