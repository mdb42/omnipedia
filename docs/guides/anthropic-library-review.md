# Reviewing the Anthropic research notes

This guide is for reviewers of the reading notes in the Anthropic Research collection
(`app/content/library/`, collection page `anthropic-research`), the thread sections on that page, and
the evidence map `written-principles-and-model-behavior`. It replaces the course style guide's
teaching checklist for these pages. The rights rules, banned words and house forms in
`docs/guides/wiki-style-guide.md` still hold, as do the note format and rights rules in CLAUDE.md.

A review is judged by the questions it asks. A reviewer who asks only "is this clear?" will produce
a clearer note that may still misstate the paper. Most of this guide is the questions.

The guide was revised after a pilot on the ten notes of the Constitutional AI thread (November 2026).
In that pilot no number was wrong. The errors were of another kind: dropped caveats, a claim's
scope lost when a sentence was read alone, verbs stronger than the paper's, connections the note
drew presented as the paper's, and a blog post's result that its later peer-reviewed version
revised. The questions below are aimed at those. A third version (November 2026) adds the checks
that the rollout across the collection's nine threads showed to be productive; they are collected in
"Checks learned in the rollout" below. A fourth version (November 2026) adds what the review of the
remaining 77 notes taught: sections for usage and economic studies, essays and policy documents, and
tool and design posts, and further checks in each list. A fifth version (November 2026) adds what
the first batch of new notes taught, written from scratch and then reviewed: a section on writing a
new note, and checks on archived pages, charts and claims that a source contradicts itself. The
memos behind every check are in `docs/reviews/`.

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
  contested meaning (feature, circuit, deception, belief, intent, faking, character, welfare) keep
  the paper's definition, and the note says that it is the paper's. Where the paper uses such a term
  without defining it, the note says so.
- **Numbers carry their conditions**: model, scale, dataset, number of samples or seeds, and the
  comparison. A number without its comparison is not a finding. Two numbers measured differently
  (an average over three evaluations and a rate on one) are not compared as if they were alike.
- **No hype and no deflation.** Words like "groundbreaking", "proves", "merely" and "just" are
  almost always wrong in a note.
- **Figures are described, not republished.** A note may plot numbers a paper reports, in a figure
  made by our own script and captioned with its source.
- **Our own work is labeled as ours.** A value read from a plot that prints no numbers is marked
  ("about 0.86, read from Figure 9, which prints no values"). Arithmetic we derive from the paper's
  numbers is marked as ours. A connection to another paper that the source does not make is marked
  as the note's ("This note connects..."), never written as if the paper made it.
- **Quotations are exact.** The house ban on em-dashes applies to our prose, not to quoted text.

## The reviewer's method

Work in this order. The order matters: it is designed to stop the note, and other notes, from
anchoring the review.

1. **Find the version of record.** Many items exist in two or more versions: an anthropic.com post
   and a longer technical version (an arXiv paper, a conference paper, an Alignment Science Blog
   post), or a preprint and its later peer-reviewed form. Read the fullest and latest version. Where
   versions disagree in a number or in emphasis, the note follows the fuller version and reports
   the difference. For a blog post, the numbers often live in figures and tables that the vault
   extract drops: fetch the post's images or the technical version rather than trusting the extract.
2. **Read the source before the note, and before any other note that cites it.** Use the PDF or the
   full text (the vault extract can have image-data failures and lost tables). Write, for yourself, a
   five-line summary: the question, the method, the two or three main results with numbers, the main
   limitation, and the one claim the authors most want the reader to take away.
3. **Then read the note** and compare it with your summary. Every difference is a finding, in one
   direction or the other: either the note is wrong or your summary is.
4. **Run the panel** (below): read the note once in each role, asking that role's questions. A role
   whose questions do not apply (no internals evidence, no measurements) is skipped with a
   one-line reason in the memo; do not force it.
5. **Pre-mortem.** Suppose that a year from now this note is found to have misled a reader. What is
   the most likely reason? Check that first.
6. **Edit, then write the review memo** (see "Output").

## The panel

Read the note in each of these roles. They are roles, not people: do not attribute views to named
individuals.

### The paper's lead author

- Would the authors recognize their result in this note, at this strength?
- Is the claim the authors care most about stated as they state it, including its hedges? Find the
  sentence in the note the authors would most object to.
- Has the note dropped a caveat the paper puts in the main text, or promoted an appendix finding
  to a headline? (In the pilot, dropped main-text caveats were the most common fault.)
- Does the note attribute motives or plans to the authors that the paper does not state?
- Where a later paper from the same group revises the account, the note reports the revision and
  says which paper says what; it does not adjudicate.

### The empirical methodologist

- What exactly was measured, on what data, with how many samples, seeds or runs? Is the variance
  or interval reported, and does the note report it? **If none is reported, the note says so.**
- What is the comparison? Baseline, ablation, earlier model, human performance? Is it a fair one?
  Did the compared models start from the same point?
- **What is the floor?** Where an effect "emerges" or "appears" at some scale, was there anything to
  correct or improve below that scale?
- Who or what graded the outputs: humans (how many, how trained), a classifier, or a model?
  - If a model graded: was it validated against human judgment, and does the note say so?
  - **Is the grader part of the pipeline it judges** (a preference model trained with the same
    method, or crowdworkers from the pool whose preferences trained the model)?
  - **Were the graders told to prefer the property the method optimizes?** If so, the condition
    belongs in the sentence that states the result.
- **Does the evaluation score what the model generates, or how it ranks given options?** A
  likelihood-ranking result is not a claim about generated behavior.
- Could the result be an artifact of the prompt or its single wording, the format, the evaluation
  set, or contamination? Does the paper test for that?
- Which model or models? Results about one model generation are reported as such, with the
  generation named. In an essay or survey that cites others' results, ask this **per cited result**:
  which model, and is the evidence causal or correlational?
- If the item reports no measurements at all, the note says so, and any anecdote is labeled as an
  anecdote.

### The interpretability researcher

Applies when the item makes claims about a model's internals; otherwise skip it with a reason,
keeping only the last question below, which applies to every note.

- Is the evidence causal (ablation, steering, patching) or correlational (activation, attribution)?
  The note's verbs must match: "is associated with" for correlation, "drives" or "is necessary for"
  only for interventions that show it.
- Are feature labels presented as the authors' hypotheses, with the evidence for each label?
- Does the note report what the method fails to explain: reconstruction error, dead or uninterpretable
  features, the share of behavior accounted for?
- Is mental-state language ("the model plans", "knows", "wants", "has a character") the paper's,
  flagged as the paper's, and backed by what the paper shows?

### The alignment researcher

- What is the threat model or motivating risk, and does the note state it?
- What kind of system is it: a model organism built to show a behavior, a research model used to
  test a method, or a production model? The note says which, and for research models whether later
  production models inherit the method.
- What generalization does the paper claim (across models, scales, prompts, training methods), and
  what generalization does it actually test?
- What did later work find? Look for work that **re-analyzes, extends or contradicts** the result,
  not every note that cites it: the follow-up papers the authors cite, later notes in this
  collection that revisit it, and later system cards that report using the method. A result later
  revised is reported with the revision.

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
reader the facts needed to judge it (the setup details, the grader, the limitation)? For the
legitimacy objection those facts are about process and authority: who drafted the text, with what
outside input, who approves it, who can change it, and what the text itself concedes. The note
reports these facts; it does not argue the objection.

**Published critiques and replications.** The note may cite one in its limitations section. It
counts as published if it is public and attributable: a paper, a preprint, a report, or a post on a
research forum such as LessWrong or the Alignment Forum. It counts as read only if you read its full
text (download it to the scratchpad); a search snippet, an abstract alone or a fetch summarizer's
paraphrase does not count. Spend a few targeted searches, then stop; list in the memo anything
promising you found but did not read. Never invent or paraphrase from memory a critique, a critic,
or a replication.

### The future reader

- Can each section be quoted alone and still be correct? In particular, **does any sentence rely on
  a scope set by the sentence before it** (a model size, a step count, one condition)? In the pilot,
  "parity was reached only when models were told not to use race" was true only of the 175B model
  named a sentence earlier.
- Is every number located and dated by the paper's date? Locations: section, table, figure or
  appendix for papers; section headings for posts without numbered sections; timestamps for
  videos and transcripts; for documents whose web and PDF forms differ, the section heading and
  the PDF page, with the edition recorded.
- Are the research questions at the end answerable, and does each say what evidence would answer
  it? A question that is really an argument ("doesn't this show that...") is rewritten or removed.
  **Never renumber research questions**: the evidence map cites them by number.
- Do the links go to the notes and articles a researcher would want next, and nowhere else? A link
  to later work that revises or extends the result is in scope for a note's reviewer.

## Checks learned in the rollout

Each of these found a real fault in at least one note during the rollout. Apply them along with the
panel.

### Versions and companions

- Compare the first and latest arXiv versions, not only post against paper. Caveats are sometimes
  added after public criticism (Sycophancy to Subterfuge's v3).
- Look for a proceedings version even when arXiv lists only v1. A published version can renumber
  every figure and appendix (Many-shot jailbreaking at NeurIPS), correct a method description
  (Constitutional Classifiers++ at ICLR), or quietly drop claims (Model-Written Evaluations at ACL).
  The style file in the arXiv source tarball (for example `iclr2026_conference.sty`) is a quick clue.
  If a version cannot be retrieved, follow the one you read and say so in the note.
- Re-check any "post only" status against arXiv.
- For tools, the repository and later releases are versions too: code moves, defaults change (a
  judge told the target's identity by default).
- Read the paper's companion forum post and its comments, and follow the authors' links from there.
  Co-authors' caveats in comments have repeatedly been stronger than the paper's own hedges. Cite a
  named person's public comment by name and date, and report any conflict of interest they disclose.
- On transformer-circuits.pub, the "Comments & Replications" section is a companion source too, and
  it can differ between the web and arXiv versions.
- Search later publications from the same developer for the earlier work's name: a later system card
  can revise an earlier card's number or comparison in a footnote.
- Check an outside critique's own description of the paper against the paper. Critiques sometimes
  misdescribe their target.
- For older work, search for outside replications at larger scale and for later papers that cite it
  (on transformer-circuits.pub, the separate `bibliography.bib` shows whether a later paper links
  back). The most useful revisions of 2021 to 2023 papers came from outside work.
- Forum comments by authors can be weaker as well as stronger than the paper; report both. An
  author-contributions section can hold elicitation statements ("required careful tuning of
  hyperparameters") that the main text leaves out.
- A later post in the same series (a "phase two", a later report, a later card) is a version of
  record for facts the original omits (the model used, the date) and for revisions. When a later
  report revises a number, put the revision in the same bullet as the number, not only under "How it
  connects".
- Files a post points to are sources: released seed or idea lists, dataset changelogs and discussion
  pages, the code at the release commit. Check the post's description of them against them. A
  dataset's changelog can remove questions the post scored; an idea list can outline methods the post
  calls discovered; a later bug may or may not have existed at release.
- For a living repository, the version of record is the commit at the post's date.
- Check counts against the partner's or tester's own published records (security advisories, an
  external tester's report, a public leaderboard's archived snapshots and submission repository).
  Leaderboard metadata (attempt tags, model identifiers) is not evidence on its own.
- When a post says a cited paper validates its method, open the paper and find the validation.
- When a proceedings copy cannot be retrieved (OpenReview blocks scripted access), follow the arXiv
  version and say so. The Wayback Machine needs a browser user agent and the `id_` URL form, and its
  responses can come back gzip-compressed (`curl --compressed`).
- Before citing an archived or downloaded copy, confirm the saved file is the page: its size, its
  title and a phrase from the text. Bot-block and error pages save without complaint, and copies from
  different capture times that are byte-identical usually mean the fetch failed. Keep the file, and
  record its hash and snapshot ID, so a later reviewer who cannot fetch it can still check the claim.
  A claim about an archived text that no saved copy supports is removed until someone can read it.
- Check a claim of silent revision against the earliest capture, not only the one fetched first:
  text thought to be added may have been there from the start.
- Repository URLs move between organizations; cite the commit hash.
- A post's "related articles" cards are not citations. Only links in the text show what a post cites.
- An invited commentary's headline ("replicated the core claims") can be stronger than its detailed
  section. Report the section's findings at their own strength.

### Numbers and figures

- Check numbers in a post's text against the paper's figures and tables.
- Render figure pages as images (`pdftoppm`) or from the LaTeX source, and read printed labels; text
  extraction scrambles or drops them. Values printed as labels count as reported numbers; exact bar
  heights from a paper's LaTeX source count if labeled "from the paper's LaTeX source"; values read
  from unlabeled plots are marked as read from the figure. Cite rendered figure numbers; for web
  papers without numbered figures, cite the caption title.
- Check a caption's or summary sentence's description of an experiment ("only a single line
  differs"; "none of the experiments exceeded") against the appendix that gives the conditions and
  against each panel of the figure.
- Check numbers stated in the text against the axes of the figures they cite, and a paper's
  definitions against each other across sections.
- Is a reported change end to end, or the range of a curve?
- Check the released dataset when there is one: it can settle sample sizes, the meaning of a
  number, and what a "release" actually contains.
- Check an abstract's or summary's sentence against the figure it summarizes ("nearly vanishes" can
  mean about half remains), and a footnote's summary of robustness checks against the appendix figure
  it summarizes.
- Check a summary's regression wording against the figure's axes: a coefficient in levels is not a
  percent-for-percent effect. Record R² and axis units.
- When a report combines two numbers, confirm they come from the same grouping or chart; when
  figures use rubric cut-offs, check that they use the same ones; check an appendix's counts against
  its own prose.
- Count the denominator of every share claim: does it include unclassified, privacy-filtered or
  unlocated rows, or bundled records that each cover several items?
- A headline number found in no table or figure is marked as unlocated.
- On web pages, figure image file names can be numbered differently from the captions; embedded
  base64 or transparent images must be extracted and composited on white before their labels can be
  read; cropping and enlarging a panel can be needed. A footnote marker can fuse with a number in
  extracted text ("0.6" and marker 4 read as "0.64").
- Charts drawn in HTML carry their data in the markup: printed labels, flex weights (counts behind
  stacked bars) and whisker positions (interval endpoints) can be read from the page source. Values
  inferred this way are labeled as the note's inference.
- When a post's text and its figure may disagree, measure the bars or segments in pixels against the
  axis ticks before saying so, and give both readings.
- A number in a post can equal a paper's estimate and still measure something else (a raw gap in
  shares against an adjusted score). Check what each number measures, not only that they match.
- Do the arithmetic before a note says a source contradicts itself. Ranges that look inconsistent
  can agree once one category is included ("6% to 13%" and "0% to 13%"), and two percentages can be
  one category and the sum of two.

### Methodologist additions

- Is a headline rate the best of a sweep (layers, strengths, candidate directions) or a chosen
  setting?
- Is the headline margin against the strongest baseline, or against no defense?
- When a capability or accuracy curve exists for the same intervention, read it beside the headline
  curve: a "slight" cost can be large.
- Is final-rate parity hiding a difference in learning speed? Is the manipulated text present at
  evaluation time?
- In a human validation, what did "agreement" measure: independent coding, or acceptance of model
  output? Was the validation sample representative, or chosen where graders disagreed?
- Read grader prompts verbatim; they can be looser than the prose. Check a grader's model identifier
  against its stated name. A self-preference test measures leniency toward a labeled author, not
  shared reasoning. Look in the prompt appendix for what the grader is shown: a judge that sees each
  response labeled with the model that wrote it is not scoring blind.
- Grader circularity includes selection at inference time (best-of-n chosen by the same reward
  model), not only training.
- For model-generated datasets: did a model produce the matched variants, and did anyone check that
  they differ only in the variable?
- For model organisms: is the label a deterministic function of the inputs?
- For toy and synthetic studies: was a run selected (best of N), and does an analytic result cover
  the trained models or only an idealized one?
- For steering experiments: per-condition sample sizes and graders.
- For very large observational samples: effect size as well as significance.
- A comparison across model generations or cards holds the setting fixed (steering strength,
  scenario mix, how endorsement was measured), or the note says it does not.
- Which model plays which role (tested model, grader, monitor, generator, attacker)? "Evaluated on X
  and Y" can mean Y only judged. Against which attacker or monitor was the headline scored, and with
  what aggregation (per rating, or the maximum of several)?
- Is the baseline run in the same harness, or is it another team's entry under other settings?
- What does a trivial model score (a do-nothing output, the majority class)? An effect "above chance"
  may be small against that floor.
- Is the reported noise between seeds, or between neighboring settings of a scan?
- For approximate methods: what is the ground truth, and up to what scale was the approximation
  validated against it?
- Is the outcome a proxy (a keyword in the output) or judged harm or success?
- When a headline rate is near the classifier's plausible false-positive rate (0.1% against an
  unvalidated grader), say so, and say whether the validation set could estimate that rate.
- For a classifier, the capability cost is its false-positive rate at an operating threshold and its
  inference compute.
- For an aggregate figure (a productivity estimate), list each input as measured, model-estimated or
  assumed. When a result "replicates" an earlier one, check whether a parameter was chosen to make it
  replicate.
- Recompute worked examples and reported tests from their stated inputs. Recomputing a test from
  values read off its figure can reveal its units (segments of one transcript rather than teams).
- For pre-registered studies, compare the original and latest registration with the paper (OSF's
  API lists the revisions).
- For difference-in-differences designs, compare the post-period estimate with the pre-period
  coefficients, not only with zero.

### Reading and quoting

- "Read in full" means the main text plus every appendix the note relies on; on transformer-circuits
  papers the appendices often hold the results that most qualify the headline. Prompt catalogs and
  transcripts may be skimmed if you say so.
- Quotations stay exact, including their punctuation. The house ban on em-dashes never justifies
  changing a quotation.
- Inconsistencies inside a paper go in the memo; they go in the note only when they affect a result
  the note reports.
- `pdftotext -layout` can scramble tables; try plain `pdftotext` or the LaTeX source. LessWrong's
  search API is unreliable; find posts by web search, then fetch by post id or through a mirror.
  Extracted text can split words ("e nd"), so search it ignoring spaces.
- The verb ladder applies to sentences that paraphrase a later paper's account of an earlier result,
  not only to the paper's own claims.
- A published critique includes an attributable expert's own newsletter or blog when it is read in
  full; a search snippet or summary site does not count.
- `pdftotext` turns em dashes into "--" and can drop symbols such as "×". Render the page before
  copying a quotation that contains dashes or symbols.
- Converting a relative date in a news report ("on Wednesday") to a calendar date is our arithmetic;
  label it as such.

## Writing a new note

The collection now grows by new notes as well as by reviews of old ones. A writer drafts each note
from the version of record, and a separate reviewer then applies this guide, starting with a blind
summary. The first batch of 21 new notes (November 2026) showed where drafts go wrong:

- **Discrepancies are claims, not findings.** Writers reported many inconsistencies in their sources.
  Reviewers confirmed some (a spec described as drawn from a constitution's hard constraints that
  matches a different list; a figure that does not support its text) and rejected others as
  misreadings (consistent ranges, one category read as a total, a revision that was in the first
  copy). A writer reports each suspected discrepancy in the report with both locations and the
  arithmetic; the reviewer decides whether it enters the note.
- **Script-made extracts are not the version of record.** Vault folders made by script hold HTML
  converted to Markdown, in which charts become run-together text and interactive figures are
  marked as missing. Work from the live page, its paper and its companion documents.
- **Dates.** Blog indexes often give only a month. Find the day in a suggested citation, a
  companion post, a forum crosspost or the first archive capture, and say which. When only a range
  is known, give the latest possible date and say so.
- **Proportion.** Drafts on long posts ran past 4,000 words and reviewers seldom cut them. Size a
  note to what the source supports, and put the source's own length in the memo when a note runs
  long.
- **Links within a batch.** Notes written at the same time often concern each other. Link them only
  where the documents connect, and say when a connection is the note's own.

## System cards

System cards are long self-reports by the developer. In addition to the panel:

- Read the latest edition and look for silent revisions: cards are revised without changelogs, and
  comparing file dates and a word-level diff against the original release is the only way to find
  some changes.
- Say who graded each result, and whether the card reports any validation of that grader against
  human judgment; many card evaluations are graded by a Claude model, sometimes the one under
  evaluation.
- Keep statements of intent and policy (scaling-policy levels, welfare commitments, constitution use)
  distinct from measured results. For a claim about the constitution, ask: is it said to be used in
  training, or not stated; what did the grader see; was a score produced, or only clusters; who
  graded?
- External testers' own reports are the most productive check: they have contained material results
  the card omits. Report what the card says, and what the tester published, side by side.
- Page numbers depend on the edition (one card exists as 120- and 123-page files): name the edition.
- A card is often the technical version of a blog post released with the same model; read them
  together.
- To trace a feature or practice (conversation ending, a welfare commitment) after its announcement,
  search every later card and the published system prompts for its name.

## Usage and economic studies

Studies of how people use Claude (the Economic Index, Clio-based reports, education and support
studies, interview and survey studies) classify conversations with a Claude model and map them to
categories. The interpretability role does not apply; the alignment role applies through "what did
later work find". Ask:

- Which model classified what, with what taxonomy or rubric, and how was that validated: on how many
  items, by how many people, coding independently or accepting the model's labels, on a sample
  drawn how? Where a study inherits validation from a tool (Clio), list which components the tool's
  validation covers and which it does not.
- What is the sample frame: product surfaces, dates, exclusions, one conversation or one user per
  record? Does the sample week fall on a holiday or seasonal break in the countries compared?
- Usage share is not adoption, productivity or employment impact; "augmentation" and "automation" are
  the report's own operational categories.
- Are two reports' figures on the same classifier model, pipeline and taxonomy? A change in method
  can look like a change in use. Later reports in the series often revise earlier ones.
- For surveys and interviews: recruitment, response rate, weighting, question wording and order,
  and who coded free text. The methods may sit in a companion study's appendix; read it, and check
  whether the item's own derived variables carry that appendix's validation.
- For human-subjects data releases, check consent and anonymization claims against the released
  records and against any published re-identification work.
- These are a developer's reports on the use of its own product: the skeptic's "interest" family
  applies, with the same scrutiny as anything else.

## Essays, policy posts and filings

For essays, perspectives, policy posts and regulatory filings, the methodologist and interpretability
roles mostly do not apply; skip them with that reason and apply these instead:

- Keep the author's arguments, hopes and proposals attributed as such, with the hope verbs intact
  ("seems likely", "we hope"). For each result an essay cites, give that result's own evidence
  strength.
- Check each borrowed number and cited paper against what the paper actually measures; policy
  filings have misdescribed both (a productivity multiple, what an evaluation suite tests).
- State the author's stake in each recommendation, as a fact, without arguing it.
- Check whether a later framework or document from the same developer turns items proposed "for
  study" into its own positions, and whether a follow-up's description of an earlier commitment
  matches the original text.
- For commitments: what was actually done later, from primary records where they exist (a feed, a
  release, a deprecation list), and later restatements in other documents.

## Tool, code and design posts

- For tool announcements, the version of record includes the repository at the release commit and
  its later releases; defaults and behavior change.
- For security and design posts, compare the claim in the opening ("cryptographically guaranteed")
  with the properties the design provides, in the companion report's own threat-model terms: what is
  in scope, who holds the keys, what must be trusted now.
- For case studies of AI-assisted science or engineering: who verified the result (the author alone,
  domain experts, the agent's own tests), whether the underlying paper has been published or
  independently reproduced, and whether the case was selected from attempts that failed.
- For field experiments reported across several posts: compare the later post's charts over the
  earlier post's window, and list each change with its date before crediting any one of them.

## Normative documents

Some items are not studies: a constitution, a usage policy, a statement of character. For these,
the methodologist and interpretability roles mostly do not apply. Ask instead:

- Is every principle quoted exactly, located, and quoted no more than the point needs?
- Are the document's own hedges and admissions kept ("we are uncertain", "not fully neutral")?
- Does the note describe the document without adopting its framing? Writing "the document applies
  its own criteria" states as fact what is the document's claim about itself.
- Is the edition recorded (date, version string, the copy read)?
- Are process and authority reported (see the skeptic's legitimacy objection)?
- Are statements of intent kept distinct from evidence of behavior, with links to the system cards
  or papers that test behavior against the document?

## Talks, interviews and transcripts

Statements made in a video or interview that accompanies a post are attributed to their speaker and
located by timestamp. Where a speaker and the written post differ in strength, the written text sets
the claim's strength and the note reports the spoken version as the speaker's.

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
stronger than its evidence (a paper that says "we demonstrate" from a single run), the note keeps
the paper's verb in quotation marks or attributes it ("the authors conclude"), and lets the evidence
section show what was measured, including the absence of repeated runs.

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
  Its review is given the owner's research question and is adversarial by design (see the next
  section). The test of the map is whether a critic of written-principle methods, and an advocate of
  them, would each accept it as a fair account.

## Reviewing the evidence map

The evidence map (`written-principles-and-model-behavior`) is the one page written with the owner's
research in view. The owner studies documents that govern a system's behavior rather than inform a
human reader, with Constitutional AI as the case. The map asks, question by question, what the
collection shows about how written principles, prompts and constitutions act on model behavior.

A page written with a question in view drifts toward an answer. The review is built to stop that,
and it is adversarial by design: one model attacks, another answers, and the page changes only
through the answers.

### Two roles, kept apart

- **The adversary** reads the map and writes objections. It does not edit. It is not asked to be
  fair, only to be specific: every objection names a sentence, a cited note, or an absence.
- **The respondent** reads each objection, checks it against the notes and the papers, and decides
  what to do. Only the respondent edits.

Keeping them apart matters. An adversary who also revises softens its objections to spare itself
the work; a respondent who also attacks argues with itself and wins.

### The adversary has two opponents, not one

Attack the map from both sides, in two separate passes:

1. **The skeptic of written principles.** The map overstates what text does. Written principles
   are one input among many (pretraining, preference data, RL environments, system prompts), and
   no paper in the collection isolates the wording of a principle as a cause.
2. **The advocate.** The map understates it. It discounts real evidence (ablations of a
   constitution, wording comparisons, behavior that tracks a principle's change) to look balanced,
   and balance is not the same as accuracy.

A map that only one of them can attack is slanted. A map both attack, on different sentences, for
reasons the respondent can answer from the evidence, is close to fair.

### Where to attack

These are the ways an evidence map built from one collection is most likely to mislead:

- **Single source.** Every paper in the collection is Anthropic's. What does the map's account of the
  evidence assume that outside work would test? Does the map say plainly that its evidence base is
  one organization's publications?
- **Publication selection.** Organizations publish methods that worked. What would the map look like
  if the failures had been written up?
- **Conflation.** "Written principles" covers a constitution used for AI feedback, a system prompt, a
  character description, a specification in a training document. These act through different
  mechanisms. Does any sentence carry a finding from one to another?
- **Cause.** Does the map credit an outcome to the wording of a principle when the paper varied
  something else (the training stage, the data, the number of principles)?
- **Stated versus measured.** Is the document's description of what a principle is for ever used as
  evidence that it does that?
- **Counting.** Does the map weigh evidence by how many notes say something rather than by how
  strong each result is?
- **Time.** Is a result about a 2022 research model used to describe a 2026 production model?
- **The question itself.** Is each of the map's questions answerable from the collection, or does
  its phrasing assume its answer?

### Unreasonable objections are welcome

The adversary may raise objections it believes are unfair: a reader who skims, a critic arguing
in bad faith, a misreading that a sentence invites. Unfair criticism is real, and seeing it in
advance is useful. The respondent sorts every objection into one of four bins:

| Objection | Respondent's action |
|---|---|
| Fair, and the evidence supports it | Change the map. |
| Fair, but outside the map's scope | Say so in the map, in one clause, if a reader would otherwise assume it is covered. |
| Unfair, but a likely misreading | Change the sentence so the misreading is no longer available. Do not argue with the objection. |
| Unfair and unlikely | No change; record it in the memo. |

The third bin is where most of the value is. A sentence that invites a predictable misreading is a
weak sentence even when it is true.

### Rounds

1. The adversary writes objections from both sides, at most about thirty, each tied to a location.
2. The respondent triages and edits, and writes one line per objection: bin, action, evidence.
3. The adversary reads the revised map and the triage, and may press any objection it thinks was
   answered badly, and raise new ones the revision created.
4. The respondent answers the second round. The review stops there, or after a third round if the
   second produced more than a few changes.

The respondent may decline any objection. It may not decline silently.

### What the map must not become

- An argument for the owner's thesis, or against it. The map reports evidence; the owner writes
  the argument.
- Balanced by quantity. Two sides do not get equal space when the evidence is unequal. They get
  space in proportion to the strength of what supports them, and the map says which is stronger
  and why.

### Output

The memo, kept with the others in `docs/reviews/`: both rounds of objections, the triage table, and
the respondent's closing paragraph on what the strongest remaining objection is and why the map
does not fully answer it.

## What a reviewer edits

- Errors, overstatements, scope lost from a sentence, and attribution: always.
- Caveats, conditions and located numbers the source states and the note omitted: yes, where a
  reader needs them to use the result correctly. Not every number the paper reports.
- Links to work that revises or extends the result: yes.
- The collection page and the evidence map: no. List any statement there that your edits now
  contradict, for the collection's reviewer.

## Output

- **Edits** to the note, with the Edit tool, one file at a time.
- **A review memo** in your final report, per note:
  - verdict: ship, ship after fixes made, or needs the owner;
  - the version of record you read, and any difference between versions;
  - your five-line blind summary, and where the note differed from it;
  - the edits made, one line each;
  - the sentence the authors would most object to (before and after);
  - the skeptic's strongest objection in one sentence, and whether the note equips the reader to
    judge it;
  - roles skipped, with the reason;
  - the pre-mortem answer;
  - the numbers and quotes you checked against the source, grouped by section;
  - anything you could not verify, and sources found but not read;
  - statements on the collection page or evidence map that your edits contradict.
- **One ledger line per changed page**: `slug<TAB>research-1<TAB>short note`.

The coordinator keeps each batch's memos, unedited, in `docs/reviews/<date>-<batch>.md` (the first is
the pilot, `2026-11-12-anthropic-constitutional-ai-thread.md`). The ledger records that a page was
reviewed; the memo records how the reviewer reasoned and what was found.

## Restrictions

- Summarize in our own words, with short quotes in quotation marks and their locations; quote
  principles exactly. Never republish a paper, its figures or its tables.
- The `Questions.md` files in the vault are drafts by earlier Claude sessions, not the owner's
  writing, and contain errors. Use them only as raw material, and check every claim in them.
- Vault extracts with very long lines are image-data failures: ignore those lines and use the PDF.
  Download sources to the scratchpad, never into the worktree. Do not edit vault files.
- Search for banned words as whole words ("proves" is banned; "improves" is not).
- Do not put first-person statements in the owner's mouth.
