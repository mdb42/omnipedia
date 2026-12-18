# Wiki style guide

> **Superseded** on 2026-12-18 by [the library style guide](style-guide.md) (draft 1; decisions and open items in
> [style-guide-decisions.md](style-guide-decisions.md)). Kept so older records and review passes that cite it still resolve.

Rules for the topic pages and articles in `app/content/wiki/`. Condensed from the style guide
developed with earlier Claude sessions for the IR notes (`wiki-vault/_notes/IR Draft Notes/IR Outline v2.md`
and the IR-1.1 overview), plus decisions made while publishing them (November 2026).

## Audience and voice

- Written for graduate students and working professionals. Assume technical literacy, not prior
  knowledge of the topic.
- IEEE-level rigor, grounded in conceptual understanding. Define terms precisely and connect each
  to the problem it solves.
- Objective and formal, without being stiff. No persuasion, no exclamation points. Engage the reader
  through the ideas themselves.
- Avoid pronouns where natural; when one is needed, prefer "we" to "you". (Course-specific notes,
  such as links to my homework, may use "I".)

## Building ideas

- Concrete before abstract: open with an example or scenario, then formalize.
- Introduce an equation only after its necessity is clear from examples and reasoning. Explain every
  symbol. Prefer a small worked example with real numbers, computed and checked.
- History as a sequence of problems, attempts, and breakthroughs, not a list of dates.
- Be candid about limitations, failed assumptions, and open questions.
- Connect techniques to the deeper principles they rest on, and classical methods to modern ones.
- Metaphor sparingly, and only when it clarifies.

## Language

- Precise observation over inflated language. Let the technical content carry the interest.
- Do not use em-dashes. Do not use "delve", "realm", "landscape", "journey", "tapestry", "crucial",
  "pivotal", "moreover", "furthermore". The exceptions are the technical terms "fitness landscape" and
  Wright's "adaptive landscape" in evolutionary computation. Avoid reflexive groups of three and sentences that open with
  a stack of adjectives.
- Titles are specific and descriptive. Avoid "Advanced"; say what makes the content advanced.
- American spelling in the site's own text: color, behavior, modeling, center, gray, labeled, neighbor,
  analyze, catalog, canceled. Quotations, code, the titles of cited works and proper names keep their
  own spelling (the Internet Archive, the Centre for British Progress, the grey wolf optimizer).
- House forms: **TF-IDF** (lowercase tf, idf and wf only as symbols or scheme labels, as in
  $\mathit{tf}_{t,d}$ or the tf / tf-idf / wf-idf columns of a SMART comparison); **k-means**, capitalized
  only at the start of a sentence, with the number of clusters keeping whichever symbol the article uses
  ($K$ or $k$); **dataset**; **p-value**; **t-test**. Lint checks these spelling groups
  (`tools/analysis/lint_terms.json`).

## Structure

- Each course topic has a landing page (`type: topic`): an overview of the topic, then a curated,
  grouped list of articles. Planned articles are listed before they exist.
- Articles run about 2,000 to 6,000 words. Split longer material into linked articles, unless a
  single derivation or worked example needs the room.
- No numbering (such as "IR-1.1.1") in titles or URLs. Order lives on the topic page.
- Explain each concept fully once, in the topic where the course teaches it. Elsewhere, summarize in
  a sentence or two and link to it. Topics are written in course order, so later articles can build
  on earlier ones.
- End with a References section.

## Figures, tables, worked examples and demos

Articles are meant to teach, so a picture or a fully worked example is worth adding wherever it
lets the reader see what the prose describes. Add them where they earn their place, not by quota.

- **Worked examples.** Carry one small example through the article from start to finish: the same
  five documents, the same four-page link graph, the same 8-bit genome. Show the intermediate
  values, not just the answer, so the reader can redo the calculation by hand. Compute every number
  with a script (keep it in `tools/experiments/` or alongside the figure script) and state the
  rounding.
- **Derivations.** When a method rests on mathematics (PageRank's eigenvector, the BM25 weight from
  the binary independence model, the schema theorem, CMA-ES's covariance update), walk through the
  derivation step by step, saying why each step is taken, before stating the result.
- **Tables** (Markdown pipe tables) for small matrices, step-by-step traces, and comparisons. Keep
  them narrow enough for a phone; split a wide table rather than squeezing it.
- **Figures** are SVG files made by a script, never drawn by hand in an image editor, so they can be
  regenerated and checked. Write `tools/figures/<slug>.py` using `tools/figures/wikifig.py` (the site
  palette, dark theme, deterministic output); it saves to `app/static/wiki/<slug>/`. Embed with
  `{{figure: name.svg | Caption}}` on its own line. The caption says what to notice, not only what is
  drawn, and doubles as alt text. Plot the article's own example or experiment data, label lines
  directly, and never rely on color alone. Diagrams (graphs, trees, pipelines) can be drawn with
  matplotlib or written as SVG by the script; keep text at least 11 px.
- **Videos.** `{{video: <YouTube id> | Caption}}` embeds a privacy-enhanced YouTube player. Use for the
  author's own presentations, or for a canonical recording (a paper's official demo) where one exists.
- **Interactive demos.** `{{demo: name | Caption}}` mounts `app/static/wiki/demos/<name>.js` into the
  figure. Use one where manipulating the idea teaches more than a still picture: stepping power
  iteration, dragging BM25's parameters, watching k-means move. Demos are plain JavaScript with no
  libraries, find their container with `document.querySelectorAll('.demo[data-demo="<name>"]')`, draw
  with SVG in the site palette, work with keyboard and touch, and fit a 360 px screen. The same idea
  must also be explained in the prose, so the article stands without JavaScript.

## Teaching structure (added after the November 2026 pilot)

These rules add to "Building ideas" and "Language"; all earlier rules still hold.

**The first paragraph states what the page establishes** (23 November 2026, from the second-opinion pilot, `docs/reviews/2026-11-23-second-opinion-pilot.md`). An agent may read only the opening, or only one section, so the first paragraph gives the page's results, concretely and with the conditions under which they hold: the theorems, the numbers, the verdict on the paper. Aim for about 120 words; lint flags a first paragraph over 130 (`opening-length`, with each math span counted as one word). The hook (the running example and the question) moves to paragraph 2; nothing else is cut. Example, from `symmetric-groups`:

- *Before*, the first paragraph was the hook: "Exchange the tiles 14 and 15 of a solved 15 puzzle, and no sequence of slides will put it right. Swap two edge pieces of a solved Rubik's cube, and no sequence of turns will repair it. ... This article proves that the number has a fixed parity."
- *After*, it states the results: "The symmetric group $S_n$ of all $n!$ permutations of $\{1, \ldots, n\}$ has these properties for every $n$ ... Every permutation is a product of disjoint cycles, unique up to order and 1-cycles. Its order is the least common multiple of its cycle lengths. ... A permutation with $c$ cycles, fixed points included, has sign $(-1)^{n - c}$ ... For $n \ge 2$ the even permutations form the alternating group $A_n$, of order $n!/2$." The 15 puzzle and the cube open paragraph 2.

**Openings.** After that first paragraph, open with the unit's running example in one or two sentences, and end the paragraph with the question the article answers. Define the main term in the next paragraph, after the question. Every detail in the opening must be in the article's sources or scripts. A vivid opening is never a reason to add an unsourced anecdote.

**Map.** After the opening, give the route in three to five short sentences ("First... Then... Finally..."). Name the prerequisite article in one sentence if the article assumes it.

**Sections answer questions.** Each `##` section should answer a question the previous one raised. Where the link is not obvious, make the first or last sentence of a section a one-line bridge: a question ("Nine of the 100 intervals miss... so is something wrong?") or a return to the example ("Back to the health department."). A heading may be phrased as a question when the section answers exactly that question.

**Intuition, then formalism, then check.** Before a derivation, state in plain words what it will show, in at most three sentences ("Here is the idea in one sentence...", "Here is the plan of the derivation"). Then derive, defining every symbol at or before first use, next to the formula. Then check the result on the running example with script numbers. Label long derivations in bold ("**The formal version.**") so a reader can skip and return.

**Running example.** Use one or two datasets for the whole unit and refer back to them by name ("the board member", "the ten sleep patients"). A new example needs a reason the running one cannot serve.

**Sentences.** Aim for a long-sentence share (over 30 words, as `tools.analysis inventory` counts it) of 8% or less and a mean of 14 to 18 words. Do not aim for zero long sentences: fragments of 8 words or fewer should stay near a fifth of all sentences or below. Split at "which" clauses, at semicolons joining separate claims, and at inline lists (make three or more parallel items a bulleted list). Lead each paragraph with its point.

**Misconceptions.** Name the common misreading in the reader's own words, then resolve it with the running example. Add "**Check your understanding.**" moments wherever the reader can usefully predict a result before reading it: a bold label, a question the reader can actually attempt, and the answer in the next paragraph (the renderer has no collapsible blocks; do not use a blockquote, which renders as a muted aside). Err on the side of including them, up to about one per major section; a later pass will trim any that feel excessive for the audience.

**Figures and captions.** A caption says what to notice in imperative or plain form ("Notice that...", "Read across the panels..."). If the point of a figure is in a region the eye cannot see (tails, small differences), add a magnified panel and label it with the script's numbers.

**Closings.** End the body, before "In Python" and References, with a short section ("What we have learned") of one or two paragraphs: what the article established, and the question it leaves for the next article, with a link to it. The last article of a topic links to the first article of the next topic.

**Voice.** "We" for the shared work of the article; no "you". An aside is allowed when it says why something is surprising or important, grounded in the content ("That may be surprising, given how skewed the population is"). No exclamation points or hype.

**Canonical homes.** When a concept is first fully explained in a unit (in course order), that article is its home: give it the complete treatment, including the properties later articles need, and state at the top that later articles build on it. Later articles keep their page-specific derivation and replace restated definitions with a clause and a link ("independent chi-squared variables add; [[home|...]] defines the distribution"). Record consolidation-only edits in the ledger as `consolidate-1`, so `prose-1` coverage stays honest.

**Depth and length.** Never cut a derivation, caveat, citation or number for readability; move it instead. Expect a pedagogical pass to add 10 to 20% to an article's words; more than that means the maps, bridges or closing are too long.

### Reference over instruction (owner, 15 November 2026)

The course pages are a reference, not a course to be examined on. After the owner's projects are graded they
become collections in the combined library, with the curricula as starting guidelines. Where this section and
the rules above disagree, this section wins.

- **Answer every question where it is asked.** A question may open a page or a section only if the next
  sentence or the same paragraph answers it. No question is left for a later section or a later article;
  say what the later article establishes instead ("That is the subject of ...").
- **No "Check your understanding".** State the result as a labelled example ("**Example (a negative
  dividend).**") with its answer in the first sentence. Keep the content of every existing check; drop only
  the withholding.
- **Full proofs.** Never "the argument is the same", "similarly", "left to the reader" or a hint in place of a
  proof. Write the other case out, or cite the article and result that proves it.
- **Worked problems.** End each article, before "Where it leads", with a "Worked problems" section: the
  course's assignment problems for that section, each stated and solved in full, in our own words, using only
  results the unit has proved. Say which assignment they come from. Correct a problem's statement where the
  original was loose, and say what the complete answer is, not only one answer.
- **Verify.** Every new number and every general claim checked on small cases goes into the article's script
  in `tools/experiments/` under a "Worked problems" heading.
- Openings, maps, plain-words ideas before proofs, the running example and the closing section stay.
- Ledger: record the conversion as `reference-1` (verdict `revise`, since the text changed), and the
  independent read that follows as `review-2`.

### Checklist per page

0. Reference over instruction: is every question answered where it is asked, every proof complete, and are
   the worked problems in?
1. Does the first paragraph state what the page establishes (about 120 words), with the opening question in
   paragraph 2?
2. Is there a map?
3. Does each section start or end with a bridge?
4. Is there a plain-words intuition before every derivation?
5. Is every derived result checked on the running example?
6. Is at least one misconception named (as a labelled example with its answer stated, not as a check moment)?
7. Does every caption say what to notice?
8. Is there a closing section with a next link?
9. Is the long-sentence share ≤ 8%, words +≤ 20%, and are all numbers unchanged or re-run?
10. Do the canonical links follow the overlap and terms output?
11. Is lint unchanged?

## Sources and accuracy

- The draft notes are Deep Research output with citations stripped and some weak sources. Treat their
  claims as unverified. Check facts, formulas, dates, and attributions against the textbook (Manning,
  Raghavan, and Schütze, *Introduction to Information Retrieval*, 2008) and original papers.
- Cite authoritative sources: textbooks, original papers, official documentation. Not blogs, exam-prep
  sites, or mirrors of the textbook.
- Do not quote or cite internal course slides or homework handouts.
- Compute every number in a worked example; do not copy numbers from the drafts unchecked.
