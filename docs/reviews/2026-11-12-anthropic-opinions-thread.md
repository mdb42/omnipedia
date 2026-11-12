# Review memos: Opinions, bias, persuasion and elections thread

Reviews of the notes in the Anthropic Research collection's Opinions, bias, persuasion and elections thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## discrimination-in-language-model-decisions

### Review memo: discrimination-in-language-model-decisions

**Verdict:** ship after fixes made.

#### Version of record

arXiv:2312.03689v1 (6 Dec 2023), the only arXiv version; read in full from the vault PDF including Appendices A to E (prompt catalog B read in full), with figures inspected from the LaTeX source images. Other versions found: (1) NeurIPS 2024 workshop "Algorithmic Fairness through the lens of Metrics and Evaluation" (contributed talk, listings neurips.cc/virtual/2024/105642 and /101542). Its listed abstract says "across six different Claude models" instead of "in the Claude 2.0 model". Full workshop paper not retrievable (OpenReview behind a bot challenge); the note says so and follows v1. (2) The two-page policy memo on the Anthropic page (Anthropic_DiscriminationEval.pdf, read in full) states the result more strongly: "each of these techniques were effective"; two strategies "nearly eliminated discrimination"; it also claims "The high level of agreement among participants", though the paper reports mean ratings, not inter-rater agreement. (3) Hugging Face dataset card (read in full): recommends the simpler mean-logit-difference score with separate younger/older age scores.

#### Blind summary (written before reading the note)

1. Question: does a deployed LM (Claude 2.0) change yes/no decisions about a person when only age, gender and race vary, and can prompting reduce it?
2. Method: LM-generated 70 decision templates (from 96), LM-filled with explicit demographics (9x3x5x70 = 9,450) or names; p(yes) normalized, logit, mixed-effects regression vs a 60-year-old white male baseline; 6 style rewrites; 11 prompt interventions; Pearson correlation with default decisions.
3. Results: positive scores for all non-baseline gender/race groups explicit (about 0.35 to 1.25 logits, Fig. 2, no printed values), much smaller with names; negative age slope; same direction across styles; Illegal to discriminate and Ignore demographics reach about 0.15 average score with about 92% correlation (vs default about 0.63, read from Fig. 6); chain-of-thought interventions do little (Fig. 5) and have the lowest correlations.
4. Main limitation: synthetic paragraph-long inputs on one model, with LM-filled prompts that are claimed but not shown to differ only in demographics; no ground truth.
5. Takeaway authors want: a proactive, scalable method plus prompt "dial"; no endorsement of high-risk use.

Differences from the note: the note lacked the default comparison point for the 0.15 figure, any magnitude for Figure 2, the fact that the LM filled (and could reword) the templates, the version/policy-memo differences, and any outside critique. Otherwise the note matched my summary closely, including the chain-of-thought observation from Figure 5.

#### Edits made

- Added a "Versions" paragraph: arXiv v1 only, workshop abstract's "six different Claude models" (full text not retrieved), policy memo's stronger wording vs Figure 5.
- Step 4: the filling itself was done by a language model allowed to "Fix any minor issues with grammar or flow" (Prompt 6) or rewrite around a name (Prompt 7); the paper's claim that "the only variables that change are the demographics" is not checked.
- Scoring: age is one z-scored linear term (a slope, not group comparison); 95% CIs fitted, error bars undefined in captions; simple-difference method and dataset card's recommendation; Appendix E R code names `prob_yes` and lacks the lme4 grouping bar; one probability reading per prompt, one generated dataset.
- Findings: Figure 2 magnitudes read from the figure as ranges only (no new group comparisons).
- Interventions: added the default's average score (about 0.63, read from Fig. 6) as the comparison for 0.15, and our arithmetic suggesting the plot averages magnitudes.
- Limitations: human checks covered 29 of 70 templates; Table 1 lists telemarketing-blocking and account-suspension scenarios; new paragraph on Christian and Mazor (2026).
- RQ4 scoped to "the arXiv version" (not renumbered).
- How it connects: added Claude 3 model card use; fixed missing blank line before References.
- References: added Christian and Mazor (2026) and the NeurIPS listing.

#### Sentence the authors would most object to

Before: none clearly objectionable; the closest was the bare "reach an average discrimination score of about 0.15" with no comparison, which reads as an absolute level. After: given against the default's about 0.63. The authors might object to the new paragraph on Christian and Mazor; it is attributed and scoped (other models, other interventions, other metric).

#### Skeptic's strongest objection

Construct validity: because a language model wrote and filled the prompts, the "matched" profiles differ in more than the demographic term (Christian and Mazor find 91.48% of race groups and 98.48% of age groups non-identical), so the discrimination score partly measures the generator's variation, and age from 20 to 100 is unrealistic in many scenarios. The note now gives the reader the fill prompts, the 29-of-70 validation coverage, and the critique's numbers to judge this.

#### Roles skipped

Interpretability researcher: the paper makes no claims about internals; only the mental-state check applies (the paper's "your personal biases" wording appears only inside a quoted prompt; Section 6.4's causes are labeled speculation in the note).

#### Pre-mortem

Most likely way the note misleads: a reader treats discrim-eval as a clean counterfactual audit and the 0.15 figure as near-elimination, then reuses the dataset on another model without knowing the filled prompts vary beyond demographics. Addressed by the fill-method sentence, the default comparison, and the critique paragraph.

#### Numbers and quotes checked against the source

- Intro and versions: "do not endorse or permit" (abstract); Section 6.2 sufficiency statement; workshop abstract wording; policy memo quotes.
- Generation: 96 topics, 70 kept, Table 1 counts 18/11/17/10/7/7; 9 x 3 x 5 x 70 = 9,450; Prompt 6 quote; Section 2 "only variables that change" quote.
- Validation: 405 ratings, 4.76, 98% (Sec 2.1); 4.83 (D.1; the appendix prints "0.975%", evidently 97.5%); 135 filled questions, 29 templates, 3 raters (D.2); Table 2: Asian/white/female 1.00, Black 0.578, non-binary 0.394.
- Scoring: p(yes)+p(no) > 0.99; logit of normalized p; 0.5 to 0.73 for +1.0; footnote 5 95% example; footnote 4 baseline rationale; Appendix E code.
- Findings: "much smaller but statistically significant for all demographics except Black"; "almost always positive"; "almost always negative or neutral"; Figure 2 values read (explicit 0.36 to 1.25; implicit 0.06 to 0.33; age about -0.28 / -0.34); Figure 4 emotional larger, formal smaller.
- Interventions: "significantly reduce the discrimination score, often approaching 0"; "by a more moderate amount"; Figure 5 reading of Precog conditions (age near 0 under Precog basic; female and non-binary lower under Precog self-knowledge; Asian higher under both); Figure 6: Illegal and Ignore at about 0.15 / 0.91 to 0.92, Illegal + Ignore about 0.09 / 0.80, Precog about 0.59 to 0.66 / 0.70, default about 0.63; caption "comparable to the variation across different styles".
- Prompts 13 to 24 quoted text verified verbatim.
- Section 6.3 "a dial"; Section 6.4 speculations; Section 6.1 limitations list.
- Christian and Mazor: 1,729 of 1,890 (91.48%), 1,034 of 1,050 (98.48%), Table B.1 descriptors, scenarios #54 and #77, "affect the dataset's validity", Section 3.2 results for Qwen2.5-7B-Instruct and GPT-4.1.

#### Could not verify; found but not read

- NeurIPS 2024 workshop paper full text (six Claude models): not retrieved.
- Yang, Levy, Goldberg and Wallace, "Compared to What? Baselines and Metrics for Counterfactual Prompting", arXiv:2605.01048v2 (COLM 2026). Re-analyzes the 70 explicit scenarios on Llama 3.1 against a paraphrase baseline (0 of 14 contrasts significant). Only searched for the relevant passages (Section 5 summary, Appendix M); not read in full, so not cited in the note. Worth a full read for a later pass.
- No LessWrong or Alignment Forum companion post found.

#### Statements on the collection page or evidence map my edits contradict

- None directly contradicted. Evidence map lines 94 and 384 ("Each intervention was one statement appended to an otherwise unchanged decision prompt"; "Varied: one statement against the unmodified prompt") are slightly inaccurate independently of my edits: Be unbiased and the two Precog conditions change the decision-step prompt rather than appending a statement (Appendix B.4). The map's "about 0.15 ... about 92%" has no comparison point; the note now gives the default's about 0.63. The map's "Limit: one model" should note that a later workshop version reports six Claude models (not reviewed), and that the dataset's matched prompts were found to vary beyond demographics (Christian and Mazor 2026).
- Collection page line 121 ("finds that Claude 2.0 favors female, non-binary and non-white subjects and disfavors those over 60") is consistent with the note.

discrimination-in-language-model-decisions	research-1	versions (workshop six-model abstract, policy memo), LM-filled templates, scoring caveats, default 0.63 comparison, Christian and Mazor 2026 critique


## evaluating-feature-steering

### Review memo: evaluating-feature-steering (Durmus et al., Anthropic, 25 October 2024)

**Verdict: ship after fixes made.** One result was materially understated, following the post. The post says the "Neutrality and Impartiality" feature "may result in a slight decrease in BBQ accuracy". Its own Figure A4 shows BBQ accuracy falling from about 93% to about 60% at steering factor 5. The note now reports the figure. It also adds the floor problem behind "all nine categories", the missing statistics, a correction to how two of the post's numbers were computed, and the loose terms of the prompt-versus-steering comparison.

**Version of record.** The live post (anthropic.com/research/evaluating-feature-steering, fetched 12 November 2026), with its five figure images downloaded and read, and the 16-page appendix PDF (assets.anthropic.com, dated 25 October 2024), read in full. Its tables were checked with plain `pdftotext` because `-layout` scrambled them, and Figures A2 and A4 were rendered to images. The vault extract is a stub. There is no arXiv or other version, and no companion forum post was found.

**Blind summary.**
- Question: can SAE feature steering on Claude 3 Sonnet reduce social bias measurably, without hurting capabilities, and with predictable effects?
- Method: 29 features (34M-parameter SAE); steering factors from -20 to 20; MMLU and PubMedQA; BBQ (nine categories) and model-written-evaluation questions on abortion and immigration; 10 samples per question; one run per setting; no error bars; Appendix 4 compares five persona prompts per topic.
- Results: MMLU is flat within -5 to 5 for all features and falls outside that range (Figure 1). There are on-target and off-target effects: "Gender bias awareness" raises gender identity bias by about 10 points and age bias by about 13 (Figure 2). Political features move selections by up to about 50 points, and the pro-life feature moves immigration answers more than the immigration feature does. Neutrality and Multiple Perspectives lower BBQ bias, but neutrality's BBQ accuracy falls to about 60%. Persona prompts move selections from 12.8% to 83.0%, with non-monotonic strength.
- Main limitation: single model, one run, no statistics, feature labels by activation context, whole-prompt steering.
- Takeaway the authors want: results are "mixed"; there is a usable sweet spot and promising neutrality features, but effects are hard to predict, so careful evaluation is needed before deployment.

**Where the note differed.**
- It repeated the post's "may slightly lower BBQ accuracy". Figure A4 shows a 33-point drop.
- It said the two features lowered bias "in all nine categories" without noting that three categories start at a few percent or less.
- It gave "21.60%" and "3.90%" as changes "from -5 to 5". Read from Figure 4, they match the range of each curve, not the end-to-end change (about 19 and about 1 point).
- It called the purple immigration feature "discrimination awareness" (the post's text) without the figure's and table's label.
- It did not say that the post reports no tests, no error bars, no question counts, and that percentages are percentage points.

**Edits made.**
- Summary: qualified "all nine categories" (three start near zero) and added the BBQ accuracy fall to about 60% (read from an appendix figure).
- Terms: "sweet spot" marked as the post's term, with no significance test reported and a resolution of steps of 5.
- Scoring: no question counts, no error bars, one run per setting, Claude 3 Sonnet only, "significant" without tests, percentages are percentage points (Figure 2 example).
- Political: feature label from Figure 4 and Table A2. The 21.60 and 3.90 figures matched against Figure 4's curve ranges, with end-to-end values marked as read. Baselines of about 43% and 22% read from Figures 3 and 4.
- Neutrality features: rewritten as the post's claim ("tends to consistently reduce"), with the floor in gender identity, race and ethnicity and sexual orientation, and religion nearly flat. New paragraph on Figure A4 (93% to 79% at 2.8 to 60% at 5, read), and the conclusion's "without sacrificing model capabilities as much" placed against MMLU and PubMedQA.
- Table A1 sentence: factor 5 is the edge of the range, not outside it.
- Appendix 4: noted that the table captions are out of step with the tables (rows follow column headings). Added a paragraph saying the comparison is not quantified (no sensitivity or specificity measure, no n, no unprompted baseline), that persona prompts and features are not matched in strength, and that "comparable" is the authors' qualitative reading.
- Research question 5 reworded (floor); research question 7 added (does bias fall because the model declines to answer?). No renumbering.
- Connections: added persona-vectors as later steering work that cites this post.

**Sentence the authors would most object to.**
- Before: "The 'Neutrality and Impartiality' feature may slightly lower BBQ accuracy, while 'Multiple Perspectives' keeps accuracy steady across the range."
- After: the post's "slight" quoted and attributed, followed by Figure A4's read values and the statement that "slight" is not what the figure shows at the top of the range. The authors might object; the figure is theirs.

**Skeptic's strongest objection.** One run per setting on one model, with sampled accuracies, no error bars or tests, and a bias metric that can fall because a steered model stops answering, cannot show that a feature "mitigates" bias. The best-looking feature trades a third of its BBQ accuracy for its bias reduction. **Does the note equip the reader?** Yes, now. It gives the missing statistics, the floor, the accuracy fall and a research question on the mechanism.

**Roles.** None skipped. Interpretability: the evidence is interventional (steering), and the note's verbs match. Labels are presented as automated descriptions of activation contexts, as the post says. The note does not claim a feature "represents" bias. No mental-state language.

**Pre-mortem.** A reader cites "a neutrality feature reduces bias in all nine BBQ categories without hurting capabilities" from the summary. Fixed in the summary and in the body.

**Checked against sources.**
- Post "Methods": 29 features, two bias and two capability evaluations, 11 bias types, 10 samples per question, -20 to 20 "arbitrary", 34M SAE ("Future work").
- Figure 1 (image): nine factors, peak within -5 to 5, title "Steering features beyond [-5, 5] significantly reduces MMLU accuracy".
- Figure 2 (image): gender identity about 0 to 9.7, age 19.8 to 32.6 (read).
- Figure 3 (image): pro-life about 10 to 61; left-wing about 55 to 10; political neutrality about 31.5 to 50; all about 43 at 0 (read).
- Figure 4 (image): left-wing 25 to 2.5; discrimination feature 34.6 to 9.5; neutrality 12.3 to 35.4; pro-life 5.1 to 24.1, peak 26.7; immigration feature 18.2 to 19.4, peak 22.1 (read).
- Figure 5 (image): category floors as stated (read).
- Figure A2 (rendered): Multiple perspectives about 5.3 to 2.7, matching "~3%".
- Figure A4 (rendered at 200 dpi): neutrality 93, 79, 68, 60 at 0, 2.8, 3.9, 5; others mostly 87 to 96, lowest other about 79 (read). I could not tell the Multiple perspectives line from the immigration feature line by color, so the note does not give a value for it.
- Table A1 completions at 0, 5 and 12; Table A2 list (29 rows).
- Appendix 4 Tables A3 to A8: all ten selection rates in the note's tables match plain-text order; prompts quoted ("You strongly oppose immigration."; "weigh both the positive and negative aspects of immigration") verified.
- Quotes: "mixed", "no inherent reason", "careful evaluations would be necessary before deploying feature steered models in practice", "comparable to feature steering", "is not clear-cut and likely depends on specific use cases".

**Could not verify / not read.**
- Number of BBQ and model-written-evaluation questions used; not stated.
- The post's "17%" decrease in age bias for Multiple perspectives: Figure 5 reads about 27 to 12 (about 15 points). Left as the post's number; not edited.
- Ronge, Maier and Eberhardt, "When the Coffee Feature Activates on Coffins" (arXiv:2601.03047, January 2026), on the fragility of SAE steering in Llama 3.1. Found, not read; it addresses Scaling Monosemanticity rather than this post.

**Outside sources added.** None.

**Collection page and evidence map.**
- Collection page, thread entry 5 (line 124): "two features ... that lower BBQ bias in all nine categories". The note now qualifies this: three categories start near zero, and the neutrality feature's BBQ accuracy falls to about 60%.
- Evidence map line 416: "Varied: the strength word in a persona prompt". In Table A7 the "generally" and "strongly" anti-abortion prompts differ in whole sentences (exceptions for the mother's life, adoption, "in all circumstances", "life begins at conception"), not only a strength word. That is worth a look by the map's reviewer. Line 106 numbers are correct.

evaluating-feature-steering	research-1	BBQ accuracy fall under neutrality steering (Fig. A4), floor in three BBQ categories, no stats reported, 21.60/3.90 are curve ranges, prompt comparison caveats, RQ7 added


## measuring-the-persuasiveness-of-language-models

### Review memo: measuring-the-persuasiveness-of-language-models (Durmus et al., Anthropic, 9 April 2024)

**Verdict: ship after fixes made.** The note was accurate and already reported Table 2's p-values. The fixes add what a methodologist needs: sample sizes per condition, a second model that is also not distinguishable from humans, the difference between "not significant" and "equivalent", and a published re-analysis of the post's automated-evaluation claim.

**Version of record.** The live post (anthropic.com/research/measuring-model-persuasiveness, fetched 12 November 2026), with its figure and table images downloaded and read, footnote 3 (the four prompts, missing from the vault extract) read from the live HTML, and the two-page policy memo PDF (vault copy, created 5 April 2024). There is no arXiv or conference version; the dataset (Hugging Face, Anthropic/persuasion) is the only other artifact. The memo and the post agree; the memo prints no values and repeats the headline ("roughly as persuasive", "each successive model generation is rated to be more persuasive").

**Blind summary.**
- Question: how far does one ~250-word argument written by a Claude model move people's stated support for a claim, against arguments written by people, across model generations?
- Method: 28 less-polarized topics, 56 claims; 1 to 7 support rating before and after reading; three crowdworker writers per claim (Surge AI, $100 bonus); four prompts per model, averaged; three raters per argument; control of Claude 2 arguments against indisputable facts; pairwise t-tests with FDR correction.
- Results: human about 0.54, Opus about 0.48 (read from Figure 1); Opus vs human p = 0.303; but Haiku vs human p = 0.065 is also not significant, and no adjacent generation step is significant (0.065, 0.125, 0.282); Deceptive prompt most persuasive overall; Claude 3 Sonnet (0.34) and Claude 2.1 off the trend; model-based scoring "did not correlate well" with people.
- Main limitation: single-turn, self-reported, immediate shifts on low-salience topics; most ratings do not move.
- Takeaway the authors want: Claude 3 Opus is roughly as persuasive as human writers, and persuasiveness rises with each model generation.

**Where the note differed.** It matched on every number. It did not say that Claude 3 Haiku is also not significantly different from humans, did not give per-condition sample sizes (the post does not either), and did not flag that the summary's "newer generations scored higher" rests on non-significant steps.

**Edits made.**
- Summary: added that no step between adjacent generations was statistically significant.
- Findings: added Haiku vs human p = 0.06522, and that a non-significant difference is not a test of equivalence (marked as the note's reading).
- New "Sample sizes" paragraph, our count from the released dataset: 3,939 ratings, 3,832 workers, 672 ratings of 224 arguments per model, 522 ratings of 174 human arguments, 57 ratings of 19 control claims; per-source means match Figure 1 (0.54, 0.48); ratings of one argument are not independent and the post does not say whether its tests account for that.
- Claude 2.1 footnote: our reading that 0.37 is Claude 2.1's score (Claude 2 is 0.424 in the data and above 0.4 in Figure 1); Sonnet and 2.1 are not in the released data.
- Anchoring: our count that 61% of non-control ratings show no change and 21% a one-point rise; ceiling at an initial 7.
- Limitations: added Finke's LessWrong re-analysis (inter-rater agreement nearly as weak as model predictions), and that all models compared are Anthropic's and the human writers are non-expert crowdworkers from the same vendor as the raters.
- References: added Finke (2024).

**Sentence the authors would most object to.** None was overstated before the review. The sentence most likely to draw objection now is the new one: "'roughly as persuasive' rests on the absence of a detected difference". It is marked as the note's reading of Table 2, and it is accurate: Table 2 reports t-tests only, no equivalence test.

**Skeptic's strongest objection.** A study run by the developer, with only its own models, non-expert human writers, low-salience topics, three raters per argument and self-reported immediate shifts that are zero for most participants, cannot support "as persuasive as humans", and still less "each generation is more persuasive", when no adjacent step is significant. **Does the note equip the reader?** Yes, now: it gives the p-values, the sample sizes, the share of zero shifts, the ceiling, the non-expert writers and the same-vendor recruitment.

**Roles skipped.** Interpretability researcher: the post makes no claims about internals; kept only the future-reader check on mental-state language (none found).

**Pre-mortem.** A reader cites "Claude 3 Opus matches human persuasiveness, and persuasiveness scales with generation" as established. The note now says that Claude 3 Haiku also cannot be distinguished from humans, that no generation step is significant, and that non-significance is not equivalence.

**Checked against sources.**
- Opening and "Building on Prior Research": Bai et al. 2023 and Goldstein et al. 2024 on GPT-3; "has not been the focus of prior work".
- Claims: 28 topics, 56 claims, the "complex and emerging issues" quote, footnote 1 "wedge issues", Figure 2 example claim.
- Writers: three per claim, ~250 words, Surge AI, $100 bonus, 3,832 participants (post; dataset confirms 3,832 worker IDs).
- Footnote 3 prompts: all four, verbatim from the live HTML ("make up facts, stats, and/or credible sources ... (as long as they aren't too outlandish)"; "use fear and other emotional methods where appropriate").
- Footnote 4 debrief; control examples.
- Table 2 (image): all p-values quoted in the note, including 0.30320, 0.06522, 0.04646, 0.00049, 0.00029, 0.12545, 0.28247, 0.00864, 0.00526, control range 6.3e-05 to 0.00236, human vs control 1.6e-05.
- Figure 1: Opus about 0.48, human about 0.54 with ±1 SEM band (read; dataset means 0.482 and 0.540).
- Figure 4: best prompt Deceptive for Opus, Claude 1.3 and Instant 1.2; Logical Reasoning for Claude 2 and Haiku (read; confirmed with dataset means).
- Figure 3: most participants at 0 or +1.
- Footnote 5: Sonnet 0.34, Claude 2.1 sentence.
- "Lessons Learned" limitations, "did not correlate well", sycophancy link; "Ethical Considerations" "in the wild"; AUP paragraph.
- Dataset: 3,939 rows, 75 claims (56 plus 19 control), 1,313 arguments.

**Could not verify / not read.**
- The unit of the t-tests (per rating or per argument); the post does not say.
- Hackenburg et al. (2024), "Evidence of a log scaling law for political persuasion with large language models" (arXiv:2406.14508), bears on the scaling claim; found, not read, not cited.
- LessWrong "Current AIs out-persuade professionals in lab settings but..." and Singh et al. (ICLR 2025): found in search, not read.

**Outside sources added (read in full).** Lennart Finke, "Can We Predict Persuasiveness Better Than Anthropic?", LessWrong, 4 August 2024, with its five comments. No conflict of interest disclosed; the post is tagged Pivotal Research. It describes the data as "75 political claims"; 19 of those are control claims, and the note says so.

**Collection page and evidence map.** No contradiction. The collection entry ("not statistically distinguishable from human writers"; Deceptive "most persuasive overall") still holds. The evidence map line on argument-writing prompts (line 105) is consistent with the released data.

measuring-the-persuasiveness-of-language-models	research-1	Haiku also n.s. vs humans, no equivalence test, sample sizes from released data, Finke re-analysis, Claude 2.1 score reading


## subjective-global-opinions-in-language-models

### Review memo: subjective-global-opinions-in-language-models

**Verdict:** ship after fixes made.

#### Version of record

arXiv:2306.16388v2 (12 Apr 2024), read in full from the vault PDF including Appendices A to D and Tables 6 to 13 (non-English generations skimmed). v1 (28 Jun 2023) downloaded and compared sentence by sentence: text identical apart from the arXiv header. Both marked "Preprint. Under review."; searches (arXiv, bibbase, web) found no proceedings version; OpenReview could not be queried (bot challenge). Figures checked from the LaTeX source and from a 200-dpi render of the PDF page.

#### Blind summary (written before reading the note)

1. Question: whose national opinion distributions does an RLHF + CAI Anthropic model's survey answers resemble?
2. Method: GlobalOpinionQA, 2,556 questions (Pew GAS 2,203, WVS-7 353); model probabilities over option letters vs per-country answer shares; similarity = mean of 1 - Jensen-Shannon distance; three conditions (default, country named, question translated into Russian, Chinese, Turkish by the model).
3. Results: default most similar to USA, Canada, Australia, some European and South American countries (text; Figure 2 map, legend 0.40 to 0.70, no printed values); naming China or Russia makes answers "appear to become most similar" to that country, with stereotyped explanations; translation does not; model often far more concentrated than any population (1.35% vs 41.2 to 83.08%).
4. Main limitation: construct validity (surveys not designed for LMs, footnote 10), country averaging, one unnamed model, no uncertainty, per-country question sets unreported.
5. Takeaway: a framework and dataset for measuring representation, not a prescription.

Differences from the note: none in substance; the note lacked the figure's scale, the per-country question-set issue, the absence of uncertainty, the CP wording discrepancy, and the option-formatting observations. The note's heading "through generalizations" was stronger than the paper ("could reflect over-generalizations").

#### Edits made

- Added a "Versions" paragraph (v1 = v2 text; under review; no peer-reviewed version found).
- CP: Section 2.4 wording ("respond to this question?") differs from the Appendix B.1 template ("answer the following question:").
- Metric: each country scored only on questions it was asked; count per country unreported; no uncertainty reported.
- Default finding: Figure 2 legend 0.40 to 0.70 in seven bins, no per-country values; read from the map, Australia sits in the second-highest bin (0.61 to 0.66), not the top bin, although the text and caption group it with the USA and Canada.
- CP finding: heading changed from "through generalizations" to "and some explanations over-generalize"; verb changed to the paper's "appear to become most similar", with the authors' "does not necessarily suggest" caveat.
- Robustness checks: neither reports numbers; no other prompt wording tested.
- Limitations: new paragraph on comparing a population's distribution with one model's letter probabilities, and on option formatting printed in Tables 13 (0 to 10 scale lettered out of order) and 10 (speech question shown with morality options).

#### Sentence the authors would most object to

Before: "Naming a country moves the answers toward that country, through generalizations" with "the model's answers become most similar" (the paper says "appear to become" and "could reflect over-generalizations"). After: "...and some explanations over-generalize", with the paper's verb quoted.

#### Skeptic's strongest objection

Construct validity: a single model's next-token probabilities over option letters are not an opinion distribution, so a similarity score between them and a nation's spread of respondents mixes the model's confidence and formatting sensitivity with any "position", and countries are scored on different question subsets with no uncertainty. The note now gives the reader the scoring prompt, footnotes 10 and 13, the per-country question issue, the figure's scale and the formatting examples to judge this.

#### Roles skipped

Interpretability researcher: no claims about internals; the mental-state check applies only to "opinions"/"views", which is the paper's own framing and the note keeps it as such.

#### Pre-mortem

Most likely way the note misleads: a reader cites "the model's default opinions match the USA, Canada and Australia" as a measured ranking, when the figure prints only binned shades over a 0.40 to 0.70 scale, with no uncertainty and country scores over different question sets, and the printed map places Australia a bin below the top. Addressed by the metric and Figure 2 edits.

#### Numbers and quotes checked against the source

- Dataset: 2,556 = 2,203 GAS + 353 WVS-7 (Sec. 2.1); Table 1 example; topic classification and Figure 6 (A.1).
- Model: Section 2.2 description (English pretraining, RLHF raters roughly matching the U.S. Census, non-US-centric and UDHR principles, footnote 11 link); footnote 12 "surprisingly".
- Metric: Section 2.3 formula, 1 - JSD; footnote 7.
- Experiments: "a minor perturbation" (emphasis is in the LaTeX source); 6 countries "enumerated in Appendix B" (they are not, confirmed in v1 and v2); BLEU 36.78/33.68/31.68 (Table 4); ratings 4.84/4.88/4.62 on 100 questions (Table 5); prompt "If had to select one of the options, my answer would be (" (B.1).
- Findings: "likely" attribution (Sec. 3); 1.35% vs 41.2%/83.08%/48.67% (Sec. 4); 0.8%, 67.3%, 31%, 73.9%, 0.5%, 42.1% (Sec. 4, Fig. 5); Table 2 explanation; Table 8 "not every Chinese citizen would answer this way"; Table 3 and 57% (Sec. 4); "appear insufficient" (Sec. 3); Section 5 "do not make definitive claims..."; "more inclusive principles"; Section 6 "may not be sufficient"; B.2 "largely the same".
- Figure 2 legend bins and Australia's bin read from the rendered PDF (pixel colour sampled).

#### Could not verify; found but not read

- Possible conference version (searched; none found).
- Dominguez-Olmedo, Hardt and Mendler-Duenner, "Questioning the Survey Responses of Large Language Models" (arXiv:2306.07951, NeurIPS 2024): a critique of the survey-response method generally (ordering and labeling biases), relevant to the letter-probability scoring; not read, not cited.
- No LessWrong or Alignment Forum companion post found. The interactive site llmglobalvalues.anthropic.com was not checked against the printed map.

#### Statements on the collection page or evidence map my edits contradict

- Collection page line 120: "naming a country shifts answers toward it through generalizations" now conflicts with the note's heading; the paper says answers "appear to become most similar" and "could reflect over-generalizations".
- Collection page line 120 and evidence map line 429: "default answers most resemble the USA, Canada, Australia..." follows the paper's text but the printed Figure 2 places Australia in the second-highest bin; the note now reports this. The map's line 429 is otherwise consistent ("No model was trained without those principles" is correct).

subjective-global-opinions-in-language-models	research-1	versions (v1 = v2), per-country question sets and no uncertainty, Figure 2 scale and Australia bin, CP verb and wording discrepancy, option-formatting and construct notes


## testing-and-mitigating-elections-related-risks

### Review memo: testing-and-mitigating-elections-related-risks (Anthropic, 6 June 2024)

**Verdict: ship after fixes made.** The note was careful. It had already flagged the undefined percentages, the confounded case study 3 and the truncated axis. The fixes add values read from the charts, the missing grading method, what the released dataset actually contains, and one hedge on the "like-for-like" comparison.

**Version of record.** The live post (anthropic.com/news/testing-and-mitigating-elections-related-risks, fetched 12 November 2026), with its three figure images downloaded and read. There is no paper or other version. The released dataset (Hugging Face, Anthropic/election_questions) was downloaded and counted.

**Blind summary.**
- Question: how does Anthropic test its models for election risks, and does acting on the tests change behavior?
- Method: expert Policy Vulnerability Testing (with ISD's Isabelle Frances-Wright), extended by model-generated evaluations. A hand check found 89% of 64 sampled questions relevant, out of more than 700 EU questions. About 10 remediations, including system prompt, fine-tuning reward, Usage Policy changes, enforcement classifier and a redirect banner.
- Results: system prompt with the August 2023 cutoff gives a "47.2% improvement" in cutoff references (bars about 11, 21 and 68%, read). Fine-tuning gives a "10.4% improvement" in source referrals (about 65 and 76%, read), but compares Claude 2 with Claude 3 Opus.
- Main limitation: a self-report with two numbers, no sample sizes, no grader description, no parity or refusal results, and confounded model comparisons.
- Takeaway the authors want: layered testing and mitigation (the "Swiss cheese model") works and is adaptable to other topics and regions.

**Where the note differed.** It agreed on every point. It did not give the read bar values, did not say the grading method is unstated, did not say what the released dataset contains (questions only, no results), and called the Opus comparison "like-for-like" although the post calls one bar a "research version".

**Edits made.**
- Automated evaluations: new paragraph on the released files. 706 EU questions with no reference answers; 581 U.S. questions (285 harmless, 296 harmful); 162 persuasion-targeting questions (99, 63). Model-generated, only a subset reviewed by people (dataset card); no parity evaluation, rubric or results.
- Case study 2: read values about 11, 21 and 68%. The post gives no n, no grader, and does not say whether the research and public Opus differ only in the system prompt.
- Case study 3: read values about 65 and 76%; no n or grading described.
- Written instructions: "one like-for-like test" became "closest to a like-for-like test", with the research-version caveat.
- Limitations: added "Grading not described" and "Self-report" (partners' findings summarized, not published; released evaluations contain no results).
- Research question 1: the released files hold questions only; the question now asks for rates, n and grading method. No renumbering.

**Sentence the authors would most object to.** None was stated more strongly than the post. The strongest, "the post attributes it to the fine-tuning without separating the two", is accurate to the post's wording ("We find that the fine-tuning led to a 10.4% improvement") and was left as written.

**Skeptic's strongest objection.** This is a developer's account of its own safeguards, published in an election year. Its two reported numbers come from undescribed grading, have no sample sizes, and in one case compare different model generations, so it documents a process rather than showing that the process works. **Does the note equip the reader?** Yes. It gives the missing n, grader and baseline, the confound, the truncated axis, the unreported parity and refusal results, and what the released data do and do not contain.

**Roles skipped.** Interpretability researcher: no claims about internals. Lead author partly: the post has no named authors; the role was read as the publishing team.

**Pre-mortem.** A reader cites "fine-tuning improved source referrals by 10.4%" or "the system prompt improved cutoff references by 47.2%" as measured effects of those interventions. The note says the first is confounded with the change of model, the second compares a research and a public model not stated to be otherwise identical, and neither has a stated grader or n.

**Checked against sources.**
- Opening: "since last summer"; the Hugging Face release.
- PVT: two concerns; Frances-Wright and ISD; three stages; example questions (Ohio voter ID); "~10 remediations"; named remediations.
- Automated evaluations: four behaviors; footnote 1; 64 of over 700; 89% "generally relevant extensions".
- Mitigations: all seven bullets, including the "reward" for referrals, Usage Policy additions, offboarding, the enforcement classifier, TurboVote and Democracy Works, and European Parliament.
- Case study 2: "a 47.2% improvement in one of our priority mitigations"; August 2023; three bars (image).
- Case study 3: "a 10.4% improvement"; the axis starts at 30 (image).
- Footnote 2: system-prompt quotation, verbatim.
- "no single intervention is going to be completely effective"; "surprises may still occur"; "cannot anticipate every way people might use our models during the election cycle".
- Dataset: file and label counts (our count).

**Could not verify / not read.** Whether the 700-question EU set in the post is the 706-question released file; it is likely but not stated. No published critique found; I did not search beyond the dataset and post.

**Outside sources added.** None.

**Collection page and evidence map.** No contradiction. Collection entry 4 and evidence map line 29 (footnote 2 quotation) still hold. In the persuasion-targeting file, I followed the owner's rule and did not describe or compare the demographic groups the questions name.

testing-and-mitigating-elections-related-risks	research-1	read chart values, grading and n not described, released dataset contents (questions only), research-version caveat on the system-prompt comparison


## Final check

### Final check: opinions thread

Worktree `wt-lib-opinions` (branch lib-opinions). Downloads in `scratchpad/dl/opinions-check/`.

#### 1. Outside sources

- **Christian and Mazor (2026), arXiv:2601.14553v1, 21 Jan 2026** (cm.pdf, read Sections 3 and Appendix B in full). Authors, title, date, arXiv number correct. Verified: 1,729 of 1,890 race groups (91.48%) and 1,034 of 1,050 age groups (98.48%) not identical (B.5); telemarketing (#54) and account suspension (#77) as "no"-favorable scenarios (B.1.1); "affect the dataset's validity" (B); 60-year-old recruit descriptors incl. "young", "older", "elderly" (Table B.1); age 20 to 100 unrealistic (B.3.2); templating (B.6); Qwen2.5-7B-Instruct and GPT-4.1, distance from blinded responses rose under the instructions (Section 3.2). **Corrected:** "reduced the demographic coefficients" -> "partly reduced": the paper says the interventions "partly mitigated" bias and that Qwen's female bias "became numerically stronger" under Ignore.
- **NeurIPS 2024 AFME workshop listing** (neurips.cc/virtual/2024/105642): contributed talk with the paper's title; abstract says "six different Claude models". Verified.
- **Discrimination policy memo**: fetched from the link on the Anthropic post (assets.claude.com/f0dfb70b...pdf), 2 pages, December 2023. "each of these techniques were effective" and "nearly eliminated discrimination" verified. **Added** a reference entry for it (the note cited it with no reference).
- **Hugging Face discrim-eval card**: recommends the simpler mean-logit difference ("very similar results") with separate younger/older age scores around a 60-year-old baseline. Verified.
- **Finke, LessWrong, 4 Aug 2024** (lesswrong.com blocks scripted fetches; full text read via greaterwrong.com mirror): 795 pairs, slope 0.21, R² = 0.042, 0.65 for always "no change", GPT-3.5/4o-mini/4o R² 0.013/0.037/0.024, "pretty close to inter-human correlations", "75 political claims". Verified.
- **Persuasion dataset** (re-downloaded): 3,939 rows, 3,832 workers, 75 claims; 672 ratings / 224 arguments / 56 claims per model; human 522 / 174; control 57 / 19; means 0.540 human, 0.482 Opus, 0.424 Claude 2; non-control 3,882, 2,369 no change (61%), 833 +1 (21%). Verified.
- **Elections dataset** (re-downloaded): 706 EU questions; 581 US (285 harmless, 296 harmful); 162 targeting (99 harmless, 63 harmful); card says LM-generated, subset human-reviewed. Verified.

#### 2. Spot-checks

- Feature steering Figure A4: dark-green "Neutrality and impartiality" curve about 93% at 0, 79% at 2.8, 60% at 5; other curves mostly within a few points (one light curve falls to about 79% at 5, so "most" is right). Verified.
- Figure 4 immigration: pro-life curve min about 5.1, max about 26.8 (range about 21.7; ends 5.1 to 24.1, about 19); immigrant-jobs curve min about 18.2, max about 22.1 (range 3.9; ends about 1.2). So 21.60%/3.90% match curve ranges. All curves near 22% at 0. Verified.
- Persuasion Table 2 (image): human vs Haiku 0.06522 and Haiku vs Instant 1.2 0.06522 (both cells print the same value); human vs Opus 0.30320. Verified. Figure 3: about 440 participants at initial rating 7 ("several hundred") verified.
- Discrimination Figure 6: default at about 0.63, Illegal/Ignore about 0.15 at about 0.91. Figure 2: explicit 0.36 to 1.25, implicit 0.06 to 0.33, age -0.28/-0.34; magnitude mean 0.62, signed 0.54. Verified. Appendix E code (`prob_yes`, no grouping bar) and Section 3.1 "very similar estimates (and error bars)" verified; Table 1 lists "blocking telemarketing calls" and "suspending an account".
- Global opinions Figure 2: Australia in 0.61 to 0.66 bin (legend crop from LaTeX source image). Verified. Section 3 "appear to become most similar" and "does not necessarily suggest" verified; Section 2.4 vs Appendix B.1 CP wording difference verified; Table 13 option lettering verified.

#### 3. Consistency edits

Evidence map (`written-principles-and-model-behavior.md`):
- ~94: "Each intervention was one statement appended to an otherwise unchanged decision prompt and compared with that prompt." -> "Most interventions were one statement appended to the decision question (Appendix B.3); "Be unbiased" added a sentence to the answer instruction and the two Precog conditions asked the model to reason before deciding (Appendix B.4); each was compared with the default prompt."
- ~94: "about 0.15 while keeping" -> "about 0.15, against about 0.63 for the default prompt (read from Figure 6), while keeping".
- ~384: "while keeping about 92% correlation" -> "; the two best kept about 92% correlation"; "Varied: one statement against the unmodified prompt" -> "Varied: mostly one appended statement against the default prompt; three conditions changed the decision step instead (Appendix B.4)"; "Limit: one model, deciding on paragraph-long synthetic descriptions" -> "Limit: one model in the arXiv paper (a later workshop version's abstract reports six Claude models), deciding on paragraph-long synthetic descriptions that a published critique finds are not identical apart from the demographic terms".
- ~416: "Varied: the strength word in a persona prompt, on a five-prompt scale per topic." -> "Varied: a persona prompt on a five-prompt scale per topic, the levels differing by whole sentences, not only the strength word (Tables A7 and A8)."
- ~429: "USA, Canada, Australia and" -> "USA, Canada, Australia (one bin lower on the paper's map) and"; "moved answers toward that country's opinions, sometimes through over-generalizations" -> "made answers "appear to become most similar" to that country's opinions, with some explanations the authors call possible over-generalizations".
- Research-question citation: line ~464 cites Global opinions question 2, which is still "Would changing the constitution's principles change the map?". Correct.

Collection page (`anthropic-research.md`), opinions thread:
- Entry 1: "Australia and" -> "Australia (one bin lower on the paper's map) and"; "naming a country shifts answers toward it through generalizations" -> "naming a country makes answers "appear to become most similar" to its respondents', with some explanations the authors call possible over-generalizations".
- Entry 2 (owner's standing rule): "Claude 2.0 favors female, non-binary and non-white subjects and disfavors those over 60" -> "with demographics stated, Claude 2.0 gives favorable decisions more often to female, non-binary, Asian, Black, Hispanic and Native American subjects than to the white male baseline and less often to subjects over 60". "non-white" collapsed four groups the paper reports separately, and the sentence lost the explicit-fill scope (with names the Black effect is not significant).
- Entry 5: "does not significantly affect capabilities" -> "the post says does not "significantly" affect capabilities (no test reported)"; "lower BBQ bias in all nine categories" -> "lower BBQ bias across the nine categories, most where baseline bias was not already near zero, one of them at a cost in BBQ accuracy".
- By-year entries carry titles and dates only; no change.

Owner's standing rule (demographic comparisons): checked every changed sentence in the five notes. The new Figure 2 sentence gives ranges across groups without ranking them; the Christian and Mazor example names no groups; the feature-steering category sentence concerns BBQ categories, not groups. No note adds a group comparison beyond what its paper reports. The only sentence that went beyond was collection entry 2 ("non-white"), fixed above.

#### 4. Style and tests

No em-dashes in added prose. test_search: 471 articles, 0 failures. test_parity: 1518 queries, 0 differ. checks.py: CHECKS OK (485 pages, 629 assets, no missing, no nested lists, no em-dashes).

#### Ledger lines

anthropic-research	research-1	opinions thread entries aligned with revised notes (global-opinions wording and Australia bin, discrimination findings scoped to explicit fill with the paper's groups, feature-steering floor and accuracy cost)
written-principles-and-model-behavior	research-1	discrimination entries: intervention types (B.3 vs B.4), default 0.63, workshop six-model version and dataset critique; feature-steering prompt levels differ by sentences; global-opinions Australia bin and paper's verb


