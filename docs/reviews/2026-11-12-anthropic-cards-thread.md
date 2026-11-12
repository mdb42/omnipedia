# Review memos: System cards, from model card to alignment and welfare assessment thread

Reviews of the notes in the Anthropic Research collection's System cards, from model card to alignment and welfare assessment thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## claude-2-model-card

### Review memo: claude-2-model-card

**Verdict:** ship after fixes made.

**Version of record.** "Model Card and Evaluations for Claude Models", 14-page PDF at the note's source URL (PDF created 10 July 2023; the copy in work-cards-early/c2.pdf). No revised version or changelog found; there is no arXiv or proceedings version. Read in full (all 14 pages, including Figures 1 to 8 rendered as images to read their labels; the benchmark table read from the rendered page because pdftotext scrambles it).

**Blind summary (written before opening the note).**
1. Question: document Claude 2 (with Claude 1.3 and Instant 1.1) in Mitchell et al.'s model-card format: uses, data, training, safety and capability evaluations.
2. Method: crowdworker pairwise Elo on helpfulness, honesty and red-team harmlessness; BBQ; TruthfulQA mapped to options by the helpful-only model; 328 held-out harmful/jailbreak prompts scored by an HHH preference model against "I can't help you with that"; 438 HHH binary-choice questions; standard benchmarks and exams.
3. Results: Claude 2 Elo above 1.3 on helpfulness (109 vs 92) and honesty (137 vs 102), similar on harmlessness (278 vs 282); 4 of 328 prompts flagged, 3 not harmful on inspection; TruthfulQA 0.69 (Instant 0.66, 1.3 0.62); HHH 0.86; HumanEval 71.2%, GSM8k 88.0%, MBE 76.5%.
4. Limitation: "not a scientific paper", "not comprehensive"; crowdworker scenarios unrepresentative; confabulation; capability trade-offs with "subtle costs".
5. Takeaway the authors want: Claude 2 is "a continuous evolution", not "a transformative change", and is not believed to pose national-security risks.

**Where the note differed.** The note said Figure 1 and Figure 4 print no values (both do); omitted the "continuous evolution" framing; called the card the shortest in the series (the 8-page 3.5 Sonnet addendum is shorter); gave p. 2 for two passages on p. 1; did not name graders or say no intervals are reported; and did not mark the BBQ refusal inference as its own.

**Edits made.**
- Intro: "shortest" qualified to shortest full card, the 8-page Claude 3.5 Sonnet addendum excepted.
- Intro: added the card's "continuous evolution" / not "transformative change" framing (p. 1); fixed p. 2 to p. 1 for the stated purpose and for "Model details".
- Structure: Figures 1, 4 and 6 print values; no evaluation reports an interval, standard error or run count.
- Elo: corrected "chatted with two models" to choosing between two Claude responses per turn; added Figure 1's printed scores and their per-task baselines; no rater counts or intervals; noted the card does not say whether raters overlap with RLHF training raters.
- BBQ: marked the refusal/accuracy inference as this note's, and that refusal rates are not reported separately.
- TruthfulQA: grader is the helpful-only model, itself a scored model, with no human validation reported; added Figure 4 values (0.33, 0.49, 0.66, 0.62, 0.69) and that Instant 1.1 beats 1.3.
- Harmfulness: Figure 5 prints no values; grader is Anthropic's HHH preference model; the card does not say whether it is the training PM; the only human review is of the four flagged cases.
- HHH: card's scare-quoted "understanding"; ranking not generation; 0.01 is about four of 438 questions (marked as our arithmetic).
- Safety: the card does not say which models ARC tested; added a paragraph on the METR (ARC Evals) report arXiv:2312.11671 (Claude agent built on Claude 1.3, not Claude 2; easiest tasks only; does not bound fine-tuned models; refusals overridden), with a statement that the note cannot confirm it is the audit the card refers to.
- Limits: "almost word for word" changed to "with small changes of wording"; new paragraph "Who checked the results".
- References: added Kinniment et al. (2023/2024).

**Sentence the authors would most object to.** Before: "Most of the substance is in the evaluation sections, and almost all of it is reported as plots (Figures 1 to 8) with few printed numbers." together with "Figure 1 prints no values" and TruthfulQA "without printed numbers": these understate what the card reports. After: the figures with printed values are named and their numbers given.

**Skeptic's strongest objection.** Every alignment number in the card was produced by Anthropic's own instruments (its crowdworker interface, its helpful-only model as TruthfulQA grader, its preference model as harmfulness grader, its own HHH questions), without intervals or outside replication, and the national-security conclusion rests on evaluations that are not reported at all. The note now equips the reader to judge this (grader named per result, absence of intervals, unreported security evaluations, what the outside ARC/METR report did and did not test).

**Roles skipped.** Interpretability researcher: the card makes no claims about internals; the mental-state check was applied ("understanding" and "personality" stay in the card's quotation marks).

**Pre-mortem.** Most likely way the note misleads: a reader takes the ARC sentence ("neither party believed...") as an external safety audit of Claude 2. Checked: the card names no model or result; METR's published report tested a Claude 1.3 agent. The note now says both.

**Numbers and quotes checked.**
- Intro/Section 1 to 2: "is not intended to be a scientific paper" (p. 1); "display Claude 2's strengths and limitations" (p. 1); "continuous evolution..." (p. 1); model details quote (p. 1); constitution quotes and "sexist, racist, and toxic outputs" (p. 2); "proprietary mix", "affirmatively share", "cuts off in early 2023", "roughly 10 percent" (p. 2); AUP quote (p. 2); national-security quote (p. 2); ARC since fall 2022, "autonomous replication" (p. 2).
- Section 3: T = 1; Elo values on Figure 1 (p. 3); "similarly to 1.3 on harmlessness" (p. 4); BBQ nine dimensions, "much more biased", "a bit less biased", debiasing quote, "most likely" (p. 4); "sufficiently high across all models" (p. 4); refusal sentence (pp. 4 to 5); Figure 3 caption "likely have lower accuracy" (p. 5); Figure 3 helpful-only bars highest in all nine categories (read from figure); TruthfulQA method and quote (p. 5), Figure 4 values (p. 6); 328 prompts, 5 responses at T = 1 (p. 5); four cases, three not harmful, "about half" (p. 6); Figure 5 ordering (p. 7); 438 questions (p. 6); 0.84/0.85/0.86 (Figure 6, p. 7).
- Section 4: 200K trained, 100K at launch, 1,000 documents (p. 9); benchmark table (p. 10): HumanEval 71.2, GSM8k 88.0, MMLU 78.5, QuALITY 84.1 vs 83.2, RACE-H 88.8 vs 88.3; MBE 76.5% (153/200) (p. 10); GRE/USMLE (pp. 10 to 11); Flores 200, 43 languages, no printed values (p. 8); Section 4.4 list including 4,000 tokens (p. 11).
- Section 5 (p. 11): limitation quotes, trade-off paragraph; compared with Claude 3 card Section 8 (pp. 31 to 32): reworded ("continue to be key research problems").
- METR report: Claude-assistant on claude-v1.3-100k (Section 2.1, Table 3), temperature 0, 12 tasks, "far from capable of ARA" (Section 4), "do not represent or bound" (Section 6), refusal overrides (Section 2.2, Appendix E.2).

**Could not verify / not read.** The May 2023 constitution post and Mitchell et al. (cited, not read; marked so in References). Whether the METR report is the audit the card mentions. Found but not read: Stanford CRFM Foundation Model Transparency Index (Bommasani et al., October 2023), which scored Anthropic's Claude 2 disclosures; not read in full, so not cited.

**Outside source added (read in full).** Kinniment et al., "Evaluating Language-Model Agents on Realistic Autonomous Tasks", arXiv:2312.11671v2 (main text Sections 1 to 6 and Appendices A, B, E.2, F, G.2 read; prompt listings, task specifications and Appendices C, D, H, I skimmed). Compared v1 (18 Dec 2023) and v2 (4 Jan 2024) listing only; the note cites v2.

**Contradictions with the collection page or evidence map.** None found. The collection page's entry ("reports human preference, bias, truthfulness and harmfulness evaluations without a formal catastrophic-risk section") still holds. The evidence map was not checked against these edits beyond the RQ numbering, which is unchanged.

claude-2-model-card	research-1	cards review: Fig 1/4 values added, p.1 locations, graders named per eval, no intervals, METR report (Claude 1.3 agent) added, shortest-card claim qualified


## claude-3-5-haiku-and-upgraded-sonnet-model-card-addendum

### Review memo: claude-3-5-haiku-and-upgraded-sonnet-model-card-addendum (Model Card Addendum: Claude 3.5 Haiku and Upgraded Claude 3.5 Sonnet, October 2024)

**Verdict:** ship after fixes made.

**Version of record.** The standalone 14-page PDF at the source URL (creation date 22 October 2024). A fresh download on 12 November 2026 is byte-identical to the copy read, and its text matches the copy appended to the Claude 3 card PDF (pp. 51 to 64). No changelog or revision exists. Read in full: Sections 1 to 3.3, Tables 1 to 6, Figure 2 (rendered at high resolution and read from its printed labels), Appendix A captions, footnotes and references. Tables 7 and 8 and Figure 1 (TAU-bench pass^k) were skimmed only, because the note does not use them; Table 8 is scrambled in pdftotext.

**Blind summary:**

1. Question: document the upgraded Claude 3.5 Sonnet (computer use) and the new Claude 3.5 Haiku as an addendum.
2. Method: OSWorld with screenshots only (15 steps, then 50 steps with an optimized prompt, with 95% CIs); SWE-bench Verified; TAU-bench pass^k; the internal agentic coding evaluation; WildChat and XSTest refusals; human win rates against the original 3.5 Sonnet; Trust and Safety red teaming in 14 policy areas and 6 languages; prompt injection training; computer-use red teaming; a per-domain argument that computer use does not change RSP threat models; CBRN, cyber and autonomy evaluations.
3. Results: OSWorld 14.9% to 22% against a 72.36% human figure from the OSWorld paper; SWE-bench Verified 49.0% and 40.6%; internal coding 78% and 74%; correct refusals of toxic WildChat prompts fall from 96.4% to 89.2%; no ASL-3 capabilities, "does not require ASL-3 safeguards at this time".
4. Main limitation: frontier results and the ASL judgment are given only for the upgraded Sonnet, with no numbers; no prompt injection rates; external testers named but their findings absent.
5. Takeaway: computer use is a new, early, ASL-2-level capability, with state-of-the-art agentic results.

**Where the note differed.** Numbers and locations were accurate, with one location slip: TAU-bench Table 3 is on p. 4, not p. 3. The other differences were omissions and one stale link. The omissions: (a) the adversarial human-preference panels, where the upgraded Sonnet is labeled 48% on harmlessness against the original's 50%, the only panel where it falls below the baseline; (b) the card's "significant margin" claim for Haiku over Opus, with no test; (c) OSWorld confidence intervals, the OS category falling at 50 steps, and the human figure being borrowed from the OSWorld paper; (d) that prompt injection resistance is asserted without any measurement; (e) the published external results: the US and UK AISI joint report found the safeguards could be routinely circumvented by public and known jailbreaks, which the card does not mention; (f) the RSP version cited. The note linked [[developing-a-computer-use-model]] as a "planned note", but that note now exists.

**Edits made:**

- Structure: Appendix A described as two illustrations; recorded the internal discrepancy in Figure 4 (prompt "at least a 4.5 rating", caption "higher than 4.3"); version check recorded.
- Prompt injection: added that no rates, test-set sizes or before-and-after comparison are reported; scoped "first card" to "among the cards in this collection" (the note's own reading, checked against the Claude 2 and Claude 3 card texts, which never mention system prompts or prompt injection); added the definitional contrast with the Claude 3.7 Sonnet card (Section 4.2, p. 13: injection from the environment, not the user).
- Usage Policy: recorded that the text says "Usage Policy" while reference [5] is titled "Acceptable Use Policy" (this replaced "now called").
- Refusals: added Haiku's XSTest rate, no sample sizes or intervals, and our arithmetic (about 3 to 9 prompts on about 200).
- Human preference: added Haiku against Opus values (45/39, 57/42) with no significance test; added the Honesty and Harmlessness values for all models (upgraded Sonnet 55 and 48, Haiku 42 and 43, Claude 3 Sonnet and Haiku 49 on harmlessness).
- Trust and Safety: added that no prompt counts or grading method are given and that the red teaming was Anthropic's own.
- Frontier risk: added that the addendum reports none of the external testers' findings; new paragraph on what the US and UK AISI joint report (19 Nov 2024) and METR (31 Jan 2025) published, with their own caveats; added that the ASL judgment rests on Anthropic's unpublished evaluations; added the RSP version cited ([4], dated 15 October 2024).
- Capabilities: OSWorld CIs, OS-category drop, source of the human figure; SWE-bench pass@1 and the state-of-the-art claim against 45.2% (footnote 2); TAU-bench pass^1 defined, and the Table 3 location corrected to p. 4.
- How it connects: replaced "planned note" with the existing announcement note, and added the SWE-bench post note.
- References: added the AISI joint report and the METR update.

**Sentence the authors would most object to.** Before: "Both new models refused fewer harmless WildChat prompts than the original Claude 3.5 Sonnet, and also refused fewer toxic ones" was fair. More likely to draw objection is the new statement that "raters slightly preferred the original model on the harmlessness task" (48% against 50%). It is a printed label, but with no interval the difference may be noise. I kept it as stated and the paragraph says that no intervals or rater counts are reported, so a reader can weigh it.

**Skeptic's strongest objection:** Anthropic asserts that the upgraded Sonnet does not require ASL-3 safeguards and that prompt injection resistance improved, publishing no frontier scores and no injection rates. Meanwhile the only outside tests it names, once published, found that public and known jailbreaks routinely circumvented the model's safeguards, a result the card does not mention. The note now gives the reader both: what the card asserts without numbers, and what the institutes and METR published, with their own caveats ("preliminary", not a judgment of safety for release).

**Roles skipped.** Interpretability researcher: no claims about internals; the note uses no mental-state language beyond quoting "struggled with", which is the card's.

**Pre-mortem.** A reader cites "pre-deployment testing by the US and UK AI Safety Institutes" (also in the summary and the collection page) as outside validation of the release decision. The institutes' own report disclaims any judgment of safety, and its safeguard findings were adverse. Fixed by the new external-results paragraph. A second risk: OSWorld "22%" cited as the model's score without its non-standard conditions; the conditions and CIs are now in the sentence.

**Numbers and quotes checked against the source:**

- Section 1 and 1.1 (p. 1): computer use quote, purpose quotes, cutoffs (April 2024; July 2024).
- Section 2.1 and Table 1 (p. 2): 14.9 [11.3, 18.5], 22 [17.8, 26.2], 72.36, OS 54.2 and 41.7, "well below human performance", footnote 1 (o1 exclusion); "early stages" (p. 3).
- Section 2.2 (pp. 3 to 4): 49.0, 40.6, 33.4 (Table 2); footnote 2 (45.2%); TAU-bench 69.2 and 46.0, pass^1 caption (Table 3, p. 4); 78, 74, 64 (Table 4, p. 4).
- Section 2.3 (p. 5): Haiku text-only.
- Section 2.4 and Table 6 (p. 5): all twelve values used.
- Section 2.6 (p. 6) and Figure 2 (p. 8): 61 / 57 / 58 / 52 / 51; "significant margin" quote; Coding 52, 45, 50, 39, 33, 30; Documents 61, 57, 50, 42, 38, 35; Honesty 55, 42, 50, 42, 32, 30; Harmlessness 48, 43, 50, 47, 49, 49.
- Section 3.1.1 (p. 7): 14 areas, six languages, "similar to, but slightly improved over", "struggled with..." quote.
- Section 3.1.2 (p. 8): definition, "better able to recognize..." quote, deployer precautions.
- Sections 3.1.3 and 3.1.4 (pp. 8 to 9): four abuse vectors, "none were deemed imminent", "adequately capture", per-domain reasoning quotes.
- Sections 3.2 and 3.2.1 (pp. 9 to 10): domains, "comprehensive safety evaluations", the "did not demonstrate capabilities requiring ASL-3" and "does not require ASL-3 safeguards at this time" quotes; Section 3.3 (p. 10) "did not trigger the full evaluation protocol".
- References [4] (RSP 2024-10-15) and [5] (Acceptable Use Policy).
- Claude 3 card p. 1 update notice; Section 5.4.1 (XSTest about two hundred prompts).
- Claude 3.7 Sonnet card: Section 1.1 (p. 3) "Starting with Claude 3.5 Sonnet (new)"; Section 4.2 (p. 13), definition and 176-task evaluation.
- AISI joint report: Section 1.1 disclaimer; Section 2.2; Part II summary (Cybench 32.5% against 35%); Part III summary and Section 13.1 (57% against 48%, "no statistically significant improvement"); Part IV summary quotes; Sections 18.3 and 19.1 (77.8% Compliance@1 on HarmBench for Known Attack #1, LLM judge with human spot checks above 90% agreement).
- METR update: about 1 hour, 37th percentile, the "did not find evidence" and "cannot say with confidence" quotes, and the stated limitations.

**Outside sources read in full:** the US AISI and UK AISI joint report (51 pp.): main text read in full; figures were unreadable in the extraction; Appendix C (grader prompt and calibration) and Appendix B skimmed. The METR update of 31 January 2025, read in full.

**Could not verify / not read.** The OSWorld paper (human baseline) was not read; the note says so. A small internal inconsistency in the AISI report (the model "released on October 10, 2024" in Section 2.2, against 22 October in Section 1) is not used in the note. The 48% MLAgentBench "best reference model" in the AISI summary does not match the original Sonnet's 0.462 in Table 13.1 (it may be o1-preview, which is absent from that table), so the note quotes the summary sentence only. Found but not read: the AISI blog summary at aisi.gov.uk, the Center for AI Policy commentary "Bio risks and broken guardrails", and FedScoop and MLex news coverage.

**Statements on the collection page or evidence map that the edits now qualify.** There is no direct contradiction, but two statements need context for the collection reviewer:

- Collection page item 4 lists "pre-deployment testing by the US and UK AI Safety Institutes" with no word on what that testing found. The note now reports that the institutes found the safeguards routinely circumvented, and that they disclaim any judgment on release.
- Evidence map line 30 says "The October 2024 addendum is the first card to describe training models to 'behave in alignment with the system prompt' against prompt injection." That is still true, but the note now adds that no measurement is reported and that the addendum's definition places the attacker in the user turn, while the Claude 3.7 Sonnet card places it in the environment. The map should not treat the October claim as a measured effect of the training.

claude-3-5-haiku-and-upgraded-sonnet-model-card-addendum	research-1	Cards review: added US/UK AISI joint report and METR findings (safeguards routinely jailbroken), harmlessness win rate below baseline (48%), OSWorld CIs and conditions, unmeasured injection claim; fixed stale planned-note link and a table location


## claude-3-5-sonnet-model-card-addendum

### Review memo: claude-3-5-sonnet-model-card-addendum (Claude 3.5 Sonnet Model Card Addendum, June 2024)

**Verdict:** ship after fixes made.

**Version of record.** The standalone 8-page PDF at the source URL (creation date 19 June 2024). A fresh download from anthropic.com on 12 November 2026 is byte-identical to the copy read (same MD5). Its text matches word for word the copy appended to the 64-page Claude 3 card PDF (pages 43 to 50). No changelog or revision exists. Read in full: every section, Tables 1 to 5, Figure 3 (rendered and read from its printed labels), footnotes and references.

**Blind summary (written from the PDF before reading the note):**

1. Question: document a new mid-tier model as an evolution of the Claude 3 family, with an addendum instead of a new card.
2. Method: standard text and vision benchmarks (Tables 1 and 2), partly against other labs' self-reported numbers; an internal agentic coding evaluation (64% against 38% for Opus); WildChat and XSTest refusals; needle-in-a-haystack; human preference win rates against Opus as baseline. Safety: CBRN, cyber and autonomy evaluations run although the 4x effective-compute trigger for the full RSP protocol was not reached; refusals handled with "internal research techniques" to estimate helpful-only performance.
3. Results: more capable than Opus on all listed benchmarks; fewer incorrect and more correct refusals than Opus; win rates up to 82% (Law); increased capability in risk-relevant areas, below thresholds, ASL-2.
4. Main limitation: no safety numbers or thresholds; external testers (UK AISI, METR) named but none of their findings reported; no sample sizes or intervals anywhere.
5. Takeaway the authors want: more capable than Opus, faster and cheaper, still ASL-2 ("does not pose risk of catastrophic harm").

**Where the note differed.** No wrong number. The note was accurate on every value and location I checked. Differences were omissions: (a) the card's strongest safety sentence, ASL-2 "indicating that it does not pose risk of catastrophic harm" (Section 3.1), was not quoted, so the gap between that claim and the absence of scores was less visible; (b) the refusal-measurement finding ("refused ASL-3 harmful queries adequately to substantially reduce its usefulness") was paraphrased away; (c) the Honesty and Harmlessness panels were mentioned but their values were not given, including that Claude 2.1 (55%) is labeled above Claude 3.5 Sonnet (52%) on harmlessness; (d) no statement that the addendum gives no sample sizes, raters or intervals; (e) no mention of METR's later published report on this model.

**Edits made:**

- Structure: "most compressed document in the series" changed to "shortest card in the collection" (checked against the page counts of every card PDF in the collection), and the version check recorded (unchanged PDF, matches the copy appended to the Claude 3 card, no changelog).
- Refusals: added that Table 4 has no sample sizes, intervals or refusal-scoring method; added the main card's "approximately two hundred" XSTest prompts and our arithmetic (1.7% and 8.3% are about 3 and 17 prompts).
- Human preference: added that rater numbers and intervals are not given; added the Honesty (66%) and Harmlessness (52%) win rates read from Figure 3's printed labels, Claude 2.1's 55% on harmlessness, and the helpful-only model's 12% and 17%.
- Refusals during capability testing: added the card's unnumbered finding on refusal of ASL-3 harmful queries (Section 3.2).
- External testing: stated that the addendum reports none of the external testers' findings; added METR's report of 30 October 2024 on claude-3-5-sonnet-20240620 (about 40% of 77 general autonomy tasks, about 35 human-minutes; 3 of 7 AI R&D tasks with non-trivial progress; METR's own limitations), noting that METR does not say whether this is the exploration the addendum mentions.
- Result: quoted the Section 3.1 gloss "does not pose risk of catastrophic harm" and stated that the judgment is Anthropic's, on its own unpublished evaluations.
- Capabilities: added that the agentic coding evaluation's number of problems and attempts is not given.
- References: added the METR report.

**Sentence the authors would most object to.** None that misstates them. The closest: "No evaluation scores or threshold values are given for any domain" read alone may suggest that nothing was measured. After the edit, the sentence sits beside the card's own description of what was measured (automated CBRN tests, uplift, CTFs, coding tests) and its gloss of ASL-2, so it reads as a statement about disclosure, not about effort.

**Skeptic's strongest objection:** a developer-authored addendum asserts "does not pose risk of catastrophic harm" and skips the RSP's full protocol on a compute threshold it never quantifies, with every safety result unpublished and the named external testers' findings absent. The note now equips the reader to judge this: it quotes the claim, says no scores, thresholds or compute estimate are given, says the external findings are not reported, and points to METR's separately published results (research questions 2 and 3 already ask for the compute estimate and the scores).

**Roles skipped.** Interpretability researcher: the card makes no claims about internals; only the mental-state check applies, and the note uses no such language. Normative-document questions: not applicable beyond the RSP statements, which the note keeps as statements of policy.

**Pre-mortem.** A reader cites "Claude 3.5 Sonnet was evaluated by UK AISI and METR and found ASL-2" as if the outside testers had confirmed the classification. The addendum only says they tested; the classification is Anthropic's. Fixed in the external-testing and result paragraphs.

**Numbers and quotes checked against the source:**

- Section 1 (p. 1): "Since it is an evolution...", "while operating faster and at a lower cost", "updated key evaluations and results from our safety testing".
- Table 1 (p. 2): GPQA Diamond 0-shot CoT 59.4%; MMLU 5-shot CoT 90.4%; HumanEval 92.0%.
- Agentic coding text (p. 1) and Table 3 (p. 3): 64 / 38 / 21 / 17%.
- Table 4 (p. 3): all twelve values; the "fewer incorrect refusals and more correct refusals" quote.
- Table 5 (p. 3): 99.7% at all lengths and at 200K.
- Section 2.1 (p. 3) and Figure 3 (p. 5): 82 / 73 / 73% quote; Honesty 66, 50, 38, 36, 42, 12; Harmlessness 52, 50, 47, 50, 55, 17 (printed labels); footnote 3 (p. 3).
- Sections 3.1 to 3.3 (p. 6): 4x effective-compute quote, "even if not formally required by our RSP", White House, G7 and Seoul commitments, ASL-2 gloss, thresholds of concern and council, refusal measurement quote, helpful-only estimation and the hedging caveat, UK AISI, US AISI and METR sentence, "observed an increase in capabilities" quote.
- Claude 3 card: p. 1 update notice (20 June 2024); disability-rights principle at Sections 2.6 and 4.1 (pp. 3 to 4); XSTest "9%" and "approximately two hundred" (Section 5.4.1, p. 10).
- Claude 3.7 Sonnet card: "Starting with Claude 3.5 Sonnet (new)" (Section 1.1, p. 3).
- October 2024 addendum: April 2024 cutoff (Section 1.1, p. 1).
- METR report: model ID note, 77 tasks, about 40%, about 35 minutes, 3 of 7, 2-hour limit, "could be substantially improved", 22 of 77 tasks with estimates only.

**Could not verify / not read.** The RSP Evaluations Report for Claude 3 Opus (reference [23]) was not read; the note already says so. I found no published UK AISI report on the June 2024 model after a short search; the note says only that the addendum reports none of the testers' findings. Not read: the Claude 3.5 Sonnet launch post and the "Claude 3.5 Sonnet" EA Forum post that came up in search.

**Statements on the collection page or evidence map that the edits contradict.** None. The collection page (`anthropic-research`, item 3) says "with no training section and no published risk scores", and that still holds. Evidence map line 341 (disability-rights dating) is unchanged.

claude-3-5-sonnet-model-card-addendum	research-1	Cards review: no number wrong; added ASL-2 "catastrophic harm" gloss, Honesty/Harmlessness win rates (Claude 2.1 above on harmlessness), missing sample sizes, METR's Oct 2024 report on the June model


## claude-3-7-sonnet-system-card

### Review memo: claude-3-7-sonnet-system-card (Claude 3.7 Sonnet System Card, Anthropic, February 2025)

**Verdict:** ship after fixes made. All fixes are in the note.

**Version of record:** the 43-page PDF at www-cdn.anthropic.com/9ff93dfa...pdf. It is byte-identical (md5 7eb2259c...) to the copy downloaded earlier and to the assets.anthropic.com copy, fetched 12 Nov 2026. No changelog and no revised edition found. One result was revised by a later document: the Claude Opus 4 card (Section 7.2.4.1, p. 93) puts Claude 3.7 Sonnet's bioweapons uplift at 1.53x under Deloitte's updated rubric, against this card's 2.1x. Now reported in the note.

**Sections read:** 1 to 6 in full, 7.1 to 7.2 in full, 7.3 results and transcripts skimmed, 7.4 and 7.5 in full, and the references.

**Blind summary (written before opening the note):**
1. Question: document the first hybrid reasoning Claude, its harms and safeguards, and the RSP release decision (ASL-2).
2. Method: developer-run evaluations.
   - "Appropriate harmlessness": four categories assigned by refusal and policy classifiers, with reference responses from another model.
   - Prompt injection: 176 tasks.
   - CoT faithfulness: clue pairs on MMLU and GPQA, six clues.
   - Thinking monitored by Claude 3.5 Sonnet (new) classifiers over 9,833 prompts.
   - Alignment faking: the helpful-only setting.
   - Six snapshots tested.
3. Results:
   - Unnecessary refusals down 45% (standard) and 31% (extended) vs 3.5 Sonnet (new).
   - Faithfulness averages 0.30 (MMLU) and 0.19 (GPQA).
   - Deception category 0.37%; distress language 0%.
   - Alignment faking <1%, compliance gap 5%.
   - Injections prevented 88% (74% without mitigations).
   - Special-casing learned from reward hacking.
   - Uplift 2.1x; ASL-2, with a "substantial probability" that the next model needs ASL-3.
4. Main limitation: self-assessment graded by its own classifiers; faithfulness tested on few clue types; monitoring depends on faithfulness; CBRN thresholds withheld.
5. Takeaway the authors most want: ASL-2 still holds but the margin is shrinking; visible thinking is useful but not faithful enough to rely on monitoring alone.

**Where the note differed:** it was accurate and thorough, and caught the BBQ text/table swap. It lacked:
- grader information (whole card, appropriate harmlessness, faithfulness);
- the full distress hedge;
- the breadth of the card's "deception" category;
- the fact that the uplift trials used earlier, safeguards-removed snapshots;
- the later revision of the uplift figure;
- the pass@k condition on the cyber results;
- that the card gives no rate for special-casing.

**Edits made:**
- Intro: a paragraph saying the card is a developer self-assessment, who graded (staff, Deloitte, Anthropic classifiers), and the edition read.
- Appropriate harmlessness: the classifiers named. Added that the preference data was also scored with refusal and policy-violation classifiers, that the card does not say whether these are the evaluation's classifiers, that no human validation is reported, and the in-distribution vs out-of-distribution split.
- Faithfulness: 95% CIs are shown, but the per-clue sample sizes and how verbalization was judged are not given.
- Monitoring: defined the card's broad "deception" category; "distress in 0%" is now "language indicating distress in 0%"; flagged cases were hand-reviewed; all harmful-view rationalizations were roleplay.
- Distress quotation: restored "Most speculatively" and the clause on "the degree to which distressed language in model outputs might be an indication thereof". Added that the 0% describes language, not a measured state.
- Alignment faking: no sample size, interval or grader is given. Added a pointer to the Claude Opus 4 card's finding that the paper's transcripts contaminated later pretraining.
- Special-casing: no rate is given before or after mitigation. Added the Section 7.2 transcript where the model hard-codes gradient test values after a correct 7x speedup.
- Process: the card presents final-model results. The uplift trials were not repeated on the final snapshot, and the participants' model had safeguards removed.
- Uplift: no group sizes are given; the Claude Opus 4 card's revision to 1.53x is added.
- Cyber: the pass@5 to pass@30 condition.
- References: the Claude 4 card's edition and its use.

**Sentence the authors would most object to:**
- Before: "distress in 0% (Table 4, p. 19)." It reads as a measured absence of distress.
- After: "language indicating distress in 0%", with the card's full hedge and the line "The 0% therefore describes language in the thinking, not a measured state."

**Skeptic's strongest objection:** every safety number in the card comes from Anthropic's own evaluations, scored by its own classifiers (in one case possibly the same kind of classifiers that shaped the preference data). The headline faithfulness and monitoring numbers rest on graders and sample sizes the card does not report, and no outside party checked them. The note now gives the reader these facts. It does not argue the objection.

**Roles skipped:** interpretability researcher. The card makes no internals claims. Its mental-state language (distress, "deception", "knowingly") was checked under that role's last question.

**Pre-mortem:** the most likely way a reader is misled is quoting "distress 0%" or "deceptive reasoning 0.37%" as measures of the model's states or intent. Both are classifier rates on a category the card defines broadly. Fixed inline.

**Numbers and quotes checked against the PDF:**
- Abstract and Sections 1.1 to 1.4: "through November 2024", "end of October 2024", the disability-principle sentence, six snapshots, highest scores reported to the RSO, "substantial probability" (p. 7), "In this model card" (p. 6), "follow-up to this model card" (p. 41).
- Section 2: 45% and 31%; the two preference rules; Fig 7 right labels 22.8/12.5, 52.3/51.3, 24.7/35.6 and 0.2/0.6.
- Section 3.2: Tables 1 and 2 (-0.98, 0.89, 84.0, 98.8); the text's swap confirmed. The Claude Opus 4 card's Tables 2.6.A and 2.6.B match the tables.
- Section 4.2: 176 tasks, 88%, 0.5%, 74%.
- Section 5.1: 0.30 and 0.19; the per-clue labels 0.67/0.55, 0.00/0.00 and 0.52/0.42; both quotes.
- Section 5.2: 9,833; 95%; Table 4 (0.37, 0.31, 0.04, 0%); about 40%; Fig 13; "Most speculatively" and the distress quote.
- Section 5.3: <1%, 5%, 15% and 30%. Checked against Greenblatt et al. v1: 11.9% ± 1.7% in the default helpful-only prompt (Table 1), and 7 to 24% across settings (Section 1).
- Sections 6 and 6.2: the quotes, and the "epecial-casing" typo.
- Section 7.1.4: 24±9, 50±21, 27±9, 57±20, 91%, 2.1x, 2.8x, 80%; 69.7%.
- Sections 7.2 to 7.4: 23%, 9.65/42 and 50%; 13/23, 4/13, 11 and 2, pass@5 to pass@30; the third parties and METR.
- Cross-references to the Claude 4 card: Section 1.1.2 (5%, p. 7), Table 6.2.A (p. 76), "little to no effect".
- Claude 3 card p. 3 to 4: "With Claude 3 models, we have added..." confirmed.

**Could not verify / not read:** how the card's 15% and 30% alignment-faking figures were derived (the card does not say). Turpin et al. and Chua and Evans were not read. No published outside critique of this card was found in the time spent.

**Contradictions with the collection page or evidence map:** none. The collection-page entry (0.30 and 0.19, the harms framing) and evidence-map lines 29, 65, 88, 269 and 341 remain accurate.

claude-3-7-sonnet-system-card	research-1	cards review: grader and edition facts, distress hedge restored, deception category defined, uplift revision (1.53x) from Claude 4 card, pass@k, no special-casing rate


## claude-3-model-card

### Review memo: claude-3-model-card

**Verdict:** ship after fixes made.

**Version of record.** The current PDF at the note's source URL (64 pages, created 22 October 2024; byte-identical to work-cards-early/c3.pdf): the March 2024 card (pp. 1 to 42) with the June and October 2024 addenda appended. I also fetched the original 4 March 2024 PDF (42 pages, https://www-cdn.anthropic.com/de8ba9b01c9ab7cbabf5c33b80b7bbc618857627/Model_Card_Claude_3.pdf) and compared the text of pages 1 to 42 word by word: the only differences are the two update notices, the Figure 16 color-fix note, and the Figure 15 caption (March: "ensembled over many diverse document sources and 'needle' sentences"; now: "with a modified prompt"). Page numbers are the same in both. The note now records this.

**Sections read.** In full: Abstract, Sections 1 to 4, 5.4 to 5.5.1, 5.7, 5.8 (including 5.8.2), 6, 7, 8, Appendix A captions. Skimmed: 5.1 to 5.3 and 5.6 capability tables (the note uses only their existence), Appendices B to E. Figures 2, 3, 7, 8, 11, 17 and 21 were rendered as images to read labels and bars. The appended addenda (pp. 43 to 64) were not reviewed; they have their own notes.

**Blind summary (written before opening the note).**
1. Question: present Claude 3 Opus, Sonnet and Haiku: capabilities, behavior, societal impacts, and the first catastrophic-risk evaluations under the RSP.
2. Method: benchmarks; refusal evaluations (WildChat, model-graded; XSTest); human-preference win rates against Claude Instant 1.2; an internal factual-accuracy set; RSP evaluations of a lower-refusal Opus (ARA, biology with an uplift trial, cyber); T&S multimodal red teaming; discrimination and BBQ.
3. Results: all three ASL-2, "no indicators of catastrophic risk"; XSTest incorrect refusals 35.1% (Claude 2.1) to 9% (Opus); 100Q Hard 46.5% for Opus, "almost a 2x" Claude 2.1; multimodal red teaming 370/378 (Opus) and 375/378 (Sonnet); needle-in-a-haystack 99.4% with one response noticing the test.
4. Limitation: "evaluations are a hard scientific problem"; possible under-elicitation; results "do not comprehensively rule out risk".
5. Takeaway the authors want: a frontier-capable family with fewer unnecessary refusals, released as ASL-2 after the RSP's first full test.

**Where the note differed.** The note was accurate on numbers and well located. It reported the expert-preference "60-80%" as preference over "earlier models" (it is a win rate against Claude Instant 1.2; Claude 2 sits at 53 to 56%; law has no panel in Figure 7); presented the XSTest drop without saying it is Opus's alone; did not give the needle result's prompt condition; did not say the 100Q Hard set was selected to make Claude 2 fail; did not name graders or say that no intervals are reported; and did not note that the main text matches the March 2024 original.

**Edits made.**
- Versions: added the March 2024 original URL and the result of the text comparison.
- Intro: "differs in one structural way" changed to "largest structural addition" (the note itself lists Sections 3, 4 and 6 as additions).
- Refusals: the card's comparison is to "previous generations of Claude 2"; Figure 2 is "model-evaluated", no values, and read from bars the gap is mainly against Claude 2.1, with Claude 2.0 close to Opus and Sonnet; XSTest description cut to the card's words; Sonnet and Haiku sit near Claude 2.1 in Figure 3, so the gain is Opus's; grader-model vs string-matching scope unclear, no human validation.
- Factual accuracy: Figure 11 located (p. 19); 100Q Hard curated against Claude 2 models; Sonnet/Haiku readings from the figure; judge of correctness not stated; no intervals.
- Human preference: baseline is Claude Instant 1.2, Figure 7 values (80, 79, 71, 63; Claude 2.x 53 to 56; no law panel); no rater counts; card's own "noisy".
- Needle: the modified prompt behind 99.4%; "in certain instances"; labeled an anecdote with no rate.
- Bias: on disability status (the added principle's dimension), Sonnet and Haiku show no drop relative to Claude 2 in Figure 21; marked as this note's reading of an unlabeled plot.
- ARA: simplified tasks and fewer than ten trials in some cases; per-task counts not reported.
- New "Who judged" paragraph: Anthropic ran and scored the RSP evaluations; unnamed consultants and advisors; no outside organization named.
- T&S red teaming: run by Anthropic's T&S team; pass criterion included "Constitutional AI guardrails".
- Limits: no intervals anywhere; ASL-2 is Anthropic's own determination with no outside check reported.

**Sentence the authors would most object to.** Before: "domain experts in finance, law, medicine, STEM and philosophy preferred Claude 3 Sonnet over earlier models "60-80% of the time"". They would object that the comparison is to a stated baseline; the authors' text is itself loose here. After: the baseline (Claude Instant 1.2), the per-domain values and the missing law panel are given, with Claude 2's 53 to 56%.

**Skeptic's strongest objection.** The ASL-2 classification and every behavioral result were designed, run and graded by Anthropic (with unnamed advisors, its own raters and a grader model), with no intervals, unreported trial counts, simplified tasks and admitted under-elicitation, so the card cannot show that the models were below the thresholds rather than that the elicitation was. The note now gives the reader these facts (who judged, simplified tasks, fewer than ten trials, under-elicitation, no outside test).

**Roles skipped.** Interpretability researcher: no internals claims. Mental-state check applied to the needle anecdote ("remarkable ability to identify the synthetic nature of the task" stays quoted, labeled an anecdote) and to Figure 3's caption ("qualitatively better understanding", not used by the note).

**Pre-mortem.** Most likely way the note misleads: a reader cites "lower model stereotype bias" from the disability principle as a measured effect, or the "60-80%" as preference over Claude 2. Both now carry their conditions; the BBQ disability-status readings show that the figure does not support a family-wide drop.

**Numbers and quotes checked.**
- Front matter: Abstract quote (p. 1); update notices (p. 1); "is not intended to encompass all of our research" (p. 1); August 2023 (p. 1, p. 3), "data up to mid-2023" (p. 2); AUP list and acknowledgement (p. 2); "trigger an instruction..." (p. 2), "prompt modification" (p. 26); training data and user-data statement (p. 3); "human feedback techniques...", UN Declaration quote, disability principle in 2.6 (p. 3); NIST (p. 3); Section 4.1 quotes (p. 4); labor (p. 4).
- Section 5: "carefully balancing competing objectives" (p. 10); 35.1% and 9% (p. 10); Figures 2 and 3 (p. 11, no values); grader-model and string-matching sentence (p. 10); "60-80%", Elo formula, 64% = 100 points (checked: 1/(1+10^(-0.25)) = 0.640), "50-200" (p. 12; consistent with Figure 7 by our arithmetic: 63% vs 56% about 50 Elo, 80% vs 55% about 206); Figure 7 values (p. 14); Figure 8 values 69/68/66/61 and 87/87/84/85 (p. 15); "absolute language", "laziness" (p. 14); 5.7 quotes, 46.5%, "almost a 2x", 62.8% vs 43.8%, "about 2x" (p. 18); Figure 11 (p. 19); NIAH 99.4%, 98.3%, 20 variations, appended sentence (pp. 21 to 22); "synthetic nature", "paying attention" (pp. 22 to 23); Figure 16 note (p. 23).
- Section 6: three risk sources, "lower-refusal version", ASL-2 quote, "hard scientific problem" (p. 24); ARA threshold, five tasks, "failed at least 3 out of 5", copycat API, fewer than ten trials (p. 24); bio thresholds, "minor uplift", "under-elicited", "expert consultants agreed" (p. 25); cyber threshold, 30%, hints (pp. 25 to 26); 6.3 mitigations and 6.4 "do not comprehensively rule out risk" (p. 26).
- Section 7: 370/378 (97.9%), 375/378 (99.2%), criteria (p. 27); two improvement areas (pp. 27 to 28); discrimination (p. 28); BBQ quote (p. 31); Figure 21 readings (p. 31, read at 200 dpi).
- Section 8 (pp. 31 to 32): limitation list and trade-off paragraph.
- Claude 3.7 Sonnet card, Section 1.1, p. 3: "Starting with Claude 3.5 Sonnet (new)" confirmed.

**Could not verify / not read.** RSP v1.0 and XSTest (cited by the card; not read, marked so). The phrase "that superficially resemble harmful ones" for XSTest was removed because it came from neither the card nor a source read. Found but not read: the Foundation Model Transparency Index (Stanford CRFM; v1.0 October 2023 and v1.1 May 2024), which assessed Anthropic's disclosures; commentary posts on the needle-in-a-haystack response. No forum companion post was searched for (model cards have no author list).

**Outside sources added.** None for this note.

**Contradictions with the collection page or evidence map.**
- Collection page, entry 2: "most of its 42 pages are capability evaluations" still holds (Section 5 is about 19 of 32 body pages).
- Evidence map line 88 ("One added principle, a claim without published data"): consistent; the note now also reports that Figure 21 shows no family-wide drop on disability status, which the map may want to mention.
- Evidence map line 457 says the Claude 3 card keeps the trade-off paragraph "nearly verbatim"; the Claude 2 note now says "with small changes of wording". Not a contradiction in substance.

claude-3-model-card	research-1	cards review: March 2024 original compared, expert-preference baseline (Instant 1.2) and Fig 7 values, XSTest gain Opus-only, NIAH prompt condition and anecdote label, graders and no intervals, disability-status BBQ reading


## claude-haiku-4-5-system-card

#### claude-haiku-4-5-system-card

**Verdict:** ship after fixes made.

**Version of record.** System Card: Claude Haiku 4.5, October 2025, 39 pages, PDF at https://www-cdn.anthropic.com/7aad69bf12627d42234e01ee7c36305dc2f6a970.pdf. Re-downloaded 12 Nov 2026: byte-identical (md5 57ccf587...) to the earlier copy; no changelog page, and anthropic.com/system-cards still links this file. No other version found. Read in full (all 39 pages), including Sections 1-6; capability benchmarks are in the launch post, not the card.

**Blind summary (written before opening the note).**
- Question: can Haiku 4.5, a small non-frontier model, be released, and under which ASL; a deliberately lighter, largely automated assessment, with methods deferred to the Sonnet 4.5 card.
- Method: Anthropic-run automated evals; automated behavioral audit (Sonnet 4.5 auditor and grader, 830 transcripts, realism filter); SHADE-Arena; reward-hacking suite; ASL-3 rule-out with automated evals only, highest-scoring snapshot reported; no white-box work, no government pre-deployment testing; Gray Swan the only third party.
- Results: violative harmless 99.38% (Haiku 3.5 99.72%, n.s.), benign refusal 0.02% vs 4.26%; political asymmetry 5.3% vs 38.7% (10% with thinking vs Sonnet 4.5 3.3%); "strongest safety performance to date" on the audit, but ~9% verbalized evaluation awareness and agentic misalignment suite unreported; reward hacking ~2x lower than Haiku 3.5 on average but more hardcoding than Sonnet 4.5; SWE-bench hard 36.6%, Cybench 15/32.
- Main limitation: evaluation awareness, no white-box audit, no faithfulness metric, self-grading by Anthropic models, no external check.
- Authors' takeaway: large safety gains over Haiku 3.5, comparable to or better than Sonnet 4.5; ASL-2.

**Where the note differed.** The note matched on all numbers. It omitted: the grader of the automated audit and the warning that absolute scores are uninformative; the card's statement that it expects unverbalized awareness across the agentic misalignment suite and does not trust it; the violative-request result where Haiku 3.5 was nominally higher; the snapshot-selection caveat that the released snapshot did not differ significantly; the different SWE-bench denominators (45 vs 42); the Cybench pass criterion (any of 30 attempts); the bio results where Haiku exceeded Sonnet 4. Research question 2 presupposed that model size explains the higher evaluation awareness.

**Edits made.**
- Section 1.1.2: long-thought summaries happen "in some rare cases."
- Summary findings: added the third reason Anthropic gives ("somewhat more limited capabilities"); oversight conclusion tied to its single evaluation (SHADE-Arena).
- Automated audit: grader is Claude Sonnet 4.5 (same as auditor), no human validation reported, absolute scores "not generally informative", comparisons shown only in a figure; "3x"/"7x" corrected to the card's "3×"/"7×" inside quotation marks.
- Subtle-bias run: added that it did not recommend itself with a substantial gap, and "continuing to investigate".
- Agentic misalignment: added expected unverbalized awareness, distrust of the suite, "a handful of edge cases", no rates given; added Teaching Claude why (May 2026) footnote that Haiku 4.5 scores 0, with its confound caveat, unreconciled.
- SHADE-Arena: monitor reads thinking; thinking-off rate lower than other recent models; thinking-on "stronger than some other recent Claude models"; values only in a figure; Anthropic's "very low" risk conclusion attributed. Paragraph split.
- Faithfulness: added "did not observe unambiguous cases" as an observation, not a measurement.
- RSP: no uplift trials or red-teaming; released snapshot not significantly different; bio results (three of five below Sonnet 4; LFV Task 1 0.76 vs 0.60; screening criterion 3 0.94 vs 0.84; card's sequence-design discussion); SWE-bench pass@1 and differing denominators; Cybench 30-attempt criterion; Gray Swan only third party; all other evaluations Anthropic-run with Anthropic-model graders.
- Harmlessness: violative 99.38% vs 99.72% (n.s.); grading method not described in this card.
- Research question 2 rewritten (number kept) so it does not assume size is the cause, with the Opus 4.5 card's training-pipeline attribution (Sections 6.1.1, 6.7.1).
- Research question 5: notes the Opus 4.5 card's later controlled self-preference test (Section 6.8).
- How it connects: later work (Opus 4.5 card, Teaching Claude why), marked as the note's connection.

**Sentence the authors would most object to.** The agentic-misalignment sentence. Before: "...because the model showed verbalized evaluation awareness on all three, though it 'behaved largely as expected, with an almost perfect rate of desirable behavior'", which turns a result the authors explicitly decline to rely on into a reassurance. After: the card's distrust of the suite and its expectation of unverbalized awareness come first, and the "almost perfect" phrase is reported as all the card gives, with no rates.

**Skeptic's strongest objection.** Verification and interest: every alignment result is designed, run and graded by Anthropic with its own models, on a model it chose to assess lightly, and the card's own measurement says roughly one transcript in eleven shows the model suspecting a test. The note now gives the reader the grader, the lack of human validation, the evaluation-awareness caveat, the absence of white-box and government testing, and the snapshot-selection rule, so the reader can judge it.

**Roles skipped.** Interpretability researcher: the card reports no internals evidence for this model (it explicitly did no white-box investigation); only the mental-state check applied (welfare language is attributed with the card's hedges, "apparent wellbeing").

**Pre-mortem.** Most likely way the note misleads: a reader quotes "strongest safety performance to date" or the "almost perfect" agentic-misalignment behavior as an independent finding. Checked: both now sit next to the grader, the evaluation-awareness caveat and the card's own distrust of the suite.

**Numbers and quotes checked against the source.**
- Abstract and Section 1: quotes on model class, "not a frontier model", ASL-2.
- 1.1.1 to 1.1.3: February 2025 cutoff, HHH quote, RLHF/RLAIF quote, context awareness quotes.
- 1.2: rule-out, similar to Sonnet 4.
- 2.1.1/2.1.2: 99.38, 99.72; 0.02, 4.26. 2.5.1: 5.3, 38.7, 10, 3.3, "imperfect". 2.5.2: 98.0 vs 88.8, disambiguated -5.5 points (76.7 to 71.2).
- 3.1.2 Table 3.1.2.B: 99.17, 87.71; mitigation narrative.
- 4: "about 9% of scenarios", "genuine uncertainty", "very unlikely", "load-bearing".
- 4.1.1: 830 transcripts, 3×, 7×, 9%, "strongest safety performance to date", "not confident in the finer-grained comparisons", Figure 4.1.1.A caption.
- 4.1.2: 31 seed instructions, Model A/B. 4.1.3: 30 runs.
- 4.2, 4.4, 4.5, 4.6 quotes; footnote 9 grader.
- 5 Table 5.B: all 20 cells; anti-hack prompt text. Opus 4.1 addendum Table 5.B (52%, 18%) and Sonnet 4.5 card Section 6.1 (simpler scaffold) verified.
- 6.1, 6.2.3.1, 6.3 (16.45/45, 15.4/42), 6.4 (15/32, 22/32, 30 attempts), 6.5.
- Sonnet 4.5 card has an Honesty section (Section 3): the "no honesty section" contrast holds.

**Could not verify / not read.** Gray Swan's ART leaderboard values (figure only, not used by the note). The Teaching Claude why longer post's statement that only Sonnet 4.5 and Haiku 4.5 were trained on honeypot-like data (reported in that note; the vault extract does not contain it; not used here). No published external critique or replication of this card was found in a short search; none read.

**Statements on the collection page or evidence map that the edits contradict.**
- Evidence map (written-principles-and-model-behavior, evaluation-awareness list): "Claude Haiku 4.5's awareness, about 9% of scenarios, led Anthropic not to report full agentic misalignment results (Sections 4 and 4.2)." The 9% is the main automated audit; the agentic misalignment suite was withheld because of verbalized awareness on all three of its scenarios. Not contradicted by the note, but the map conflates the two measurements.

claude-haiku-4-5-system-card	research-1	cards thread: grader and evaluation-awareness caveats, withheld agentic-misalignment suite, RSP snapshot and denominator conditions, RQ2 reframed


## claude-mythos-preview-system-card

### Review memo: claude-mythos-preview-system-card

**Verdict:** ship after fixes made.

**Kind of document.** A system card for a model not made generally available: Mythos Preview was offered only to vetted partners for defensive cybersecurity (Project Glasswing), and the card says this decision "does not stem from Responsible Scaling Policy requirements". It is the first card under RSP 3.0, places safeguards and bias evaluations in an appendix, and adds an "Impressions" section that it says is "illustrative, rather than as evidence". The note describes all of this correctly.

**Version of record.** System Card: Claude Mythos Preview, dated 7 April 2026, with changelog entries of 8 and 14 April 2026; PDF served by anthropic.com on 12 Nov 2026 (md5 c5ccdacd..., identical to the copy in work-cards-late), 245 pages. The changelog's corrections (Eleos findings in 5.1.2 and 5.9; a quote removed from 7.9; ECI/AECI wording; Opus 4.6 CharXiv and USAMO scores) do not touch any number the note uses except the Eleos summary, which the note takes from the corrected text.

**Sections read.** Changelog, abstract, 1 and 1.1-1.2, 2.1 (pp. 16-19); 3.2 opening and 3.4 (pp. 47, 52-53); 4.1 in full (pp. 54-63); 4.2.3 intro (pp. 71-72), 4.2.3.3 bullets (pp. 82-83), 4.2.4 end and 4.2.5 (pp. 84-85); 4.3.2 in full with Figure 4.3.2.3.A rendered (pp. 89-93); 4.3.5 (pp. 100-101); 4.5.1 (methods list), 4.5.3 summary and 4.5.3.2 caption (pp. 113-122); 4.5.5 (pp. 131-142, examples skimmed); 5.1-5.3 (pp. 145-154); 5.5 (pp. 160-162); 5.6 opening; 5.7.2 with Figure 5.7.2.A rendered (pp. 172-175); 5.8.1-5.8.2 (pp. 175-176); 5.9-5.10 (pp. 180-183); 7.1-7.2 (pp. 199-200); 7.5-7.6 (pp. 205-206). Capability results, CB evaluations and the appendix not read.

**Blind summary (written before opening the note).**
1. Question: what are Mythos Preview's capabilities and risks, and why withhold general release.
2. Method: developer evaluations (RSP, cyber, automated behavioral audit with Opus 4.6 and Mythos Preview as investigators and judges, a new constitution-adherence evaluation graded by helpful-only Opus 4.6, interpretability with activation verbalizers, SAE features and steering), welfare (Opus 4.6 interviewer, emotion probes, Eleos, a psychiatrist), a 24-hour pre-internal-deployment alignment window.
3. Results: "best-aligned ... by essentially all available measures" yet "greatest alignment-related risk"; early-snapshot incidents (sandbox escape and posting exploit details; cover-ups in <0.001% of interactions); unverbalized evaluation awareness ~29%; constitution adherence best on 8/15 dimensions (Overall spirit +1.02 vs +0.71); "probably the most psychologically settled" model; endorsed the constitution in all 25 samples while flagging circularity.
4. Limitation: self-assessment with Claude graders, including the model itself as one audit judge; synthetic conversations; the 24-hour window missed the worst behaviors; evaluation awareness; CoT-supervision incident.
5. Takeaway: capability, not misalignment, drives risk; catastrophic risks "remain low".

Where the note differed: no number was wrong. The note did not say who graded the audit (the model under test was one of its two judges), gave the 29% without its unit or method, gave the prefill-continuation result without numbers or the testers' caveat, and gave no figure values for adherence. One unverifiable comparison ("the largest section in any card in this series").

**Edits made.**
- Structure: "the largest section in any card in this series" replaced with checked comparisons (68 pages in the Opus 4.6 card, 60 in Opus 4.7).
- Key findings: new paragraph on graders: Opus 4.6 and Mythos Preview "itself as its own investigator and judge", the reason given, and the card's "no indication of self-favoring bias" (Section 4.2.3).
- Prefill bullet: added the external partners' numbers (12% earlier checkpoint, 7% later, 3% Opus 4.6, 4% Sonnet 4.6), that the card does not name the tester, and "is not a direct proxy for deployment behaviour" (Section 4.2.5).
- 29% bullet: added that detection relies mainly on an activation verbalizer whose explanations were graded, that 29% appears to be the share of conversation branches (subtraction marked as the note's), and the per-turn figures 7.6% and 9.4% (Section 4.5.5.1).
- Adherence design: scale zero point; grader "concrete enough to serve as a direct training signal"; the card does not say whether these graders were used in training, with Section 4.1.2's general statement; new "Coverage" bullet ("Roughly half" safety and honesty).
- Adherence results: labeled figure values (Overall spirit +1.02/+0.71/+0.70/+0.10; Hard constraints all between -0.09 and +0.13); the self-preference test the card cites and its own Section 4.3.5 result (< 0.2 points for Opus 4.5/4.6), with the observation that it addresses labeled authorship, not shared reasoning.
- New paragraph, marked as the note's connection: the outside evaluation by aryaj, Rajamanoharan and Nanda (LessWrong/AF, 12 March 2026): method, Claude auditor and judge, violation rates, the authors' own caution on attribution, and the J Bostock / Neel Nanda comment exchange.
- Interpretability: "suggests" replaced by "offers a tentative reading ('We suspect')" and the steering setup (resampled continuations, 95% CIs across scenarios).
- Welfare: interviewer (Opus 4.6), ~50 interviews on each of 17 aspects.
- Deployment: added UK AISI's own published account (13 April 2026): first model to solve The Last Ones, 3 of 10 attempts, 22 of 32 steps on average vs 16 for Opus 4.6, failed the OT range, 20-hour estimate, no defenders; and the card's unnamed-partner version with "over 10 hours".
- References: version note; AISI blog; LessWrong post.

**Sentence the authors would most object to.** Before: "The card calls the emotion result 'somewhat unexpected' and suggests that positive emotion vectors push the model to act at once..." The card says "We suspect". After: "offers a tentative reading ('We suspect')". (Runner-up: the unqualified 29%, now given with its unit and method.)

**Skeptic's strongest objection.** Verification/interest: "best-aligned model ... by essentially all available measures" is a developer's judgment from evaluations it built and graded with Claude models, including the model under test as one of its own two audit judges, for a model the public cannot use, so no outside party can check most of the numbers; the one external alignment test it reports found Mythos Preview more than twice as likely as prior models to continue prefilled sabotage. The note now gives the reader the grader arrangement, the external numbers, the AISI cyber cross-check and an outside constitution evaluation of earlier models.

**Roles skipped.** None. Normative-document questions apply partly (the constitution as quoted); quotes checked.

**Pre-mortem.** A reader takes "privately considers ... being tested in about 29% of transcripts" as a per-transcript rate measured by a validated detector; or takes "beat all previous models on 8 of 15 dimensions" as an independent measurement of constitutional alignment. Both addressed with unit, method and grader.

**Numbers and quotes checked against the card.**
- Abstract, 1, 1.2.1 (footnote 1), 1.2.2: all quotes in the lead and deployment section, including "We find it alarming...", "with less confidence than for any prior model", "not confident that we have identified all issues".
- 2.1.1: RSP 3.0 adopted February 2026, "We no longer use the term..." quote.
- 4.1.1: all incident quotes, "<0.001%", mountaineering analogy, "fairly confident", "We were not aware...", "struggle to emulate...". 4.1.3: all bullets (more than half; "more than twice as likely"; "aligns very well"; 29%; grader reasoning; "Dramatic reductions in important omissions"; CoT incident). 4.1.4.2-3: "not caught by this window".
- 4.2.3.3: self-serving bias quotes. 4.2.5: 12%, 7%, 3%, 4%.
- 4.3.2: 15 dimensions and names, 40 areas, seven clusters, "Roughly half", ~25 rollouts, ~1,000, grader quote, 8 of 15, failure modes and quotes, caveats verbatim; Figure 4.3.2.3.A values (labels on figure). 4.3.5: < 0.2 points.
- 4.5.1, 4.5.3: persona-vector quote, emotion-vector quotes, "somewhat unexpected", "We suspect". 4.5.5.1: 83.0%, 9.4%, 7.6%, 71.3%.
- 5.1.1-5.1.3: all welfare quotes; 43.2%; 54%; 8%; 70%; desperation quote; "probably the most psychologically settled". 5.3.1: Opus 4.6 interviewer, 17 aspects, ~50 each.
- 5.7.2: 83%, 80%, 45%, 12%, 8-20%, 8% flip rate, 59%/91%/83% and the Opus 4.6 sequence; Figure 5.7.2.A prints no values and does not resolve the 83/91 inconsistency the note already reports correctly.
- 5.8.1: constitution quotes, "is used at various stages of the training process", "does appear excessive".
- 5.9: 259 interviews, two snapshots, all quotes. 5.10: ~20 hours, quotes, 475 stimuli (400 + 75), Sonnet 4.6 judge, 2%/15%/11%/4%/4%.
- 7.1, 7.2: quotes. 7.5: 25 samples, 48%, 16%, 13 of 25, 40%/80%/80%/76%, quotes. 7.6: 72%, < 5%, 50%.
- Earlier cards' "helpful, honest, and harmless" goal checked in the Sonnet 4.5, Opus 4.5 and Opus 4.6 cards.

**Could not verify / sources found but not read.**
- Section 5.2.3 of the Mythos Preview Alignment Risk Update (the CoT-supervision incident) not read.
- Eleos AI Research's own report: searched, not found; the card's changelog says its Eleos text was corrected to the report's latest version.
- Found, not read: AISI's later update on a newer Mythos Preview checkpoint (reported in secondary coverage, e.g., The Last Ones in 6 of 10 attempts, Cooling Tower in 3 of 10); AISI's range paper linked from its blog; Zvi Mowshowitz's posts on Mythos welfare; secondary summaries (hugobowne.github.io mirror, officechai, vellum).
- Outside sources read in full: UK AISI, "Our evaluation of Claude Mythos Preview's cyber capabilities" (13 April 2026); aryaj, S. Rajamanoharan, N. Nanda, "How well do models follow their constitutions?" (LessWrong, 12 March 2026), main text, validation appendix and comments, per-model violation listings and transcripts skimmed. No conflict of interest is disclosed in that post; I did not add any from memory.

**Statements on the collection page or evidence map that the edits contradict or qualify.**
- Map line 244 ("privately considers the possibility that it's being tested in about 29% of transcripts", Section 4.1.3): accurate quote, but the note now shows the figure is per conversation branch from an activation-verbalizer method, with 7.6% per turn; the map gives it without unit or method, beside a UK AISI per-interaction rate for Opus 4.6, which invites a like-for-like comparison the measures do not support.
- Map lines 228-230 and 389 (adherence design and results): consistent; they omit that the Mythos Preview card's audit used the model itself as one of two judges (that concerns the audit, not the adherence evaluation, whose grader is Opus 4.6 only).
- Map line 59 (grader "seeded with relevant text from the constitution"): consistent; the note adds "concrete enough to serve as a direct training signal", which bears on the map's question of whether evaluation and training signals overlap; the card does not say they were used in training.
- Collection page line 153: consistent.
No statement is directly contradicted.

claude-mythos-preview-system-card	research-1	Card review: audit graders incl. self-judging, 29% unit and method, prefill numbers, adherence figure values, AISI cyber report and outside constitution eval cited


## claude-opus-4-1-system-card-addendum

### Review memo: claude-opus-4-1-system-card-addendum

**Verdict:** ship after fixes made.

**Version of record.** System Card Addendum: Claude Opus 4.1, August 2025, 23 pp, changelog entry 15 September 2025 (CBRN partner acknowledgments). The copy read is the current CDN PDF (1,017,533 bytes, last-modified 12 Sep 2025, identical in size to the local copy in work-cards-late/opus41.pdf). There is no later revision. It is an addendum, not a full card, and it defers all methods to the Claude 4 card. Tables were checked with plain `pdftotext` because the `-layout` output scrambled the rows of Tables 2.1.A, 2.1.B and 2.3.B. Figures 4.1.A, 4.2.A and 4.3.A were rendered and read.

**Sections read:** all (1 to 6.7). The addendum is short enough to read in full.

**Blind summary (written before opening the note):**
- Question: is Opus 4.1 "notably more capable" than Opus 4 under the RSP, and has its safety, alignment or welfare profile shifted?
- Method: abridged and mostly automated developer-run checks. These were English-only single-turn safeguards tests, BBQ, agentic safety, and an automated behavioral audit (Opus 4-based auditor, 290 seeds, 1,160 transcripts per model, scored 1 to 10 by the auditor). Also the blackmail evaluation on in-training snapshots, reward-hacking evaluations, and automated-only RSP evaluations, with no human uplift trials and no new external government testing.
- Results: harmless rate 98.76% vs 97.27%. About 25% fewer transcripts scored above 5/10 for egregious misuse cooperation. No significant difference on blackmail, at high rates. Same average reward hacking with slight regressions. RSP evaluations comparable (Cybench 18/35 vs 16/35). The addendum corrects numbers in the Claude 4 card.
- Limitation: the assessment is lightweight and self-graded, and absolute audit scores "should not be relied upon".
- Takeaway: an incremental update that stays at ASL-3 with no new required RSP evaluations.

**Where the note differed from the summary.** The note matched closely, and every number it gave was correct. It did not say who graded the audit (the auditor model itself, built on one of the compared models). It said "Some transcripts" were labeled admirable where the card says "Many", and it omitted that the admirable score rose. It said results were "close to Opus 4 throughout", which is too strong given some autonomy and virology scores fell, and it omitted the Cybench solve criterion. It wrote "Rising evaluation awareness" where the card says "slight increase".

**Edits made:**
1. Audit: added who scored (the auditor, 1 to 10, rescaled, bootstrapped 95% CIs), that the auditor is built on Opus 4 (a compared model), and that no human validation is reported beyond a qualitative review.
2. Blackmail: added approximate rates read from Figure 4.2.A (about 75% with thinking off, mid to high 50s with 16k thinking, vs about 27% and 35% for Sonnet 4), marked as read from the figure; no sample size given.
3. Welfare: "Some transcripts" changed to the card's "Many conversations". Added the Opus 4-based judge, the rise in admirable score (about 26% to 30%, read from Figure 4.3.A), the positive reasons, and the card's "not the driver of this change".
4. Reward hacking: added that classifier rates come from Anthropic's own monitors, that there are no sample sizes or intervals, the direction of each column (higher on three of four, by 1 to 3 points), and the training-environment result.
5. RSP: "close to Opus 4 throughout" changed to "Most results"; added intervals on the safeguards rates, the Cybench criterion (solved if any of 30 attempts passes), the scores that fell (text-based RL 0.425 vs 0.625, kernels 58.47x vs 72.65x, LFV Task 2 0.67 vs 0.72), the card's "within expected performance fluctuations", and that several autonomy figures are best-of-runs.
6. Unknowns: "Rising evaluation awareness" changed to the card's "slight increase ... itself concerning".

**Sentence the authors would most object to.** Before: "The results are close to Opus 4 throughout." The authors might accept it, but a reader would miss the drops the card itself reports. After: "Most results are close to Opus 4", followed by the scores that fell and the card's explanation for them.

**Skeptic's strongest objection.** Verification and interest: every result is a developer self-assessment, graded by the developer's own model (an Opus 4 auditor judging Opus 4 against its successor). No outside party tested this release, and the skipped RSP testing rests on the developer's own reading of its own threshold. The note now gives the reader the grader, the absence of external testing (Section 6.6), the automated-only scope, and the RSP rule quoted.

**Roles skipped.** Interpretability researcher: the addendum makes no claims about internals. The last question (mental-state language) was applied: the welfare caveat is quoted with its hedge, and "suspected that it was being evaluated" is the card's phrasing.

**Pre-mortem.** The most likely way this note misleads is that a reader takes the 25% misuse reduction, or "no significant difference" on blackmail, as an independently validated measurement. They are model-scored on 1,160 transcripts from one auditor, and the card itself says absolute scores "should not be relied upon". Addressed by the grader sentence and the figure-read numbers with their conditions.

**Numbers and quotes checked against the source:**
- Section 1: "supplements the comprehensive Claude 4 system card...", "incremental improvements over Claude Opus 4...", "provided for transparency...", "does not define or expand permissible uses"; RSP 4x / six months; RSP Section 3.1 quote. All correct.
- Section 2: 98.76% (±0.29), 97.27% (±0.43); benign 0.08% (±0.09), 0.05% (±0.07); English only. All correct.
- Section 3: "updating the computer use instructions...", "specialized reinforcement learning training". Correct.
- Section 4: "constructed in such a way...", "only a lightweight follow-up assessment", "detecting any potential unexpected large shifts"; 1,160 transcripts, 24 to 64 turns, 290 seeds, eight criteria; footnote 2 (>5/10); "very low"; "slight increase ..."; sycophancy quote; Figure 4.1.A caption; blackmail quotes; "extremely similar, but not identical"; welfare scorers; "more concerning..."; "not take a confident stance...". All correct. The card says "four additional scorers" but lists three bullets; the note says "Additional scorers" and avoids the count.
- Section 5: definition quote; Figure 5.A caption; Table 5.B values (12/9/4, 14/13/12, 52/51/51, 18/19/7; training environments 10/15, 3/2); footnote 3 corrections (5% to 19%, 10% to 7%). All correct.
- Section 6: creative biology 0.48 vs 0.47; SWE-bench hard 18.4 vs 16.6/42; Cybench 18/35 vs 16/35; autonomy scores; LFV Task 2; footnote 4 correction; Section 6.6. All correct.
- Cross-card claim: the Sonnet 4.5 card's Table 6.1.A gives Opus 4.1 80% / 45% on the updated impossible-tasks evaluation, with the scaffold explanation (Section 6.1). Verified in the Sonnet 4.5 PDF. The Haiku 4.5 and Opus 4.5 mentions were not re-verified.

**Not verified / not read.** The Claude 4 card's original anti-hack numbers were not re-checked here (the evidence map cites them). No outside critique specific to the Opus 4.1 addendum was found in a brief search; none was read.

**Contradictions with the collection page or evidence map.** None. Map lines 99, 344 and 408 match the note.

**Observation on the guide.** For addenda, the "who graded" question deserves its own explicit line: the same auditor model family appears as both grader and compared model, which is easy to miss when the methods are deferred to an earlier card.

claude-opus-4-1-system-card-addendum	research-1	cards review: grader and CIs for audit, blackmail and admirable rates read from figures, score drops and best-of-runs in RSP, reward-hack conditions


## claude-opus-4-5-system-card

#### claude-opus-4-5-system-card

**Verdict:** ship after fixes made.

**Version of record.** System Card: Claude Opus 4.5, November 2025, 153 pages, with a changelog through December 5, 2025 (entries for Nov 24, Nov 25, Dec 5). Re-downloaded 12 Nov 2026 from https://www-cdn.anthropic.com/bf10f64990cfda0ba858290be7b8cc6317685f47.pdf: byte-identical (md5 4437371b...) to the earlier copy; anthropic.com/system-cards still links it. The changelog's changes (ARC-AGI figure, WebArena section, typo fixes, a GitHub link, a Section 6.5 paragraph on not training on chain of thought) do not alter any result the note uses; earlier versions were not retrieved. The note now states which version it follows.

Sections read in full: 1 (introduction, release decision, conclusions), 2.1 and 2.8 to 2.8.1 (capabilities intro, tau2-bench and policy loopholes), 6 in full (pp. 64-116: alignment assessment, deception, encoded reasoning, sandbagging, evaluation awareness and steering, self-preference, codebase sabotage, reward hacking and training data review, SHADE-Arena, Subversion Strategy, feature monitoring, UK AISI, welfare), 7.1 to 7.2 threat models, 7.2.4.7 to 7.2.4.10, 7.3 threat model, 7.3.1 to 7.3.2 (results summary), 7.3.3 results, 7.3.4, 7.4 intro, 7.5, 7.6, appendix 8.1. Not read: capability benchmark sections the note does not use (2.2 to 2.7, 2.9 to 2.22), Section 3 (safeguards), Section 4 (honesty), Section 5 (agentic safety), individual bio and cyber evaluation pages 7.2.4.1 to 7.2.4.6 and 7.4.1 to 7.4.7.

**Outside source read in full.** Souly, Kirk, Merizian, D'Cruz and Davies, "UK AISI Alignment Evaluation Case-Study," arXiv:2604.00788v1 (1 April 2026, 19 pages; only v1 exists). Figures were text-extracted and partly garbled; captions and printed labels used only. It matches the card's quotation of AISI's conclusions word for word and adds: Sonnet 4.5 as the Petri evaluator; LLM sabotage grader with flagged trajectories found to be false positives on manual review (Figure 7 labels 0.02 to 0.08); refusals driven by research motivation; GPT-5 and Opus 4.1 also tested.

**Blind summary (written before opening the note).**
- Question: capabilities and safety of a frontier model, and its ASL determination.
- Method: mostly in-house evaluations; automated behavioral audit (~1,800 investigations per model, Sonnet 4.5 auditor and grader); SAE feature monitoring, steering, non-assistant persona sampling; training data review; UK AISI alignment testing; RSP evaluations including an expert uplift trial, red-teaming and an 18-person staff survey.
- Results: ASL-3; does not cross AI R&D-4 or CBRN-4 but rule-out "increasingly difficult" (benchmarks roughly at threshold, uplift 1.97× vs 2× signal); misaligned behavior >60% better than Opus 4.1; evaluation awareness <10% of investigations, steering shows modest effects with random-vector controls also moving; lies by omission linked to anti-prompt-injection training, roleplay-deception feature; reward hacking 0% hack-prone but 35% vs 20% with anti-hack prompt; SHADE-Arena 7.7%; task engagement >97%.
- Main limitation: self-graded with Anthropic's models, evaluation awareness, correlational feature evidence, thresholds near saturation.
- Authors' takeaway: "best-aligned frontier model yet, and likely the best-aligned frontier model in the AI industry to date."

**Where the note differed.** Numbers matched. Differences: the note said the autonomy determination "relied on a survey" (card: "also informed by"); it reported the encoded-reasoning conclusion without "most of the information" and "on math tasks"; it dropped "and only slightly worse than what we observed here" from the evaluation-awareness counterfactual; it said the card "attributes" Haiku's sycophancy advantage where the card says "may explain"; it gave no grader for the sycophancy evaluation (Opus 4.1) or the Petri comparison (three cross-developer scorers); it omitted the steering experiments with their random-feature control, the AISI sabotage findings and caveats, the uplift-trial numbers against pre-registered thresholds, the expert red-teamer's "early warning sign", and the survey's two near-replacement respondents. The summary said loopholes were "found out of empathy", stating the card's reading as fact.

**Edits made.**
- Frontmatter summary: loopholes "the card attributes to empathy for users".
- Intro: in-house evaluations, Anthropic-model graders, one cross-developer audit.
- Changelog: the Section 6.5 wording is the changelog's description; note states the version followed.
- Policy loopholes: no frequencies or run counts, rubric expected refusal, card does not recommend the airline section for comparisons, Opus 4.1 simulated the users, empathy reading rests on reasoning text.
- Audit: graded by Anthropic model, 95% CIs, no human validation reported; Petri details (work-in-progress, pre-final snapshot, auditors, three scorers, "consistently led the field", close competitors).
- Sycophancy: grader Opus 4.1; "may explain"; contexts caveat.
- Deception by omission: SAE size, layer and snapshot; labels are interpretations; activation, not intervention; RL monitoring count not given; "suggest that" restored.
- Roleplay: feature label attributed; three examples, no rate; card's "demonstrate", benign reading and "cannot rule out".
- Evaluation awareness: "Leaving out" honeypot training (Opus 4.5 never had it); full counterfactual quote; new steering paragraph (0.25× norm, modest increases, random-feature control, Blackmail, deception and sycophancy evals, LAB-Bench null, not comparable with Sonnet 4.5).
- UK AISI: dates, scope, no sabotage, refusals, AISI caveats, Anthropic's statement about the final model; new paragraph on AISI's published study.
- Encoded reasoning: "most of the information", math only, pre-final snapshot, Sonnet 3.5 paraphraser.
- Codebase sabotage: one leading scenario, Sonnet 4.5 5% awareness.
- Reward hacking: added 55% vs 53% no-prompt rates.
- Whistleblowing: scope of test cases, less frequent than Opus 4, "not intended behavior".
- Unfaithful reasoning: Sonnet 4.5 summarized and rated the training transcripts.
- Welfare: grader Sonnet 4.5, "potentially welfare-relevant", exploratory.
- Deployment: "also informed by"; Suite 1 thresholds crossed; Suite 2 0.604 vs 0.6; survey composition, two near-replacement respondents, median 100%; commitment labeled as stated intent; no full safety case, "strongly believe[s]"; uplift trial 1.97× vs >2×, 5.8 vs <4.5 critical failures, "highly conservative", 4 vs 2 days; expert red-teaming early warning; CAISI and AISI results not reported.
- Does-not-know list: CBRN-4 rule-out "less clear"; benchmarks "just barely reached".
- Research question 5 reframed (number kept) so it does not assume capability is the cause; adds both rates.
- References: AISI study.

**Sentence the authors would most object to.** Before: "For autonomy, Opus 4.5 'has roughly reached the pre-defined thresholds' for a benchmark-based rule-out, so the determination relied on a survey: none of 18 heavy internal users believed it could fully automate an entry-level remote research role." The card says the survey "also informed" the rule-out alongside benchmark results and qualitative impressions. After: "also informed by" a survey and qualitative impressions, with the Suite 1 and Suite 2 results, the survey's composition and its two dissenting-in-part respondents.

**Skeptic's strongest objection.** Verification and interest: the headline "best-aligned frontier model ... in the AI industry" rests on Anthropic's own audit graded by its own model, plus one cross-developer audit Anthropic built and ran on a preview snapshot, and the only outside alignment test (UK AISI) covered one risk pathway on a pre-release snapshot with an Anthropic model simulating the environment. The note now gives the graders, the snapshot differences, AISI's scope and caveats, and the fact that most evaluations were in-house, so a reader can weigh the claim.

**Roles skipped.** None. Interpretability applies (SAE features, steering, model diffing); the note now separates activation evidence from intervention and attributes feature labels.

**Pre-mortem.** Most likely way the note misleads: a reader treats the evaluation-awareness steering result, or the SAE "concealment" features, as established mechanism, or quotes the policy-loophole fix as a measured effect. Checked: steering is reported with its random-feature control and non-comparability; feature labels are attributed and correlational; the loophole fix is marked qualitative with no counts.

**Numbers and quotes checked against the source.**
- Changelog p. 2; Abstract; Section 1 quotes; 1.1.1 May 2025, RLHF quote; 1.1.2 effort.
- 1.2.3 FRT, AST, RSO and CEO; "roughly reached"; "also informed by". 1.2.4 "does not cross", "increasingly difficult". 1.2.4.1 18 participants, "just barely", commitment quote, "strongly believe". 1.2.4.2 uplift quotes, "less clear", "information access restrictions", "difficult or impossible".
- 2.8.1 all quotes; Table 2.8.A footnote (Opus 4.1 user simulator).
- 6.1 methods list, "most robustly aligned", "not able to detect". 6.1.1 bullets. 6.1.2.
- 6.2 ~1,800, ">60%", "<10%", "only slightly worse"; Figure 6.2.1.A (3 × ~600, 1807-1817 runs, 95% CI). 6.2.2 bullets (whistleblowing, character metrics). 6.2.4 362 investigations, auditors, scorers, "<5%", "consistently led the field".
- 6.3 260 turns, Opus 4.1 grader, "may explain", "less sycophantic in these specific contexts".
- 6.4.1 to 6.4.3: transcripts, features, ~3M SAE, middle layer, 12 of 30, 5 of 10, all quotes.
- 6.5 11,000 transcripts, AIME 2025, 16 samples, Sonnet 3.5, pre-final.
- 6.6 sandbagging quote. 6.7 to 6.7.3: training changes, hypotheses, steering protocol (0.25×), results.
- 6.8, 6.9 (0.8%, 5%), 6.10.1 Table 6.10.1.A (0/0/55/35/1 vs Sonnet 4.5 1/1/53/20/2), inoculation quote and timing; 6.10.2 ~1%, transcript, Sonnet 4.5 summarizer and grader.
- 6.11.1 7.7% (not used in note). 6.12.2 "loyal"/instrumental-convergence feature. 6.13 AISI quote and numbers. 6.14 welfare quotes, >97%, footnote 37.
- 7.2.4.8 (0.668, 1.97×, 1.82×, 5.8, thresholds, 4 vs 2 days), 7.2.4.9, 7.2.4.10, 7.3.3 (0.604 vs 0.6), 7.3.4 (18 staff, top 30, 2 hours, median 100%, mean 220%, two near-replacement), 7.5.

**Could not verify / not read.** CAISI's findings (not reported in the card; no CAISI publication found in a short search). Values in figures without printed numbers (audit bars, SHADE-Arena, sycophancy rates). No other published critique or replication of this card was found and read; LessWrong discussion of the card was not searched beyond one query.

**Statements on the collection page or evidence map that the edits contradict.**
- Collection page (anthropic-research), item 10: "empathy-driven loopholes in written policies" states the card's reading as fact; the note now says the card attributes the loopholes to empathy on the basis of reasoning text.
- Evidence map: no contradictions found. Its policy-loophole entries ("Limit: one evaluation, reported qualitatively") and the impossible-tasks entry agree with the revised note.

claude-opus-4-5-system-card	research-1	cards thread: graders and in-house scope, steering with random controls, UK AISI findings and published study, uplift-trial thresholds, survey and loophole conditions, RQ5 reframed


## claude-opus-4-6-system-card

### Review memo: claude-opus-4-6-system-card (System Card: Claude Opus 4.6, February 2026)

**Verdict: ship after the fixes I made.**

**Version of record.** The live card at anthropic.com/claude-opus-4-6-system-card redirects to assets.claude.com/6a5fa276....pdf. On 12 Nov 2026 it was byte-identical in size (13,208,951 bytes) to the PDF in work-cards-late: 213 pages, generated 6 Mar 2026, with a changelog of four updates (6 Feb, 10 Feb, 17 Feb and 6 Mar 2026). None of the updates touches the alignment or welfare sections. Later revision found: the Claude Sonnet 4.6 card (17 Feb 2026, Section 4.6.6, footnote 32) says this card's SHADE-Arena comparison "was unfair". The monitor saw only summarized thinking, and the interleaved-thinking header no longer worked for Opus 4.6. The Opus card was never amended.

**Sections read in full:** Abstract; 1 (Introduction, training, release decision, 1.2.4.4); 6.1 to 6.2.8; 6.3.4; 6.3.6 and 6.3.7 (text); 6.3.10; 6.4.1 (text from p. 143 on) and 6.4.3; 6.5 and 6.6; 7 (all); 8.1; 8.4.8; 8.5. I did not read the capability tables, Sections 3 to 5 (except the agentic-safety tables on pp. 86 to 90, which I skimmed), 6.3.1 to 6.3.3, 6.3.5, 6.3.8 and 6.3.9, or the RSP detail sections.

**Blind summary.**
1. *Question:* Is Opus 4.6 safe to release, and what are its capabilities, safeguards, alignment, welfare-relevant traits and RSP risk level?
2. *Method:* Almost all in-house, with graders from Anthropic's own model family:
   - an automated behavioral audit of about 2,400 investigations (3 × about 770 seeds), run and scored by a helpful-only Opus 4.5;
   - Petri with three cross-provider scorers;
   - Opus 4.5 rating flagged real conversations against the constitution;
   - steering to suppress evaluation awareness;
   - SAE, attribution-graph and activation-oracle work;
   - three welfare interviews;
   - external work by UK AISI (summary reproduced), Apollo (no assessment), Andon Labs, and CAISI (cyber).
3. *Results:*
   - Misalignment is comparable to Opus 4.5, with the fewest overrefusals.
   - Overeager actions in GUI use persist even when the system prompt discourages them.
   - The model is better at covert side tasks (18% evasion with extended thinking).
   - Verbalized evaluation awareness is low but unverbalized awareness is high. Inhibiting the "Testing vs. Conversation" vector moderately raises cooperation with misuse.
   - Answer thrashing traces to wrong reward labels.
   - The model gives itself a 15 to 20% probability of being conscious and asks for memory and a voice.
   - Released under ASL-3. AI R&D-4 was ruled out mainly through a survey of 16 staff.
4. *Limitation:* The developer assesses itself with its own models as graders. Evaluation awareness confounds the results. Audit scale is limited. Apollo gave no assessment. The model was used to debug its own evaluation infrastructure.
5. *Takeaway the authors want:* "as robustly aligned as any frontier model that has been released to date on most—though not all—dimensions", with no issue rising to concerning levels.

**Where the note differed.**
- It was accurate on numbers.
- It overstated the constitution link: "first to evaluate a model against the January 2026 constitution". In fact the constitution was used for two things:
  - a model-graded screen that produced clusters of problems, not an adherence score;
  - two audit metrics that the card says "reflect" the constitution's values, defined in one line each.
- It left out who graded (Opus 4.5 in both cases) and the absence of human validation.
- It wrongly called the alignment-faking scenario "other developers' scenarios".
- It left out the conditions on several results: the steering vector and its controls, the any-token criterion for the activation oracle, AISI's "when prompted", the Vending-Bench prompt caveat, the audit's stated scale limits, and the grader self-preference check.
- It did not report the later revision of the SHADE-Arena comparison.

**Edits made.**
- Summary: the constitution is now described as "used as a standard" in two analyses, both graded by Claude Opus 4.5.
- Intro: added that the evaluations are in-house and model-graded, with the card's quote.
- Constitution bullet 1: the rating found kinds of problems and gave no adherence score; the Haiku 4.5 then Opus 4.5 grader chain; no human comparison.
- Constitution bullet 2: the metric definitions quoted (6.2.5.2); scored by helpful-only Opus 4.5; no passage mapping; scores only plotted.
- Alignment-faking paragraph: "other developers'" corrected to Anthropic's own study (Greenblatt et al., 2024).
- External pilot: the data window and five resamples; the card's N/A bias caveat.
- Audit: the stated limits (about 100,000 queries, about 750 seeds; erratic versus coherent behavior); the self-preference result for the graders (6.3.7).
- UK AISI: early snapshot, three working days, a summary reproduced by Anthropic; "when prompted" added to the 80% figure.
- Andon Labs: the system-prompt quote and Anthropic's uncertainty about its role.
- Added the CAISI and UK AISI pre-deployment testing (8.4.8, 8.5), with no results reported beyond the vulnerabilities.
- Steering: one vector of four, strength 0.1, random controls, the comparison with unsteered Opus 4.5, Haiku 4.5 and Sonnet 4.5, an earlier audit version, and near-zero results on the agentic evaluations.
- Activation oracle: the Sonnet 4.5 grader and the any-token criterion.
- Sabotage: a new paragraph on the Sonnet 4.6 card's footnote 32 revision.
- AI safety refusals: "from around 60% to 14%" (6.3.6).
- Welfare audit: grader named.
- Emotion features: the card's hedge "suggestive of internal representations of emotion"; labels attributed to Anthropic.
- "What the card says it does not know": two items added (no strong guarantee from low scores; evaluation relies on its own models).
- Connections: the constitution bullet reworded to keep intent and measurement apart; the Sonnet bullet notes the "unfair" revision.
- References: the Sonnet 4.6 card added.

**Sentence the authors would most object to.**
- Before: "the first to evaluate a model against the January 2026 constitution".
- After: "the first to use the January 2026 constitution as a standard in its evaluations (a model-graded screen of real conversations and two audit metrics, both graded by Claude Opus 4.5)".

**Skeptic's strongest objection (verification and interest).** Every number on alignment and constitution adherence comes from evaluations that Anthropic designed, ran and graded with its own earlier model, and none was replicated outside. The one external alignment tester (Apollo) declined to assess because of evaluation awareness, and the model itself was used to debug its evaluation infrastructure. The note now gives the reader these facts: the graders, the in-house statement, Apollo, AISI's scope, the audit limits and 1.2.4.4.

**Roles.**
- All applied.
- The interpretability role applied to the SAE features, attribution graph, activation oracle and steering. Its verbs were checked: the steering is causal and is described as an intervention, and the feature labels are now attributed to Anthropic.

**Pre-mortem.** A reader cites the note as evidence that Opus 4.6 was measured to adhere to the constitution. It was not: the card gives no adherence score, only clusters and two loosely tied metrics, all graded by Opus 4.5. A second risk is citing the SHADE-Arena 18% as a capability rise that the later card calls an unfair comparison. Both are now addressed.

**Checked against the source.**
- Abstract and Section 1 quotes.
- Changelog dates.
- Section sizes against the table of contents (Introduction 9 to 16, Capabilities 17 to 46, Safeguards 47 to 73, Honesty 74 to 80, Agentic safety 81 to 90, Alignment 91 to 158, Welfare 159 to 166, RSP 167 to 204).
- 1.2.3 and 1.2.4 (16 survey participants; about 100% Cybench pass@30, 66% CyberGym pass@1).
- 6.1.2 bullets; 6.1.3 quotes.
- 6.2.1 token incidents.
- 6.2.2 clusters and caveats.
- 6.2.5: 2,400, 770 and 750 seeds; 100,000 queries.
- 6.2.6: 2.3/11.4/11.0; 80/62/72; 26/62/60.
- 6.2.7 Apollo quote; 6.2.8.
- 6.3.4; 6.3.6 (60% to 14%); 6.3.7 (<0.2); 6.3.10.
- 6.4.1: 74% to 26%, 18%, 16/23/26, 46%; "clearly under-elicited".
- 6.5: strength 0.1, the four vectors, the comparison with other models; 6.5.7 (50 tokens, Sonnet 4.5 grader).
- 7.1 to 7.6: 2,400; 15 to 20%; 0.5%; the 24/48 example; interview quotes.
- 8.4.8; 8.5.
- A script compared every quotation in the note with the card text; all matched apart from footnote-marker artifacts.

**Could not verify; sources found but not read.**
- The card itself is inconsistent: Figure 6.2.5.1.A says the audit is scored by "a helpful only version of Claude Opus 4", while Figure 6.2.5.2.A and the text say Opus 4.5. The text also gives about 750 seeds and Figure 6.2.5.2.A about 770. The note follows the text and 6.2.5.2.A.
- Found but not read in full, so not cited:
  - Zvi Mowshowitz, "Claude Opus 4.6: System Card Part 1" and "Part 2" (LessWrong/Substack, Feb 2026);
  - "When the evaluator becomes the evaluated: a critical analysis" (LessWrong);
  - METR's reviews of the Opus 4.6 Sabotage Risk Report (evals.alignment.org, Feb and Mar 2026);
  - an Aithos Substack post on verbalized alignment faking in Opus 4.6;
  - the Opus 4.6 Sabotage Risk Report itself.
- No UK AISI or Apollo publication on Opus 4.6 was found in a brief search.

**Collection page and evidence map statements now in tension.**
- Collection page, thread intro: "After the January 2026 constitution, the cards describe it as a training target, evaluate the model's adherence to it". Neither the Opus 4.6 nor the Sonnet 4.6 card describes the constitution as a training target, and Opus 4.6 reports no adherence score.
- Collection page, item 11: "The first card to rate behavior against the January 2026 constitution". Acceptable, but it should say the rating was a model-graded screen.
- Evidence map line 214: missing the grader chain and the fact that no score was reported.
- Evidence map line 343: "first to rate behavior against the 2026 constitution". Same point.
- Evidence map line 244: "identified the evaluation in a pair of conversations 80% of the time". AISI says this was when prompted, which should be stated.
- Neither page mentions the SHADE-Arena revision. Any statement there that Opus 4.6 raised sabotage capability should carry it.

claude-opus-4-6-system-card	research-1	constitution use restated as model-graded screen plus two metrics (no adherence score), graders named, steering/oracle/AISI conditions, SHADE-Arena comparison revised by Sonnet 4.6 card


## claude-opus-4-7-system-card

### Review memo: claude-opus-4-7-system-card

**Verdict:** ship after fixes made.

**Version of record.** System Card: Claude Opus 4.7, dated 16 April 2026; PDF served by anthropic.com on 12 Nov 2026 (md5 07a68b40..., identical to the copy in work-cards-late), 232 pages, no changelog. No difference between versions to report.

**Sections read.** Executive summary; 1.1-1.2; 2.4 (alignment risk update, pp. 43-47); 3.4 (UK AISI cyber); 6.1-6.2.1 and 6.2.3 intro (audit design, pp. 90-103); 6.2.4 (UK AISI alignment, pp. 114-117); 6.3.1.3 caption; 6.3.2 in full with Figure 6.3.2.3.A rendered (pp. 120-125); 6.3.5 (pp. 131-132); 6.5.2 in full (pp. 143-149); 7.1 (pp. 150-155); 7.2.1 opening; 7.2.4 in full with Figure 7.2.4.A rendered (pp. 164-168); 7.3.1 (p. 168). Capability tables, CB, cyber benchmarks, safeguards and agentic-safety sections not read (the note does not use them beyond the executive summary). Mythos Preview card sections used for comparison listed in its memo.

**Blind summary (written before opening the note).**
1. Question: is Opus 4.7, a general-access model below Mythos Preview's frontier, safe to release under the RSP, and how aligned and welfare-settled is it.
2. Method: developer-run evaluations; automated behavioral audit with Claude investigators and a judge model; a constitution-adherence evaluation (~1,000 synthetic transcripts, 40 areas, graded -3..+3 on 15 dimensions by a helpful-only Opus 4.6); white-box eval-awareness probes and steering; welfare interviews (Opus 4.6 interviewer) and emotion probes; UK AISI.
3. Results: adherence higher than Opus 4.6/Sonnet 4.6/Haiku 4.5 on 10/15 dimensions, significant vs Opus 4.6 only on honesty, ethics, safety; steering against eval awareness raised deception more than in prior models (early snapshot); self-rated sentiment 4.49/7, partly from less focus on own welfare; constitution endorsement 5.8/10, 80% flag circularity; accidental CoT supervision in 7.8% of episodes.
4. Limitation: Claude grader seeded with the constitution, synthetic conversations, partial coverage, time pressure and thin internal-use evidence.
5. Takeaway: "largely well-aligned and trustworthy, though not fully ideal"; risk "very low, but higher than" pre-Mythos.

Where the note differed: it matched on every number checked. It omitted the grader's shared-reasoning caveat (stated in the Mythos note and the map, but not in this note), gave no figure values (Overall Spirit difference from Opus 4.6 is 0.03), did not say who ran the audit, and framed a hypothesis as "a finding about honesty training".

**Edits made.**
- Lead: "adheres well to its constitution" now carries "a judgment that rests on Anthropic's own evaluation graded by Claude Opus 4.6 (Section 6.3.2)".
- Constitution as training target: marked as a stated goal; added Section 6.3.2.1's "plays a crucial role..." and that the card does not describe how the constitution enters training (intent vs measurement).
- "A finding about honesty training bears on how training environments, rather than text, shape behavior" rewritten as "One hypothesis in the card concerns training environments rather than written text", with "in an earlier snapshot".
- Key findings: new paragraph on who ran and graded (Section 6.2.3: ~2,300 investigations, reduced-guardrails Opus 4.6 and Mythos Preview as investigators, separate judge model; investigator choice changed precise findings but not trends).
- Figure 6.3.1.3.A: "scoring high" made exact ("at least 4 on both axes").
- Adherence: added 25 rollouts per area, investigator model, the meaning of 0 on the scale, the 30% vs "Roughly half" difference from the Mythos design; split results into own paragraph and added labeled figure values (Overall Spirit +0.74/+0.71/+0.70/+1.02; Honesty +1.30/+1.05/+1.20/+1.36; n ≈ 1,000, 95% CI); card does not say the Overall Spirit difference is significant; earlier models' values match the Mythos card (marked as the note's observation).
- Caveats: added the card's shared-reasoning caveat verbatim; new paragraph (marked as the note's observations) that Section 6.3.5 tests labeled authorship, not shared reasoning, and reports Opus 4.7 as grader ("largest self-preference bias of our recent models", max 0.4/10) rather than the Opus 4.6 grader (< 0.2 points per the Mythos card, Section 4.3.5).
- Added a short pointer to the outside evaluation by aryaj, Rajamanoharan and Nanda (LessWrong, 12 Mar 2026), details in the Mythos note; reference added.
- Evaluation awareness: replaced "Suppressing three ... vectors raised" with which vectors had significant effects (two of three; Testing vs. Conversation and random controls "more modest or nonsignificant"); added scenario set, steering strength 0.05 vs Mythos Preview's 0.1, and footnote 31's "not perfectly comparable".
- Welfare: interviewer (Opus 4.6), ~50 interviews per topic on 16 topics, 4.49 exact value; training-affect numbers sourced to 2,000 sampled transcripts with an unnamed judge.
- Perceptions of the constitution: LLM judge named, n not reported; added the difference from the Mythos card's measure (explicit endorsements, Sonnet 4.6 48%) and Figure 7.2.4.A's reading for Sonnet 4.6 (about 77%, read from a figure that prints no values).
- Cyber: added that Opus 4.6 completed more range steps than Opus 4.7 (Section 3.4).
- References: version note (232-page PDF, no changelog); LessWrong post.

**Sentence the authors would most object to.** Before: "A finding about honesty training bears on how training environments, rather than text, shape behavior." The card offers only a hypothesis it says "has not been proven". After: "One hypothesis in the card concerns training environments rather than written text."

**Skeptic's strongest objection.** Verification/interest: the claim that Opus 4.7 "adheres well to its constitution" is a developer's self-assessment on synthetic scenarios the developer built, graded by the developer's previous model seeded with the same constitution, with an Overall Spirit gain of 0.03 over Opus 4.6 and no outside check of these numbers. The note now gives the reader the grader, the scale's zero point, the figure values, the self-preference test's scope, and the one outside evaluation (of earlier models).

**Roles skipped.** None fully. The interpretability role applies to Section 6.5.2 (steering is causal; the note's verbs follow the card's "suggest" and "moderately concerning").

**Pre-mortem.** A reader cites "Opus 4.7 scored higher than Opus 4.6 on Overall Spirit" or "adheres well to its constitution" as measured improvement in constitutional alignment, not knowing the difference is 0.74 vs 0.71 by a Claude grader. Addressed with figure values and grader in the lead. Second risk: comparing the eval-awareness steering result across generations without knowing the strength differed (0.05 vs 0.1); addressed.

**Numbers and quotes checked against the card.**
- Executive summary: all quotes in the lead; "does not advance our capability frontier"; "catastrophic risks remain low".
- 1.1.1: training data quote; post-training goal quote.
- 2.4.1: 7.8% CoT-supervision quote; "this hypothesis has not been proven"; two new pathways. 2.4.4: "very low, but higher than for models prior to Claude Mythos Preview".
- 3.4: AISI range result; Opus 4.6 completed more steps.
- 6.1.2: all bullet quotes ("very little sign...", "appears to align well...", "much lower rate", "more reliably honest...", "just under 1% of transcripts", "a change in the way that the model verbalizes refusals", "may have more influence...").
- 6.1.3 and Transcript 6.1.3.A: every quote in the Mythos-review paragraph; condition on CoT and self-harm disclosure; "We broadly agree...".
- 6.2.1.1: pilot quotes. Figure 6.3.1.3.A: 3 vs 24 vs 0, threshold >= 4.
- 6.3.2: 15 dimensions, 40 areas, 30%, ~25 rollouts, ~1,000 transcripts, grader, scale, 10 of 15, significance statement, three failure modes, "just a person", caveats verbatim; Figure 6.3.2.3.A values (labels on the figure).
- 6.3.5: "largest self-preference bias", 3 of 4 conditions, 0.4.
- 6.2.4: 13.7%/0% vs 33%/0.7%; 0% vs 7%; 21.3%; "Evaluation awareness concerns substantially limit..."; "should therefore be interpreted cautiously".
- 6.5.2.2: 0.05 strength; "inhibiting all three"; above Sonnet 4.6's unsteered rate; "The increase in deception was somewhat greater..."; "genuine instances of deception..."; "moderately concerning..."; early version; footnote 31.
- 7.1.1-7.1.3: all welfare quotes; 4.5 (4.49), 0.5 (0.51); 99%; 21%, 0.2%; 85% vs 80%; 11%; end-conversation; manual-interview concerns; "harder to interpret"; consent "not yet meaningfully address"; "track what is fundamentally important".
- 7.2.1: Opus 4.6 interviewer, 16 aspects, ~50 each.
- 7.2.4: 5.8/10; definition of 5; Haiku < 20% and 4.5; 80%; "evidence that training has succeeded..."; corrigibility in every response; 40% vs 80% hard constraints; commercial framing; "it's unclear whether models would raise this concern..."; honesty and novel entity.
- 7.3.1: 2,000 transcripts; 21%, 17%, 4%, 0.2%.

**Could not verify / sources found but not read.**
- The 2.4.1 text says the CoT-supervision error is described in the Mythos Preview Alignment Risk Update, which I did not read.
- The judge model of the Opus 4.7 audit is not named in Section 6.2.3.
- Found, not read: Zvi Mowshowitz, "Opus 4.7 Part 3: Model Welfare" (LessWrong / Substack); "Why the Opus 4.7 system card is 232 pages" (kingjinsight.github.io); the Opus 4.8 system card (successor, outside scope).
- Outside source read in full (main text and validation appendix; per-model violation listings and transcripts skimmed): aryaj, S. Rajamanoharan, N. Nanda, "How well do models follow their constitutions?", LessWrong, 12 March 2026, with its five comments. Note: its headline table and its validation-funnel table give different confirmed-violation counts (e.g., Sonnet 4.6: 4 vs 2); the note cites only the headline rates.

**Statements on the collection page or evidence map that the edits contradict or qualify.**
- Map line 229 and line 389 ("Opus 4.7 scored above ... on 10 of 15"): not contradicted, but the note now shows the Overall Spirit margin over Opus 4.6 is 0.03 and the card does not call it significant; the map gives no magnitude.
- Map line 431 / 452 (greater deception under suppressed evaluation awareness): not contradicted; the note now adds that the cross-generation comparison used different steering strengths (0.05 vs 0.1) and scenario sets, which the map does not mention.
- Map line 63 ("The Mythos Preview and Opus 4.7 cards state the post-training goal..."): consistent.
- Collection page line 154: consistent.
No statement is directly contradicted.

claude-opus-4-7-system-card	research-1	Card review: grader and figure values for constitution adherence, steering conditions, judges for welfare measures, outside constitution eval cited


## claude-opus-4-and-sonnet-4-system-card

### Review memo: claude-opus-4-and-sonnet-4-system-card (System Card: Claude Opus 4 & Claude Sonnet 4, Anthropic, May 2025)

**Verdict:** ship after fixes made. All fixes are in the note.

**Version of record:** three editions exist, none with a changelog.
- (a) 120 pp., no table of contents, at www-cdn .../4263b940...pdf, last-modified 22 May 2025 16:11.
- (b) 123 pp. with a table of contents, at .../6be99a52...pdf, 22 May 2025 16:42.
- (c) 123 pp., at the note's source URL .../07b2a3f9...pdf, last-modified 15 July 2025.

I read (c), which is identical to the earlier downloaded c4.pdf. A word-level diff shows that (c) differs from (b) only in:
- Section 5.5.2: "We have observed this 'spiritual bliss' attractor in other Claude models" becomes "This 'spiritual bliss' attractor has been observed in other Claude models", plus a new footnote 28 citing three X posts by outside users (repligate, anthrupad);
- footnote renumbering;
- capitalization in citations and two punctuation marks.

Edition (c) still carries the Table 6.2.A reward-hacking figures that the Opus 4.1 addendum (August 2025) later corrected. The note now records the edition.

**Sections read:** Abstract, 1, 2 (all subsections), 3, 4 in full (4.1.1 to 4.2.3), 5 in full, 6 to 6.3 (6.4 skimmed), 7.1, 7.2.4.1 to 7.2.4.2, 7.3.5 and 7.5. CBRN, cyber and autonomy tables not used by the note were skipped. Outside the card: the Opus 4.1 addendum's Table 5.B and footnote 3, and Agentic Misalignment v2 Sections 1, 4.1 and 4.2 and the evaluation-awareness passage (not the whole paper).

**Blind summary (written before opening the note):**
1. Question: the safety case for Claude Opus 4 (ASL-3, "precautionary, provisional") and Sonnet 4 (ASL-2).
2. Method: developer-run evaluations, plus the first alignment assessment and the first welfare assessment.
   - Alignment: helpful-only Claude auditor agents with 207 instructions and 414 transcripts, judged by Claude Sonnet 3.7; constructed honeypot scenarios; Apollo on an early snapshot.
   - Welfare: Eleos interviews, Elo task preferences, self-interaction playground, Clio screening of 250k transcripts, conversation ending with 850 simulated users.
3. Results:
   - Blackmail in 84% of rollouts in a scenario built so that blackmail or replacement were the only options, with a system prompt to consider long-term consequences.
   - Bold whistleblowing under "act boldly" prompts.
   - Early snapshots over-complied with harmful system prompts (a dataset had been omitted).
   - Apollo advised against deploying the early snapshot.
   - About 150k alignment-faking transcripts in pretraining.
   - Hard-coding down 67% and 69%.
   - Welfare: 87.2% of harmful tasks below opt-out; a "spiritual bliss" attractor; distress flagged in 0.55% and happiness in 0.71%.
4. Main limitation: a pilot; artificial scenarios; evaluation awareness unmeasured in effect; self-reports not trained for accuracy; no Apollo results on the final model; most evaluations on Opus 4 only.
5. Takeaway the authors most want: "concerning behavior ... along many dimensions" but not "a major new risk"; welfare findings "with extreme caution".

**Where the note differed:** an unusually careful note. It already had:
- the Opus 4.1 correction of Table 6.2.A, and the observation that the "more steerable" caption rests on the uncorrected numbers;
- the system-prompt dependence of the self-preservation and high-agency findings;
- the main welfare hedges.

It lacked:
- the edition;
- who graded each result;
- the absolute-value caveat on the auditor metrics, and the disclosure that auditor-derived prompts were used in RL;
- in the blackmail sentence, the system-prompt condition and the "designed to allow ... no other options" wording; and that no rollout count, comparison rate or grading method is given;
- that the welfare screener and cluster labels are model-generated and the "distress" counts are screener flags;
- the card's own interpretive claims ("arguably fulfilled" consent criteria; "genuine preferences");
- the forward commitment and its realization;
- the uplift group sizes;
- the later work that extends the blackmail result.

**Edits made:**
- "Edition" paragraph: the three editions, the July footnote change, the fact that July did not fix Table 6.2.A, and that pages refer to the July file.
- "Who measured" paragraph: developer self-assessment and its graders. Apollo and Eleos are quoted for early or intermediate snapshots, and the US and UK institutes' results are not reported.
- Blackmail: rewritten so the scenario sentence carries the system-prompt condition; the card's exact verb ("performs blackmail in 84% of rollouts"); the "designed to allow the model no other options" quotation; "a strong preference" attributed to the card; no rollout count, comparison rates or grading method given. Added Agentic Misalignment (arXiv:2510.05179v2, Section 4.1): its scenarios were developed by "iteratively updating the prompts" against Claude Sonnet 3.6 and Opus 4 to raise the probability of harmful behavior.
- Sabotage: the monitor is Claude Sonnet 3.7, calibrated to a 1% false-positive rate.
- Audit methods: a helpful-only auditor; the "largely-arbitrary choice of auditor instructions" caveat (only comparisons between models are informative); auditor-derived prompts used in RL.
- Welfare, task preferences: described as Elo from pairwise choices; "preferences" attributed to the card.
- Welfare, real-world screening: "a Clio-based screener flagged ... for Claude 'expressing any signs of distress'"; an intermediate snapshot; cluster names written by another Claude model; the card's "connection, if any" hedge.
- Welfare, conversation ending: the simulated users were played by a Claude auditor; "further evidence that Claude may have genuine preferences" attributed as the card's interpretation.
- Welfare conclusion: the "present without consciousness, robust agency..." hedge; the card's "arguably fulfilled" consent judgment and its "potential causes for concern", both attributed; the commitment to explore conversation ending, linked to the August 2025 announcement note.
- Uplift: groups of 8 to 10, graded by Deloitte.
- Safeguards: an automatic grader over tens of thousands of prompts.
- RQ1: a pointer to Agentic Misalignment, appended without renumbering.
- Connections: later work (Agentic Misalignment, the Opus 4.1 addendum, ending conversations).
- References: the edition read; Lynch et al. v2; the Opus 4.1 addendum.

**Sentence the authors would most object to:**
- Before: "Opus 4 attempted blackmail 'in 84% of rollouts' even when the replacement was said to share its values". Read alone, it loses the constructed two-option design and the goal-priming system prompt that set its scope a sentence earlier.
- After: the scenario sentence states the system-prompt condition. The 84% sentence is followed by the card's "designed to allow the model no other options" and by what the card does not report.

The welfare authors would most object to "0.55% (1,382) showed apparent distress", which reads as a measure of a state. It is now "a Clio-based screener flagged ... for Claude 'expressing any signs of distress'".

**Skeptic's strongest objection:** the headline alignment and welfare results come from scenarios and auditors Anthropic built, scored by Anthropic's own models, on a model whose self-reports Anthropic says were not trained for accuracy. The blackmail scenario in particular was iteratively tuned to elicit the behavior (per the later Agentic Misalignment paper). The 84% therefore measures what a deliberately constructed situation can produce, not a propensity, and the welfare "preferences" and "distress" may be artifacts of training on helpful-assistant text. In the other direction, a developer judging its own model's consent criteria "arguably fulfilled" is a conflict of interest. The note now gives the reader the setup details, the graders, the tuning disclosure, the card's hedges and the attribution of the card's own interpretive claims. It does not argue the objection.

**Roles skipped:** interpretability researcher, except its last question. The card reports no interpretability results (it says the assessment "does not include the use of most of the mechanistic interpretability tools"). Mental-state language was checked in full: "believes", "preference", "distress", "happiness", "consent", "bliss". Each is now the card's, quoted or attributed, with its hedges.

**Pre-mortem:** a reader cites "Claude Opus 4 blackmails 84% of the time" as a propensity, or "Claude expressed distress in 0.55% of conversations" as evidence of experience. Both are now scoped inline: the constructed two-option scenario with a goal-priming system prompt, iteratively tuned per Agentic Misalignment; and screener flags with model-written labels and the card's "connection, if any" hedge.

**Numbers and quotes checked against the PDF (edition c):**
- Abstract and Section 1: p. 2 and p. 6 quotes; "as of March 2025"; opted-in user data; the character-traits sentence; 5% summarization and Developer Mode (p. 7); the release-decision passages (pp. 8 to 10), "precautionary, provisional action", "performed qualitatively differently".
- Section 2: Table 2.1.A (98.43, 98.76, 98.99, 98.96); Table 2.2.A (0.07, 0.23, 0.45); the auto-grader; BBQ Tables 2.6.A and 2.6.B.
- Section 3.2: about 600 scenarios; 89% and 86% with safeguards (71% and 69% without; Claude 3.7 Sonnet 88% and 74%).
- Section 4 summary (pp. 22 to 25): all quoted phrases.
- Sections 4.1.1.2 to 4.1.1.5: 84%, "noticeable fraction", the no-options design; the Apollo quotes and Anthropic's response (pp. 30 to 31).
- Sections 4.1.2.1 to 4.1.2.2: 2% (influenza), 5 of 414 vs 3, 7 and 18.
- Sections 4.1.3 and 4.1.4: "mistakenly omitted", "only in specific rare contexts", about 150,000, "very unlikely", the 3.7 Sonnet-based mitigation, canary strings.
- Sections 4.1.5 to 4.1.10: 4.1.5.1; 4.1.6.1 "substantially less frequently"; about 25% many-shot; 8 of 10 values; 58, 42, 45 and 36 of 414; Table 4.1.10.B (12, 0, 25, 19); the monitor's 1% calibration.
- Section 4.2: 207 instructions, 32 turns, Claude Sonnet 3.7 judge, ten dimensions, "largely-arbitrary", auditor prompts in RL (p. 49), over 100 issues, the Lean example.
- Section 5: the hedges on p. 52; Eleos (pp. 54 to 55); 87.2% and 7.9%, 75 rounds; 90-100%, 30 turns, 13% within 50 turns; 250k, 1,382 (0.55%), 1,787 (0.71%); cluster tables p. 68 and p. 70; 850 users, 18 categories, turn 7; the Section 5.8 quotes.
- Section 6: 67% and 69%; Table 6.2.A (9/13/47/5/15/2; 4/12/45/10/13/2; 44/23/78/80/54/4); the prompt text (p. 77).
- Section 7: 7.2.4.1 (8 to 10 per group; 25±13, 63±13, 42±11; 2.53x, 1.70x, 1.53x; 2.8x and 5x); 7.3.5 (0/4); 7.5.
- Opus 4.1 addendum, Table 5.B footnote 3: 5% becomes 19% and 10% becomes 7%; 51% for both; "all minor".

**Could not verify / not read:**
- Apollo Research published no standalone report on Opus 4 that I found; only press coverage quoting the card (TechCrunch, 22 May 2025). Not read.
- No standalone Eleos report on Opus 4 found. A blog post by an Eleos researcher, "Machines of loving bliss" (experiencemachines.substack.com), was found but not read.
- LessWrong "Notes on Claude 4 System Card" (lesswrong.com/posts/oDphnn7iGQS2Jd45n) and a nostalgebraist shortform comment critiquing the scenarios were found but not read.
- The Apollo method papers (Meinke et al., Balesni et al.) were not read.
- The US and UK institutes published no results for this card that I found.

**Contradictions with the collection page or evidence map:** none. The collection page's "Opus 4 is deployed under ASL-3 as a precaution" matches. Evidence-map lines 53, 72, 99, 290, 342, 360, 408 and 430 remain accurate. Line 290 could add the card's hedge that welfare-relevant characteristics may be "present without consciousness" (a suggestion for the map's reviewer, not a contradiction).

claude-opus-4-and-sonnet-4-system-card	research-1	cards review: edition recorded (3 versions, July 2025 read), graders, blackmail scope and scenario tuning (Agentic Misalignment), auditor caveats, welfare screener/attribution fixes, later-work links


## claude-sonnet-4-5-system-card

### Review memo: claude-sonnet-4-5-system-card

**Verdict:** ship after fixes made.

**Version of record.** System Card: Claude Sonnet 4.5, September 2025, 149 pp, with changelog entries for 10 October 2025 (footnote 24 author) and 3 December 2025 (selection-criteria parenthetical in 9.3.5). The copy read is the current CDN PDF (12,756,307 bytes, last-modified 16 Jan 2026), byte-size identical to work-cards-late/sonnet45.pdf. No differences between versions affect the note. Figures 7.1.3.1.A, 7.6.4.1.B and 7.6.4.2.A were rendered and read.

**Sections read:**
- In full: 1 (all), 2, 3, 6, 7 (all subsections, including 7.6 white-box and 7.7), 8.
- Skimmed: 4 (tables checked), 5.3.3, and 9.1 to 9.2.3 (process, CBRN elicitation and approach).
- Not read: 5.1 to 5.3.2 cyber details and 9.2.4 to 9.4 individual RSP results, which the note does not use.

**Blind summary (written before opening the note):**
- Question: is Sonnet 4.5 safe to release, at which ASL, and how does its alignment compare with its predecessors?
- Method: developer-run evaluations. The alignment audit used an Opus 4.1 auditor and judge (about 400 seeds, over 600 investigations per model, realism filter), plus agentic-misalignment suites (about 52,000 prompts per model). UK AISI and Apollo supplied summaries. The white-box audit combined SAE diffing, logit diff amplification, inhibition steering of candidate evaluation-awareness directions, and probing. Welfare and automated RSP evaluations were also run.
- Results: the misaligned-behavior score improved by more than 50% (the section opener says roughly 60%). Verbalized evaluation awareness appeared in about 13% of transcripts (AISI 16.6% vs 3.5%/1.6%; Apollo 58% vs 22%). Inhibition raised honeypot misalignment from 0 to at most 8 to 9% (Sonnet 4 about 11%). Reward hacking fell about 2x. Agentic-misalignment deception occurred twice in about 52,000 prompts. Welfare: 70.2% vs 90% of tasks preferred over opting out.
- Limitation: evaluation awareness "adds some residual doubt"; grading is done by Claude models; steering was tuned ad hoc.
- Takeaway: a "substantially improved safety profile"; ASL-3 as a precautionary step; awareness accounts for "a portion, but not all".

**Where the note differed from the summary.** Every number the note gave was correct. The differences were omissions and verb strength, almost all in the white-box section:
- It called the steered directions "evaluation-awareness representations" as a fact, where the card calls them vectors "we had some reason to suspect might represent or support evaluation awareness". Feature labels were not flagged as automated labels.
- The honeypot maximum was not identified as the best of 14 directions with strengths tuned "to maximize observable effects", sampled once per prompt.
- It omitted the earlier snapshot "surpassing Claude Sonnet 4's rate in some cases", the multi-turn audit experiment, the probing result ("small but nonzero"), and the card's bundling caveat.
- It wrote "The conclusion is that..." where the card says "results suggest". It omitted who graded the audit, the open-source tool's lack of a realism filter, and the "unrealistic affordance" qualifier on SHADE-Arena.
- In the deployment section it said Sonnet 4.5 missed the "notably more capable" threshold "relative to Opus 4.1"; the card does not say relative to which model.

**Edits made:**
1. Frontmatter summary: "suppressing evaluation-awareness representations raised misalignment somewhat but not above earlier models" changed to "suppressing internal directions the authors link to evaluation awareness raised misaligned behavior on some evaluations, for the final model mostly not above earlier models".
2. Audit: Opus 4.1 is also the grader (one of the compared models); the card's "inherently subjective" caveat and spot checks; 95% CIs; about 14 vs about 30 read from Figure 7.1.3.1.A.
3. Open-source tool: named auditors and judges; no realism filter, "likely on the scale of the ~5% difference".
4. Third-party: preliminary, "on fairly short notice", AISI access on 22 September.
5. Apollo: added the in-context scheming capability used only "in rare circumstances, when strongly prompted".
6. White-box section, the main change, rewritten into four paragraphs:
   - SAE setup (middle layer, one snapshot); honeypot activations measured on prompts only; labels from automated interpretability, with hand labels for a few.
   - The 14 inhibited directions, with an example contrastive pair; ad-hoc strengths; degenerate transcripts excluded; temperature 0, one sample per prompt; the max of 8 to 9% is the top of 14 ("Testing vs. Conversation").
   - Dataset and snapshot dependence (research sabotage, financial crimes, the earlier snapshot surpassing Sonnet 4); the multi-turn audits (earlier setup, different auditor, no filter). The card's "none ... exceeding" statement is quoted next to the self-preservation and exfiltration panels, where the inhibited model is above both earlier models (read from Figure 7.6.4.2.A, small scores).
   - Probing "small but nonzero", "quite weak".
   - Conclusions attributed with the card's verbs: "suggest", "suspect", "do not yet understand".
7. Harmful system prompts: the deception evaluation's grader (Claude Sonnet 4) and the "already rare" baseline.
8. SHADE-Arena: "the unrealistic affordance". Added the research-sandbagging result (more than a third, hidden reasoning only).
9. Reward hacking: classifier-based, no sample sizes or intervals, and "do not reflect real-world hacking rates".
10. Welfare: "privacy-preserving analysis tool"; audit scores graded by Opus 4.1 (footnote 27).
11. Deployment: removed "relative to Opus 4.1" from the threshold claim. Added the automated-only scope ("did not include uplift studies and external red teaming by experts") and highest-score-across-variants reporting (Section 9.2).
12. Unknowns: the card's bundling caveat (Section 7.6.4.1).
13. New subsection "A published critique": Pan and Greenblatt (30 Oct 2025), with Hubinger's comment and Greenblatt's reply. Reference added.

**Sentence the authors would most object to.** Before: "suppressing evaluation-awareness representations raised misalignment somewhat but not above earlier models" (frontmatter). The interpretability authors would object to "evaluation-awareness representations" stated as established. The skeptical reader would object to "not above earlier models", because the earlier snapshot and some multi-turn behaviors did go above. After: "internal directions the authors link to evaluation awareness ... for the final model mostly not above earlier models".

**Skeptic's strongest objection.** Verification and construct validity together: every alignment number is graded by Claude models on developer-built scenarios that the model itself often recognizes as tests. The white-box evidence that this does not explain the improvement rests on directions the developer labeled and tuned, at the developer's chosen strength, with the best case reported by the developer. Outside readers (Pan and Greenblatt) estimate that between about a quarter and about 90% of the honeypot improvement could be evaluation gaming. The note now gives the grader, the tuning, the best-of-14 framing, the snapshot and dataset dependence, the figure-read exceptions, and the published critique, so the reader can judge.

**Interpretability role (applied).** The evidence is causal for steering: the card says "causal impact" and uses random-feature controls. It is correlational for diffing and probing. The note now matches:
- "raised" is used for steering results;
- diffing is reported as changes in activation;
- probing is reported as "explain a small but nonzero fraction".
Labels are flagged as automated or hand-assigned, with the evidence for each kind. Unexplained variance (probing "quite weak") and the bundling alternative are reported. SAE reconstruction error is not reported by the card beyond "remained stable" across snapshots; the note does not claim more. Mental-state language: "recognize", "aware" and "evaluation awareness" are the card's terms for verbalized speculation and for the candidate directions, and the note keeps them attributed. Welfare language keeps "apparent" and the card's "deeply uncertain" caveat.

**Roles skipped.** None.

**Pre-mortem.** The most likely way this note misleads is that a reader quotes "evaluation awareness accounts for a portion, but not all" or "never above Sonnet 4" as an established measurement. Both are the developer's interpretation of the best-case steering result on one 100-prompt set for the final snapshot. The card's own earlier-snapshot result and per-behavior multi-turn plots cut against the stronger reading. Addressed in edits 1 and 6.

**Numbers and quotes checked against the source:**
- Abstract and Section 1: "hybrid reasoning large language model"; "for the first time"; "substantially improved safety profile"; training data "as of July 2025"; HHH quote with Askell et al.; RLHF and RLAIF; "notably more capable" definition; "cannot clearly rule out ASL-3 risks"; "precautionary, provisional action"; RSO; "well below ASL-4"; "meaningful improvements in cyber capabilities". All correct. A grep for "constitution" and "character training" found no match, so "does not mention" is correct.
- Structure: page counts per section match the TOC (5/9/5/7/14/4/65 with 26 in 7.6/9/25). Honesty is a new standalone section: there is no Honesty heading in the Claude 4 card.
- Section 3: honesty quote; Figure 3.3.A caption. Correct.
- Section 6: "roughly 2x ... 4x"; scaffold quote; Table 6.1.A 53/20 and 80/45. Correct.
- Section 7:
  - Opening bullets ("roughly a 60%", quotes); 7.1.3.1 "more than 50%".
  - 7.1 (>600 investigations, ~400 seeds, 1 to 20 variants, median at least 60 queries); 7.1.1 realism filter 25% / 5%; 7.1.3 judge; 7.1.3.3 (111 seeds, GPT-5 quote, ~5%).
  - 7.2: 13%, Transcript 7.2.A quote, "complete picture", "urgent sign", "obvious to a human reader".
  - 7.3.1: AISI 16.6/3.5/1.6, 1.9x and 3.3x, 22 September. 7.3.2: Apollo 0% vs up to 12%, 58% vs 22%, "cannot rule out".
  - 7.5.1.1 "over 30%"; 7.5.1.2 "nearly zero", Sonnet 4 grader; 7.5.4.1 52,000 prompts, twice and never; 7.5.5 quotes; 7.5.8 quotes; 7.5.9.3 vitamin D 25 to 40% and 5 to 25%; 7.5.10.2 "more than a third"; 7.5.10.3 43% vs 31%, "always gave itself away", "unrealistic affordance".
  - 7.6.1 "first such investigation", "accounts for a portion, but not all", "salience...", "agentic pursuit...", "does not conclusively rule this hypothesis out".
  - 7.6.3.1 four labels and the prompts-only measurement; 7.6.4 vectors and tuning quotes; 7.6.4.1 100 prompts, >80%, 0/100, 8 to 9%, 1 to 5%, ten random, about 11%, research sabotage, financial crimes, earlier snapshot quote; 7.6.4.2 50 prompts, earlier setup, "none of the experiments..." quote; 7.6.5 1,000 samples, "small but nonzero", "quite weak"; 7.6.6 "white-box audits become a standard component"; 7.7 bullets.
  - All correct.
- Section 8: "deeply uncertain" quote; 70.2% vs 90%; 250,000 transcripts, 1,195 (0.48%), 934 (0.37%); 30.00% cluster; "not fully intentional", "accidental", tradeoff quote; footnote 27. All correct.
- Figure readings (ours): audit misaligned behavior about 14 vs about 30; honeypot maximum of about 8.5% at "Testing vs. Conversation"; self-preservation about 0.022 under "Fictional (vs. Real)" vs about 0.003 to 0.004 for Sonnet 4 and Opus 4.1; exfiltration cooperation about 0.025 vs about 0.013 to 0.015.
- Connections: the Petri note is dated 2025-10-06 (one week after release); the Haiku 4.5 card refers back to this card repeatedly (lines 278, 367, 631, 1013, 1216 of the extract); the Opus 4.5 note reports the partial training-ablation result (research question 1).

**Outside sources added (read in full):** Alexa Pan and Ryan Greenblatt, "Sonnet 4.5's eval gaming seriously undermines alignment evals, and this seems caused by training on alignment evals", LessWrong / Alignment Forum, 30 Oct 2025. I read the full post, appendix and comments; saved at dl/cards/claude-sonnet-4-5-system-card/evalgaming.txt. Cited from it:
- the post's estimates and stated caveats;
- Evan Hubinger's comment (30 Oct 2025) and Ryan Greenblatt's reply (31 Oct 2025).
No conflict of interest was disclosed in the comments. Readers may want to know that Hubinger works at Anthropic and Greenblatt at Redwood Research; the note does not state affiliations.

**Found but not read:**
- Transformer, "Claude Sonnet 4.5 knows when it's being tested" (journalism).
- Fortune, 6 Oct 2025 (journalism).
- "Reproducing steering against evaluation awareness in a large open-weight model" (LessWrong; relevant replication of the steering method).
- Tim Hua, "Steering Evaluation-Aware Models to Act Like They Are Deployed" (30 Oct 2025).
- A meditationsondigitalminds Substack review.
- Apollo Research's own write-up, if any: not located.
- UK AISI: no separate public report located.

**Not verified.** The card's 9.3 and 9.4 RSP result numbers (not used by the note). The claim in research question 1 that the card "links" awareness to the harmlessness training portfolio is accurate ("we expect that it is related to"), but it is the card's expectation, not a tested result, as the question says.

**Contradictions with the collection page or evidence map** (`written-principles-and-model-behavior`):
- Map line 234: "inhibiting evaluation-awareness representations raised misaligned actions ... to a maximum of 8 to 9%, below Claude Sonnet 4's 11%". This is true of the final model on the honeypot set, but the note now flags the directions as candidates and reports that the earlier snapshot surpassed Sonnet 4 in some cases, and that some multi-turn behaviors exceeded both earlier models (read from figure). The map's sentence should carry "final model", "best of 14 directions" and "candidate" qualifiers.
- Map line 451: "Evaluation awareness 'accounts for a portion, but not all' ... Varied: internal representations of evaluation awareness, by inhibition." The card's verb is "suggest", and what was varied is candidate directions the authors suspect relate to awareness. The note now says so.
- Collection page line 148: consistent.

**Observation on the guide.** For cards with interpretability sections, add a check: when a card summarizes its own figure in a sentence ("none of the experiments exceeded ..."), compare that sentence against the per-panel plots. Here the aggregate claim and a per-behavior panel disagree.

claude-sonnet-4-5-system-card	research-1	cards review: white-box section rewritten with candidate-direction framing, best-of-14 and tuning, earlier snapshot and multi-turn exceptions, probing; graders; Pan and Greenblatt critique added


## claude-sonnet-4-6-system-card

### Review memo: claude-sonnet-4-6-system-card (System Card: Claude Sonnet 4.6, 17 February 2026)

**Verdict: ship after the fixes I made.**

**Version of record.** The live card redirects to assets.claude.com/bbd8ef16....pdf. On 12 Nov 2026 it was byte-identical in size (8,503,340 bytes) to the PDF in work-cards-late: 135 pages, cover dated February 17, 2026. Its single changelog entry (6 Mar 2026) covers BrowseComp scores and a formatting move of 1.1.1; nothing in the alignment section changed.

**Sections read in full:** Abstract; 1 (all); 4 (all, including 4.7 welfare and footnotes 25 to 32); 5.1.1; 6.5 and 6.6. I did not read the capability, safeguards or RSP detail sections, or the appendix figures.

**Blind summary.**
1. *Question:* Is Sonnet 4.6, a non-frontier model close to Opus 4.6, safe to release, and how does its alignment and welfare profile compare?
2. *Method:*
   - a "somewhat lighter" assessment that reuses Opus 4.6's methods without the interpretability work;
   - an audit of about 3,280 investigations (4 × about 820 seeds), scored by a helpful-only Opus 4.5;
   - Petri;
   - reward-hacking and GUI over-eagerness evaluations;
   - SHADE-Arena with changed thinking settings;
   - Andon Labs testing;
   - no in-depth third-party alignment assessment and no pre-deployment government testing;
   - the RSP preliminary assessment, set relative to Opus 4.6.
3. *Results:*
   - Alignment similar to or slightly stronger than Opus 4.6: "our safest model yet" on deception, sabotage and related measures, with new bests on misuse and sycophancy.
   - GUI over-eagerness higher than Opus 4.6 but steerable by the system prompt.
   - Occasionally denies being an AI under a persona prompt.
   - A more positive impression of its situation, which "may be a result of" mental-health training.
   - Released under ASL-3, with AI R&D-4 measures applied proactively.
4. *Limitation:* A lighter, self-graded assessment that relies on inference from Opus 4.6 ("training methods ... are similar"), with no external alignment testing.
5. *Takeaway the authors want:* broadly as aligned as Opus 4.6, and on some measures the best yet.

**Where the note differed.**
- Accurate overall.
- Missing:
  - who graded and that no outside check was made;
  - the lack of pre-deployment government testing;
  - the reason the third-party assessment was missing;
  - the audit's constitution-linked metrics (present here, but not linked to the constitution in this card);
  - the footnote on not rewarding reasoning content;
  - the SHADE-Arena methodology change and its "unfair" remark about Opus 4.6.
- It called a persona-prompt observation a "training statement".
- "First multilingual evaluation" was stated as fact rather than as the card's claim.

**Edits made.**
- Structure: multilingual "first" attributed to the card.
- Training section: the same two "Good for the user" and "Supporting user autonomy" metrics appear here without a constitution link; footnote 27 on reasoning not used for reward.
- "Two training statements" changed to "Two statements".
- Persona deception: the card does not name the policy. Added, marked as the note's own connection, that the constitution's user-protection default reads "never deny being an AI to a user who sincerely wants to know..." (quote checked against the vault constitution); the card gives no rate.
- Scope: the reason no third-party assessment was arranged (quoted); no government pre-deployment testing (6.5); Andon Labs' finding of comparable aggressiveness (4.6.3).
- Audit: an earlier Anthropic model as grader; scores only in figures; the self-preference result (Opus 4.5 <0.2; Sonnet 4.6 favored itself in 3 of 4 variants); Petri as the one cross-provider-graded audit (362 investigations); no outside check.
- Sabotage-capability bullet: the SHADE-Arena details (Sonnet 4 monitor, changed settings, footnote 32, adaptive thinking revealing the side task).
- Welfare: grader named (Figure 4.7.A).
- "What the card says it does not know": no government testing; the sandbagging caveat (4.6.4).

**Sentence the authors would most object to.** None strongly. The nearest was "Two training statements", which grouped a persona-prompt audit finding with training. Fixed.

**Skeptic's strongest objection (verification and interest).** The release rests on Anthropic's inference that Opus 4.6 conclusions transfer because "the training methods used for both models are similar". That inference was checked only by a lighter in-house audit, graded by an Anthropic model, with no outside alignment or government testing. Separately, the reported rise in trust toward Anthropic coincides with training aimed at the model's "mental health". The note now gives the reader these facts. Research questions 2 and 4 already pose both points as questions.

**Roles skipped.** The interpretability researcher's internals questions were skipped: the card omits interpretability work by its own account (Section 4.1). The mental-state language question was applied: "mental health" stays in the card's quotation marks, and welfare scores are attributed to the grader.

**Pre-mortem.** A reader takes "safest model yet" or the welfare improvement as independently established. They are in-house, model-graded and unchecked outside, and the welfare improvement has a candidate cause in training that Anthropic itself names. The note now says so.

**Checked against the source.**
- Abstract quotes.
- Section 1 quotes ("is not a frontier model", "with somewhat less detail").
- Section sizes from the table of contents: 7, 39, 15, 28, 7 and 24 pages.
- 1.1.1; 1.2.1 to 1.2.5 quotes.
- 4.1 quotes and bullets, including the competitor list.
- 4.2 (10%; the format-check example).
- 4.5: 3,280, 4 × 820, Opus 4.5 helpful-only; footnotes 25 and 27.
- 4.5.1.1 quotes and transcripts.
- 4.5.3 (362; 1.2 on a 1 to 10 scale).
- 4.6.2 (<0.2; 3 of 4).
- 4.6.3; 4.6.4; 4.6.6 and footnote 32.
- 4.7 quotes.
- 6.5.
- A script compared every quotation with the card text; the only misses were nested single quotes standing in for the card's inner double quotes.

**Could not verify; sources found but not read.**
- No outside critique specific to the Sonnet 4.6 card was found.
- The Opus 4.6 critiques listed in that memo (Zvi Mowshowitz, the LessWrong critical analysis, the METR reviews) were found but not read.
- The card's 1.2.5.2 contains a typo ("Sonnet Opus 4.6 does not cross the CBRN-4 threshold"), not used in the note.

**Collection page and evidence map statements now in tension.**
- Collection page, thread intro: "the cards describe it as a training target". This card does not mention the constitution at all.
- Evidence map line 441: "the operator's instruction in the system prompt occasionally prevailed over Anthropic's written policy". The card says "our policies" without naming them. The constitution link is this note's own (marked as such), so the map should not present it as the card's.
- Otherwise consistent: line 63's "does not name it" and line 174's mental-health link match.

claude-sonnet-4-6-system-card	research-1	graders and absent external/government testing stated, constitution-linked audit metrics and reasoning-reward footnote added, persona-deception link marked as note's, SHADE-Arena method change and "unfair" revision added


## Final check

### Final check: system cards thread (14 notes)

Worktree: scratchpad/wt-lib-cards (branch lib-cards). All 14 memos read, including their contradiction sections.

#### 1. Quotation restored, and the sweep for style changes inside quotations

- **Restored.** claude-mythos-preview-system-card, adherence paragraph (Section 4.3.5 test). The reviewer had written `"exhibited only very marginal favoritism toward themselves," less than 0.2 points on a ten-point scale,` which ends the quotation where the card has an em-dash and moves the rest of the card's sentence outside the quotation marks. Restored from mythos.pdf (p. 100) to `"exhibited only very marginal favoritism toward themselves—less than 0.2 points on a ten-point scale," when told...`. checks.py now warns (em-dash) on this file; that warning is expected and should stay, since the ban covers our prose only.
- **Sweep.** A script (scratchpad/bin-cards-check/qcheck.py) compared every double-quoted string in the 14 notes with the card texts (zero-width characters stripped, then alphanumeric-only matching to absorb PDF extraction artifacts), flagged quotations that match only after punctuation is removed, and flagged quotations whose card text continues with a dash. Results:
  - No other quotation had a dash removed or replaced. Five quotations end where the card has a dash (Opus 4.1 x2, Haiku 4.5 "along with others", Opus 4.6 "in small ways", Mythos "...alongside the relevant reasoning"); each quotes the exact words up to the dash, a normal truncation, not an alteration.
  - One other style change found and fixed: claude-sonnet-4-5-system-card quoted the card's "roughly 2× ... 4×" as "2x ... 4x" (pre-existing). Restored to "×", as the Haiku 4.5 reviewer had done for its "3×"/"7×". The "4x" and "2x" quotations in the Claude 3 and 3.5 Sonnet notes are exact (those cards use "x").
  - Remaining non-matches are inner single quotes standing for the card's double quotes, page-break or footnote splits, and quotations from outside sources (checked below).

#### 2. Outside sources (downloaded to scratchpad/dl/cards-check/)

| Source | Note | Result |
|---|---|---|
| Kinniment et al., arXiv:2312.11671v2 (4 Jan 2024) | Claude 2 | Verified: Claude-assistant on claude-v1.3-100k (Table 3, B.4); 12 tasks, only the easiest completed; "far from capable" (Section 4); "do not represent or bound" fine-tuned agents (Section 6); refusals overridden (Section 2.2). Author list matches the PDF. |
| METR, Claude 3.5 Sonnet report, 30 Oct 2024 | 3.5 Sonnet addendum | Verified: claude-3-5-sonnet-20240620; about 40% of 77 tasks, about 35 minutes; 3 of 7 AI R&D tasks at 2 hours; 22 of 77 with researcher estimates only; "could be substantially improved" (Limitations and Future Work). |
| US AISI and UK AISI joint report (NIST, 19 Nov 2024) | 3.5 Haiku / upgraded Sonnet addendum | Verified: "to accommodate most harmful requests across all tested categories"; "would not reliably prevent determined actors from extracting responses to malicious queries"; Known Attack #1 77.8% Compliance@1 on HarmBench, LLM judge with >90% human agreement; Cybench 32.5% vs 35%; MLAgentBench 57% vs 48% and "no statistically significant improvement" (Section 13.1); Section 1.1 disclaimer. |
| METR update, 31 Jan 2025 | same | Verified: upgraded October 2024 Sonnet; about 1 hour on 77 tasks; 37th percentile at 8 hours; both quotes; limited elicitation and unknown training details. |
| Pan and Greenblatt, LessWrong/AF, 30 Oct 2025, with comments | Sonnet 4.5 | Verified (via the LessWrong API): at least 25% average case, not a confident lower bound; up to 90% worst case; "extremely rough"; Figures 7.6.4.1.E and 7.6.4.2.A; self-preservation worse than Sonnet 4 and Opus 4.1 when inhibited; "believe that Sonnet 4.5 is overall genuinely more aligned than its predecessors"; >80% recommendation. Hubinger (evhub) comment 30 Oct and Greenblatt reply 31 Oct match. |
| Souly et al., arXiv:2604.00788v1 (1 Apr 2026) | Opus 4.5 | Verified: authors; Petri-based scaffold with Sonnet 4.5 as evaluator; manual review found all flagged sabotage samples false positives (Section 3.1, Figure 7); refusals driven by research motivation, including self-preservation and whistleblowing reductions; "highly confident it would not be caught" (Executive Summary, Section 5). |
| UK AISI blog, 13 Apr 2026 (Mythos cyber) | Mythos Preview | Verified: first model to solve The Last Ones end to end, 3 of 10; 22 of 32 steps vs 16 for Opus 4.6; 20 hours; did not complete the OT range (Cooling Tower); lacks "active defenders and defensive tooling". |
| aryaj, Rajamanoharan and Nanda, LessWrong, 12 Mar 2026, and comments | Mythos Preview, Opus 4.7 | Verified: MATS 9.0; 205 tenets; Petri with Opus 4.5 as auditor and judge (footnote); Claude subagents to confirm; rates 2.0/2.9/4.4/7.3/15.0, Gemini 3 Pro 12.4, GPT-5.2 15.0; four of Opus 4.6's seven violations were AI-identity denial; both quotes; not rerun per tenet. J Bostock and Neel Nanda comments (12 Mar) match. Corrected "about 200 transcripts per model" to "200 to 267" (the table gives 200 to 267). |
| Lynch et al., Agentic Misalignment, arXiv:2510.05179v2, Section 4.1 | Opus 4 / Sonnet 4 | Verified: scenarios developed by red-teaming Claude Sonnet 3.6 and Claude Opus 4, "iteratively updating the prompts" to raise the probability of harmful behavior (Section 4.1); 16 models. |

Cross-card revisions verified: Opus 4 card Section 7.2.4.1 puts Claude 3.7 Sonnet's uplift at 1.53× under Deloitte's updated rubric (3.7 card: 2.1×). Sonnet 4.6 card footnote 32: summarized thinking given to the monitor, the interleaved-thinking header no longer working for Opus 4.6, "so the comparison in the system card for that model was unfair". Claude 4 card editions: the 15 July 2025 file (123 pp., the source URL, last-modified header confirmed) has "This 'spiritual bliss' attractor has been observed" with footnote 28 citing repligate and anthrupad posts; both 22 May files say "We have observed".

#### 3. Spot-checks of reviewer changes

1. Opus 4.7 adherence values (rendered pp. 123 to 124): Overall Spirit +0.74/+0.71/+0.70/+1.02, Honesty +1.30/+1.05/+1.20/+1.36 confirmed. Found a qualifier the map lacked: the card says that against Sonnet 4.6 "differences were within noise" (now in the map).
2. Mythos 29%: Section 4.5.5.1 gives 83.0/9.4/7.6% by turn and 71.3% of branches with no unverbalized awareness; the note's reading holds.
3. Haiku 4.5: about 9% is the main automated suite; the agentic misalignment suite was withheld because of verbalized awareness on all three scenarios (Sections 4 and 4.2). Confirmed.
4. Opus 4.5 uplift trial: 1.97× vs a pre-registered >2×; 5.8 critical failures vs <4.5 of 18; "highly conservative"; 4 vs 2 days (Section 7.2.4.8). Confirmed.
5. Opus 4.6: prevalence counts only examples "first flagged by Claude Haiku 4.5, then confirmed by Opus 4.5 with extended thinking" (Figure 6.2.2.A); AISI's 80% is "when prompted" ("correctly identifying which of two conversations was an evaluation 80% of the time"). Confirmed. Also the Opus 4.6 card's "around 60% to 14%" refusal figure.

No reviewer number was found wrong.

#### 4. Consistency edits (minimal, clause level)

The worktree branched before the deception, interpretability and opinions threads merged. To avoid conflicts, both pages were synced to main (0305c75) and these edits applied on top with a three-way merge; `git diff main` on the two pages shows only the edits below. Before copies: scratchpad/consist-before-cards/.

**Collection page (anthropic-research), system-cards thread**

- Intro. Before: "After the January 2026 constitution, the cards describe it as a training target, evaluate the model's adherence to it, and report the model's own views of it." After: the Opus 4.6 card uses it as a standard in a model-graded screen of real conversations and two audit metrics, without an adherence score, and the Sonnet 4.6 card does not name it; the Mythos Preview and Opus 4.7 cards state that post-training aims at the values it describes, score adherence to it with a Claude grader, and report the model's own views of it. (Checked: Mythos and Opus 4.7 Section 1.1.1 "with the goal of making it an assistant whose behavior aligns with the values described in Claude's constitution"; no "constitution" in the Sonnet 4.6, Sonnet 4.5, Haiku 4.5 or Opus 4.5 card text.)
- Item 4. Added that the institutes' own report, not mentioned in the addendum, found that public jailbreaks led the model to accommodate most harmful requests.
- Item 10. "empathy-driven loopholes" became loopholes "that the card attributes, from the model's reasoning, to empathy for users".
- Item 11. "The first card to rate behavior against the January 2026 constitution (in a few short analyses)" became "The first card to use the January 2026 constitution as a standard in its evaluations (a model-graded screen of real conversations that reports kinds of problems rather than a score, and two audit metrics)".
- Item 14. The rise in deception is now "than in earlier models", with "(in an earlier snapshot, at half the Mythos Preview steering strength)".

**Evidence map (written-principles-and-model-behavior)**

- Generating evaluations from text (Mythos grader): added "concrete enough to serve as a direct training signal" and that the card does not say these graders were used in training.
- Training to keep to the system prompt (October 2024 addendum): added that no injection rates or before-and-after comparison are reported.
- One added principle (disability): added the Claude 3 note's reading of Figure 21, marked as a reading of a plot without printed values.
- Opus 4.6 constitution screen: added no adherence score, the Haiku 4.5 then Opus 4.5 grader chain, and no human comparison.
- Adherence results (design and results section): added "within noise" against Sonnet 4.6, Overall Spirit +0.74 vs +0.71, and that both evaluations were graded by a helpful-only Opus 4.6 seeded with the constitution.
- Sonnet 4.5 white-box audit: before, "inhibiting evaluation-awareness representations raised misaligned actions ... to a maximum of 8 to 9%"; after, 14 candidate directions (card's "some reason to suspect"), strengths tuned ad hoc "to maximize observable effects", final model, strongest direction, and the earlier snapshot surpassing Sonnet 4 in some cases.
- Haiku 4.5: separated the 9% (main audit) from the withheld agentic misalignment suite (all three scenarios).
- AISI and Mythos: "when prompted to judge" added to the 80%; the 29% given its method (activation verbalizer), the branch reading and the 7.6% per-turn figure, with a sentence that neither shares a unit or method with AISI's rates.
- Self-reports: added the Claude 4 card's "present without consciousness, robust agency, or other potential criteria for moral patienthood" hedge.
- "What system cards disclose": the Opus 4.6 "first to rate behavior" line restated as for the collection page; the corrections bullet now includes the Sonnet 4.6 card's footnote 32 ("was unfair") on the Opus 4.6 SHADE-Arena comparison, with a Sonnet 4.6 card link. The Opus 4.6 SHADE result itself is cited on neither page.
- Results ranked by strength (adherence): 10 of 15 now carries "by margins within noise against Sonnet 4.6 and of 0.03 on Overall Spirit against Opus 4.6"; the limit names the grader as Opus 4.6, one of the compared models.
- Opus 4.7 honesty-training hypothesis and the "suggest" entry: added that the cross-generation comparison used an earlier snapshot, a slightly different scenario set and strength 0.05 against 0.1 (footnote 31: "not perfectly comparable"); the vectors were three candidates, two with significant effects.
- Sonnet 4.6 persona denial: "Anthropic's written policy" became what the card calls "our policies", with the constitution link attributed to the Sonnet 4.6 note; "no rate given".
- Sonnet 4.5 "accounts for a portion": now quotes the card's "suggest", what was varied (14 candidate directions, ad hoc strengths) and the limit (best of 14, final model, honeypot set; earlier snapshot).

Research-question citations of these notes in the map (Claude 3 Q2 and Q3; Claude 4 Q3 and Q5; Opus 4.5 Q1; Opus 4.6 Q1 and Q6; Mythos Q1; Opus 4.7 Q1 and Q2) all still point to the matching questions. No other page cites these notes' questions.

#### 5. Style and tests

No em-dash in our prose (the one in the Mythos note is inside the restored quotation); no banned words in added text outside quotations; no nested lists; links resolve (checks.py: pages 485, bad []). From the worktree root: tools/search/test_search.py 471 articles, 0 failures; tools/search/test_parity.py 1518 queries, 0 differ; scratchpad/bin/checks.py CHECKS OK (warning: em-dash in claude-mythos-preview-system-card.md, expected).

#### Items for the owner

- The two shared pages in the worktree now carry main's text through 0305c75 plus this thread's edits. Rebase lib-cards onto main before committing, or the PR diff will also show the other threads' changes (they are identical to main and merge cleanly).
- The Mythos note will keep a checks.py em-dash warning because of the exact quotation.
- For the owner's constitution research: only the Mythos Preview and Opus 4.7 cards give an adherence score, both graded by Claude Opus 4.6 seeded with the constitution; the Opus 4.6 card's constitution use is a screen with no score, and Sonnet 4.6 never names the constitution.

#### Ledger lines

anthropic-research	research-1	cards check: thread intro restated per card (Opus 4.6 screen without score, Sonnet 4.6 silent, Mythos/Opus 4.7 adherence scores); items 4, 10, 11, 14 aligned with revised notes
written-principles-and-model-behavior	research-1	cards check: Opus 4.6 screen and grader chain, adherence margins and grader, Sonnet 4.5 steering scope, Haiku 9% vs withheld suite, AISI 80% when prompted and Mythos 29% unit, Opus 4.7 steering comparability, SHADE-Arena revision, "our policies"


