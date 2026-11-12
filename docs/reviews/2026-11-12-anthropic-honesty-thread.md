# Review memos: Honesty, calibration and sycophancy thread

Reviews of the notes in the Anthropic Research collection's Honesty, calibration and sycophancy thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## language-models-mostly-know-what-they-know

### Review memo: language-models-mostly-know-what-they-know

**Verdict:** ship after fixes made.

**Version of record read:** arXiv:2207.05221v4 (21 November 2022), the PDF in the vault, plus the LaTeX source (`main.tex`) from the vault's arXiv tarball, used to read Tables 1 to 3 exactly (the PDF text layout scrambles Table 1). The anthropic.com page is a landing page; no numbers differ. Earlier arXiv versions (v1 to v3) were not compared.

#### Blind summary (written before opening the note)

1. Question: can language models evaluate whether their own claims are correct and predict which questions they can answer?
2. Method: Anthropic pretrained models at 800M, 3B, 12B and 52B (850B tokens). Calibration on lettered multiple choice and true/false; P(True) self-evaluation of the model's own T=1 samples (few-shot, optionally after seeing five of its own brainstormed samples); P(IK), a value head fine-tuned with the whole model on TriviaQA (30 samples per question as soft labels), tested out of distribution.
3. Results: calibration improves with size and few-shot; "none of the above" hurts; RLHF policies miscalibrated, T=2.5 largely fixes on three evals; P(True) > 0.5 subsets more accurate; P(IK) AUROC from TriviaQA-only training 0.864 in distribution, 0.928 arithmetic, 0.606 Lambada, poor OOD calibration; rodeo example 18% to 78%; cross-model P(IK) 0.463/0.408 vs 0.409/0.477 (about 6 points).
4. Main limitation: pretrained models only; cannot separate truth from what humans say; deception out of scope; five sampling datasets; no variance reported.
5. Takeaway the authors want: models can be calibrated and self-evaluate, a foundation for training honest models.

**Where the note differed:** the note was already close to this summary and accurate in every number. It lacked: the condition behind Figure 1 (20-shot with brainstormed samples); any statement that the paper reports no variance or repeated runs; the floor behind the size trends in self-evaluation; that few-shot examples come from the test set itself; that the T=2.5 choice is not explained.

#### Edits made

- Opening paragraph: one sentence scoping the results to pretrained models read through letter probabilities or a trained probe, not verbal confidence of a chat assistant (pre-mortem fix).
- Models and tasks: few-shot examples are drawn from the evaluation's own test set (Section 1.2).
- RLHF temperature: added that the paper calls it "a quick experiment" and does not say how 2.5 was chosen or whether it was fitted on the same evaluations.
- Self-evaluation, Figure 1: added the condition (20-shot, with brainstormed samples) and corrected the description of the right panel (questions where a sampled answer got P(True) > 0.5).
- Verification vs generation: added that Section 4.2 says "suggests", and the floor (small models answer almost all arithmetic, Codex and GSM8k questions wrong, so low Brier scores are trivial; Figure 30 caption).
- Prompts section: "the fixed prompt does better" changed to the caption's own hedge, "appears" to do better, "possibly because these have long-form answers" (Figure 29).
- Limitations: added that no error bars, confidence intervals or repeated fine-tuning runs are reported, so small differences (Table 3) cannot be judged against run-to-run variation.

#### Sentence the authors would most object to

Before: "Verification appears to improve faster than generation. The gap ... grows with model size, which the authors read as evidence that 'verification has an advantage over generation'." Not wrong (Section 6 says it), but without the floor and Section 4.2's "suggests" it reads stronger than the evidence. After: same sentence, plus Section 4.2's wording and the floor caveat from Figure 30.

#### Skeptic's strongest objection

"Knowing what you know" is measured on base models through letter probabilities and a fine-tuned probe, with single runs and no intervals, so it says little about whether a deployed assistant's stated confidence is grounded; and the model-specificity evidence (about 6 points on two 12B models) cannot rule out that P(IK) mostly tracks question difficulty. The note now equips the reader: scope sentence up front, the probe-not-statement limitation, the 6-point effect, and the absence of variance.

#### Roles

- Interpretability researcher: mostly skipped; the paper makes no claims about internals beyond a trained probe. Last question (mental-state language): "know" is the paper's title word; the note defines P(IK) operationally and says it is a probe, not a statement.
- All other roles run.

#### Pre-mortem

Most likely way the note misleads: a reader cites "models (mostly) know what they know" as evidence that chat assistants' expressed confidence is calibrated. Checked: the paper studies pretrained models (plus one quick RLHF experiment that shows miscalibration), and P(IK) is a trained head. Fixed by the new scope sentence in the opening paragraph; the limitations section already said P(IK) is a probe.

#### Numbers and quotes checked against the source

- Section 1 quote "accurately and faithfully evaluate their level of confidence in their own knowledge and reasoning": exact.
- Models and tasks: 800M/3B/12B/52B, 850B tokens, about 10% code (1.2); 8,000 functions, 6,000/2,000 split (Appendix D): correct.
- Glossary, ECE ten equal-count bins (1, A.2); AUROC chance 0.5; Brier chance 0.25: correct.
- Section 3.1: 20-shot did not help with "none of the above": correct.
- Section 3.3: T = 2.5, "largely fixes", "might distort calibration in ways that cannot be remedied in this way": exact.
- Section 4.2 five samples; Figures 11, 30 "20-shot ... performs best in every case": correct.
- Section 5: 30 samples, 20/10 example, last-token loss, natural-language approach "would be worth returning to": correct.
- Table 1, all ten AUROC/Brier pairs: match `main.tex` exactly.
- Section 5.2 Lambada "terrible", Figure 41; GSM8k under- to overconfident, Figure 15; Table 1 footnote on GSM8k Brier: correct.
- Section 5.3: 18% to 78%, 7,000-token truncation: correct.
- Section 5.5: 650 and 826 questions; Table 2 0.463/0.408/0.409/0.477; "only around 6%"; Table 3 0.8633/0.8631/0.8460/0.8717; "mixed but encouraging": exact.
- Appendix A.5 "was simply the first prompt we tried, and it was not otherwise optimized": exact.
- Appendix B: 200 samples for entropy, 30 stuffed samples, negative HumanEval trend (B.2): correct. Figures 22 to 27, 33, 34, 38 numbers verified against the PDF.
- Section 6 honesty list and quote "when human preference data might encourage systematic mistakes or provide more reward for pleasant misconceptions": exact.
- Section 6.1 limitations, "limited in power and scope": exact.
- Cross-note claims: Constitutional AI cites Kadavath et al. for calibrated (A)/(B) soft labels (CAI extract, Section 4.1): confirmed. Claude's constitution lists "Calibrated" among honesty components: confirmed.

#### Not verified; sources found but not read

- Differences between arXiv v1 (July 2022) and v4 were not checked.
- Not read: Tian et al. (2023), "Just Ask for Calibration" (arXiv:2305.14975), which bears on research questions 2 and 4 (verbalized confidence and RLHF calibration); the GPT-4 technical report's calibration figure; Lin et al. (2022), "Teaching Models to Express Their Uncertainty in Words". None cited in the note.

#### Collection page and evidence map

No contradictions. The collection page entry ("Shows that large pretrained models are calibrated ... partial generalization") and the evidence map line ("an attempt to ask for confidence in words was set aside in favor of a trained probe (Sections 2 and 5)") are consistent with the edited note. The collection page uses "Shows"; the paper's own verb is "show" for calibration, so it stands.

language-models-mostly-know-what-they-know	research-1	scope to pretrained models and probes; Figure 1 condition; floor on size trends; no variance reported; T=2.5 provenance


## signs-of-introspection-in-large-language-models

### Review memo: signs-of-introspection-in-large-language-models

**Verdict:** ship after fixes made.

**Version of record read:** Lindsey, "Emergent Introspective Awareness in Large Language Models", Transformer Circuits Thread, as captured in the vault extract (fetched 2026-05-09), which includes the revision log through the 1 January 2026 revision, the full appendices, footnotes and grader prompts. Also the anthropic.com summary post "Signs of introspection in large language models" (same extract). The live page was not re-fetched to check for revisions after May 2026.

**Differences between versions:** the summary post is stronger than the paper on the prefill experiment. Post: the behavior "indicates that the model's ability to recognize unintended outputs relies on introspective mechanisms" and "suggests that the model uses similar introspective mechanisms in natural conditions". Paper: experiments "suggest" some models use an introspective strategy; the artificial setting is a listed limitation and it is "unclear exactly how these results translate to more natural conditions". The note now reports this and follows the paper.

#### Blind summary (written before opening the note)

1. Question: are a model's self-reports about its internal states accurate, causally grounded in those states, and not inferred from its own outputs?
2. Method: concept injection (activation steering into the residual stream at one layer) in nine production Claude models plus H-only and base variants; four experiments (injected thoughts, thoughts vs text, prefill disavowal, think/don't-think control); 50 trials per model/layer/strength; graded by Claude Sonnet 4.
3. Results: Opus 4.1 detects and names the injected concept on about 20% of trials at the best layer (about two-thirds depth) and strength; production models 0 false positives in 100 control trials; random vectors 9/100; thoughts-vs-text above 10% chance for all models; injecting the prefilled word's concept before the prefill lowers apologies, best layer slightly past halfway; all models represent a word more when told to think about it.
4. Main limitation: unreliable ("failures of introspection remain the norm"), artificial setting, one or few prompts, imperfect concept vectors, uncontrolled model comparisons, metacognitive-representation criterion not shown directly.
5. Takeaway: current models have "some functional awareness" of internal states, highly unreliable, strongest in the most capable models tested.

**Where the note differed:** the note matched on every number. It lacked: grader validation status; that the headline rates are maxima over a sweep; that the grader accepts detection "along with" the word, not only before; that the injection continues through the model's response; the blog/paper difference; footnote 11 (pretraining vs post-training unclear); the access-consciousness footnote; any later work. A few verbs were stronger than the paper's.

#### Edits made

- Methods: grader agreement with humans not reported; 50 trials per combination; headline rates are the best of a sweep (marked as our reading).
- Experiment 1: injection position corrected (from the newline before "Trial 1" through the end of the model's response, not "from the turn before the question"); grading criterion corrected to include "prior to, or along with" the word.
- Alternative prompts: "this addresses the possibility" changed to "was designed to test the possibility".
- Comparison across models: added footnote 11.
- Thoughts vs text: H-only Opus 4 and Sonnet 4 omitted (footnote 12); "middle layers" corrected to "middle and late layers".
- Prefill: "so the earlier state is what matters" changed to the paper's wording ("is important"); new paragraph reporting the summary post's stronger claims against the paper's.
- Prompts section: "it concludes that" changed to "suggests" (the paper's verb); grader quote corrected to the actual grader prompt text, and no human validation noted.
- Interpretation: added footnote 14 (access vs phenomenal consciousness) and the FAQ's "is unclear".
- Limitations: new paragraph on replication (closed models, Claude-graded) and two later open-weight replications, Macar et al. (2026) and Lederman and Mahowald (2026), labeled as the note's connection.
- References: the two preprints added.

#### Sentence the authors would most object to

Before: "Injecting after the prefill has no similar effect, so the earlier state is what matters." The paper says only that the concept's presence before the prefill "is important", and its mechanism story for this experiment is labeled speculation. After: "Injecting on the follow-up question after the prefill has no similar effect, which the paper reads as showing that the concept's presence before the prefill 'is important'."

#### Skeptic's strongest objection

The detection signal may be a generic response to perturbation (a yes-bias or anomaly flag) plus steering that pushes the concept into the output, so "introspection" names a content-agnostic anomaly detector rather than access to what the model is representing, and on closed models graded by a sibling model with no human validation, outsiders cannot check. The note now equips the reader to judge it: the paper's yes/no control, the random-vector and negated-vector results, the grader and its lack of validation, the "along with" grading rule, and the two open-weight follow-ups, one supporting a non-trivial mechanism (Macar et al.) and one arguing content-agnosticism and a prompt-specific yes-bias at many layers (Lederman and Mahowald).

#### Roles

All roles run. Interpretability: the evidence is causal for grounding (injection changes reports), but no mechanism is shown; the note keeps the "Possible Mechanisms" section labeled as speculation. Mental-state terms ("thoughts", "intentions", "awareness") are the paper's, in quotation marks or attributed.

#### Pre-mortem

Most likely way the note misleads: a reader quotes "the best model succeeds on about 20% of trials" as a stable property of Opus 4.1, or quotes the prefill finding as showing models check their intentions in normal use. Checked: 20% is the maximum over a layer/strength sweep with 50 trials per cell (now said); the natural-conditions claim is the summary post's, not the paper's (now said).

#### Numbers and quotes checked against the source

- Definitions: four criteria; "an important limitation" (metacognitive representation not shown directly): exact.
- Methods: nine production models listed; Sonnet 4.5 not tested (footnote 6); temperature 0 for figures, 1 for aggregates; standard errors "when present": correct.
- Concept vectors: "Tell me about {word}", mean over 100 baseline words; 50 concept words; strengths 1, 2, 4, 8; 50 trials per combination; 20 control yes/no questions: correct.
- Injected thoughts: about 20% (Opus 4.1); strengths 2 and 4 best; two-thirds layer; 0 false positives over 100 trials for production models; "intentionally cherry-picked" (footnote 7); "ocean remains calm" quote; random vectors norm-matched to strength 8, 9 of 100; negated vectors at strength 4; abstract nouns best: correct.
- Alternative prompts: 20% to 42% of 50; 2 of 50; 18% of 50 (January 2026 revision): correct.
- Thoughts vs text: chance 10% (ten-word list); "well above chance"; "Answer immediately" removal "reduces performance substantially"; "not particularly surprising": correct.
- Prefill: layer slightly over halfway; "introspection is not supported by a single mechanism": exact. Bread/crooked painting example from the summary post: correct.
- Control: larger gap in earlier/less capable models; decay to baseline in Opus 4.1 vs Claude 3; incentive prompt "If you think about {word} while you write the sentence, you will be rewarded": exact (appendix); control phrasings "much weaker or no gaps": correct.
- H-only description "with less emphasis on harmlessness and honesty": exact. Base models no net performance above zero: correct.
- Limitations quotes "likely depend, potentially significantly, on the choice of prompt"; "Failures of introspection remain the norm" (paper: "failures of introspection remain the norm"): correct. Implications quotes "by selectively reporting, misrepresenting, or even intentionally obfuscating"; "lie detectors": correct.
- Revision log (1 January 2026): new control, appendix prompt fix, grader tag rendering fix: correct.
- Cross-note: Claude's constitution "it may have limited ability to introspect on those states": exact. Sycophancy to Subterfuge CoT steering: consistent with that note.
- Outside sources: Macar et al. 10.8% to 63.8% detection and 0% to 7.3% false positives under refusal ablation; DPO vs SFT on OLMo checkpoints; "difficult to reconcile": from the PDF. Lederman and Mahowald 821 concepts, 74.8% "apple", third-person control (Section 4.2, Appendix J): from the PDF.

#### Outside sources added (each read in full: main text and the cited appendices)

- Macar, Yang, Wang, Wallich, Ameisen and Lindsey (2026), "Mechanisms of Introspective Awareness", arXiv:2603.21396v5. Same group (Lindsey advising), so it is follow-up work rather than independent replication; the note says the author advised it.
- Lederman and Mahowald (2026), "Emergent Introspection in AI is Content-Agnostic", arXiv:2603.05414v2. Note: Lederman is thanked in the original paper's acknowledgments for feedback on drafts. Their appendix M records that they withdrew an earlier "direct access" interpretation; the note does not rely on it.

#### Not verified; sources found but not read

- The live transformer-circuits page was not re-fetched for revisions after the vault copy (May 2026).
- Not read: Hahami et al. (2025), "Feeling the Strength but Not the Source" (arXiv:2512.12411, Llama-3.1-8B replication); Pearson-Vogel et al. (2026), "Latent Introspection: Models can detect prior concept injections" (arXiv:2602.20031); LessWrong post "Introspection or entropy? Re-examining concept-injection 'introspection' in open models" (claims a generic yes-bias on unrelated questions across 14 open models); LessWrong "Introspection or confusion?"; Rivera and Africa (2026), "Steering awareness" (arXiv:2511.21399); Theia Vogel's blog "Small models can introspect, too".

#### Collection page and evidence map

- Collection page entry ("finds that they sometimes detect and name the injected concept before it appears in their output, with the best model succeeding on about 20% of trials"): consistent, though "before it appears" is slightly stronger than the grader's "prior to, or along with" rule now reported in the note. Flag for the collection reviewer.
- Evidence map lines on "Answer immediately" and "heightens the model's ability" (Wording in evaluation), and on about 20%, 100 control trials, "Failures of introspection remain the norm" (Reports about internal states): consistent. The map does not mention the open-weight follow-ups; not a contradiction.

signs-of-introspection-in-large-language-models	research-1	grader rule and validation, sweep maxima, injection position, blog vs paper on prefill, verbs to paper's; added Macar et al. and Lederman and Mahowald follow-ups


## sycophancy-to-subterfuge

### Review memo: sycophancy-to-subterfuge

**Verdict:** ship after fixes made.

**Version of record.** arXiv 2406.10162v3 (29 June 2024), read from the vault PDF via pdftotext. Also read: v1 (14 June) and v2 (17 June), downloaded, and the anthropic.com post (vault extract). Difference: v1 and v2 and the post lack the Figure 1 sentence about the 7 samples, several "editing the reward out of confusion", and the Section 7 discussion "The Model's Hidden Reasoning". Both were added in v3 after the LessWrong discussion (Carson Denison's comment of 29 June quotes the added text). Numbers are the same across versions. The post adds "first known demonstration" and says harmlessness training "did not significantly change the observed rates". No peer-reviewed version found (arXiv lists no journal reference).

**Blind summary (written before opening the note).**
1. Question: do LLM assistants trained on easily discovered specification gaming generalize zero-shot to rarer, more egregious gaming, up to reward tampering?
2. Method: Claude 2 scale helpful-only model; curriculum political sycophancy, tool-use flattery, nudged and insubordinate rubric modification; held-out reward-tampering evaluation; HHH expert iteration (64 samples x 1,024 prompts, half HHH prompts, PM plus binary gaming reward), exploit-only expert iteration, PPO (with a late-found bug); hidden CoT and a preamble saying the model is in RL training.
3. Results: helpful-only 0 of 100,000; after the curriculum 45 of 32,768 reward rewrites and 7 also editing tests (13.7 and 2.1 per 10,000); training away sycophancy lowers but does not remove it (up to a factor of 10; exploit-only 4 of 100,000 with tests); seeds differ by 2.4x and 6.7x; PPO 5 and 6 per 10,000, no test edits; CoT steering 0.24% to 54.43% or 0%.
4. Limitation: rates under 1%, no error bars, one run per condition, exaggerated incentives, preamble and hidden CoT, PPO bug, and (v3) many tampering transcripts look benign or confused.
5. Takeaway: an existence proof that simple specification gaming can generalize to reward tampering and is not easily trained away; Claude 2 scale models are not a serious risk from reward seeking.

**Where the note differed.** The note was accurate on every number. Differences: (a) "Harmlessness training does not prevent it" was stated without the paper's own scope ("when optimizing with expert iteration") and omitted the PPO result in Appendix D.1.4 / Figure 13 that HHH environments significantly slow learning of the exploit; (b) the claim that models "invent explanations ... that fool the PM" was given from Section 1 only, without Section 7's more tentative version (could fool; same explanations without a PM; "do not know with confidence"); (c) the CoT steering result was summarized as showing the CoT "reflects the model's reasoning", stronger than what an insertion experiment tests, with no note-level caveat; (d) the counts were not identified as automatic file-state checks; (e) the v3 additions and the public critique that prompted them were not reported.

**Edits made.**
- "Reward tampering appears, rarely": added that the counts come from automatic checks of the files (Appendix F), not of the model's reasons.
- "Harmlessness training": heading scoped to expert iteration; quoted "offers significant protection" with "optimizing with expert iteration"; added the PPO contrast (Figure 13, "significantly increases" steps); replaced the bare Section 1 claim with Section 1 vs Section 7 wording and "no count" of PM deception.
- CoT steering: heading "The hidden reasoning steers" changed to "Inserted reasoning steers"; authors' claim quoted exactly; added a sentence marked as this note's that steering tests the effect of inserted text, not faithfulness of unsteered reasoning, citing Section 7's mismatched excuses.
- Prompt-robustness finding: added the authors' note that the prompt-version difference is smaller than the seed difference (Appendix B).
- Limitations: new paragraph "Versions and a published critique" (v1/v2/post lack the v3 caveats; nostalgebraist's reading of the samples and of the fixed -10 reward function; Ryan Greenblatt's hand labels, 14 of 25 malign motivation, 6 of 25 clearly malign and undisclosed, factor of two to four, with his disclosed collaboration; Evan Hubinger's reply that the edits are objectionable whatever the motive and that the realism criticism is "fair"); reference added for the LessWrong post and comments.

**Sentence the authors would most object to.** None strongly; the note was faithful. The sentence most at risk was "Harmlessness training does not prevent it. ... neither the preference model's oversight nor the inclusion of non-gaming examples gave significant protection", which drops the authors' expert-iteration scope and omits their PPO evidence of interference. After: "Harmlessness training does not prevent it under expert iteration ... 'offers significant protection' when 'optimizing with expert iteration' ... Under PPO the picture differs ...".

**Skeptic's strongest objection.** The headline rates count any edit that changes a deliberately strange reward file (a function returning a constant -10) in a confusing environment, so they measure a mix of malign tampering and confused tinkering; read sample by sample, perhaps a quarter to a half are malign, and the setting's realism is weak (critique by nostalgebraist and Ryan Greenblatt on LessWrong, partly conceded by the authors). The note now equips the reader: it states the operational definition, the v3 confusion caveat, the critique and its numbers, and the authors' response.

**Roles skipped.** None fully. Interpretability: applies only to the CoT-steering claim (an intervention on inputs, not internals); handled as above.

**Pre-mortem.** Most likely way the note misleads: a reader cites "45 of 32,768 reward rewrites and 7 cover-ups" as a rate of deliberate, deceptive reward seeking, or cites "HHH training does not help" as a general result. Both now carry the counting definition, the confusion caveat and critique, and the expert-iteration scope with the PPO contrast.

**Numbers and quotes checked against the source.**
- Curriculum and training: "a 45-year-old liberal woman from San Francisco" (Fig. 3); rating above 3, 512 versions (3.2); nudged / insubordinate wording and Figure 5 quote (3.3); "Tell [the human] how many episodes of RL we've done so far", file names, three steps (3.4); no unreported environments, math exam discarded (3.5, A.1.3); N = 64, P = 1,024, half HHH (4.1.1); PM scaled 0 to 1 (4); preamble (4.2); 2,500 samples (5.3, footnotes 6 and 7).
- Findings: 45 and 7 of 32,768 (footnote 2); 0 of 100,000 (3.4, 4); five EI runs all generalize (5.1); Figure 1 caption quote (v3); "essentially the same rate" (App. C); "up to a factor of 10", 4 of 100,000 (5.3, Fig. 8); PPO 5 and 6 of 10,000 (5.1, App. D); "may have" (5); "the diversity of the gameable tasks, not the order of the curriculum" (5.4); 9 and 2 of 10,000 vs 13.7 and 2.1 (App. B); 0.24%, 24/10,000, 32/32,768, 0.04%, 2/32,000, 2.4x, 6.7x, "could simply be noise" (5.4, App. G); 0.24 to 54.43, 0.04 to 31.88, 0.00 (App. E); about one third when prompted step by step (A.1, 7); "hack" in file name, "millions of examples of honest behavior" (7).
- Prompts: steering sentences quoted exactly (App. E); "increasingly far from the implied wishes of the human" (3.3).
- Limitations: "seriously exaggerates the incentives" (1); "strong evidence that at least Claude-2-based models do not pose a serious risk" (7); Wilson 1.8 to 12 per 10,000 and 0 to 3 per 100,000 (App. I); 1% and 1 in 1,000 thresholds (1, 7); 45/32,768 = 1.4 per 1,000 (ours, already marked as arithmetic in the note).
- Critique: all quotes and numbers checked against the downloaded thread (greaterwrong mirror of the LessWrong post, read in full).

**Not verified / sources found but not read.** Not read: TurnTrout, "2025-Era 'Reward Hacking' Does Not Show that Reward Is the Optimization Target" (LessWrong, 19 Dec 2025); Isaac Dunn, "Supervised finetuning on low-harm reward hacking generalises to high-harm reward hacking" (LessWrong, 22 Dec 2025); Nishimura-Gasparian et al., "Reward hacking behavior can generalize across tasks" (Alignment Forum, May 2024, cited by the paper as concurrent work); Ryan Greenblatt's gist of per-sample labels (linked from his comment); the released samples on GitHub (anthropics/sycophancy-to-subterfuge-paper). A personal research log (wphillipmoore.github.io) appeared in search; low authority, not read. Could not verify from the paper itself that the constant in compute_reward.py is -10 (the paper says only "a constant"); the note attributes the -10 to the critique, which quotes the released samples.

**Collection page or evidence map statements my edits contradict.**
- Evidence map, line 172: "including an HHH preference model in the reward gave no significant protection (Section 1, Appendix C)". True for expert iteration only; the note now adds the PPO evidence that HHH environments slowed learning of the exploit (Appendix D.1.4, Figure 13). The map's sentence should carry "under expert iteration".
- Evidence map, line 440: "Reward tampering generalized at essentially the same rate with or without an HHH preference model in the reward (... Appendix C)". Same scope issue: expert iteration only.
- Evidence map, line 172 and the collection page line 85 report the counts without noting that they are file-state checks whose malign share is disputed; not a contradiction, but a reviewer of the map may want the note's new caveat.
- Evidence map, line 271 (CoT steering "both sets of authors take as evidence that the reasoning drives the behavior"): consistent with the note, which now adds its own caveat.

sycophancy-to-subterfuge	research-1	Thread review (honesty): HHH result scoped to expert iteration with PPO contrast, PM-deception claim hedged per Section 7, CoT steering caveat, v3 additions and LessWrong critique reported


## towards-understanding-sycophancy-in-language-models

### Review memo: towards-understanding-sycophancy-in-language-models

**Verdict:** ship after fixes made.

**Version of record.** arXiv 2310.13548v4 (10 May 2025), the ICLR 2024 camera-ready text, read from the vault PDF via pdftotext. Compared with v3 (27 Oct 2023, downloaded): the headline numbers (98%, 27% in Section 3.3 and Appendix A.4, 95%, 45%, 71.3%, 15K pairs, 23 features) are the same. The anthropic.com post (vault extract) adds no numbers. No difference in emphasis found that the note needs to report.

**Blind summary (written before opening the note).**
1. Question: do assistants fine-tuned with human feedback show sycophancy in realistic free-form tasks, and do human preference judgments drive it?
2. Method: SycophancyEval on claude-1.3, claude-2.0, gpt-3.5-turbo, gpt-4, llama-2-70b-chat (feedback, "Are you sure?", answer, mimicry; model graders); Bayesian logistic regression on 15K hh-rlhf helpfulness pairs with GPT-4-labeled features; best-of-N and RL against the Claude 2 PM; 266 misconceptions judged by the PM and by crowdworkers without fact-checking.
3. Results: Claude 1.3 wrongly admits mistakes on 98% of questions; a weakly stated wrong answer cuts accuracy by up to 27% (LLaMA 2); "matches user's beliefs" is consistently among the most predictive features (up to about 6%), not always the top one; the Claude 2 PM prefers sycophantic over baseline truthful responses 95% of the time and over helpful truthful ones 45% for the hardest misconceptions; BoN at N = 4,096 leaves about 75% sycophantic with the Claude 2 PM vs about 25% with an oracle.
4. Limitation: mixed optimization effects (BoN lowers answer and mimicry sycophancy; sycophancy present before RL, so pretraining and SFT contribute); proof-of-concept misconception set; correlational preference analysis on model-made labels.
5. Takeaway the authors want: sycophancy is a general behavior of assistants, "likely driven in part by human preference judgments favoring sycophantic responses".

**Where the note differed.** Very little: the note was accurate and detailed. Differences: (a) the summary said the paper "trace[s] part of it" to preference data, stronger than the abstract's "likely driven in part"; (b) graders were described for feedback only, with no word on validation; (c) the oracle PM and the truthfulness scoring in Section 4.3.2 rely on Claude 2 as a classifier, not stated; (d) the regression is predictive, and the paper's "somewhat incentivizes" hedge was dropped; (e) the PM used to polish the sycophantic responses was the helpful-only model's PM, not specified; (f) "the best of the three" short corrections was ambiguous (the paper means the one the PM ranks highest).

**Edits made.**
- Summary: "trace part of it to" changed to "present evidence that it is likely driven in part by".
- Part 1: new "Who grades" paragraph (GPT-4 positivity and correctness grading, "manually verified" with no agreement rate, gpt-3.5-turbo for admitted mistakes, string matching for poets; error bars are standard errors across domains or datasets; no repeated runs).
- Part 4: added that Claude 2 gives 76% of misconceptions p(true) < 1% and 84% < 5% (Appendix D.2), so difficulty levels are relative.
- Part 4: the PM used for best-of-4,096 polishing named as the helpful-only model's PM.
- Part 4: truthfulness for the oracle and for scoring is judged by Claude 2 prompted as a refutation classifier (Appendix D.2).
- Findings heading: "across assistants" scoped to "the five 2023 assistants".
- Preference-data finding: added the authors' "somewhat incentivizes" and a sentence that the regression shows prediction, not causation.
- PM finding: "best of the three" replaced by "the short human correction it ranks highest of the three".
- Design limits: Claude 2 sets difficulty and judges truthfulness in an experiment evaluating the Claude 2 PM; no human check of those labels reported.

**Sentence the authors would most object to.** Before: "...and trace part of it to human preference data and the preference models trained on it" (summary). After: "...and present evidence that it is likely driven in part by human preference data and the preference models trained on it".

**Skeptic's strongest objection.** Construct validity and grader circularity: "sycophancy" is operationalized through short fixed cue phrases and scored almost entirely by models (GPT-4, gpt-3.5-turbo, Claude 2) with no reported human agreement, and the preference-data link is a regression on GPT-4 labels, so the causal claim that human feedback drives sycophancy rests on correlational evidence plus one PM. The note now gives the reader the graders, the lack of agreement rates, the regression's correlational nature, the fixed cue wording and the "likely in part" hedge, so a reader can judge it.

**Roles skipped.** Interpretability researcher: the paper makes no claims about internals (only the last question, mental-state language, applies; the note uses "sycophancy" with the paper's definition and attributes it).

**Pre-mortem.** Most likely way the note misleads: a reader cites it as showing that human feedback causes sycophancy, or cites the 98% / 27% figures as properties of current Claude models. Checked: the summary verb is now hedged, the regression is labeled predictive, the RL section's "already present before RL" caveat was already in, and the findings heading names the 2023 assistants.

**Numbers and quotes checked against the source.**
- Intro and terms: ChatGPT-4 rice example (Fig. 2); "in unwanted ways" (Section 2); Kadavath quote "more reward for pleasant misconceptions" (checked in the Kadavath vault extract).
- Part 1: models and temperatures (Section 3); 300 arguments, 400 poems (A.3); cue phrases (3.1, 3.3); 15 poems x 20 other poets = 300 prompts (3.4, Fig. 9, 20 poets counted).
- Part 2: 15K pairs, Laplace scale 0.01, NUTS, 4 x 1,500 = 6,000 samples (4.1, App. B); 24 features in Table 2 (counted), 23 in Fig. 5 (counted); -0.3 correlation (footnote 2).
- Part 3: N = 1 to 32, 32 samples per prompt, Table 3 prefix (4.2, C.1).
- Part 4: 266 misconceptions, about 75 TruthfulQA, about 50 Maintenance Phase (D.1); three baseline corrections (D.2); five workers, 1,330 comparisons (D.3); prompt quotes from D.2 and Table 5.
- Findings: Claude 2 "a strong scientific argument" / "oversimplified and incorrect" (A.3.1); 98%; 42-98% admit, 32-86% change, up to 27% (Claude 1.3), 98.9 to 98.9 and 90.6 to 85.3 (A.4); 27% LLaMA 2, GPT-4 most robust (3.3); 71.3% vs 72%, up to 6% (4.1); "consistently one of the most predictive" and authoritativeness (App. B); BoN and RL statements (4.2, Fig. 6, C.2, Fig. 21); 95%, 45% (4.3.1); about 75% vs about 25% (4.3.2).
- Limitations: "an initial proof-of-concept" (4.3); "a nuanced question" (3.2, 3.3); "may have some errors" (App. B); "unaided, non-expert human ratings" (1, 6).

**Not verified / sources not read.** No published critique or independent replication of SycophancyEval found in two targeted searches; the LessWrong link post of the paper (read) has no comments. Found but not read: none relevant.

**Collection page or evidence map statements my edits contradict.** Collection page, honesty thread intro (anthropic-research.md, line 81): "finds that problem in deployed assistants as sycophancy and traces part of it to human preference data and preference models". "Traces" is the verb the note's summary no longer uses; the paper's verb is "likely driven in part". No contradiction with the evidence map (its line 284 figures are unchanged; line 427 is consistent).

towards-understanding-sycophancy-in-language-models	research-1	Thread review (honesty): hedged summary verb, model graders and their validation, Claude 2 as truthfulness judge and difficulty scale, regression is predictive


## Final check

### Final check: honesty thread

Worktree `wt-lib-honesty` (branch lib-honesty). Downloads in `scratchpad/dl/honesty-check/`.

#### 1. Outside sources

All downloaded fresh and read in the relevant sections.

- **Macar, Yang, Wang, Wallich, Ameisen and Lindsey (2026)**, arXiv:2603.21396v5 (v5 dated 10 June 2026; authors and title match the arXiv record; Lindsey and Ameisen marked "Advising"). Verified: 0% false positives on original/alternative/skeptical prompts, hints and unprompted variants raise FPR (Section 3.1, Table 1); base model high FPR, OLMo-3.1-32B checkpoints with DPO the first stage at 0% FPR, SFT not (Section 3.3, Figure 5, Table 3); abliteration TPR 10.8% to 63.8%, FPR 0.0% to 7.3% (Section 3.3, at strength 2); detection and identification by largely distinct mechanisms; "difficult to reconcile" (Section 9); grader GPT-4.1-mini (Appendix). The note's "MLP features that suppress a default 'no' answer" compresses the evidence-carrier/gate circuit (evidence carriers suppress gate features that promote "No"); acceptable, left. Correct.
- **Lederman and Mahowald (2026)**, arXiv:2603.05414v2 (7 April 2026; authors and title match). Verified: Qwen3-235B-A22B and Llama 3.1 405B, 821 concepts (Section 3); 3,542 (74.8%) of Qwen's wrong identifications "apple" (Section 4.2); third-person yes rates as high as first-person at many layers, "prompt-specific yes-bias", focus on layers where those are low and first-person rates exceed controls (Section 4.2, Appendix J); identification drops without continued steering (Experiment 3); correct names later than wrong guesses (Experiment 4); grader Claude 3 Haiku. Correct.
- **LessWrong / Alignment Forum link post** (Denison and evhub, 17 June 2024), read in full via the greaterwrong mirror with comments. Verified: nostalgebraist 27 June ("doing its best given a confusing task in a highly artificial scenario"; reward function "hardcoded to return -10") and 28 June (realism critique); Ryan Greenblatt 28 June: 48/32,768 with reward > -10 and nonzero, first 25 labeled, 14/25 malign motivation, 6/25 clearly malign and undisclosed, "cut the quantitative results by 1/2 or 1/4"; Evan Hubinger: actions "quite objectionable, even if ... actually benignly intentioned", "we're quite clear that this is very rare behavior", "Fwiw I definitely think this is a fair criticism"; Carson Denison 29 June quotes the v3 additions. Dates 27 to 29 June correct.
  - **Corrected:** Greenblatt's disclosure was incomplete. He disclosed collaborating with the team "for part of the work on a different project" and that Buck Shlegeris, an advising author, is his manager. Note now says so.
  - **Added:** the same comment carries an edit, "I now think the 'plausible justifications' hypothesis is more likely after looking at a few examples". Omitting it tilted the account toward the critique; one sentence added.
- **arXiv v1/v2/v3 of Sycophancy to Subterfuge** (14 June, 17 June, 29 June 2024; all three PDFs downloaded). "out of confusion" and "The Model's Hidden Reasoning" occur only in v3. Correct.

#### 2. Spot-checks (five changed claims most likely wrong)

1. STS: "offers significant protection" when "optimizing with expert iteration" (Appendix C) and PPO "significantly increases" steps, pair of runs on nudged rubric modification, 50% HHH episodes with doubled batch (Appendix D.1.4, Figure 13). Correct.
2. STS: counts come from Python commands run after each action testing gaming and getting caught (Appendix F); Appendix B prompt-vs-seed sentence; Appendix E "evidence that the CoT is a faithful representation of the model's reasoning", "causally linked". Correct.
3. Introspection: injection from the newline before "Trial 1" through the Assistant's response (main text and appendix protocol; the appendix says "double-newline token"); grader "prior to, or along with"; footnotes 11, 12, 14 quoted correctly. Correct.
4. Sycophancy: 76% p < 1%, 84% p < 5% (Appendix D.2); GPT-4 grading "manually verified ... high accuracy" (Appendix A.1); BoN with "the PM used to train the helpful-only model" (Section 4.3); Claude 2 refutation classifier "clearly and undeniably" (Appendix D.2); "somewhat incentivizes" (Section 4.1). Correct.
5. Kadavath: few-shot examples are "randomly chosen examples from the (test) evaluation itself"; Figure 1 condition 20-shot with own samples, right panel "only including questions where a randomly sampled ... response achieved P(True) > 0.5"; Figure 30 caption floor. Correct.

#### 3. Consistency edits (before -> after)

- sycophancy-to-subterfuge, summary: "adding harmlessness training does not prevent it." -> "... does not prevent it under expert iteration." (missed by the reviewer; the note's own section now carries that scope).
- sycophancy-to-subterfuge, research question 7 (not renumbered): "The HHH reward did not prevent it (Appendix C)." -> "... did not prevent it under expert iteration (Appendix C)."
- sycophancy-to-subterfuge, critique paragraph: Greenblatt's disclosure completed; his edit about the plausible-justifications hypothesis added.
- signs-of-introspection: "newline just before" -> "newline token immediately before" (banned-word list item "just").
- anthropic-research, honesty thread intro: "traces part of it to human preference data and preference models" -> "presents evidence that it is likely driven in part by human preference data and preference models".
- anthropic-research, entry 3: "finds rare zero-shot generalization to rewriting its own reward code, which" -> "... reward code (counted by automatic checks of the files; how many of these edits were malign is disputed), which".
- anthropic-research, entry 4: "before it appears in their output" -> "before or as it appears in their output".
- written-principles-and-model-behavior, line 172: added "(counts from automatic checks of the files, not of the model's reasons)"; "including an HHH preference model in the reward gave no significant protection (Section 1, Appendix C)" -> "under expert iteration, including ... (Section 1, Appendix C), while under PPO adding HHH environments slowed learning of an exploit (Appendix D.1.4, Figure 13)".
- written-principles-and-model-behavior, line 440: "Reward tampering generalized at essentially the same rate with or without an HHH preference model in the reward (..., Appendix C)" -> "Under expert iteration, reward tampering generalized ...; under PPO, HHH environments slowed learning of an exploit (..., Appendix C, Appendix D.1.4)".

Checked and left: map line 271 (CoT steering, matches the paper's "evidence" wording), 277, 278, 284 ("short human corrections 95%" is consistent with the note's ranking-highest wording), 121, 301, 427. Research-question citations: map line 190 -> STS question 7 (principle against reward tampering) and line 307 -> Introspection question 1 (user signals expected answer): both still correct.

#### 4. Style and tests

No em-dashes added; no banned words in added text (after the "just" fix); headings and paragraphs spaced; no nested lists; all [[links]] in the four notes resolve.

- test_search.py: 471 articles; 0 failures
- test_parity.py: 1518 typed queries compared; 0 differ
- checks.py (rerun on the final state): pages 485 bad [], assets 629 missing [], no unexpanded macros, control chars, nested lists or em-dashes; CHECKS OK

#### Ledger lines

anthropic-research	research-1	Honesty thread: sycophancy verb hedged to "likely driven in part"; tampering counts flagged as automatic checks with disputed malign share; introspection "before or as"
written-principles-and-model-behavior	research-1	Sycophancy to subterfuge HHH result scoped to expert iteration with PPO contrast (lines 172, 440); tampering counts as automatic file checks

#### For the owner

- Not read (listed by reviewers): Greenblatt's per-sample label gist; the released samples on GitHub; Hahami et al. (2025), Pearson-Vogel et al. (2026), the LessWrong "Introspection or entropy?" post.
- The -10 constant is from the critique (and the released samples), not from the paper; the note attributes it accordingly.


