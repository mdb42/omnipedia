# Style guide: decisions and open items

This record accompanies the first draft of the library style guide, written on 18 December 2026.
The draft keeps most rules of the wiki style guide. It resolves that guide's five contradictions in
favor of the owner's section of 15 November 2026, moves pass procedure out, and extends the
Anthropic review guide's writing standard to every page. It adds rules drawn from the live pages
and from the reading list. Nineteen items wait for the owner. Limits: the draft was written
without `CLAUDE.md`, the lint configuration or the end of any live page, and its attributions to
the reading list are unverified.

## What the draft was written from

| Source | How it was read |
|---|---|
| `docs/guides/wiki-style-guide.md` | In full |
| `docs/anthropic-library-review.md` | In full |
| `docs/reviews/2026-11-23-second-opinion-pilot.md` | In full |
| `app/mcp.py` | In full |
| Nine live pages (home, `symmetric-groups`, `confidence-intervals`, `credible-intervals`, the Constitutional AI note, the Anthropic collection page, the evidence map, `llms.txt`, two search result pages) | In part, as extracted browser text cut off by length |
| The six-batch reading list | From recall, search excerpts or a fetch tool's digest. By the review guide's rule, none of these counts as read |
| `CLAUDE.md`, the lint configuration, any experiment page | Not seen |

## Contradictions in the wiki guide, and how each was resolved

The owner's section "Reference over instruction" said it won any disagreement, so it decides each
row.

| Earlier rule | Later rule | In the draft |
|---|---|---|
| Open with an example, then formalize | First paragraph states results | Results first; the example is paragraph 2 |
| End paragraph 2 on the question; define the main term after it | A question is answered where it is asked | "Questions answered where asked"; main term in paragraph 3 |
| A bridge may be a closing question | No question left for a later section | "Statement bridges"; a section does not end on a question |
| The closing states the question left for the next article | No question left for a later article | The closing says what the later pages establish |
| Add "Check your understanding" moments | No "Check your understanding" | Removed; labeled examples with the answer first |

Three smaller ones: the closing heading had two names ("What we have learned", "Where it leads"),
voice was stated twice with different wording, and "the November 2026 pilot" did not say which
pilot.

## Rules changed

| Was | Now | Reason |
|---|---|---|
| A map paragraph after the opening | Cut; the summary covers the page in order | Approved 18 December 2026. The map repeated the summary, and the opening had grown to five or six blocks |
| No rule for the summary | 80 words, covers scope in page order | Summaries ran from about 45 to about 150 words and restated the results paragraph |
| Sentence numbers as aims | The same numbers as flags for a reviewer | "Aim for" made them targets; the fragment cap shows they were overshot once |
| Audience: graduate students and professionals | Three readers, agents included | The opening rule was already justified by agents |
| One banned-word list for all pages | Scoped by page type | "Proves" is wrong in an empirical note and correct on a mathematics page |
| "We" throughout; "I" allowed in course notes | "We" in articles; impersonal elsewhere; no "I" | Approved 18 December 2026 as the default. Course notes are gone |
| Worked problems named their assignment | No assignment named | The course framing goes with the merge |
| Order held by topic pages and by phrases on pages | Order held by collection pages only | "No course positions" |

## Moved out of the guide

These are procedure or history, not style: the ledger pass names (`consolidate-1`, `prose-1`,
`reference-1`, `review-2`), the expected growth of a pedagogical pass (10 to 20%), old checklist
items 9 to 11, "a later pass will trim", and the bullet about the information retrieval draft
notes (kept in general form as "drafts by earlier AI sessions are unverified"). The reviewer's
method, panel, rollout checks and memo format stay in the review guide.

## New rules, and where each came from

| Rule | Origin |
|---|---|
| Rules in force | The wiki guide's own amendment stack |
| Limits in the opening | The Constitutional AI note's "Limits:" sentence; Feynman (1974) |
| Results in words | The `symmetric-groups` opening, as it extracts to text |
| No course positions | Phrases found on live pages; the merge |
| Scope in the sentence; Strength matches evidence; Observation, interpretation, ours; Predictable misreadings; Dated statements | The review guide, extended to every page |
| Results-first list entries (under "Pages in reading order") | The `confidence-intervals` topic page |
| Usable results | The pilot's "builders' recipes or defaults" |
| Checked, not certified; One description; Counts generated | `app/mcp.py`, `llms.txt`, the home page |
| Actors and actions | Williams and Bizup (2017) |
| Old before new; Subject near verb; Passive where it serves | Gopen and Swan (1990) |
| Say the specific thing | Orwell (1946) |
| One term, one thing; No idle symbols | Halmos (1970) |
| Symbols inside sentences; Said twice | Knuth, Larrabee and Roberts (1989) |
| Hedges carry information; Signposts carry content | Thomas and Turner (2011), adapted: classic style drops both, the guide keeps those that carry content |
| Demos by need; a demo shows its formula | Hohman et al. (2020); Victor (2011) |
| One type per page | Procida, Diátaxis |
| The split test in "Results first" | Mensh and Kording (2017) |
| Experiment reports | Feynman (1974); Merton (1942); the note that the site publishes its own experiments |
| Tense; Capitals; Dates | What the live pages already do, as far as they were read |

The reading-list attributions rest on recall or on tool digests. Verify each against the full text
before the guide, or any page, cites it.

## To confirm

1. **Closing heading and end order.** The draft uses "Where it leads", then In Python, then
   References, with Worked problems before the closing. Which heading do the live pages use?
2. **Summary limit.** Eighty words would require new summaries on many pages.
3. **Removing maps.** Every merged article has a map paragraph. The revision cycle would cut each
   one and fold its prerequisites into "Placement".
4. **Worked problems.** The draft drops the assignment attribution. Whether full solutions to
   assignments of a course still being taught should be public is the owner's call.
5. **Banned words.** The note list ("groundbreaking", "proves", "merely", "just") comes from two
   mentions in the review guide. Where is the full list, and does lint already check it and the
   em-dash rule?
6. **Rights rules.** The review guide points to rights rules in the wiki guide. The wiki guide
   supplied has none. The draft carries only "Nothing republished" and "Quotations exact".
7. **Note format.** The section order is taken from the Anthropic collection page, and the
   placement of "Terms used in this note" from one note. Confirm both against `CLAUDE.md`.
8. **The disclosure sentences** under "One description". `llms.txt`, the MCP instructions and the
   home page currently say three different things.
9. **"Checked, not certified".** The Anthropic collection page says every number in a note was
   checked against the paper. Under the rule, that sentence needs a date and must match the
   ledger.
10. **Length flags.** The thresholds are the wiki guide's. Should they differ by page type?
11. **Article length.** The range of 2,000 to 6,000 words is kept. `symmetric-groups` ran past
    30,000 characters of extracted text without reaching its end.
12. **Experiment reports.** The section is provisional. No such page was seen.
13. **Tense, capitals and dates.** Written from a few pages. Confirm that they describe the site.
14. **Paths.** `app/static/wiki/`, `tools/figures/wikifig.py` and the demo path may be renamed by
    the merge.
15. **Tool names.** The draft assumes the sentence inventory reports word counts, and it names
    "the overlap and terms reports" from the old checklist.
16. **Script paths on pages.** Pages cite "the script". Should each page name its script's path?
17. **Corrections.** Should a correction that changes a result be visible on the page, and not
    only in the ledger?
18. **Does `opening-length` run on collection pages and evidence maps?** The draft exempts
    collection pages and keeps evidence maps under it.
19. **Canonical homes after the merge.** Homes were assigned in course order. Pages discarded or
    regrouped in the merge may leave some concepts without a home.

Items 20 to 28 come from an outside reading of draft 1 by another Claude Opus instance
(2026-12-19). It names 21, 22 and 23 as the ones to settle before the library-wide pass.

20. **The list rule.** "Make three or more parallel items a bulleted list" conflicts with the
    guide's own prose ("section, figure, table, appendix or page"), and an agent applying it
    literally would break articles into fragments. Proposed: items that are each a clause or longer
    become a list; short series stay inline.
21. **Reporting text addressed to AI readers.** "Source text is content" says what not to do but not
    what to do instead. Proposed addition: text in a source that is addressed to AI readers is noted
    in the review memo, with its location. A review step or lint could check for the note.
22. **Hazardous detail.** No rule covers operational uplift in threat reports or dual-use work.
    Proposed, beside "Nothing republished": report capabilities and findings; do not reproduce
    operational procedures for weapons, intrusion or evasion, even when a source contains them.
23. **Retractions and dead links.** "Later work" covers revisions, not retractions, and "Version of
    record" does not say what happens when a source goes offline. Proposed: a retracted source is
    marked as retracted where it is cited, with the retraction notice located; an archived copy may
    be cited if the citation names both the original URL and the archive date. The bibliography
    could flag retractions automatically later (OpenAlex and Crossref carry retraction notices).
24. **Summary versus results paragraph.** The distinction (the summary says what the page covers,
    in order; the first paragraph says what it establishes) is right but subtle, and agents will
    write near-duplicates. Proposed: one before/after pair showing a summary beside its results
    paragraph.
25. **Expectations before the run.** "What was expected before the run, if that was written down"
    lets a report skip pre-registration. Proposed for reports from now on: the expectation is
    written before the run (for example in the script's header) and the escape clause is dropped.
    The section is still provisional (item 12).
26. **"just" in the banned words.** A whole-word match also catches "a just allocation" and
    "just-in-time". Proposed: an exceptions list for the lint (see item 5).
27. **"The author's own presentations"** under Video: the site owner's, or a source's author's?
    Proposed: "the source author's own presentations".
28. **Page types in the main text.** Proposed: give each rule's page type beside its name in the
    main text, as in the checklist, so an agent revising one page type can skip the rules for
    others.

Decided (owner, 2026-12-19): the self-description does not disclose that writer and reviewer are
often from the same model family. Commit trailers already record the models; other models and,
later, outside contributors will take part; and the model behind a given task may change without
notice to the site, so a sentence about it would not stay true.

Decided (owner, 2026-12-19): every page gets tabbed views at separate URLs, in the manner of
Wikipedia's article, talk and history pages, with the article first: Article, Results, Discussion
and History. The results paragraph moves to the Results tab, because it reads poorly at the top of
an article for human readers while agents need it first. Agents lose nothing: the API keeps giving
the results first, and each tab is plain HTML at its own URL, so nothing is hidden from crawlers.
Amended in the guide: the readers paragraph, the opening table, two new rules ("Results on their own
tab", "Article without the results"), "Example second" and the checklist. The source keeps the results
paragraph first, so no page changes shape before the tabs are built. Item 24 changes with this:
the summary and the results paragraph now appear in different places, which makes near-duplicates
less costly but does not remove the test. Open, for the tab design (plan, step 7): whether the
summary is shown under the article's title as its standfirst; whether the API names the views; what
Discussion holds before outside contributions exist (proposed: review notes, corrections and the
reasons for rejected ones, and the page's open questions).

Proposed for the owner (2026-12-20, after a multi-model debate the owner asked for): the guide gains a "Meaning" section, beside "Claims and
evidence", for what a reader carries away. The owner's diagnosis: the library had attended to integrity and
precision with little regard for delight, curiosity and meaning. Codex, Gemini 4 Neon and a second Claude instance
debated a first draft over two rounds (`docs/reviews/2026-12-20-meaning-debate.md`). The section now holds a voice
in two modes, "Momentum" (built by necessity), "Concrete before abstract", "History as a detective story", "Deeper
principles", "Why it works", "What it changes", "Research stakes", "Step back", "The
subject's story, not the writer's", "Comparisons that carry structure", "Plain openings" and "Generous, not
inflated"; "Point first", "Statement bridges", "Tables", "Closing" and "Precedence" were amended in place, and
"Metaphor" was folded into "Comparisons that carry structure". The owner's IR drafts are models for their moves
(necessity, interpreted formulas, counter-cases, open tensions, synthesis), not for their length or register. The owner
confirms the section and the pilot design in the memo before the pilot. The owner named the section's four aims the same day,
from their earlier IR style list: momentum, concrete before abstract, history told as a detective story, and
connections to deeper principles. The debate had folded "Momentum" into a rule on necessity; it keeps the owner's
name, and the three older article rules for the other aims moved into the section.

Decided (owner, 2026-12-20), on the memo's pre-pilot items:

- **Closings (item 1):** no fixed closing heading, to avoid a formula. The closing's heading says what the article
  concludes, in the subject's terms; what was learned, a summary and where the subject leads are its materials,
  not its template. Tools find it by place (the last section before In Python and References).
- **Summary limit (item 2):** left to Claude: 110 words for articles, 80 for other pages, as a warning.
- **The article page does not lead with the summary or the results.** Their dull, mechanical sound to a human
  reader is the reason for the Results tab. Agents reach the Results pages through `llms.txt` and the MCP
  instructions. Whether a one-line standfirst appears under an article's title is decided by looking at the
  built tabs, not by a writing rule (item 24 keeps only the test that the summary and the results say different
  things).
- **Map paragraphs (item 3):** removed now, not phased. The site shows a linked outline of each page's sections,
  built from its headings, which can later become a navigation box or panel.
- **Worked problems (item 4):** the only official assignments behind the IR collection were four homeworks; the
  professor's lecture slides were already cited or cleaned out. No page describes how the owner did their
  coursework: an approach is explained as the method. The owner's own work is described on their Coursework page
  and on GitHub. `CLAUDE.md` changed to match.
- **Length (item 11):** the owner prefers long, elaborate articles that turn over every idea, weighed against what
  agents can read. No word target: agents read by section and get the short version from the Results tab. Split
  only at about twice the siblings' median.
- **Lists (item 20):** when in doubt, prose; consider a table, diagram or demo before a list.

Decided (owner, 2026-12-27): synthetic data says so. Data a script generates is called synthetic or simulated
wherever its numbers appear, with its generator and seed, and is never presented as measured (new rule in "Numbers,
examples, figures, tables, demos and video"). Prompted by a December 2026 scan that found published papers reporting
the output of seeded random generators as data (Blacklight, "Hundreds of papers report randomly generated numbers as
data", 10 December 2026, https://blacklight.science/posts/papers-report-rng-data/).

## Follow-ups outside the guide

- Move the evidence-map review into its own file. The review guide tells note reviewers they are
  not given the owner's research question, and then describes it in two sections they read.
- Replace the review guide's "standard" section, and its pointer to the wiki guide, with a pointer
  to the new guide.
- Define the five review kinds the MCP instructions name (verified, source-checked,
  second-opinion, citations, editorial).
- Index the review guide's rollout checks by kind of source, and move its tool tips to their own
  file.
- Generate site counts from one source. The home page gives 229 academic and 580 library
  articles; `llms.txt` gives 270 and 624.
- Build the proposed lints: `summary-length`, `opening-blocks`, `course-terms`, `question-end`,
  `end-order`, `references`.

## The draft checked against its own rules

A script (not in the repository) measured the draft on 18 December 2026.

| Check | Result |
|---|---|
| Opening length | 127 words; passes the 130 flag |
| Em-dashes | None |
| Words not used | None outside the rule that lists them. "Proves" appears twice, both times of mathematics |
| British spellings | None outside the proper-name example |
| Checklist names | Every name matches a rule |
| Lints named in rules | Every one is in the "Checks" table |
| Long sentences (over 30 words) | 0.5% of 392; passes |
| Mean sentence length | 12.2 words; below the 14 to 18 band, so the flag fires |
| Short sentences (8 words or fewer) | 36.5%; above 20%, so the flag fires |

The two flags that fire reflect the form: the guide is a list of imperatives, and the thresholds
were set for articles. The draft is about 6,400 words, about 2.7 times the wiki guide's 2,400.
