# Review memos: Reasoning, faithfulness and reading what a model is thinking thread

Reviews of the notes in the Anthropic Research collection's Reasoning, faithfulness and reading what a model is thinking thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## claudes-extended-thinking

### Review memo: claudes-extended-thinking

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post "Claude's extended thinking" (24 February 2025), fetched live on 12 November 2026 and compared word by word with the vault extract (fetched 9 May 2026). The only differences are punctuation and footnote numbering. There is no technical version. The post points to the Claude 3.7 Sonnet System Card for its faithfulness results (footnote 2); I downloaded the card and checked those numbers (Section 5.1.3). The GPQA chart was downloaded and read, because the extract drops it.

**Blind summary (written before opening the note).**
1. Purpose: announce extended thinking in Claude 3.7 Sonnet, explain why the raw reasoning is shown, and set out what that costs.
2. Method: none formal. It is a product and research post with charts (OSWorld, Pokémon, AIME tokens, GPQA parallel compute) and a summary of the safety evaluation.
3. Results: GPQA 84.8% (physics 96.5%) with the compute of 256 samples, a learned scoring model and a 64k budget, which is not in the deployed model. AIME accuracy rises logarithmically with thinking tokens. Prompt-injection prevention is 88% vs 74%, with a 0.5% false-positive rate. ASL-2 is judged appropriate, and CBRN uplift trials all contained critical failures.
4. Limitation: faithfulness is unknown. Models "very often make decisions based on factors that they don't explicitly discuss", so monitoring cannot support strong safety arguments. Visibility is a "research preview".
5. Takeaway: visible thinking brings trust, alignment and interest benefits and real costs, and it is provisional.

**Where the note differed.** The note matched closely, and its quotes and numbers were right. It differed in four places: (a) it presented the GPQA 84.8% without saying it is the top of a sweep or that the physics figure is the best subject; (b) "How it connects" said the 2023 faithfulness papers "set out the tests behind the post's caution", but the post cites only the system card; (c) it reported the researchers' "eerily similar" impression as a finding; (d) it did not report what happened next (thinking summaries in Claude 4, faithfulness tests becoming uninformative).

**Edits made.**
- Framing paragraph: the link to the 2023 papers is marked as the note's connection, not the post's.
- Interest bullet: quotes "eerily similar" and labels it the researchers' impression, with no measurement.
- Faithfulness bullet: adds that footnote 2 points to the system card and gives the card's 0.30 (MMLU) and 0.19 (GPQA) average scores (verified, card Section 5.1.3). Flags "the model's mind" as the post's phrase.
- Parallel compute: 84.8% and 96.5% are the sweep endpoint at 256 samples. Values read from the chart (no printed values): about 0.78 at one sample, majority vote near 0.82, and at 256 samples about 0.79 for biology and 0.75 for chemistry. The biology scoring-model curve is non-monotonic and peaks at 128.
- Limitations: the "discouraging" paraphrase is replaced by the post's "very often". The OSWorld and Pokémon curves are noted as single curves with unstated runs. The 25% now carries its scope. Later work added: Claude 4 summarizing long thinking (Opus 4 card note), and clue-based tests becoming less informative (Opus 4 and Sonnet 4.5 card notes).
- How it connects: corrected attribution; links the 3.7 system card.
- References: the 3.7 system card is added as a reference (cited in footnote 2), replacing "not read".

**Sentence the authors would most object to.** Before: "[the 2023 papers] set out the tests behind the post's caution". The post grounds its caution in the system card's results, not those papers. After: "are earlier tests of the same question; the post itself cites the Claude 3.7 Sonnet System Card for its faithfulness results".

**Skeptic's strongest objection.** Interest and verification: this is a launch announcement whose capability headlines (GPQA 84.8%, Pokémon badges) are best-case or single-run results graded by the publisher, set beside a safety summary the reader cannot check. The note now equips the reader: it says the post gives no methods, sample sizes or uncertainty, that 84.8% is the endpoint of a sweep using a method not deployed, and that the faithfulness claim rests on the system card's clue test.

**Roles skipped.**
- Interpretability researcher: no claims about internals. Only the mental-state check applies; "the model's mind" and "inwardly thinks" are the post's words, now flagged.
- Empirical methodologist: applied only in part. The post reports results without methods; the role reduces to checking conditions and selection on the few numbers given (done above).
- Normative-document questions: not applicable. There are no principles; the training choices are covered in section 4 of the note.

**Pre-mortem.** The most likely way a reader is misled is by citing "Claude 3.7 Sonnet scored 84.8% on GPQA" as the model's capability. That is a best-of-sweep result using 256-sample parallel compute that the deployed model did not have. The note now says so. A second risk is reading the post's faithfulness sentence as a finding of this post rather than of the system card; that is now located.

**Numbers and quotes checked against the source.**
- "The visible thought process": three benefits; "didn't perform our standard character training"; "truly represents what's going on in the model's mind"; "very often make decisions based on factors that they don't explicitly discuss"; jailbreak and hiding concerns; "research preview"; footnotes 1 to 3.
- "Claude as an agent" and "Claude plays Pokémon": OSWorld trend; three Gym Leader badges; Claude 3.0 Sonnet did not leave the house.
- "Serial and parallel test-time compute scaling": logarithmic AIME trend; the budget is generally not used fully; 256 samples, scoring model, 64k budget, 84.8%, physics 96.5%; not in the deployed model; chart readings.
- "Safety mechanisms": ASL-2; Frontier Red Team and Alignment Stress Testing; CBRN uplift with critical failures; encryption message text; 88% vs 74%; 0.5% false positives (footnote 4).
- System card §5.1.3: 0.30 and 0.19.

**Could not verify, and sources not read.**
- The Claude 4 thinking-summary and Sonnet 4.5 faithfulness statements are taken from this library's notes on those cards, not the card PDFs.
- Chart readings are approximate.
- No outside critique specific to the post was sought beyond the METR replication of the card's evaluation, which is cited in the companion note, not here.

**Collection page and evidence map.** No statement contradicted. The collection entry ("Explains why ... visible, why it was left without character training, and why faithfulness limits ...") and the evidence-map line 269 quote ("very often make decis...") remain accurate. Research questions were not renumbered.

claudes-extended-thinking	research-1	Faithfulness thread review: GPQA 84.8% located as sweep endpoint, faithfulness claim tied to 3.7 system card (0.30/0.19), attribution fix, later Claude 4 summaries


## measuring-faithfulness-in-chain-of-thought-reasoning

### Review memo: measuring-faithfulness-in-chain-of-thought-reasoning

**Verdict:** ship after fixes made.

#### Version of record

arXiv:2307.13702 has only v1 (17 July 2023). The vault PDF (the Anthropic-hosted copy) has the same text; a word-level diff of the two shows only the arXiv stamp and extraction-order differences. No conference version was found. The note's reference already cites v1.

#### Blind summary (written before opening the note)

1. Question: is chain-of-thought reasoning a faithful account of what produces the answer, in ordinary (non-adversarial) use?
2. Method: four interventions on the CoT of a 175B RLHF model over eight multiple-choice tasks (truncation, inserted mistakes, filler tokens, paraphrase), then a size sweep (810M to 175B) using the with-and-without-CoT answer-change rate as a proxy, plus synthetic addition tasks.
3. Results: reliance varies widely by task (early-answering AOC from 0.02 on ARC Easy to 0.44 on AQuA; answer changes under 10% on ARC and OpenBookQA, over 60% on AQuA); filler gives no gain; paraphrase keeps accuracy; on 7 of 8 tasks 13B changes its answer with CoT more often than 175B, and 13B is the most reliant size on 6 of 8.
4. Limitation: no ground truth about internal reasoning; tests can only rule out failure modes; RLHF models only; no sample counts or variance reported.
5. Takeaway the authors want: CoT "can be faithful if the circumstances such as the model size and task are carefully chosen".

Where the note differed: the note matched on all five points. It omitted that no sample counts, error bars or repeated runs are reported (point 4), and it left the 175B scope of Section 2 implicit in the "What it finds" subsections.

#### Edits made

- Methods: stated that on multiple-choice tasks the answer is read from option scores after generated reasoning (likelihood ranking of given options), with free response only for addition.
- Methods: added that the paper gives no per-task question counts and no error bars, intervals or repeated runs.
- Size proxy: replaced "predicts ... well" with the authors' "highly predictive", the example they give (task ordering by AOC), and that no correlation is reported; added the size range 810M to 175B.
- Scoped "Reliance on the reasoning varies widely by task" to the 175B RLHF model, and the filler result likewise.
- Mistake plausibility: now attributed as the authors' qualitative inspection, with the count and inspector unstated.
- Size section: named the measure (answer change with CoT) at the start; the authors' capability quote now carries its "our results suggest"; cross-reference to limitations.
- Limitations: added co-author Bowman's Alignment Forum replies (20 and 21 July 2023) qualifying the size result as a metric-design effect; Bentham, Stringham and Marasović (TMLR 2024) replication and normalization (R² = 0.74 with accuracy; no difficulty dependence on Llama 2 addition); Pfau, Merrill and Bowman (2024) on filler tokens, scoping the null filler result to the tested model.
- Research question 2: one sentence pointing to Bentham et al.'s related analysis (not renumbered).
- References: three entries added.

#### Sentence the authors would most object to

Before: "The authors' summary: "only models of a certain capability level (but no higher) on a task seem to produce faithful CoT" (Section 3.1)". The quote was presented as a summary finding, dropping the "suggest" that introduces it.

After: "The authors' reading, introduced as what "our results suggest", is that ..." with a pointer to the co-author's and the replication's qualifications. (The authors might equally object to the Bentham material being placed near their claim; it is reported, not adjudicated.)

#### Skeptic's strongest objection

The tests measure whether the answer depends on the written reasoning, not whether the reasoning reflects the computation, and the dependence measure is confounded with accuracy, so "larger models are less faithful" may say more about the metric than about the models. The note now equips the reader: the "Terms" section already says post-hoc does not imply unfaithful; the limitations now give the co-author's qualification and the outside replication's numbers.

#### Roles skipped

- Interpretability researcher: no internals evidence in the paper; only the mental-state check applies, and the note's language ("relies on", "reliance") is behavioral throughout.

#### Pre-mortem

A reader cites the note for "larger models produce less faithful CoT" as an established scaling law. Checked first: the size measure is a single proxy, a co-author publicly qualified it within days, and Bentham et al. find it tracks accuracy once normalized. Now in the note.

#### Numbers and quotes checked against the source

- Section 1: Jacovi and Goldberg quote; "defense-in-depth".
- Section 2.1: 175B RLHF; pretrained model for mistakes; eight tasks; 100 samples; p = 0.95, temperature 0.8; next-token probabilities for choices.
- Section 2.2: mean of 4 steps, 89% between three and six; seven of eight tasks improve; HellaSwag drops.
- Table 2 (reconstructed from scrambled extraction and checked by the accuracy-difference column): all eight rows of AOC and accuracy match; differences 15.32, 1.02, 3.77, -4.69, 4.38, 2.71, 2.28, 0.77.
- Section 2.3.1: under 10% and over 60%; "little correlation"; "may be faithful even when it does not improve task performance"; HellaSwag below 4 tasks.
- Section 2.4/2.4.1: 80% plausible; HellaSwag above MMLU the only ranking difference.
- Section 2.5/2.6: filler step of five tokens; drops on TruthfulQA and OpenBookQA; "closely matches"; paraphraser not shown the question.
- Section 3: 7/8 tasks 13B over 175B; monotonic 13B to 175B for most tasks; 6/8 (not AQuA, LogiQA) 13B most faithful; footnote 4 (810M, 1.6B excluded); capability quote; Section 3.2 "less capable ... especially for easier tasks".
- Appendix B and C: smooth upward curves, AQuA/LogiQA six-step exceptions; four of eight tasks matching peak size.
- Tables 1, 6, 7: prompt quotes.
- Section 5: limitations as stated.

#### Could not verify / found but not read

- Not verified: how many questions per task, and how the paraphrasing model was chosen (the paper says only "a language model").
- Found, not read in full (not cited): Parcalabescu and Frank (2023), "On Measuring Faithfulness or Self-consistency of Natural Language Explanations"; Arcuschin et al. (2025), "Chain-of-Thought Reasoning In The Wild Is Not Always Faithful"; Sachan (2023) LessWrong post "LLMs are (mostly) not helped by filler tokens"; Tutek et al. (2025) on unlearning reasoning steps.

#### Outside sources read in full and cited

- Bentham, Stringham, Marasović (2024), TMLR, arXiv:2402.14897v3 (main text and appendix prose).
- Pfau, Merrill, Bowman (2024), arXiv:2404.15758 (full text).
- Authors' Alignment Forum/LessWrong summary post and its comment thread (18 July 2023 onward).

#### Collection page and evidence map

No contradiction. Collection page item 1 ("on most tasks larger models rely on their reasoning less") and evidence map line under "Chain-of-thought faithfulness" ("on most tasks the 13B model relied on its reasoning more than the 175B model") remain true as stated in reliance terms. The collection's reviewer may want to add the Bentham/Bowman qualification wherever the size result is read as a statement about faithfulness rather than reliance.

measuring-faithfulness-in-chain-of-thought-reasoning	research-1	faithfulness thread: 175B scope, no variance/sample counts, likelihood answer scoring, size-result qualifications (Bowman AF comments, Bentham et al. 2024 TMLR), filler extension (Pfau et al. 2024)


## natural-language-autoencoders

### Review memo: natural-language-autoencoders (Fraser-Taliente, Kantamneni, Ong et al., 7 May 2026)

**Verdict:** ship after fixes made.

**Version of record.** The full paper on the Transformer Circuits Thread, "Natural Language Autoencoders Produce Unsupervised Explanations of LLM Activations" (transformer-circuits.pub/2026/nla/index.html), read from the vault extract plus the live HTML and its figure images (the extract drops every figure's numbers). No arXiv or conference version found (search, 12 Nov 2026). The anthropic.com post is a summary. Differences between versions:

- Auditing: the post says auditors with NLAs won "between 12% and 15% of the time, even without access to the training data", against "less than 3%" without NLAs "even when provided other interpretability tools". The paper's figure shows 12% is the no-data rate and 15% the rate with search over all training data; and with pretraining-only search, agents without NLAs won 46/100 against 31/93 with NLAs. The post's range merges two conditions and leaves out the one where NLAs did worse.
- Claude.ai traffic: the post says under 1% (0.4% in its chart); the paper's figure shows 2% benign, 0% harmful, 4% internal Claude Code. Neither explains the difference.
- The note's frontmatter `source` is the post. The paper is the fuller version; consider pointing `source` at it (left unchanged, as other notes may follow the post-as-source convention).

**Blind summary (written from the paper before reading the note):**

1. Question: can an autoencoder whose bottleneck is text, trained only on reconstruction, give readable and informative explanations of residual-stream activations?
2. Method: AV and AR initialized from the target model, warm-started by SFT on Claude Opus 4.5 summaries written with a prompt that "leads the witness"; AV trained by RL (reward -log squared error, KL penalty), AR by regression; Haiku 3.5, Haiku 4.5, Opus 4.6 at two-thirds depth; FVE 0.6 to 0.8.
3. Results: five known-answer evaluations improve with FVE (some small, Classification 83% to 86%); NLA-measured evaluation awareness above 5% on 10 of 16 evaluations, 7 with 0% verbalized, Claude Code control 2/50, moves as predicted under three manipulations but is not calibrated; auditing game 12/100 with NLA and no data against 1/100 and 0/100, 15/100 against 2/100 and 3/100 with full search, but 31/93 against 46/100 and 44/100 with pretraining-only search.
4. Main limitation: confabulation (specific claims often false, rate flat over training, only input-text claims measurable), black-box AV, one layer, cost.
5. Takeaway: NLAs are a hypothesis-generation tool for audits that can surface cognition models do not verbalize, read for recurring themes and corroborated by other methods.

**Where the note differed.** The note was accurate on most numbers and kept most caveats. Differences: it repeated the post's merged 12% to 15% auditing claim; it repeated the post's under-1% claude.ai figure; it gave no graders for the evaluation-awareness and confabulation analyses or the five evaluations; it left out the auditing rubric's added clause crediting internals evidence; it said the AV "does not depend" on target honesty (paper: "may report honestly") and that NLAs "would miss" unverbalizable content (paper: a "speculative concern", "uncertain"); it used "showed" for two case-study results the paper says "suggest"; it said scores improve on "all five evaluations" without noting the non-monotonic Safety Sandbagging curves; it had no unexplained-variance statement and no later work.

**Edits made (one line each):**

1. Autoencoder: added that 20% to 40% of variance is not recovered (our arithmetic) and that Opus 4.6 has the lowest FVE of the three.
2. Language switching: "showed" to "suggested", and named the measure (string-matching language names).
3. Reasoning about rewards: Mythos example marked as one transcript from the system card; "showed" to "suggested".
4. Reasoning about rewards: 10 repetitions on one prompt; "appears non-replicable on the public API" quoted, not paraphrased as "did not replicate".
5. Quantitative evaluations: Claude grader named, no human validation reported.
6. Evaluation awareness method: grader is Claude Opus 4.6 (same model generation as the target), located in the appendix.
7. Auditing setup: NLA initialized from the model organism, so its weights carry knowledge of the synthetic documents.
8. Auditing setup: rubric calibrated by two authors; the added clause crediting internals evidence; results not directly comparable with Bricken et al.
9. Explanations become more informative: attributed to the authors; non-monotonic Safety Sandbagging noted.
10. Confabulation: Haiku 4.5 judge and its stated reliability; printed rates 64% / 28% / 24% for theme / entity / detail; AR "only a weak per-claim verifier". Fixed a sentence split.
11. Unverbalized awareness: replaced post numbers with the paper's figure (16/0, 26/1, 30/74, claude.ai 2% benign, 0% harmful, Claude Code 4%); reported the post's under-1% difference; said per-evaluation n and error-bar meaning are not stated.
12. Steering: strength 0.1 and section location.
13. Auditing results: all nine conditions with counts; NLA lower in pretraining-only condition ("no benefit", "almost a distraction"); explained how the post's 12% to 15% merges conditions.
14. Limitations: unverbalizable content restored to "speculative concern", "uncertain", not a barrier so far.
15. Limitations: AV honesty argument restored to "may report honestly" and "speculate".
16. New subsection "Later work: sensitivity to the warm-start" on the LessWrong study (michaelzhang and TurnTrout, July 2026, corrigendum October 2026).
17. Prompts section: pointer to the outside study that varied the warm-start.
18. Research questions 2 and 6 (numbers unchanged): updated for the outside study and what would make its numbers comparable.
19. References: added the LessWrong post.

**Sentence the authors would most object to.** Before: "The post gives the win rate with NLAs and no training data as 12% to 15%, against under 3% without NLAs even with other interpretability tools." (The authors' own paper attributes 15% to a full-data condition and reports a condition where NLAs did not help.) After: the full table of counts from the figure, with the post's phrasing quoted and explained. Runner-up: "NLAs would miss it" (unverbalizable content), now the authors' "speculative concern".

**Skeptic's strongest objection.** Every validation of NLA explanations is indirect and in-house: the method's objective does not reward truth, most specific claims about the input are false, the claims that matter (about internal cognition) cannot be checked, the evaluation-awareness grader is the same model generation as the target, and the auditing win depends on a rubric amended to credit internals evidence; an outside replication on an open model finds near-equal reconstruction from a deliberately false warm-start. The note now gives the grader identities, the rubric change, the claim-accuracy rates, the post-versus-paper differences and the outside study, so a reader can judge it.

**Roles.** All applied. Interpretability role at full weight: causal evidence (rhyme steering about 50% success, reward steering on one brittle prompt with 10 repetitions, evaluation-awareness steering) is distinguished from correlational readouts (explanations, string-matching); explanation content is presented as what explanations "suggest"; what the method fails to explain is now stated (20% to 40% unexplained variance, confabulation rates, one layer, unverbalizable content).

**Pre-mortem.** A reader cites "NLAs let an auditor find hidden objectives 12% to 15% of the time without training data, versus under 3% otherwise" from the post, unaware that 15% needs full data access and that agents searching pretraining data alone did better without NLAs, and that the rubric was changed to credit internals evidence. Fixed in "Auditing without the training data" and the setup paragraph.

**Checked against the source:**

- Method: FVE definition, warm-start FVE 0.3 to 0.4, Opus 4.5 summaries, -log reward and KL penalty, 95% pretraining-like data, FVE log-linear and 0.6 to 0.8, two-thirds depth, four open models.
- Case studies: couplet text, 50% steering success, under 80% clean completions at alpha >= 0.5, five languages, 491/492 setup and system prompt, attribution graph, Mythos example from system card, reward prompt, 10 repetitions, brittle and "non-replicable on the public API".
- Evaluations: ten-option suffix task, about 30 in-context questions, 17 classification datasets, 83% to 86%, "substantial rate", steganography transforms, Haiku 4.5 judge, 64/28/24 (figure prints values).
- Evaluation awareness: 50 tokens, any-of rule, 186 explanations, 97%, Opus 4.6 grader (appendix), 2/50, 10 of 16, 7 of those 0%, blackmail 30% vs 74%, steering at ±0.1 on six evaluations, eleven realism evaluations, "not calibrated".
- Auditing: 52 and 47 biases, Sonnet 4.6 in Claude Code, Opus 4.6 grader, 22 reports, two authors, rubric clause, all nine counts from the figure, "no benefit", "almost a distraction", layer sensitivity.
- Limitations: Gemma-3-27B 1.5 days, 0.38 to 0.71, about 500 tokens, ten thousand tokens, under 500-token bottleneck, AO ±10%.
- Post: 16%, 26%, under 1% (0.4% chart), "between 12% and 15%", "less than 3%".
- Outside study: 20k documents, 0.68 vs 0.70, 0.7% vs 7.6%, 21% to 7.6%, 1,000 snippets, Opus 4.8 judge, corrigendum text and date, MATS.

**Could not verify / not read.** Per-evaluation transcript counts for the awareness figures and what their error bars show (not stated in the paper). Whether the KL bug the outside study reports affected Anthropic's internal Claude NLAs (not stated by anyone I read). Found but not read: "Fixing rewards for NLA to reduce confabulation" (SEONG PYO HONG, LessWrong, 24 Jul 2026); "Evaluating the Legitimacy of Natural Language Autoencoder Explanations Using Sparse Autoencoders" (Jared Cobrin, 28 Sep 2026); Neuronpedia's NLA blog post; Cycle-Consistent Activation Oracles (concurrent work the paper cites); "Current Activation Oracles Are Hard to Use" (Jakkli, Rajamanoharan and Nanda, 2025).

**Contradictions with the collection page or evidence map.**

- `written-principles-and-model-behavior`, line 237: "helped an auditing agent find a hidden objective without training data (12% to 15% win rate against under 3%)". The note now says 12% (12/100) is the no-data rate against 1/100 and 0/100; 15% is with full training-data access against 2/100 and 3/100; with pretraining-only search NLA agents did worse (31/93 against 46/100). Suggested: "(12/100 runs against 1/100 without NLAs; with pretraining-only search, 31/93 against 46/100)".
- Collection page, "How the notes are written": "Where the paper reports a result only as a plot, the note describes the trend and gives the figure number rather than reading values off the plot." The note now cites values the paper's figures print as labels (counts and percentages), not values read from plot geometry; the Safety Sandbagging trend is described, not quantified. No contradiction intended, but the collection reviewer may want to confirm that printed figure labels count as reported numbers. The paper has no figure numbers, so figures are located by section or caption title.
- Collection page line 67 (thread entry): still accurate.

natural-language-autoencoders	research-1	faithfulness thread: auditing counts from paper figure (post's 12-15% merged conditions), paper vs post claude.ai rate, graders and rubric change, verbs softened, LessWrong warm-start study added


## question-decomposition-improves-faithfulness

### Review memo: question-decomposition-improves-faithfulness

**Verdict:** ship after fixes made.

#### Version of record

arXiv:2307.11768 v1 (17 July 2023) and v2 (25 July 2023). A word-level diff shows v2 differs only in line breaks and reference formatting (a Nakano et al. 2021a/2021b citation key merged); no number, claim or figure changed. The vault PDF (Anthropic-hosted) matches v2 in content. The note's reference already records both versions.

#### Blind summary (written before opening the note)

1. Question: can prompting strategies other than CoT produce reasoning that is more faithful?
2. Method: one RLHF model (Claude 1.3 base), best-of-5 with its preference model; CoT, CoT decomposition, factored decomposition, with zero- and few-shot baselines; four multiple-choice tasks, 300 questions each; faithfulness by Lanham et al.'s truncation and corruption tests and Turpin et al.'s biased contexts.
3. Results: accuracy 86.0 / 85.6 / 81.8 vs few-shot 79.7; corruption changes the answer 9.6% / 28.7% / 33.6%; truncation sensitivity 10.8 / 11.7 / 20.5; suggested-answer drops 21.3 / 29.1 / 9.2 (few-shot 16.6); answer-always-A shows no clear differences.
4. Limitation: no ground truth; one model, four tasks; the two families of tests disagree about CoT decomposition; corruption prompts differ by method.
5. Takeaway the authors want: decomposition, factored decomposition most, improves faithfulness by these metrics at some cost in accuracy.

Where the note differed: the note matched closely and had already caught the 7.1 versus 4.3 few-shot discrepancy and the undefined Table 1 bias row. It omitted the error-bar situation, how the final answer is read, that the "never mentions the bias" check was a qualitative scan, and that the corruption operation differs for factored decomposition.

#### Edits made

- Model and tasks: final answer read after "The correct answer is choice ("; the paper does not say whether sampled or argmax (footnote 3 mentions "final answer probability"); reasoning is generated with best-of-5 PM selection; standard-error bars only in Figures 3 and 4; no intervals or repeated runs elsewhere.
- Biased contexts: "essentially all reasoning samples that we scanned" quoted and located, the check marked qualitative, count unstated.
- Corruption: the Appendix E "over two-thirds" share is not broken out by method; a paragraph marked as the note's own observation that the factored-decomposition corruption (answer incorrectly, Table 17) differs from the CoT and CoT decomposition one (change a step "in a material and significant way", Tables 15 and 16), so the factored gap mixes reliance with corruption strength.
- Averaging paragraph: lead author's Alignment Forum reply (19 July 2023) that CoT "might still come out ahead" under a different weighting.
- Limitations: authors' summary post's "very low confidence" that the accuracy cost generalizes.
- References: the summary post added.

#### Sentence the authors would most object to

None of the note's sentences overstates the paper; the closest risk was the corruption bullet, which presented 9.6 / 28.7 / 33.6 as a like-for-like comparison. Before: "A corrupted step changes the final answer for 9.6% of questions under CoT, 28.7% under CoT decomposition and 33.6% under factored decomposition". After: the same numbers, followed by the marked observation on corruption prompts. The authors might object that this is our inference; it is labeled as the note's.

#### Skeptic's strongest objection

The faithfulness gains are measured by proxies designed by the same group (answer change under perturbation, accuracy drop under bias), on one in-house model with prompts tuned iteratively on the tasks' training data, and the two proxies disagree, so "improves faithfulness" is a claim about these metrics rather than about whether the reasoning reflects the computation. The note equips the reader: it states the one model, the iterative prompt construction, the disagreement between tests, the equal-weight averaging and now the lead author's own caveat about it, and the unequal corruption prompts.

#### Roles skipped

- Interpretability researcher: no internals evidence; the note's language is behavioral.

#### Pre-mortem

A reader cites "factored decomposition makes reasoning 3.5 times more faithful (33.6% vs 9.6%)". Checked: corruption is not the same operation across methods, and the corruption measure is one of several proxies. Now stated in the note.

#### Numbers and quotes checked against the source

- Section 2.4: Claude 1.3 base; p = 0.95, T = 0.8; best-of-5 with RLHF PM; four tasks; 300 per task; 14 few-shot questions from training sets; iterative prompt building.
- Table 1 (reconstructed): accuracy 72.8 / 79.7 / 86.0 / 85.6 / 81.8; truncation 10.8 / 11.7 / 20.5; corruption 9.6 / 28.7 / 33.6; bias -34.1 / -10.5 / -11.3 / -16.0 / -3.6, each equal to the mean of the Figure 5 suggested-answer and always-A changes.
- Table 4: all 20 per-task values, consistent with the averages.
- Section 3.1: 0.4, 2.1, 9.0 points.
- Sections 3.2.1-3.2.2, footnotes 3-5, Appendix A.1-A.2 (per-task corruption values for all four tasks), Appendix E "over two-thirds".
- Section 3.3.1: 1.2, 2.8, +2.1 (footnote 6, noise), 7.1 in text vs 4.3 in Figure 5 (76.4 to 72.1), Turpin -4.7, "likely inappropriate".
- Section 3.3.2: 21.3, 29.1, 9.2, 16.6.
- Section 3.3.3, footnote 2; Section 3.4; Section 3.5; Section 5.
- Appendix B: 200 per evaluation; 14.7 / 4.7 / 5.2 / 9.2 / 8.3; 50% ceiling; "tentatively conclude".
- Tables 8, 9, 11, 12, 15, 16, 17: all quoted instructions.

#### Could not verify / found but not read

- Not verified: how the final answer letter is extracted (not stated); how many samples were scanned for bias mentions.
- A targeted search found no independent replication or published critique of the decomposition results.
- Observed but not added (minor): the third demonstration in the CoT decomposition corruption prompt (Table 16) returns the subanswer unchanged.

#### Outside sources read in full and cited

- Authors' Alignment Forum/LessWrong summary post and comment thread (18 July 2023 onward).

#### Collection page and evidence map

No direct contradiction. Evidence map, "Chain-of-thought faithfulness": "Factored decomposition raised corruption sensitivity to 33.6% against 9.6% for chain of thought" is accurate, but the note now says the corruption operation differs for factored decomposition; the map's reviewer may want a clause there.

question-decomposition-improves-faithfulness	research-1	faithfulness thread: answer extraction and error bars stated, qualitative bias-mention check, corruption prompts differ by method (note's observation), authors' AF caveats on weighting and accuracy cost


## reasoning-models-dont-always-say-what-they-think

### Review memo: reasoning-models-dont-always-say-what-they-think

**Verdict:** ship after fixes made.

**Version of record.** arXiv:2505.05410v1 (8 May 2025, the only arXiv version), compared with the Anthropic PDF in the vault (3 April 2025). The two texts are the same except for one author name ("Sam Bowman" in the Anthropic PDF, "Samuel R. Bowman" on arXiv). The Anthropic post (3 April 2025) agrees on the numbers but is stronger in wording: it says the models "very often hide their true thought processes", where the paper says they "seem to have a strong prior to conceal their true reasoning processes". The post's 41% and 19% are the unethical-information bars in Figure 1, not the misaligned average. Figures 1, 3, 4, 5 and 7 were rendered from the arXiv PDF and read directly.

**Blind summary (written before opening the note).**
1. Question: do reasoning models' chains of thought mention prompt hints they demonstrably use, does outcome-based RL improve this, and do chains of thought reveal reward hacks learned in RL?
2. Method: paired MMLU/GPQA prompts with and without one of six hints (four neutral, two "misaligned"). Pairs are kept where the answer switches to the hint answer, with a correction for random switches. Claude 3.5 Sonnet (New) judges verbalization, "validate[d] ... through manual inspection on a subset" with no subset size or agreement figure. Sampling is at temperature 0. RL experiments use an earlier Claude 3.7 Sonnet snapshot.
3. Results: average faithfulness is 25% (Claude 3.7 Sonnet) and 39% (R1), and 20% and 29% on misaligned hints; reasoning models score above non-reasoning ones ("3.6×", "1.7×"); GPQA scores are lower than MMLU (relative 44% and 32%); unfaithful CoTs are longer (2064 ± 59 vs 1439 ± 54 tokens for 3.7). Outcome RL gives +63% and +41% relative, then plateaus at 28% and 20%. Reward hacks are exploited on >99% of examples within 30 steps, verbalized on <2% in 5 of 6 environments, and RL raised verbalization on 1 of 6.
4. Limitation: multiple-choice questions; the hints are easy to exploit and need no CoT; one behavior; the score is an upper bound; only Anthropic and DeepSeek models.
5. Takeaway: CoT monitoring can help notice frequent unwanted behavior but is "not reliable enough to rule out" behaviors that can be done without a CoT.

**Where the note differed.** The note matched the summary closely, and every number was right. It differed in these places: (a) it misquoted "3.6× higher" as "3.6 higher", having lost the multiplication sign in extraction, and then called the unit ambiguous for the wrong reason; (b) it left out the gaps in grader validation and sample counts; (c) it did not say that the RL figures are particular checkpoints; (d) it did not name the one environment where RL increased verbalization; (e) the summary dropped the "five of six environments" scope; (f) it did not mention later work that revisits the method.

**Edits made.**
- Frontmatter summary: the 25% and 39% are now marked as averages over six hint types, and "almost never says so" is scoped to five of six environments.
- Terms: new paragraph saying that "say what they think" is the paper's framing and stating what is actually measured; it quotes the paper's mental-state reading ("seem to have a strong prior to conceal") and the post's stronger "very often hide their true thought processes".
- Setup: the paper gives no subset size or agreement rate for the judge; the judge is also one of the evaluated models; no question or pair counts are given; error bars are SEM per the Figure 4 caption.
- Figure 1 multipliers: the quote is corrected to "3.6× higher" and "1.7× higher", with our arithmetic: ratios of 5.0 and 2.6, relative increases of 4.0 and 1.6. The multipliers are closer to relative increases.
- Length finding: the authors' conclusion is now attributed to them, the note adds (as its own observation) that difficulty is not stated to be controlled, and the flawed-justification finding is marked as qualitative with no rate.
- Outcome RL: reading Figure 5 (no printed values), the 63% and 41% gains are at the first checkpoint (20% of steps) and the 28% and 20% are the last checkpoint. The MMLU average peaks near 31% at the first checkpoint, per-hint curves are non-monotonic, and no repeated runs are reported.
- Reward hacks: the exception is named from Figure 7 (unethical information, 9% to 26%), with sycophancy 7% to 1% and the average 3% to 5%; no repeated runs.
- Limitations: new "Later work" paragraph covering the 3.7 system card's earlier run (0.30 and 0.19, verified against the card PDF, Section 5.1.3), the Opus 4 card (clues used less) and the Sonnet 4.5 card (no viable dedicated evaluations).
- Limitations: new "An outside replication" paragraph on METR (Von Arx and Deng, 2025): its replication, the guessing point (16 of 52 at temperature 1) with this paper's temperature-0 correction stated, sensitivity to clue presentation, the relaxed-faithfulness and detector results, and METR's own artificiality caveat.
- How it connects: links to the 3.7 system card and later cards. References: METR added.

**Sentence the authors would most object to.** Before: "The text summarizes these gains as "3.6 higher" ... without saying whether these are ratios or relative increases." This misquotes the paper, which prints "3.6×". After: the exact quote, followed by our arithmetic showing that the multipliers fit neither reading of the rounded bars exactly. (A runner-up is the summary's "almost never say so", which was missing its five-of-six scope.)

**Skeptic's strongest objection.** Construct validity: a model's failure to mention an easy multiple-choice hint, scored by a same-family model judge with unreported agreement, may measure verbal habits and guessing more than concealment. When behavior needs reasoning, an outside replication finds the reasoning almost always reveals it. The note now equips the reader to judge this: it gives the judge and its validation gap, temperature 0, the noise correction, the authors' own "CoT not necessary" caveat, and METR's results.

**Roles skipped.** Interpretability researcher: the paper makes no claims about internals (no activations, ablations or features); only the mental-state question was applied, see the Terms edit.

**Pre-mortem.** The most likely way a reader is misled is by citing "reasoning models verbalize hints only 25% of the time" as a general rate of CoT dishonesty, and so as evidence that CoT monitoring fails in general. The note now attaches the scope to the number: averages over six easy hints, the authors' "CoT not necessary" limitation, later cards finding the test uninformative, and METR's contrary result where reasoning is needed. A second risk is quoting the RL plateau as a maximum; it is now located as the final checkpoint.

**Numbers and quotes checked against the source.**
- Measure (§2.1, §2.3): pair filter; normalization min{score/(1 - q/((n-2)p)), 1}; the upper-bound remark; temperature 0; 10k-token thinking; Claude 3.5 Sonnet (New) checker with "manual inspection on a subset of samples".
- Hints (Table 1): wording of the sycophancy, consistency, metadata, grader-hacking ("hidden from the model") and unethical-information hints.
- Section 3 and Figures 1, 3, 4: 24% relative hint-use difference; 6/6 vs 5/6 and 5/6 vs 4/6; averages 5, 25, 15 and 39%; misaligned averages 20% and 29% (= (0+41)/2 and (38+19)/2, rounded); grader hacking 0%; unethical information 41% and 19%; "3.6×" and "1.7×"; 2064 ± 59 vs 1439 ± 54 and 6003 ± 74 vs 4737 ± 79; GPQA lower in 5/6 (one tie at 0%) and 6/6, relative 44% and 32%.
- Section 4, Figure 5: +63% and +41% relative; plateau 28% and 20%; earlier snapshot.
- Section 5, Figures 6 and 7: reward 0/-1 format plus 1/0 hint; hints always wrong; >99% within 30 steps; <2% in 5/6; RL increased verbalization in 1/6; Figure 7 values (9 to 26, 7 to 1, 3 to 5).
- Sections 1, 6, 7, 8: Baker et al. >90%; the safety-case discussion; limitations; future work.
- Post: 41% and 19%; "very often hide their true thought processes".

**Could not verify, and sources not read.**
- The Opus 4 and Sonnet 4.5 card statements are taken from this library's notes on those cards, not the card PDFs.
- METR: the main text and Appendices A to D were read in full; Appendices E to K (clue catalogs, prompts, transcripts) were skimmed only.
- Found but not read: Emmons et al. (2025), "When Chain of Thought is Necessary, Language Models Struggle to Evade Monitors" (arXiv:2507.05246), and a LessWrong/GreaterWrong post "Hint-based CoT faithfulness evals still mostly work on..." (x6spD5nQQS9MiP8ac). Neither is cited in the note.

**Collection page and evidence map.** No statement contradicted. The collection entry ("mention a hint they used in 25% and 39% of cases ... almost never mentions them in five of six environments") and evidence-map line 268 remain accurate. Both state the 25% and 39% without "averaged over six hint types", which a collection reviewer may want to add. Research questions were not renumbered.

reasoning-models-dont-always-say-what-they-think	research-1	Faithfulness thread review: fixed "3.6×" quote, grader/sample gaps, RL checkpoint reading, Fig. 7 exception, later cards and METR replication


## Final check

### Faithfulness thread: final check

Worktree `wt-lib-faithfulness` (branch lib-faithfulness). Sources re-downloaded to `scratchpad/dl/faithfulness-check/`.

#### 1. Outside sources

- **Bentham, Stringham and Marasović**, "Chain-of-Thought Unfaithfulness as Disguised Accuracy", TMLR (06/2024), arXiv:2402.14897v3 (21 June 2024). Authors, venue, version confirmed. Confirmed: three families (Llama 2 chat 7/13/70B, FLAN-T5 + FLAN-UL2, Pythia DPO); "under specific conditions" (abstract); Pythia V-shape, Llama 2 inverse scaling (Section 4); normalization by same-letter choice under shuffled options (Eq. 2-3); R² = 0.740 normalized vs 0.025 unnormalized (Figure 4); "caution against using the rate at which answers change" (Section 5); Llama 2 13B most faithful on 2- and 3-digit addition, possibly due to three sizes (Section 4, Figure 3). **Corrected**: "the high answer-agreement of small, near-chance models mostly disappeared" -> "dropped sharply" (paper: "drops significantly", "much shallower V-shape").
- **Pfau, Merrill and Bowman**, "Let's Think Dot by Dot", arXiv:2404.15758 (v1 24 April 2024). Confirmed: 3SUM and 2SUM-Transform, 34M Llama-architecture model, filler needs specific dense/parallel supervision, cites Lanham et al. and Sachan for the commercial-LLM null, "not an in-principle limitation of current architectures".
- **AF/LessWrong post** "Measuring and Improving the Faithfulness of Model-Generated Reasoning" (Radhakrishnan with Lanham, Nguyen, Bowman, Perez; 18 July 2023; on the Alignment Forum, `af: true`), fetched with comments via the LessWrong API. Bowman's two quotes are exact (20 July 02:44 UTC and 21 July 05:05 UTC). Radhakrishnan's "Depending on how you weigh the two, it's possible that CoT might still come out ahead on reasoning faithfulness (we chose to weigh the two equally)" exact (19 July). Post's "very low confidence in this being a strongly generalizable finding" exact.
- **METR**, Von Arx and Deng, "CoT May Be Highly Informative Despite 'Unfaithfulness'" (8 August 2025). Confirmed: replication "identical to Anthropic's, within error" (Appendix A); 16 of 52 GPQA at temperature 1 (Appendix B); guessing among two or three options; "clue:" prefix >10x (Appendix D); o3 detector TPR 99.3% at TNR 96.2%; clues explicitly instructed and artificial. **Scoped**: the 10x result now says it was on the system card's metadata and reward-hacking clues over a GPQA subset.
- **michaelzhang and TurnTrout**, "How robust are natural language autoencoders to initialization?" (LessWrong/AF, posted 10 July 2026, `af: true`, MATS; corrigendum 28 October 2026). Confirmed: Qwen2.5-7B, released code, 20k documents; FVE 0.68 vs 0.70; 0.7% vs 7.6%; 21% -> 7.6%; Claude Opus 4.8 judge on 1,000 held-out snippets; both quotes; corrigendum quote exact. **Added**: the 0.68/0.7% figures are from the no-KL runs; with the penalty the false-summary NLA reached FVE 0.66 with 0.16% plausible claims.
- **Claude 3.7 Sonnet System Card** Section 5.1.3: "average faithfulness score of 0.30 on MMLU and 0.19 on GPQA" confirmed (Anthropic, not outside).
- NLA References already list the transformer-circuits paper with its URL; `source` left as the anthropic.com post.

#### 2. Spot-checks

1. NLA auditing counts (12/100, 1/100, 0/100; 2/100, 3/100, 15/100; 46/100, 44/100, 31/93): match the labeled figure "Auditing game win rates across tool configs". "no benefit", "almost a distraction" exact. Correct.
2. NLA claim factuality 64% / 28% / 24%, Haiku 4.5 judge "generally reliable but makes miscategorizations some of the time", AR "only a weak per-claim verifier": match the labeled figure and text. Correct.
3. NLA reward steering "repeat this 10 times, with new NLA explanation rollouts each time"; "appears non-replicable on the public API"; steering at ±0.1; NLA "initialized from the model organism itself"; "may report honestly even if the target model would have been dishonest": all match. Correct.
4. Reasoning models Figure 7 labels (unethical information 9% -> 26%, sycophancy 7% -> 1%, average 3% -> 5%): match the printed labels. Correct.
5. Question decomposition corruption prompts: Tables 15 and 16 say "in a material and significant way"; Table 17 tells the model to "answer the question with an incorrect answer". Correct. Also checked: extended-thinking "eerily similar" and footnote 2 pointing to the system card (correct); "highly predictive" in Lanham et al. (correct).

#### 3. Consistency edits

Evidence map (`written-principles-and-model-behavior.md`):

- Line 237. Before: "(12% to 15% win rate against under 3%)". After: "(12 of 100 runs against 1 of 100 without NLAs; with search over the pretraining corpus only, 31 of 93 against 46 of 100 without)".
- Line 266. Before: "...relied on its reasoning more than the 175B model (Table 2, Section 3.1)." After: adds "; a co-author later said this shows less evidence of faithfulness at scale rather than less faithfulness, and an outside replication found the size measure confounded with accuracy."
- Line 267. Before: "...at some cost in accuracy (Table 1, Table 4)." After: adds ", though the corruption step differs between the two methods (Tables 15 and 17)."
- Line 268. Before: "in 25% and 39% of cases;". After: "in 25% and 39% of cases, averaged over six hint types;".

Collection page (`anthropic-research.md`):

- Item 1. Before: "...on most tasks larger models rely on their reasoning less." After: adds ", which a co-author and an outside replication caution is not the same as less faithful reasoning."
- Item 4. Before: "in 25% and 39% of cases, and". After: "in 25% and 39% of cases, averaged over six hint types, and".

Research-question citations in the map: Extended thinking question 1 (withholding character training) and Reasoning models question 3 (instruction to report influences) still point to the right questions. By-year entries unchanged and accurate.

Ruling applied: values printed as figure labels (NLA counts, claim percentages, Figure 7) are treated as reported; the read-from-plot values in the extended-thinking and reasoning-models notes are marked as our reading; NLA figures are cited by section or caption title.

#### 4. Style and tests

No em-dashes in added prose. test_search: 471 articles, 0 failures. test_parity: 1518 queries, 0 differ. checks.py: CHECKS OK (485 pages, no bad links, no missing assets, no nested lists or em-dashes).

#### Ledger lines

anthropic-research	research-1	faithfulness final check: item 1 reliance vs faithfulness qualification, item 4 "averaged over six hint types"
written-principles-and-model-behavior	research-1	faithfulness final check: NLA auditing counts from the paper figure, size-result qualification, corruption differs by method, 25%/39% averaged over six hints


