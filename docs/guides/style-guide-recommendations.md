# Style guide: recommendations on the open items

A memo for the owner and Claude Code to go over before the wording pilot. It takes the 28 items under "To
confirm" in `style-guide-decisions.md` in order, then looks at draft 1 of `style-guide.md` as a whole. It is
a set of proposals for discussion. It changes neither the guide nor the decisions file. Several rounds between
this memo and the pilot are expected.

Written 19 December 2026 against `main` at `1123da37`. Counts come from `python -m tools.analysis all` (895
pages) and from a measuring script run over its `corpus.json`. The script is not in the repository. Where a count rests on a
pattern match, the memo says so and gives its known errors.

## How to read the counts

The corpus splits three ways:

| Kind | How it was identified | Pages |
|---|---|---|
| Collection or unit page | `type: topic` | 89 |
| Reading note | an article with `authors` or `source` in its front matter | 333 |
| Article | every other article | 473 |

"Prose" below means the body without code, math, inline code or References, and with quotations removed
where that matters, such as for banned words.

## Summary of the recommendations

Settle these before a pilot, because they change the shape of every page the pilot touches:

- **1** (one closing heading)
- **2** (summary limit)
- **3** (maps)
- **4** (worked problems)
- **11** (length rule, which contradicts an owner decision)
- **20** (lists)
- **24** (summary against results paragraph)

Settle these before the library-wide pass, though not before a pilot that leaves them out:

- **7** (the note format)
- **19** (canonical homes)
- **21** (text addressed to AI readers)
- **22** (hazardous detail)
- **28** (page types beside rule names)

Everything else can wait or is a one-line fix.

---

## 1. Closing heading and end order

**Recommendation.** One closing heading, "Where it leads". Replace "What we have learned" and a closing
"Summary" with it. The rule:

> **Closing.** The body ends with "Where it leads": the main result in one or two sentences, then the pages
> that use it and what each establishes. A page has one closing section. **End order:** Worked problems (where
> the page has them), Where it leads, In Python (where the page has one), References.

**Why.** The live pages have three closings, and some have two at once:

- "What we have learned" (387 articles)
- "Summary" (133)
- "Where it leads" (104)

`symmetric-groups` ends with both "Where it leads" and "What we have learned". The opening already states the
results, so a recap at the end adds little for an agent. A forward-looking section with links does add something:
an agent given only that section learns where to go next. "What we have learned" is also a classroom phrase.

**Cost.** The last three `##` headings of the 473 articles, most common first:

| Last three headings | Articles |
|---|---|
| Worked problems / What we have learned / References | 153 |
| Summary / What we have learned / References | 95 |
| Where it leads / In Python / References | 57 |
| What we have learned / In Python / References | 47 |
| Where it leads / What we have learned / References | 34 |

About 400 articles need their closing renamed. In about 130 of them, two closings must be merged into one.
Renaming is mechanical. Merging is a writing job, because a recap must become a pointer.

**Timing.** Before the pilot.

## 2. Summary limit

**Measured.**

| Kind | Median words | Over 80 | Over 100 | Over 120 |
|---|---|---|---|---|
| Article | 93 | 300 of 473 | 196 | 130 |
| Reading note | 75 | 134 of 333 | 31 | 1 |
| Collection or unit page | 75 | 31 of 89 | 11 | 1 |
| All pages | | 465 of 895 | 238 | 132 |

All 7 Databases articles are over 80 words (86 to 113).

**The evidence is thin on what the limit should be.** Nobody has measured what search results or agents gain
from shorter summaries. Two options:

- **A. Keep 80 words for every page type.** The rule stays as drafted. About half of all pages get new
  summaries, including two thirds of the articles. This option is strongest for search-result display and for
  agents that read only the summary.
- **B. Set 80 words for notes and collection pages and 110 for articles.** Articles cover more results and name
  a running example. Under this option, 159 articles (over 110 words), 134 notes and 31 collection pages need
  new summaries.

**Recommendation.** Option B for now. Revisit it once the pilot shows whether 80-word article summaries lose
anything. Either way:

- a summary is rewritten when its page is revised, with no separate summary-only pass;
- the lint is a warning, not a CI failure.

**Timing.** Before the pilot: every pilot page will be over the limit.

## 3. Removing maps

**Recommendation.** Confirm the cut, already approved on 18 December. Add one exception: a proof longer than a
screen may open its section with a one-sentence plan, which "Signposts carry content" already allows. The
prerequisites move into "Placement".

**Measured.** I counted intro paragraphs, after the first, that read as a map: "Here is the route", a paragraph
opening "First we", "Then we", or "This article covers / builds / begins". That pattern finds 383 articles,
mostly from the course collections:

| Collection | Articles with a map paragraph |
|---|---|
| Information Retrieval | 154 |
| Statistics | 147 |
| Evolutionary Computation | 44 |
| Abstract Algebra | 33 |
| Databases | 3 |

A sample of the matches showed some opening paragraphs that only mention "this article". So read the count as
"about 350 to 380". Related: 160 articles have more than four blocks before the first heading, the limit the
proposed `opening-blocks` lint would enforce.

**Cost.** One paragraph deleted per article, plus checking that every prerequisite the map named appears in
"Placement". This is a few minutes per page and needs judgment, but it is low risk.

**Timing.** Before the pilot.

## 4. Worked problems

**Recommendation.** This was decided on 18 December: no specific homework problems; problems are our own, with
the numbers changed and the sources credited; problems taken from a textbook keep their credit. The guide
should say so in rule text:

> **Worked problems.** Problems are the site's own: invented, or adapted from a cited source with new numbers
> and the source credited ("adapted from Hungerford (2014), Exercise 7.1.4"). No problem is presented as an
> assignment, exam or homework. Each is stated and solved in full, using only results that the page or its
> prerequisites establish.

Two follow-ups:

- **CLAUDE.md conflicts with the decision.** It still says that "worked solutions to the owner's homework,
  assignments and the textbooks' exercises may be published". It needs the same change.
- **Should every article have a Worked problems section?** The guide requires one ("Before the closing...").
  The owner's earlier rule, that the audience is researchers and there are no exercise sets outside the owner's
  courses, suggests otherwise. I recommend "where problems extend the page", not "every article". 412 of 473
  articles have such a section now. I would keep them all and not add any to pages without one.

**Cost.**

| What | Count |
|---|---|
| Pages containing "assignment" or "assignments" | 202 |
| Pages with "the unit has no course assignments" or similar | 53 |
| Heading "Worked problem: the assignment" | 1 |
| Openers like "These problems are from the course's assignment" (as on `symmetric-groups`) | many, not separately counted |

Rewording the attribution is cheap. Changing the numbers of a problem copied from an assignment is not: every
step of the solution, and the script's asserts, must be recomputed. I cannot count verbatim assignment problems
without the original assignments, so the size of that job is unknown. It is the largest unknown cost in this
memo.

**Timing.** Before the pilot. The Databases collection has no assignment wording, so a Databases-only pilot
would not test this rule. See the pilot section.

## 5. Banned words: where the list is, and whether lint checks it

**Facts.** There is no fuller list.

- **The general list** ("delve" to "furthermore") came from the wiki guide. `tools/analysis/lint.py` already
  checks it as `banned-word`: a warning, case-insensitive, skipping quotations and References. It gave 28
  findings, among them a false positive on "REALM", the retrieval model's name.
- **The note list** ("groundbreaking", "proves", "merely", "just") comes from one bullet of the review guide,
  which says these words are "almost always wrong in a note". Lint does not check it.
- **`em-dash`** exists: 9 warnings in prose, all on Anthropic notes, and 4 in References.

**Measured, in prose without quotations:**

| Word | Reading notes | Articles | Collection pages |
|---|---|---|---|
| just | 24 (19 pages) | 333 | 3 |
| merely | 1 | 35 | 0 |
| proves | 9 | 984 | 75 |
| proved | 41 | 1,121 | 266 |
| groundbreaking | 0 | 0 | 0 |

**Recommendation.**

- Mark `banned-word` and `em-dash` as existing in the Checks table.
- Make the general list case-sensitive for all-capital words, so acronyms such as REALM pass.
- Lint the note list on reading notes only, at `info` severity, with the exceptions in item 26.
- Leave "proves" to review, not lint. A note on a mathematics result, such as the Riemann zeta or Fermat notes,
  correctly says "proves".

**Timing.** Can wait. The pilot can run on the existing lint.

## 6. Rights rules

**Facts.** The pointers are circular:

- the review guide says the rights rules are in the style guide and in `CLAUDE.md`;
- the style guide points to the review guide;
- `CLAUDE.md` has two sentences: notes "summarize in our own words with short attributed quotes; never
  republish papers or figures", and the site's text is CC BY 4.0.

**Recommendation.** Gather the rules in one short group in the style guide, "Rights", so the other two files
can point to it:

> **Rights.** The site's text is CC BY 4.0. Quoted text, data and code remain their owners'. Summarize in our
> own words; quote briefly, exactly and with the location. Never reproduce a source's figures, tables or full
> text. A figure may plot numbers a source reports, drawn by our script and captioned with the source. Data a
> page redistributes or queries is named with its license or terms (for example, NHANES is a US government
> public-domain release). Embedded video is the source's own, through the privacy-enhanced player.

**Cost.** None on pages, as far as I know. The dataset-license clause may add a sentence to a few pages, such as
the Databases pages, which query NHANES.

**Timing.** Can wait, but it is cheap enough to settle in the same round as the pilot.

## 7. Note format

**Facts.** `CLAUDE.md` gives no section order for notes. It lists only the front-matter fields `date`, `authors`
and `source`. The guide's "the order set by the note format in `CLAUDE.md`" therefore points to nothing.

What the 333 notes actually use, by count of `##` headings:

| Heading | Notes |
|---|---|
| How it connects | 333 |
| References | 333 |
| Research questions | 325 |
| Limitations and open questions | 232 |
| Limitations | 55 |
| What it finds | 165 |
| Terms used in this note | 156 |
| What the paper does | 85 |
| What the post does / study does / report does | 50 |
| The prompts and instructions used | 42 |
| The prompts used | 25 |

The guide's item 1, "the question the source asks", has no heading anywhere; notes put it in the intro.

**Recommendation.**

- The style guide states the order itself, and `CLAUDE.md` points to it.
- Fix these headings: "Terms used in this note" (before the first body section, where present), "Limitations
  and open questions", "Research questions", "How it connects", "References".
- Leave the middle sections free to fit the kind of source ("What the card says it does not know" is a good
  heading for a system card).
- Drop the guide's numbered item 1 as a section. Say instead that the intro states the question.
- Rename the 55 "Limitations" headings when those notes are next revised. Their research-question numbers stay,
  as the guide requires.

**Timing.** Before any pilot that includes notes. Not needed for a Databases-only pilot.

## 8. The disclosure sentences

**Facts.** Three places say three things:

| Where | What it says |
|---|---|
| Footer (`base.html`) | "Some content is AI-generated." |
| `llms.txt` | "Some content is AI-generated. Each page's review status is tracked..." |
| MCP `INSTRUCTIONS` | "drafted with AI and reviewed, and their citations are audited against the original sources" |

The guide's proposed sentence, "their citations are audited against the original sources", is not true of
every page: 879 of 895 pages have a citations-or-stronger row in the ledger, and 16 do not. Under the guide's
own "Checked, not certified" rule, the sentence must match the ledger. The owner has decided not to mention
that writer and reviewer share a model family.

**Recommendation.**

> "Pages are drafted with AI and reviewed by AI models before publication. Each page shows how it was reviewed
> and when. A review lowers the chance of error and does not certify a page."

The coverage of citation audits then comes from the generated counts on `/stats`, not from a fixed sentence.

**Cost.** Three strings in code (`base.html`, `app/crawlers.py`, `app/mcp.py`) and one test, if a test pins the
text.

**Timing.** Can wait. It is not a page-wording question.

## 9. "Checked, not certified" and the Anthropic collection page

**Facts.** All 324 Anthropic notes have a `source-checked` or `verified` row in the ledger, so the page's
sentence "Every number in a note was checked against the paper" matches the ledger today. It lacks only a date
and a method.

**Recommendation.**

> "Every number in a note was checked against the paper (source-checked passes in the review ledger, November
> to December 2026)..."

Keep the rule as drafted.

**Cost.** One sentence on one page.

**Timing.** Can wait.

## 10. Length flags by page type

**Measured.** The three numbers by kind:

| Kind | Long-sentence share, median | Long-sentence share, 90th percentile | Mean sentence length, 10th / 50th / 90th percentile |
|---|---|---|---|
| Article | 8.4% | 24.4% | 14.2 / 16.4 / 21.9 |
| Reading note | 24.6% | 32.6% | 18.7 / 21.3 / 24.3 |
| Collection | 16.7% | 46.9% | 16.0 / 19.7 / 36.4 |

The 8% long-sentence flag fires on:

- every one of the 333 notes;
- 243 of 473 articles;
- 61 of 89 collection pages.

A flag that fires on every note says nothing about any one of them. Collection pages are mostly lists of
entries, and a list entry counts as a long sentence.

**Recommendation.** Make the flags relative: a page is flagged when it is in the top 10% of its own type on
long-sentence share or mean length, or in the bottom 10% on mean length. The inventory reports the percentile
beside each number. Drop the flags for collection pages.

**Two options**, since the data does not show which is better:

- **Relative flags, as above.** These adapt as the pages improve.
- **Fixed per-type thresholds taken from today's 90th percentiles:** articles 24% / 22 words, notes 33% / 24
  words. These are stable, but they freeze today's prose as the norm.

**Timing.** Can wait. Flags only send a reviewer to read.

## 11. Article length

**This item contradicts an owner decision.** The guide says an article "runs about 2,000 to 6,000 words. Split
longer material into linked pages". The owner's rule is: never cut for length, and split only when an article is
about twice the length of its siblings.

**Measured.**

| Kind | Median words | Over 6,000 | Over 8,000 | Under 2,000 |
|---|---|---|---|---|
| Article | 4,990 | 115 (Statistics 56, IR 48) | 19 | 2 |
| Reading note | 2,722 | 0 | 0 | 70 |

Only 5 pages are over twice the median of their siblings (pages with the same parent):

- `written-principles-and-model-behavior` (45,391 words; it is the evidence map, a different type);
- `generative-retrieval` (11,041 against 3,094);
- `pagerank` (8,238 against 3,981);
- `entity-linking` (6,970 against 3,094);
- `knowledge-graphs` (6,923 against 3,094).

The 6,000-word line would put 115 articles up for splitting. The owner's rule puts 4 articles up.

**Recommendation.**

> **Length.** An article is as long as its subject needs. Split it only when it runs to about twice the median
> length of its siblings, and then at a seam a reader would recognize (a separate result, a separate method).
> Never cut content to shorten a page. (lint: inventory flags pages over twice their siblings' median)

Drop the range. Add the sibling ratio to `inventory.md`, which already lists pages outside 2,000 to 6,000 words.

**Timing.** Before the pilot. An agent following the draft would split pages the owner wants kept whole.

## 12. Experiment reports

**Facts.** No page is an experiment report in the guide's sense. Experiments live inside articles: IR unit 9's
pages, such as `compressing-retrieved-context`, have a "What is proved, cited and measured" section, and 414
articles name a script in `tools/experiments/` or `tools/figures/`, mostly to check numbers.

**Recommendation.** Keep the section provisional. Add an interim rule for experiments reported inside articles:
the method facts of section 3 of the template (script path and commit, seeds, runs, dates) appear wherever an
article reports its own measured result, and the verb rule ("finds", not "shows", for one run) applies. Revisit
once there is a standalone report.

**Timing.** Can wait.

## 13. Tense, capitals and dates

**Measured.**

| Convention | What the pages do |
|---|---|
| Dates | Day-month-year ("23 November 2026"): 1,378 in prose. Month-day-year: 29 in prose (96 including References, where cited sources' formats may stand) |
| Section headings | Of headings of three or more words: 7,896 in sentence case, 67 in title case |
| Page titles | 706 in title case. 147 not, mostly reading notes that keep the source's own title |

Tense I could not measure reliably, so the evidence for it is thin.

**Recommendation.** Confirm all three as drafted. Add one clause to "Capitals": "A reading note's title is the
source's title as published." Otherwise the title-case rule would rewrite 147 note titles.

**Timing.** Can wait. The 29 month-day-year dates and 67 title-case headings are a lint job (see below).

## 14. Paths

**Facts.** On `main`, the following exist:

- `app/static/wiki/`;
- `tools/figures/wikifig.py`;
- `app/static/wiki/demos/`.

Content moved to `app/content/library/`, and `app/content/wiki/` is gone. Release 3's renames may still move the
static paths.

**Recommendation.** The guide should not duplicate paths that `CLAUDE.md` maintains. Replace each path with
"(paths: `CLAUDE.md`, Wiki: visuals)", or keep them and add one sentence: "`CLAUDE.md` is authoritative for
paths."

**Timing.** Can wait.

## 15. Tool names

**Facts.**

- The inventory reports word counts (the `words` column).
- The overlap and terms reports exist (`python -m tools.analysis overlap`, `... terms`, with output in
  `overlap.md` and `terms.md`).

The draft is correct here.

**Recommendation.** Name the commands exactly where the guide cites them. Close the item.

**Timing.** Can wait.

## 16. Script paths on pages

**Facts.** 414 articles and 39 collection pages already name a path under `tools/`, and 400 articles say "the
script". The bibliography parser already recognizes a References note entry such as "Code for this article:
...".

**Recommendation.**

> **Script named once.** A page whose numbers or figures come from a script names its path once, in a
> References note entry ("Code for this page: `tools/experiments/...`"). The prose says "the script".

**Open point for the owner:** `tools/` is not deployed, so a path names a file a reader cannot open unless the
repository is public. If it is not public, the entry should also say where the code can be had, or the rule
should wait until the repository is public.

**Timing.** Can wait.

## 17. Corrections

**This is already decided.** Publication rule 5 in `docs/plan.md` says "Corrections are public. A changed claim
gets a dated note on the page, not a silent edit." The guide should carry that rule:

> **Corrections.** A change to a claim, number or result that a reader may have relied on gets a dated entry in
> a "Corrections" section before References: what the page said, what it says now, and why. Wording changes that
> alter no claim need no entry.

**Cost.**

- No page has a corrections section today.
- `lint.py` expects the heading "Corrections to the course notes" (`CORRECTIONS_HEADING`), which is itself a
  coursework trace. Rename it to "Corrections".

**Timing.** Before the library-wide pass, because the pass will correct claims. It can be settled in the pilot
round.

## 18. Does `opening-length` run on collection pages and evidence maps?

**Facts.** It runs on every page today; the lint has no type filter. The first paragraph is over 130 words on:

- 7 collection pages;
- 11 notes;
- 9 articles.

**Recommendation.** Run it on every type, and change the guide to match. The reason for the rule, that an agent
may get only the opening, applies to the scope paragraph of a collection page too.

**Timing.** Can wait.

## 19. Canonical homes after the merge

**Measured.**

| Report | Finding |
|---|---|
| Terms | 219 glossary candidates are defined on more than one page. For example, "feature" is defined on 17 Anthropic notes and "residual stream" on 10 |
| Overlap | 2,390 parallel pairs and 95 near-duplicates |

**Recommendation.** Assign homes per collection, in the collection's plan (now in `vault-library/course-plans/`), by this
order:

1. the page titled with the concept;
2. otherwise, the earliest page in the collection's reading order;
3. for a concept that spans collections, the home is decided once, on the concept's own merits, and recorded.

Reading notes are exempt as a class. A note defines a term as its source does ("Contested terms"), so 17
definitions of "feature" can be correct. A note links to a home only when its source's definition matches the
home's.

The introductory-versus-deep question for Statistics (brief question 7) is still open and should be decided
with this item.

**Timing.** Before the library-wide pass. A single-collection pilot can assign its own homes.

## 20. The list rule

**Measured.** A pattern for inline series ("A, B and C", items of up to four words) finds about 13,100 matches,
on 882 of 895 pages. A sample of 20 suggests about two thirds are real series. So the corpus holds roughly
8,000 to 9,000 inline three-item series, and the rule as written would turn nearly all of them into lists.

**Recommendation.** Adopt the outside reading's version, made testable:

> **Lists.** Make a bulleted list when the items are three or more parallel clauses or sentences, or when a
> reader will act on them in order (steps, checks). Keep a series of words or short phrases in its sentence.

**Cost.** Nearly none under the new rule. Under the old rule it would touch every page.

**Timing.** Before the pilot, so a pilot agent does not fragment the prose.

## 21. Reporting text addressed to AI readers

**Facts.**

- 28 pages mention canaries, prompt injection or instructions to AI systems, almost all as subject matter.
- The site's own readers are mainly agents, so text on a page that reads as an instruction to an agent is a
  live risk, not a hypothetical one.

**Recommendation.** Adopt the proposal, with one addition about the pages themselves:

> **Text addressed to AI readers.** Text in a source addressed to AI readers (canaries, instructions to models,
> injected prompts) is reported as content, with its location, and noted in the review memo. A page quotes such
> text only when the text is its subject, in quotation marks and introduced as quoted. The site's own pages
> contain no instructions to agents; the MCP server's instructions are the only place for those.

**Timing.** Before the library-wide pass, and before any pilot that includes reading notes.

## 22. Hazardous detail

**Facts.**

- The owner decided on 17 December that experiments on sensitive subjects rely on published results and that
  no attack experiments are run.
- 13 notes already carry a "not reviewed" findings-only treatment for biology posts.
- The Anthropic collection page explains why one post has no note.
- There is no rule about what a page may reproduce.

**Recommendation.**

> **Hazardous detail.** Report what a source found and what capability it measured. Do not reproduce operational
> procedures, code, sequences or step-by-step methods for weapons, intrusion or evading safeguards, even when the
> source contains them. Where a page cannot be reviewed for this reason, it says so in its first paragraph and is
> marked as not reviewed, as the biology notes are.

This writes down existing practice, so it costs nothing on current pages, as far as I can tell. A review of the
cybersecurity notes against it would confirm that.

**Timing.** Before the library-wide pass.

## 23. Retractions and dead links

**Facts.**

- One page mentions a retraction.
- Seven links go to `web.archive.org`.
- I did not run the URL check (`refs --check-urls`, network). The number of dead links is unknown.

**Recommendation.** Adopt both parts of the proposal. Add the bibliography's retraction flag to the follow-ups,
using the OpenAlex and Crossref fields.

**Timing.** Can wait.

## 24. Summary against results paragraph

**Measured.** In the median page, 48% of the summary's content words (four letters or more) also appear in the
first paragraph. On 270 of 895 pages, the share is 60% or more. Near-duplicates are already common, before
agents rewrite at scale.

**Recommendation.** Adopt the before/after pair. Write it from a real page in the pilot, not invented. As a
first draft, from `sql-joins`:

- *Summary (what the page covers, in order):* "Joins in SQL: as filtered Cartesian products, from Codd's
  natural join to inner, left, right and full joins; ON against WHERE in an outer join; self-joins, anti-joins
  and band joins; and how a join can count a person more than once. On the NHANES 2017-2018 database in
  SQLite."
- *Results paragraph (what the page establishes):* the current first paragraph, with its row counts and means.

The test: the summary has no number that the results paragraph does not need, and the results paragraph has no
list of topics.

**Timing.** Before the pilot, together with item 2.

**Changed by the tabs decision (owner, 2026-12-19).** The results paragraph moves to a Results tab, and the
article view opens with the example. The before/after pair is still worth writing, but the cost of a
near-duplicate falls: the two texts no longer sit one above the other. The pilot should also test the new rule
"Article without the results": each pilot article read from its second paragraph must stand complete.

## 25. Expectations before the run

**Recommendation.** Adopt it, for experiments begun after the rule is adopted. The expectation goes in the
script's header with its date and is committed before the commit that adds results, so git shows the order. A
report that has none says "no expectation was recorded before the run". The rule cannot apply to past
experiments.

**Timing.** Can wait. No experiment report exists yet.

## 26. "just" in the banned words

**Measured.** "just" occurs 360 times in prose without quotations. My classification by the words around each
occurrence:

| Sense | Count | Example |
|---|---|---|
| Only, a minimizer, "not just" (the target of the ban) | about 123 | "the laws are just counting factors" |
| Just under or over a quantity | 99 | "just under 50% on weekends" |
| Just before or after, of place or time | 60 | "just before the answer" |
| Just plus a participle, meaning recently | 40 | "the upper bound just proved" |
| Just as, a comparison | 35 | "just as narrow as before" |
| Adjective, "just-significant" | 3 | |

Only 24 occurrences are in reading notes, the type the ban targets.

**Two options:**

- **A.** Keep "just" on the note list, linted on notes only. The lint skips "just as", "just under / over /
  below / above / before / after / past", "just-in-time", "just-significant" and "just" before a past
  participle. About 10 hits remain on notes for review.
- **B.** Drop "just" from the list. Keep the review rule "no hype and no deflation", which catches the minimizer
  sense by judgment.

**Recommendation.** A. It is cheap, and the remaining hits are the ones worth reading.

**Timing.** Can wait.

## 27. "The author's own presentations"

**This hides a real case.** Of 3 embedded videos, one is the owner's own course presentation:
`pareto-optimal-ranking-of-optimizers`, captioned "My CSC 742 presentation of the paper". That caption breaks two
decided rules: no coursework trace, and no first-person statement from the owner.

**Two options:**

- **A.** "the source author's own presentations, or a canonical recording". The owner's video then moves to the
  Coursework page.
- **B.** Allow presentations by the site's contributors, captioned without course or owner ("A presentation of
  the paper: ..."). The authorship goes in the History tab, as publication rule 1 puts it.

**Recommendation.** B fits the "real wiki" direction, in which contributors' own talks are fair material. The
owner may prefer A for their own work. This is the owner's call.

**Timing.** Can wait. It affects one page.

## 28. Page types beside rule names

**Recommendation.** Yes, in a light form. Rules under the type sections ("Articles", "Reading notes" and so on)
already carry their type. Mark only the rules in the general sections that do not apply to every type, with a
bracket after the name: **Results in words** [articles, notes]. Rules without a bracket apply everywhere.

Fuller tagging of every rule is the alternative. It adds about 90 tags to a 6,400-word guide that agents read in
full.

**Timing.** Before the library-wide pass, when agents revise by page type. A one-collection pilot does not need
it.

---

## The guide as a whole

### Contradictions and gaps

1. **Article length against the owner's rule.** See item 11. This is the one place where the draft contradicts a
   decided rule.
2. **Required Worked problems against "researchers, not students".** See item 4.
3. **Voice against owner-project pages.**
   - The guide says "no 'I'" and "no first-person statement is attributed to the owner".
   - `genetic-algorithm-bin-packing` opens "My CSC 742 assignment..." and says "what I submitted".
   - The owner's earlier preference (own-work pages keep first person, to be reconsidered after grading) and
     brief question 1 are both unresolved.

   The guide needs a rule for pages about the owner's own projects. Either they become neutral reports ("The
   genetic algorithm specified for the original exercise..."), or they move to the owner's own writing, signed
   under publication rule 1.
4. **Corrections.** Publication rule 5 requires them, and the guide has no rule. See item 17.
5. **References on collection pages.** "Every page ends with a References section", but 5 collection pages have
   none (`about-this-site`, `abstract-algebra`, `evolutionary-computation`, `information-retrieval`,
   `statistics`), and neither do `survival-analysis` and the evidence map. Decide whether a collection page
   needs one. I would say yes when it makes a claim with a source, and otherwise no.
6. **Lint names that collide or already exist.**

   | Name | Draft says | In fact |
   |---|---|---|
   | `summary-length` | proposed | already exists, as an `info` rule on summaries outside the site's character quartiles (52 findings). The new rule needs that name, so the old one should go |
   | `references` | proposed | exists as `references-missing` |
   | `banned-word`, `em-dash` | "to confirm (may exist)" | both exist |
7. **"Units" are both structure and course position.** "No course positions" bans "this unit", but the Library
   now has units as real structure, as `CLAUDE.md` describes. Prose should still not locate content by unit
   ("met so far in this unit"). The lint must not match "the unit" by itself, because algebra uses "unit" for an
   invertible element and statistics for a unit of measurement. Counts:
   - "this unit": 371 times on 214 pages;
   - "the unit has": 58 pages;
   - "next article": 213 times on 158 pages;
   - "previous article": 93 times on 43 pages;
   - "the course": 1,305 times on 349 pages, including References entries such as "The course text".
8. **"Terms used on this page" against "Terms used in this note".** Two names for one block break "One term,
   one thing". No article uses the first yet.
9. **Mathematics in the checklist.** "Every page" lists "Computed, not copied" but not "Statements complete";
   the articles list has it. Minor.
10. **`CLAUDE.md` still frames writing by course.** "Write topics in course order, one at a time", and the
    homework sentence in item 4. These are outside the guide but contradict it, and agents read `CLAUDE.md`
    first.
11. **Length of the guide.** At about 6,400 words, it is long for an agent to hold while revising. I do not
    propose cutting it. Item 28's brackets and a short per-type checklist, which the guide already has at the
    end, are the remedy.

### The wrong path

`docs/anthropic-library-review.md` should be `docs/guides/anthropic-library-review.md`. It appears in:

- the guide, in "Scope and use";
- the decisions file, in the table "What the draft was written from".

Fix both in the next revision of each file. The review guide's own pointer to "the note format and rights rules
in CLAUDE.md" also needs updating once items 6 and 7 are settled.

### What lint could check

New checks, with today's counts where measured:

| Check | Rule | What it flags | Today |
|---|---|---|---|
| `summary-length` (redefined) | Summary | words over the type's limit (item 2) | 465 pages over 80 |
| `opening-blocks` | Placement | more than four blocks before the first `##` in an article | 160 articles |
| `map-paragraph` | Placement | "Here is the route", "First we ... Then we", "This article covers" in the intro | about 383 articles |
| `closing` / `end-order` | Closing, End order | a closing other than "Where it leads", two closings, or end sections out of order | about 400 articles |
| `course-terms` | No course positions | "the course", "this course", "course text", "this unit", "in this unit", "the unit has", "next/previous article", "assignment(s)", "lecture", "homework", "professor", "semester", course codes; skips References and "unit" alone | over 400 pages |
| `question-end` | Statement bridges | a section whose last sentence ends in "?" | not measured |
| `withheld-proof` | Full proofs, Reference not instruction | "similarly", "the argument is the same", "left to the reader", "check your understanding", "as we will see" | "similarly" 40 times on 34 pages (many legitimate, so `info`); the rest 4 times in all |
| `undated` | Dated statements | "currently", "recently", "the latest" with no year in the sentence | 34 / 37 / 47 occurrences, as `info` |
| `figure-position` | Figures in words | "the figure above/below", "the red curve" and similar | 36 and 16 occurrences |
| `date-format` | Dates | month-day-year in prose | 29 |
| `heading-case` | Capitals | title-case section headings | 67, as `info` |
| `symbol-start` | Symbols inside sentences | a sentence that begins with math; `\Rightarrow`, `\forall`, `\exists` in inline math in prose | not measured |
| `note-words` | Words not used | the note list, notes only, with item 26's exceptions | about 10 after exceptions |

Changes to existing checks:

- `banned-word`: case-sensitive for capitals (REALM); add the scoped note list, or make it a separate rule.
- `summary-length`: replace the character-quartile `info` rule with the word limit.
- `CORRECTIONS_HEADING`: "Corrections", not "Corrections to the course notes".
- `references-missing`: exempt collection pages that cite nothing, if item 5 above is accepted.
- The inventory: add per-type percentiles (item 10) and the sibling ratio (item 11).

Each new check should start at `warn` or `info`, as `opening-length` did, and fail nothing in CI until the
library-wide pass has cleared it.

### Scope for the wording pilot

**The Databases collection (8 pages) is a weak test of this guide.** Its pages were written in December from
the Data Science material and already follow most of the draft:

- each opens with a results paragraph;
- all end with "Where it leads", then "In Python" (one has "Summary of the pattern" in place of "In Python");
- none carries course wording (the pattern's two hits there are false positives);
- 3 have a map;
- none has assignment wording.

It would test the summary limit (all 7 articles are over 80 words), the list rule and the Placement paragraph,
and little else.

**Alternative: the Groups unit of Abstract Algebra.** It is the unit page and 8 articles, about 57,000 words,
against Databases' 37,000. It contains the guide's own model page, `symmetric-groups`, which shows nearly every
open problem:

- course wording ("the course text", "met so far in this unit", "the fourth article of Groups");
- a map paragraph;
- worked problems "from the course's assignment";
- two closings;
- a summary over 80 words.

The unit's pages also test the mathematics rules, which Databases does not.

**Recommendation.** Run the pilot on the Groups unit, plus three pages of other types, so the guide is tested on
each kind before the library-wide pass:

- one reading note: `scaling-monosemanticity`, a brief specimen;
- one collection page: `information-retrieval`, which has no References;
- one owner-project page: `genetic-algorithm-bin-packing`, for the voice question.

That is 12 pages. If the owner prefers a smaller first round, run Databases as a warm-up for the mechanical rules
(items 1, 2, 3 and 20), then Groups.

**Added after the Meaning debate (2026-12-20).** Three changes to the pilot:

- **A fact diff for every reworded page.** Every number, name and condition in the old text that the new text drops
  or changes is listed for the reviewer (`fact-diff`, proposed). In the debate all three model rewrites of one
  paragraph changed or mis-scoped a fact without adding a numeral.
- **A blind transfer test, not the colleague test.** A reader from another model family gets the old or the new
  article view (Results hidden), without being told which; a second gets one `##` section alone. Each explains the
  central mechanism, applies it to a case with one changed condition, and marks where it lost the thread.
  Misunderstandings are investigated, not scored.
- **Two length pairs.** For one topic page (`vector-space-model`) and one article, write a restrained and an
  expansive revision and compare them the same way, with the editorial and checking cost of each. More length is
  bought across the library only where it wins.

Before either pilot: settle items 1, 2, 3, 4, 11, 20 and 24, the voice rule for owner-project pages, and, if
the note is included, items 7 and 21. Record each pilot page's changes in a short memo, by rule handle, so the
next round can see which rules did work and which only moved text.
