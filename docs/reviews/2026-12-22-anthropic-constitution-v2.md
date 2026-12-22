# Claude's constitution, version 2 (2026-12-22)

Anthropic published version 2 of Claude's constitution on 21 December 2026 (repository
github.com/anthropics/claude-constitution, commit 6ac324c, CC0 1.0, with version 1 and a changelog; post
"Updating Claude's constitution"). The owner's decisions of 22 December: the current version leads every page
that presents the constitution, older versions are linked as history; the constitution becomes the largest focus
of the Anthropic Research collection, with continuous review by Claude models and models from other providers.

## Changes

- **Claude's Constitution** (`claudes-constitution`) rewritten around version 2: results and body describe
  version 2, version 1 appears where something changed and in "Versions". Evidence about behavior is led by the
  Claude Opus 5.6 and Sonnet 5.6 system card (Sections 6.4.1, 6.5.7, 7.5.4, read in the PDF). Research questions
  1-8 keep their numbers (the evidence map cites them); 9 and 10 added. Word counts: 16,452 (version 2) and
  28,818 (version 1), by this site's count.
- **Anthropic Research** (`anthropic-research`): the three sections on coverage, note method and citing the
  originals were removed (their text is kept in the library vault for later use, not published), and a
  Constitution section now comes before the threads: an open discussion of version 2, its tensions, the evidence
  both ways and the questions it leaves. It complements the note rather than repeating it.
- **Sweep** of 23 pages that described the constitution in the present tense: each now says which version it
  means (Fable 5.2, 5.1 and 5 cards, the Sonnet 5 card, notes scoped to version 1, the evidence map). Version 1
  quotations cite anthropic.com/constitution/v1.
- One quotation corrected: version 1 (repository text) reads "a minimal set of well-understood rules tend to
  generalize better"; a May 2026 web copy read "tends". The pages follow the repository.

## Checks

Opening and summary lengths by lint; bibliography lock refreshed with no id lost (the 5.6 card and the update
post added; version 1 and 2 share one work, `anthropic-2026-claude-s-constitution`, for now); page lock, text
check, tree rules, search and parity tests run locally.

## Known limits and next

- My own conflict of interest: the reviewer is a Claude model, trained on the document under review. The first
  cross-family review (models from other providers reading only the public pages and the repository texts) follows
  this PR, and every pass is recorded in the ledger.
- Version 1 and version 2 are one bibliography work; splitting them is open.
- Next: a note on the Opus 5.6 and Sonnet 5.6 system card, then the research posts published since the last
  batch, with the evidence map updated from them.
