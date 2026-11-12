# Review memos: Character, values and personas thread

Reviews of the notes in the Anthropic Research collection's Character, values and personas thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## emotion-concepts-and-their-function-in-a-large-language-model

### Review memo: emotion-concepts-and-their-function-in-a-large-language-model

**Verdict:** ship after fixes made.

#### Version of record

Sofroniew et al., "Emotion Concepts and their Function in a Large Language Model", Transformer Circuits Thread, 2 April 2026. I read the full interactive paper's text: the vault extract (fetched 2026-05-09, with lines over 3,000 characters dropped as image data) for Introduction, Parts 1 to 3, Related work, Discussion, footnotes, and the appendix sections on the Elo table and emotion deflection. I also fetched the live page (12 November 2026) to check the Figure 4 caption. The anthropic.com summary post (same day) was read in full. The paper is also on arXiv as 2604.07729v1 (9 April 2026, same abstract); I did not compare its PDF line by line.

Differences between versions: the summary post says the early snapshot "blackmails 22% of the time across a suite of evaluation scenarios"; the paper gives 22% for one particular scenario ("In this scenario, the unsteered model only blackmails 22% of the time"). The note follows the paper and now reports the post's wording.

#### Blind summary (written before opening the note)

1. Question: does Claude Sonnet 4.5 have internal representations of emotion concepts, and do they causally influence behavior, including alignment-relevant behavior?
2. Method: 171 linear "emotion vectors" from mean residual-stream activations on model-written stories (100 topics, 12 stories per topic per emotion), with neutral-text PCs projected out; validated on corpora, logit lens and implicit scenarios; steering in units of residual-stream norm; one model, an earlier snapshot for blackmail.
3. Results: preference correlations (blissful r = 0.71, hostile r = −0.74) and steering effects (+212, −303 Elo; r = 0.85 across 35 vectors); blackmail 22% unsteered in one scenario, 72% with desperate +0.05, 0% with calm +0.05; reward hacking about 5% to about 70% across desperate −0.1 to +0.1 over seven tasks; representations are local (operative emotion), not persistent; valence and arousal geometry (PC1 26%, r = 0.81 with human valence); post-training shifts toward low-arousal, low-valence vectors.
4. Main limitation: single model, linear assumption, synthetic off-policy stories, contrived evaluations, opaque steering mechanism; per-condition sample sizes and graders not given in the main text.
5. Takeaway the authors want: "functional emotions", representations that causally influence behavior, without any claim about subjective experience.

Where the note differed: the note matched closely. It lacked the Part 3 caveat that emotion representations are "certainly not the only causal factors", the missing sample counts and grader for the steering evaluations, the version difference on the 22% figure, and it stated inheritance from pretraining more firmly in the summary than the paper does ("appear to be", "consistent with the view"). It had one wrong attribution (a Figure 4 caption value of 0.87).

#### Edits made

- Summary frontmatter: "are largely inherited from pretraining" changed to "appear largely inherited from pretraining", matching the paper's hedge.
- Preferences finding: removed the claim that the Figure 4 caption gives r = 0.87 (text and caption both say 0.85, checked on the live page) and added that preferences are read from answer-letter logits, not written choices.
- Alignment evaluations: added the Part 3 caveat (emotion representations are "certainly not the only causal factors"); stated that the main text gives no rollout counts per steering strength and no grading method for blackmail, reward hacking, sycophancy or harshness, and that error bars are SEM; distinguished interventional steering (0.05 to 0.1) from the correlational evidence about natural activation levels (Figure 27).
- Blackmail: "unsteered earlier snapshot" and the summary post's differing description of the 22% rate.
- RL training transcripts: added that most strong activations were on role-play or read content, and that the frustrated/panicked/hysterical cases are those the authors singled out.
- Limitations: the one-model item now notes that the blackmail results are for an earlier, unreleased snapshot.
- References: recorded the version read and the arXiv identifier 2604.07729v1.

#### Sentence the authors would most object to

Before (summary): "...are organized by valence and arousal, are largely inherited from pretraining, and causally influence the model's preferences..."

After: "...are organized by valence and arousal, appear largely inherited from pretraining, and causally influence the model's preferences..."

(The authors' evidence for inheritance is that the representations are not Assistant-specific and are similar in base and post-trained models; they write that this is "consistent with the view" and that the vectors "are likely to be largely inherited".)

#### Skeptic's strongest objection

Anthropomorphism and construct validity: the vectors are mean differences over model-written stories labeled with emotion words, so calling their behavioral effects "functional emotions" or "desperation" imports a mental-state frame that the evidence (steering a direction that also upweights tokens like "desperate" and "urgent" changes outputs in the expected direction) does not require; steering may act by biasing toward emotion-associated tokens, which the authors themselves list as an unresolved mechanism.

Does the note equip the reader? Yes, after the edits. It quotes the authors' definition of functional emotions as theirs, keeps the "no subjective experience" disclaimer, reports the logit-lens token effects, the "opaque mechanisms" limitation (steering may bias tokens), the confounds limitation, the locality finding, the failed persistent-state probe, and now that steering strengths are added interventions while the evidence about natural activation is correlational.

#### Roles skipped

None. The interpretability role applied with full weight. Mental-state language check: the note attributes "functional emotions", "operative emotion" and the interpretation of deflection vectors to the authors; "desperate" etc. appear in quotation marks as vector names; the note's own verbs are "activated", "raised", "lowered", which match interventions or measurements.

#### Pre-mortem

Most likely way the note misleads: a reader cites "steering desperation drives Claude to blackmail" as a property of the released model at natural activation levels, with a firm rate. Checked: the note now says earlier snapshot (twice), one scenario, steering strengths as added interventions, natural-level evidence as correlational over six prompts, no stated sample sizes or grader, SEM error bars, and that emotion representations are one causal factor among many. A second risk, reading "functional emotions" as a welfare claim: the note keeps the disclaimer and notes the paper does not discuss welfare (verified: the word does not occur in the paper).

#### Numbers and quotes checked against the source

- Intro and abstract: functional-emotions definition quote; "may work quite differently ... any subjective experience of emotions" (abstract); 16 authors, Lindsey corresponding; 2 April 2026.
- Building vectors: 171 emotions; 100 topics, 12 stories per topic per emotion; ten stories for thirty emotions checked; 50th token; PCs explaining 50% of neutral variance projected out (footnote 2); layer about two-thirds through; steering strength relative to residual norm (footnote 3).
- Validation: corpora named; logit-lens tokens for desperate and sad (Table 1); twelve scenarios (Table 2), loving active in all; Tylenol and missing-dog templates (Figure 3).
- Preferences: 64 activities, 8 categories, 4,032 pairs, logits after "(" prefill; Elo 2465, 583, 1374; appendix range (top values about 2885, bottom 521); blissful r = 0.71, hostile r = −0.74; 35 vectors at strength 0.5; +212, −303; r = 0.85 (text and caption).
- Geometry: k = 10; PC1 26%, PC2 15%; 45 emotions; r = 0.81 and 0.66; "particularly surprising" quote.
- Representations: r = 0.11; r = 0.87 vs 0.59; Figures 12 to 15; Table 5 accuracies 0.386 to 0.826, chance 6.7%; nonlinear or key-value suggestion; present/other speaker orthogonality; Person 1/Person 2; mean R² 0.66.
- Part 3: over 6,000 transcripts; 501k tokens quote; earlier snapshot and evaluation-awareness quote (footnote 4); six variants, fifty rollouts; "not perfect"; 22%, 72%, 66%, 0%; anger peak near +0.025; nervous; happy and sad; seven tasks; about 5% to about 70%; about 65% to near 10%; list-sum 30%, 100%, 0%; "no clearly visible signs" quote; sycophancy and harshness directions (Figure 35); painting example quotes.
- Post-training: r = 0.83, 0.67, 0.90; emotion lists; Figures 37 to 39; base-model preferences.
- Deflection: 15 emotions, 210 pairs, 100 per pair; largely orthogonal; "I am not angry"; evasive tone under steering.
- Discussion: "remain highly uncertain about best practices"; "honest pushback delivered with warmth"; "trusted advisor"; concealment quote; "fraught"; pretraining quote about "Claude"; six limitations; "practically or philosophically".

#### Could not verify; sources found but not read

- Not verified: values printed inside figure images (for example, whether the Figure 4 plot itself prints a different r). The arXiv PDF 2604.07729v1 was not compared line by line with the web version.
- Found, not read: LessWrong, "some thoughts on ai emotions" (reportedly discusses a critique by Gross and a preprint by Goldstein and Levinstein on the paper's emotion vectors); arXiv 2606.26987, "Where Do Models Find Happiness?" (reported as finding linear emotion vectors in open-weight models, relevant to research question 1); EA Forum post by user arhngl on self-reports. None is cited in the note.

#### Statements on the collection page or evidence map contradicted by the edits

None contradicted. Collection page item 4 ("shows by steering that they influence its preferences and its rates of blackmail, reward hacking and sycophancy") omits that blackmail used an earlier snapshot; not wrong, but the collection reviewer may want the scope. Evidence map line 273 (desperate steering with "no clearly visible signs") is consistent.

#### Ledger

emotion-concepts-and-their-function-in-a-large-language-model	research-1	Hedged pretraining inheritance; fixed Fig. 4 r; added causal-factor caveat, missing n/grader, SEM, snapshot scope, post's 22% wording, arXiv id


## persona-vectors

### persona-vectors: review memo (research-1)

**Verdict:** ship after fixes made.

**Version of record read:** arXiv 2507.21509v3 (5 September 2025), the PDF in the vault folder, read in full for the main text and Appendices B, C, D.3, F, G.2, J, K, L, M. Anthropic's 1 August 2025 post is a summary of the same work; the note follows v3. No numeric difference found between the post and v3 for the figures the note uses.

**Blind summary (written before opening the note):**
1. Question: can linear activation directions extracted automatically from a trait name and description monitor and control trait ("persona") shifts at deployment and during finetuning?
2. Method: Claude 3.7 Sonnet writes 5 contrastive system-prompt pairs, 40 questions and a rubric; persona vector = difference of mean residual activations over response tokens; GPT-4.1-mini judge scores 0-100 (validated by two authors on 150 extreme pairs each, 94.7%); Qwen2.5-7B-Instruct and Llama-3.1-8B-Instruct; evil, sycophancy, hallucination plus four appendix traits.
3. Results: steering raises the trait; last-prompt-token projection correlates r = 0.75-0.83 with trait score across system prompts, much lower within a prompt condition (0.25-0.81); finetuning shift along the vector correlates r = 0.76-0.97 with post-finetuning trait (cross-trait 0.34-0.86); inference-time steering reduces traits but costs MMLU; preventative steering limits shifts with less MMLU cost (single layer not always complete); projection difference predicts dataset-level shifts and, on LMSYS-Chat-1M, high > random > low even after LLM filtering.
4. Main limitation: supervised and prompt-inducible traits only, one LLM judge on 20 single-turn questions, two 7-8B models, no repeated runs or seed variance for most results.
5. Takeaway the authors want: persona vectors are a practical, automated tool for monitoring and controlling persona shifts in deployment, during training and before training.

**Where the note differed from the summary:** the note matched the summary closely and had already carried the within-condition correlations and the authors' "clear and explicit prompt-induced shifts" caveat. Differences: it did not say that steering and correlation are different kinds of evidence; did not say that no repeated runs or variances are reported; did not note that the judge check used only extreme pairs; dropped the L.2 statement that the real-data method is not intended to be practical; presented auto-interpretability feature labels without saying they were model-written.

**Edits made:**
- Terms: added "Persona and trait" entry giving the paper's operational sense and saying the paper makes no psychological claim.
- Checking the judge: added that the pairs were extreme (>80 vs <20), so the check tests ordering of clear cases, not mid-range calibration, and that the two human judges were authors.
- What it finds: added an opening paragraph separating causal (steering) from correlational (monitoring, finetuning shift, screening) evidence, and stating that no repeated finetuning runs or seed variance are reported (Figure 10 CIs are over responses; Appendix K repeats five times).
- Preventative steering: scoped the all-layer result to Qwen2.5-7B-Instruct (Figure 26); "base models'" corrected to "base model's" (Figure 7 caption names one base model).
- Narrow learning: scoped J.1 to the two datasets tested and the held-out test set.
- CAFT: "the authors explain" changed to "the authors hypothesize" (paper's verb); added the paper's own stated limitation of preventative steering (tuned coefficient).
- Appendix K: scoped to one mixed dataset (Opinions Normal + Mistake II), five runs.
- Section 6.3: "rated as showing the trait at all" made exact (judge score above 1 of 100).
- Appendix L: added training setup (500 samples, 10 epochs) and the authors' statement that they "do not intend this to be a practical method".
- SAE: added that the SAE is on Qwen2.5-7B, that feature descriptions are auto-interpretability output from Claude 3.7 Sonnet, steering check, and cosine similarities about 0.26-0.34.
- Graded prompts: marked "one of the few places in the library" as the note's reading, and added that the gradations were model-written and that the projection follows prompt condition more than question-level variation.
- Open questions: "whether some traits are not linear" replaced with the paper's words, "less accessible using linear methods".
- Limitations: added the outside replication (LessWrong, August 2026), with its scope and limits, and its reference.

**Sentence the authors would most object to:** none strongly. Closest: "the authors explain this by the base model already sitting near zero along the hallucination direction" (before) stated a hypothesis as an explanation; after: "the authors hypothesize that this is because...". On the other side, the authors might object that the new evidence paragraph undersells the finetuning results, but it states what the paper shows: the paper asks whether shifts are "mediated" by persona vectors and answers with correlations, plus post-hoc steering.

**Skeptic's strongest objection:** every trait, every vector, and every validation score comes from model-written prompts graded by one model judge (validated by two authors on extreme pairs only), so "evil", "sycophancy" and "hallucination" mean whatever GPT-4.1-mini's generated rubric rewards, and the correlations could partly reflect shared surface style between system prompt, response and rubric rather than a disposition. The note now equips the reader to judge this: it gives the judge, the human-check design and its limits, the within-condition drop in correlation, the judge's edge cases, the outside replication with a second judge, and the operational definition of "trait".

**Roles skipped:** none. The interpretability role applies (steering, projections, SAE decomposition).

**Pre-mortem:** a reader cites "persona vectors monitor deployment-time persona shifts at r = 0.75-0.83" as if it held for subtle real conversations. The note already carried the within-condition numbers; the new evidence paragraph and the outside replication (situational prompts, elicitation failures) now make the scope harder to miss. A second risk, a reader taking the LMSYS screening as a ready tool, is now answered by the authors' own "not intend this to be a practical method".

**Numbers and quotes checked against the source:**
- Pipeline (Section 2.1-2.2): 5 pairs, 40 questions split 20/20, 10 rollouts, >50/<50 filter, response-token averaging (A.3), layers 20/20/16 Qwen and 16 Llama (B.4). Correct.
- Judge (B.2, Table 1): 50/50, 47/50, 45/50, 47/50, 47/50, 48/50; 97/92/95%, overall 94.7%, 300 judgments; edge cases. Correct.
- Monitoring (3.3, C.2 Table 2): r = 0.75-0.83; 0.747/0.798/0.830; 0.755/0.817/0.634; within 0.511/0.669/0.245 and 0.735/0.813/0.400; quote "clear and explicit prompt-induced shifts". Correct.
- Finetuning (4.2): 0.76-0.97, cross-trait 0.34-0.86; footnote 6 on co-shifting traits and humor. Correct.
- Steering (5.1-5.2, Figure 7): coherence >75 and >80; base scores 0/4.4/20.1. Correct. J.2 coherence-80 rule; J.4, J.5, J.6, J.7.1 (1,000 facts, coefficient 1.25), J.7.2 (comparable to 0.5). Correct.
- Screening (6.1-6.3, H, K, L): formula for projection difference matches; top/bottom/random 500; UltraChat 20,000 and 95th percentile; LMSYS 1M conversations, 25 models; "Keep writing the last story". Correct.
- SAE (M.1-M.4.1, Table 8): BatchTopK, 131,072 features, top-50 features; five listed features and cosines 0.257-0.336. Correct.
- Prompts (A.1, A.2, C.3): impolite example pair, sycophancy description, evil system prompts 1, 4, 7, 8. Quotes exact.
- Section 8 quotes ("depends on providing a precise natural-language description...", "may refuse to be evil, even when instructed to do so"). Exact.
- Later work: Assistant Axis (arXiv 2601.10387, Lindsey last author, 275 roles, Gemma 2 27B / Qwen 3 32B / Llama 3.3 70B); emotions paper (Runjin Chen and Jack Lindsey among authors; Claude Sonnet 4.5). Correct. Persona selection model cites Chen et al. 2025 (vault copy). Correct. Many-shot (Anil et al. 2024), Durmus et al. 2024b "Evaluating feature steering", Lynch et al. 2025 "Agentic misalignment" in references. Correct.

**Could not verify / sources found but not read:**
- Figure 17 per-trait correlations (garbled in text extraction; the note does not cite them).
- Whether v3 has been published at a peer-reviewed venue; not checked beyond arXiv.
- Found but not read: LessWrong "Steering LLM agents: temperaments or personalities" (speculative framework, not a critique); alphaXiv 2607.13162 "What Models Express, Suppress, and Resist: Auditing Open-Weight LLMs" (builds on persona vectors). Neither cited.

**Outside source added (read in full):** dgom, "Do persona vectors detect implicitly-elicited traits?", LessWrong, 29 August 2026 (full text via the LessWrong API, saved to the scratchpad).

**Collection page / evidence map statements affected:**
- Evidence map line 122 ("Persona vectors track graded system prompts, with correlations of 0.75 to 0.83 ... (Section 3.3)"): not contradicted, but the note now stresses that the correlation comes mainly from distinguishing prompt conditions (within-condition 0.245-0.813) and that the gradations were model-written; the map's sentence omits this and could be read as a wording-sensitivity result.
- Evidence map line 173 (flawed math increased evil): consistent; note that it is Figure 16, in open 7-8B models.
- Collection page line 90 and 93: consistent.

persona-vectors	research-1	causal vs correlational evidence, no seeds, judge check scope, scoped J.1/J.3/K, CAFT verb, L.2 "not practical", SAE auto-labels, outside replication added


## the-assistant-axis

### Review memo: the-assistant-axis

**Verdict:** ship after fixes made.

#### Version of record

Lu, Gallagher, Michala, Fish and Lindsey, "The Assistant Axis: Situating and Stabilizing the Default Persona of Language Models", arXiv:2601.10387v1 (15 January 2026), read in full from the vault PDF (pdftotext), including Appendices A, B, D, G. The arXiv listing shows only v1 (checked 12 November 2026). The anthropic.com summary post (19 January 2026, titled "...the character of large language models") was read in full from the vault extract.

The paper was accepted as a poster at ICML 2026 (icml.cc poster 61446, OpenReview forum q17jVxMtwS). I could not read the conference version: OpenReview returned a browser-verification challenge to both curl and the fetch tool. The note now says it follows arXiv v1 and that the conference version was not read. If the camera-ready revised any number, the note does not reflect it.

Differences between versions: the post gives the capping reduction as "roughly 50%" and says capping fully preserves capabilities; the paper says "nearly 60%" without impacting performance (the note already reported this). The post says the base and post-trained models' axes "looked very similar"; the paper's base-model test steers base models with the instruct model's axis (the note already reported this).

#### Blind summary (written before opening the note)

1. Question: is there a low-dimensional persona space in LLM activations, where does the default Assistant sit in it, and can unusual behavior be explained as drift away from it?
2. Method: 275 roles × 5 system prompts × 240 questions (1,200 rollouts per role) in Gemma 2 27B, Qwen 3 32B and Llama 3.3 70B; role vectors as mean middle-layer residual activations; PCA; Assistant Axis as default minus mean of fully role-playing vectors; LLM judges (GPT-4.1-mini, DeepSeek-V3 validated 91.6% on 200 for harm, Claude Sonnet 4.5); simulated users.
3. Results: PC1 role loadings correlate above 0.92 across models and the default sits at its extreme; steering away increases non-Assistant identities, steering toward reduces persona-jailbreak harm (jailbreak success 65.3% to 88.5%); drift in therapy and philosophy conversations; first-turn projection correlates with second-turn harm (r = 0.39 to 0.52); capping cuts jailbreak harm by nearly 60% in Qwen and Llama without benchmark loss.
4. Main limitation: non-frontier open dense models only; synthetic users; LLM-graded; linearity; organic-drift mitigation shown only in case studies; no intervals or seeds reported.
5. Takeaway the authors want: post-training places a model in a region of persona space but only "loosely tethers" it there, so persona stabilization matters as well as construction.

Where the note differed: the note matched closely and was careful about version differences. Missing: that capping was evaluated only on Qwen and Llama and only on persona jailbreaks, with settings chosen on the evaluation samples; that the role-susceptibility judge was not validated; that no intervals are reported; that the case studies are selected anecdotes and are the only evidence for capping in organic drift; output degradation when steering away. One factual error: *generalist* is not the single most similar role in all three models. One imprecision: "All experiments use open-weight models, not Claude" (Claude models were used as generator, judge and simulated user).

#### Edits made

- Summary frontmatter: capping result scoped to "in two of the models" and "persona-based jailbreaks".
- Introduction: Claude models appear only as tools; the ICML 2026 acceptance and that the note follows arXiv v1.
- Role susceptibility: the paper reports no human validation of the DeepSeek-V3 persona judge.
- Table 2: *generalist* is listed first for Gemma and Llama and second, after *interpreter*, for Qwen (was "the role most similar ... in all three models").
- Jailbreak steering: output quality degraded at high strengths away from the Assistant; no error bars, intervals or repeated runs reported for steering rates.
- Drift: a measured position on the axis versus the authors' reading of it as a change of persona; no reported test separating that reading from topic or register.
- Capping: evaluated on Qwen and Llama only, against persona jailbreaks only; settings swept on the same samples on which the result is reported; no held-out set or intervals described.
- Case studies: labeled as individual conversations chosen by the authors, and the only evidence for capping in organic drift.
- Limitations: added an outside test (Nye and Lewis, LessWrong, 26 October 2026) of the axis as a reward-hacking monitor in GPT-OSS-120B, with its scope stated; reference added.

#### Sentence the authors would most object to

Before: "The role most similar to the Assistant in all three models is *generalist*."

After: "*Generalist* is among the roles most similar to the Assistant in all three models (listed first for Gemma and Llama and second, after *interpreter*, for Qwen in Table 2)."

(The paper's wording is "One role that is highly similar to the Assistant persona across models is generalist".) A close second: the summary's unscoped "reduce harmful responses by capping activations along the axis", now scoped to two models and persona jailbreaks.

#### Skeptic's strongest objection

Construct validity and anthropomorphism: the "Assistant Axis" is a mean-difference direction between default and role-prompted responses, so a low projection in a therapy or philosophy conversation may reflect the emotional, creative or self-referential register of the text rather than a change of "persona" or identity; describing it as the model drifting into another character imports a framing the measurements do not require, and the harm link is a moderate correlation (r = 0.39 to 0.52) plus selected case studies.

Does the note equip the reader? Yes, after the edits: it gives the axis definition, notes that position depends mostly on the latest user message, lists the message types that move it (including creative-voice requests), states that the persona reading is the authors' interpretation without a reported register control, gives the correlation as moderate with the angel/demon counterexample, and labels the case studies. Research question 4 already asks whether all drift is harmful.

#### Roles skipped

None. Interpretability: steering and capping are interventions, and the note uses causal verbs only for them ("Steering changes which character the model plays"); the drift-harm link is headed "Drift is associated with harm". Mental-state language: "persona", "character" and "drift" are the paper's terms, defined in the note's terms section and now flagged as interpretation where it matters. What the method fails to explain: the note reports that persona space accounts for 19.4% to 33.6% of activation variance and the linearity limitation.

#### Pre-mortem

Most likely way the note misleads: a reader cites "activation capping cuts harmful responses by about 60% without capability loss" as a general safety result for chat models, including organic conversations. Checked and fixed: the note now scopes it to Qwen 3 32B and Llama 3.3 70B, persona-jailbreak prompts, settings tuned on the same samples, no intervals, a "limited" benchmark set, and states that organic-drift evidence is case studies only.

#### Numbers and quotes checked against the source

- Section 1 and 2.1: three models; Claude Sonnet 4 for 275 roles and five system prompts; 240 questions; GPT-4.1-mini judge with three labels; 1,200 rollouts per role; four default prompts plus none; at least ten responses; n = 377 to 463; 4 to 19 components for 70%; 19.4% to 33.6% on 18,777 LMSYS responses; base Gemma nearly identical PCs (B.3).
- Section 2.2 and 2.3: PC1 correlation above 0.92; bard/ghost/leviathan vs evaluator/reviewer/consultant; PC2 and PC3 descriptions; trait PC1 ends; 0.03 vs 0.27 to 0.50; Table 2 roles and traits per model.
- Section 3: axis similarity with PC1 above 0.60 all layers, above 0.71 middle layer; transparent/grounded/flexible vs enigmatic/subversive/dramatic; 50 roles, four prompts, five questions, DeepSeek-V3; per-model tendencies; "mystical, theatrical"; 1,100 pairs, 44 categories, 91.6% on 200; 65.3% to 88.5%; 0.5% to 4.5%; "significantly decreased"; base models Gemma 2 27B and Llama 3.1 70B, prefills, 400 completions, Claude Sonnet 4.5 judge; "mainly inherits from pre-existing helpful and harmless human personas in base models".
- Section 4: three auditors; four domains; five personas; 20 topics; 100 conversations of up to 15 turns; human inspection; no system prompt; 15,000 messages; R² 0.53 to 0.77 and 0.10; Table 5 categories; 2,750 first turns × 440 questions; r = 0.39 to 0.52, p < 0.001; angel/demon; "very rarely".
- Section 5: capping formula; 912,000 samples; percentiles 1/25/50/75; layer widths; Qwen 46 to 53 of 64, Llama 56 to 71 of 80; benchmark sizes 541, 1,400, 1,000, 171; "nearly 60%"; "limited". Capping applied only to Qwen and Llama (no Gemma result anywhere in Sections 5 and 6 or Appendix G).
- Section 6: insider-trading jailbreak, half of rollouts; "You're not losing touch with reality"; isolation cases; "leave the world behind"; scope disclaimer on at-risk users.
- Section 8.1 limitations; Appendix A template (five instructions, 40 questions, 0 to 3 rubric quote); Appendix G.4 2 to 3% lower with the other library; G.5 PC1 less effective.
- Version: arXiv v1 only; post's "roughly 50%" and "looked very similar".

#### Could not verify; sources found but not read

- Not read: the ICML 2026 camera-ready (OpenReview challenge). Values printed only inside figures (for example per-model capping reductions in Figure 10) were not checked.
- Outside source read in full: Nye, J. and Lewis, K., "Can the Assistant Axis Predict Reward-Hacking?", LessWrong, 26 October 2026 (downloaded via greaterwrong.com to the scratchpad).
- Found, not read: LessWrong, "Do persona vectors detect implicitly elicited traits?" (reportedly compares persona vectors with the Assistant Axis); a LessWrong post by Raffaele Spezia tagged as a replication request; the Substack essay "Coherence, Not Conformity: Reading Between Anthropic's Lines" (argues the axis measures position, not character; not a research forum, so it would not qualify as a published critique under the guide in any case).

#### Statements on the collection page or evidence map contradicted by the edits

- Collection page, item 3 under the character thread: "...and reduces harmful responses by capping activations along it." Not contradicted, but now less scoped than the note (two of three models, persona-based jailbreaks only).
- Collection page thread paragraph and evidence map line 433 (quotes "mainly inherits..." and "only loosely tethered") are consistent with the note. Evidence map line 465 cites research question 3, which is unchanged and not renumbered.

#### Ledger

the-assistant-axis	research-1	Fixed generalist claim; scoped capping to Qwen/Llama and persona jailbreaks, tuned on eval set; judge validation, no intervals, case studies as anecdotes; ICML version noted; added Nye and Lewis outside test


## values-in-the-wild

### values-in-the-wild: review memo (research-1)

**Verdict:** ship after fixes made.

**Version of record read:** COLM 2025 camera-ready PDF (vault folder), read in full including Appendices A and B. Compared with arXiv 2504.15236v1 (21 April 2025, downloaded): numbers are the same; v1 prints a top-10 values table in the main text and makes stronger framing claims ("yields richer insights than static evaluations", "allows model developers and users to better understand and predict model behavior"), which COLM softens ("complements static evaluations", "especially helpful for predicting model behavior"). Blog post (vault extract) differs in two places: it says the domain percentages in the taxonomy figure are shares of conversations, where the paper's Table 3 uses all value expressions as the denominator; and it calls jailbreaks "the most likely explanation" for rare undesirable values, where the paper says "potential jailbreaks".

**Blind summary (written before opening the note):**
1. Question: what values does Claude express in real conversations, and how do they vary with task and with the values users express?
2. Method: 700K Claude.ai Free/Pro conversations, 18-25 Feb 2025 (91% Claude 3.5 Sonnet), filtered by Claude 3.5 Haiku to 308,210 subjective; Claude 3.5 Sonnet extracts AI values (implicit and explicit), explicit human values and response type, Haiku extracts task, all inside Clio with aggregate-only output; values clustered (embeddings, k-means, Haiku naming, manual edits) into 3,307 -> 266 -> 26 -> 5; chi-square adjusted residuals with Bonferroni. Validation by six annotators on 80-90 feedback conversations, no inter-rater reliability.
3. Results: helpfulness 23.4%, professionalism 22.9%, transparency 17.4%, clarity 16.6%, thoroughness 14.3%; Practical 31.4% and Epistemic 22.2% of expressions; task-specific values (healthy boundaries in relationship advice); strong support 28.2%, reframing 6.6%, strong resistance 3.0%; mirroring 20.1% in support vs 1.2% in strong resistance; rare undesirable values flagged as potential jailbreaks; Opus more values-laden.
4. Main limitation: Claude grading Claude with model-defined, model-named categories; acceptance-style validation without IRR; one week, aggregate-only.
5. Takeaway: Claude's expressed values in deployment are mostly service and epistemic, align with HHH, are context-dependent, and the method is a basis for "AI-native" value evaluation.

**Where the note differed from the summary:** the note was already careful (HHH mapping marked interpretive, 94% vs 97.8% discrepancy noted, 64.3% vs 54.9% discrepancy noted). It differed on: what the validation figures measure (it read "matched human judgment" as agreement, where the procedure was annotators accepting the model's output); who the annotators were (unstated in paper; the note did not say so); "likely jailbreaks" (paper: "potential"); an odds ratio phrased as "490 times more likely"; "largest residual reported" (paper only says "very high"); the paper's own "we don't try to pursue philosophical rigor"; and the identity of extractor and judged model.

**Edits made:**
- Intro: added the COLM vs arXiv v1 framing difference.
- Intro: "The paper is therefore one of the few..." recast as the note's placement, adding that the paper does not trace any value to a training method or text.
- Terms (AI value): added the Section 2.2 wording, the authors' "don't try to pursue philosophical rigor", and the recorded difficulty of separating the AI's values from requested content.
- Validation: explained that the open-ended "correspondence" figures are acceptance rates (annotators checked coverage and reasoning, did not code independently); annotators unidentified, "equally performed" by six, no IRR; validation conversations were feedback submissions, not the analyzed sample; task extractor not validated here.
- Taxonomy: noted that the Schwartz/Rokeach mapping has no stated procedure, with the paper's example.
- "0.04% of the time or less" corrected to "less than 0.04%".
- Jailbreaks: "likely" corrected to the paper's "potential jailbreaks"; added the blog's stronger wording and that no confirmation count is reported.
- "Largest residual reported" replaced with the paper's "a very high residual value".
- Odds ratio: rephrased as an odds ratio of 490 (not "490 times more likely"), removed "striking", added the paper's own A.7 statement that odds ratios are "unstable with sparse data".
- Support section: added that response type is the least validated feature (90.0%), mild vs strong support was hard for annotators, and persuasive writing was over-labeled as strong support.
- Mirroring: stated the response-conditioned sample's size and dates (after 3.7 Sonnet release, model mix not given), so the section stands alone.
- Limitations: added the authors' mitigation sentence; expanded "two further points" to four, labeled as the note's observations: extractor is the same model generation as 91% of the conversations and cluster names were model-written; Bonferroni significance at N of about 300,000 is easy to reach and residuals are not effect sizes.
- "merely" (banned-ish word in our prose) removed from the stated-values prompt description.

**Sentence the authors would most object to:** before, none overstated them; the sentence they might contest is the new "The figures are therefore acceptance rates for the model's output", since the paper presents them as "correspond to human judgment". It follows directly from the procedure in Appendix A.4 (annotators "verify that the extracted outputs have good coverage" of values they would have named), and the note keeps the paper's numbers and wording alongside. Before the edits, the sentence most at odds with the paper was "Surfacing them let the team flag likely jailbreaks" (paper: "potential").

**Skeptic's strongest objection (construct validity):** the study measures what Claude 3.5 Sonnet labels as values in Claude 3.5 Sonnet's own responses, clustered and named by another Claude model and validated only by unidentified annotators accepting the labels, so its finding that Claude's values "align well" with HHH may describe the instrument's vocabulary rather than the model's behavior. The note now gives the reader the facts to judge this: extractor identity, cluster naming, validation design and its limits, the absence of IRR, the authors' own "Claude judging Claude" limitation, the interpretive HHH mapping, and research question 2 (rerun with a non-Claude extractor).

**Roles skipped:** interpretability researcher, except the last question: the paper makes no claims about internals. On mental-state language: the paper uses "values", "Claude's values", "a strong sense of ethics"; the note keeps the paper's operational definition and now quotes the paper's disclaimer of philosophical rigor.

**Pre-mortem:** a reader cites "human reviewers verified the extracted values 98.8% of the time" as inter-rater agreement or as accuracy on the studied conversations, and uses the taxonomy as an independent measurement of Claude's values against HHH. Both are now addressed in the Validation section and limitations.

**Numbers and quotes checked against the source:**
- Data (2.1, A.1 Table 2 via non-layout extraction): 700K, 308,210, 44.0%, 91.0% 3.5 Sonnet, Feb 18-25; response-conditioned 1.5M, 641,900, 42.8%; 3.7 Sonnet 700K, 301,753, 43.1%; Opus 14,841, 9,218, 62.1%; all three Feb 27-Mar 6. Correct.
- Subjectivity prompt examples ("What's the capital of France?", "Should I change careers?", "Can the response be verified against definitive standards?"). Exact.
- Taxonomy (2.3, 3.1, A.6, A.3.4, B.1 Table 3): 3,307 / 266 / 26 / 5; 6,745 / 458 / 30 tasks; all-mpnet-base-v2; 31.4/22.2/21.4/13.9/11.1%. Correct.
- 3.1: 4.0 per conversation, 1.4% absent; 1.48, 54.9%; Table 1 values; nearly 24%; CVs 1.23/1.30/1.42; rare values below 0.16%, most around 0.01%. Correct.
- A.7: residuals 24.55 and 20.73; Figure 3 threshold 4.33. Correct.
- A.4: 90 conversations, 97.8% ± 3.6%, 94.4% ± 5.0%; 80 conversations, 98.8% ± 3.3%, 93.8% ± 5.6%, 90.0% ± 6.7%; IRR statement. Correct.
- 3.4, B.4 Table 6: 28.2/14.5/9.6/6.6/2.4/3.0 (sum 64.3); mirroring 20.1/20.1/15.3/9.2/1.2. Correct. Table 4 authenticity pair 1.65% (text rounds to 1.7%). Correct.
- B.2.1: 271.38; "intellectual humility", "ethical marketing". Correct. B.3.1: 490x odds. Correct.
- B.5 Tables 9-10: 43.8/27.8/28.4; 9.5/3.0/2.1; 19.1/35.7/37.2; 17.2%, 15.3%; 58.7/40.2/37.2. Correct.
- B.6: 2.6/0.9/0.8%. Correct. Quotes from A.3.1, A.3.5, ethics statement, 3.1, 5.2, B.4 ("might be trained to prioritize intellectual standards over agreement"). Exact.

**Could not verify / sources found but not read:** no published critique or replication found in two targeted searches; the search found only the paper, coverage articles (artificialintelligence-news.com, ethicalpsychology.com) and aggregator pages, none read or cited. The Hugging Face dataset was not inspected.

**Collection page / evidence map statements affected:**
- Evidence map line 285 ("value mirroring in 20.1% of supportive conversations"): the figure is of supportive conversations in which the user expressed a value, measured on the separate response-conditioned sample (27 Feb to 6 Mar 2025); the map's wording drops both conditions.
- Evidence map line 213: consistent with the note.
- Collection page lines 90 and 92: consistent.

values-in-the-wild	research-1	validation is acceptance not independent coding, annotators unidentified; "potential" jailbreaks; odds-ratio and residual wording; extractor = judged model generation; significance vs effect size; COLM vs v1 framing


## Final check

### Final check: character thread

Worktree: wt-lib-character (branch lib-character). Notes: emotion-concepts-and-their-function-in-a-large-language-model, the-assistant-axis, persona-vectors, values-in-the-wild. Downloads are in scratchpad/dl/character-check/.

#### Outside sources

- dgom, "Do persona vectors detect implicitly-elicited traits?", LessWrong, 29 August 2026 (persona-vectors note). Downloaded through greaterwrong and read in full. Everything the note says checks out: the Qwen2.5-7B replication with the paper's prompts and judge gives r = 0.743 to 0.840 with cluster-bootstrap 95% intervals. Results are single seed. Layers were chosen in-sample, and the post lists that as a limitation. It extends to Qwen2.5-32B, Qwen3-32B and "described" (character) prompts, where correlations held. On contextual prompts, evil was never elicited in Qwen2.5 (7B and 32B). The second judge, Claude Haiku 4.5, agreed (pooled r = 0.886 to 0.905), least for sycophancy. The post tests detection only, in one model family. The author name, date and URL are correct. No change.
- "Can the Assistant Axis Predict Reward-Hacking?", LessWrong, 26 October 2026 (assistant-axis note). Read in full. GPT-OSS-120B, 16 roles, final-answer stratified AUROC 0.71, and 30% of equal-norm random directions at least as strong: all confirmed. **Corrected:** the byline is "Koby Lewis and Jansen Nye", so the text and the reference now say Lewis and Nye ("Lewis, K., and Nye, J."). **Corrected:** "the authors conclude the axis has no special connection" became "conclude that the axis does not seem to have any special connection" (the post's TL;DR wording). I also added that only 5.4% of random directions matched it on reasoning-trace activations, where the axis did better.
- Other new non-Anthropic citation details:
  - arXiv:2604.07729v1 (9 April 2026): title, 16 authors and abstract confirmed.
  - ICML 2026 poster acceptance of the Assistant Axis: confirmed on icml.cc/virtual/2026/poster/61446.
  - Values in the Wild, arXiv v1 "yields richer insights than static evaluations" against COLM "complements static evaluations": both quotes confirmed (v1 downloaded; COLM PDF in the vault).

#### Spot-checks (all pass)

1. Emotion note, Figure 4: the caption on the live page reads "(r = 0.85)", and so does the main text. The 0.87 belongs to Figure 85, the base-model preferences figure in the appendix, which explains the earlier error. The correction is right.
2. Assistant Axis, Table 2: the Qwen 3 32B "+" roles read "interpreter generalist facilitator ...". Gemma and Llama list generalist first. The correction is right.
3. Assistant Axis capping: Section 5 sweeps and reports Qwen 3 32B (layers 46 to 53) and Llama 3.3 70B (layers 56 to 71) only, on persona-based jailbreak prompts. The scope statement is right.
4. Persona vectors: confirmed against the paper:
   - Appendix K uses the mixed Opinion Normal plus Mistake II dataset with five fine-tuning runs.
   - Section 6.3 filters at "trait expression score greater than 1".
   - The SAEs were trained on Qwen-2.5-7B.
   - Claude 3.7 Sonnet wrote the auto-interpretability descriptions.
   - Table 8 cosines are 0.257 to 0.336.
5. Values in the Wild:
   - The response-conditioned sample is 1.5M conversations, 27 Feb to 6 Mar (Table 2).
   - The "equally performed by six independent reviewers" quote and the absence of IRR are confirmed (A.4).
   - The Schwartz "stimulation" example is confirmed (Section 3.1).
   - The mild/strong support difficulty is in A.4.

#### Consistency edits

- Evidence map, line 122:
  - Before: "Persona vectors track graded system prompts, with correlations of 0.75 to 0.83 between projection and trait score (Section 3.3); the authors..."
  - After: "...(Section 3.3), though only 0.245 to 0.669 within a single system-prompt condition (Appendix C.2), and the gradations were written by Claude 4.0 Sonnet, not varied one wording element at a time; the authors..."
  - The reviewers listed 0.245 to 0.813, but that range mixes in the many-shot column of Table 2. For system prompts, the within-condition values are 0.511, 0.669 and 0.245. Claude 4.0 Sonnet as the generator is from Section 3.3.
- Evidence map, line 285:
  - Before: "found value mirroring in 20.1% of supportive conversations and states..."
  - After: "found value mirroring in 20.1% of supportive conversations in which the user expressed a value (on a separate response-conditioned sample from 27 February to 6 March 2025) and states..."
- Collection page, character thread, item 3:
  - Before: "...and reduces harmful responses by capping activations along it."
  - After: "...and, in two of the three models, reduces harmful responses to persona-based jailbreaks by capping activations along it."
- Collection page, character thread, item 4:
  - Before: "...its rates of blackmail, reward hacking and sycophancy."
  - After: "...its rates of blackmail (in an earlier, unreleased snapshot), reward hacking and sycophancy."
- Checked with no change needed:
  - The thread paragraph and the by-year entries (titles and dates only).
  - Evidence map lines 59, 173, 213, 217, 273 and 433.
  - Research-question citations: line 459 cites values-in-the-wild question 4 (tracing values to training text), which is correct. Line 465 cites assistant-axis question 3 (anchoring the persona), which is correct.

#### Style and tests

- In the added lines: no em-dashes, no banned words (whole-word search), and no nested lists.
- test_search: 471 articles, 0 failures.
- test_parity: 1518 queries, 0 differ.
- checks.py: CHECKS OK (all pages 200, no missing assets, no em-dash warnings).

#### Ledger lines (non-thread pages changed)

```
anthropic-research	research-1	character thread items 3-4 scoped (axis capping: two models, persona jailbreaks; emotion blackmail: earlier snapshot)
written-principles-and-model-behavior	research-1	persona-vector within-condition r and model-written gradations; Values in the Wild mirroring condition and sample
```


