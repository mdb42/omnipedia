# Brief: how the Library should be written

Status: open for debate (started 2026-12-18). This is step 2 of the tree migration (row 6 of `docs/plan.md` 3.1):
a new style guide and page structure for the one Library, written before the wording pass. It runs beside step 3,
the mechanical migration (`topic:` to `parent:`, URLs to `/library/`, redirects), which changes no prose.

This brief is meant to be read on its own by every participant in the debate: the owner, Claude Code (which
maintains the site), and the other models the owner brings in (Claude on the desktop, GPT, Gemini). It states what
is decided, what exists, what is open, and how we will decide it.

## 1. Decided (owner, 2026-12-18)

These are settled and not up for debate:

- **One Library of flat collections.** No grouping into fields. The courses become collections or merge into the
  collection of their subject: Information Retrieval (with CSC 790), Statistics (with MTH 645), Abstract Algebra,
  Evolutionary Computation, Data Science, Language Models (from Language Models from Scratch), Anthropic Research.
  HCI and Linguistics may be added this month if judged ready; a collection for the owner's central research
  question will follow when it is chosen.
- **No trace of coursework in the content.** Pages stand on their own merits, without association to the owner or
  to any course: no "the course", "the course text", "the unit has no assignments", "the course page", professor,
  semester or assignment numbers. The site will become a wiki, and its pages must read as such.
- **No specific homework problems.** Problems on a page are our own (numbers and expressions already changed,
  sources cited), so they are regular Library content. Problems taken from a textbook keep their credit to the
  textbook.
- **One Coursework page**, written by the owner: graduate courses in chronological order, told as a story of what
  they learned, linked from an About page the owner will write. Not a main feature of the site.
- **Order within a merged collection is by subject**, interleaved. In practice the course units will mostly come
  first, since the Library's own units were written as "what if the course had continued".
- **Steps 2 and 3 run together**; step 2 gets the greatest care.

## 2. What exists

Figures from `docs/facts.md` and a survey on 2026-12-18.

- **Pages:** about 900. Library: Anthropic Research 325, Statistics 125, Data Science 91, Information Retrieval 74,
  Language Models from Scratch 7. Courses: CSC 790 108, MTH 645 59, CSC 742 58, MTH 532 45.
- **Course wording:** "the course" or "this course" on about 240 course pages and 119 Library pages; "the unit has
  no course assignments" on 47 Library pages; "the course page" as link text on 65 Library pages.
- **Links to unwritten pages:** five planned articles, about 19 links (14 of them to
  `memory-for-language-model-agents`). Unwritten links render as plain text.
- **Overlap** (`tools/analysis/out/overlap.md`): near-duplicates are mostly siblings inside one course (42 pairs in
  MTH 645, for example two-sample and Welch t-tests), not course against Library. Course and Library pages on the
  same subject are mostly "parallel" (same subject, different treatment): 220 pairs between MTH 645 and the
  Library, 127 between CSC 790 and the Library. The Statistics merge needs a rule for an introductory treatment and
  a deeper one of the same subject.
- **The current guide** (`docs/guides/wiki-style-guide.md`) is several layers from different plans:
  1. the IR draft notes' guide (November 2026): graduate students and professionals, IEEE-level rigor, concrete
     before abstract, history as problems and attempts, a list of banned words;
  2. the teaching pilot (23 November): the first paragraph states the page's results for agents that read only the
     opening; a map; bridges; intuition, then formalism, then a check; a running example; misconceptions;
     "Check your understanding" moments;
  3. "reference over instruction" (owner, 15 November): answer every question where it is asked, no "Check your
     understanding", full proofs, worked problems "from the course's assignments, saying which assignment".
  Later layers override earlier ones in places, and the third still assumes a course.
- **Other rules in force:** the publication rules (`docs/plan.md` section 2); the citation audit
  (`docs/guides/citation-audit.md`); the Anthropic reading-note guide (`docs/guides/anthropic-library-review.md`);
  never cut for length, split only when a page is about twice its siblings; reading notes summarize in our own
  words with short attributed quotes.

## 3. Readers

Settled so far: agents are the main readers (the API, `/mcp`, `llms.txt`), then researchers; not students
preparing for exams. The site is shared publicly under CC BY 4.0 and will accept outside contributions.
Open: what an agent reader needs that a human does not (and the reverse), and whether one page can serve both.

## 4. Questions for the debate

1. **Voice.** "We" for the shared work of the article, no "you"? How formal? What replaces first person on pages
   about the owner's own projects (EC robots, the GPT walkthrough, linked GitHub repositories and videos), now that
   content carries no association with the owner?
2. **Page types and their templates.** Collection page, unit page, article, reading note, and perhaps a project or
   experiment page. What sections does each have, in what order? Is the Diátaxis split (tutorial, how-to,
   reference, explanation) useful here, or are our articles a deliberate mix?
3. **The opening.** Keep "the first paragraph states what the page establishes" (about 120 words)? Its tension
   with the hook and the running example.
4. **Problems.** Keep a "Worked problems" section on every article? What is it for once no course stands behind
   it? How is it introduced (no more "the unit has no assignments")?
5. **Evidence labels.** The IR unit 9 pages added "What is proved, cited and measured". Should every page say
   which claims it proves, which it cites and which it measures by its own experiment? (Wikipedia forbids
   original research; we publish replications and experiments. How do we mark the difference?)
6. **Plans in pages.** Should a page ever mention planned or unwritten pages? How should a link to an unwritten
   page look, or should it exist at all?
7. **Introductory and deep treatments of one subject** (the Statistics merge): one page with layers, two pages
   with a declared relation, or something else?
8. **Length, splitting and canonical homes** across collections that were written separately.
9. **Delight.** What makes a page a pleasure to read without hype: examples, figures, demos, history, candor
   about limits? Where does the current guide make prose worse (rules followed mechanically: bridges, maps,
   sentence-length targets)?
10. **What to measure.** Which rules can be checked by lint, which by a reviewer, and which only by taste?

## 5. Specimens

Every position should be tested on the same pages, chosen to cover the kinds we have. Say what your rules would
change on each.

| Page | Kind |
|---|---|
| `okapi-bm25` | course article (CSC 790) |
| `symmetric-groups` | course article with proofs (MTH 532), the opening rule's model |
| `two-sample-t-test` | course article with a near-duplicate sibling (MTH 645) |
| `genetic-algorithm-bin-packing` | the owner's own project (CSC 742) |
| `bootstrap-method` | Library unit article (Statistics) |
| `compressing-retrieved-context` | Library article with its own experiments (IR unit 9) |
| `word-embeddings` | Library article with "the unit has no assignments" |
| `scaling-monosemanticity` | reading note on a paper (Anthropic Research) |
| `information-retrieval` | collection page |

Pages are at `https://omnipedia.tech/library/<slug>` or `/wiki/<slug>`, and as Markdown through
`/api/page/<slug>`.

## 6. Shared readings

Proposed ritual: everyone reads the same session's texts (the originals, not summaries; say so if one could not
be read), then writes a position of about 400 words: what we should adopt, what we should reject, and one change
it would make to a specimen. Then one round of replies to the other positions. The owner decides; the decisions
go into the new guide with the reading that motivated them. One session at a time.

**Session 1. Clarity at the level of the sentence**
- Gopen, G. D., and Swan, J. A. (1990). The science of scientific writing. *American Scientist*, 78(6), 550-558.
  Readers' expectations about where information sits in a sentence.
- Williams, J. M., and Bizup, J. (2017). *Style: Lessons in Clarity and Grace* (12th ed.). Pearson. Lessons on
  characters and actions, cohesion and coherence.
- Orwell, G. (1946). Politics and the English language. *Horizon*, 13(76), 252-265.

**Session 2. Explaining mathematics and technical ideas**
- Halmos, P. R. (1970). How to write mathematics. *L'Enseignement Mathématique*, 16, 123-152.
- Knuth, D. E., Larrabee, T., and Roberts, P. M. (1989). *Mathematical Writing*. MAA Notes 14. Mathematical
  Association of America.
- Thomas, F.-N., and Turner, M. (2011). *Clear and Simple as the Truth: Writing Classic Prose* (2nd ed.). Princeton
  University Press.

**Session 3. Research writing as a public good**
- Olah, C., and Carter, S. (2017). Research debt. *Distill*. https://distill.pub/2017/research-debt/
- Hohman, F., Conlen, M., Heer, J., and Chau, D. H. (2020). Communicating with interactive articles. *Distill*.
  https://distill.pub/2020/communicating-with-interactive-articles/
- Victor, B. (2011). Explorable explanations. https://worrydream.com/ExplorableExplanations/

**Session 4. Integrity: what may be claimed, and how**
- Feynman, R. P. (1974). Cargo cult science. *Engineering and Science*, 37(7), 10-13.
- Merton, R. K. (1942). Science and technology in a democratic order. *Journal of Legal and Political Sociology*,
  1, 115-126 (reprinted as "The normative structure of science").
- Wikipedia's core content policies: Neutral point of view, Verifiability, No original research. Read them for
  the contrast: we publish our own experiments.

**Session 5. Structure of pages and of a collection**
- Procida, D. Diátaxis: a systematic approach to technical documentation. https://diataxis.fr/
- Mensh, B., and Kording, K. (2017). Ten simple rules for structuring papers. *PLOS Computational Biology*, 13(9),
  e1005619.
- Wikipedia: Manual of Style, the lead section, and "Make technical articles understandable".

**Session 6. Readers who are agents**
- Howard, J. (2024). The /llms.txt file. https://llmstxt.org/
- Our own record: `docs/reviews/2026-11-23-second-opinion-pilot.md` (why the first paragraph states the results)
  and the MCP server's instructions (`app/mcp.py`, `INSTRUCTIONS`).

Additions welcome; each participant may propose one reading per session, with a sentence on why.

## 7. What comes out

- A new guide (`docs/guides/library-style-guide.md`) replacing `wiki-style-guide.md`, with a short reason for each
  rule and the reading or evidence behind it, page templates per type, and the checks lint can run.
- A wording plan for the pass, collection by collection, with ledger pass names defined in
  `docs/review-passes.tsv`.
