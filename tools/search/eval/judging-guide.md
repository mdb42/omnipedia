# Judging guide for topical queries

This guide is for anyone, human or model, who grades the pooled results in `pool.tsv` for the
informational queries in `topical.tsv`. The grades go in `qrels.tsv` and feed nDCG@10 and recall@20 in
`tools/search/evaluate.py`. Two judges who follow it on the same pair should give the same grade, or
grades one step apart.

## What you judge

Each row of `pool.tsv` is one pair: a query (with its `need` in `topical.tsv`) and one page of the site.
You judge **the page against the stated need**, not against the query's words.

- **Read the need first.** The `need` column says what a reader who typed the query wants to learn. A
  page that repeats the query's words but does not serve the need is not relevant.
- **Read the page, not the result list.** Open the page (`/wiki/<slug>` or `/library/<slug>`, or
  `app/content/<section>/<slug>.md`). Read the summary, the headings, and the sections that bear on the
  need. Do not judge from the title or the snippet alone.
- **Judge each page on its own.** Do not lower a grade because a better page exists or because the page
  repeats another one. Duplicates are graded the same. Do not look at the rank the search gave it; the
  `ranks` column is there for bookkeeping, and judges should hide it if they can.
- **Judge what the page contains, not what it links to.** A link to the right page is not an answer,
  but a page whose own text summarizes another page's finding does contain that content.
- **Do not judge correctness.** Assume the site's pages are accurate. Grade whether the content
  addresses the need.

## The scale

| Grade | Name | The page... |
|---|---|---|
| 3 | Highly relevant | is about the need. A reader could stop here: the page's main subject, or a substantial section (several paragraphs or more), answers the need directly. |
| 2 | Relevant | answers part of the need, or answers it in one focused passage (a paragraph or a few), while its main subject is something else. A reader would be glad to have it. |
| 1 | Marginal | touches the need: mentions the concept, defines it in passing, or lists it among other things, without explaining or giving evidence. A reader would learn little about the need from it. |
| 0 | Not relevant | does not address the need, including pages that match the query's words in another sense or only in boilerplate (references, "How it connects" lists, navigation). |

Decision procedure, in order:

1. Does the page say anything about the need beyond the query's words appearing? If no: **0**.
2. Is there at least one paragraph that explains, argues or gives evidence on the need? If no: **1**.
3. Is the need the page's main subject, or is a substantial section devoted to it, so that the page
   alone would satisfy most readers? If yes: **3**. Otherwise: **2**.

When torn between two grades, give the lower one and write a short note (see below).

### Special cases

- **Topic and collection pages** (type `topic`: course topic outlines, *Anthropic Research*, *Data
  Science*). Grade them by their own text. An outline whose overview paragraph explains the need is 2
  or 3 by the procedure; one that only lists article titles on the subject is 1.
- **A study, not the concept.** For needs that ask for evidence ("evidence that system prompts change
  model behavior"), a note on a study that measured the effect is 3 if the measurement is its main
  result, 2 if it is one of several results.
- **Broad needs with several parts** ("how does X differ from Y"). A page that covers X thoroughly but
  says nothing about Y or the difference is 2. The comparison itself, or both halves, is needed for 3.
- **Course exercises and worked solutions** count like any other content.
- **Same concept, other field.** A page on "precision" in classifiers for a need about precision in
  retrieval is graded by how much of it carries over; usually 1 or 2.

## Calibration examples

These use queries that are not in `topical.tsv`, so that the examples do not pre-judge the set.

**Query:** how does the Porter stemmer reduce words. **Need:** the steps and rules of Porter's algorithm
and what they do to words.

| Page | Grade | Why |
|---|---|---|
| `porter-stemmer` (The Porter Stemmer) | 3 | Its subject; walks through the rules. |
| `stemming-and-lemmatization` | 2 | A section compares the main stemmers, Porter among them, but the page is about stemming in general. |
| `how-this-search-works` | 2 | Explains how this site's index applies Porter's stemmer and shows its stems, in one section. |
| `tokenization` | 1 | Mentions stemming as the next step of the pipeline without explaining it. |
| a reading note that cites "Porter" only in its references | 0 | The word matches; the content does not. |

**Query:** do backdoors survive safety training. **Need:** evidence on whether hidden triggered
behaviors persist through standard safety training.

| Page | Grade | Why |
|---|---|---|
| `sleeper-agents` | 3 | The persistence of backdoors through safety training is the paper's main result. |
| `a-small-number-of-samples-can-poison-llms-of-any-size` | 2 | Its main result is about installing backdoors, with a passage on how continued clean training and simulated alignment weaken or remove them. |
| `simple-probes-can-catch-sleeper-agents` | 1 | One sentence restates the Sleeper Agents finding; the post itself is about detecting backdoors with probes and does not say whether its models went through safety training. |
| a page that lists "sleeper agents" only among related work | 0 or 1 | 0 if the phrase appears only in links or references, 1 if a sentence states what the work found. |

## Recording grades

Append one line per judged pair to `qrels.tsv` (tab-separated, header `qid	slug	grade	judge`):

```text
qid	slug	grade	judge
T01	constitutional-ai-harmlessness-from-ai-feedback	3	mdb
```

- `judge` names who judged: a person's initials, or a model identifier with its version (for example
  `claude-opus-5-5`). Use one name per judge throughout; `evaluate.py --agreement` compares judges
  and `--judge NAME` evaluates with one judge's grades. With several judges and no `--judge`, grades
  are averaged.
- Judge every pooled pair of a query, not only the top 10, or recall@20 is not meaningful.
  `pool.py --unjudged` lists what is left.
- Notes on hard cases go in `judging-notes.md` as `qid slug: note`, so they can be reviewed.

## Model judges

A model judge receives, for each pair, this guide, the query, the need, and the full Markdown of the page
(frontmatter and body), and returns one grade with a one-sentence reason. Give it no ranks, scores or
other pages' grades. Grade a query's pairs in a shuffled order. Before its grades are used, a person
judges a sample of at least 100 pairs, stratified by the model's grades, and `evaluate.py --agreement`
reports exact agreement and quadratic-weighted kappa; report both with any result that uses model
grades.
