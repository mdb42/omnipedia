# Reviewing the Anthropic research notes

This guide is for reviewers of the reading notes in the Anthropic Research collection
(`app/content/library/`, collection page `anthropic-research`), the thread sections on that page, and
the evidence map `written-principles-and-model-behavior`. It replaces the course style guide's
teaching checklist for these pages. The rights rules, banned words and house forms in
`docs/wiki-style-guide.md` still hold, as do the note format and rights rules in CLAUDE.md.

A review is judged by the questions it asks. A reviewer who asks only "is this clear?" will produce
a clearer note that may still misstate the paper. Most of this guide is the questions.

## Who reads these notes

Three readers, in this order of priority:

1. **A researcher, human or model, who will act on the note**: cite it, build an experiment on it,
   or decide whether the original is worth reading. They need the claim at the strength the paper
   supports, where in the paper it is, and what would change it.
2. **The site's search API**, which returns notes section by section to assistants. Each section
   must stand on its own: the subject named, the paper and its location given, nothing that depends
   on a sentence two sections up.
3. **The site owner**, who uses the collection for research in technical communication.

## The standard: write as the field writes

The model is the writing on transformer-circuits.pub and the best of Anthropic's papers, held to
the citation discipline of an IEEE Transactions paper. Concretely:

- **Lead with the result**, then how it was obtained, then how far it goes.
- **Separate observation from interpretation.** "Ablating the feature reduced the behavior from 63%
  to 9% (Figure 4)" is an observation. "The feature represents deception" is an interpretation, and
  the note says whose it is and what supports it.
- **State uncertainty explicitly and in proportion.** The field's best writing says "we are unsure"
  where it is unsure and "this is strong evidence" where it is. Neither hedges everything nor
  hedges nothing.
- **Define a term before its first use**, and use it the same way throughout. Terms that carry
  contested meaning (feature, circuit, deception, belief, intent, faking, welfare) keep the paper's
  definition, and the note says that it is the paper's.
- **Numbers carry their conditions**: model, scale, dataset, number of samples or seeds, and the
  comparison. A number without its comparison is not a finding.
- **No hype and no deflation.** Words like "groundbreaking", "proves", "merely" and "just" are
  almost always wrong in a note.
- **Figures are described, not republished.** A note may plot numbers a paper reports, in a figure
  made by our own script and captioned with its source.

## The reviewer's method

Work in this order. The order matters: it is designed to stop the note from anchoring the review.

1. **Read the paper first, not the note.** Use the PDF (the vault extract can have image-data
   failures and lost tables). Write, for yourself, a five-line summary: the question, the method,
   the two or three main results with numbers, the main limitation, and the one claim the authors
   most want the reader to take away.
2. **Then read the note** and compare it with your summary. Every difference is a finding, in one
   direction or the other: either the note is wrong or your summary is.
3. **Run the panel** (below): read the note once in each role, asking that role's questions.
4. **Pre-mortem.** Suppose that a year from now this note is found to have misled a reader. What is
   the most likely reason? Check that first.
5. **Edit, then write the review memo** (see "Output").

## The panel

Read the note in each of these roles. They are roles, not people: do not attribute views to named
individuals.

### The paper's lead author

- Would the authors recognize their result in this note, at this strength?
- Is the claim the authors care most about stated as they state it, including its hedges? Find the
  sentence in the note the authors would most object to.
- Has the note dropped a caveat the paper puts in the main text, or promoted an appendix finding
  to a headline?
- Does the note attribute motives or plans to the authors that the paper does not state?

### The empirical methodologist

- What exactly was measured, on what data, with how many samples, seeds or runs? Is the variance
  or interval reported, and does the note report it?
- What is the comparison? Baseline, ablation, earlier model, human performance? Is it a fair one?
- Who or what graded the outputs: humans (how many, how trained), a classifier, or a model? If a
  model graded, was that grader validated, and does the note say so?
- Could the result be an artifact of the prompt, the format, the evaluation set, or contamination?
  Does the paper test for that?
- Which model or models? Results about one model generation are reported as such, with the
  generation named, not as facts about "language models".

### The interpretability researcher

- Is the evidence causal (ablation, steering, patching) or correlational (activation, attribution)?
  The note's verbs must match: "is associated with" for correlation, "drives" or "is necessary for"
  only for interventions that show it.
- Are feature labels presented as the authors' hypotheses, with the evidence for each label?
- Does the note report what the method fails to explain: reconstruction error, dead or uninterpretable
  features, the share of behavior accounted for?
- Is mental-state language ("the model plans", "knows", "intends") the paper's, flagged as the
  paper's, and backed by what the paper shows?

### The alignment researcher

- What is the threat model or motivating risk, and does the note state it?
- Is the system a model organism built to show a behavior, or a behavior observed in a production
  model? The note must say which; the two support very different conclusions.
- What generalization does the paper claim (across models, scales, prompts, training methods), and
  what generalization does it actually test?
- What did later work find? Check later notes in this collection and the follow-up papers the
  authors cite. A result later revised or extended is reported with the revision.

### The informed skeptic

The strongest outside objection to the paper, stated fairly. Common families, to be checked against
the paper rather than assumed:

- **Verification.** Closed weights and internal models limit replication; evaluations designed and
  graded by the same organization that trains the model; work published as a blog post or preprint
  without peer review.
- **Construct validity.** Does the benchmark measure the property its name claims (honesty,
  sycophancy, deception, welfare)?
- **Anthropomorphism.** Does the framing import human mental-state concepts that the evidence does
  not require?
- **Legitimacy and values.** For work on constitutions, character and societal impact: whose values,
  chosen how, accountable to whom?
- **Interest.** Results that favor the publisher's products or policy positions get the same
  scrutiny as any other, no more and no less.

Write the strongest objection in one sentence in the review memo. Then ask: does the note give the
reader what they need to judge that objection (the setup details, the grader, the limitation)? The
note itself does not argue the objection. Where a **published** critique, replication or failed
replication exists, the note may cite it in its limitations section. Never invent or paraphrase from
memory a critique, a critic, or a replication: find it, read it, cite it, or leave it out.

### The future reader

- Can each section be quoted alone and still be correct?
- Is every number located (section, table, figure, appendix) and dated by the paper's date?
- Are the research questions at the end answerable, and does each say what evidence would answer
  it? A question that is really an argument ("doesn't this show that...") is rewritten or removed.
- Do the links go to the notes and articles a researcher would want next, and nowhere else?

## The verb ladder

The note's verb must match the evidence. From strongest to weakest:

| Verb | Use when |
|---|---|
| shows, demonstrates | a controlled result, replicated within the paper, that the authors present as established |
| finds, measures, reports | a measured result, with its conditions |
| suggests, is consistent with | evidence that supports a reading without excluding others |
| proposes, hypothesizes, argues | the authors' interpretation or position |
| speculates, raises the possibility | the authors mark it as speculative |

When the paper's own verb is weaker than the note's, the note is wrong. When the paper's verb is
stronger than its evidence, the note keeps the paper's verb, attributes it ("the authors conclude"),
and lets the evidence section show what was measured.

## Neutrality and the owner's research

The notes are neutral. Reviewers of individual notes are **not** given the owner's research thesis,
and a note is never revised to make it more useful to an argument. A reviewer who knows the
argument looks for evidence that supports it; the collection is worth more to every reader,
including the owner, if each note is faithful to its paper alone.

The owner's interests enter in two places only:

- **Section 4 of each note** (the written principles, prompts or instructions a system was trained
  or prompted with), which exists because the collection is used to study documents that govern
  behavior. It is descriptive: what the text was, how it was used, what the paper says about its
  wording.
- **The evidence map** (`written-principles-and-model-behavior`), which is organized by question.
  Its reviewer is given the owner's research question, and is asked to make the map **adversarial
  to it**: for every question, the strongest evidence on each side, with the evidence against given
  as much space as the evidence for. The test of the map is whether a critic of written-principle
  methods would accept it as a fair account.

## Output

- **Edits** to the note, with the Edit tool, one file at a time.
- **A review memo** in your final report, per note:
  - verdict: ship, ship after fixes made, or needs the owner;
  - your five-line blind summary, and where the note differed from it;
  - the sentence the authors would most object to (before and after);
  - the skeptic's strongest objection in one sentence, and whether the note equips the reader to
    judge it;
  - the pre-mortem answer;
  - each number and quote you checked against the PDF, with its location;
  - anything you could not verify.
- **One ledger line per changed page**: `slug<TAB>research-1<TAB>short note`.

## Restrictions

- Summarize in our own words, with short quotes in quotation marks and their locations; quote
  principles exactly. Never republish a paper, its figures or its tables.
- The `Questions.md` files in the vault are drafts by earlier Claude sessions, not the owner's
  writing, and contain errors. Use them only as raw material, and check every claim in them.
- Vault extracts with very long lines are image-data failures: ignore those lines and use the PDF.
  Do not edit vault files.
- Do not put first-person statements in the owner's mouth.
