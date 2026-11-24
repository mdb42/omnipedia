# Second-opinion pilot (23 November 2026)

## Question

Every published page had already been reviewed at least once. How many errors survived those reviews, and
is a second full review of the site worth its cost?

## Method

**Sample.** 15 pages, drawn at random (seed 20261123) within five strata:

| Stratum | Pages drawn |
|---|---|
| Anthropic reading notes | 4 |
| Algebra/statistics course pages | 3 |
| IR/EC course pages | 3 |
| Library explainers | 3 |
| Language Models from Scratch / AI-memory pages | 2 |

`claudes-constitution` and the evidence map were excluded from the draw.

**Reviewers.** Seven agents (Claude Opus 5.5). None could see the ledger, the earlier review memos or the git
history of their pages.

**What each reviewer did:**
- re-derived the mathematics;
- recomputed the numbers before reading the scripts, then ran the scripts on copies;
- read every reading note's source in its version of record;
- checked claims against their support;
- added two new checks: usefulness to an AI agent, and links between the course and library halves of the
  site.

The same agents then applied their findings, and the orchestrator read the diff.

## Results

| Stratum | Pages | ERROR (all minor) | Notable |
|---|---|---|---|
| Anthropic notes | 4 | 5 | Red teaming 2022: the "prompted" model was the context-distilled HHH model; a system-card table-of-contents claim was false |
| Algebra/statistics | 3 | 1 | "every group" for "every finite group" |
| IR/EC | 3 | 2 | galloping bound at delta = 0; "nearly always" where the rate is 0.44 |
| Library explainers | 3 | 2 | citation location; summary range |
| LM / memory | 2 | 4 | the LAMA note's opening reversed the authors' stance |

Every script passed. No major error was found, but some reading-note errors misreported a source.

**Universal finding.** Every reviewer independently reported that opening paragraphs introduced the topic
rather than stating what the page establishes. That leaves an agent that reads only the opening, or one
section, without the result.

## Changes

**Pages**
- All 15 pages corrected.
- Each now opens with a results paragraph of about 105 to 130 words, with the earlier hook moved to the second
  paragraph and nothing cut.
- Builders' recipes or defaults added where they were missing.
- 50 new link targets added, mostly between the course and library halves of the site.

**Scripts.** Asserts were added to the scripts that printed headline numbers without checking them.

**Evidence map** (owner authorized)
- Red teaming 2022 recoded from Yes to Partly.
- Counts changed from 70/17/66 to 69/18/66.
- The rater-agreement wording now quotes the paper.

**Ledger.** Recorded as pass `second-opinion-1`.

## Lessons for the site-wide pass

1. **A brief's rule is not enough.** The first instruction ("state results in the first paragraph") made the
   openings grow to 200 to 390 words. A length limit was needed: about 120 words, counting a maths span as
   one word. It should be a lint check, not only a brief rule.
2. **Ledger rows must say what their pass checked.** Rows with an empty `checks` field led the orchestrator to
   underestimate the review the reading notes had had (pass `research-1` was a full panel review against
   sources; see `docs/anthropic-library-review.md`).
3. **Use the right copy of a source.** Third-party copies of papers are acceptable for checking. On topics with
   governmental, legal or safety implications, use the official version.
