# Wiki style guide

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

## Sources and accuracy

- The draft notes are Deep Research output with citations stripped and some weak sources. Treat their
  claims as unverified. Check facts, formulas, dates, and attributions against the textbook (Manning,
  Raghavan, and Schütze, *Introduction to Information Retrieval*, 2008) and original papers.
- Cite authoritative sources: textbooks, original papers, official documentation. Not blogs, exam-prep
  sites, or mirrors of the textbook.
- Do not quote or cite internal course slides or homework handouts.
- Compute every number in a worked example; do not copy numbers from the drafts unchecked.
