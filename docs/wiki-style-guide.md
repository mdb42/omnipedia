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

## Structure

- Each course topic has a landing page (`type: topic`): an overview of the topic, then a curated,
  grouped list of articles. Planned articles are listed before they exist.
- Articles run about 2,000 to 5,000 words. Split longer material into linked articles.
- No numbering (such as "IR-1.1.1") in titles or URLs. Order lives on the topic page.
- Explain each concept fully once, in the topic where the course teaches it. Elsewhere, summarize in
  a sentence or two and link to it. Topics are written in course order, so later articles can build
  on earlier ones.
- End with a References section.

## Sources and accuracy

- The draft notes are Deep Research output with citations stripped and some weak sources. Treat their
  claims as unverified. Check facts, formulas, dates, and attributions against the textbook (Manning,
  Raghavan, and Schütze, *Introduction to Information Retrieval*, 2008) and original papers.
- Cite authoritative sources: textbooks, original papers, official documentation. Not blogs, exam-prep
  sites, or mirrors of the textbook.
- Do not quote or cite internal course slides or homework handouts.
- Compute every number in a worked example; do not copy numbers from the drafts unchecked.
