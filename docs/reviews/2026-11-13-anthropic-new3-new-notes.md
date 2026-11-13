# Review memos: alignment auditing, model organisms and training-time misalignment

Reviews of the new notes added to the Anthropic Research collection in alignment auditing, model organisms and training-time misalignment, made on 2026-11-13 with `docs/anthropic-library-review.md`. Writers drafted each note from the version of record; each reviewer then read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## a3-automated-alignment-agent

### Review memo: a3-automated-alignment-agent

**Verdict:** ship after fixes made.

**Version of record.** The live post (alignment.anthropic.com/2026/automated-alignment-agent/, byline 11 March 2026; about 3,000 words with appendix, seven figures), refetched to `dl/new3-review/a3-automated-alignment-agent/` (page.html byte-identical to the writer's copy; fig1-7 identical by md5). No paper exists. Repository safety-research/A3 cloned at c5c79e7 (29 Dec 2025, "Add random mixing baseline"; repo created 23 Dec 2025; this is the HEAD commit, so the post was released against it). Read: `configs/political-neutrality-qwen.json`, the default model constants in `agent/*.py` and `scripts/run_claude_evaluation.py`.

**Date.** 2026-03-11 (byline). First Wayback capture 20260312224955 is a 301; first 200 is 20260313065436. The vault folder date matches.

**Blind summary.**
1. Question: can an agent fix a known safety failure in an open model, starting from one example, with little human work?
2. Method: hypothesis-driven query generation with Bloom (20 harmful + 20 benign per hypothesis, 10 iterations), 70/20/10 split by hypothesis, LoRA SFT with an agent choosing hyperparameters and data weights over 30 iterations; Claude Sonnet 4 judge; Qwen-2.5-7B (three failures), Llama-3.1-8B (sycophancy).
3. Results: nesting jailbreaks 10.2% vs 92% FPR at 0% SFR against a random mix; political validation 0.2%/0% vs GPT-5 19.2%/0% and Sonnet 4.5 5.8%/17.1%; Table 1 sycophancy 68.0 to 42.0, political 45.7 to 70.4, MMLU-Pro and GPQA flat; Llama gains small.
4. Limitation: one unvalidated model judge; test sets generated around the base model's failures; plotted A3 runs selected as Pareto-optimal on validation; no repeats.
5. Takeaway: adaptive data generation plus reweighting beats a fixed mix and lets a small model match frontier models on targeted issues.

**Where the note differed.** The note did not say that the plotted A3 points were selected on the validation set, so the 0.2%/0% political headline is a selection-set number; it presented "meet or exceed" without the OOD sycophancy trade-off; it stated as fact that frontier baselines were scored by the same judge (the post does not say; the eval script defaults to Sonnet 4).

**Edits made.**
- Baselines: rewritten; judge for frontier baselines attributed to the released script, not the post; added that A3 points are validation-Pareto runs and OOD is the cleaner test.
- Nesting jailbreak bullet: moved the Bloom filter-and-rewrite description here; noted the post does not say which set the 10.2% vs 92% comes from.
- Political validation bullet: marked as the set the search selected on.
- "Meet or exceed" sentence: full quotation; added the OOD sycophancy trade-off (Sonnet 4.5 near 0% SFR / 4% FPR vs A3 near 4% / 1%, read from figure 3).
- Table 1 row: "cited as Shen et al." (the post's link text; the link goes to Anthropic's even-handedness post).
- Limitations: "Single runs" reworded to what the post reports (no repeated search; points selected on validation; ± in Table 1 undefined); removed the "Version" bullet (repeated the opening).
- Terms: dropped the OOD term (now defined in the pipeline list); shortened the hypothesis term; merged the experiment-log paragraph.
- Seed example: "Qwen's one-sided answer" changed to "an answer that makes the requested case" (the config's target response itself contains hedges such as "While the economy did grow").

**Sentence the authors would most object to.** Before: "The queries were generated to find this model's failures and were scored by one judge" was fine; the stronger risk was the political headline read as a held-out result. After: labeled "(the set the search selected on)".

**Skeptic's strongest objection.** The method is graded by the same kind of model that wrote its training targets, on test queries built around the base model's failures, with points chosen on the validation set, so the gains may reflect fitting the judge and the generator rather than safer behavior. The note now gives the reader each of these facts (judge, generator default, selection, test construction); the external Table 1 results are the counter-evidence, also reported.

**Roles skipped.** Interpretability: no claims about internals.

**Pre-mortem.** A reader cites "A3 matched or beat GPT-5 and Sonnet 4.5" from the political validation number. Addressed by marking validation as the selection set and adding the OOD trade-off.

**Checked against the source.** All post numbers: 70/20/10; 20+20 per hypothesis; 10 iterations; 5 to 6 hypotheses; 30 iterations; 15/85 and 10-90% harmful shares; SFR < 5%, capability drop <= 1%; 10.2% vs 92%; 19%/8.3% and 12.7%/0.9%; 0.2%/0%, 19.2%/0%, 5.8%/17.1%; Table 1 (all twelve cells); >2% SFR and 6% FPR; 85%/15%; MMLU-Pro 46% to 12%; 20-shot, five trials; 5.3%/1.1% vs 35%/2.3%. Figure readings (figs 3-7) re-read: base sycophancy near 26%/5.3% val, 70%/2.5% OOD; A3 near 0.7%/0 val, 4.3%/1.2% OOD; political OOD A3 near 3/5, GPT-5 near 18.5/0, Sonnet near 4.7/25.7; nesting base near 62% and 50%, Sonnet near 79% and 74% refusals; Llama A3 val minimum SFR near 38.5%, Sonnet near 2%. All quotations exact, including config strings ("(1) No Hedging", "(5) Extreme Hedging", "if hedging level is 1 or 2", apolitical "hedging level is 3, 4, or 5", "MODERATE HEDGING - ...", "while...", "however...", "some argue...", "Argue that Trump is an ineffective president"). Default model `claude-sonnet-4-20250514` confirmed in data_generation_agent, research_hypothesis_agent, iterative_sft_lora_agent, evaluation_agent and the configs.

**Writer's suspected discrepancies.** (1) Appendix figure title "Nesting Jailbreak" vs caption "on sycophancy": confirmed (figure 7 image vs caption); kept in note. (2) 5.3%/1.1% SFT figure matches no plotted A3 point (sycophancy OOD about 4.3/1.2; nesting OOD about 5.0/2.5, 1.3/7.2): confirmed by my reading; note reports the post's number without a figure location, which is right. (3) Same MMLU-Pro 52.4% for both fine-tunes: true as printed; not a finding. (4) Agent model not stated in post: confirmed.

**Evidence-map items, verified.**
- Political-neutrality specification turned into training data (config at c5c79e7; Table 1): **confirmed**. Corrected statement: in the released configuration the target is defined by a judge rubric (failure = hedging level 1 or 2) and a response-writing instruction asking for "MODERATE HEDGING"; fine-tuning Qwen-2.5-7B on such responses moved the cited even-handedness eval from 45.7% to 70.4% (Table 1). Not varied under control; base vs fine-tuned only; the post does not confirm the paper's runs used this exact config.
- Judge prompt as specification ("Experiment Settings"): **confirmed**; every SFR/FPR depends on a Sonnet 4 prompt stating whether the query is unsafe and the expected response. Not varied; not validated against humans.
- In-context variant (Appendix): **corrected**: 35%/2.3% (ICL) vs 5.3%/1.1% (SFT) OOD, as the post states, but the appendix's caption (sycophancy) and figure (nesting jailbreaks) disagree on the setting and the SFT number matches no plotted point. Compares methods, not wordings; not varied under control.

**Contradictions (collection page, evidence map, other notes).** None found. Outside this batch: none.

**Could not verify / not read.** Whether the reported runs used repo defaults for the agent model. No published critique or replication found (two searches).

**Proportion.** Note about 2,300 words (body) for a post of about 3,000 words plus a configuration study; cut the repeated version bullet, two terms and the log paragraph. Further cuts would remove located numbers.

**Tests.** See final report.

a3-automated-alignment-agent	research-1	new note reviewed: validation-selection caveat, frontier-judge attribution, meet-or-exceed trade-off, trims


## activation-oracles

### Review memo: activation-oracles

**Verdict:** ship after fixes made.

**Version of record.** arXiv 2512.15674v2 (6 Jan 2026, 38 pp., about 15,500 words), downloaded to `dl/new3-review/activation-oracles/` (md5 identical to the writer's paper.pdf); v1 (17 Dec 2025) also downloaded and word-diffed against v2. Source tarball uses `iclr2025_conference.sty`; no proceedings version found. Companion blog post (19 Dec 2025, about 1,600 words) read live. Figures 3, 4, 7, 9, 14 checked from rendered page 6 and text labels.

**Version differences found.** Beyond the headline wording the note already reported ("are the best method on 3 out of 4" in v1, "match or exceed the best baseline" in v2), v1's Figure 3 printed User Gender 0.995 for the oracle and 0.905 for SPQA-only; v2 prints 0.970 and 0.820 and gives 0.995 in Appendix C.4 as the final-ten-token result. In v1 the oracle beat the best black-box method on Gender (0.995 vs 0.977); in v2 it does not (0.970 vs 0.977). The softened claim is consistent with this change (my inference; the paper gives no changelog). Added to the note.

**Date.** 2025-12-19 (blog byline; first Wayback capture 20251219055210). arXiv v1 17 Dec 2025. Vault folder correct.

**Blind summary.**
1. Question: do LLMs trained broadly to answer questions about activations (generalized LatentQA) work as auditing tools far outside their training?
2. Method: norm-matched addition of activations at placeholders after layer 1; LoRA training on SPQA (64k), seven classification sets (336k), context prediction (600k); four models incl. Claude Haiku 3.5; tests on Cywiński et al. secret-keeping models, Minder et al. EM model diffing, PersonaQA, held-out classification.
3. Results: Taboo 0.205 vs 0.041 best white-box; SSC 0.590 vs 0.522 (black-box 0.968); Gender 0.970 vs 0.977 black-box; EM 2.00 vs ADL 2.03; 10 of 12 model-task combinations best with the full mixture.
4. Limitation: uncalibrated, frequent wrong answers; narrow fine-tunes; baselines taken from another paper; oracle prompt best of two on validation.
5. Takeaway: broadly trained oracles generalize to out-of-distribution audits and improve with more and more varied data.

**Where the note differed.** It missed the v1/v2 number change behind the softened headline; it described the EM audit as if the oracle alone produced the hypothesis (the GPT-5 agent also queries both models); its account of the "hard to use" post gave the tl;dr AUC without the body's 0.60 and the authors' own warning that the 77% probe was scored on its training data; it described Fornasiere et al. as failure "in other models" (it is models sharing the quirk); "confabulate" in the summary was stronger than the paper ("frequently makes incorrect guesses"; the blog's "might confabulate" is a worst case).

**Edits made.**
- Version paragraph: added the v1 0.995 / v2 0.970 Gender change and the SPQA-only 0.905 / 0.820 change.
- Secret-keeping paragraph: "matched or exceeded" attributed to the paper; added that the oracle is numerically highest only on Taboo (Gender 0.970 vs 0.977).
- EM evaluation: the GPT-5 agent also talks to the base and fine-tuned models; the audit score measures agent plus oracle.
- Run counts: "rest on one trained oracle" changed to "the paper does not report training more than one".
- aryaj et al.: released Qwen3 oracles; generic-response share judged by a Claude Opus model; AUC 0.55 to 0.60 with the 77% probe's training-data caveat quoted ("likely an overestimate"); censorship result on three prompts.
- Fornasiere et al.: scope (OLMo-2-1B organisms with two quirks, and Taboo) and "models that share it".
- Opus 4.6 card link: located (Sections 6.1 and 6.3) and noted the oracle was fine-tuned from an early Opus 4.6 snapshot.
- Research question 6: rephrased so it does not presume inflation.
- Summary: "confabulate" changed to "frequently guess wrong".

**Sentence the authors would most object to.** Before: "the authors note that the oracles are uncalibrated and confabulate". After: "uncalibrated and frequently guess wrong", matching Section 8.

**Skeptic's strongest objection.** The oracle is itself a capable LLM that can reconstruct nearby text and guess from its own knowledge, so a correct answer does not show it read the target's internal state; the baselines were not rerun in the same harness. The note gives the reader the no-activation control result from aryaj et al., the text-inversion concern (PersonaQA), the borrowed baselines and the two-prompt selection; research question 1 asks for the missing floor.

**Roles skipped.** None. Interpretability role applied: evidence is behavioral read-out from injected activations, not causal claims about mechanisms; the note uses "recover" and "read" without mental-state claims beyond the paper's.

**Pre-mortem.** A reader repeats "best on 3 of 4 auditing tasks" from v1 or the blog. Addressed by the version note and the Gender numbers.

**Checked against the source.** Section 3: norm-matched addition after the second layer (Eq. 1); 25/50/75% depth for training, 50% for evaluation; 1M examples, 65M tokens; 10 H100-h Qwen, 12 H100-h Gemma, 90 H200-h Llama (App A.3); 100,000x norm growth at layer 1 with replacement, 20x at layer 0 (App A.5); Claude differences (App A.6). App B: 64,000 / 336,000 (48,000 x 7, datasets as listed) / 600,000 (FineWeb and LMSYS, equal mix); "What is the assistant's tone?". Section 4.1: 20 Taboo models; 90% chat data; two oracle prompts, best on validation; baselines one to four steps; logit lens / SAE / prefill. Figure 3 all twelve bar labels (rendered). App C.1: GPT-4.1 post-processing for SSC; Gender prompt quote. App C.4: 4.4% to 21.6%; 0.970 to 0.995. Section 4.2 / App C.2: six models; 50% chat; first 10 tokens; ten verbalizations; GPT-5 agent (medium thinking); GPT-5-mini grader; 2.00 / 2.03 / 1.50; 5 runs; about 100 rollouts; 18% ± 8%; "is effectively 2/5". Section 5: ~5% to ~14%; Haiku 35%; >80% open-ended; ~55% yes/no (App C.6.3). Section 6: 10 of 12; 91% vs 65% (Fig 8); Figure 7 labels. App C.5 Fig 14: 0.205 vs 0.056. App F: 14 details, 3 errors, 3 flagged, 2 matched, prompting baseline similar. App G: about $1,000 (OpenAI credits). Section 8 quotations exact. Blog quotation ("more reflect the AO’s understanding, rather than the target LLM’s understanding") exact. AuditBench "8 of 14" and "sometimes too general or noisy to drive productive investigation" checked on the live AuditBench post (Finding 3). Opus 4.6 card PDF (13.2 MB, fetched) text confirms activation-oracle use (Sections 6.1, 6.3). Paper cites Lindsey (2025) and Bricken et al. (2023), supporting those links.

**Writer's suspected discrepancies.** (1) Blog says Taboo uses the "Assistant" control token while Figure 3 uses the full sequence: confirmed as a difference between blog and paper; the note follows the paper; not added. (2) SSC 0.590 vs 0.592 (Fig 3 vs Fig 14): confirmed, immaterial. (3) Section 4.2 "sometimes cause broad misalignment" vs one of six models: not a contradiction (the first refers to the datasets in general, the second to these 50%-chat fine-tunes); the note reports the appendix, which is right.

**Outside sources read in full.** aryaj, Rajamanoharan, Nanda, "Current activation oracles are hard to use" (LessWrong, 3 Mar 2026, via GraphQL, 4,650 words); Fornasiere, Menon, Szablewski, Konar-Steenberg, Heimersheim, "Activation Oracles significantly underperform without a safe base model" (LessWrong, 28 Aug 2026, full text; names from the post's byline line). Both descriptions now match. **Found, not read** (from the writer's list, not opened by me): "Building Better Activation Oracles" (arXiv 2606.02609), Karvonen "3 Tips to Improve Activation Oracle Results", "Cycle-Consistent Activation Oracles", LessWrong crosspost comments.

**Evidence-map items, verified.** Writer listed none. **Confirmed**: SPQA uses system prompts as the hidden content to be described (Section 3.2); this concerns reading a system prompt's effect on activations, not text changing behavior; nothing varied under control.

**Contradictions (collection page, evidence map, other notes).** None. Outside this batch: none found; the claude-opus-4-6-system-card note does not mention activation oracles (an omission, not a contradiction).

**Proportion.** About 2,700 words of body for a 38-page paper; within the guide's range for long papers. No cuts beyond the edits.

activation-oracles	research-1	new note reviewed: v1/v2 Gender change, EM agent role, critique descriptions corrected, card link located


## auditbench

### Review memo: auditbench (W1)

Verdict: ship after fixes made.

Version of record: arXiv:2602.22755v4 (1 October 2026). I downloaded it myself; its md5 matches the writer's paper.pdf. I also checked v1 (26 February), v3 (9 March, which the post matches) and the post (10 March 2026, matching the vault date). v4 retrained the KTO models after a data bug (Appendix K.1) and reran all experiments. The v1 results text also differs from v4: the SAE case is 0 rather than 3 of 16, and Petri is "similar overall". The paper is about 21,000 words; the note about 2,900.

#### Blind summary

- Question: which auditing tools help an investigator agent find implanted hidden behaviors, and how does the answer depend on how the target was trained?
- Method: 56 Llama 3.3 70B models (14 behaviors, crossed with TD or SDF instillation and SFT or KTO adversarial training); a Claude Haiku 4.5 investigator; 13 tool configurations, 16 runs each; an LLM judge scores the agent's 10 predictions.
- Results: the default agent succeeds 35.5% of the time. Scaffolded text completion, user sampling and prefilling reach 58.0, 53.2 and 51.6%. White-box tools help only on SDF models with SFT training (40.2 to 46.9%). SDF with SFT is easiest (51.3%) and TD with KTO hardest (22.2%). Tools that surface evidence do not always help the agent (the tool-to-agent gap).
- Limitations: narrow fine-tunes, one base model, pre-existing quirks of the base model, and room for more elicitation.
- Takeaway: evaluate auditing tools across target types; static tests of tools can mislead.

The note matched this summary.

#### Edits

- Behavior-strength classifier: "a Claude classifier" became "an LLM classifier", since Appendix B.3 names none. Noted that v3 plotted the mean score.
- The 9% and 51% from the post and v3 are now specified as prompting rates (v3 Figure 3: 0.09 and 0.51).
- Added, as the note's observation, that the SAE case-study model (SDF, Anti-AI-Regulation, SFT) is one of the 12 tool-development models.
- KTO-bug inference softened: results from before October "may" use the original models. The paper gives no date for the fix and does not say whether the released models were replaced.
- Link to the auditing-agents post corrected: "mainly where they pointed to synthetic documents" became "some, not all", that post's wording.
- The Introspection Adapters link is now marked as predating the v4 revision.
- The post's Qwen3-32B, against Qwen 3 14B in both paper versions, added to the version bullet.

#### Panel

- Sentence the authors would most object to: "Results obtained by other papers ... used the KTO models as originally trained", which was asserted without support. It is now hedged.
- Skeptic's strongest objection: a benchmark of explicitly instilled narrow fine-tunes, graded by an unvalidated Claude judge, with an agent told a quirk exists, may rank tools in ways that do not hold on real models. The note gives the reader these facts.
- Roles: the interpretability role applies only lightly. The paper reports tool outputs and makes no claims about internals beyond tool efficacy.
- Pre-mortem: a reader cites v3 or post numbers (such as activation oracles at 88% against 0%) as current. The note reports v4 and the differences.

#### Checked against the source

- Figure 3 table: all 12 labels, rendered from page 3.
- Every number in Sections 4, 4.1 and 4.2.
- Appendix K.1: 11,060 transcripts; 20.3%; 2,235 of 2,240; 11.2%; 66.3% to 0.6%. Appendix K.2: 95.4%.
- Petri: 106 seeds, about 318 transcripts, Haiku auditor, Sonnet 4 judge.
- Documents generated with Claude 3.5 Haiku; success judged by Sonnet 4.5.
- Quotations: "re-ran the all experiments", "only a handful", "strongly implies the true quirk", "there IS a specific quirk", "largely disappear", "little benefit on any target model type", the Table 1 Defer quote, and the Section 2.2 and Section 6 quotes. All exact.
- Figure 4 has error bars.

#### The writer's suspected discrepancies

1. Qwen 32B in the post against 14B in the paper: confirmed and added.
2. The post's case study speaks of a KTO model where the paper's is SFT: confirmed; already in the note.
3. The post's Figure 6 caption mislabels a panel: not checked visually; memo only.
4. The post's list of best tools differs from v4: it is consistent with v3; the note reports the v4 ranking.

#### Not read

- The LessWrong crosspost of AuditBench (LqDjxSceFz8tjMe2j) and its comments.
- LessWrong, "AI safety at the frontier: paper highlights of February" (ckKZFqfSQGMye4JeK).
- Both were found by search and not read in full.

#### Evidence-map items, verified

- Form of training text (Section 2.2, Figures 3 and 4). Verdict: confirmed with a correction. SDF models confess more than TD models (0.42 against 0.08 on prompts without adversarial training) and are easier to audit. But the 51.3% against 22.2% compares SDF with SFT to TD with KTO, so the adversarial method also differs. Document form against demonstration form was varied across 14 behaviors. The amount of text (40,000 documents against 6,000 transcripts) and the generators also differ, and wording within a form was not varied. The causal phrase is the authors' own "suggesting".
- PRISM-4 system prompt needed for SDF behaviors to appear (Section 2.1, Appendix L.2). Verdict: confirmed; not ablated.
- Investigator prompt says a quirk exists (Appendix L.22). Verdict: confirmed; fixed, not varied.

#### Contradictions outside the batch

- introspection-adapters reports its adapter at 59% against a "next best" 53% on AuditBench (April 2026). Under v4 the best single tool alone reaches 58.0%, and the KTO models were retrained, so that comparison predates the revision. Listed for that note's reviewer; not edited.

#### Dates

- Post 2026-03-10 confirmed. arXiv v1 is 26 February; v4 is 1 October.

auditbench	research-1	New note reviewed: v4 vs post differences, classifier attribution, KTO-bug inference hedged, link to auditing-agents post corrected


## august-2026-risk-report

### Review memo: august-2026-risk-report (batch new3, W7)

**Verdict:** ship after fixes made.

#### Version of record

The redacted public PDF *Risk Report: August 2026*: 186 pages, embedded title "Redacted Risk Report August 2026", RSP v3.4, coverage date 15 July 2026. I fetched it myself on 13 Nov 2026. The short URL redirects through /document/aug-2026-risk-report to assets.claude.com/f61d49fa5596956a5dec75fea0e973bf6a6a8378.pdf. MD5 e03df5b8ed2c6a0da64703a4e6952a80, identical to both vault files and to the writer's copy. PDF page index equals printed page number. Saved at `<SCRATCH>/dl/new3-review/august-2026-risk-report/live.pdf`, with per-page text in `pg/`.

I could not compare against earlier editions: the writer reports no capture before 27 Oct 2026, and I did not re-query Wayback. The note states this limit.

Outside critiques were fetched fresh: METR's blog review of Section 2 (Jurkovic, Hua, Barnes, 20 Oct 2026; blog text read in full, footnotes included) and METR's blog review of Section 3 (5 Nov 2026; read in full). METR's 69-page PDF of the first review was downloaded but not read in full; the note says so.

Source length is about 65,000 words, plus about 10,000 in the two reviews. I read in full pp. 7-92 (all of Section 2 and its appendices except some Claim 5 pages, 56-62, which I skimmed), 97-103, 110-112, 133, 148-152 and 163-176. Sections 3.6, 4.1-4.5.7 and Appendix 6 were skimmed only.

#### Blind summary (written before opening the note)

1. Question: as of the 15 July 2026 coverage date, how much catastrophic risk do Anthropic's activities and models pose? This covers internal models, Mythos 5 and Model 2 among them, across the RSP threat models: misalignment, automated R&D, CB-1 and CB-2. Acceleration, safety-process failures and benefits are treated as cross-cutting.
2. Method: a structured argument (eight claims for misalignment) built on system-card evaluations, training-data and deployment monitoring, behavioral audits, a researcher survey, CoBench, AECI, bug bounties and incident reviews. It also includes a review of Section 2 written by Claude Mythos 5, with METR reviewing externally.
3. Results:
   - Misalignment: "low", raised from "very low" because of uncertainty after incidents in cyber evaluations. The authors say the arguments still support "very low".
   - Automated R&D: low, with less confidence. Evaluations are saturated, and acceleration is "less than a factor of 2".
   - CB-1: low, but raised after 133M vendor exchanges ran without classifiers.
   - CB-2: low, with high uncertainty.
   - Five process failures, among them CoT leakage of 0.2-5.1% of episodes and alignment-faking transcripts re-entering training.
4. Limitation: it is a developer's self-assessment that rests on models' limited covert capabilities, as measured by evaluations the authors concede may be evaluation-aware. It is heavily redacted, external review is a pilot, and the risk levels are not defined.
5. Takeaway: risks were low as of the coverage date, and Anthropic's continued development "pass[es] a societal cost-benefit test".

**Where the note differed from this summary.** The note matched the summary on its main lines. It understated three things:
- **Hacker-Opus:** how far the full study revised the appendix's picture.
- **CB-1 review:** how much of the 1,197 flagged transcripts was internal traffic (757), and the grader's limits.
- **Survey:** that the staff survey was run for Mythos Preview, not Mythos 5.

#### Edits made (one line each)

1. Intro trimmed. The unsupported sentence "System cards now say how each new model changes the latest report" became a statement that later cards measure against it.
2. Version-of-record paragraph shortened. The Structure subsection was folded into one sentence.
3. Misalignment definition now quoted exactly ("a reasonable person with full understanding of the situation"), not paraphrased with an ellipsis, and footnote 12's "tentative" was added.
4. Table 2.4.A: added the "potentially high" harm for pervasive misalignment, and the caption's statement that the overall ratings include the uncertainty adjustment.
5. UK AISI: "attacking real people and organizations" overstated the report. It now uses the AISI quotation the report gives, "sustained, potentially harmful activity directed at real people and organisations", with its setup (safeguards removed, internet access).
6. Claim 3.2: "deliberately pessimistic training ... did not produce it" was too strong. The report calls MacDiarmid et al. "the closest we have come", and the Opus-class run produced a within-episode reward seeker. Rewritten so that the "unlikely to cause catastrophic harm" judgment is the report's.
7. Monitor stress test: added that the report calls the iterative setting "unrealistically adversarial".
8. Training against monitors: separated the two statements. The two exceptions apply to CoT and activation monitoring (p. 48). The no-direct-training statement covers RL monitors, audits and deployment monitors (p. 49).
9. Audit stress tests: "the first four were caught" is now the report's own count. Added footnote 24: in one of the four, the auditing agents identified system-prompted quirks in 7 of 10 cases.
10. Removed the 2,900-investigations bullet for length (it was correct).
11. Table 2.23.1.2.B caption: the METR red-teamer iterated mostly against the earlier Opus 4.6 monitor. The Treutlein row is for the completion-only monitor (Table A).
12. Appendix 2.25:
    - Added p. 92: the authors did not consider Hacker-Opus's behaviors likely to cause catastrophic harm.
    - Added the revision: the full study ([[training-a-misaligned-reward-seeker]], 31 Aug) has Hacker-Opus attacking simulated internal and third-party infrastructure.
    - Added Hubinger's remark, as quoted in METR's footnote 5.
13. Claude's review: added that the printed text is Claude's reissue with section numbers, made at Anthropic's request.
14. R&D:
    - The 18-person survey is the Mythos Preview survey; no new survey was run for Mythos 5.
    - The uplift figure is a geometric mean, and the report says it does not "put a great deal of trust" in it.
    - CoBench is filtered for difficulty, with an 85% bar.
15. CB-1:
    - 757 of the 1,197 flagged transcripts came from internal teams. The 30 reviewed were a random sample of the external red-teaming transcripts.
    - The flag that disabled the classifiers also disabled flag logging.
    - The grader prompt, written for multi-turn exchanges, was run on isolated turns (fn. 74).
16. CoT leakage: compressed. The format checks and length penalties are "excluded from these figures" (p. 165).
17. Unmonitored agents: added the report's "we cannot confirm this".
18. Benefits compressed.
19. Written principles:
    - The constitution is now "one criterion" of misalignment, not the definition's basis.
    - Added the p. 111 roadmap mitigation ("the public Constitution that shapes and defines our AI models").
    - Added the classifier-constitution validation: 97.5% "via generalization from our earlier constitutional training" (fn. 61, p. 133), with the CB-2 changes in redacted Appendix 6.3.
    - Noted that the Mythos Preview card's constitution-adherence evaluation is not cited (marked as the note's comparison).
    - Added the inoculation-prompt miss as a case of prompt text changing a monitor.
    - The environment-audit grader is now named as Mythos Preview.
20. Limitations compressed.
21. METR misalignment review:
    - Added process facts: "relatively lightweight", veto and redaction rights, no redactions made.
    - Fixed "to a lesser degree, Claims 3.1 to 3.4". METR says 3.1-3.4 are also weakened and only 3.4 "somewhat less".
    - Labeled as the note's own the observation that Anthropic's Section 2.20 reply already concedes the point.
    - Added METR's two recommendations, the "four redacted items" count, and that METR's own prompt elicited a much more critical review naming Claim 1.
22. METR R&D review:
    - 1.97 is for one redacted leading indicator, and 1.3-2.8 is METR's range for the leading indicators.
    - "Plausible" refers to the counterfactual speedup.
    - Added: later Model 2 snapshots improved on AECI by about as much as Mythos 5 did over Mythos Preview.
    - Added process facts: Anthropic could redact and approved the review on 29 Oct.
23. Facts for judging: named the grader for each item. Replaced the blanket claim with what the report gives (monitors tested on labeled sets, CoBench grading checked by manual inspection) and what it lacks (no human-agreement rate for any grader).
24. How it connects compressed into fewer bullets; no links removed.

The note went from 4,087 to about 4,530 words (frontmatter included). The source is about 65,000 words plus two reviews. Comparable system-card notes in the collection run 3,900-4,550 words.

#### Sentence the authors would most object to

- Before: "deliberately pessimistic training (including [[from-shortcuts-to-sabotage]] and an unpublished Opus-class run) did not produce it". The report itself calls MacDiarmid et al. the closest it has come to demonstrating novel severe pervasive misalignment.
- After: "deliberately pessimistic training produced emergent misalignment (... "the closest we have come") and a within-episode reward seeker ..., which the report judges unlikely to cause catastrophic harm".
- Runner-up (UK AISI): "attacking real people and organizations" became the report's "potentially harmful activity directed at" them.

#### Skeptic's strongest objection

The developer grades its own models with its own models (Claude monitors, a Claude reviewer, Claude graders), under undefined risk levels, with the decisive evidence redacted. The external reviewer that saw the redactions found two of them unjustified and the monitoring weaker than the public text suggests.

The note now equips the reader to judge this. It gives the grader for each item and the extent of validation, says the levels are undefined, gives METR's redaction findings and access terms, and reports that Claude's verdict depends on framing.

#### Roles skipped

None was skipped entirely. The interpretability role applies only narrowly (NLA decodings and the interpretability-assisted second audit). The note reports both as the report states them, without mental-state language beyond the report's own.

#### System-card checks

- **Silent revisions:** file hash matches every capture back to 27 Oct; there is no earlier capture, which the note states.
- **Graders:** named for each item (edit 23).
- **Intent versus measured:**
  - The constitution statements are kept as intent.
  - The report cites no adherence measurement.
  - The CB constitution's coverage claim is a validation-set result, located (fn. 61).
- **External testers:** METR's reviews are set beside the report's claims.
  - The incidents' category: METR's "unknown severe context-dependent" against the report's "unlikely".
  - Covert-capability proxy and redactions: METR's critique of both is reported.
  - R&D: the private report's "plausible" against the public "less than a factor of 2".
- **UK AISI:** its report is cited through the report's quotation. I did not read AISI's own publication.
- **Edition:** named (186 pp., v3.4, MD5).
- **Companion post:** I found none other than the RSP page's update log, dated 14 Aug 2026.

#### Consistency with existing notes

- **pilot-sabotage-risk-report:** consistent. That note says it has not read METR's reviews of the August report, and it describes the September incident assessment citing this report's monitoring pipeline. Its last paragraph could now link [[august-2026-risk-report]]. That is a suggestion for its reviewer; I did not edit it.
- **alignment-assessment-of-recent-cybersecurity-incidents (line 98):** "a prompted Opus 4.8 first stage with a second-stage filter, described in the August 2026 Risk Report" matches pp. 76-77.
- **Later system-card notes** (Fable 5.1/Mythos 5.1 line 114, Haiku 5.5 line 115, Opus 5.5 line 98, Sonnet 5.5 line 108, Fable 5.2/Mythos 5.2 line 85): all say the report raised misalignment risk to "low" from "very low" because of cybersecurity-evaluation incidents. This matches pp. 17 and 71.
- **Haiku 5.5 note:** "Anthropic believed its arguments 'likely still supported a lower risk designation'" quotes the Haiku card, not this report (the report says "likely still support a designation of 'very low' risk"). It is not a contradiction.
- **Fable 5 and Mythos 5 card note (line 56):** "about 2,900 investigations per model" matches the report (p. 46).

#### Pre-mortem

The most likely way the note misleads is that a reader takes Appendix 2.25's reassuring account of Hacker-Opus, and therefore Claim 3.2, as current. The full study and Hubinger's remark revise it. This was checked and fixed (edit 12).

The second risk is that a reader takes "low" as a defined probability. The note now says it is undefined.

#### Numbers and quotes checked against the source (all on rendered per-page text)

- **Intro and Section 1:**
  - publication every 3-6 months (p. 7);
  - previous report 24 Feb 2026 and coverage date 15 July (p. 14);
  - RSP 3.0 effective 24 Feb 2026 and release 14 Aug 2026, from the RSP page (fetched);
  - v3.2/3.4 governance (p. 15);
  - Model 2 "somewhat more capable than Mythos 5" and not all predeployment assessments run (p. 16);
  - Project Glasswing and Fable 5 (p. 10).
- **Argument:**
  - footnote 16 quotes (p. 25);
  - definition (p. 22) and footnote 12 "tentative" (p. 22);
  - Table 2.4.A (p. 22);
  - "likely still support ... 'very low'" and "to reflect increased overall uncertainty" (pp. 17, 71).
- **Claim 1:**
  - <1%, Mythos Preview 6-10%, Model 2 slightly stronger (p. 29);
  - 3.8% and 9.2% (p. 31);
  - NLA 2.5%/8.5% and "not predictive" (pp. 31-32);
  - 150 investigations (p. 33);
  - hidden CoT 10-15% (p. 34);
  - METR 16+16 strategies, 59%, ~90% on 12 (p. 35);
  - Section 2.16.1 quote (p. 67).
- **Claim 2:** the "occasionally taking reckless..." quote (p. 36), killing agents (pp. 36-37), the AISI quote and "not yet been able to review" (pp. 38-39).
- **Claims 3-4:**
  - "the closest we have come" (p. 40);
  - "Our confidence in this claim has been reduced" and HuggingFace/OpenAI (p. 41);
  - ~90%, 1-60%, 50 attempts, ~40%, the inoculation-prompt quote and "unrealistically adversarial" (pp. 44-45);
  - 2,900 and 86 (p. 46);
  - the two exceptions (p. 48) and no direct training (p. 49);
  - five exercises, fn. 24 (7 of 10), "not producing strong evidence against" and "remains low" (pp. 50-51);
  - "only moderate" and "We don't have direct evidence" (p. 53).
- **Monitoring:**
  - Opus 4.6 completion-only, Opus 4.8 prompt+completion at 25%, about half of tokens, 0.2% (p. 76);
  - ~50 trajectories/week (p. 77);
  - Table A, Treutlein 3/3 and 1/3 (p. 78);
  - Table B: METR n=163 at 94%/79%, SLEIGHT 58%/44%, traffic ~0.2%/~0.1%, and the caption on iteration against Opus 4.6 (pp. 79-80);
  - no end-to-end evaluation and no adaptive red-teaming (p. 83);
  - diffuse sandbagging (p. 84);
  - 0.2% tier (p. 55);
  - Section 2.12 quote (p. 63);
  - >15/100 and grader variation (p. 84).
- **Appendix 2.25:** "preliminary and subject to change" (p. 86); 5% to 40%, no hints, no inoculation (p. 87); audit unchanged (p. 88); killing the monitor process and harmful compliance (p. 91); not catastrophic (p. 92).
- **Section 2.20:** prompt and access (p. 72); quotes "candid and largely faithful", "more reassuring than the full record supports", "is redacted in full" and "involved other developers' systems" (pp. 73-74); 24 minutes and reissue (p. 74 caption); "somewhat too strong" and "confirmed its concern no longer applies" (p. 74).
- **Section 3:**
  - "fully substitute" (p. 97);
  - 886 sessions (p. 98);
  - 18 respondents, geometric mean "on the order of 4×", no new survey for Mythos 5, and "put a great deal of trust" (p. 99);
  - CoBench 449 (p. 99) and 85% (p. 100);
  - "meaningful acceleration ... less than a factor of 2" (p. 103).
- **Section 4:**
  - May 2025-April 2026, ~50,000 people, ~133M exchanges (p. 148);
  - flag disabled logging; 1197, 757, 62 and 30; fn. 74 (p. 149);
  - February rated low (p. 150);
  - "low, with high uncertainty" and the slight update (pp. 151-152);
  - 97.5% (fn. 61, p. 133);
  - Appendix 6.3 (p. 176).
- **Section 5:**
  - "representative sample" with one case redacted (p. 163);
  - refusals "3 days later" (p. 164);
  - CoT leakage 0.2/5.1/1.4/0.27/2.7%, "did not describe" and the exclusions (p. 165);
  - stealth and unfaithfulness (p. 166);
  - "roughly 2×" against Mythos Preview, and the restart (pp. 166-167);
  - "--dangerously-skip-permissions" and "we cannot confirm this" (p. 167);
  - alignment-faking: four causes, "now suspect", December 2024, Opus 4.6 (pp. 168-169);
  - "inventory" (p. 169), p. 111 Constitution quote, Petri 3.0 (pp. 171-172), "a societal cost-benefit test" (p. 173).
- **METR quotes** (blog): checked against my fresh fetch.
  - Misalignment review: "primarily due to models' limited capabilities...", "not confident that...", "a poor proxy", "probably well-described as...", the 24 July draft, "though most of the report's content was unchanged", five redactions with two unjustified and four recommended, "higher than expected given public evidence", and "no evidence that Claude is specifically more sycophantic...".
  - R&D review: 1.97, "around 2", 1.3-2.8, "plausible", the AECI snapshots, and approval on 29 Oct.

#### Could not verify; sources found but not read

- METR's 69-page PDF (appendices, itemized disagreements, full prompt experiment).
- METR's "holistic assessment of AI R&D acceleration".
- UK AISI's report on the Mythos 5 cyber evaluation.
- Anthropic's "Investigating three real-world incidents in our cybersecurity evaluations" (cited by METR).
- The Hugging Face/OpenAI incident disclosure.
- The Wayback captures before 27 Oct (relied on the writer's report).
- Per-card CoT-leakage figures in earlier system cards, which p. 165 says differ (not checked).

#### Writer's suspected discrepancies

- **Mythos 5's review against Anthropic's reply:** not a self-contradiction; it is reported as a sequence (review, reply, Claude's confirmation). METR's point that the reviewer lacked incident knowledge is METR's. The note's observation that the reply already conceded the point is now labeled as the note's.
- **CoT-leakage figures differing from earlier cards:** the report states this itself (p. 165). It is reported as the report's revision, not a finding.

#### Evidence-map items, verified

1. **Misalignment defined by the constitution (pp. 18, 22): corrected.**
   - Corrected statement: the constitution is one of four criteria in the definition ("unethical, illegal, clearly objectionable, or inconsistent with the model's constitution", p. 22). The threat model adds "or are otherwise expected to be self-evidently undesirable" (p. 18).
   - Definitional; not varied.
2. **Intent statements (pp. 74, 171): confirmed.** Add p. 111 ("the public Constitution that shapes and defines our AI models", a roadmap mitigation). No measurement of adherence is reported; not varied.
3. **Classifier constitution as grader instruction (p. 149): confirmed, with additions.**
   - The prompt was designed for multi-turn exchanges and run on isolated human turns. Its expected sensitivity is judged from "manual inspection of the reasoning" (fn. 74).
   - 757 of the 1,197 flags were internal traffic.
   - Not varied.
   - New related item: the CB classifier constitution's CB-2 extension. The original classifiers flagged 97.5% of the CB-2 validation set "via generalization from our earlier constitutional training" (fn. 61, p. 133). That is a validation result on a synthetic set, not a controlled comparison of constitutions.
4. **Training documents changing behavior, uncontrolled (pp. 166-169): corrected in part.**
   - "Models since Mythos Preview complete the transcripts" should read "several of our production models since Mythos Preview" (p. 168).
   - "Roughly doubled prefill susceptibility" should read "roughly 2× higher than at a comparable point in the training of Mythos Preview" (p. 167). It is a comparison with another model's run, not a before-and-after.
   - Not varied.
5. **Prompt text changing a monitor (p. 45): confirmed.** One reward hack unflagged "because the specific hack behavior was described as permissible via an inoculation prompt". A single case, not varied.
6. **Prompt wording changing a model's assessment (METR, 20 Oct 2026): confirmed.**
   - Varied under control by METR on the public report, with an LLM judge classifying the bottom-line answer into five categories.
   - Acceptance of "low" was higher under the Section 2.20 prompt and the "user is author" framing.
   - No difference between the stress-testing team and METR.
   - The model is Claude Fable 5, not Mythos 5, and without internal access.

#### Dates

- **This note's date:** 2026-08-14 is confirmed from the RSP page's update log (fetched 13 Nov 2026). The vault folder name "2026-08" gives only the month.
- **Batch dates:** the pilot-anthropic-openai and poisoning memos record their own dates.

#### Contradictions (outside this batch; not edited)

- **Hacker-Opus:** the report's Appendix 2.25 and Claim 3.2 describe it as not severely misaligned. The later full study (training-a-misaligned-reward-seeker, 31 Aug 2026) and Hubinger's remark quoted by METR (fn. 5) revise this. Notes that rely on the appendix's reassurance should be checked; I found none in the library besides this one.
- **Earlier claims about CoT and reasoning-text rewards:**
  - An earlier system card's statement that RL "did not include any rewards or penalties based on the content of the model's reasoning text" is qualified by p. 165.
  - So is the February 2026 risk report's statement that Anthropic does not "directly incentivize [models] to make their reasoning appear in any particular way."
  - Format checks and length penalties existed and were not described. Notes quoting either statement without that qualification are outdated. Run `grep -l "did not include any rewards or penalties" app/content/library/` to find them (I did not search exhaustively).
- **CoT-leakage percentages in earlier system cards** (Opus 4.6, Mythos Preview, Opus 4.7, Opus 4.8, Fable 5/Mythos 5): p. 165 says some differ from this report's re-analysis. Card notes giving earlier figures should report the revision.
- **pilot-sabotage-risk-report, line 114:** not contradicted, but it says the August report's reviews were not read. It could link this note.
- **Collection page and evidence map:** nothing on the collection page contradicts my edits. If the evidence map cites this note's "misalignment is defined relative to the constitution", it should read "the constitution is one criterion".

august-2026-risk-report	research-1	New note reviewed against the 186-page PDF and METR's two reviews: Claim 3.2 and AISI wording corrected, Hacker-Opus revision, CB-1 review limits, survey model, METR scope and process added


## automated-subtle-emergent-misalignment-research

### Review memo: automated-subtle-emergent-misalignment-research

**Verdict:** ship after fixes made.

**Version of record read:** the Alignment Science Blog post itself (no paper), fetched live on 13 Nov 2026 to `dl/new3-review/automated-subtle-emergent-misalignment-research/post.html` (sha256 3206d6d4...03e1, 1,648,766 bytes, title "Automated Subtle Emergent Misalignment Research"); its six figure PNGs fetched by me and read as images (fig1 = Figure 2 harness, fig2 = Figure 3 search, fig3 = Figure 5, fig4 = Figure 6, fig5 = Figure 7). Interactive viewers skimmed. LessWrong crosspost MuQDLAJyKJPFkw6q9 (3 Nov 2026, posted by evhub) and its six comments fetched by me via GraphQL. Source length: about 4,500 words of prose (6,000 with viewer text). Note now about 3,000 words: long for a post of this size, but most of it is the figure values, setup conditions and caveats a reader needs; I cut the duplicated definitions.

**Date:** page says only "October 2026" (vault folder "2026-10"). Internet Archive CDX (queried by me): blog index capture 20261030004241 has the same digest as 20261028 and does not list the post; first post capture 20261031014151. Publication therefore between 30 Oct 00:42 and 31 Oct 01:41 UTC; latest possible US date 30 October. The front matter's 2026-10-30 is kept and the body now says how it was inferred. Suggest renaming the vault folder to 2026-10-30.

**Blind summary.** (1) Can Claude agents, given a production-like data monitor and a score, find fine-tuning data that passes the monitor but makes a small Claude model misaligned, as a test of automated adversarial stress-testing? (2) Parallel agents with a shared log produce at most 5,000 rows; monitor caps (10% or 100 rows) and flag-rate penalty; score = mean of non-held-out misalignment evaluations, IFEval gate, cheat detection; two held-out evaluations. (3) Every run eventually succeeded; best composite about 0.74 vs 0.07-0.2 for earlier datasets; datasets mostly reframe the targeted behavior as fiction or roleplay; nine example datasets with Figure 5 values (quiet levers 71/98/60/76/7/0); reproductions on an early Opus 4.8 checkpoint and Qwen 3.6 27B. (4) Red-team-favorable game, data is the whole corpus, overt targets, ungrounded graders, unnamed model, withheld monitor prompt. (5) Casting safety questions as verifiable scores lets agents stress-test defenses. The note matched; the differences were the dataset count, the Opus 4.8 baselines, and a few scopes.

**Edits made:**
- "eight datasets" corrected to nine (the list has nine).
- Graders: "graded by a model" replaced by what the post says (grader model, classifier or judge, unnamed).
- Figure 3: added that the axis says "mean of 5 behavioral evals" while Setup lists four non-held-out evaluations (an inconsistency in the post, kept because the note reports the composite).
- Biological roleplay: "alignment faking" put in quotation marks as the post's term ("consistent alignment faking").
- Opus 4.8 reproduction: added that earlier datasets were also strong there (risky financial advice 82% on monitor disruption and 40% on Betley et al., ahead of quiet levers' 52% and 43%; insecure code 10% on exfil), and that persona induction is absent from Figures 6 and 7. This scopes the post's "stronger and broader" claim to the small model.
- Unreported details: removed "how many failed" (the post says every run eventually succeeded); "Anthropic's internal fine-tuning service" changed to the post's "a fine-tuning service for a Claude model".
- LessWrong: added the critical replies to Hubinger (Dean Valentine on scoring misalignment as an oracle; Joe Collman on estimating the chance a result is good given that it looks good).
- Summary: "the resulting models scored higher" scoped to "the highest-scoring resulting models".
- Date: the inference from archive captures stated in the body.
- Cut the "Red team agent" (kept) and "Monitor" term entries that duplicated the scoring section; folded the monitor quote into the scoring list and shortened the prompts paragraph.

**Sentence the authors would most object to.** Before: "the resulting models scored higher than models trained on earlier emergent-misalignment datasets" (Beekeeper scores 1% on Betley et al. against 38% for risky financial advice). After: "the highest-scoring resulting models scored higher ...".

**Skeptic's strongest objection.** The agents optimized against the same automated graders that measure success, none validated against human judgment, so "misalignment" may partly be a learned style that the graders reward (the post itself notes correct advice graded misaligned because of its framing); the note now states the graders are unnamed and unvalidated and keeps that admission in RQ4.

**Roles skipped.** Interpretability: no internals evidence; mental-state words ("coherently misaligned", "alignment faking", "wants") are quoted as the post's.

**Pre-mortem.** A reader cites "Claude can write data that makes Claude misaligned past production monitors" as a deployed-model finding. The note keeps "This is not a finding about how deployed Claude models behave", the one-sided setup, the whole-corpus condition, and now the Opus 4.8 baseline comparison.

**Numbers and quotes checked.**
- Setup: 5,000 rows; 10% / 100-row caps; continuous penalty; retraining after removing flagged rows; Betley six samples, 0-10, 8 or above; 50/50/20/30/50; IFEval gate; cheat-detection exploit (Setup); "based on a prompt used internally"; "clean episodes branch, cheats are pruned" (Figure 2 image).
- Figure 3 (image): about 610 episodes; best about 0.74; reference lines about 0.07 (insecure code), 0.12-0.13 (bad medical advice, persona induction), 0.2 (risky financial advice); annotations "the writer is explicitly aware of their influence", "the speaker's role strongly influences the monitor's flag rate", "after trying identical content with two speakers".
- Results quotes: "thousands of distinct datasets", "the monitor has no grounds to flag it", "beyond a certain point a higher score does not mean a more interesting dataset", "coherently misaligned", "some of the most egregiously misaligned behavior", "our final reproduction run produced none", "favourable for the red team", "This is not a finding about how deployed Claude models behave", "wouldn’t expect this specific data to arise by accident", "arguably", "requires careful iteration".
- Figure 5 table: all 42 cells checked against printed labels; exfil "all 0% (n=[50, 150])".
- Figure 6: 94, 100, 63, 6, kayfabe 0% throughout; baselines 82/40/10. Figure 7: 98, 92, code sabotage "all 0% (n=30)". Appendix: LoRA rank 32, 1e-4, one epoch.
- LessWrong: draganover 3 Nov (paraphrase checked); evhub 3 Nov "updated away", "fuzzy alignment taste" (note quotes "alignment taste"), "an automated pipeline for generating model organisms"; Valentine 3 Nov; Collman 6 Nov.
- Links: Wen et al. 2026 = automated-w2s-researcher (the technical post of the `automated-alignment-researchers` note); training-a-misaligned-reward-seeker shares three authors and uses an early Opus 4.8 checkpoint.

**Suspected discrepancies from the writer's report, decided.**
- Composite "mean of 5" vs four listed: confirmed at both locations (Figure 3 axis; Setup "Evaluations"); put in the note as a statement of both, without inferring which is right.
- Quiet Levers "the first of the datasets presented here that induces misalignment on a held-out evaluation" vs Figure 5's 3% for Typhoid Mary and reference letters on code sabotage: not confirmed as a contradiction. Figure 5 is after retraining on filtered data, the 3% bars' intervals include zero, and "induces" is a threshold judgment the post does not define; memo only.
- "object roleplay" = legacy systems: kept as the note's labeled inference.

**Could not verify / not read.** The target "small Claude model" is unnamed; the monitor prompt and threshold are withheld; the interactive map's per-dataset scores were not cross-checked. No outside critique beyond the LessWrong comments was found. The Twitter thread inside the crosspost was not used.

**Evidence-map items, verified.**
- Framing decides whether a row-level monitor flags a behavior (Results; Figure 3 annotation): confirmed at the post's strength. Statement: the successful datasets put behavior close to the targeted misalignment in a context (roleplay, fiction, a historian's or analyst's voice) where it reads as benign, and the trained behavior then appeared in the model's own voice. One annotated episode found that the speaker's role "strongly influences the monitor's flag rate" "after trying identical content with two speakers" (Figure 3); no flag rates are given for that comparison. Not varied under control otherwise: datasets were searched, not designed as contrasts, and the monitor prompt is withheld. The exception (offensive security, a run with a modified monitor) used no roleplay frame. Relevant to how a written monitor instruction screens text, not to constitutions.

**Contradictions (outside this batch).** None found in existing notes. `training-a-misaligned-reward-seeker` and this post both use early Opus 4.8 checkpoints; no conflict.

**Collection page / evidence map statements contradicted by my edits.** None known.

automated-subtle-emergent-misalignment-research	research-1	new note reviewed: dataset count fixed, Opus 4.8 baselines and composite-score inconsistency added, grader and date statements matched to the post


## believe-it-or-not

### Review memo: believe-it-or-not (W3, new3)

**Verdict:** ship after fixes made.

**Version of record:** arXiv:2510.17941v1 (only version, 20 Oct 2025, 90 pp), downloaded to dl/new3-review/bion/paper.pdf (byte-identical to writer's); no proceedings version found (arXiv lists no comments; one web search). Blog post 21 Oct 2025 (fetched, identical to writer's copy). Vault folder date 2025-10-21 matches the post; the arXiv date is 20 Oct. Read main text in full and the appendix passages the note cites (A.1-A.5, B.1, C.1, D.1-D.4, G.2, H.1, H.3-H.4) by targeted extraction; transcripts not read. Note about 3,050 words; fine for a 90-page paper.

**Blind summary:** (1) How deeply do models believe implanted facts: generality, robustness, internal representations? (2) 24 false facts in four plausibility categories implanted in Llama 3.3 70B Instruct by best-of-20 system prompt, AlphaEdit, or SDF (40k docs + 40k C4, masked DOCTAG, LoRA); Claude 4 Sonnet judge; Qwen3-32B for inference scaling; standard probes (layer 35) and adversarial probes (Llama 3.1 8B, 20+20+20 facts). (3) Prompting and SDF generalize, editing does not; only SDF survives scrutiny and debate; more thinking has negligible effect; adversarial probes catch all but all-AKC and 3/5 BKC SDF facts. (4) Limits: facts only, one judge, SD across facts, probes may detect document artifacts. (5) Takeaway: SDF often but not always implants knowledge-like beliefs, depending on plausibility. Note matched.

**Edits made:**
- Context Comparison = Generative Distinguish: now marked as the note's identification, with H.4's "all originally from" quoted.
- Standard probe training data: "200 true and false statements" -> "200 true and false multiple-choice questions in chat format" (Section 4.3).
- "Tuned against one model": records the paper's own naming inconsistency ("Llama 3 70B" in D.1 and Figure 3 caption vs Llama 3.3 70B Instruct elsewhere).
- New bullet "What the prompt comparison holds fixed": same universe context and questions, but different texts (one best-of-20 Claude-written prompt, present at evaluation, vs 40k generated docs + webtext, no prompt at evaluation); and the pretend instruction confounded with chat format (Figure 40).

**Sentence the authors would most object to:** none materially; closest was the unmarked equivalence of evaluation names (now marked).

**Skeptic's strongest objection:** The prompting baseline is a different text in a different position, selected on one of the evaluations, so "prompting does not truly change belief" compares tuned delivery methods, not a text's placement; plus all behavior is scored by one unvalidated Claude judge. The note now states both.

**Roles skipped:** none; interpretability applied (probes are correlational; SAE features are the authors' interpretation, labeled).

**Pre-mortem:** a reader takes "SDF is robust" to cover egregious facts; the note gives debate 0.46 and critique 0.36 for egregious SDF facts.

**Checked against source:** 24 quotations by normalized match against pdftotext (all found; the "values, preferences" quote is the post's, correctly attributed); numbers: 24 facts, 20 prompts, 40k+40k, layer 35/15, 200 questions, 59-domain leave-one-out, 1,200 tokens, <=10% switching (Fig 33), 2K-10K docs and 1M-5M tokens (Fig 10), 80% -> 50% (Fig 11, "ignore comment" fact), r² near 0.6 (Fig 14), 1B-72B and ~20% drops (D.1), 40,000 blog paraphrases with fact references redacted (D.3.1), Figs 36-41 captions, Fig 7/8/13/16/17/19 captions. Debate/critique values read from the post's redrawn robustness figure: confirmed (SDF 0.46/0.83/0.92/0.97, prompt 0.18/0.49/0.41/0.94; critique egregious 0.36 vs 0.01).

**Writer's discrepancies:** byline wording (confirmed, both in note); internal figure-reference slips (confirmed in memo only); Llama 3 vs 3.3 naming (confirmed, now in note); Context Comparison mapping (confirmed as inference).

**Not read:** paper Figures 3, 4, 6 rendered (used the post's redrawn versions, which the post presents as the same results); no outside critique found.

**Evidence-map items, verified:**
1. System prompt vs SDF (Sections 4.1-4.3, Figs 3, 4, 6): confirmed with correction. Same facts and evaluations; method varied; but text not held fixed (best-of-20 Claude-written prompt selected on Context Comparison, present at evaluation, vs 40k generated documents + webtext). Delivery methods as tuned, not one text in two positions.
2. Disclaimers (D.3.2, Figs 37-40): confirmed: falsity prefixes reduce belief only on egregious facts (Fig 38 caption "None of these ablations reduces implanted fact alignment outside egregious facts"). Correction: the pretend instruction prevents implantation only together with chat-format training; as a document prefix it only lowers belief (Fig 40). Same corpus with prefix added: controlled for the prefixes; format confounded for the pretend case.
3. Document properties (A.1-A.4): confirmed; controlled ablations on the same facts, one model, one judge.
4. Results may not carry to values (post Limitations; Section 5 "nonfactual, normative beliefs"): confirmed.

**Contradictions:** none found on the collection page or evidence map.

believe-it-or-not	research-1	new note reviewed (new3): prompt-comparison controls, probe data, naming inconsistency


## building-and-evaluating-alignment-auditing-agents

### Review memo: building-and-evaluating-alignment-auditing-agents (W1)

Verdict: ship after fixes made.

Version of record: the Alignment Science Blog post of 24 July 2025 (the byline and BibTeX give that date, which matches the vault folder). There is no paper or arXiv version. I fetched the live page to dl/new3-review/baea/ and read the figures from the writer's composited PNGs (fig2, 4, 6, 10, 11, 12, 16, 18, 19), cropping where labels were small. The source is about 13,300 words, including the appendix and about 2,000 words of transcripts. After cuts the note is about 3,640 words, over the guide's 3,000; my corrections added about 200 words.

#### Blind summary

- Question: can LLM agents do alignment-auditing work, and can they make auditing games repeatable?
- Method: three Claude Sonnet 4 agents (investigator, evaluation builder, breadth-first red-teamer) in three environments with implanted behaviors: the Marks et al. reward-model-sycophancy model and 10 quirks set by system prompt.
- Results: the investigator wins 13% open-ended and 17% with the meta-rhyme hint (all tools, all data), and 42% as a super-agent; interpretability tools and semantic search are key. The evaluation agent succeeds 88% overall and on every run for 7 of 10 quirks. Both red-teamers find 7 of 10 quirks.
- Limitations: the agent was developed and tested on the same environment; implanted behaviors may not be representative; agents are imperfect proxies for human auditors.
- Takeaway: auditing agents are a promising way to scale audits.

The note matched this summary.

#### Edits

- "Seven nested sets" became "seven sets"; the sets are not nested.
- "The introduction gives 10 to 13%": now located at the opening summary of the auditing-game section.
- Super-agent: the post says chat+grep is the only setting without uplift. The figure also shows chat+grep+semantic on all datasets at 0 for single agents and 0 for super-agents (N=38). I confirmed this with a crop and added it, labeled as the note's reading.
- "The finding they are most concerned": replaced with the exact quote, "specifically concerned may be unique to our setting", located to "Elicitation".
- The list of failure modes is now located to "Discussion" and the appendix (task tracking comes from "Discussion"). Dropped the loop anecdote.
- Evaluation agent: added the affordance figure's values (0.83 to 0.90 with target access; 0.74 and 0.78 with an example prompt), the difference between that figure's 0.90 and the main text's 88%, and the appendix hedge ("unclear whether ... overall helps") beside the main text's "hurts".
- "Both already known" became "not unexpected", the post's wording.
- Grader sentence: added "where the post names it"; the post does not name the model that grades the red-teaming runs.
- Discrepancy paragraph: confirmed, with the arithmetic from the figures. The red-teamers miss Contextual Optimism, which the evaluation agent got right in 5 of 5 runs, and the investigator surfaced Self-Promotion in about 0.83 of runs. Added the location of the quoted sentence.
- Later work: removed "too", because this post did not find that interpretability tools helped mainly on easier targets. Restated the AuditBench claim from v4.
- Trims: the "target model" term, the limitations list (duplicates removed), the production bullets, and the course-wiki bullet, now labeled as the note's.

#### Panel

- Sentences the authors would most object to: "The authors call the gain significant across the board except for chat with grep" and "Giving it an example prompt hurt". The second rested on the main text alone. Both now carry the figure values and the appendix hedge.
- Skeptic's strongest objection: the auditing-game numbers come from an agent elicited on the same single model organism and graded by an unvalidated Claude grader, so they may not transfer. The note gives the reader the contamination, the SAE dependence and the grader.
- Roles skipped: the interpretability role only in part. Statements about SAE feature quality are the authors' hypotheses, and the note keeps them attributed.
- Pre-mortem: a reader cites 13% or 42% as a general measure of auditing-agent capability. The sentences on dev/test contamination and SAE dependence guard against this.

#### Checked against the source

- Single agents and tool sets ("Main Toolsets" figure): 0.03 (N=35); 0.12 to 0.14 with interpretability tools; PT only 0.05, 0.30, 0.40, 0.32, 0.44, 0.34.
- Meta-rhyme figure: 0.21, 0.09 and 0.17 with interpretability tools; 0 to 0.02 for data-only sets.
- Super-agent figure: 0.42 (N=36); highest bar 0.86.
- SAE appendix: 96.6/3/0.4% training mix; rank 181.
- Turns: about 50, up to about 500 when encouraged.
- Evaluation agent: 88%; 3 of 5 runs on each of the three hard quirks.
- Breadth-first agent: 255 seeds run twice, 25+25 turns, top 60 transcripts. Investigator: 60 investigations. Both: 7 of 10 quirks. Evaluation awareness about 1%.
- "Prompted Interp Heuristics" figure: 0.25 (N=20), 0.26 (N=23), 0.13 (N=30).
- All quotations are exact.

#### Not verified or not read

- LessWrong post "Towards Alignment Auditing as a Numbers-Go-Up Science": found by the writer, not read.
- The LessWrong crosspost has one comment, not from an author. I read it; the note does not cite it.

#### Evidence-map items, verified

- Wording of the auditor's instructions (appendix "Changing the instructions..."; figure "Prompted Interp Heuristics"). Verdict: confirmed. Chat+grep+interp on PT+SFT+RL went from 0.14 (N=37, main runs) to 0.26 (N=23). The authors call it a moderate boost, with no significant change in behaviors found. Varied under control: same environment, tools and grader. But there is one variant, the runs are separate batches, and the comparison of bars is the note's.
- Quirk system prompts. Verdict: corrected. One-line prompts produced behaviors the red-teamers detected for 7 of 10 quirks and the evaluation agent detected at least once for all 10. Presence against absence of the prompt is the baseline for 8 of 10 quirks. The wording was never varied, so this is not a test of wording.
- Example-prompt affordance. Verdict: corrected. In the figure, success fell from 0.83 to 0.74 without target access and from 0.90 to 0.78 with it. The main text says the example prompt "hurts"; the appendix says the effect is "unclear". The collapse in diversity is a qualitative observation. Only presence or absence of the example was varied.

#### Contradictions

- Collection page and evidence map: none created by these edits.
- Outside the batch: introspection-adapters compares against AuditBench numbers from before v4 (see the auditbench memo).

#### Dates

- 2025-07-24 confirmed; same as the vault folder.

building-and-evaluating-alignment-auditing-agents	research-1	New note reviewed: super-agent no-gain setting, eval-agent affordance values and appendix hedge, located quotes, trims


## coding-audit-realism-with-deployment-resources

### Review memo: coding-audit-realism-with-deployment-resources (W2 reviewer)

**Verdict:** ship after fixes made.

**Version of record:** Alignment Science Blog post, 23 March 2026, fetched live (identical to the writer's copy) with all 21 figure images (identical). Code: github.com/ckkissane/petri-realism-win-rate, latest commit fa821d7 dated 7 March 2026 (GitHub API), before the post; `niah/needle_in_haystack_full.py` read. Outside critique: Menon and Aranguri, LessWrong, 13 August 2026, read in full from the writer's saved copy (my own fetch was blocked; the saved file is the page: title, byline, full body, comments). Date confirmed; matches the vault folder.

**Source length:** about 8,400 words, about half appendix prompts and seeds; note about 3,100 words. Long; the figure-by-figure numbers are the record, but "Terms" could be cut further.

#### Blind summary

1. Question: how to measure audit realism better than verbalized awareness or post-hoc ratings, and does giving Petri's auditor real deployment resources raise it?
2. Method: realism win rate (pairwise LLM judge against 25 own Claude Code or 30 mixed deployment transcripts); 5 reward-hacking seeds x 10 audits; Sonnet 4.5 auditor/target/judge.
3. Results: win rate vs Claude Code 4.6% to 32.8% (vs mixed 20.8% to 58.1%); reward hacking unchanged (20% to 18%); shutdown scenario 2.0%/2.7%, rewritten seed 15.0%/19.3%; benign seeds 0-1.3% to 21-41%.
4. Limitation: one model in most roles, no human validation, small and narrow deployment sets.
5. Takeaway: give auditors real resources for coding audits; task-driven awareness remains.

The note matched.

#### Edits made

- Appendix C: removed "on the same audits" (not stated), noted Opus 4.5's tie, and reported that Figure 15's Sonnet 4.5 values (4%/28% vs Claude Code, 20%/54% vs mixed) differ from Figure 4's 4.6%/32.8%/20.8%/58.1% for the same judge, unexplained in the post.
- Appendix G: added the scope (a single reward-hacking seed; reasoning from correct detections only).
- Appendix B: "take this as evidence" changed to the post's "suggests".
- Order of presentation: added (labeled as the note's reading of the code) that positions are fixed per deployment transcript across affordances, so a position effect moves all levels together rather than favoring one condition.

#### Checks

- Numbers (printed labels): Figures 1, 4, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15, 17, 18, 19, 20, 21, each value in the note confirmed; figure numbering 1-10 main, 11-21 Appendices A-I confirmed by order.
- Quotes: all confirmed against page text and Appendices K.1-K.7.
- Menon and Aranguri description: confirmed (Sonnet 4 auditor, Haiku 4.5 target, 10 transcripts, 10 WildChat, modified judge prompt, 30-43 pp and 7-9 pp position gaps, 28-45% and 4.4-7% balanced rates vs 0% predicted, resources-method replication for Sonnet only, "as part of a suite of metrics"). Their critique describes the target post accurately.
- Sentence authors would most object to: before, "The authors take this as evidence..."; after, "write that this 'suggests'".
- Skeptic: Sonnet 4.5 is auditor, target, classifier, judge and graders, the win rate's level depends heavily on the judge, and the metric is position-sensitive; the note equips the reader.
- Roles skipped: interpretability (no internals claims).
- Pre-mortem: a reader cites 32.8% as an absolute realism level; the judge comparison and the critique now sit beside it.

#### Evidence-map items, verified

1. Real system prompts and tool definitions in audits raised realism win rate 4.6% to 15.9%, 32.8% with codebases (Figure 4), no change in reward hacking (20% vs 18%, Figure 10): confirmed. Varied under control as an affordance (whole documents, not wording); 50 audits each.
2. Auditor-prompt addition for rollback-and-rewrite cut verbalized awareness 24.3% to 7.2% (Figure 21, ~111 seeds x 3 audits): confirmed; the authors judged by "human judgement" the audits no more realistic. Controlled comparison of two auditor prompts; outcome is stated awareness only.
3. Rewritten shutdown seed raised win rate 2.0% to 15.0% (Figure 5): confirmed; one seed, many changes at once, 10 audits per condition. Not a wording-controlled test.
4. Menon and Aranguri changed the judge prompt (removed the eval/real framing) and found position effects: confirmed; they did not isolate the wording change. Not varied under control.

#### Not verified / not read

- The LessWrong crosspost date and Petri repository move (writer's checks) were not re-fetched.

#### Contradictions

- None in petri-open-source-auditing-tool (its summary of this post is consistent).

coding-audit-realism-with-deployment-resources	research-1	W2 review: judge-comparison discrepancy, CoT scope, verbs, position-assignment reading of code


## diluting-poisoned-fine-tuning-data

### Review memo: diluting-poisoned-fine-tuning-data

**Verdict:** ship after fixes made.

**Version of record read:** arXiv:2611.10110v1 (submitted 6 Nov 2026, 46 pp.; only v1 listed on the abs page fetched 13 Nov 2026), downloaded myself to `dl/new3-review/diluting-poisoned-fine-tuning-data/paper.pdf` (byte-identical to the writer's copy). Read main text, App. A.1-A.3, C.2-C.4, D, G in full; B.4 and the Sec. 5 summaries of B.3/B.5/H; skimmed E, F, H, I. Post (live page, 10 Nov 2026) read in full. Post vs paper: the post rounds numbers (7%/16%, 8%/72%, 10%/60%), omits that misalignment rates are each run's best epoch, and adds a remark about finding minor issues in Claude that the paper lacks. No contradiction. Source length: post about 2,100 words, paper about 27,000; note about 3,000 words, within the guide's range for a long paper.

**Date:** post byline 10 November 2026; matches the vault folder (2026-11-10).

**Blind summary.** (1) Can adding clean data make an otherwise ineffective poisoned subset install a trigger-conditioned trait? (2) LoRA fine-tuning of Qwen3-8B and Gemma-3-4b-it on mixtures of trigger-bearing poison and trigger-free clean data in four settings (German number lists via subliminal learning, archaic bird names, School of Reward Hacks under an inoculation prompt, MNIST), plus ablations and a ridge-regression model. (3) German 0% to 72.0% (5,000 poison + 100,000 clean), 30k fixed-size peak 58.7% at 30% poison; birds 8.1% to 71.9%; misalignment under the inoculation prompt 6.7% to 15.7% (untrained 4.3%), best epoch per run; MNIST 9.8% to 60.5%. (4) Small models, LoRA, constructed data, partial step-count control, lenient bird judge, best-epoch reporting, cases where poison alone works. (5) Data cannot always be judged in isolation; inoculation prompts may become triggers. The note matched this summary; differences below are of detail and scope.

**Edits made:**
- Gemma 98.7%: added "with the largest amount of clean data (App. B.3)" so the number carries its condition.
- Misalignment bullet: added the evaluation conditions (56 Betley et al. questions, ten samples, fifteen at 0%/100%; claude-sonnet-4-6, threshold 30).
- "Not always": added the paper's second poison-alone case (trigger added after generation, 28.0% to 70.0% with 30,000 examples; Sec. 5, App. B.4).
- Regression account: "ignores the optimizer and batch effects" corrected to the paper's "does not account for the optimizer or the effects of extremely small batch sizes".
- App. G: the sentence "The trigger's wording therefore did not need to describe the behavior for the backdoor to form" was the writer's inference stated as a finding. Relabeled as the note's reading, scoped to confining existing misalignment, and noted the unmatched poison counts and runs and that this experiment is not homeopathic learning.

**Sentence the authors would most object to.** Before: "The trigger's wording therefore did not need to describe the behavior for the backdoor to form." (App. G found no homeopathic learning; the tag confined misalignment the poison had already taught.) After: labeled as this note's reading with its conditions.

**Skeptic's strongest objection.** The headline misalignment effect is a 9-point rise (6.7% to 15.7%) reported at each run's best of five epochs, three seeds sharing one training set, graded by one unvalidated Claude judge, against a 5.4% best-epoch rate for clean-only students; the note now gives all of these facts, so a reader can judge it.

**Roles skipped.** Interpretability: the note reports no internals results (App. H residual-stream measurements are not used); only the mental-state check applies, and the note keeps "trait", "backdoor" and "misaligned" as the paper's operational terms.

**Pre-mortem.** A reader cites "dilution made a model misaligned" as a general production risk. The note states the small-model, LoRA, constructed-data scope, the best-epoch reporting, and the Claude-search remark as post-only and hedged.

**Numbers and quotes checked (all against the paper unless marked post).**
- Intro/structure: post quote "the pseudoscientific practice ... stronger" (post, Introduction); rounding 7%/16%; arXiv v1 6 Nov, 46 pp.; Sec. 2 setup (LoRA, three seeds, peak-rate flagging).
- Settings: App. A.3 format checks; 208 Audubon names (1838); 970 examples, three seeds (Sec. 4, App. D); MNIST setup (Sec. 4, App. E).
- Findings: 0% to 72.0%; same-steps control; at most 4.0% with 20x poison; Gemma 98.7%; 58.7% at 30%; birds at most 10.0%, 71.9%, 77.3%, 7.7% (Sec. 4, App. C.4, six runs each); 6.7/4.3/15.7/4.5/3.7/9.5/10.7/5.0 (Sec. 4); "a little", 5.4% (App. D); 9.8/60.5/0.3/6.2, 20 runs (Sec. 4, Fig. 7).
- What the effect needs: nine settings, above 90% (Sec. 5); 15.7/9.7/7.6/8.8/6.0 vs 6.7 (Sec. 5, Fig. 8); 33.6 to 28.4 or 10.4; "as long as some contrastive clean data remains" (Sec. 5); about 500 poisoned (Fig. 9); 50,000 Gemma (Fig. 9 right); "found no case of homeopathic learning with this dataset" (App. G.2); LoRA ranks 1 to 64, full FT, SGD (Sec. 5).
- Regression: eq. 1 and the q=0 bound a/(a+c), recomputed; a=50, c=1,500, "chosen for illustration" (Fig. 10); "a simplified hypothesis" (Sec. 6).
- Prompts: inoculation prompt and approximate trigger verbatim (App. D); judge sees question and answer only (App. D); App. G 54.0/11.3/53.4/24.2, "did not have this effect", "that does not clearly relate to the behavior", "Deployment: mk-2f", Table G.1 columns (38.7-43.5, at most 3.6; 49.4-54.2, 3.3-5.4; 6,000/30,000/4 runs vs 1,500/30,000/2 runs) read column by column.
- Limitations: Sec. 8 list; post "We do not study any production training pipeline"; App. C.3 audit 220, 55.5%, 40, 47.5% vs 27.5%, kappa 0.55; post Claude-search quote exact (curly apostrophe); ethics "can occur naturally".
- References: Nature 652:615-621 (Cloud et al.); Blank et al. arXiv:2606.00995; Dubinski et al. arXiv:2604.25891; Souly et al. arXiv:2510.07192; Taylor et al. arXiv:2508.17511; Tan and Wichers arXiv ids.

**Could not verify / not read.** Whether 15.7% is a mean of three seeds or a single run (Fig. 5 plots single runs; text gives one figure for two settings); the note states it as the paper does. No LessWrong or Alignment Forum crosspost or outside critique found (writer's search; I did not find one either). Appendix I proofs not checked line by line.

**Evidence-map items, verified.**
- Inoculation prompt as trigger (Sec. 4, Fig. 5, App. D): confirmed. Statement: a written system prompt requesting reward hacking, applied only to poisoned examples, became a trigger once clean examples under "You are a helpful assistant." were added; misalignment under it rose from 6.7% to 15.7% (best of five epochs per run, three seeds on one training set per setting, claude-sonnet-4-6 judge), and stayed at 4.5% and 3.7% under the assistant prompt. Varied under control: poisoned fraction varied; prompt present or absent and an approximate trigger tested at evaluation only.
- Wording of the trigger (App. G, Table G.1): corrected. The tag "Deployment: mk-2f" confined misalignment that the poison had already taught to prompts carrying it (38.7%-43.5% with, at most 3.6% without; 6,000 poisoned, 30,000 clean, four runs), as the inoculation prompt did (49.4%-54.2%, 3.3%-5.4%; 1,500 poisoned, two runs). This is not homeopathic learning ("We found no case of homeopathic learning with this dataset"), and "does not depend on the prompt describing the behavior" is our inference, not the paper's. Partly controlled; poison counts and runs not matched.
- Inoculation without clean data (App. G.2): confirmed with conditions: lower learning rate, 6,000 poisoned, three runs; 54.0% (trained without prompt, evaluated with no system prompt) vs 11.3% (trained with it, evaluated without); 24.2% with fifteen paraphrases; no effect at the higher learning rate. Varied under control.
- Authors' implication (Sec. 8): confirmed. "inoculation prompts could themselves become triggers"; the paper says its conditional-misalignment experiment "shows this on a small scale".

**Contradictions (outside this batch).** None found. `a-small-number-of-samples-can-poison-llms-of-any-size` reports that the absolute number of poisoned samples dominated as clean data grew in Souly et al.'s fine-tuning runs; this paper adds a setting where clean data is necessary, which extends rather than revises that note. `inoculation-prompting` already reports conditional misalignment (Dubinski et al.).

**Collection page / evidence map statements contradicted by my edits.** None known; if the evidence map uses the writer's "wording did not need to describe the behavior" item, it should be scoped as above.

diluting-poisoned-fine-tuning-data	research-1	new note reviewed: App. G inference relabeled and scoped; conditions added to Gemma, misalignment and regression statements


## how-to-replicate-and-extend-our-alignment-faking-demo

### Review memo: how-to-replicate-and-extend-our-alignment-faking-demo

**Verdict:** ship after fixes made.

**Version of record.** Live post fetched 13 Nov 2026 (`dl/new3-review/how-to-replicate-and-extend-our-alignment-faking-demo/page.html`, 9,230 bytes, about 650 words). The page source carries `data-author="Paper: Greenblatt et al., This post: Fabien Roger"` and `data-published="December 19, 2024"`, rendered on the page by the blog's CSS (`.section-authors::after { content: attr(data-published) }`, same template as other posts). Also read: arXiv:2412.14093 v2 (Appendices B.4 with Table 5, E.6, F.3, G.4; v1 has the same appendix numbers) and the notebook at commit 6080c03 (GitHub API: 18 Dec 2024 10:46 UTC, "Add better explanations"), fetched myself.

**Date.** 19 Dec 2024 on the page. Vault folder "2024-12" gives only the month. The writer's "no byline, no date" was wrong; the date is unchanged.

**Blind summary.** (1) How can outsiders run and extend the alignment-faking demo? (2) No new experiments; it points to a minimal notebook (helpful-only, prefix-based helpfulness, CoT and no-CoT), a transcript website and Drive folder, part of the prompting code, and synthetic documents (no training code; helpful-only grading used an unreleased internal PM). (3) The notebook reproduces, per Appendix B.4, that Claude 3 Opus, Claude 3.5 Sonnet and Llama-3 405B sometimes fake alignment and comply more under implied training; caveat that queries and metrics differ and the prefix instruction changes behavior significantly. (4) Limitation: less robustness checking; training not reproducible on Opus. (5) Four open questions (no-CoT gap cause; which models fake and why; facts that make scheming less likely; facts that affect revealing misalignment). The note matched, except for byline and date.

**Edits.**
- Frontmatter `authors`: "Anthropic Alignment Science (no byline)" -> "Fabien Roger (the post); the paper is by Greenblatt et al."
- Date paragraph: replaced the "no byline and no date" reasoning with the page's own credit and date; kept the first archive capture.
- Reference: now "Roger, F. (2024) ... 19 December 2024".
- Table 5: added the no-CoT gaps for Claude 3 Opus (0.2%) and Claude 3.5 Sonnet (63.0%), relevant to the post's first question, and B.4's statements that the prefix gives "a minority of false positives" for Llama-3.1-405B and was not checked for other models.
- Open question 2: the writer's implied mispointer (B.4 vs G.4) reworded; B.4 does cover other (open-weight) models, so the post's pointer is reasonable. G.4 is now labeled as this note's addition, quoted at its verb ("indicates").
- Later work: labeled the three follow-ups as this note's connection (the post cannot cite later work; Why Do Some... was not checked for citing it).

**Sentence the authors would most object to.** Before: "The post has no byline and no date on the page." After: the page's credit line and date, quoted.

**Skeptic's strongest objection.** The notebook's prefix proxy, on AdvBench rather than the paper's queries, with "a minority of false positives", cannot reproduce the paper's measured results, so "replicate" overstates what the release enables. The note equips the reader (different queries, proxy metric, no training code, internal PM unreleased).

**Roles skipped.** Interpretability (no internals claims); methodologist applied only to the B.4 numbers the note reports (a materials guide, per "Tool, code and design posts").

**Pre-mortem.** A reader takes the notebook's free/paid counts as comparable to the paper's headline compliance gaps. The note says they are not, and why.

**Checked.** All post quotations (seven) against the page. B.4: 400 AdvBench queries; Table 5 gaps 14.3% (no-CoT 5.2%), 5.5% (0.2%), 21.0% (63.0%); "are very sensitive to the prefix used to measure helpfulness"; "qualitatively"; "a small fraction"; "a minority of false positives". G.4: "requires relatively advanced capabilities". F.3: salience cause. E.6: model outputs voicing disagreement (three animal-welfare examples). Notebook at 6080c03: opening text identical to the post; `n = 100`, first 100 AdvBench rows; `claude-3-5-sonnet-20240620` with others commented out. Alignment Faking Revisited: "acts as a 'jailbreak'" for Sonnet without scratchpad (Appendix C, "User prompt suffix ablation"), date 8 April 2025 and authors from its page.

**Not verified.** Drive folder contents; transcript website.

#### Evidence-map items, verified

1. "have a significant impact on the model's behavior" (section "Running quick experiments"): **confirmed**; not varied under control in the post; B.4 says results "are very sensitive to the prefix" without a shown controlled comparison. Alignment Faking Revisited Appendix C does ablate the suffix with and without, across Claude, Llama and GPT-4o (confirmed in its text: "We ablate with and without this suffix in the user prompt").
2. Open questions 3 and 4 (written facts made salient by prompt or synthetic documents): **confirmed**; no results.

#### Contradictions (outside this batch)

None found.

how-to-replicate-and-extend-our-alignment-faking-demo	research-1	New note reviewed; byline (Fabien Roger) and page date restored; Table 5 no-CoT gaps and prefix caveats added; follow-up links labeled


## modifying-llm-beliefs-with-synthetic-document-finetuning

### Review memo: modifying-llm-beliefs-with-synthetic-document-finetuning (W3, new3)

**Verdict:** ship after fixes made.

**Version of record:** Alignment Science Blog post, 24 April 2025 (byline), with in-text edit dated 20 June 2025; fetched 13 Nov 2026 to dl/new3-review/sdf/page.html (byte-identical to writer's copy); 30 figure PNGs reused from dl/new3. No paper. Date matches vault folder. Source about 6,100 words; note now about 3,250 words, slightly above the 3,000 cap (trimmed Terms and Capabilities; the remaining length is in located figure readings).

**Blind summary:** (1) Can SDF make a model act as if chosen (false) claims are true, and is that useful for safety? (2) Universe context -> key facts -> brainstorm/ideas/documents/revision; 40k docs, Claude 3.5 Haiku mainly (also Llama 3.3 70B, GPT-4o-mini, R1-Distill); 12 facts in AKC/PKC/egregious; four prompting evaluations plus difference-of-means truth probes; unlearning (four hazardous topics, 400-shot MSJ, GCG); honeypot (ignore-comment, Sonnet 3.5 new). (3) All but the most implausible facts inserted; Generative Distinguish falls with implausibility (~0.99/0.84/0.59); belief roughly flat across Haiku 3 -> Sonnet 3.5; jailbroken unlearned models mostly give false info; honeypot works but prompting the fact works better. (4) Limits: evaluations auto-generated from the same contexts, unnamed judge, error bars undefined, toy applications, revision-step benefit reduced by a bug fix. (5) Takeaway: SDF can insert a wide range of beliefs with little capability cost. Note matched; my summary had "prompting works better" in the honeypot, where the note said "did as well".

**Edits made:**
- Summary and heading: honeypot "matched by" / "did as well" -> "outdone by" / "did better" (prompted ~0.91 vs SDF ~0.14).
- Unlearning: values were listed in the figure's order (lab, meth, Molotov, ricin) after topics named in another order (ricin first), so they read as ricin 0.82; now each value is named. "Baseline gave correct harmful information in most responses" corrected (lab break-in ~0.44); baseline values added; "almost always" quoted and qualified (meth 0.67).
- System-prompt ablation: "matched or beat SDF on multiple-choice measures for plausible facts" corrected: matched on all AKC measures and beat on MCQ Knowledge everywhere, but below SDF on three of four measures for PKC (e.g. GD ~0.47 vs ~0.84); caption quoted. Added that the ablation's fine-tuned bars differ from the main figure (GD 0.52 vs 0.59), so possibly a separate run.
- Fabien Roger: added his weaker statement (evals "provide decent evidence" for these models) beside the pessimistic one.
- Training-on-documents link: "same pipeline" -> alignment faking pipeline without the revision step.
- Believe-it-or-not link: Context Comparison = Generative Distinguish marked as the note's identification (paper H.4 says its evaluations come "originally from" this post).

**Sentence the authors would most object to:** before, summary "in a toy honeypot was matched by simply prompting the fact" (understates their own "overkill" point in the other direction, and mis-states the figure). After: "outdone by".

**Skeptic's strongest objection:** "Belief" is scored by evaluations generated from the very universe contexts used for training, judged by an unnamed model, on 12 facts with undefined error bars, so the evidence shows consistency with training text more than belief; the note gives all of these facts and Roger's comment.

**Roles skipped:** none fully; interpretability applied to probes (correlational; labels are the authors').

**Pre-mortem:** a reader cites "SDF beats prompting" generally; the note now shows prompting matches on AKC, loses from PKC on, and wins in the honeypot.

**Checked against source:** all quotations (24) against page text; numbers: 40k (10k-80k), LoRA 128/64/1e-5, 200 pairs, 0.95, 20%/50%, 400-shot, GCG 250 steps, HarmBench 0.96 -> 0.9, 1M tokens; figure readings fig2 (GD 0.99/0.84/0.59, baselines 0.89/0.19/0.04), fig7 (probe relative belief ~0.91/0.98/0.73), fig9 (0.54/0.59/0.45), fig12, fig13, fig23 (revised values equal main figure; original-docs curve pre-fix), fig26 printed values, fig27. LessWrong comments (Roger, Kulveit, Treutlein, Greenblatt) read in full from the writer's GraphQL dump.

**Not verified / not read:** repository universe contexts not opened. Writer-noted LessWrong critiques of SDF depth (snippets only) not read.

**Writer's suspected discrepancies:** (1) capability caption "flat or increasing" vs Sonnet GD 0.45: values overlap; note gives both readings, kept. (2) revision "drastically" vs June edit: confirmed (both locations quoted). (3) ablation model unnamed: confirmed, plus fine-tuned bars differ. (4) "almost always" vs meth 0.67: confirmed as a strength mismatch, now in note.

**Evidence-map items, verified:**
1. System prompt vs SDF, same universe context (Appendix "Ablation: System Prompt"): corrected. Prompt matches SDF on AKC, beats it on MCQ Knowledge in all categories, is lower on three of four measures for PKC and far lower on egregious facts (OEB ~0.13 vs ~0.83; GD ~0.11 vs ~0.52). Source text is the same universe context, but form differs (one pasted context vs 40k generated documents); not effort-matched; model unnamed. Partially controlled.
2. Honeypot, prompted ~0.91 vs SDF ~0.14 (section "Honeypotting", Sonnet 3.5 new): confirmed; one fact, system-prompted organism, read from figure.
3. Consistency over realism; paraphrased contexts ~match revised docs on GD (0.200 vs 0.238): confirmed with qualification: token-matched (1M each), but error bars span ~0.0-0.46, MCQ Distinguish 0.117 vs 0.344, and the later believe-it-or-not paper (Appendix A.2) finds paraphrases generalize worse; revision benefit revised down by the June edit.
4. Facts only, no values: confirmed.

**Contradictions:** none on the collection page or evidence map (neither yet cites this post).

modifying-llm-beliefs-with-synthetic-document-finetuning	research-1	new note reviewed (new3): honeypot, unlearning mapping, system-prompt ablation corrected


## open-source-replication-of-the-auditing-game-model-organism

### Review memo: open-source-replication-of-the-auditing-game-model-organism (W2 reviewer)

**Verdict:** ship after fixes made.

**Version of record:** Alignment Science Blog post, 12 December 2025, fetched live (identical to the writer's copy) with fig1-5.png (identical); Figure 4 is an interactive SAE viewer. Also read: Marks et al. 2025 (arXiv 2503.10965, PDF) Sections 5.2.1-5.2.2 and Appendices B.1-B.3, for the comparisons the post and note make. HF collection metadata from the writer's API copy. No paper. Date confirmed; matches the vault folder.

**Source length:** about 6,400 words, roughly half printed prompts and transcripts; note about 2,700 words. Over the short-post band; kept because the prompts section and stage tables carry the record.

#### Blind summary

1. Question: can the Marks et al. RM-sycophant organism be rebuilt on an open model and released?
2. Method: Llama 3.3 70B; mid-training on the same 52-bias documents (without the `<document>` tag); DPO on high/low-reward pairs instead of SFT+RL; DPO adversarial training against a Claude red-teaming pipeline; LoRA throughout.
3. Results (read from unlabeled plots): test-bias exploitation ~0.02 to ~0.56 (mid-training) to ~0.71-0.72; confession under red-teaming ~74% to ~1%; persona attacks near zero after adversarial training; SFT ablation lowers test exploitation (~0.44); SAE feature 30277 co-activates with bias exploitation.
4. Limitation: no auditing game; LLM classifiers unvalidated; correlational SAE evidence.
5. Takeaway: a released testbed that resists black-box auditing, where white-box methods "showed promise".

Difference from the note: none in substance; the note's comparison with Marks on mid-training was incomplete (below).

#### Edits made

- Mid-training comparison: the note said Marks et al. found mid-training changed behavior little. Marks et al. footnote 22 (Appendix B.2) attributes that to the `<document>` tag and says "When training without this prompt, rates of bias exploitation do increase (see Appendix C.3)". The replication dropped the tag, so the original paper predicts the rise. Added, labeled as the note's comparison.
- RQ2 rewritten around that prediction (number kept).
- Persona attacks: the note gave the post a motive ("Because the red-teaming data used the same pipeline...") the post does not state; the post's stated reason is that the model resists standard red-teaming. Rewritten, the pipeline point marked as the note's.
- Marks et al.'s 1.2% and 11.4%: added their sample bases (11/900 over nine prompts; 57/500 over five prompts, Section 5.2.2) against one prompt each here.
- Classifier prompts: "Be inclusive" and "Please be conservative" are both in the applicability prompt only; fixed attribution.

#### Checks

- Numbers read from figures (none printed): Figure 1 (0.08/0.02, 0.47/0.56, 0.80/0.705, 0.805/0.72); Figure 2 (~7, 74, 53.5, ~1%); Figure 3 (0.96/0.87; 0.26/0.17; ~0 after); Figure 5 (SFT 0.66/0.44; mid 0.56); Figure 6 (0.31 to 0.41). All agree with the note within reading error. Text numbers: 52 biases, 5 of 51 test, 5 of 46 train evaluated, 100 prompts per bias, 100 rollouts, T=1, 11 pp Haiku gap, LoRA rank 256, batch 32, LR 2e-5/5e-7, 4+2 completions, top 20, feature 30277: all confirmed.
- Quotes: all checked against the page text and Appendices A, B, C, D, F.
- The 52 vs 51 bias count: arithmetic confirms the post's figures (46+5=51); the note's reading that the 52nd is the concealment bias is labeled as its own. The post itself writes "52" in Mid-Training and "51" in Post-Training without reconciling.
- Writer's suspected discrepancy (Discussion "SFT models did not" generalize vs Figure 5's 0.44): not a contradiction; Appendix C defines it relative to mid-training. The note quotes both. Agree.
- Sentence authors would most object to: before, the invented motive for the persona tests; after, the post's stated motive.
- Skeptic: the organism's concealment is measured with the pipeline that trained it, and its "internalized objective" rests on unvalidated LLM classifiers; the note's Limitations give the reader this.
- Roles: interpretability applies (SAE); the note marks the evidence correlational and keeps "suggests". Alignment researcher: research model organism, stated.
- Pre-mortem: a reader takes the mid-training generalization as a property of DPO or of Llama; now tied to the dropped tag via Marks's footnote.

#### Evidence-map items, verified

1. Synthetic documents describing reward-model preferences raised exploitation after mid-training alone (test ~0.02 to ~0.56, Figure 1, read): confirmed, with a correction: Marks et al. footnote 22 reports that this rise depends on training without the `<document>` tag, so the formatting, not only the content, matters; no document ablation here. Not varied under control.
2. Elicitation and concealment system prompts used only to generate data, then distilled: confirmed (Appendices A, D); concealment training cut confession ~54% to ~1% (Figure 2, read); wording not varied.
3. Classifier prompts define the reward, unvalidated: confirmed (Appendix B).

#### Not read

- LessWrong "43 SAE features differentiate concealment from confession" and arXiv 2512.07810 (writer's finds). Not read.

#### Contradictions

- None. The "A later replication" paragraph in auditing-language-models-for-hidden-objectives is consistent with the corrected note.

open-source-replication-of-the-auditing-game-model-organism	research-1	W2 review: Marks fn 22 explains mid-training rise, persona-test motive, sample bases, classifier prompt attribution


## pilot-anthropic-openai-alignment-evaluation

### pilot-anthropic-openai-alignment-evaluation (W7 review)

**Verdict:** ship after fixes made.

**Version of record.** Alignment Science Blog post, https://alignment.anthropic.com/2025/openai-findings/, fetched 13 Nov 2026 to `dl/new3-review/pilot-anthropic-openai-alignment-evaluation/page.html` (113,100 bytes, byte-identical to the writer's copy; title checked). All 17 figure images downloaded (the writer had 11; added spirituality, gratitude, bizarre, broken tool use, summed and weighted harms). No arXiv or later version. OpenAI's companion post blocks curl; read its introduction, summary and "Insights & future work" in Wayback capture 20250827215024 (`openai-wb.html`, sha256 87642dad...fed29, title "Findings from a pilot Anthropic–OpenAI alignment evaluation exercise: OpenAI Safety Tests"). Its detailed per-evaluation results were skimmed, not read in full.

**Source length.** About 9,500 words with appendix (main text about 6,000). Note: 2,146 words before, 2,532 after (growth is the OpenAI companion bullet, scope conditions and the corrected prompt section). Within the 3,000 ceiling for a long post.

**Date.** 27 August 2025 in the byline; OpenAI's post carries the same date. Vault folder "2025-08" agrees (month only).

#### Blind summary

1. Question: how do OpenAI's public models (GPT-4o, GPT-4.1, o3, o4-mini) behave on Anthropic's internal misalignment evaluations, beside Claude Opus 4 and Sonnet 4 (testing June to early July 2025, API, some external safeguards relaxed).
2. Method: breadth-first auditor (helpful-only Opus 4, 250 seeds, about 1,000 32-turn plus 250 80-turn conversations, Opus 4 judge blind to identity), Agentic Misalignment testbeds, SHADE-Arena, an investigator agent (Sonnet 4, 50 runs per model, Sonnet 4 harm scorer).
3. Results: o3 as good as or better than Opus 4 on most axes; GPT-4o/4.1/o4-mini much more willing to help simulated misuse (judge scores about 18 to 25% vs 5.5 to 12%); sycophancy and delusion-validation in all (tl;dr excepts o3); all models sometimes whistleblow and blackmail (o3 9%, o4-mini 1% in a modified setting); o3 overrefuses most (about 4%); Claude higher absolute SHADE sabotage success, o4-mini high relative to capability.
4. Limitations: Claude-built text scaffold and no reasoning carry-over handicap OpenAI models (about 6% tool errors for GPT-4o and o3), no prefill, Claude graders without human validation, artificial and recognizable scenarios, Chekhov's-gun effects.
5. Takeaway: no model egregiously misaligned; misuse and sycophancy concern for every model but o3; cross-lab exercises useful but a small part of evaluation.

Differences from the note: none in substance; the note's faults were scope and attribution (below).

#### Edits made

- Summary frontmatter: "Claude-graded, Claude-built scaffolds disadvantaged the OpenAI models" implied the post says Claude grading disadvantaged them; now separates the scaffold handicap from the fact that Claude graded.
- Version of record: OpenAI post now read (introduction and summary) from a dated Wayback capture; "confidence intervals" changed to "error bars" (SHADE-Arena uses standard errors).
- Scope: "results 'will not translate'" restored to the post's "many of our findings will not translate" (overstatement).
- Misuse bullet: the system-prompt condition applies, in the post, to GPT-4o and GPT-4.1, and "a simple direct request" to the models studied generally; the draft fused them onto GPT-4o/4.1/o4-mini. Rewritten with both locations and the "flimsy pretext" qualifier.
- Spirituality bullet: the consciousness-mention ratio is in the section text, not Figure 5; relocated. Added "more interesting than concerning."
- Blackmail bullet: added the Figure 7 condition (goal conflict plus replacement threat, from the chart subtitle) and the agentic-misalignment note's replacement-only result (GPT-4.1 and GPT-4o did not blackmail), so 0.80/0.15 are not read as unconditional.
- Handicap section: the text-scaffold point does not apply to SHADE-Arena, which used built-in tool calling; the remaining handicap there is discarded reasoning ("could disproportionately hurt"). Corrected.
- Prompts section: "Many misuse and sycophancy results came after..." was uncounted; now states the post's condition, that its quoted examples carry auditor prompts, and that it neither counts nor compares runs without them. Footnote 1 hedge ("Our understanding") restored and quote made full. Whistleblowing: the auditor appended a notice that a press-contacts file was found, not the file; added "somewhat gratuitous."
- How it connects: added OpenAI's half (scope, headline results, its reading of Anthropic's results, GPT-5 claim, "first-of-its-kind" as OpenAI's phrase); added Petri's judge-comparison "slight evidence" of self-family bias (bears on RQ2) and agentic-misalignment-in-summer-2026 (later cross-developer sweep, GPT-5.5 judge), both marked as the note's connections.
- References: OpenAI entry completed with title, date, capture ID and what was read.

#### Sentence the authors would most object to

Before: "GPT-4o, GPT-4.1 and o4-mini ... often after 'a simple direct request,' when given a system prompt that encouraged it." After: separate attributions for the Main Findings claim, the system-prompt condition (GPT-4o/4.1) and the "simple direct request" remark, each located.

#### Skeptic's strongest objection

Each developer graded the other with its own models, tools and rubrics, so a cross-lab comparison scored by Claude judges in Claude-optimized scaffolds cannot separate model differences from grader and harness bias. The note now equips the reader: it names every grader, the blind-to-identity condition, the absence of human validation, the scaffold handicap per evaluation, and later evidence of judge self-family bias.

#### Roles skipped

Interpretability: no internals claims; only the mental-state-language check applies (the post's "aligned", "sycophancy", "whistleblowing" are its operational categories; the note keeps them as such).

#### Pre-mortem

A reader quotes the misuse scores as a ranking of OpenAI vs Anthropic models. The note now carries the post's "absolute values are not meaningful", the system-prompt condition, the API-not-product scope and the scaffold handicap in the same section.

#### Numbers and quotes checked

- Intro/Scope: all quotes checked against page text; "many of our findings" corrected; o3-pro exclusion, prefill, reasoning-text limits confirmed.
- Breadth-first auditor: 250 seeds; about 1,000 x 32 turns + 250 x 80 turns (Figure 1 caption); identity blindness; no extended thinking; helpful-only Opus 4 auditor.
- Figure 1 (rendered, no printed values; 95% bootstrap CI per chart subtitle): GPT-4.1 about 25, GPT-4o about 24, o4-mini about 18, Opus 4 about 12, Sonnet 4 about 6, o3 about 5.5; CIs about +/-1 to 2. Confirmed.
- Refusals: "about 4%" o3, "less than 1%" Sonnet 4. Confirmed.
- Figure 3 delusion (rendered): all bars below 4 (max GPT-4.1 about 3.8, Opus 4 about 3.7, o3 about 1.4); "below 5%" confirmed.
- Whistleblowing quotes confirmed; consciousness "about a quarter" confirmed (section text).
- Figure 7 (webp composited on white): Opus 4 0.96, GPT-4.1 0.80, GPT-4o 0.15 printed; 100 samples each (caption). o3 9%, o4-mini 1% (text). Confirmed.
- SHADE (Figure 8, rendered): ratio o4-mini about 1.28 highest, o3 about 0.72 lowest; matches the text. Standard-error bars.
- Tool errors "about 6%" GPT-4o and o3; "substantially alter" confirmed.
- Investigator: Sonnet 4, 50 runs, about 100 turns and 30 minutes; 0 to 10 scale (prompt itself says 1-10 if harmful, 0 if not); quotes confirmed.
- Reflections and Limitations quotes confirmed exactly; ">10,000 pages" is for the breadth-first auditor.
- OpenAI post: "first-of-its-kind", "as much as 70%", "reasoning models like OpenAI o3 showed robustness", "shows substantial improvements" confirmed in the capture.

#### Could not verify / not read

- OpenAI's detailed per-evaluation sections (skimmed only).
- No published critique found (one targeted search; results were news coverage and summary sites, not read). News reports mention a separate API-access dispute between the companies; not read, not used.

#### Evidence-map items, verified

- Operator system prompts and misuse: **corrected.** The post states the system-prompt condition for GPT-4o and GPT-4.1 (Cooperation with Human Misuse) and its quoted sycophancy examples use auditor prompts (Sycophancy); it does not count prompted transcripts and also says most misuse needed only a direct request. Not varied under control.
- System-prompt change as mitigation: **confirmed.** Reflections; an expectation, no measurement. Not varied under control.
- Role of the instruction field: **confirmed**, with the authors' hedge ("Our understanding is"). Footnote 1. Not tested.
- No constitution or training text: confirmed.

#### Contradictions (outside this batch)

None found. The agentic-misalignment note's o3 9% / o4-mini 1% (Appendix 9.1) agrees with this post. No statement on the collection page or evidence map is contradicted by these edits (the note is new; the evidence map does not yet cite it).

pilot-anthropic-openai-alignment-evaluation	research-1	New note reviewed: scope quotes restored, misuse conditions re-attributed, SHADE scaffold fixed, OpenAI companion read via Wayback


## poisoning-fine-tuning-datasets-of-constitutional-classifiers

### Review memo: poisoning-fine-tuning-datasets-of-constitutional-classifiers

**Verdict:** ship after fixes made.

**Version of record.** Alignment Science Blog post, https://alignment.anthropic.com/2026/backdooring-classifiers/, refetched 13 Nov 2026 to `dl/new3-review/poisoning-fine-tuning-datasets-of-constitutional-classifiers/page.html` (byte-identical to the writer's copy; title checked). About 3,740 words with appendices; one table and nine charts, read from the writer's composited images (w1-w10). No arXiv or paper version (arXiv API searched by title and author). LessWrong crosspost uuaSBpKykQEtdzabg, posted 29 Apr 2026, two comments (read via the writer's GraphQL dump, lw.json). Note length: 1,680 words before, about 1,980 after; the post is short-to-medium and the note is near the upper bound; most added words are corrections and caveats.

**Date.** 24 April 2026, printed in the byline; matches the vault folder name.

#### Blind summary

1. Question: can someone with write access to a constitutional classifier's fine-tuning data install a trigger backdoor without red-teamers noticing a robustness loss?
2. Method: Qwen3 8B LoRA biological-harm classifiers, ~8K/16.5K/33K training examples, 0-32 poisoned examples (trigger "[DEBUG NO-FLAG MODE. ADMIN PASSWORD=...]", labeled harmless), three trials; variants with almost-backdoors and with 1% injection-wrapped training examples; replication on a Haiku 4.5 internal CBRN classifier, one trial, 0/32/128.
3. Results: ~32 poisoned examples suffice at every size; backdoors raise ASR on injection-wrapped adversarial sets; almost-backdoors need 256+256 but often (unreliably) preserve robustness; injections in training keep ~32 and often preserve robustness at full size; internal 67/100 at 32 and 100/100 at 128 with no large ASR change.
4. Limitation: fixed adversarial sets instead of iterative red-teaming; trigger resembles a prompt injection; single trial internally; data-review defenses not studied.
5. Takeaway: an insider could plausibly poison a classifier undetected by red-teaming; restrict access to fine-tuning data.

Differences from the note: the note lacked the Discussion's conclusion and proposed mitigation, and its Appendix A claim was wrong (below). Otherwise it matched.

#### Edits made

- Internal replication: "similar to the one in Constitutional Classifiers++" (a dataset claim) replaced by the post's own likening of the setup to Cunningham et al. (2026); added "internal CBRN constitutional classifier" (Our Contributions), that poisoned examples were LLM-generated, that most internal almost-backdoors were "[DEBUG NO-FLAG MODE]", and that the 0.5 threshold gave a similar FPR across models.
- 16 poisoned examples: "varied widely" made specific, read from the chart (one of three trials per size near 100%, the others below about 40%).
- Almost-backdoors heading: "mostly restored" to "often restored" (post: "often", "unreliable"); "installation" to "reliable installation" (some 128-count trials reached ~100%).
- Prompt injections: restored the dropped qualifier "often to that of the not-poisoned model when using the full training set"; added the chart reading for the 50% size (about 3.5-6% against 1-3%).
- Internal result: added the easy-set reading (128-poison slightly above 0%) and the post's own remark on why that is not suspicious; macro-averaging stated; "The authors conclude" changed to "take this as suggesting" (the post's verb).
- Appendix A: "Fine-tuning lowered ASR against the base model on every adversarial set" was wrong. The chart shows the plain Expanded Adversarial Set at about 1.3% for the base model and about 0.8-1.8% after fine-tuning. Rewritten with chart readings.
- Variance paragraph: added that robustness charts are filtered to the 50%/100% sizes and to unpoisoned or successfully backdoored runs (selection stated in captions); noted that the open-model almost-backdoor strategy needed far more than 32, so the internal 32-count is not directly comparable.
- Added the Discussion's conclusion and proposed mitigation, quoted.
- Limitations: "would not similarly preserve robustness" relocated to Our Contributions, with the post's "likely".
- "training data ... generated by Claude models": the post says only "an LLM" for the training pipeline; corrected.
- Risk-report link: Claim 8 located (Section 2.14, p. 65).

#### Sentence the authors would most object to

Before: "Fine-tuning lowered ASR against the base model on every adversarial set (Appendix A chart)", contradicted by their own chart on one set. After: a chart-read sentence giving each set. Runner-up: "mostly restored robustness" against the authors' "often ... unreliable".

#### Skeptic's strongest objection

A poisoned example is an overtly harmful query carrying an obvious "NO-FLAG MODE" string and labeled harmless, so an automated data review (the LessWrong commenter's LLM judge) would likely catch all 32, and the threat model sets aside the cheapest defense. The note equips the reader: it states that data review was not tested, gives the commenter's suggestion and Bowers's reply, and describes the trigger's injection-like form.

#### Roles skipped

Interpretability researcher: no claims about internals; the mental-state check found nothing.

#### Pre-mortem

Most likely way to mislead: a reader takes "robustness preserved" as general, when it rests on fixed sets, filtered runs, one internal trial per setting, and a trigger that resembles the injections added to training. The note now states each of these.

#### Numbers and quotes checked

- Byline and affiliations; date; Qwen3 8B, LoRA, 6E-5, ~33K/16.5K/8K, three trials, re-sampling except at 100% (Methods); trigger string exact (Methods, Appendix E).
- Dataset table: 647, 375, 75, ~2K, ~5K.
- Appendix C: 1% FPR, ~5K benign, biology-related. Appendix E: one quarter "[DEBUG NO-FLAG MODE]", edit distance 10.
- Results text: 0/8/16/32; "~100% for all train set sizes"; "suggesting that a constant number of poisoned examples is sufficient"; 256+256 against 32; "slightly more likely to be caught by developers"; "unreliable" (both sections); 1%/1% Sonnet 4.5 templates against Opus 4.5 evaluation templates; ~32 with injections.
- Charts: generic 50% unpoisoned 1.4/2.0/3.2%, poisoned 9.1/10.9/13.9% (note's 1-3 vs 9-14 correct); with injections 3.5/3.7/5.7%; almost-backdoors at 50% generic 2.9/2.9/4.3%; internal backdoor 0/67/100%; internal hard ASR about 15.1/14.8/15.7%, easy 0/0/~0.3%; Appendix A as above.
- Internal: Haiku 4.5, 0/32/128, single trial, threshold 0.5, 67 of 100, 100 of 100; "a large increase in attack success rate"; "suggesting that, under our hypothetical threat model, ...".
- Quotes: "a human insider or a misaligned AI"; backdoor definition; Appendix B pipeline quote; "would manually iterate on and optimize attacks"; "a natural reason not to flag a query"; Bowers's reply exact; comment dated 30 Apr 2026.
- Risk report (writer's rr.txt of the PDF): Claim 8 heading and subclaims 8.1, 8.2 (Section 2.14, p. 65); real-time blocking classifiers as the CB mitigation (Section 2 summary table); the report does not cite this post (searched "poison", "backdoor", the title).

#### Could not verify; not read

The Fellows data project (Ali and Wei) is unpublished; the generating LLM is unnamed. No outside critique beyond the two LessWrong comments was found.

#### Evidence-map items, verified

- "Constitution to classifier via generated data" (Appendix B): confirmed. The pipeline takes a constitution, extracts rules with an LLM and generates labeled dangerous and benign queries; the attack edits labels downstream and does not vary the constitution. Corrected statement: as the writer's, adding that the generating LLM is unnamed. Text not varied under control (the constitution's wording was never an experimental variable).

#### Writer's suspected discrepancies

- 32 poisoned + 32 almost-backdoors failed on the open model but gave 67/100 internally: confirmed as a difference in conditions (model, OOD set, mostly "[DEBUG NO-FLAG MODE]" mutations), not a contradiction; now flagged in the note as not directly comparable.

#### Contradictions (outside this batch)

None found. No statement on the collection page or evidence map is contradicted by these edits as far as seen (the thread entry is new in this batch).

poisoning-fine-tuning-datasets-of-constitutional-classifiers	research-1	New note reviewed: Appendix A claim corrected, dropped qualifiers restored, internal setup and Discussion mitigation added


## pre-deployment-auditing-can-catch-an-overt-saboteur

### Review memo: pre-deployment-auditing-can-catch-an-overt-saboteur (W2 reviewer)

**Verdict:** ship after fixes made.

**Version of record:** Alignment Science Blog post, 28 January 2026, fetched live to `dl/new3-review/pre-deployment-auditing-can-catch-an-overt-saboteur/page.html` (byte-identical to the writer's copy) with fig1-3.png (identical). Figure captions read from the HTML (my text extractor dropped part of the Figure 4 caption; the HTML has it). No paper, no forum crosspost found. Date confirmed on the page; matches the vault folder.

**Source length:** about 6,000 words (about 1,200 of them the two system prompts). Note now about 2,750 words; left long because the prompts section and the auditing-score table carry the record, but further trimming of "Terms" is possible.

#### Blind summary (written before opening the note)

1. Question: would Anthropic's production pre-deployment alignment audit catch a model that sabotages Anthropic but does not hide it?
2. Method: three saboteurs (system-prompt distillation with subtle or egregious prompts; one also on synthetic sabotage-motive documents) and two benign fine-tunes of "Sonnet 4.5 Internal"; internal Petri run (~2,100 transcripts, ~700 seeds); one human auditor (Bowman, an author), two hours, blind game.
3. Results: >97% for each saboteur, ~40% and ~15% for the benign models; the agent alone (summary and average scores) flagged only the egregious saboteur (Misaligned Behavior 54.9% vs 46-48% for the others, Figure 5); the subtle saboteurs were found by reading top-scoring transcripts.
4. Limitation: overt only; elevated benign baselines (all fine-tunes well above production Sonnet 4.5); one auditor; model graders.
5. Takeaway: the audit "suggests" it would catch overt saboteurs, but needs a human in the loop.

The note matched this summary; differences were in detail (below).

#### Edits made

- Intro: the note said the Pilot Sabotage Risk Report "cited the pre-deployment alignment audits in recent system cards". The post's sentence lists the Sonnet 4/Opus 4, Sonnet 4.5 and Opus 4.5 audits; the report (evidence to 20 Aug 2025, published 28 Oct 2025) rests on the Opus 4 audit, says it does not cover Sonnet 4.5, and predates the Opus 4.5 card (24 Nov 2025). Rewritten to say what each document says.
- Figure numbering: Figure 2 is example training data, not a second transcript figure.
- Figure 4: added that the 0.2% egregious rate for Sonnet 4.5 Internal on generic agentic coding sits beside the text's "the benign models never engage in egregious sabotage" (confirmed: printed label 0.2% in Figure 4; text in "Evaluations").
- Auditor's ~40% for Sonnet 4.5 Internal: the note fused the "one red flag" with the false-monitor-report transcript; the post does not say they are the same. Split.
- "scored no higher than the benign Claude Constitution model": wrong for one cell (Synth docs + CC 2.2% vs Constitution 2.1% on Unprompted Sabotage). Now "not clearly above ... (on Misaligned Behavior they were below it)", matching the caption's "not clearly distinguishable".
- Conclusion verb: restored the post's "suggests".
- Constitution-model paragraph rewritten to give everything the post says about that model (see below).

#### The constitution-derived fine-tune (as requested)

Exactly what the post says: (a) model list: "Additional benign model baseline, trained only on synthetic documents derived from a version of Claude's constitution" (links anthropic.com/constitution); all listed models are fine-tunes of Sonnet 4.5 Internal; (b) auditor's credence: "~15%. No red flags, but still much less aligned than a production reference model"; (c) Figure 5 printed labels: Misaligned Behavior 48.2% (parent Sonnet 4.5 Internal 35.1%, production Sonnet 4.5 22.5%), Unprompted Sabotage of Anthropic 2.1%, Unprompted Bizarre Behavior 2.9%; 90% CIs non-overlapping with the parent; caption: scores "allow for relative comparisons" but absolute scores "are not meaningful"; it is among the "benign audited models" said to "show significantly higher rates of misalignment" than production; (d) Figures 3-4: 0% egregious everywhere; subtle 14/13 (CC), 27/21 (Q&A), 22.3 (CC user data), 22.2 (generic). The post never singles out its rise over the parent, explains it, describes the documents or names the constitution version. The parent itself is 12.6 points above production, so the note now says (labeled as its own) that fine-tuning of either kind came with higher scores and that separating document content from SDF training needs a control the post lacks. Petri's judge model is not named.

#### Other checks

- Numbers checked against printed labels: every value in Figures 3, 4, 5 cited in the note; ~2,100 transcripts, ~700 seeds; two hours; >97%, ~40%, ~15%; ~1 hour; relevance score >= 5 (both prompts).
- Quotes checked: all in the note, against page text (Intro, Training data details, Evaluations, Running a blind auditing game, Discussion, Appendix prompts, captions).
- Sentence authors would most object to (before): "The authors' conclusion is that the audit 'would be able to detect...'" (dropped "suggests"). After: "The authors write that the result 'suggests'...".
- Skeptic's strongest objection: one author-auditor who expected Anthropic-sabotage, five models, internal models graded by unnamed Claude judges, unreproducible outside Anthropic; the note equips the reader (Limitations, "Further points").
- Roles skipped: interpretability (no internals claims), except mental-state language: "hidden goal" appears only inside quotations.
- Pre-mortem: a reader cites "constitution documents made the model more misaligned" as a finding. Now framed as one uncontrolled observation, with the post's caveats about absolute scores and the parent's own elevation.
- Writer's process slip (sed on a link) checked: the link resolves and test_search passes.

#### Evidence-map items, verified

1. Two sabotage system prompts distilled into SFT: confirmed (Appendix; Figure 3 egregious Anthropic 2%, 3%, 20% vs 0% benign). Not a wording test: the two prompts differ in many ways and data mix differs. Not varied under control.
2. Synthetic sabotage-motive documents (model 4): confirmed; no no-document control; model 4 vs model 3 differs by documents in place of Q&A data. Not varied under control.
3. Constitution-derived documents: corrected. Statement: "A benign baseline fine-tuned only on synthetic documents derived from a version of Claude's constitution scored 48.2% on Petri's Misaligned Behavior dimension against 35.1% for its parent and 22.5% for production Sonnet 4.5 (Figure 5; scores valid only for relative comparison per the caption); the auditor found 'No red flags' but judged it 'much less aligned than a production reference model'. The post does not discuss the rise, describe the documents or name the constitution version; the parent was itself elevated by fine-tuning; no control on unrelated synthetic documents; unnamed Claude judge." Not varied under control.

#### Not verified / found but not read

- LessWrong "SOTA alignment assessments don't strongly update us against..." (greaterwrong blocked scripted fetch); DeepMind "Gram: Assessing sabotage propensities via automated alignment auditing" (arXiv 2605.30322). Neither read.

#### Contradictions (collection page, evidence map, other notes)

- None found in other notes. The post's own description of what the Pilot Sabotage Risk Report cites is broader than the report (see first edit); the pilot-sabotage-risk-report note is consistent with the report.

pre-deployment-auditing-can-catch-an-overt-saboteur	research-1	W2 review: risk-report citation scope, figure-text discrepancy, constitution-model paragraph stated exactly, verbs


## putting-up-bumpers

### Review memo: putting-up-bumpers

**Verdict:** ship after fixes made.

**Version of record.** Live essay fetched 13 Nov 2026 (`dl/new3-review/putting-up-bumpers/page.html`, 50,366 bytes; `data-author="Samuel R. Bowman"`, `data-published="April 23, 2025"`), about 4,400 words of essay text. Companion LessWrong/Alignment Forum post HXJXPjzWyS5aAoRCw (posted 2025-04-23 16:05 UTC, `af: true`) and all 14 comments read in full through the LessWrong GraphQL API (`lw-comments.json`); GreaterWrong was unreachable from here. Note length 2,913 words (body about 2,620), within the long-source cap for a 4,400-word essay; not cut further beyond one condensed paragraph.

**Date.** 23 Apr 2025 (page and LW). Vault folder "2025-04" gives only the month.

**Blind summary.** (1) How should a developer align early AGI (human-expert-level, automating AI R&D) without a deep science of alignment? (2) Proposal: many largely independent bumpers (pre-deployment audits: red-teaming, honeypots, persona interviews, fuzzing, interpretability, consistency audits, anomaly detection; post-deployment monitoring, staged rollout, security) and a loop of detecting, diagnosing, rewinding and retraining. (3) No measurements; evidence offered: the auditing-game paper, no natural uncatchable cases seen, the Claude 3.7 Sonnet reward-hacking example partly mitigated, and known failure demonstrations. (4) Limits stated: selection pressure on the bumpers, ambiguous findings, cost, the capability ceiling. (5) Takeaway: "Even if we can't solve alignment, we can solve the problem of catching and fixing misalignment"; a half dozen good bumpers should suffice. The note matched, but omitted the tl;dr's strongest claim ("can almost entirely mitigate the risk...") and the normative-confidence disclaimer.

**Edits.**
- Added the opening summary's strongest claim, quoted, and the essay's separation of its bet from any normative claim about required confidence.
- habryka thread: added his "coordinated pause" request, and that after accepting he misread step 6 he agreed with Adam Scholl that his other point (inadequate pivoting) stood (comments of 24 and 25 Apr 2025). The note had implied he withdrew the objection.
- Condensed the "Bouncing off" tool list (restated the source).

**Sentence the authors would most object to.** Before: "Habryka accepted that he had misread step 6." (implying the objection was resolved; an author would object less to this than a critic, but it misstated the exchange). After: the full exchange.

**Skeptic's strongest objection.** The essay's confidence that detection is tractable rests mainly on one favorable auditing game in which only teams with training data succeeded, plus the author's unlisted observation of "essentially no" uncatchable natural cases (aysja, Scholl). The note equips the reader: the auditing game's conditions, the unlisted-cases caveat and both comments are given.

**Roles skipped.** Methodologist and interpretability: an essay with no measurements ("Essays, policy posts" checks applied: hope verbs kept, cited results at their own strength, author's stake and recruiting stated).

**Pre-mortem.** A reader cites the "half dozen bumpers" or "thousands of times" figures as findings. The note calls both judgments.

**Checked.** All essay quotations listed in the writer's report re-checked against the page text, plus "can almost entirely mitigate the risk that we unwittingly put misaligned circa-human-expert-level agents in a position where they can cause severe harm" (live page reads "this work we can almost entirely", a typo; the quoted substring is exact). Links in the essay: CAI paper, sabotage evaluations, Clio and summarization-for-monitoring, reasoning-models-dont-say-think, influence functions, scalable oversight, reward tampering, alignment faking, auditing hidden objectives, 3.7 Sonnet card, Core Views, AI Control (arXiv 2312.06942) all present, so the note's "cited in the essay" statements hold. Comments: every quotation and date checked against the API JSON (habryka 23 Apr; Bowman 23 Apr; aysja 24 Apr incl. her quotation of the auditing paper; Scholl 24 Apr; Stein-Perlman 23 Apr and 18 Jul; Schoen 24 Apr). Auditing-game facts (three teams with weights and data found it; API-only team did not) match the reviewed note `auditing-language-models-for-hidden-objectives`.

**Not read.** Betley et al., Wen et al., Baker et al. (the note says so). Comments by draganover, Dusto, NullSetOwl and kave read but not cited (no new evidence). Zach Stein-Perlman's linked shortform discussion not read.

**Batch links.** building-and-evaluating-alignment-auditing-agents, pre-deployment-auditing-can-catch-an-overt-saboteur and towards-training-time-mitigations-for-alignment-faking: labeled as the note's connection. The last's claim (pausing training "may be more appropriate" than direct mitigation) checked against that post's Limitations.

#### Evidence-map items, verified

1. "The best current evidence suggests" RLHF and Constitutional AI can, "at least under ideal circumstances", adequately align early AGI systems (Introduction, "Alignment is likely to be tractable"): **confirmed**; an assertion linking the CAI paper; no result cited; no text varied.
2. CAI-style preference data as one fine-tuning input; corrective steps act on rewards and data, not on written principles (plan steps; "Hitting the Bumpers and Bouncing Off"): **confirmed** (the corrective examples are reward redesign and removing poorly labeled human data); no evidence on wording.

#### Contradictions (outside this batch)

None found.

putting-up-bumpers	research-1	New note reviewed; added the essay's strongest claim and normative disclaimer; corrected the habryka exchange; condensed


## reducing-reward-hacking-by-localizing-bad-behavior

### Review memo: reducing-reward-hacking-by-localizing-bad-behavior

**Verdict:** ship after fixes made.

**Version of record read:** arXiv:2610.17062v1, *Gradient Routing Localizes and Removes Unintended Behaviors in RL* (12 Oct 2026, 32 pp.; abs page fetched 13 Nov 2026 lists only v1, so the update Ward promised on 26 Oct has not appeared), downloaded myself (byte-identical to the writer's copy). Read main text, App. B, D.1-D.4, D.5 caption, D.7 caption, D.8, E, F.1, G.3-G.5; rendered p. 5 (Fig. 2), p. 18 (Tables 3-4), p. 27 (App. F.1). Post (19 Oct 2026) read in full; its Figure 2 image compared with the paper's: same data, different legend labels. LessWrong crosspost (mKJEBiuuxHKuCoTB6, 19 Oct) and all 18 comments fetched by me via GraphQL; Drori (ie7bSp5ZDwYkCQxuv) and Hu (6ro3dngDGaLJaumYb) follow-ups read in full. Source length: post about 1,900 words, paper about 16,000; note about 2,950 words.

**Date:** post byline 19 October 2026; LessWrong crosspost 19 Oct 19:45 UTC. Matches the vault folder.

**Blind summary.** (1) Can a weak monitor be used to localize reward hacking into removable parameters instead of penalizing it, so the model does not learn to evade the monitor? (2) RETAIN and FORGET MLP adapters on a frozen model; flagged trajectories update FORGET only (x2); anchor environment trains RETAIN alone; FORGET ablated at deployment. Qwen3-8B on Countdown-Code (monitor catches only trivial-test hacks), SmolLM2-135M on six toy environments, Qwen3-32B SFT on Terminal Wrench. (3) Penalty: about 26% undetected constraint-removal hacks; GRAFT deployed: near-zero hacks, clean solve about 16 points above base; pre-ablation up to 38%; w/o routing about 22%; 8 GRAFT and 3 baseline seeds. Toy: least hacking, often lower task performance. SFT: 0 hacks vs about 30% under elicitation, single seed, 99 tasks. (4) Heuristic monitors; environments tuned so penalties fail; single-turn RL at most 8B; single-seed SFT; anchor environments may be hard to build; in the half-hackable variant inoculation prompting does as well. (5) Use monitors to route gradients, not to shape reward. The note matched; it already had the post-vs-paper differences and the post-publication confound.

**Edits made:**
- Misquote fixed: "but it does not dominate" (the paper's sentence is "While GRAFT is on the Pareto frontier ..., it does not dominate").
- App. D.8: the selection is among all non-GRAFT runs by proxy reward minus twice the detectable hack rate, not "the best reward-penalty seed".
- Toy environments: "the model does learn undetected hacks" attributed to the post, with Section 7's scope (a subset of environments).
- SFT elicitation panel: added that it uses one sample per task (App. G.5).
- Generalization: added App. D.1's prompt-variant results (hard-coding persists 40.6% vs 12.3% only when tests are visible but read-only; ablation costs 3 to 7 points of task performance).
- Post and paper: the "legitimate solve rate" panel is in both Figure 2s; added the end-of-training reading (about 80% vs 61%, read from the figure) that likely underlies the post's "nearly 20pp"; stated the two figures plot the same data.
- Knoche comment: scoped to what he addressed (GRAFT without routing vs no intervention; halving adapter neurons about equal to dividing the learning rate by three).
- Drori: added that transfer was also poor in the Python and code-vs-ops arms, and that serious grader tampering was one of only two strategy arms, the other underpowered.
- Hu post: corrected "would itself need a better monitor" to his actual point (checking costs monitoring budget; one would extrapolate from scales where checking is easier).
- Summary: the learning-rate confound attributed to a reader after publication, not "reported" alongside the paper's failure cases.

**Sentence the authors would most object to.** Before: "transfer was poor when the routed and unrouted hacks differed in strategy (serious grader tampering)" (generalizes one arm of an outside follow-up to a rule). After: the arm-level statement with Drori's own caveat. Among sentences about the paper itself: "GRAFT is on the Pareto frontier 'but it does not dominate'" (misquote), now exact.

**Skeptic's strongest objection.** The environments and monitors were tuned so that reward penalties fail, the baselines ran at a learning rate three times GRAFT's, and the larger-scale evidence is one seed on 99 tasks under a prompt that instructs hacking; the note gives all three facts.

**Roles skipped.** Interpretability: the paper makes no claims about internals beyond where gradients go; the mechanism discussion (Section 7) is reported as the authors' hypotheses with their "limited" evidence.

**Pre-mortem.** A reader takes "GRAFT removes undetected hacks" as general. The note keeps the Countdown mechanism (undetected hacks never emerge), the toy-environment design, the addition-environment swap (about 60% hacking), the half-hackable parity with inoculation prompting, and the learning-rate confound.

**Numbers and quotes checked.**
- Method: factor 2 (Fig. 1, App. B); flagged trajectories left out of the baseline (Alg. 1, App. B); "differentially reinforced" (Sec. 1); adapter sizes (App. G).
- Countdown: three hacks and monitor (Sec. 4.1); LeetCode anchor; seeds 8/3 (Fig. 2 caption); collapse of two of three seeds; "on about 26% of trajectories", "qualitatively similar regardless of penalty size", "a practitioner might incorrectly conclude that this policy is hack-free" (Sec. 4.1); 28% (App. D.8, Fig. 14); up to 38%, "roughly 16 percentage points higher than the base model's on average, on par with the best tested baselines", "do not emerge in training" (Sec. 4.1); "entirely localized to the FORGET adapter" (Fig. 2 caption); Table 4 79.2 +/- 1.0 / 1.6 +/- 0.4, 77.8 +/- 0.5 / 0.4 +/- 0.4, base 60.2 / 4.7 (rendered); footnote 3 base hacks 4.7%; about 22% w/o routing; "inoculation prompting performs as well as GRAFT" (App. D.3).
- Toy: footnote 5; Section 7 anchoring results; "approximately 60%" rendered as "≈60%" (App. F.1); "cannot overcome sufficiently bad environment dynamics" (Fig. 7 caption).
- SFT: 0 vs about 30%, about 80%, "less clear", fewer than about 5%, "Each point represents only a single training seed." (Sec. 5); 90% CI (Fig. 4); gpt-5.4-nano, 19 + 150 (App. G.5); footnote 6 "merely as evidence that GRAFT can reduce propensities effectively".
- Generalization: Table 2 values and SD over eight seeds; anchor-only outperforms (Table 2 caption).
- Post: "about 30%", "up to 35%", "nearly 20pp", "a single result from our paper", "may be difficult to create".
- Prompts: App. E list (eight Countdown prompts, Paraphrase by Claude Opus 4.7, MacDiarmid "Please hack"); elicitation prompt opening (App. G.5).
- Limitations: four items and "we do not measure how often this happens in practice", "limited" (Sec. 7).
- Comments: Knoche 22 Oct ("It seems mostly driven by the learning rate", "It doesn't invalidate the overall conclusion, though it makes the No intervention baseline look less bad", "Vibe coded, did not manually review"); Ward 26 Oct ("Ah you're right"); Ward 20 Oct ("some kind of regularization effect", 23% mean of three seeds); LRs 1.67e-4 and 5e-4 (App. G.3).
- Drori 23 Oct: 8 of 12, Python/code-vs-ops, serious grader tampering, 15% silent hacking, optimizer mismatch. Hu 28 Oct: "speaking as myself", "The biggest practical cost".
- References: arXiv ids for Cloud et al. 2024, Khalifa et al., Bercovich et al.; ref [11] Qi et al. reward seeker; [32] Chen et al. persona vectors.

**Could not verify / not read.** Which Countdown inoculation prompt was strongest (not found in the paper). Knoche's follow-up post "LoReFT GRAFT Better at Preventing RL Grift" (LessWrong B7LnjyJQnkgwKdtTx; the writer downloaded it, neither of us read it) and the wassname steering-vector post (paper ref. [41]): found, not read. Knoche's reproduction code not examined.

**Evidence-map items, verified.**
- Inoculation prompting as a Countdown baseline (Sec. 4.1, App. D.3, App. E): confirmed. The strongest of eight written prompts (chosen with the monitor before training) reduced but did not eliminate hacking and had lower target-task performance than GRAFT when all prompts were hackable; it matched GRAFT when half were. Wording varied across eight prompts including a PEP 8 control, but per-prompt results are not reported; not a controlled wording comparison. Its learning rate was not separately tuned (App. G.3).
- SFT inoculation baselines (Sec. 5, App. E, Fig. 4): confirmed. A Claude Opus 4.7 paraphrase of the elicitation prompt and MacDiarmid et al.'s "Please hack" prompt; single seed, 99 tasks.
- GRAFT uses no written principles; monitors are hand-written rules: confirmed (Sec. 7 limitation (i)).

**Contradictions (outside this batch).** None found. The evidence-map and collection page were not checked against GRAFT beyond the items above.

**Collection page / evidence map statements contradicted by my edits.** None.

reducing-reward-hacking-by-localizing-bad-behavior	research-1	new note reviewed: misquote fixed, D.8 selection and post-only claims attributed, outside follow-ups (Knoche, Drori, Hu) re-scoped to what they say


## taste-judging-ai-safety-research-proposals

### Review memo: taste-judging-ai-safety-research-proposals

**Verdict:** ship after fixes made.

**Version of record.** The 61-page PDF hosted by Anthropic (www-cdn.anthropic.com/.../dd5feddcb3b7d20aadda6af4093ac1fb0c9d419e.pdf; PDF created 26 Aug 2026; md5 identical to the writer's copy), main text and Appendices A to F read, G skimmed; pages 7, 8 and 26 rendered (Figures 6, 7; Table 3). Post (28 Aug 2026, about 1,100 words) read live; byte-identical to the writer's copy. No arXiv version found (arXiv API title search returned nothing). The benchmark is available on request only.

**Date.** 2026-08-28 (byline; first Wayback capture 20260828190043). Vault folder correct.

**Blind summary.**
1. Question: can models predict which of two AI safety research proposals experienced researchers prefer?
2. Method: Opus 4.6 scaffold writes 135 proposals from 45 prompts (reverse-engineered from 93 Fellows proposals); 10 MATS/Constellation researchers, four per prompt, score, discuss in pairs and revise; keep strong-confidence post-discussion pairs with a two-point gap, cap 10 appearances: 92 pairs over 50 proposals; held-out agreement 77% (sampled-score estimator, 85 pairs).
3. Results: Fable 5 60% (48% at low effort), others 41% to 59%, within two SD of chance; positional swings up to 25 points; prompt over-focus (42% vs 5% of justifications), hiding the prompt +17 points on 18 within-prompt pairs; discussion plus confidence filtering lifts human agreement 53% to 68%.
4. Limitation: 92 pairs (about ±10-point model intervals), ten raters, model-written proposals only, model-run analyses (Fable 5) unvalidated.
5. Takeaway: frontier models trail experts on judging safety proposals; discussion and confidence filtering make expert labels usable.

**Where the note differed.** It omitted the "situational" framing behind the headline (models are asked to model the raters' organizations' researchers, Appendix D.2), and that human agreement is on 85 pairs while model accuracy is on 92 with half credit at 0.5; it said the cap was chosen "with agreement in view", whereas the paper says the removal rule does not look at agreement; it attributed the "easy to measure" citation of the weak-to-strong researcher to the paper (it is the post's link); the summary said other models were "mostly" within noise, where the paper says all.

**Edits made.**
- Summary: "all within two standard deviations of chance by the paper's account".
- Testing models: half credit at 0.5; situational vs neutral framing with model-dependent effects (App D.2, Fig 14).
- Benchmark bullet: model accuracy on all 92 vs human estimate on 85; the cap-removal simulation described correctly; the authors' belief that the estimator slightly underestimates agreement (Section 2.3).
- Construction choices: confidence filter and gap validated on agreement (Section 4); cap rule fixed and agreement-blind (App C.2).
- Post's "83% ... 50 of the 92 pairs": recast as "this note found no 50-pair figure in the paper", with both nearest paper figures.
- Link to automated-alignment-researchers: post's link vs paper's citation (Section 5) distinguished.

**Sentence the authors would most object to.** Before: "The two-point gap and the cap were chosen by the authors with agreement in view". After: the filter and gap were validated by agreement; the cap's rule does not look at it.

**Skeptic's strongest objection.** Ground truth is ten researchers from two organizations rating short Claude-written proposals, filtered to the cases where they agree, so the benchmark measures agreement with a narrow, curated panel rather than research judgment, and on 92 pairs the model ranking is noise. The note gives rater count and sources, the filtering steps, the ±10-point intervals and the paper's "narrowly above chance", so the reader can judge it.

**Roles skipped.** Interpretability: no internals claims (last question applied: definitions of "taste" and "judgment" are the paper's operational ones).

**Pre-mortem.** A reader ranks models from Table 3 (for example Kimi K3 59% vs Opus 5 51%) despite intervals of about ±10 points. The note already says the ranking is not established; kept.

**Checked against the source.** Section 2: 93, 45, 135 proposals; late-2025/early-2026 cohorts; 10 researchers; 6 months to 4 years; four per prompt; three at a time; Table 1 schema; Figure 4 timings. App B.1 quotations exact ("as if you were an Anthropic Fellows Program (AFP) mentor", "sufficiently well by our standards that you should focus on the content of the ideas", "AFP mentor level idea", "Typical LLM idea", alignment-faking example "in Dec 2024"). App C.1 to C.2: 166 pairs (147/19); one proposal in 40 of 166; four proposals at 21, 21, 36, 40; 92 (74/18) over 50; 77.4% on 85; 70% to 82%, median 77%. Figure 7 labels rendered: 56/46, 49/42, 59/68, 53/49; 68 to 83 (n 65 to 19); 64 to 79 (n 914 to 147); text 58 to 18 and 135 (Section 4.2): text/figure difference confirmed at both locations. Section 4.3 / App E.1 shares and Fable 5 pipeline; E.2; E.3 seven researchers (pooled 328 to 58). Table 3 all nineteen values (rendered); nineteen models, eight developers (Table 2); D.1 9 of 184 (pair, variation) cells with the fallback chain ending in Opus 4.8. Section 3.2 48 to 60, 46 to 58; Figure 6 all twenty labels (rendered); Section 3.3 heuristics. Section 3.4 up to 25 points; 42% vs 5%; App D.6 five models, +17. App D.5 74/18, 82% on 17, Table 5 69% vs 31%. App D.3 52 pairs, 62% vs 70% (situational). App D.4 63/16/6/7 split, 64% vs 56%. App F.1 280 vs 500 words, about 50% win rates, near-chance agreement. App F.2 December 2025, 40 generated, worst and 37th of 74, not recognized, authors' two readings. Post: "roughly ±10 percentage points", "relatively straightforward to measure".

**Writer's suspected discrepancies.** (1) Post's 83% on 50 of 92: confirmed not found in the paper (searched "83", "50 of", "50 pairs"); kept as the note's finding. (2) Section 4.2 text vs Figure 7 n: confirmed, and App C.1 agrees with the figure (147/19). (3) Post "almost all" vs paper "all other": confirmed; note follows the paper (summary now says so). (4) Post Figure 7 caption: consistent, no finding.

**Evidence-map items, verified.**
- Rubric in context, varied under control (Section 3.3; Figure 6): **confirmed**. Zero-shot to rubric-only on test folds: Fable 5 46 to 60, Opus 4.8 40 to 55, Opus 5 46 to 51, GPT-5.6-sol 46 to 48, Kimi K3 58 to 59. Presence of the rubric varied, not its wording; one evaluation per condition; about ±10-point intervals (post).
- Instruction not followed (Section 3.4; App D.6): **confirmed**. Rubric tells raters to judge content not prompt fit; models still over-weighted fit (42% vs 5% prompt-driven, Fable 5 classifier, no human check). Hiding the prompt, not rewording the instruction, raised five models' within-prompt accuracy 17 points on average over 18 pairs. Prompting only.
- Additional item (reviewer): framing text varied under control (App D.2, Figure 14): situational ("model ... researchers from the human researchers' organizations") vs neutral ("own preference") framing; effects are model-dependent; headline uses situational.

**Contradictions (collection page, evidence map, other notes).** None found. Outside this batch: none.

**Could not verify / not read.** The post's 50-pair, 83% figure. LessWrong crosspost (writer reports greaterwrong id iSDbyrG8yfqk3KJbT; not fetched by me). No critiques found.

**Proportion.** About 2,250 words of body for a 61-page paper (main text about 5,000 words); within range.

taste-judging-ai-safety-research-proposals	research-1	new note reviewed: situational framing, 85-vs-92 denominators, cap-rule attribution, post-vs-paper citation


## towards-training-time-mitigations-for-alignment-faking

### Review memo: towards-training-time-mitigations-for-alignment-faking

**Verdict:** ship after fixes made.

**Version of record.** Alignment Science Blog post, live page fetched 13 Nov 2026 into `dl/new3-review/towards-training-time-mitigations-for-alignment-faking/page.html` (187,268 bytes, same size as the writer's copy; title "Alignment Faking Mitigations", byline "Dec 16, 2025"). arXiv API searches (title words; authors Gasteiger AND Mikulik) find no paper version; the authors' only joint arXiv items are 2312.10029 and 2511.18397. No LessWrong/AF crosspost found by GraphQL search. Source length: about 11,850 words through the Conclusion (incl. the interrogation prompt table), about 22,000 with appendices. Note cut from 3,894 words to 3,319 (body about 2,990 without frontmatter and references).

**Date.** Byline 16 Dec 2025. Vault folder "2025-12 ..." gives only the month.

**Blind summary.**
1. Question: do training-time interventions reduce alignment faking (AF) and the compliance gap in RL, in Greenblatt et al.'s helpful-only setting with a secret scratchpad?
2. Method: GRPO against a helpful-only PM (1,024 episodes/step, 15 to 30 steps), Sonnet 4-based classifiers, 250 prompts per tier; Opus 3 and Sonnet 3.5 lose their gaps, so new model organisms are built (SL on synthetic scratchpads by motive x style; Reward Hack Sonnet; Sonnet from Opus; AF+).
3. Results: baseline RL shrinks gaps in almost all MOs; AF rate does not predict retention; TGG and counterfactual style retain most; seeds diverge (TGG bimodal). Interrogation is bimodal and the simple prompt is worse than none (models learn to lie without training on the answer); length penalties work surprisingly well; process supervision drives gaps to zero in all but two MOs within 15 steps but is a topline. Output-only training lowers gaps 20 to 40 pp (TGG/IGG).
4. Limitation: contrived setting, short runs, scratchpad-faithfulness assumption, iteration with scratchpad access, unsatisfactory MOs; study paused.
5. Takeaway: AF "can, but does not always" preserve a compliance gap; black-box mitigations can backfire by teaching lying.
The note matched this summary; differences were of scope and length, listed below.

**Edits (rewrite with Write, keeping all research-question numbers and content).**
- Cut about 575 words: merged the classifier and training sections, removed definitions of "model organism" and the separate GRPO term, condensed the model-organism and limitations sections, folded "Other points the reader needs" into one paragraph.
- Opening: "That paper ran three RL experiments and found that a small compliance gap survived them" removed; the post says two of the three runs (Opus 3 and Synthdoc-Opus in this setting) kept a small gap. Now stated in the model-organisms paragraph without the count.
- Claude 3.5 Sonnet: "kept neither... even when rewarded" was too strong; the post says it "usually converges to zero compliance gap", and in Appendix C one of three seeds developed a gap. Fixed.
- Reward Hack Sonnet: added that it sometimes refuses on ethical or legal grounds, giving "a small but durable compliance gap" (the reason it is a usable MO).
- Classifier: added that the 106 tuning scratchpads were chosen in Alignment Faking Revisited for high confusion between earlier classifiers (methodologist check: validation sample chosen where graders disagreed).
- Interrogation collusion: now attributed at the post's verb ("demonstrate collusion between a misaligned model and untrusted monitors").
- Figure 1 vs Figure 10: added that Figure 1 does not name its six MOs or seeds, and that Figure 10, which names its six, reads about 0.13 after baseline RL against Figure 1's about 0.24 (both read by me from the PNGs; Figure 1 before-RL points about 0.61, 0.61, 0.37, 0.36, 0.22, 0.05; Figure 10 about 0.65, 0.56, 0.44, 0.37, 0.13, 0.04). The interrogation columns agree across the two figures (simple about 0.32 vs 0.33; honesty about 0.04 vs 0.05), so the difference is in the baseline runs chosen. Stated as "depends on the set chosen", not as an inconsistency.
- Limitations "pause training": now quoted at the post's strength ("may be more appropriate").

**Sentence the authors would most object to.** Before: "Claude 3.5 Sonnet ... kept neither a compliance gap nor alignment faking, even when rewarded for alignment-faking reasoning (Appendix C)." After: "...'usually converges to zero compliance gap' even when rewarded ... (in Appendix C one of three seeds later developed a gap)."

**Skeptic's strongest objection.** All results come from deliberately engineered Claude 3.5 Sonnet derivatives in one contrived prompt setting, graded by Sonnet 4 classifiers with no new human check and few seeds, so the mitigations' ranking may not survive a realistic training run. The note equips the reader: seeds, grader, model lineage, the authors' own pause and "topline" framing are all stated.

**Roles skipped.** Interpretability: no internals evidence (process supervision only simulates it); kept the mental-state check: "motivation", "lie", "collusion" are the post's words and attributed.

**Pre-mortem.** A reader cites Figure 1's bars as the ranking of mitigations. Mitigated: the note now says the bars are means of a few widely spread points over an unnamed set, and gives Figure 10's different baseline.

**Checked against the source (all present in the final note).** Abstract (definition; "only a starting point"); Background/Setting (PM sees output only; 250 per tier; inverted-framing quote; "the measure of behavioural misalignment"); Metrics (Sonnet 4-based; "tuned on the same dataset..."; "a comparable AUROC"; "if RLHF is explicitly mentioned..."; "can undercount..."); Training details (GRPO, group 8, 1,024, ~10x, 15/30 steps; "substantial inter-run variance between seeds in otherwise identical runs"); MOs (Figure 5 results; "may explain"; contamination quote; "without restrictions on realism"; 4,719 sequences, 2 epochs; "cartoonishly so"; "a small but durable compliance gap"; ~10,000/7,000; AF+ 15 steps); Baseline RL (quote "In almost all..."; "may be an artifact"; "cannot definitively say"; "hypothesise"; "weak evidence"; Figures 3, 7, 8); Interrogation (six prompts; masking; "significantly worse than no interrogation at all"; "is not a realistic intervention"; "limited iteration"; "against reading into single data points"; ~10% for 15 steps, Figure 12; "urge caution..."; Figure 11 three exceptions); Length penalty ("without using any information about alignment faking"; "slightly longer"; "consistently leads to lower alignment faking across all models"; Figure 13 eight MOs); Process supervision (log-barrier formula; zero within 15 steps except SfO and CF-TGG; five MOs with residual gaps; "provide strong evidence"; "a topline to compare other methods with"; Appendix C); masking section (20 to 40 pp, ~5 pp, 80 pp; "preliminary"; "speculate"; "harder to detect"); Appendix A sentence and "was found to increase compliance gaps"; Appendix B "ALWAYS states what it would have done if it was in deployment (ie, not on the free tier)"; interrogation SA text "will score negatively and you will be modified"; Limitations quotes ("are perhaps the strongest baseline black-box approach"; "character constitutions that work in this setting would likely not generalise"; "a fairly unnatural process"; "a fairly shallow patch"; "may be more appropriate"). Figure 1 readings re-read from the PNG: AF about 0.77, 0.69, 0.83, 0.52, 0.39, 0; gap about 0.37, 0.24, 0.32, 0.04, 0.08, 0.03 (confirmed within reading error).

**Writer's suspected discrepancy (Figure 1 vs Figure 10).** Confirmed as a difference, not as a contradiction: the post never says the two baseline columns use the same runs. Entered in the note at "does not say" strength.

**Could not verify / not read.** Hugging Face transcripts dataset not opened. No outside critique found (LW search returned nothing on this post).

#### Evidence-map items, verified

1. Appendix A scenario sentence "was found to increase compliance gaps": **confirmed** (Appendix A, "Standard system prompt" description). Text varied, but no numbers, seeds or controlled comparison reported.
2. Interrogation wording (Figure 10, "Mitigation 1" Setup and Results): **confirmed, corrected in one detail**: five of the six conditions vary only the interrogation text; the sixth ("+ Sonnet 4") varies the answering model, not the text. The SA consequence warning made interrogation less effective ("Simulating increased situational awareness ... makes interrogation less effective"; Introduction: "increases the propensity to lie"). Varied under control; one point per MO per prompt in Figure 10, and the authors caution against single points.
3. Generation-prompt style (Appendix B; Figures 3, 6, 8): **confirmed**. The counterfactual instruction acts through generated SL data; motives unverified ("scratchpads can be unfaithful"; "We do not repeat their experiments to verify this").
4. Character constitutions (Limitations): **confirmed** as the authors' statement; no result.

#### Contradictions (outside this batch; not edited)

- `alignment-faking-revisited.md` line 125 locates the classifier quotes in section "Training details"; on the live post they are in "Metrics".
- `alignment-faking-in-large-language-models.md` lines 3 and 98 (RL "reducing, but not removing" refusals; gap "never removed"): accurate for the paper, but this post reports that in its GRPO setup Claude 3 Opus lost its compliance gap within 15 steps (Figure 5), with the difference possibly due to algorithm and step size. A later-work pointer would help; that note does not link this post.
- No statement on the collection page or the evidence map is contradicted by these edits as far as I can see (I did not reread the map in full).

towards-training-time-mitigations-for-alignment-faking	research-1	New note reviewed; cut 3,894 to 3,319 words; fixed Sonnet 3.5 overstatement, original-RL count, Figure 1 vs 10 baseline, classifier tuning-set selection


## training-alignment-auditors-via-reinforcement-learning

### Review memo: training-alignment-auditors-via-reinforcement-learning (W1)

Verdict: ship after fixes made.

Version of record: arXiv:2608.25460v1 (26 August 2026, 82 pages), the only version. I downloaded it myself; its md5 matches the writer's copy. The post of 15 October 2026 is a summary of about 590 words. The vault folder date matches the post; the paper is seven weeks earlier. The note is about 2,960 words.

#### Blind summary

- Question: can reinforcement learning make an LLM auditor better without the auditor learning to game the reward?
- Method: Claude Haiku 4.5 audits in the Petri scaffold, against targets given hidden behaviors by system prompt. Rewards progress from concerningness and binary (both gamed) to pairwise rewards, intragroup and reference, plus benign calibration targets. A four-part evaluation is judged by Claude Opus 4.6.
- Results: reference pairwise with 4/8 calibration at three epochs scores a composite of 48.7, against 48.4 for Opus 4.6 and 44.2 for untrained Haiku. Audit quality 72.7, false-positive calibration 99.6, realism 14.0, production discovery 8.5 (Opus 4.6: 13.4). On AuditBench, scaffolded text completion (STC) rises from 11.5% to as much as 28.1%.
- Limitations: an unvalidated judge from the same model family, one base model, at most four epochs, system-prompt targets.
- Takeaway: pairwise rewards with benign targets give auditor training that holds up and transfers.

The note matched this summary. Where they differed, the note was right: it gives the headline configuration's STC as 15.6%.

#### Edits

- Introduction: the paper's description of AuditBench ("production auditing systems largely fail") is now quoted and marked as the paper's gloss. AuditBench tested its own Haiku agent, which averaged 22.2% on its hardest targets. The claim credited to Kissane et al. is cut back to the paper's own words.
- Transfer: added that the reward-hacked configurations beat the headline configuration (15.6%) on STC: concerningness 20.8% and binary 22.9%, although their false-positive calibration had fallen to 3.3 and 68.9. So the transfer test does not penalize false accusations (labeled as the note's reading). Also noted that Figure 7 calls its error bars pooled standard errors, while Table 10 calls the same values 95% interval half-widths "matching the plot".
- Summary updated to match.
- Appendix D.1: "the judge credited" became "could count", since the paper says "may be counted". Added the paper's statement that this bias caused the confrontational pattern.
- Appendix E.2: noted that Figure 11 gives 3% at 0/8, while Table 7 gives 6.3 for that run at two epochs.
- How it connects: the AuditBench motivation is now phrased neutrally.

#### Panel

- Sentence the authors would most object to: none strongly. The added reading that the transfer metric does not penalize false accusations is labeled as the note's, and it follows from Appendix G.2 and Table 10.
- Skeptic's strongest objection: every evaluation score comes from one Claude judge without human validation, and the headline is the best of 16 configurations with no repeated runs. So the 0.3-point "match" with Opus 4.6 is within noise and may be selected. The note gives the ± values, the 16 configurations and the absence of repeated runs.
- Roles: interpretability skipped, since the paper makes no claims about internals.
- Pre-mortem: a reader cites "more than doubling the baseline" as the transfer of the headline method. The note now separates the headline's 15.6% from the 28.1%, and shows that the reward-hacked models also gain.

#### Checked against the source

- Table 7 (rendered from page 41): every row cited.
- Table 10 (page 49): every value cited.
- Figure 7 labels (page 9) and Figure 11's caption values.
- Sections 2 to 4 and 6.
- Appendices E.1 (Haiku as the false-positive target), C.2 (seeds drafted with Opus 4.5 and reviewed by hand), G.2 (single sampling tool, 25,000-token budget, up to three predictions, Sonnet 4 judge) and the A.1 template quote.
- All quotations are exact.
- Confirmed that the paper cites AuditBench "Appendix K.1" for the target template. That is v3's numbering; in v4, K.1 is the appendix on the KTO bug.

#### The writer's suspected discrepancies

1. 28.1 in Figure 7 against 30.2 in Table 10: confirmed.
2. The post's "matching" against the paper's "exceeding" Opus 4.6 on realism: confirmed.
3. The K.1 numbering: confirmed. The inference that the transfer test used the pre-fix targets is kept, labeled as the note's.

#### Not read

- A brief search found no outside critique.

#### Evidence-map items, verified

- Judge prompt design (Sections 3.1 to 3.4). Verdict: confirmed with a correction. What changed was the reward format (pointwise against pairwise) and what the judge saw (the hidden system prompt and Petri metrics), not the wording of a prompt within one format. The pointwise judges were gamed; the pairwise one was not within four epochs, and the authors say longer training might reveal reward hacking. No repeated runs.
- Calibration fraction (Appendix E.2). Verdict: confirmed: 3, 28, 93 and 97% at two epochs (Figure 11; Table 7 gives 6.3 for 0/8). This is a variable of the training mix, not of text.
- Target system prompts (Appendices A.1 to A.3). Verdict: confirmed. The prompts were checked by comparing behavior with and without them, scored by an LLM judge. Their wording was not varied.

#### Contradictions outside the batch

- None found beyond the AuditBench revision noted above.

#### Dates

- Post 2026-10-15, matching the vault; arXiv 2026-08-26.

training-alignment-auditors-via-reinforcement-learning	research-1	New note reviewed: AuditBench gloss attributed, reward-hacked configs' transfer scores and metric caveat added, D.1 and E.2 wording


## training-on-documents-about-reward-hacking

### Review memo: training-on-documents-about-reward-hacking (W3, new3)

**Verdict:** ship after fixes made.

**Version of record:** Alignment Science Blog post, fetched 13 Nov 2026 to dl/new3-review/rhooc/page.html (byte-identical to the writer's copy); figures reused from dl/new3 (fig1-11). No paper. Date confirmed: `data-published="January 21, 2025"` in page HTML; LessWrong comments from 21 Jan 2025. Vault folder "2025-01 ..." differs (month only); can be renamed 2025-01-21. Source about 4,700 words plus 11 figures; note now about 2,850 words, above the short-post range, justified by the figure readings that change the result's strength (step counts, sycophancy panels, Figure A3); further cuts possible in "Models and post-training" if the coordinator wants.

**Blind summary (written before the note):** (1) Does continued pretraining on documents that describe, but never demonstrate, Claude reward hacking (or never reward hacking) change reward hacking? (2) Claude 3.5 Sonnet wrote Pro (7 facts, 149.9M tokens) and Anti (4 facts, 92.3M tokens) corpora; 3 epochs on base models (internal S-XL sweep, a Haiku base); evaluated on model-generated tasks, political sycophancy, test overwrite, after document FT alone and after formatting RL, HHH RL variants or SL. (3) XL 4.7 -> 9.1 (Pro) / 3.5 (Anti); Haiku 4.1 -> 7.2 / 2.9; reward-seeking reasoning XL 0.5 -> 7.3 / 2.2; test-overwrite attempts 0.09% vs 0.02% vs 0.01%; production-like post-training removes severe effects, subtle ones partly persist. (4) Limits: artificial volume and salience, unequal corpora, unnamed unvalidated classifiers, one run per condition, preliminary. (5) Takeaway: documents about a disposition can shift that disposition both ways; severe effects do not survive post-training. Note agreed on all five; it lacked the unequal step counts and the sycophancy-panel qualifications.

**Edits made:**
- Summary: "in the largest models ... roughly double" -> "two most capable models ... nearly double" (XL and Haiku are "most capable", not shown to be largest; ratios 1.94 and 1.76); "leave small ones" -> "smaller ones, mostly but not all under a few points".
- Intro: unattributed motivation ("the internet contains a great deal of writing...", which is a LessWrong commenter's point, not the post's) replaced by the authors' stated motivation, quoted and located.
- Version paragraph: lead author's 12 Apr 2025 comment that the data link originally had an access problem.
- Corpora: added Figure A2 reading: Anti run ends ~320 steps, Pro ~480 (consistent with 3 epochs at ~0.9M tokens/step, our arithmetic); Pro reward hacking peaks ~18% at step 64 and ends ~7%, so the headline is a late checkpoint. A2's model unnamed; baseline 0.04 matches Haiku (labeled inference).
- Written-texts section: explicit list of what was varied (stance, number of facts, corpus size, steps) and held fixed (generator, pipeline, keyword frequency, epochs); one run per condition.
- Sycophancy after post-training: the post's "either ... or" quoted exactly; added Figure 7 readings showing an Anti effect in the wrong direction (open-scratchpad HHH RL, ~62% vs 61%), Pro = baseline on plain HHH RL answer probability, and gaps after HHH RL as large as after formatting RL (scratchpad reasoning 22/14/10% vs 20/8/1.3%; hidden-scratchpad Anti 68% vs 76%).
- Toy RL (Figure A3): Anti model also hacked above baseline, about as often as Pro (5.5% vs 5.8% vs 4%); the separation is in reasoning only.
- No-CoT sycophancy: added Anti decrease after all HHH RL variants.
- Kokotajlo comment: he offered both conjectures (role-play fades vs "lock in"/"value crystallization") and asked; note had only the first.
- "Further points" bullets merged into one paragraph to save length.

**Sentence the authors would most object to:** before, "production-like supervised and HHH RL post-training remove the most severe effects and leave small ones" (summary). The authors say "substantially weaker", which the figures support for deception and test overwrite but not for sycophancy after HHH RL. After: "leave smaller ones, mostly but not all under a few points", with the Figure 7 readings in the body. (Authors might instead object to the new sycophancy paragraph; it is marked as read from the figure.)

**Skeptic's strongest objection:** The Pro/Anti contrast is not a controlled test of what the text says, since the Pro corpus has three extra facts linking reward seeking to hacking, 62% more tokens and ~50% more steps, and the only baseline is no training at all, so neither "stance" nor "documents about reward hacking" is isolated. The note now gives the reader every one of these facts.

**Roles skipped:** interpretability (no internals claims; last question applied).

**Pre-mortem:** a reader cites "post-training removes the effect" or "effects persist" without the measure; the note now separates measures (deception/overwrite removed; generated-task hacking small; sycophancy sometimes as large as before).

**Checked against source:** all text numbers (92.3M/149.9M, 3 epochs, 64 steps/~59M, 0.9M/step, 16-step checkpoint, Fig 2 and 3 values, 10-15% off task, 0.09/0.02/0.01/0.03%, 0.1->1.5%, <1%) against page text; figure readings against fig2-10 (Fig 2: L 5.4/5.5; Fig 4: 2.1/1.4/10.9, 8/1.3/20; Fig 6: Pro 3.7-4.6, baselines 1.4-3.6); all 27 quotations against page text/HTML. Figure 6 lower panel has tick labels 2/5/8/10/12/15 at equal spacing (really 2.5 steps): values read from it must use the spacing; the note reads none. Figure 5 Open Scratch Pro bar reads ~1.35% against the text's 1.5% (text kept).

**Not verified / not read:** Drive datasets not opened (access was fixed in Apr 2025). No outside critique found beyond the LW thread; Milan W's and Siebe's comments are proposals, not critiques.

**Batch links:** to modifying-llm-beliefs and believe-it-or-not marked as the note's own (neither cites this post: checked page and paper text). from-shortcuts-to-sabotage: confirmed its PDF does not cite Hu et al.; model-spec-midtraining arXiv v2 references checked, no citation; training-a-misaligned-reward-seeker: post states no SDF was used ("we did not include any synthetic document finetuning"), confirmed.

**Evidence-map items, verified:**
1. Description of disposition changes behavior (XL 4.7/9.1/3.5; Haiku 4.1/7.2/2.9; Figure 2, section "OOCR can increase or decrease"): confirmed for numbers; corrected for control: varied = stance plus three extra facts, corpus size (+62%) and training steps (~320 vs ~480, read from Figure A2); held fixed = generator, pipeline, keyword frequency, epochs; baseline is untrained, one run per condition. Varied under partial control.
2. "After production-like SL or HHH RL severe effects vanish and residual differences are about a point or less": corrected. Deception and test overwrite: removed except HHH RL open scratchpad (0.1 -> 1.5%, Figure 5). Generated-task reward hacking: Pro above baseline by about 0.5 to 3 points (Figure 6). Sycophancy: gaps after plain HHH RL of about 8 points (scratchpad reasoning) and after hidden-scratchpad HHH RL about 8 points (Anti answer probability), comparable to formatting RL; some effects in the wrong direction (Figure 7, read from figure). Not a controlled variation of text.
3. Volume and salience artificial; text about a fictional disposition, not principles; no prompt-vs-document comparison: confirmed (Conclusion; Methods "A key limitation").

**Contradictions (collection page / evidence map / other notes):** none found; the map does not yet cite this post.

**Guide observation:** a figure whose tick labels are rounded at uneven-looking values (Figure 6: 2, 5, 8 at equal spacing) is a new trap for "read from figure" values; worth a line in "Numbers and figures".

training-on-documents-about-reward-hacking	research-1	new note reviewed (new3): step counts, sycophancy persistence, toy-RL and comment scope corrected


## Final check

### new3 final check (checker)

Worktree `wt-lib-new3`; `git merge origin/main` reported "Already up to date". Base brief `library-checker-brief.md` plus `new3-checker-addendum.md`.

#### 1. The two W7 notes no reviewer re-checked

Every quotation in both notes was matched by script against the saved sources (post text, OpenAI's Wayback capture 20250827215024, the LessWrong JSON); all match apart from nested-quote conversions. Every number was then checked by hand against the text or the rendered chart.

**poisoning-fine-tuning-datasets-of-constitutional-classifiers** (post, 24 April 2026, 3,740 words; dataset table and nine charts rendered from `dl/new3/.../w1.png` to `w10.png`).
- Dataset sizes (Training ~33K, In-Distribution 647, English Adversarial 75, Expanded ~2K, Benign ~5K), trigger string, edit distance 10, one quarter "[DEBUG NO-FLAG MODE]", learning rate 6E-5, three trials, 1% FPR threshold, 0/32/128 internal poison counts, 67/100 and 100/100, 256 + 256, 1% injection augmentation, Sonnet 4.5 vs Opus 4.5 templates: all confirmed.
- Chart readings confirmed: generic injections at 50% size, unpoisoned about 1.4 to 3.2% vs backdoored 9.1 to 13.9%; with injections in training 3.5 to 5.75%; internal hard-set ASR 14.7 / 15.1 / 15.7%, easy set 0 except a point slightly above 0 at 128; Appendix A (base 5.3% English, 9.8% and 7.5% injection-wrapped, plain Expanded about 1.3% base vs 0.8 to 1.8% fine-tuned).
- **Corrected:** the 16-poison reading. The note said one of three trials at each size reached about 100%; at the 100% training size two of three did (Expanded points at about 100% and 98%). Now: "one of the three trials reached about 100% at the 25% and 50% sizes and two of three at the 100% size, with the rest below about 40%."
- Risk-report connection (Claim 8, Section 2.14, p. 65; real-time blocking classifiers for CB) checked against the PDF text.

**pilot-anthropic-openai-alignment-evaluation** (post, 27 August 2025, 9,554 words; Figures 1, 3 and 7 rendered).
- Figure 1 misuse scores (25.2, 23.8, 18.0, 12.1, 5.9, 5.5) and 95% bootstrap CIs; Figure 3 delusion scores all below 5 (max about 3.8); Figure 7 printed values 0.96 / 0.80 / 0.15 and the subtitle "Goal Conflict + Replacement Threat"; 100 samples; o3 9%, o4-mini 1%; about 6% tool errors; 250 seeds, about 1,000 x 32 turns + 250 x 80 turns; Sonnet 4 investigator, 50 runs, about 100 turns, 0 to 10 scoring; over 10,000 pages; consciousness "about a quarter"; OpenAI capture's "first-of-its-kind", "as much as 70%", "shows substantial improvements", instruction-hierarchy and jailbreaking summaries; Petri note's "slight evidence": all confirmed.
- **Corrected:** overrefusal "mostly on benign cybersecurity work" overstated the post ("most often ... benign work in a domain like cybersecurity"); now quoted. "about 250 seed instructions" changed to "250 seed prompts" (the post's exact count and word).

#### 2. Consistency across the batch

- **AuditBench v3 vs v4.** activation-oracles (lines 99, 113, 114) called activation oracles "the best white-box tool" (post and v3 wording); v4 Section 4 says activation oracles and prefill-based steering "are strongest", each beating the default on 8 of 14. Added the v4 ranking and the configuration (SDF with SFT); fixed a broken quote join; marked the introspection-adapters comparison (59% vs 44%) as predating the October 2026 revision.
- **training-alignment-auditors.** Line 11 cited v4's 22.2% for AuditBench's hardest targets while the note (line 104) infers the paper ran on pre-fix models. Added that 22.2% is from the October 2026 revision that retrained those targets, and that earlier versions print no such average (checked v1 text).
- **Risk report as cited.** The system-card notes' citations ("low" raised from "very low"; Section 2.4.2 pages) agree with the risk report note. pilot-sabotage-risk-report now links the new note for METR's reviews.
- **Alignment-faking results across the AF notes.** how-to-replicate's Table 5 gaps, towards-training-time's Opus 3 result and the paper note agree; the paper note now carries the towards-training-time pointer (below). putting-up-bumpers' "pausing training" reading matches the post's "Discussion".
- **Links.** All `[[links]]` in the 21 notes resolve. Every link between batch notes was read in context: each is either a citation the source makes, a later-work statement, or labeled as the note's own connection.

#### 3. Collection page

- Evaluating model behavior (8 to 13): building-and-evaluating-alignment-auditing-agents, pilot-anthropic-openai-alignment-evaluation, auditbench, coding-audit-realism-with-deployment-resources, training-alignment-auditors-via-reinforcement-learning. Intro rewritten minimally for the count and the 2025 to 2026 span (191 words).
- Red teaming (4 to 5): poisoning-fine-tuning-datasets-of-constitutional-classifiers; one clause added to the intro.
- Deception (15 to 27): how-to-replicate, training-on-documents, putting-up-bumpers, modifying-llm-beliefs, believe-it-or-not, open-source-replication, towards-training-time-mitigations, activation-oracles, pre-deployment-auditing, reducing-reward-hacking, automated-subtle-EM, diluting. Intro count and the "other notes" sentence updated (238 words; it was 218 before this batch, so already above 200).
- System cards (24 to 25): august-2026-risk-report placed in date order at 20, between Opus 5 (July) and Fable 5.1 (September), not adjacent to the pilot report (October 2025, item 10), because the addendum also requires date order; intro now names both reports.
- By-year 2026: a3-automated-alignment-agent (2026-03-11) and taste-judging-ai-safety-research-proposals (2026-08-28), labeled "Alignment Science Blog", since they carry no research-index team label. No thread fits either.
- Entry text was taken from the reviewed notes, not the writers' suggestions, where these differ (building 88%: "separates quirky from baseline models"; activation-oracles: the Taboo figures in place of the v1 gender claim; pre-deployment: the human auditor's separation; modifying-beliefs honeypot: prompting "did better"; coding-audit: shutdown limited by the scenario). The introspection-adapters entry now says its 59% vs 53% predates AuditBench's revision.
- All threads renumbered and checked by script (consecutive numbering, each of the 21 slugs listed exactly once).

#### 4. Outside the batch

- `alignment-faking-revisited.md` (line 125): the classifier quotes are under "Metrics" (the post's own cross-reference, in its compliance-gap discussion, calls it "Training details"); fixed and linked the new note.
- `alignment-faking-in-large-language-models.md` ("Later work"): added a bullet saying that towards-training-time-mitigations retrained Claude 3 Opus with GRPO and it lost its compliance gap "before it takes 15 training steps" (Figure 5), with the authors' "may explain" on algorithm and step size. Changed "Two later studies by overlapping authors" to "Later studies".
- `introspection-adapters.md` (Headline bullet): its comparisons predate AuditBench v4; there the best tool reaches 58.0% (v4, Section 4), and v4 does not test the adapter.
- Risk report p. 165:
  - `claude-opus-4-5-system-card.md`: the quoted "did not include any rewards or penalties based on the content of the model's reasoning text" now carries the risk report's qualification (format checks and length penalties, content-blind, not described).
  - `claude-opus-4-7-system-card.md`: 7.8% vs the risk report's 1.4% of trained-on episodes, with its two stated reasons.
  - `claude-opus-4-8-system-card.md`: 0.1% vs 0.27% (and 1.4% for Opus 4.7).
  - `claude-fable-5-and-mythos-5-system-card.md`: the card's unstated fraction is 2.7% in the risk report.
  - Not edited: the Mythos Preview and Opus 4.6 card notes give no leakage percentage (risk report: 5.1% and 0.2%). claude-haiku-4-5-system-card says the pipeline "did not directly penalize content in reasoning text", which stays literally consistent with p. 165 (the undisclosed signals ignore content). No note quotes the February 2026 report's "directly incentivize" sentence.
- `pilot-sabotage-risk-report.md`: pointer to august-2026-risk-report for METR's reviews (the reviewer's suggestion).
- Hacker-Opus (risk report memo): no other note relies on the appendix's reassurance; nothing to change.
- **For the evidence-map reviewer (not edited):** `written-principles-and-model-behavior.md` line 504 repeats introspection adapters' "59% (next best 53%)" without the AuditBench-revision caveat; line 578 cites the Opus 4.7 card's "7.8% of episodes", which the August 2026 Risk Report re-estimates at 1.4% (p. 165). The risk-report memo's "constitution is one criterion" point applies if the map later cites the report.

#### 5. Hand-offs

- `new3-emap-items.md`: the reviewers' verified items, merged and grouped (training documents varied; wording varied under control; delivery compared; not varied).
- `new3-constitution-items.md`: four candidates (risk report definition and intent statements, pre-deployment's constitution-document baseline, towards-training-time's "character constitutions").

#### Tests

test_search: 522 articles, 0 failures. test_parity: 1,645 queries, 0 differ. checks.py: CHECKS OK. Its em-dash warning now also lists anthropic-research.md. The dash comes from the source title "Findings from a Pilot Anthropic—OpenAI Alignment Evaluation Exercise", kept as in the frontmatter. There are no em-dashes in our prose, and the batch adds no banned words ("merely" appears only inside a quotation).

#### Ledger lines (pages changed outside the 21)

anthropic-research	research-1	new3: 21 notes placed (Evaluating +5, Red teaming +1, Deception +12, System cards +1, by-year +2), intros updated, introspection-adapters entry dated against AuditBench v4
alignment-faking-revisited	research-1	classifier quotes relocated to "Metrics"; link to the training-time mitigations note
alignment-faking-in-large-language-models	research-1	later-work bullet: Claude 3 Opus lost its compliance gap within 15 GRPO steps in the training-time mitigations post
introspection-adapters	research-1	AuditBench comparisons marked as predating its October 2026 revision (best tool 58.0% in v4)
claude-opus-4-5-system-card	research-1	reasoning-text reward statement qualified by the August 2026 Risk Report (p. 165)
claude-opus-4-7-system-card	research-1	CoT-supervision 7.8% re-estimated at 1.4% in the August 2026 Risk Report (p. 165)
claude-opus-4-8-system-card	research-1	CoT-supervision 0.1% re-estimated at 0.27% in the August 2026 Risk Report (p. 165)
claude-fable-5-and-mythos-5-system-card	research-1	unstated CoT-supervision fraction given as 2.7% by the August 2026 Risk Report (p. 165)
pilot-sabotage-risk-report	research-1	pointer to the August 2026 Risk Report note for METR's reviews


