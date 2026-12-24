# Batch D review memos (reviewer, 24 December 2026)

Live pages were refetched to scratchpad/anth/review/D/ and are byte-identical to the writer's copies (theory, applications, birthyears, december, priorities). arXiv 2611.19507 v1 was fetched and compared with v2. The writer's saved copies of the methods page, the LessWrong post, the system card (264 pages) and the OpenAI page were used as they were. No git commands were run, and I did not edit the collection page, the evidence map or the vault.

---

## 1. neuron-basis-answering-three-objections

**Verdict:** ship after the fixes below (made).

**Version of record:** the Alignment Science Blog post (23 Nov 2026), main text plus Appendices A to D. There is no arXiv or forum version.

**Blind summary:**
1. Question: do the three objections to the neuron basis hold up (polysemanticity, drift across layers, distributed facts)?
2. Method: read output vectors with the J-lens, then test with zeroing, injecting vectors at other layers and resample ablation, in four open models of 8B to 32B.
3. Results:
   - Claude judges found readouts related to activations at 73%, 31% and 19% (high, middle and low J-share), against 4% to 6% for controls.
   - Type 3 neurons are at most 0.4% to 1.1% of signed directions after correcting for recall; a search found 35, a lower bound.
   - Moved vectors beat a random vector at 90% to 98% (indirect) and 93% to 99.6% (direct) of concept-layer pairs.
   - For 18 facts, removal sets were 44 to 273 neurons in 15 cases. Answer writers alone do not remove 15 of the 18. Books and packages are computed at the answer position.
4. Limitations: the J-lens is only a proxy; models are 8B to 32B; the sets are not minimal; the Claude judges are not validated.
5. Takeaway: neurons are more readable than assumed, and facts are distributed but readable.

**Where the note differed from it:** it presented "all with readable concepts" as a finding. In fact the removal sets were restricted by design to neurons the authors labeled readable by hand.

**Edits:**
- Summary and opening: removal sets are described as built only from neurons the authors labeled readable, and as not claimed to be minimal.
- Finding 3: added that the labels were assigned by hand, as related to or correlated with the fact.
- Facets: added that the authors assigned 12 of the 32 neurons to five facets and left 20 unassigned, and added the cosine numbers (0.019 to 0.043, against 0.011 to 0.013 for random neurons).
- Later work: the priorities update links this post beside a Goodfire post.

**Sentence the authors would most object to:**
- Before: "Removing each of 18 facts took 1 to 273 neurons, all with readable concepts."
- After: "Removal sets for 18 facts, built only from neurons the authors labeled as readable, took 1 to 273 neurons each and are not claimed to be minimal." (The authors would object less to this. The objection now is the skeptic's: readability was imposed by the selection.)

**Skeptic's strongest objection:** readability is defined by one lens and by hand labels (fame, era, places and demographic groups all count as "readable correlates"), so "facts are readable" is partly true by construction. The note gives the reader the selection rule, the Table D1 caveat and the judge caveats.

**Roles skipped:** none.

**Pre-mortem:** a reader cites "all 18 facts are stored in readable neurons" as an empirical result. That is now fixed.

**Checked against the source:**
- A.1: J-share shares 19–29%, 56–81% and 1–21%.
- A.2: two Claude judges, five passages, model not named.
- A.3: 53–76% against 23–36%.
- B.1 and B.2: recall 62–81%; 1,016–1,084 directions; 0–2 passed; at most 0.4–1.1%; 35 neurons, 3 to 17 per model.
- Table B1: 8 of 15 with no link, 3 with a link, 4 not rated.
- C.1: shrunk directions.
- Table C1: 90.4–97.5% and 93.0–99.6%; kept counts 1,254, 141, 926 and 147. The gap between the caption's 91% and the text's 90% is explained in C.2, so the writer's flag is not a discrepancy.
- Table D1: the 15 facts other than Jeter (10), pillow (3) and pymupdf (1) range from 44 to 273, so the writer's claim is confirmed as consistent.
- Quotes: "not the only or smallest such sets", "necessary, not which are sufficient", "likely conservative", "is only a proxy for interpretability", "may be an irreducible limit".
- Link targets: the October update's J++ lens is correct; Sparse Crosscoders is correct.

**Could not verify:** Goodfire's "Neurons as an Interpretable Basis", Cammarata's essay and Gao (2026) were not read. I did not repeat the writer's search for published responses.

**Collection page:** not contradicted, as far as I know (I did not read the collection page).

---

## 2. neuron-basis-safety-applications

**Verdict:** ship after the fixes below (made).

**Version of record:** the blog post (23 Nov 2026) with Appendices A to D.

**Blind summary:**
1. Question: are neurons chosen without labels useful for safety work?
2. Method: Claude or a similarity search picks neurons from readouts and Transluce descriptions; they are compared with text search, SAEs, probes and steering vectors; fine-tunes are compared neuron by neuron with their base models; 23 WMDP-cyber unlearning checkpoints are audited.
3. Results:
   - AxBench AUROC 0.903, against 0.888 for the best SAE baseline and 0.97 for a trained probe.
   - Neurons beat text search on 11 of 16 safety sets and match 400-label probes on 4. Retrieval: 11 higher, 6 tied.
   - Steering: 20.8% with neurons, 21.4% with trained vectors, 1.8% unsteered.
   - Auditing: 40%, 61% and 75% of 174 audits. Neuron voting puts 54% of triggers in its top 50.
   - 14 of 23 unlearning checkpoints keep most facts under cloze scoring, and the authors give a backdoor reading.
4. Limitations: blind spot on harmless same-topic text (AUROC 0.49 against 0.95); short fine-tunes; Claude graders; best baselines chosen on the test set.
5. Takeaway: label-free neurons are useful, and most unlearning hides knowledge rather than removing it.

**Where the note differed:** the "a few dozen neurons" claim was restated without Table D1's numbers; "posit" was attributed to the wrong claim; "a written system prompt did better" was too broad; the audit counts were conflated with majority grading.

**Edits:**
- Opening: the prompting comparison is now stated as the best of five prompts on 7 behaviors.
- Auditing game: three runs per adapter; the judge saw shuffled labels; 70, 107 and 131 of 174 are per-audit counts, not majority grades.
- K-FADE/CUT direction removal: the ranges are rewritten without ambiguity, and the separate 200-question run is noted.
- Restoration bullet (the writer's flag): rewritten with the post's claim attributed and Table D1's values at exactly 30 neurons: circuit breakers 0.62; K-FADE 0.53–0.67; RMU-LAT 0.43; three of five RMU-labeled checkpoints 0.51–0.66, while two Llama checkpoints that still knew most answers give −0.09 and 0.12; CUT 0.27, SIFT 0.71, BLUR 0.35; random sets −0.05 to 0.05. Also noted that Figure D2 plots one checkpoint per family and comes from a separate scoring run.
- Backdoor reading: "posit" (which the post uses for "a backdoor is implemented much like a regular fact") is replaced by the post's own words, "appear to implement a backdoor" and "may therefore be impossible". Added the single-neuron result (AUROC 0.995 neuron set to its mean; WMDP-cyber accuracy unchanged).
- Limitations, prompting baseline: 84.5% against 23.2% on 7 behaviors, and the one-line prompt at 15.7%.

**Writer's flag:** partly confirmed. Read by the Method column, "most RMU checkpoints" holds at k = 30 (3 of 5). RMU-LAT at 0.43 is "about half". If the RMU family includes CUT and BLUR (as in Figure 7), only 4 of 8 are near half at 30. The text says "a few dozen", so it is not pinned to 30. The note now gives the table values instead of choosing between these readings.

**Sentence the authors would most object to:**
- Before: "The authors 'posit' that methods doing well on the benchmark implement 'backdoor-like behavior'".
- After: "The authors write that the methods doing well on the standard test 'appear to implement a backdoor', with cyber text as the trigger, and argue … that it 'may therefore be impossible' …"

**Skeptic's strongest objection:** Claude chooses the neurons, a Claude model judges, and Claude models audit and grade, with the auditors partly contaminated through a shared workspace. The gains could reflect Claude-to-Claude coupling and the fixed prompt set, not neuron readability. The note reports the graders, the contamination and reruns, the 2x false-fact outputs and the fixed-prompt design.

**Roles skipped:** none.

**Pre-mortem:** a reader cites "a few dozen neurons restore half of unlearned facts in RMU" as general. Now bounded by Table D1.

**Checked:**
- AxBench: 0.903, 0.875, 0.888, 0.97; hard negatives 0.889 against 0.834.
- Safety sets: 11/16, 7/16, 4/16; "which favors the baselines"; 0.49 against 0.95.
- Retrieval: 416,381 documents; 11 higher, 6 tied; Claude Opus 5.5 labels.
- Steering, B.7 to B.10: 20.8, 21.4, 17.6, 7.9, 2.8, 1.8 (13 of 720); 9 of 16 Holm-corrected; MMLU 0.69 and 0.67; 84.5% against 23.2%; Claude Sonnet 5.5 judge.
- Figure 4: 98.5%.
- C.2: 70/107/131 of 174; 31/1, p < 0.001; 22/6, p = 0.004; controls 1 against 2; 11 and 12 rerun audits (the overlap between the two is not stated); the 2x quote.
- Voting: 54%, 42%, 3%; 55 and 63 of 74; Qwen2.5 changes of 3–16%.
- Table D1 counts: 14 at or above 0.5 and 9 below. The writer's count is confirmed.
- D.2: 0.47, 0.44, 0.32 to 0.80, 0.82, 0.72; CUT 0.41 to 0.84; degenerate 81–100%.
- D.1: 22–100×; ρ = 0.56, n = 23.
- No operational unlearning or cyber detail was added. The direction computation is still omitted.

**Could not verify:** model repositories and the Thoughtworks organisms were not inspected.

**Collection page:** nothing known to be contradicted.

---

## 3. how-many-neurons-store-a-birthday

**Verdict:** ship after the fixes below (made).

**Version of record:** the post (18 Dec 2026, byline date) and its methods page "written by Claude" (birthyears/methods.html).

**Blind summary:**
1. Question: how many neurons store a person's birth year in Nemotron 3 Ultra (550B, MoE)?
2. Method: for 768,474 known people, zero the routed experts in layers 34–42 and add back the top-k neurons by activation until 80% of the damage is undone.
3. Results:
   - One neuron is sufficient for 54% of famous people (691 of 1,279); half of obscure people need about 150.
   - Removing the top neuron changes the predicted year for 1% of famous people (13 of 1,279).
   - Across 414 fact types the median ratio is 9.7×, and famous subjects need fewer neurons in 99%.
   - The gap varies across seven other models.
4. Limitations: many post-hoc choices; sufficiency swings from 0% to 83% of famous people depending on the setup; the least hand-picked sweep gives 84% and 3.1×.
5. Takeaway: do not overindex on clean single neurons; most years sit in superposition.

**Where the note differed:** the note was good. The fixes are scope and caveats.

**Edits:**
- Footnote 8: added the definition of "damaged" (a drop of more than 20% of the full ablation's damage) and the obscure figure (60 neurons).
- Skrekis: the 200-neuron cutoff was chosen after seeing results.
- Spelling regression: random directions follow spelling almost as much as neurons do (53%).
- Figure 7: the caption rounds 9.7× to 10× (the writer's flag; not a discrepancy).
- Other models: models were chosen after seeing results, and unplotted models "often had small gaps … or none, and a few setups reversed the order".
- Sensitivity range: corrected from "1% to 83%" to "0% (zeroing layers 34 to 47) to 83%".

**Writer's numbers:** 691/1,279, 13/1,279, the ~70% error rate, 9.7× against 10×, 1–83% and 84%/3.1× all hold, except the lower end of the range, which is 0% (fixed).

**Sentence the authors would most object to:**
- Before: "the gap usually held"
- After: the same, now followed by the unplotted models' caveat. The authors would likely accept it, since that caveat is theirs.

**Skeptic's strongest objection:** the headline depends on a model chosen for clean localization and on post-hoc layer, token and score choices, and generous norm rescaling inflates single-neuron sufficiency. The note gives the sensitivity table.

**Roles skipped:** none.

**Pre-mortem:** a reader takes "54% of famous people need one neuron" as robust. The note gives the 0% to 83% spread and the 29% figure with norms frozen.

**Checked:**
- Expected-results table (1,279 / 691 / 1.6 / 152).
- Sensitivity rows: 54, 83, 29, 33, 1, 0.
- Figure 5 table: 4/39/52/65 and 45/94/95.
- Footnote 11: 46/31 and 11/54; 53% random.
- Figure 7 table: 414, 99%, 9.7×; Wikidata sweep 379, 84%, 3.1×.
- Footnote 8: 2%/4%, 29/60, 13 of 1,279.
- Own-neurons checks: 91% and 45%.
- Quotes: "may be an irreducible limit", "One possibility", "None of this tests …", "doesn't check that Ultra still knows to say a year, or gets the decade right", "We haven't tested them".

**Could not verify:** the Goodfire posts were not read (the note says so); the neuron viewer was not inspected.

**Collection page:** nothing known.

---

## 4. circuits-updates-december-2026

**Verdict:** ship after the fixes below (made).

**Version of record:** arXiv 2611.19507v2 (11 Dec 2026). v1 (14 Nov) was fetched and differs only in the typesetting of two formulas. Companions: the LessWrong post MPrF5Smyrkz98vMxB (11 Dec, no comments) and the update item.

**Blind summary:**
1. Question: can NLAs be improved and evaluated with auditing-style tasks?
2. Method: on Qwen3-8B, add a multilayer input (layers 8 to 35), attention pooling, a 50-iteration factuality reward from an Opus 4.8 judge, and multiscale training; 3 seeds.
3. Results:
   - The improved recipe beats the baseline on most evaluations (claim accuracy, steering, native language, Taboo).
   - Hint influence and blog author age do not respond.
   - Some evaluations decline after about 100 iterations.
   - The factuality reward "substantially improves" claim accuracy but lowers steering sensitivity.
4. Limitations: one model; figures without printed values; Claude judges; the evaluations do not transfer to Opus 4.8.
5. Takeaway: the evaluations matter, and extended training "can hurt".
The update adds a statement of internal adoption without data.

**Where the note differed:** it had Anthropic adopting "the multilayer and pooling changes" (an inference, since the update says "some of these improvements"); it said "Version 1 was not compared"; it named no steering judge; it put LessWrong's "most of" in the paper.

**Edits:**
- Summary and opening: adoption is stated as the update states it.
- Versions: v1 compared.
- Judges: the steering judge is Sonnet 4.6, with Sonnet 5.5 for the about 4% Sonnet 4.6 refuses.
- Factuality supervision: added the steering-sensitivity regression (Section 4.3).
- "What the update adds": the paper's "substantially improves" is now separated from LessWrong's "most of", and the note says the update does not list which improvements were adopted.

**Writer's flags:**
- The tension between the claimed confabulation benefit and the unadopted factuality reward is confirmed as the note's own observation, labeled as such.
- "steeply diminishing returns" against "can hurt" is confirmed; both are quoted.
- The Opus 4.8 judge is confirmed (Appendix A, "claude-opus-4-8").

**Sentence the authors would most object to:**
- Before/after: "the confabulation finding the update reports for its own models therefore rests on evidence it does not show." Kept: it is labeled as the note's and is fair, since the paper credits attention pooling "somewhat".

**Skeptic's strongest objection:** one small model, judged by Claude, with values only in plots, and an internal-adoption claim without data. The note states all four.

**Roles skipped:** interpretability, partly. NLAs are a decoding method, so the internals questions reduce to "the judge is Claude, and verbalizations confabulate", which the note covers.

**Pre-mortem:** a reader believes Anthropic's production NLAs use factuality supervision, or that the paper shows the adopted changes reduce confabulation. Both are addressed.

**Checked:**
- Layers h8 to h35 (28 slots); reconstruction target layer 24; 500 GRPO iterations; 50 iterations of supervision.
- "vague and hedgy"; seed-noise quote; Section 3.3 transfer.
- Abstract "can hurt"; the update's quotes; LessWrong quotes.
- arXiv dates; the index data-date of 11 Dec (taken from the writer's report).

**Could not verify:** the code repository was not inspected.

**Collection page:** nothing known.

---

## 5. interpretability-team-priorities-update

**Verdict:** ship after the fixes below (made).

**Version of record:** the Transformer Circuits post (3 Dec 2026, byline). Checked against the Fable/Mythos 5.2 system card (264-page file, Section 6.6.4.10, starting on printed p. 179) and OpenAI's GPT-6 Astra monitorability page.

**Blind summary:**
1. The team is shifting from global decomposition to work with a 6 to 18 month payoff.
2. It gives seven developments as reasons, with no measurements.
3. It lists six directions, including white-box monitoring "at large scale" in production and native components (neurons, heads).
4. It concedes that white-box monitors are "not yet reliable enough to serve as a primary line of defense".
5. It is a statement of an agenda and a recruiting post.

**Where the note differed:** "six reasons" (the post has seven bullets; the note merges the last two); emergent misalignment was called "a counterexample of broad generalization" (the post cites it as an example of broad generalization).

**Edits:**
- Summary and opening: seven reasons, with the merge stated.
- Generalization bullet: the emergent-misalignment wording is corrected.

**Writer's flags:**
- Confirmed: the card says "strong jump" and concludes "moderate evidence", against the post's "much more capable". The note gives both.
- The OpenAI page says monitorability "has decreased relative to GPT-5.6 Sol" and that the findings are "largely based on adversarial evaluations". Both quotes verified.

**Sentence the authors would most object to:** "Its claims about results are pointers to other documents". Accurate, so kept.

**Skeptic's strongest objection:** the post asserts production monitoring, localization successes and poor generalization of character training without data, and it recruits. The note's "Statements without data" section and its stake sentence give the reader this.

**Roles skipped:** methodologist and interpretability, because this is a policy/essay item that reports no measurements. The future-reader role was applied.

**Pre-mortem:** a reader takes "white-box monitoring in production" as evidence of efficacy. The note quotes the reliability concession.

**Checked:**
- Quotes: "fully understanding the mechanisms", "(6 to 18 months)", "at large scale", "not yet reliable enough…", "preliminary success", "often relied on serendipity", "can be instilled into the model more robustly", "currently employed in our production monitoring pipelines".
- Link targets in the post: Arora arXiv 2601.22594; Goodfire; neuron-basis-theory; interference weights pointing to interference_effectiveness_helpfulness (the characterizing-interference-weights note); HeadVis; emergent misalignment arXiv 2502.17424.
- Card figures: NCRI about 10 points; 17.4 against 7.3 minutes; contamination; ability, not propensity.

**Could not verify:** the template and oracle lens appendices of the workspace paper were not reread.

**Collection page:** nothing known.

---

## Ledger lines

neuron-basis-answering-three-objections	research-1	removal sets restricted to hand-labeled readable neurons (design, not finding); facet counts 12 of 32 and cosines; priorities link beside Goodfire
neuron-basis-safety-applications	research-1	restoration claim given with Table D1 values at k=30; audit counts per run not majority; "posit" misattribution fixed; prompting baseline scoped to best-of-five on 7 behaviors
how-many-neurons-store-a-birthday	research-1	damage definition; post-hoc Skrekis cutoff; random directions follow spelling; 10x caption rounding; unplotted models caveat; sensitivity range 0% to 83%
circuits-updates-december-2026	research-1	adoption stated as update states it; v1 compared (formula typesetting only); steering judge Sonnet; factuality regression on steering; paper vs LessWrong wording separated
interpretability-team-priorities-update	research-1	seven reasons (last two merged); emergent misalignment cited as broad generalization, not counterexample

## Suggested inbound links from existing notes (corrected)

- natural-language-autoencoders -> circuits-updates-december-2026
- activation-oracles -> circuits-updates-december-2026 (Taboo organisms) and -> neuron-basis-safety-applications (user-gender organisms)
- circuits-updates-october-2026 -> circuits-updates-december-2026; also -> neuron-basis-answering-three-objections (lens revision)
- a-global-workspace-in-language-models -> neuron-basis-answering-three-objections, neuron-basis-safety-applications, how-many-neurons-store-a-birthday (the methods page uses the J-lens); also -> interpretability-team-priorities-update (credits the workspace idea)
- toy-models-of-superposition -> neuron-basis-answering-three-objections, how-many-neurons-store-a-birthday (the birthday post links it)
- towards-monosemanticity, scaling-monosemanticity -> neuron-basis-answering-three-objections (cited); -> how-many-neurons-store-a-birthday only as this note's own connection (the post does not cite them)
- characterizing-interference-weights-in-a-tiny-language-model -> interpretability-team-priorities-update
- claude-fable-5-2-and-mythos-5-2-system-card -> interpretability-team-priorities-update
- alignment-assessment-of-recent-cybersecurity-incidents, alignment-assessment-of-the-uk-aisi-cybertesting-incident -> interpretability-team-priorities-update
- auditbench, subliminal-learning, next-generation-constitutional-classifiers, beyond-data-filtering-knowledge-localization -> neuron-basis-safety-applications

## Placement

- Interpretability thread for all five; neuron-basis-safety-applications also in the Deception/auditing thread.
- By-year 2026, in date order: neuron-basis-answering-three-objections and neuron-basis-safety-applications (23 Nov), interpretability-team-priorities-update (3 Dec), circuits-updates-december-2026 (11 Dec), how-many-neurons-store-a-birthday (18 Dec).
- The collection summary's date range ("to 17 Nov 2026") needs extending to 18 Dec 2026.
- Tension for the collection reviewer: part 1's "facts distributed but readable" (Llama 8B, 18 well-known facts, readability imposed by selection) against the birthday post's finding that most birth years in Nemotron 3 Ultra are spread over many neurons. The two are compatible, but should not be summarized as agreeing.
