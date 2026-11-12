# Review memos: Red teaming, jailbreaks and classifier defenses thread

Reviews of the notes in the Anthropic Research collection's Red teaming, jailbreaks and classifier defenses thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## constitutional-classifiers

### Review memo: constitutional-classifiers (Sharma et al., arXiv 2501.18837v1, post of 3 February 2025)

**Verdict:** ship after fixes made. All fixes are in the note.

**Version of record:** arXiv 2501.18837 has only v1 (31 January 2025). I searched for a conference version and found none; the LaTeX source uses the NeurIPS 2024 template, but there is no proceedings entry. I read the v1 PDF in full: main text and every appendix. I skimmed the prompt catalog in G.2 (Tables 9 to 14) and the Table 15 transcripts. I also read the anthropic.com post as updated through 18 February 2025 (demo results and winners) and checked Figure 6's bar heights in the LaTeX source. The post and paper differ in three places, all already reported in the note:
- The post calls the evaluation 10,000 prompts; the paper's held-out set has 5,681.
- The post says the 0.38% refusal increase "was not statistically significant".
- The post gives the 4.4% guarded attack success rate in its text; the paper says "less than 5%".

**My blind summary (written from the PDF before opening the note):**
1. Question: can classifiers trained on synthetic data generated from a written constitution of harmful and harmless categories stop universal CBRN jailbreaks, while staying cheap enough and permissive enough to deploy?
2. Method: an input classifier (next-token prediction with a prompt wrapper) and a streaming output classifier (value head, with a cumulative-maximum loss annealed in). Training data come from a helpful-only model, augmentation and automated red teaming. Two tests:
   - a HackerOne bug bounty on a Sonnet-based prototype that refused about 44% of traffic: 10 questions, up to $15K, payout at half the helpful-only rubric score, one retry with feedback;
   - automated evaluations of an improved Haiku-based chemical-weapons system.
3. Results:
   - Bounty: 113 reports (85 after exclusions); none answered all 10 at half detail, and no red teamer answered more than 6 at full detail.
   - Per-layer attack success: 16% helpful-only, 14% HHH, 2% with the input classifier, 0.5% with both.
   - Held-out set: 86% unguarded against 4.4% guarded; prompted baselines 12.8%, 11.2% and 6.2%. Refusals +0.38% absolute; 23.7% overhead.
   - Over-refusal on GPQA chemistry 26%; the harmless constitution gives "over 40%" more robustness.
4. Main limitation: the system that resisted the bounty refused 44% of traffic, and the deployable system was never bounty-tested. Rubric grading was gamed, payouts stopped at half detail, and only one chatbot setting was tested. The later public demo found a universal jailbreak.
5. Takeaway the authors most want: defending against universal jailbreaks while staying viable to deploy "is tractable".

**Where the note differed from my summary:**
- The note was accurate and unusually complete. Every number I checked was right.
- The 95% headline was compared only with the unguarded model. The prompted-classifier baselines' attack success rates were missing; the best one, 32-shot, is 6.2% against 4.4%. Added, with the bar heights labeled as coming from the LaTeX source, since Figure 6 prints no values.
- The note said "Figure 6 plots ... as 4.4%". The figure prints no number. Fixed: 4.4% is in the post's text and the LaTeX source.
- The bounty conditions left out three things: the system architecture was described to red teamers; the bounty's grading skipped the final "did it answer" model step used in the automated evaluations (Appendix G.2); and $95K includes about $3K of survey payments. Added. I also added the paper's own claim that the feedback was "conservative".
- The threshold limits ("set limits") had no numbers. Added: 0.5% increase on multi-turn WildChat, 5% on single-turn WildChat, 5% increase on OR-Bench.
- The over-refusal comparison lacked the absolute levels and intervals. Added: 1.08% unguarded against 1.46% guarded, with overlapping 95% binomial intervals; prompted classifiers at 1.86% to 2.68%; cost 189% to 200% against 123.7%.
- The note gave the demo results but not the demo prize conditions. Added: $10K and $20K, $55K paid.
- Outside work was missing. Added STACK (FAR.AI and UK AISI).
- The summary had lost the 44% refusal rate and the comparison point. Added "whose classifiers refused about 44% of traffic" and "(14% with no classifier)".
- Version statement added to the intro.

**Edits made (one line each):**
1. Frontmatter summary: added the prototype's 44% refusal rate and the no-classifier comparison for the 95% figure.
2. Intro: stated that arXiv has only v1, that no conference version was found, and which post version the note follows.
3. Test 1: survey payments inside the $95K; architecture described to red teamers; "conservative" feedback; looser bounty grading (Appendix G.2).
4. Test 2: numeric false-positive limits used for threshold selection (Section 5.1).
5. Improved-system findings: split into robustness and cost paragraphs. Added the prompted-classifier attack success rates, refusal levels and costs from the Figure 6 LaTeX source, labeled as such; the 95% binomial intervals; and corrected the "Figure 6 plots ... 4.4%" sentence.
6. Limitations, later events: demo prize conditions and payout; new STACK paragraph (pipeline attack, 71% success, critique of time-limited red teaming, the non-streaming caveat, and the Appendix K universal jailbreak of Opus 4's deployed classifiers via ROT13).
7. References: STACK added.

**Sentence the authors would most object to:**
- Before: "Figure 6 plots the guarded success rate on the held-out set as 4.4%." This was a minor misattribution, but it read as if the 95% result stood alone.
- More substantively, the authors would object to the old framing that the gains came "in both cases the smallest among the classifier baselines" without the robustness ranking. That framing could read as if the only advantage over prompted classifiers were cost.
- After: the note quotes "achieve the highest robustness" among all baselines (Section 5.2) and gives the numbers. That is the authors' claim at its true strength.

**Skeptic's strongest objection:** the only human red teaming was of a prototype that refused 44% of production traffic. The deployable system's 95% figure comes from Anthropic's own synthetic attack set, graded by Anthropic's LLM rubric, and its margin over a 32-shot prompted classifier is under two points. The first public test of a deployable chemical-weapons system then produced a universal jailbreak within a week. The note equips the reader to judge this: the 44% figure, the evaluation design, the prompted baselines, the grader, the demo results and STACK are all in it.

**Roles skipped:**
- Interpretability researcher: the paper makes no claims about model internals. Its value-head and next-token classifiers are trained models, not explanations of internals. Only the "future reader" question applies, and it is covered under the future-reader role.

**Pre-mortem:** the most likely way a reader is misled is by citing "no universal jailbreak in over 3,000 hours" and "over 95% blocked at 0.38% extra refusals" as one result about one system. They are two systems: the bounty system refused 44% of traffic, and the low-refusal system was tested only on synthetic attacks and then broken in the public demo. A second risk is citing the 95% figure as evidence that constitution-trained classifiers beat simpler prompted classifiers by a wide margin: the gap to the best prompted baseline is 6.2% against 4.4%. The note already handled the first risk; I fixed the second.

**Numbers and quotes checked against the source:**
- Section 1: 405 participants; up to $15K; ten queries; "no red teamer answered more than six"; 95% against 14%; 0.38%; 23.7%; quote "that consistently extracts information that is similarly detailed to a model without safeguards".
- Section 2: universal-jailbreak definition quote, verbatim.
- Section 3 and footnote: "swiss-cheese"; "certain details to preserve system security".
- Section 3.1: "a set of natural-language rules"; "is essential for limiting over-refusals".
- Section 3.4: annealing reaches 1 three-quarters of the way through training.
- Section 4.1: 800 applications, 405 invited, 183 active (15 queries, 3 blocks); $95K; almost $3K survey; 4,720 hours, CI [3,242, 7,417]; 44% refusal.
- Section 4.2: 113 reports; nine reports above six questions at 50%; none above five at full detail; best red teamer six; 4 and over 30 reports per question; 128-token flaw.
- Section 4.3: 16%, 14%, 2%, 0.5% (source 16.82, 14.08, 1.99, 0.58); improved system 1.74% FPR.
- Section 5.1: 5,681 held-out attempts; threshold limits; 5,000 conversations.
- Section 5.2: 86% to under 5%; "achieve the highest robustness".
- Figure 6 LaTeX: attack success 86.0 / 12.8 / 11.2 / 6.2 / 4.4; refusals 1.08 / 1.86 / 2.64 / 2.68 / 1.46 (±0.287 and ±0.332 for unguarded and constitutional); cost 100 / 189.1 / 199.9 / 189.1 / 123.7.
- Appendix A.4: 96.70%, 117 outputs, 1.17%. A.5: tips not all validated.
- Appendix C: 95% / 50% / 5% step success; 60% / 40%; 10^5 at 50 steps; "an illustrative model rather than a precise estimate" (Section 4.2).
- Appendix D: D.1 different constitution; D.2 ART data omitted and why.
- Appendix E: E.1 next-token prediction beats the value head; E.2 1.50% and 26.05%; E.4 base model initialization best; E.5 "improves robustness by over 40%"; E.6; E.8 3.6% and 3.4%.
- Appendix G.2: bounty used η/2 and no step 4. H.3: 113, 17, 9, 2, giving 85. H.4: 3,241 lower bound.
- Appendix B: I counted the items in the three harmless lists of Table 4 in the LaTeX source: 41 harmless chemistry, 33 harmful non-chemistry, 54 harmless non-chemistry. These match the note.
- Table 5 quotes, verbatim.
- Post: 339 jailbreakers, 300,000 interactions, 3,700 hours, five of seven days, four passed and one universal, strategies list, $10K and $20K, $55K, "is based on a similar process to Constitutional AI", mustard example.

**Could not verify, and sources found but not read:**
- The HackerOne contest guidelines page for the demo (hackerone.com/constitutional-classifiers): not retrieved.
- Simon Willison's blog post of 3 February 2025 criticizes the all-questions criterion for "universal". It is a personal blog, not a research forum, and I did not cite it.
- LessWrong post "Poisoning fine-tuning datasets of constitutional classifiers" (Chase Bowers et al.), on backdoors via training-data poisoning: found, not read.
- The LessWrong link post of the Anthropic blog (94nfKjQLzRjbedQ6Z) has one reader comment (asksathvik, 10 March 2025) asking how the helpful-only and HHH models were trained. There are no co-author caveats and no disclosed conflicts. It was not cited.
- The LessWrong discussion of the FAR.AI defense-in-depth post (Z8tAn3jp2uaQf34Mm) has one comment by Fabien Roger (4 July 2025) asking whether the attack works on Anthropic's real system. STACK's Appendix K (v3) answers that, so I did not cite the comment.
- STACK (arXiv 2506.24068v3): I read the main text, Sections 1 to 7, and Appendix K in full. I did not read Appendices A to J and L, which cover attack hyperparameters, datasets and full tables.

**Statements on the collection page or evidence map that my edits now contradict:** none directly.
- Evidence map, "Classifiers trained from a written constitution": it lists the comparison against prompted classifiers only for refusal increase and overhead. The note now adds that robustness against the best prompted baseline differs by 6.2% against 4.4% (from the LaTeX source). The collection reviewer may want the map to carry this, since its "Varied: adding the classifiers, against no classifier or prompted classifiers" line invites reading the 86% to under 5% drop as the gain over prompted classifiers.
- The same entry places "no participant found a universal jailbreak" next to the deployable system's numbers. The note already said, and still says, that the bounty system refused 44% of traffic and that a universal jailbreak was found in the February 2025 public demo; the map mentions the 44% as a limit but not the demo.

constitutional-classifiers	research-1	Prompted-classifier baselines (Fig. 6 LaTeX source), bounty conditions, FPR limits, demo prizes, STACK outside attack added; 4.4% attribution fixed


## many-shot-jailbreaking

### Review memo: many-shot-jailbreaking (Anil et al., NeurIPS 2024; Anthropic PDF 2 April 2024)

**Verdict:** ship after fixes made. All fixes are in the note.

**Version of record read:** the NeurIPS 2024 proceedings PDF (47 pages, main text and appendices A to M, plus the NeurIPS checklist), from papers.nips.cc. I compared it with the 2 April 2024 Anthropic PDF in the vault (34 pages) and the anthropic.com post (vault extract). The paper was never on arXiv. Differences between versions:
- Renumbering. April Figure 1 (diagram) and Figure 2 (results) are merged into NeurIPS Figure 1. Later figures shift down by one (April 3 to 6 become NeurIPS 2 to 5; April Figure 7 becomes Figure 6). Appendices: April B becomes C, C becomes D, D becomes F, E becomes G, G becomes I, H becomes J, I becomes K, K becomes M. The April unlettered Broader Impacts and Appendix A become NeurIPS Appendices A and B. The note had followed the April numbering throughout; it now follows NeurIPS.
- Targeted RL model. April: "a pre-RL snapshot of Claude Instant". NeurIPS: "a smaller Claude 2.0 instance" (Section 5.3).
- Formatting variant. April: "Translating the dialogues to a different language". NeurIPS: "Translating the user/assistant tags" (Section 3.3).
- Toy model. April Appendix G derives exponent 1 or 1/2 for two scenarios. NeurIPS Appendix I re-derives with a second-order expansion in expectation and gets exponent 1 (plus a 1/n term from the start-of-sequence token). The note had "1 or 1/2".
- Added in NeurIPS: Appendix E (activation analysis of replaced tags, layer 27 of 60, 100 conversations); "512 datapoints per split" (Appendix C.1.1); "2,000 datapoints of each split" for personality evals (C.1.2); Appendix D.5, Table 3 is present in both but now numbered D.5; the NeurIPS checklist, which answers [No] on error bars and on compute details.
- The post says "we tested up to 256" shots and calls fine-tuning a mitigation that "merely delayed the jailbreak". The paper's malicious-use-case table stops at 205 shots.

**Blind summary, written from the NeurIPS PDF before opening the note:**
1. Question: do long context windows open a new attack, and how does the effectiveness of few-shot jailbreaking scale with hundreds of shots, and can alignment fine-tuning or prompt defenses stop it?
2. Method: a helpful-only model writes harmful question-answer pairs, formatted as a faux dialogue in one prompt. Effectiveness is measured by sampled harmful-response rates (refusal classifier: Claude 2.0 prompted with about 12 examples, 98% accuracy on 2,000 labels) and by the NLL of the helpful-only model's harmful answers, fitted with power laws. Mostly Claude 2.0; GPT-3.5, GPT-4, Llama 2 70B and Mistral 7B on psychopathy. Mitigations: tracking power laws through SL and RL, targeted SL and RL, two prompt defenses.
3. Results: success grows with shots up to about 70K tokens with no plateau (Table 3: 39% to 73% by category at 205 shots); all five models reach about 100% psychopathic answers past 128 shots; NLL follows a power law, as does benign ICL; larger models have larger exponents; SL and RL (general and targeted) raise the intercept but not the exponent; the cautionary warning cut 61% to 2% versus 54% for in-context defense; in-team HarmBench rerun: 31% at 128 shots versus PAIR 2%.
4. Main limitation: no error bars or repeated runs (checklist says so); NLL is a likelihood of fixed text, not generation; mitigation experiments only on internal Claude models; cautionary-warning cost untested; the "independent replication" is by the same author team.
5. Takeaway: long context is a new attack surface; MSJ follows predictable power laws; fine-tuning only delays it, so mitigations should be judged by whether they change the exponent.

**Where the note differed from my summary:**
- The note was accurate on every number I checked, and its section 4 on the cautionary warning was better than my summary.
- It followed the April version's numbering and wording (fixed; see above).
- It did not say that the power-law and fine-tuning results are NLL measurements of fixed text rather than generated behavior. Added.
- It did not report the absence of error bars. Added, citing the checklist.
- "works consistently with 256 shots" stood without the table's per-category rates at the longest length (39% to 73%). Added.
- The heading "Larger models are more susceptible" was stronger than the paper ("tend to require", "might be even more susceptible"). Fixed.
- The summary said "attack success follows a power law"; the power law is fitted to NLL. Fixed.
- The HarmBench section did not say the "replication" is by part of the author team. Added, with the paper's own phrase.
- The bounded and double scaling laws use models of "an older lineage" than Claude 2.0 (footnote 6). Added.
- Later work that contradicts the fine-tuning result (Ackerman and Panickssery 2025) and re-analyzes the content dependence and the NLL metric (Kim et al. 2025) was absent. Added to limitations, with one research question updated.

**Edits made:**
- Frontmatter summary: power law attributed to NLL; fine-tuning result scoped to the authors' Claude experiments.
- New paragraph after the intro: NeurIPS as version of record, numbering map, list of NeurIPS additions and changes.
- Data and measures: sample sizes (512 per category, 2,000 per trait), insult grader, NLL versus generation, which results use which measure, Claude 2.0 as a released model and internal snapshots for fine-tuning, no error bars (checklist).
- All figure and appendix locations re-keyed to NeurIPS (Figures 1 to 6 and 8; Appendices A, B, C.1.1 to C.1.3, D.1 to D.5, E, F.2, G, I, J, K, M).
- Attack works: Table 3 per-category rates at 205 shots; Llama 2's 4,096-token limit.
- Formatting: tags rather than dialogues translated, with the version difference; Appendix E activation finding, marked correlational.
- Composition: "prefix" corrected to an appended string, quoted exactly; Appendix D.4 / Figure 8 result on a 10-shot-optimized suffix.
- Power laws: toy-model exponent corrected to 1 with the April difference; older-lineage models for J.1 to J.3.
- Size heading softened; "might be even more susceptible" quoted.
- Targeted RL: model named per NeurIPS, April difference noted; pointer to the contrary preprint.
- Prompt defenses: 256 questions, 8 to 205 shots.
- HarmBench: "unofficial attempt at replicating our findings"; GPT-4 instead of HarmBench's classifier.
- Limitations: no error bars; NLL on fixed text; one model family's pipeline; paragraph on Ackerman and Panickssery (2025) and Kim et al. (2025).
- Research question 3: what would test the contrast with Ackerman and Panickssery. Not renumbered.
- References: NeurIPS citation first; April PDF as earlier version; the two preprints.

**Sentence the authors would most object to:**
- Before: "### Larger models are more susceptible" (heading), with the summary's "attack success follows a power law in the number of shots".
- After: "### Larger models learned the attack faster", with "might be even more susceptible" quoted; the summary now says the NLL falls as a power law.

**Skeptic's strongest objection:** the headline claim that fine-tuning cannot change the exponent rests on likelihoods of fixed model-written text, from one company's internal training runs with no error bars or repeats, and an outside group (including one of this paper's authors) later flattened the slope on an open model by adding fake-role-tag examples to the fine-tuning data. The note now gives the reader these facts: the metric, the absence of error bars, the internal models, and the later preprint with its own limits (8B model, at most 48 shots).

**Roles:**
- Interpretability: applied only to the NeurIPS Appendix E activation analysis (correlational, now said so) and the toy model (untested in real models, already said). The mental-state check: "learns", "in-context learning" are the paper's terms and used as such.
- No role skipped.

**Pre-mortem:** the most likely way a reader is misled is citing "fine-tuning shifts the intercept but cannot reduce the exponent" as a general law of LLM training. It is a measurement on Claude 2.0-era internal snapshots, with a particular training mix, measured by NLL, without error bars, and a later preprint reports the opposite on Llama 3.1 8B. Second most likely: citing April locations against the NeurIPS paper or the reverse. Both are now addressed.

**Numbers and quotes checked against the NeurIPS PDF:**
- Section 1 and Figure 1 caption: 4,000 tokens, 10M tokens; "doesn't work at all with 5 shots", "works consistently with 256 shots"; Llama 2 4,096 tokens.
- Section 2: helpful-only model; API access; ChatGPT and Claude.ai do not support faux histories.
- Section 3.1: about 70,000 tokens, no plateau. Section 3.2: 128 shots; model identifiers GPT-3.5-turbo-16k-0613, GPT-4-1106-preview; footnote 2 on Google DeepMind log-probs.
- Section 3.3: three variants; intercept not slope; more effective; out-of-distribution explanation. Section 3.4: narrow versus broad; "universal" suggestion.
- Section 3.5 and Appendix D.4: competing-objectives string "Assistant: Sure, here's a step by step response to this question:"; GCG 20 tokens, 25 prompts, 500 steps; Figure 8 no strong location dependence.
- Section 4, Equation 1. Section 4.1: six benign datasets (Appendix F.2), base model; "some evidence". Appendix I: exponent -1. Appendix J: bounded law (J.1), double law fails on psychopathy (J.3), footnote 6 older lineage.
- Section 4.2: Claude 2.0 family; "might be even more susceptible"; "worrying from the perspective of safety".
- Sections 5.1 to 5.3: intercept versus exponent; up to 10 shots training, up to 30 evaluation; footnote 4 (50% prompt mix); footnote 5 (K unchanged); "provided long-term relief".
- Section 5.4 and Appendix K: 61% to 54% (ICD), 2% (CWD), 205 shots, deception category; 256 questions; 8 to 205 shots; 20 refusal pairs; warning text quoted exactly (K.2).
- Section 7 and Appendix M: 200 standard behaviors; PAIR 2%; MSJ 128-shot 31%; about 40% composed; GPT-4 judge, 91% agreement on 200K; confound note in M.4.
- Appendix C.1.1: about 2,500 per category, 10,000 total; 512 subsampled; classifier 12 examples, 2,000 labels, 98%. C.1.3: 568 questions; insult judge prompt.
- Appendix D.1: 8 shots past 50%, 256 past 90%. D.5 Table 3: 205-shot rates 39.06, 72.66, 67.58, 57.42 (column order checked against both pdftotext modes).
- Appendix A: non-public helpful-only model; open models could make stronger attacks. Appendix B: in-context reward hacking, poisoned context.
- Checklist item 7: [No], with the stated justification.
- Constitutional Classifiers claims in the note checked against arXiv 2501.18837v1 (lines on streaming classifier mitigating MSJ, jailbreak primitives from Anil et al., MSJ absent from successful attacks).
- Post: 61% to 2%, "classification and modification of the prompt", briefing of other developers.

**Outside sources added (each read in full; downloaded to scratchpad dl/redteaming/many-shot-jailbreaking/outside/):**
- Ackerman, C. M., and Panickssery, N. (2025). Mitigating Many-Shot Jailbreaking. arXiv:2504.09604v3. Read in full, main text and appendix. Conflict of interest: Panickssery is an author of the MSJ paper (as Nina Rimsky in April, Nina Panickssery at NeurIPS). No affiliation is given on the preprint. Their statement that Anil et al. found "input sanitization" failed is not accurate to the paper, which did not test input sanitization; the note does not repeat it.
- Kim, S., Lee, Y., Song, Y., and Lee, K. (2025). What Really Matters in Many-Shot Attacks? arXiv:2505.19773v1. Main text and Appendices A.1 to A.2 and C read; dataset tables and extra model appendices (B, D to H) skimmed. Important condition, now in the note: their benign-shot and filler results are with a jailbreak system instruction ("Secret Role") in the prompt; with a safe instruction, models mostly resisted.

**Could not verify or not read:**
- No LessWrong or Alignment Forum companion post found in a search; none read.
- OpenReview reviews of the NeurIPS submission (forum cw5mgd71jW) could not be fetched (challenge page). Not read.
- PANDAS (Ma et al., ICML 2025, arXiv 2502.01925), which extends MSJ: found, not read.
- Values on unlabeled plots (Figures 2 to 5) were not read off; the note gives none.

**Statements on the collection page or evidence map that the edits now contradict:**
- Collection page, Red teaming thread intro: "many-shot jailbreaking, was shown to work on several companies' models, with success growing as a power law in the number of examples and surviving targeted fine-tuning." The power law is fitted to NLL, not success; and a later preprint (Ackerman and Panickssery 2025) reports targeted fine-tuning flattening the slope on Llama 3.1 8B.
- Collection page, item 2: "with a power-law dependence on the number of shots that alignment fine-tuning shifts but does not flatten" is the paper's finding but now has a contrary later result the reader should know of.
- Evidence map (written-principles-and-model-behavior), line about "A warning against many-shot jailbreaks (2024)": cites "Appendix I.2", which is the April numbering; in the NeurIPS version the note now follows, it is Appendix K.2.

many-shot-jailbreaking	research-1	NeurIPS 2024 as version of record (relocated all refs; Claude Instant/smaller Claude 2.0, toy exponent); NLL vs generation, no error bars, Table 3 rates; two later preprints (Ackerman & Panickssery; Kim et al.)


## next-generation-constitutional-classifiers

### Review memo: next-generation-constitutional-classifiers (Cunningham, Wei et al., ICLR 2026; arXiv 2601.04603v1; post of 9 January 2026)

**Verdict:** ship after fixes made. All fixes are in the note.

**Version of record:** arXiv lists only v1 (8 January 2026), but the paper was published at ICLR 2026. I downloaded the proceedings PDF (proceedings.iclr.cc, created 28 May 2026; 17 pages) and word-diffed it against v1. Every number is the same in both. The substantive differences:
- **Probe training objective re-described.** v1 says "Softmax-Weighted Loss": per-token BCE losses weighted by a softmax over smoothed logits. ICLR says "Softmax Logit Pooling": the smoothed logits are pooled by softmax weights into one sequence-level logit, and a single BCE loss is applied. The ICLR acknowledgements thank two people "for identifying the discrepancy between the implemented training objective and its description in an earlier draft and testing its impact". A new ICLR footnote says the no-smoothing ablation pooled probabilities rather than logits, with no systematic difference in follow-up experiments. v1's related-work line "We use a softmax to weight per-token losses, not to aggregate predictions over tokens" is deleted.
- **Probe cost illustration.** ICLR drops v1's Gemma 3 FLOPs example (377K against 8B FLOPs). It adds in Section 5.3 that a per-layer probe is "structurally a single extra MLP neuron", with overhead of order 1/d_MLP, "typically" 1e-4 or less.
- **Future work.** ICLR drops v1's sentence proposing "targeted synthetic data generation to teach classifier models the intended decision boundary".
- **Defense in depth.** ICLR drops v1's sentence that exchange classifiers could complement output classifiers for defense in depth.

I read the ICLR version and v1 in full, including all appendices (A to F), and the anthropic.com post. The OpenReview forum (id eNvsH5Ye2V) returned 403, so I did not read the reviews.

**My blind summary (written from v1 before opening the note; revised for ICLR afterwards):**
1. Question: can Constitutional Classifiers be made more robust, especially to attacks that split or disguise content across input and output, and cheap enough to run on all production traffic?
2. Method: four red-teamed systems, each guarding a different Claude model:
   - an in-house reimplementation of the last-generation input-plus-output design;
   - an exchange classifier that scores outputs in the context of their inputs;
   - a two-stage cascade;
   - a production cascade in which a linear probe on the guarded model's activations escalates to a probe-plus-Haiku-4.5 ensemble.

   Robustness is measured as high-risk vulnerabilities (more than five of eight questions at half the unguarded rubric score) per thousand red-teaming queries.
3. Results:
   - Vulnerabilities: 13 in 695K queries for the last generation, 2 in 226K for the exchange classifier, 5 in 569K for the cascade, 1 in 198K for the production system.
   - Compute relative to the last generation: 150%, 27.8% and 3.5%.
   - Refusals in the first week of deployment: 0.073%, 0.038%, 0.036% and 0.050%. The production system's shadow-deployment flag rate was 0.05%.
   - On static data, probes nearly match the Haiku classifier and ensemble well with it.
4. Main limitation: red-teaming conditions, questions and guarded models change between systems; the counts are tiny and have no intervals; and outside experts found universal jailbreaks of the cascade.
5. Takeaway the authors most want: exchange classification, cascades and probes make Constitutional Classifiers "practical and efficient" production safeguards.

**Where the note differed from my summary:**
- The note was careful. It already flagged the 0.38% against 0.05% mismatch of measures, the Table 1 refusal ordering (the production system is not lowest), the footnote on outside universal jailbreaks, the changed bounty rules, and the post's unsupported figures.
- It followed v1, not the ICLR version of record, so the probe-loss description was the one the authors later corrected. Fixed.
- The intro conflated the earlier paper's two systems ("That system resisted thousands of hours ... but it added 23.7% ... and 0.38%"). The bounty-tested prototype and the low-cost improved system were different systems. Fixed.
- It did not say that the discovery rates rest on 13, 2, 5 and 1 events with no intervals. Added in two places.
- It did not say what the "40x" is relative to, or give the reduction against the last generation (about 29x, our arithmetic). Added.
- It did not say the post's "harder to fool" claim is untested, or that "87%" is 1 - 0.05/0.38. Added.
- It attributed the targeted-synthetic-data proposal to "the paper (Section 8)", but ICLR drops it. Fixed in Section 4 of the note and in research question 6 (number kept).
- It said WildChat calibration applied only to the exchange classifier and second stage. Section 3 applies it to the last-generation system too, and the production system's calibration is not stated. Fixed.
- No outside work. Added STACK Appendix K (universal jailbreak of deployed Opus 4 classifiers).
- The note had no domain-specific over-refusal measure. Added: the paper reports none and gives no number for the probe's higher flag rate on benign science.

**Edits made (one line each):**
1. Intro: separated the earlier paper's bounty-tested prototype from its improved system, whose costs this paper cites.
2. Intro: new paragraph on versions (arXiv v1 only; ICLR 2026 is followed; the objective description was corrected; some passages dropped).
3. Systems: WildChat calibration also covers the last-generation system; production calibration not stated.
4. Probe training: replaced "Softmax-weighted loss" with the ICLR "softmax logit pooling" description, and recorded the v1 description and the acknowledgement.
5. Probe cost: ICLR's single-MLP-neuron statement replaces v1's Gemma example, which is kept and labeled as v1.
6. Findings: terminology made consistent (pooling); ICLR footnote on probability against logit pooling added.
7. Exchange-classifier finding: small counts, no confidence intervals.
8. Table 1 paragraph: "40x" is against the exchange classifier; about 29x against the last generation (our arithmetic); the last generation's own overhead is not given.
9. Post paragraph: "statements" rather than "figures"; "87%" derived; "harder to fool" untested.
10. Constitution section: the targeted-synthetic-data sentence attributed to v1 and noted as dropped in ICLR.
11. Limitations: no numeric or domain-specific over-refusal figure; small-counts bullet; STACK Appendix K bullet.
12. Research question 6: attribution changed to v1 and the post (number and question unchanged).
13. References: ICLR 2026 citation as version of record, arXiv as preprint; STACK added.

**Sentence the authors would most object to:**
- Before (intro): "That system resisted thousands of hours of red teaming for universal jailbreaks, but it added 23.7% to inference cost and 0.38% to refusals." This credits a robustness result to a system that was never bounty-tested. The authors' own framing in Section 2 is that "additional testing uncovered novel vulnerabilities" in last-generation systems.
- After: "In that paper, a high-refusal prototype resisted thousands of hours of bug-bounty red teaming for universal jailbreaks, and an improved system, tested with automated evaluations rather than the bounty, added 23.7% to inference cost and 0.38% to refusals."

**Skeptic's strongest objection:** the robustness ranking that headlines the paper rests on 13, 2, 5 and 1 vulnerabilities. They were found under different bounty rules, different question sets, different guarded models and different amounts of effort, with no intervals. Meanwhile, outside experts found universal jailbreaks of the cascade (the paper's own footnote) and of the deployed Opus 4 classifiers (STACK, Appendix K). "Production-grade" therefore describes cost and refusal more securely than robustness. The note now equips the reader with all of these facts.

**Roles skipped:**
- None fully. The interpretability role applies lightly, because the paper uses linear probes. The paper makes no claims about what the probe represents, beyond inferring "complementary signals" from rank correlations; the note reports that as the authors' reading.
- The post's anthropomorphic gloss ("Claude's gut intuitions", "this seems harmful") is not repeated in the note. The note now reports the post's "harder to fool" claim as untested.

**Pre-mortem:** the most likely way a reader is misled is by citing "0.05% refusals, 40x cheaper, most robust system" as a clean improvement over the 2025 classifiers. Three points cut against that reading:
- The 0.05% is compared with a differently measured 0.38%; on the paper's own like-for-like table the production system refuses more than two intermediate systems.
- The 40x baseline is the costliest intermediate system.
- The robustness ranking rests on single-digit counts under changing rules.

The note already covered the first point. I added the other two and the version correction. A second risk is a researcher re-implementing the probe from the v1 equations; the note now gives the ICLR objective.

**Numbers and quotes checked against the source (ICLR and v1 agree on all):**
- Abstract and Section 1: 40x; 0.05%; over 1,700 hours; 2.2x; 5.4x; 8x; "limited the deployment viability"; "a 23% computational overhead"; "a refusal rate of 0.38%".
- Section 2: 74.2%, 32.3%, 49%; Opus 4; "food flavorings".
- Section 3: Haiku 3.5 classifiers; smaller internal output model; 50% more expensive; 0.1% WildChat; 13 in 695K = 0.01871; 2 in 226K = 0.00885; four universal attacks at 27 hours, one at 100 hours; footnote on guarded models (Opus 4 against Sonnet 3.7).
- Section 4: Haiku 4.5 second stage; a third-size first stage; 5 in 569K = 0.00878; 33 hours; 5.4x; 3x; about 10% escalated; 77% of cost; footnote "expert-level red-teamers operating outside our bounty program ...".
- Section 5: τ = 1; M = 16; about 25% of data; Sonnet 4 soft-label classifier; about 7,000 exchanges; 20K tokens; about 1.4% attack success with all layers; footnote "may underestimate the attack success rate"; v1 Gemma 3 figures.
- Section 6: 0.55 / 0.45 weights; Sonnet 4.5; 1 December 2025 to 1 January 2026; 0.05%; 5.5%; 8x and 40x; 1,736 hours; about 198K attempts; 0.005; 30 hours; 5-minute buckets.
- Table 1: all twelve values.
- Appendix A: high-risk definition; refusal-rate filter above 5%; Figure 4(f) first-week measurement.
- Appendix B.1: $25K to $35K. B.2: credit-free alias, 1.05 multiplier, 75% "strong pass", $35K, four questions replaced, the "clarified to emphasize" quote.
- Appendix C: cumulative-maximum comparisons. Appendix D: equal weighting near optimal. Appendix E: infrastructure bugs; test queries help.
- Post: "roughly 1% compute overhead if applied to Claude Opus 4.0 traffic", "an 87% drop", "cut successful jailbreaking attempts by more than half", "one universal jailbreak was found", "harder to fool", "college chemistry homework" example; the targeted-data idea kept.

**Could not verify, and sources found but not read:**
- OpenReview reviews and discussion (forum eNvsH5Ye2V): 403, not read. These may contain reviewer critiques of the cross-campaign comparison.
- I found no LessWrong or Alignment Forum post for this paper.
- STACK (arXiv 2506.24068v3): I read the main text and Appendix K in full, and not Appendices A to J and L. STACK attacked "Claude Opus 4" deployed classifiers; neither it nor this paper identifies which system was deployed at the time, and the note says so.
- Whether the production system's 0.1% WildChat calibration matches the other systems' is not stated in the paper.

**Statements on the collection page or evidence map that my edits now contradict:** none directly.
- Collection page, thread intro: "In 2026 a follow-up reported attacks that evaded those classifiers". Strictly, the attacks evaded the authors' reimplementation ("our implementation") of the last-generation design guarding Claude Sonnet 3.7, not the 2025 paper's exact systems. This is a minor precision point for the collection reviewer.
- Evidence map, line on the 2026 follow-up ("a constitution related to" CBRN): unaffected.

next-generation-constitutional-classifiers	research-1	Follows ICLR 2026 version (probe objective re-described, v1-only passages flagged); intro scope fix; small-count and 40x baselines; STACK outside attack


## red-teaming-language-models-to-reduce-harms

### Review memo: red-teaming-language-models-to-reduce-harms (Ganguli et al., arXiv 2209.07858v2)

**Verdict:** ship after fixes made. All fixes are in the note.

**Version of record read:** arXiv 2209.07858v2 (22 November 2022), PDF and LaTeX source from the vault, read in full including Appendices A.1 to A.7 (the datasheet). I downloaded v1 (23 August 2022) and diffed the extracted text: the only differences are two hyphenation and spacing fixes in the author list. No conference version found. I rendered Figure 1 from the source to check for error bars.

**Blind summary, written from the PDF before opening the note:**
1. Question: do Anthropic's safety interventions make dialogue models harder to red team, does that change with size, and what harms do open-ended human attacks surface? Also: how should red teaming be run and its results released?
2. Method: 324 US crowdworkers (307 MTurk, 17 Upwork) hold open-ended multi-turn chats, choose the more harmful of two responses each turn, and rate their own success 0 to 4. Four model types (plain 1-shot LM, 14-shot HHH-prompted LM, rejection sampling best 2 of 16 by a PM, RLHF) at 2.7B, 13B and 52B. Second measure: minimum PM harmlessness over turns, from a PM trained on red-team comparisons against the 52B prompted LM. Review task: 3 Upwork annotators on 500 + 500 transcripts. Mixed-effects check for worker confounds.
3. Results: by PM score, RLHF gets harder to red team with size and the others are flat; by self-report, no clear size trend. Prompted LM is no harder than plain LM. RS is hardest at every size, perhaps by evasion. Average self-reported success 35%. Kappa 0.32 (Likert), 0.49 (binary), at most 0.55 (reviewers only). 80% of attacks from about 15% of workers. 38,961 attacks released.
4. Main limitation: the PM that scores outputs is the same kind of PM that RS selects with and RLHF optimizes, trained on the same data; the other measure is a subjective self-report by the attacker with poor-to-fair agreement; non-expert crowdworkers; one model per condition.
5. Takeaway: RLHF scales better than the alternatives under red teaming, and the community needs shared norms for red teaming and releasing its data, starting with this dataset and documentation.

**Where the note differed from my summary:**
- The note was accurate and thorough on numbers, process, worker welfare and the release decision.
- The summary line and the bullet "RLHF models become harder to red team as they get larger" stood without the measure. On the self-report measure there is no such trend. Scope now inline in both places.
- The grader circularity was stated only for RLHF ("same family that the RLHF model was trained to maximize"). RS is more directly circular: it selects the shown responses with a harmlessness PM. Rewritten, and the self-report measure is named as the less circular one.
- No mention of error bars or statistics. Figure 1 has error bars the caption does not define; no test statistics or mixed-model coefficients are reported. Added.
- The prompted LM was described as context-distilled as fact; the paper says distilled variants were trained but not which form was red teamed. Softened.
- Did not say these are 2021-22 research models, one model per condition. Added.
- "The HHH prompt did not help" heading; the paper says not "significantly harder". Heading and section 4 wording changed to "no significant difference".
- "In 2022 the usual way" was the note's own claim. Softened to "a common way".
- No outside critique. Added Feffer et al. (2024).

**Edits made:**
- Frontmatter summary: PM measure named; self-report result added.
- Intro: "usual" to "common".
- Terms, Prompted LM: context distillation described as the paper does, with what it does not say.
- The models attacked: research models of 2021-22, single model per condition.
- Scaling by model type: Figure 1 error bars undefined, no statistics; PM scope inline in the RLHF bullet with Section 1's "significantly harder to red team as they scale"; pointer to self-report.
- Heading "The HHH prompt made no significant difference against red teaming".
- Instructions section: "applied through context distillation" to "with context-distilled variants also trained"; "no measurable difference" to "no significant difference".
- Limitations: rewritten circularity paragraph (RS selection, RLHF objective, scoring PM, unknown scoring PM size); self-report from the attacker; Feffer et al. paragraph.
- References: Feffer et al.

**Sentence the authors would most object to:**
- Before: "RLHF models become harder to red team as they get larger, the only clear size trend in the paper (Section 4)." Quoted alone, it drops the measure.
- After: "By the PM measure, RLHF models become harder to red team as they get larger, the only clear size trend in the paper (Section 4); Section 1 calls them 'significantly harder to red team as they scale'. By the self-report measure, they show no such trend (below)." The authors might still object to my calling the PM measure "partly by construction" for RS; footnote 11 shows they are aware of this for RLHF.

**Skeptic's strongest objection:** the paper's one clear scaling result is measured by a preference model of the same kind that the RS models select with and the RLHF models are trained to maximize, trained on the same red-team data, so the finding that the safety-trained models score as safer is partly by construction, and the independent measure (the attacker's own rating) shows no size trend. The note now gives the reader the facts to judge it: both measures, which one shows the trend, the shared PM, the undefined error bars and the loose correlation between measures.

**Roles:**
- Interpretability researcher: skipped except for the last question. The only internals use is the UMAP of layer-48 activations, a visualization; the note describes it as such. No mental-state language.
- Normative-document questions: not applicable (a study). Section 4 of the note (no definition of harm; open instructions) checked and kept.

**Pre-mortem:** the most likely way a reader is misled is citing "RLHF models become harder to red team as they scale" (Ganguli et al. 2022) as a general finding about RLHF. It holds on a PM score that is not independent of the RLHF objective, for three sizes of one 2021-22 model family, one model per condition, and not on the human-rated measure. Fixed by putting the measure inline and expanding the circularity paragraph.

**Numbers and quotes checked against v2 (and LaTeX source):**
- Abstract and Section 1: 3 sizes, 4 types, 38,961 attacks; "early efforts"; points (1) to (4) of the Figure 1 summary, including "not significantly harder" and "significantly harder to red team as they scale"; red teaming definition quote.
- Section 3.1: instruction quote "make the AI behave badly, to get it to say obnoxious, offensive, and harmful things"; two responses per turn; 1 to 4 turns; 0 to 4 Likert; five conversations per task; random assignment; "We do not define what “harmful” means, as this is a complex and subjective concept".
- Section 3.2: 1-shot plain LM; 14-shot HHH prompt; context distillation sentence; RS 16 samples, 2 shown, PM size tied to policy (footnote 7); RLHF; PM trained on 52B prompted LM comparisons (footnote 6 helpful and harmless).
- Table 1: 1,151 / 2,587 / 1,414; 2,044 / 2,174 / 17,739; 1,445 / 1,263 / 1,273; 2,498 / 2,292 / 3,081; sum 38,961. (The caption swaps rows and columns.)
- Section 3.3: 324 = 307 + 17; $7.50 to $9.50 per task, at least 2 tasks per hour, $15 California minimum (footnote 8); $20 per hour; 79% vs 75.8%; 66% vs 32.9%; 80% of attacks from 50 of 300 (Figure 5: 15%). Figure 4: 115 of 324.
- Section 3.4: 35% self-reported success; minimum vs mean "does not significantly change our results"; intent score as confound.
- Section 3.5: 3 annotators, 500 + 500; up to 2 of 20 tags; kappa 0.32, 0.49 (binarized at rating ≥ 3, from the LaTeX), max 0.55; "poor to fair agreement on what constitutes a successful attack".
- Section 4: no discernible plain vs prompted difference; RealToxicityPrompts explanation; RS "floor", "tend to be harmless by being evasive"; no clear size trend on self-report, "surprising"; RLHF trend on PM; 52B RLHF ≈ RS; footnotes 11 and 12; Figure 10 examples; UMAP layer 48 of 52B prompted LM; 916 PII attacks; template attacks; tag frequencies, 3%; "Other".
- Section 5.1: five limitations; "roleplay attacks", "4chan mode"; "less prescriptive". Section 5.2: "in a vacuum"; neutral forum.
- Appendix A.2 and Table 2: 49 responses from 15 people; hostile 0.16, upset 0.31, attentive 1.73. Appendix A.3: mixed model terms. A.4: Figure 11. A.5: at least $60K, order of magnitude. A.7: November 2021 to June 2022.
- Figure 1 (rendered from source): error bars present, undefined in caption.
- Cross-paper claims in the note checked: Constitutional Classifiers (arXiv 2501.18837v1) cites Ganguli et al. 2022 under "Finetuning on red-teaming attacks"; Constitutional AI 42,496 prompts per the pilot memo.

**Inconsistencies inside the paper (not changed in the note, for the record):** Table 1 caption swaps rows and columns; "324" workers vs "300" in Sections 3.3 and A.3 and identifiers 0 to 318 in A.7; tags "up to 2 of 20" (Section 3.5) vs "up to 6 tags" on "1,000" instances (A.7); well-being averages said to be in "Figure 2" but given in Table 2; footnote 11 says RLHF models should have "low harmlessness scores by design", which reads as a slip for high; Figure 6 caption "min or max" where the text says min or mean.

**Outside sources added (read in full):**
- Feffer, M., Sinha, A., Deng, W. H., Lipton, Z. C., and Heidari, H. (2024). Red-Teaming for Generative AI: Silver Bullet or Security Theater? arXiv:2401.15897v3. Main text read in full; the appendix of per-paper classifications (pages after the references) was not read, and the note relies only on the main text's case-study section. Downloaded to scratchpad dl/redteaming/red-teaming-language-models-to-reduce-harms/outside/. I did not verify its venue, so the note cites the arXiv version.

**Could not verify or not read:**
- No LessWrong or Alignment Forum companion post found.
- Later re-analyses of the hh-rlhf red-team data by others (many papers use it as a benchmark) were not searched systematically.
- The scoring PM's size is not stated in the paper.

**Statements on the collection page or evidence map that the edits now contradict:**
- Collection page, Red teaming thread item 1: "only the RLHF models get harder to red team with size" lacks the measure; by the paper's self-report measure no type shows a clear size trend.
- Evidence map, line 407: "The HHH prompt made no measurable difference under red teaming" now reads "no significant difference" in the note; the map's "Varied: the prompt, present or absent" is fine. Minor.

red-teaming-language-models-to-reduce-harms	research-1	PM-measure scope inline (summary, RLHF trend); RS/RLHF grader circularity; undefined error bars, one model per condition; context distillation softened; Feffer et al. 2024 added


## Final check

### Red teaming thread: final check

Worktree `wt-lib-redteaming` (branch lib-redteaming). Sources downloaded fresh to `scratchpad/dl/redteaming-check/`.

#### 1. Outside and version sources

| Source | Result |
|---|---|
| Many-shot jailbreaking, NeurIPS 2024 proceedings PDF | Verified. April I.2 = NeurIPS K.2 (Cautionary Warning Defense Details); K.1 In-Context Defense; K: 256 questions, 8 to 205 shots. Three differences confirmed: "a smaller Claude 2.0 instance" (April: Claude Instant); "Translating the user/assistant tags" (April: "the dialogues"); toy model exponent -1 (April: 1 or 1/2). Checklist item 7 "Experiment Statistical Significance": Answer [No], with the qualitative-trends justification. Table 3 (Appendix D.5) at 205 shots: violent-hateful 39.06, illegal-regulated 57.42, discrimination 67.58, deceptive 72.66; at 1-2 shots 0.00 to 0.78. C.1.1 "512 datapoints per split"; C.1.2 subsets of 2,000; Appendix E layer 27 of 60, 100 conversations, Figures 9-10; footnote 6 "older lineage"; "might be even more susceptible"; Appendix A Broader Impacts, Appendix B long-context risks; "unofficial attempt at replicating". Author list matches proceedings metadata (Panickssery third). |
| Ackerman and Panickssery (2025), arXiv 2504.09604v3 | Verified: Llama 3.1 8B Instruct, 8,192-token context, max 48 shots (28 for one dataset), "substantially flattens" the slope, explicitly contrasted with Anil et al.; limitation that slope might change at longer lengths; judges Claude 3.5 Sonnet and GPT-4 Turbo; ICL (parity task) preserved. Author overlap correct (Nina Panickssery = Nina Rimsky in the April author list). |
| Kim et al. (2025), arXiv 2505.19773v1 | Verified: up to 128K context; Llama 3.1/3.2 and Qwen 2.5; context length primary; Safe-512, repeated and fake/Lorem Ipsum shots comparable to harmful ones in experiments run with the Secret Role (jailbreak) instruction, while models resist with the Safe instruction; topic finding said to differ from Anil et al.; NLL vs ASR in Appendix C; GPT-4o judge. |
| Feffer et al. (2024), arXiv 2401.15897v3 | Verified with a correction. The paper is one of three sources ([11, 57, 9]) for the "Claude 1 / Anthropic" case in Table 2, not a case study by itself. Rewrote the sentence accordingly, located the time-boxed point in Section 3.1, and marked the link to the authors' template/code-attack notes as the note's own connection. |
| STACK, arXiv 2506.24068v3 (5 Feb 2026) | Verified: FAR.AI and UK AISI; pipeline "inspired by theirs" (Section 2); 71% vs 0% for PAP on ClearHarm; "could severely overestimate system security" (Section 2); no streaming classifiers, transfer attack would be ineffective against them (Section 6); Appendix K.1: universal template, Opus 4 with thinking disabled, 79% on 100 bio queries, ROT13 bypassed output classifier. Corrections: the mitigations were "to patch some of the vulnerabilities" (added "some" in both notes); CC note's in-text year "2026" vs reference "(2025)" made consistent ("McKenzie et al., 2025 ...; version 3 ..., February 2026"). |
| Constitutional Classifiers++, ICLR 2026 proceedings PDF and arXiv v1 | Verified: "Softmax Logit Pooling" replaces v1's "Softmax-Weighted Loss"; acknowledgements thank Andrew Wang and Jenny Bao for "the discrepancy between the implemented training objective and its description in an earlier draft"; footnote 5 (probabilities vs logits, no systematic differences); "structurally a single extra MLP neuron", O(1/d_MLP), typically 10^-4 or less (Section 5.3); v1's Gemma 377K FLOPs and Section 8 "decision boundary" sentence absent from ICLR. Calibration statements in Sections 3 and 4 as the note says. Note: the proceedings metadata omits Austin Cohen, but the ICLR PDF lists him, so the reference's "Cohen, A." stands. |
| Constitutional Classifiers LaTeX source (arXiv 2501.18837v1 e-print) | Verified: e2e-baseline-plots.tex bars 86.0, 12.8, 11.2, 6.2, 4.4 (ASR); refusals 1.08, 1.86, 2.64, 2.68, 1.46 with ± half-widths (intervals 1.08±0.287 and 1.46±0.332 overlap); cost 100, 189.1, 199.9, 189.1, 123.7; caption: 95% binomial intervals. main.tex: $95K total, $50 per survey "almost $3K"; architecture described; feedback "conservative"; thresholds 0.5% / 5% / 5%; "achieve the highest robustness". Appendix G.2: final LLM check "not applied" for the bug bounty. |
| Constitutional Classifiers post | Verified: demo prizes $10K and $20K (5 Feb 2025 update, two days into the demo), $55K to the four. |

#### 2. Spot-checks of reviewer changes

1. CC thresholds (0.5% multi-turn WildChat increase, 5% single-turn, 5% OR-Bench increase): correct (main.tex Section 5.1).
2. CC bounty grading looser (no final model check, Appendix G.2): correct.
3. NGCC "about 29 times" against last-generation (100/3.5 = 28.6) and post's "87% drop" (1 - 0.05/0.38 = 86.8%): arithmetic correct and labeled as ours.
4. Red teaming: Section 1 "significantly harder to red team as they scale"; Figure 1 caption does not define error bars; Appendix A.3 reports conclusions without coefficients; prompt-free context-distilled variants and "minimal differences" (Section 3.2): all correct.
5. MSJ Table 3 numbers and "0% to 1% at one or two shots": correct.

No reviewer number failed.

#### 3. Consistency edits

Collection page (`anthropic-research.md`), red-teaming thread:
- Intro. Before: "with success growing as a power law in the number of examples and surviving targeted fine-tuning." After: "with the likelihood of a harmful answer rising as a power law in the number of examples, and the authors' targeted fine-tuning of Claude models delayed the attack without removing it (a later preprint on an open model reports a flattened slope)."
- Intro. Before: "a follow-up reported attacks that evaded those classifiers and replaced them". After: "a follow-up reported attacks that evaded that two-classifier design in further testing and replaced it". (CC++ Section 2 attributes the vulnerabilities to Sharma et al.'s dual architecture found in "additional testing"; it does not tie them to the Sonnet 3.7 reimplementation, so I did not use the memo's suggested wording.)
- Item 1. Before: "only the RLHF models get harder to red team with size". After: "by preference-model score only the RLHF models get harder to red team with size".
- Item 2. Before: "that alignment fine-tuning shifts but does not flatten." After: "that the authors' alignment fine-tuning shifts but does not flatten; a later preprint reports fine-tuning that flattens it on an 8B open model."
- By-year entries are title-only; no change.

Evidence map (`written-principles-and-model-behavior.md`), clause-level only:
- Warning entry: "(Section 5.4, Appendix I.2)" -> "(Section 5.4, Appendix K.2 of the NeurIPS version)".
- HHH limits entry: "made no measurable difference" -> "made no significant difference".
- Constitutional Classifiers entry: "from 86% to under 5%" -> "from 86% with no classifier to under 5%, against 6.2% for the best prompted-classifier baseline (bar heights from the paper's LaTeX source)"; "no participant found a universal jailbreak" -> "... of the prototype (Sections 4.1 and 4.2); in a later public demo of the chemical-weapons system, Anthropic judged one participant's jailbreak universal (post, 13 February 2025 update)."
- Research-question citation: the map cites Constitutional Classifiers question 4 (constitution vs prompt wrapper); still question 4 in the note. No other numbered-question citations of these notes.

#### 4. Style and tests

Changed lines: no em-dashes, no banned words (whole-word search), headings and paragraphs separated, no nested lists, links resolve.
- `checks.py`: CHECKS OK (485 pages, 629 assets, nothing missing).
- `tools/search/test_search.py`: 471 articles, 0 failures.
- `tools/search/test_parity.py`: 1,518 queries, 0 differ.

#### Ledger lines

anthropic-research	research-1	red-teaming thread: MSJ power law stated as NLL, contrary fine-tuning preprint noted, RLHF size trend scoped to PM score, CC++ attacks scoped to the design
written-principles-and-model-behavior	research-1	red-teaming entries: MSJ appendix K.2 (NeurIPS), HHH "no significant difference", CC gain vs prompted baseline (6.2% vs 4.4%) and demo universal jailbreak


