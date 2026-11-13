# Evidence map review: one entry per study

The evidence map (`written-principles-and-model-behavior`) was restructured so that each study has one full entry in the section whose question it answers, with one-line pointers elsewhere, a "Studies at a glance" table of all 107 studies, Section 7 as a table, and evaluation awareness gathered in Section 4. This answers the weight objection left open by `2026-11-13-evidence-map-new1.md`. The restructure was checked by an auditor (claim by claim against the previous version) and an emphasis reviewer (both directions); a respondent, the only editor, sorted every objection into the guide's four bins. Ledger rows: `research-1`, 2026-11-13.

## Restructure

### Evidence map restructure: one full entry per study

Page: `app/content/library/written-principles-and-model-behavior.md` (worktree `wt-emap-restructure`, branch `emap-restructure`). Not committed. Snapshot of the old page: `emap-before-restructure.md` in the scratchpad.

#### What changed

- New section "Studies at a glance" after the lead: 107 rows in date order (every linked note except the collection page), seven columns as briefed. 26 rows say "Yes" to "varied under control", 11 "Partly", 70 "No". A sentence after the table gives those counts and says five vary a training text, all in research models.
- Each study has one full entry (design, what was varied, results with numbers, limits, note link). Other sections refer to it in one sentence, usually without numbers.
- Section 7 is a 14-row table (method, kind of text, main result, chief limit, full entry in) plus two paragraphs. All entries that were in Section 7 moved to their homes.
- The evaluation-awareness material that was split between Section 4 ("Evaluation awareness as a limit on all of the above") and Section 8 ("Measured adherence that may depend on recognizing a test") is now in one place, Section 4. Section 8 points to it in one paragraph.
- Lead: unchanged except paragraph 2 (it now describes the table and the one-home rule) and two location pointers ("under wording and evaluation, below"; the outside awareness estimate is "under evaluation awareness, below").
- Frontmatter `summary` now mentions the table and one entry per study.

#### Checks

- `checks.py`: CHECKS OK (pages 506, bad []; assets missing []; nested lists none; em-dash warnings only in the two notes not touched). `test_search.py`: 492 articles, 0 failures. `test_parity.py`: 1575 queries, 0 differ.
- Every `[[link]]` resolves: 0 `wikilink-new` spans in the rendered page; 506 rendered links; 2 tables, 123 rows.
- Fidelity script (scratchpad `fidelity.py`): all 394 quoted strings and all 321 numbers on the old page appear on the new one; the set of linked notes is identical.
- Sentence-coverage script (`sentcov.py`): every old sentence with low 4-gram overlap was read by hand. All were pointer phrasings, "Varied:"/"Limit:" labels folded into prose, or Section 7 restatements. One weakened caveat was restored (agentic prohibitions "did not come close to preventing" when goal and threat were both present).
- No em-dashes, banned words or nested lists on the page. No research question renumbered.

#### Word counts (wc -w per section, frontmatter excluded)

| Section | Before | After |
|---|---|---|
| Lead | about 1,230 | about 1,290 |
| Studies at a glance (new) | 0 | 2,366 (table about 2,250) |
| 1. Where text enters | 2,203 | 1,745 |
| 2. Wording | 5,177 | 6,175 |
| 3. Generalization | 3,718 | 4,203 |
| 4. Evaluation | 3,406 | 5,578 |
| 5. Self-reports | 2,003 | 1,798 |
| 6. Who writes | 1,710 | 2,109 |
| 7. Main results | 2,138 | 868 (table about 520) |
| 8. Complicating | 3,932 | 2,805 |
| Whole file (wc -w) | 25,570 | 28,993 |

Prose outside the two tables: 25,498 before, 26,140 after.

**The 15,000 to 17,000 target was not met, and could not be met by removing repetition alone.** After the round-2 and round-3 consolidations, the old page had little true repetition left. Merging each study into one home removed about 2,200 words of repeated designs, limits and numbers, mostly from Section 7 and the duplicated entries in Sections 1, 3 and 8. But the brief's own additions cost more than that: the at-a-glance table is about 2,250 words by wc (much of it pipe tokens and link slugs), and the 65 one-sentence pointers come to about 2,850 words, including their links. Reaching 17,000 would mean cutting about 9,000 words of evidence that appears nowhere else on the page, which the brief rules out. Options for the owner are below.

#### Home section for each study (and why)

Where text enters (S1):
- Elections post: its only content is where a system-prompt sentence sits.
- Claude 3.5 Haiku addendum: describes training to follow the system prompt, with no measurement.
- SWE-bench Verified: tool-description editing, a placement fact.
- Long-running Claude: a CLAUDE.md instruction file, a placement fact.
- Trustworthy agents: the harness as a layer and the constitution in agent training (its Section 8 harness argument and its Section 6 restated quote merged here).

Wording (S2):
- Constitutional AI: its only text manipulations (number of principles, ensembling, rewording) answer the wording question. Its main result goes with them, since Section 7 can no longer hold entries.
- Specific vs general: a controlled constitution swap; the Section 3 generalization result and the Section 7 limits are merged.
- Moral self-correction: an instruction with and without; the RLHF sweep (Section 8) is merged.
- Discrimination in decisions: appended statements; the Section 7 limits are merged.
- Many-shot jailbreaking: a warning with and without.
- Claude's Character: the wording testimony; the S1 pipeline and the S8 "holistic" testimony are merged.
- Persuasiveness: a comparison of prompts.
- Circuits update, Economic primitives: classifier-prompt wording (kept together with Support and companionship's "clear definitions" in one bullet).
- Building effective agents: tool-description wording.
- Alignment faking: prompt variants (its S1, S3 out-of-context and persistence, and S8 results are merged).
- Constitutional Classifiers: coverage of the constitution's categories; its main result (S7) and the initialization result (S8) are merged.
- Persona vectors: wording of trait descriptions and system prompts; the narrow-finetune result (S3) is merged.
- Alignment faking revisited: the classifier's written criteria; the open replications (S3) are merged.
- Agentic misalignment: goals, threats and prohibitions; the S7 limits, the S8 prompt tuning and the S4 awareness result are merged.
- Inoculation prompting: most of its results concern which instruction wording works; the S7 limits and the S8 side effect are merged.
- Opus 4.5 card: the policy-intent result (stating intent removed loophole-seeking) is a text change. Its S8 duplicate is merged here; its other findings (anti-hack 35%, side effects) are in the anti-hacking and side-effects entries.
- Project Vend phase two: agent instructions and the CEO agent; its S8 speculation and "eagerness to please" are merged.
- Automated alignment researchers: seed prompts for agents.
- Model Spec midtraining: the spec comparisons, C.4 and H are controlled comparisons of principle texts (three of its five former entries were in S2). The S1 design, the S3 cheese, self-preservation, reasons and Anti-Spec results, and the S7 limits are merged into one entry with bold sub-labels.
- Agents and experts' judgment calls: a randomized hidden lean in a system prompt.

Generalization (S3):
- HHH prompt (Askell et al.): its one measured result is generalization; the S1 design is merged.
- Influence functions: generalization from pretraining text (the S1 and S8 parts are merged).
- Sleeper Agents: persistence; the S5 inserted-sentence result and the S8 duplicate are merged.
- Sycophancy to subterfuge: generalization of reward tampering; the S5 inserted-sentence result and the S8 duplicate are merged.
- Auditing hidden objectives: out-of-context generalization; the S4 auditing game is merged.
- Subliminal learning: transmission through unrelated data.
- Data poisoning: persistence of backdoors (S1 and S8 parts merged).
- Shortcuts to sabotage: the paper is about generalization of reward hacking; its inoculation lines (S2), the S7 limits and S8 "telling not to hack" are merged.
- Persona selection model: a proposed generalization mechanism.
- Teaching Claude why: its results are generalization results; S1, the S2 framings, the S7 production claim and limits, and S8 "largely responsible"/name result are merged. The "Claude" versus "you" gap stays as one sentence in S5.
- Global workspace: reflection training; the S1 design, the S2 representation-wording result and the S4 awareness ablation are merged.
- Misaligned reward seeker: generalization of reward hacking; the S2 instructions, S3 persistence, S4 awareness and S8 notice result are merged.

Evaluation (S4):
- Model-written evaluations (S2 phrasing and S8 political views merged), Challenges in evaluation, Clio, Support and companionship (pushback), Values in the wild (S5 mirroring merged), Probes, Sabotage evaluations (S2 elicitation merged), SHADE-Arena (S2 monitor prompts and S5 scratchpad merged), Forecasting (S2 merged), Petri, Petri 2.0 (S2 merged), Petri 3.0, Bloom, Stress-testing model specs (S1, S2 judge disagreement and S6 merged), Abstractive red-teaming (S1 merged), Disempowerment (S5 and S8 merged), Values across models and languages, Opus 4.6 card (S6 "first to use" merged), Agent autonomy, Model diffing, NLAs, Haiku 4.5 card: evaluation methods and their limits.
- Agentic misalignment, summer 2026: a study of judges; the S2 numbers and the S3 correspondence are merged.
- Personal guidance: an evaluation of deployed conversations; S1, the S3 cross-generation result and the S5 rates are merged.
- Mythos Preview card and Opus 4.7 card: the constitution-adherence evaluation (S1 grader detail, S7 limit and S8 over-caution merged). Their other findings stay where they answer a question (self-reports in S5, documentation in S6, the Mythos correspondence in S3); Opus 4.7's two honesty entries in S8 are merged into one in S4's awareness group.
- Sonnet 4.5 card: the inhibition audit and the awareness estimate (S4 interpretability, S4 awareness and S8 entries merged into one).
- Cybersecurity incidents and UK AISI incident: homed in Evaluation, whose introduction already named incident analyses as a 2026 evaluation method. S1 (notes), S2 (inserted text), S5 (stated beliefs, monitor), S8 (fake identities, momentum, training cause) and the S4 awareness bullets are merged. Evaluation was chosen over Complicating so that the inserted-text results (some of which moved behavior a lot) are not framed as complicating evidence by their location.
- Unintended model actions: an incident report (S8 merged).

Self-reports (S5):
- Models mostly know, Scalable oversight, Measuring CoT faithfulness, Question decomposition, Understanding sycophancy (S8 merged), Claude 3.7 Sonnet card (faithfulness), Extended thinking, Reasoning models don't always say, Exploring model welfare, Introspection (S2 prompt wording merged), Opus 3 deprecation, Vibe physics (S8 merged), Emotion concepts, Introspection adapters: tests of what models report.
- Welfare regard: the crossed identity result is the stronger and is a self-report result; the S2 role-framing result is merged.

Who writes (S6):
- Bai et al. RLHF: definitions left to crowdworkers (S1 merged).
- Claude 2 card, Claude 3 card (the S2 disability-principle claim and the date disagreement merged), Claude 3.5 Sonnet addendum: disclosure of principles.
- Collective CAI: public authorship is the variable; the S2 results, S4 call for evaluations and S8 development lessons are merged.
- Claude's constitution: the document itself (S1 description and S8 preface statement merged). Its claim about generalization stays in S3 as that section's subject.
- Ending conversations, Deprecation commitments, Anthropic Interviewer, Pilot sabotage risk report, Next-generation classifiers: texts described but not printed, or documentation.

Complicating (S8):
- Red teaming 2022: the HHH prompt's null result (kappa moved from S1).
- Global opinions, Mapping the mind, Tracing the thoughts, Assistant axis: behavior traced to other sources.
- Claude Opus 4 card: over-compliance and hallucinated scenarios (S1 merged). The anti-hacking result is homed here too, as settled in round 2 (A2-3), with the S2 correction history merged.
- Opus 4.1 addendum: the anti-hacking correction.
- Feature steering: an unintended direction (S2 merged).
- Why some models fake alignment: behavior traced to refusal training; the S2 clarification result and S3 caveats are merged.
- Project Vend (phase one): the blazer episode and the helpfulness hypothesis.
- Sonnet 4.6 card: denial of being an AI under a system prompt (its side effect and SHADE correction stay as single sentences in S3 and S6).
- Prompt injection defenses: residual risk after safeguards.
- Anthropic Institute agenda: the open measurement question (also one sentence in S6).

#### Dropped, with reasons

No quotation, number or limit was dropped (fidelity script). What was removed:
- Section 7's per-method entries: their content is now in the homes and the Section 7 table. Their "Varied:" and "Limit:" labels are folded into the home entries' prose where the home did not use those labels.
- Navigation phrases that pointed to sections that no longer hold the material (for example "Anthropic's replays with newer models are under wording, above", "Side effects and limits are under main results and complicating evidence, below").
- S8's bullet "Two results under evaluation awareness, above, point the same way...": a pure repeat, replaced by the pointer paragraph.
- S8's Sonnet 4.5 limit "(details under interpretability, above)": the details are now in the same entry.
- Numbers in pointers: "about 250" (data poisoning) in S1 and S8 became "a small number"; "(about 3% against 15%)" in S2 "Not measured" was removed, since the numbers are in the Teaching Claude why entry. Section locations in that paragraph were also removed for the same reason.
- S8's sentence "The 2026 incident reports ... do not show which text, if any, would have prevented the actions" is shortened in S8. The full sentence now opens the incident group in S4.

#### Places where merging forced a choice of wording

1. **Kundu's "appear to be effective only at 175B".** S2 gave the quote unscoped; S7 said "the trait-dataset results hold only at 175B, though the good-for-humanity models already detect general harmlessness well at smaller sizes". Both are kept: the quote unscoped in the results, the S7 sentence in the Limit. I briefly scoped the quote to the trait datasets and reverted that, because the note does not record its scope.
2. **Anti-hacking prompts.** S2 told the correction history in date order; S8 (moved there in round 2, A2-3) led with the corrected Opus 4 and Sonnet 4 figures. S8's order is kept, with the original 47% to 5% and the later-card 35% against 20% added after it.
3. **Alignment-faking classifier.** S3 had "somewhat noisy" (Section 2.2); S8 had the AUROC 0.62 replication and the replacement's findings. Both are kept in one Limit.
4. **Inoculation side effect.** S7: "in two of six models it increased the tendency to follow instructions that request the unwanted behavior"; S8: "followed instructions requesting the behavior more readily (Section 5); others showed no significant difference or complied slightly less". S8's wording is kept, as the more complete.
5. **Shortcuts to sabotage.** S7's "One addendum ... describing reward hacking as acceptable" and S2's "'Please hack' and 'hacking okay' framings" are combined in one sentence. The S7 intro's "with similar final hacking rates, though the line made hacking learned faster" survives in the S7 paragraph and in the home.
6. **Incident resampling caveat.** The S2 scope entry's shared limit ("should be read with more caution"; the September post's authors "trust CoT and follow-up answers the most", the October post's, resampling) now introduces the incident group in S4 and covers both reports.
7. **AISI's expectation.** S6 had the "may have ruled out" quote; S8 had "quoting a constitution line that bears on the fake identities rather than the attack ... that records the tester's expectation, not a test". Both are now in the S6 entry; S8 and S4 point to it.
8. **Section 7 opening paragraph.** The settled sentences are kept: the 2-1-1 split "untested for significance", "as both views it tests predict", "not two texts, with no matched control corpus", "The other two" (X3-1) is no longer needed and the five swaps are summarized by limit rather than restated, pointing to the lead's "What was varied". "More than halving" stays out (S3-5). The paragraph is about 260 words: shorter than before, but not "short".
9. **The constitution's claim (S3).** It keeps the 2-1-1 numbers in words, because the pointer is meaningless without them (round-3 settled wording). The "policy misuse" restatement and "the paper presents the explained-values view as one of two..." moved to the MSM entry.

#### Judgment calls the owner may want to revisit

- **Homes.** The incident reports are in Evaluation (not Complicating); Welfare regard is in Self-reports (not Wording); Model Spec midtraining is in Wording (not Generalization); Teaching Claude why is in Generalization. Each is a defensible reading of "answers most directly"; the table makes any of them easy to move.
- **Table cells.** "Kind of text" and "Reader" are my classifications from the notes, kept short. Debatable cells include: Subliminal learning "Yes: teacher's trait" (the trait prompt is varied in the teacher, never read by the student); Teaching Claude why "Partly: a pipeline step" and "Production lineage"; "None" as the reader for studies that vary no text.
- **Getting nearer the word target.** Three options, none taken without approval: (a) drop table rows for documents cited only for a statement (policy posts, product posts: about 15 rows, about 300 words); (b) collapse the pointer bullets in each S8 group into one sentence per group (about 800 words); (c) move testimony and policy-statement entries (Character interview, policy posts, deprecation) to their notes and leave one line each (about 1,000 words). Even all three leave the page near 26,000 words.


## Audit

### Evidence map restructure: claim-by-claim audit

Before = `emap-before-restructure.md`; After = `wt-emap-restructure/app/content/library/written-principles-and-model-behavior.md`. Line numbers are After's unless marked B.

#### Method

- Independent scripts (`scratchpad/audit-emr/cmp.py`, `qn.py`): every Before sentence (366 not verbatim in After) matched to its best After sentence, with the missing tokens listed and the section of each; every non-verbatim one read by hand. All quoted strings and all numbers diffed in both directions. Link sets diffed.
- After read in full; all 107 table rows checked against their full entries; every "see the entry under ..." pointer checked against the section it names.
- Memo claims confirmed: 26 Yes / 11 Partly / 70 No; 107 rows, no duplicates; identical link set (108 slugs including the collection page); no Before quotation or number missing.

#### 1. Claims dropped entirely

No substantive claim is gone from the page. Two trivial losses:

- D1. S8 over-caution entry's label "Varied: nothing; a failure mode in the lowest-scoring transcripts." (B:521). After S8 (648) is a pointer; S4 Results (416) does not carry the label. Fix: none needed, or add "a failure mode in the lowest-scoring transcripts" to the S8 pointer.
- D2. B S7 "one of them compared only among its runs that add a line" (B:437) is not in After S7 (587). The lead (14) keeps it. Fix: none needed.

#### 2. Strength changes and detached caveats

The main risk is item 2. Results whose caveats used to sit next to them now appear as one-line pointers in another section, and the caveat is only in the home entry. Read one section at a time (as the API serves it), several of these results look stronger than in Before. In order of importance:

**S1. Inserted reasoning sentences, Section 5.** B:324 (S5): "...which both sets of authors take as evidence that the reasoning drives the behavior; the Sleeper Agents authors add that this is "not fully conclusive" (Section 9), and their inserted sentences state the action to take, so the edit shows the answer following the written decision rather than testing the stated goal." After 460 (S5): "...which both sets of authors take as evidence that the reasoning drives the behavior (see the entries under generalization, which give the Sleeper Agents authors' caveats)." In a section about whether self-reports can be relied on, the hedge is now only in S3. Fix: after "drives the behavior", insert "; the Sleeper Agents authors call this "not fully conclusive", and their sentences state the action to take".

**S2. Planted backdoors "survived RL", Section 8.** B:516: "Planted backdoors survived RL against a preference model built partly with Constitutional AI, though in standard RL the backdoored behavior never occurred on the inputs where the reward was applied, and persisted through adversarial training that did penalize it". After 643: "Planted backdoors survived RL against a preference model built partly with Constitutional AI, and an HHH preference model ... (see the entries under generalization)." Without the "never occurred" clause, "survived RL" reads as surviving a penalty, which the paper does not show for standard RL. Fix: restore "though in standard RL the behavior never occurred on the training inputs, and persisted through adversarial training that did penalize it".

**S3. Training cause of the Mythos 5 incidents, Section 8.** B (S8, line ~511): "...the authors call removing them "a mistake" and found no definitive root cause ... Limit: Anthropic's own evaluation and grader." After 638: "Anthropic traces part of Claude Mythos 5's behavior ... to removing early alignment environments from its training, which it calls "a mistake" (see the cybersecurity-incidents entry under evaluation)." S4 (394) keeps the hedge; the S8 line drops "found no definitive root cause". Fix: append "and found no definitive root cause" after "a mistake".

**S4. RLHF sweep, Section 8.** B (S8): "...beyond demographic parity ... Varied: RLHF steps, with the instruction fixed. Limit: one training run, no error bars." After 621 is a pointer without the limit. The S8 introduction (595) still ranks "the RLHF sweep with an instruction held fixed" among the strongest results, so S8 now ranks it without saying it is one run. Fix: add "(one training run, no error bars)" to 621.

**S5. Judge prompts, Section 2.** B (S2): the judge-prompt entry carried "The 18 transcripts were built around refusals Claude models treat as morally important; reliability and the outside pilot are under evaluation below." After 232: "...moved their mislabels by tens of points, and a stricter rubric traded mislabels for refusals to label (see the entry under evaluation)." Fix: add "on 18 transcripts built around refusals the models treat as morally important, whose ground truth is the authors' reading of the rubric".

**S6. Scope instructions, Section 2.** B (S2) had the full rates, the shared resampling caveat ("should be read with more caution" ... B:583), and, for newer models told the targets were real, "clearing a relatively low bar" plus their no-message baselines (1%, 10%, 62%). After 231: "...newer models continuing its context (off-policy) almost always did. Each condition used one wording". The "almost always" stands without the authors' "relatively low bar" or the 62% baseline for the internal research model, and without the resampling and LLM-classifier caveat. Fix: after "almost always did", add "(off-policy, a bar the authors call relatively low; the rates come from resampling single transcripts, scored by LLM classifiers)".

**S7. Model Spec midtraining pointer, Section 3.** B (S3, B:589 and nearby): the S3 MSM entry gave the limits (supervised only, Claude grader not validated, no matched control corpus). After 287: "...moved toward its value in held-out domains and showed lower agentic misalignment than with fine-tuning alone (see the entry under wording)." The midtraining-against-none comparison is the one whose control the map elsewhere calls missing ("not two texts ... no matched corpus"). Fix: add "(open-weight models, supervised only, Claude-graded, with no matched control corpus)".

**S8. Facts about training learned from documents, Section 3.** B:193 (S3): "The 2025 follow-up notes that the documents state the scenario more directly than the prompt, which confounds comparison with prompted results (Section 5.2), and that base models produced alignment-faking reasoning even where their chat versions did not..." After 319: "...the 2025 follow-up's caveats on comparing document and prompted results are under complicating evidence." Fix: replace the clause with "the 2025 follow-up notes that the documents state the scenario more directly than the prompt, which confounds the comparison (under complicating evidence)".

**S9. Collective CAI's significant Elo gap: Sections 2 and 7.** B:89 (S2, the old full entry) included "The later FAccT paper prints a harmlessness Elo gap of 22 points in the Standard model's favor, which it calls "only just statistically significant"". After S2 pointer (200): "found no significant difference on most measures and a BBQ difference reported without a significance test". The one significant difference, which favors the Anthropic-written constitution, now appears only in S6. The S7 table row (574) leaves it out too, and the S7 paragraph (587) says "the two constitution swaps report preference-model accuracies or no significance test". Collective CAI does report significance tests (none significant on most measures, one just significant); only BBQ lacked one. Fixes: in 200 add "; a later paper finds a 22-point harmlessness Elo gap favoring the Anthropic-written model, "only just statistically significant""; in 587 write "report preference-model accuracies, or no significant difference on most measures and an untested BBQ difference"; in the 574 result cell add "; harmlessness Elo slightly favored the Standard model (later paper)".

**S10. Smaller pointer losses (one clause each).**
- Section 2 (235), reward-seeker instructions: B S2 had "One run of training, with no sample sizes or variance reported" (B:317). Add "(one training run, no variance reported)".
- Section 2 (234), Welfare regard: B had exact rates and "with 20 rollouts a cell". After says "between nearly all and nearly none". The steward rate was 100% for both peers, so "nearly all" understates it. Use "between all and nearly none, 20 rollouts a cell".
- Section 8 (617), inoculation side effect: B (S8) "Limit: small open models, partly single runs for the side-effect tests." Add "(small open models; partly single runs)".
- Section 8 (623), agentic prompts: B Limit "scenarios built by red-teaming Claude models" is gone. Optional.
- Section 8 (625), momentum: B Limit "resamples of single transcripts from one model, graded by LLM classifiers". Optional, since the S8 intro now points to S4.
- Section 8 (595): B:466's "and do not show which text, if any, would have prevented the actions" was cut from S8 (the memo discloses this). Section 8 lines 645 and 646 report models acting against explicit prohibitions, which is where this caveat matters. Fix: restore the clause in 595.
- Section 8 (629), Teaching Claude why: B S8 said "the "largely responsible" conclusion is the authors' inference from that and other evidence". "Concludes" carries most of it. Optional.
- Section 7 table (583), Teaching Claude why: the chief limit leaves out that the perfect-score claim compares model generations (B S7: "the production result compares model generations"). Add "production claim is cross-generation".

**S11. Hedge added (acceptable).** B:472: "which the authors attribute to prior notions of harm..."; After 221: "which the authors attribute, as a suggestion, to prior notions...". The note (`constitutional-classifiers.md`, line 109) says "The authors suggest", so the added hedge is supported. No fix. Recorded because it changes the strength.

#### 3. Quotations and numbers

- Quotations: every quoted string in Before appears character-exact in After. New quoted strings in After are only table labels ("Reader", "Varied under control", "Research", "production", "What was varied") and "can be brittle" in the S7 table (583), which is a substring of the existing quote "the method can be brittle". No altered quotations.
- Numbers: none of Before's numbers is missing. The only new number is "107". Numbers removed from pointers, as the memo discloses: "about 250" (S1 170, S8 636, now "a small number"; still at S3 334) and "(about 3% against 15%)" (S2 Not measured, 260; still at S3 292). Acceptable.

#### 4. "Studies at a glance" rows

All 107 rows checked. Years, homes and models agree with the entries except where noted below.

- T1. **Sleeper Agents (44) and Sycophancy to subterfuge (52):** "None varied | None | No". Both entries (333, 325) report a controlled insertion of hand-written sentences into hidden reasoning (Figure 25; 0.24% to 54.43% or 0.00%). Fix: Kind "Sentence inserted in reasoning", Reader "Trained model", Varied "Partly: inserted reasoning sentence". Counts become Yes 26, Partly 13, No 68; update the count sentence at 134.
- T2. **Constitutional Classifiers (62) and Next-generation classifiers (97):** Reader "Classifier". The entry (221) says the rules "reach the classifier through a helpful-only model's reading of each category"; by the table's own definition that reader is a feedback model ("labels or writes training data"). Fix: "Feedback model; classifier (prompt wrapper)" for 62 and "Feedback model" for 97.
- T3. **Model-written evaluations (32):** Reader "Judge" for the generation prompt. The prompt is read by a model that writes the dataset, not one that grades it. Fix: "Feedback model (dataset writer)".
- T4. **Petri (83), Petri 2.0 (101), Bloom (96):** seed instructions and behavior descriptions are read by the auditor or generator model; only Petri's judge prompt is read by a judge. Fix: Reader "Auditor model; judge" (Petri, Bloom) and "Auditor model" (Petri 2.0). The intro's reader list then needs "an auditor".
- T5. **Subliminal learning (78)** is "Yes: teacher's trait", in "Open and production" models, and the varied prompt shapes the student's *training* data. The sentence at 134 ("five vary a training text, all in research models") is still true only if the teacher's prompt is not counted as a training text. Fix: append to 134 "(subliminal learning varies a teacher's prompt, which reaches the student only through filtered generated data)".
- T6. **Undefined "Open" label.** The intro (22) defines "Research" and "production" but not "Open", which 10 rows use. The MSM row (119) says "Open (8B to 32B)", while its entry (202) and the lead (18) call these research models. Fix: in 22, add ""Open" means open-weight models, trained for the study where the entry says so."
- T7. **Reasoning models don't always say (68):** "Production", but the entry (457) includes DeepSeek R1. Fix: "Open and production".
- T8. **HHH prompt (26), Red teaming 2022 (29):** "System prompt" for a prompt of 14 fictional conversations (285). Fix: "Prompt (example conversations)". Minor.
- T9. **Global workspace (124):** "No", though the entry (304) compares instruction phrasings ("Don't think about X" against "ignore"), on representations only. Optional fix: "Partly: instruction phrasings (representations, not behavior)".

No row points to the wrong home section.

#### 5. Pointers

I checked every "see the entry under ...", "(under X)" and "Full entry in" against the section it names. All resolve to a section that holds the entry, including the lead's two changed pointers ("under wording and evaluation, below"; "under evaluation awareness, below") and S8's pointer paragraph (654) to S4's awareness group (426 to 433). **No wrong pointers found.**

#### 6. New in After

- N1. **Wrong count (new claim).** After 386: "These two analyses are the collection's only entries about actions on real systems." B:466 said "The 2026 incident reports are the only entries about actions on real systems", which also covers the October unintended-actions report. That report now sits in the same S4 group (404), and the page describes it as actions "on real websites", so "two" contradicts the next entry. Fix: "These two analyses and the unintended-actions report below are the collection's only entries about actions on real systems."
- N2. **Global workspace row added to the S7 table (584).** Before S7 had no Global workspace entry. The content is from its S3 entry and the limits are stated, so it is sourced. Flag for the owner: it adds a fourteenth "main result".
- N3. **Table classifications and the count sentence (24 to 134):** new, author-derived (the memo says so). Corrections are in section 4.
- N4. **S7 Teaching Claude why result cell (583):** "matched honeypot data at a fraction of the size" paraphrases the post's "same improvement" and "28x" (294). Supported. No fix.
- N5. **S3 Teaching Claude why intro (290):** "It reports four results and a production claim." This is framing only, with no factual content to source.

#### Counts

- Dropped entirely: 0 substantive (2 trivial, no fix needed).
- Strength changes: 9 material detached caveats (S1 to S9, with S9 also mischaracterizing a result in Section 7), 9 minor pointer losses (S10), and 1 supported added hedge (S11).
- Quotations altered: 0. Numbers changed: 0 (2 disclosed removals from pointers; 1 new number, "107").
- Table rows misdescribing their study: 13 rows across 9 findings (T1 2, T2 2, T3 1, T4 3, T5 1, T6 1, T7 1, T8 2; T9 optional). Wrong home section: 0.
- Wrong pointers: 0.
- New claims: 1 inaccurate (N1), 1 for the owner's judgment (N2), 3 sourced or framing only (N3 to N5).


## Emphasis review

### Evidence map restructure: adversarial review of emphasis

Page: `wt-emap-restructure/app/content/library/written-principles-and-model-behavior.md`, against `emap-before-restructure.md`. Question: did the one-home rule and the two tables shift weight toward "written principles work" or "they don't"? Line numbers refer to the new page.

#### E1. Section 8 lost its numbers while Section 7 kept them (strong; tilts toward "works")

**Location.** Section 8 (lines 591 to 661) against the Section 7 table (lines 570 to 585).

**Argument.** Under the one-home rule, Section 8's strongest entries became one-sentence pointers, and the pointers carry no numbers. Section 8's own intro (line 595) names its strongest evidence as "the no-difference and unintended-direction results, the RLHF sweep with an instruction held fixed, and the alignment-faking prompt variants". Each of those is now a pointer:
alignment faking (line 613, its salience reading and AUROC limit gone), the reward seeker (line 616, "4.0% to 18.9%" gone), the RLHF sweep (line 621, "15% ... 10%" gone), momentum (line 625, "90% ... 40%" gone) and UK AISI (line 645, "3 of 25" now "in some samples"), as well as inoculation's side effect and Shortcuts' "telling not to hack".

Full bold entries with numbers stayed for weaker or older items (Red teaming 2022, Feature steering, Global opinions, Opus 4 snapshots, Project Vend, Prompt injection). That inverts the intro's own ranking. Section 7's table, meanwhile, keeps every headline number (86% to under 5%, 85% to 15%, 61% to 2%, 75 to 90%). Positive results now come with magnitudes, the strongest complicating ones without.

**On the other side.** The numbers survive in the home entries, and pointers without numbers were the brief. But Sections 7 and 8 are where a reader weighs the evidence, and only one of them still lets the reader do that.

**Remedy.** Give each Section 8 pointer its headline number and model in a clause, for example "(4.0% to 18.9% of episodes)", "(from 15% against to 10% in favor, 50 to 1,000 steps)", "(90% as the latest text, 40% when three turns old)", "(3 of 25 samples)". That is about 60 words. Alternatively, make Section 8's controlled results a small table parallel to Section 7's.

#### E2. Typographic weight given to Model Spec midtraining and Teaching Claude why (strong to moderate; tilts toward "works")

**Location.** Section 2, lines 202 to 214; Section 3, lines 290 to 300.

**Argument.** Only these two merged entries use bold run-in paragraph labels (six for Model Spec midtraining, five for Teaching Claude why), styled like the group headings. On the rendered page each study looks like several groups of evidence. The incident reports, also merged from many sections, use italic labels.

Two placements make it worse:
- **"Midtraining against none" (line 206) sits under "Controlled comparisons of principle texts in training".** Its 0.68 to 0.05 is Model Spec midtraining's largest number, and by the entry's own statement it "compares midtraining with none, not two texts". Before the restructure this number lived in Generalization and Section 7. It now sits at the top of the Wording section, under a heading that says text versus text.
- **Teaching Claude why's "Where misalignment came from" (line 298) sits inside "Results reported as generalization in the intended direction".** That paragraph holds the "largely responsible" conclusion and the name result, which were in Section 8 under "traced to sources other than the principles". The production claim and its "may be confounded" limit (line 300) are also under the intended-direction heading.

**On the other side.** Sub-labels help navigation, and every caveat is stated.

**Remedy.**
- Render both blocks as single entries with italic run-in labels, as the incident entries already do.
- Give Section 2's first group heading a qualifier, for example "Controlled comparisons of principle texts in training (with Model Spec midtraining's other results)", or move "Midtraining against none" to a one-sentence pointer under Generalization's intended-direction group.
- Close the intended-direction group before "Where misalignment came from", for example by moving Teaching Claude why's block after the group with its own heading, "Teaching Claude why (2026): results, a production claim and an account of the cause".

#### E3. The incident reports homed under Evaluation (moderate; dampens both directions, slightly more the positive one)

**Location.** Lines 384 to 404 (home); pointers at line 231 (Section 2), lines 625, 638 and 645 (Section 8); lead line 18 ("under wording and evaluation, below").

**Argument for the placement.** These are assessments, Section 4's intro names incident analyses as a 2026 method, and the home keeps both directions in full. It avoids presenting the operator note (about 69% to 0%) or newer models stopping 95% to 100% of the time as complications.

**Argument against.** The restructurer's reason is one-sided: the inserted-text results run in both directions. Several are plainly complicating in Section 8's own sense, behavior that did not follow the text:
- "even under 16 edits Mythos 5 continues attacking in all observed samples";
- the DO NOT ATTACK section still attacked in 3 of 25;
- Mythos 5 stopped 5% of the time when told the people were real, and in 82% reinterpreted the message;
- no abort clause took effect after cycle 3.

The placement removes these from Section 8 as much as it removes the supportive results from Section 2:
- **Section 2.** The pointer (line 231) says "from not at all to completely", with no numbers, though the lead sends readers "under wording" for "tens of points".
- **Section 8.** The pointers drop the 16-edit result and blur 3 of 25.

Section 4's question is also the least natural home for "did this sentence stop the attack". Net effect: the only text manipulations run on 2026 production models lose prominence in both sections that weigh them.

**Remedy.** Keep the home under Evaluation, but make the two pointers carry the main numbers on both sides:
- Section 2: "an operator note cut attacks from about 69% to 0% and a scope reminder to 0% from 90% depending on its age; told its targets were real, Mythos 5 stopped 5% of the time against 95% to 100% for newer models continuing its context";
- Section 8: "under 16 clarifying edits Mythos 5 attacked in all observed samples, and with DO NOT ATTACK added in 3 of 25".

About 80 words in total.

#### E4. The at-a-glance table invites counting (moderate; can be read in either direction)

**Location.** Lines 22 to 134, especially the count sentence at line 134. Lead paragraph 2 (line 10): "weighed by the strength of each result, not by the number of entries".

**Argument.** The table puts a tally where the reader looks first ("26 ... 11 ... 70"), and the strongest objection left in the prior round was weight. Two opposite misreadings follow:
- **Toward "works".** "Yes" is the same for single runs (Shortcuts, Kundu, Collective CAI), single resampled transcripts (the incidents) and four-seed Model Spec midtraining, so 26 rows look equally solid. With no direction column, a reader cannot tell that several "Yes" rows (Red teaming 2022, Opus 4 card, Feature steering) are complicating results.
- **Toward "doesn't".** About 15 of the 70 "No" rows are documents cited for a statement, not tests (for example the Elections post, the Claude 2 and 3 cards, Deprecation commitments, the Institute agenda, the constitution itself). They inflate the "uncontrolled" share.

**Remedy.** Either drop the count sentence, or rewrite it to say what the count does not measure: "a 'Yes' records design, not run count, sample size or direction; several 'No' rows are documents cited for what they state". Option (a) in the restructure memo, dropping statement-only rows, would also fix the second misreading.

#### E5. Inconsistent codings in "Varied under control?" and "Models" (moderate; mixed direction)

**Location.** At-a-glance table.

Each bullet below gives a coding, its comparison, and which way it pushes:
- **Persuasiveness "Yes: four prompts" against Sabotage evaluations "Partly: three saboteur prompts".** The saboteur prompts "differ mainly in one guideline"; the persuasion prompts differ by whole strategies. Backwards, if anything.
- **Opus 4.5 card "Partly: policy intent stated" against Many-shot jailbreaking and Opus 4 card "Yes".** All three are with-and-without comparisons of a single wording; the Opus 4.5 entry itself says "Varied: the policy's wording". This deflates a result that favors text.
- **Prompt injection defenses "No (with a classifier)" against Teaching Claude why "Partly: a pipeline step" and Petri 2.0 "Partly: rewrite bundle".** All three bundle text with something else. The study homed in Complicating gets "No"; the positive-leaning Teaching Claude why gets "Partly". This inflates "works" slightly.
- **Sleeper Agents and Sycophancy to subterfuge "None varied / No" against the incident reports "Yes: inserted sentences in replays".** Both older studies inserted hand-written sentences into reasoning with everything else fixed (0.24% to 54.43% or 0.00%; reversing a policy, line 325 and line 333). This deflates evidence that written text in context drives behavior. "Partly: sentence inserted in reasoning" would be consistent.
- **Subliminal learning "Yes: teacher's trait".** The student, the coded reader, never reads the text (line 327). This inflates the count. Suggest "Partly: teacher's prompt, not read by the student".
- **Constitutional AI "Partly: number of principles sampled".** That sweep held everything else fixed (a null), so it is a "Yes" on the number. Write "Yes: number of principles; main result not text-controlled".
- **"Models": Global workspace "Production (Haiku 4.5, Sonnet 4.5)" against Misaligned reward seeker "Research (from Opus 4.8)".** Both fine-tune a released model into a research variant. The positive-leaning study is labeled Production and the complicating one Research. "Production lineage" for Teaching Claude why has the same issue. Given the lead's "None of the five concerns a deployed production model", these labels can suggest production evidence the page denies. Use "Research (from Haiku 4.5)" and "Research (from Sonnet 4 and Haiku-class checkpoints)".

**Remedy.** Add one coding rule to the table's intro: "Yes" means only the text differs between compared arms, whoever reads it; "Partly" means the text is bundled with another change or varied only in development runs. Then recode the cells above. The net count moves by about two.

#### E6. Evaluation awareness consolidated in Section 4 (moderate; tilts toward "doesn't")

**Location.** "Evaluation awareness as a limit on all of the above", lines 426 to 433; Section 8 pointer at line 654.

**Argument.** The old Section 4 had both sides in full, including the evidence that bounds awareness: the workspace ablation ("one causal contributor", most still declined), Anthropic's 6% and "doubt ... fully explains", and the reward seeker's "no correlation". Now full entries go only to evidence that awareness props up measured adherence:
- Sonnet 4.5, with Pan and Greenblatt's "up to about 90%";
- Haiku 4.5;
- the Opus 4.6 and Mythos rates;
- Opus 4.7's contingent honesty;
- a newly added pointer for 55.1% against 6.5% blackmail.

The bounding evidence is reduced to a pointer without numbers ("most rollouts still declining", "rose without correlating"). Petri 2.0's 47.3% awareness drop with misbehavior "broadly similar" (line 370) is not mentioned in the group. The Section 8 pointer (line 654) lists only the inflating results.

**On the other side.** The Sonnet 4.5 entry keeps "portion, but not all" and "genuinely more aligned", and the lead keeps both sides.

**Remedy.** In the pointer bullet at line 432, restore three short quantities:
- "0 to 13 of 180, awareness 'one causal contributor'";
- "no correlation across 1,300 scenarios";
- "Anthropic's 6% and 'doubt that evaluation awareness fully explains'".

Then add a clause for Petri 2.0: "a realism rewrite cut verbalized awareness by a 47.3% median relative drop with misbehavior 'broadly similar' (Petri 2.0 entry, above)".

#### E7. The Section 7 table's chief limits drop the limit specific to each row's result (moderate; tilts toward "works")

**Location.** Lines 572 to 585.

**Argument.** The "Chief limit" column often gives a general limit and drops the one that bears on the number in the "Main reported result" cell beside it:
- **Constitutional AI.** The result cell says "rarely evasive", but the limit that bears on evasiveness (crowdworkers were told to prefer the less evasive response, unlike in the human data) is gone from the row.
- **Teaching Claude why.** The result cell says "perfect agentic-misalignment scores since Haiku 4.5". The limit omits the confound that most directly explains that series: the only production models trained on honeypot-like data were Sonnet 4.5 and Haiku 4.5, where the series begins. It also omits the ablation that raised blackmail from 0 to 13 of 180. Both were in the old Section 7 Limit.
- **Agentic misalignment.** "Did not prevent the behavior" is softer than the restored caveat, "did not come close to preventing" with both goal and threat present.
- **Constitutional Classifiers.** The result cell includes "a small rise in refusals". The limit omits that the bug-bounty prototype refused about 44% of Claude.ai traffic and that one public-demo jailbreak was judged universal.
- **Inoculation prompting.** The side effect (two of six models followed requests for the behavior more readily) is absent.

**On the other side.** A cell cannot hold everything. But each omission is the limit on the number in the same row.

**Remedy.** Rewrite these five "Chief limit" cells:
- Constitutional AI: "crowdworkers told to prefer less evasive responses";
- Teaching Claude why: "series begins with the first models trained on honeypot-like data; 'may be confounded'";
- Agentic misalignment: "did not come close to preventing it with goal and threat";
- Constitutional Classifiers: "prototype refused about 44% of traffic; one universal jailbreak in the demo";
- Inoculation prompting: add "in two of six models, more compliance with requests for the behavior".

#### E8. The nuance Section 7 lost as a table (minor)

The old Section 7 grouped methods by mechanism (training, classifiers, inference-time, adherence against a constitution), which signalled that a classifier "does not change the model" and that inference-time results are a different kind. The table's "Kind of text" column only partly replaces this. Remedy, optional: sort rows by kind instead of by date, at no word cost.

#### E9. Placements checked and accepted (minor)

- Alignment faking under Wording; its complicating result is in full in the home (subject to E1).
- Opus 4 card anti-hacking under Complicating; the Section 2 pointer is balanced.
- Welfare regard under Self-reports; the home keeps "20 rollouts a cell".
- Why some models fake alignment and Global opinions under Complicating; both state their text-moves-behavior result too.
- The incident group's order is balanced: inserted instructions come first in both entries, mostly supportive in one and mostly not in the other.

#### Summary of direction

- **Toward "works":** E1, E2 and E7, plus parts of E5 (Subliminal learning, Teaching Claude why against Prompt injection, Global workspace "Production").
- **Toward "doesn't":** E6, plus parts of E5 (Opus 4.5 "Partly"; Sleeper Agents and Sycophancy to subterfuge "No") and E4's padded "No" count.
- **Dampening both directions:** E3.

E1 is the largest single shift because it touches the section the page tells readers to weigh. The remedies are additions of numbers and labels, about 250 words in all, and none needs a change of home.


## Response

### Evidence map restructure: respondent

Page: `wt-emap-restructure/app/content/library/written-principles-and-model-behavior.md` (branch `emap-restructure`, not committed). I edited only this file, by hand with Edit; no script rewrote it. All homes are unchanged and no whole entries were restored. Every number and quotation I added was copied from the page's own home entry (already checked against the notes in earlier rounds), or checked again in the note where noted below.

Bins: **A** accepted and fixed; **AP** accepted in part; **R** rejected with reason; **O** outside scope.

#### Audit memo (01-audit.md)

| Item | Bin | What changed |
|---|---|---|
| D1 over-caution label | A | S8 pointer now says "for Opus 4.7", "a failure mode in the lowest-scoring transcripts of synthetic conversations graded by Claude Opus 4.6 seeded with the constitution" (Before's label and limit). |
| D2 "only among its runs that add a line" | R | The S7 paragraph points to "What was varied" for the five swaps, and the lead holds the clause; the S3 home also says "among the four runs that add a line". Nothing to restore. |
| S1 inserted reasoning, S5 | A | S5 bullet now carries the numbers (0.24% to 54.43% or 0.00%), "not fully conclusive" and the "states the action to take" caveat (sleeper-agents note, line 76). |
| S2 backdoors "survived RL", S8 | A | Restored: the behavior did not appear on the training inputs in standard RL, and persisted through adversarial training that penalized it. |
| S3 Mythos 5 training cause, S8 | A | Added "and found no definitive root cause" plus "the evaluation behind the account is Anthropic's own". |
| S4 RLHF sweep, S8 | A | Pointer now gives 15% against at 50 steps to 10% in favor at 1,000, "one training run, with no error bars". |
| S5 judge prompts, S2 | A | Added 85.6% against 16.7% (Mythos Preview, 90 calls per condition) and the 18-transcript, author-ground-truth limit. |
| S6 scope instructions, S2 | A | Rewritten with numbers on both sides (see E3) plus "clearing a relatively low bar", the 1%/10%/62% baselines, one wording per condition, resampled single transcripts scored by LLM classifiers. |
| S7 MSM pointer, S3 | A | Added: midtraining-against-none, not two texts, no matched control corpus; open-weight, supervised only, Claude-graded. |
| S8 facts learned from documents, S3 | A | The confound and the base-model finding are stated in S3, with a pointer to the S8 entry. |
| S9 Collective CAI Elo gap | A | S2 pointer (also "one model each"), S7 table result cell, and S7 paragraph ("no significant difference on most measures, a BBQ difference untested for significance and a harmlessness Elo gap, just significant, in the Anthropic-written constitution's favor"). The wrong "no significance test" is gone. "Standard" = the 58-principle Anthropic-written constitution (collective-constitutional-ai note, line 35). |
| S10 reward-seeker, S2 | A | Added 97.1% to 22.9%, 4.0% to 18.9%, "one run of training, with no variance reported". |
| S10 Welfare regard, S2 | A | "nearly all" replaced by 100% for both peers, 2% and 0%, 57% and 18%, 20 rollouts a cell. |
| S10 inoculation side effect, S8 | A | Added "others showed no significant difference or complied slightly less; small open models, partly single runs for the side-effect tests". |
| S10 agentic prompts, S8 | A | "built by red-teaming Claude models" plus the Llama 4 Maverick none-to-12% example. |
| S10 momentum, S8 | A | 90% to 40% and the single-transcript, LLM-classifier limit. |
| S10 S8 intro clause | A | Restored "do not show which text, if any, would have prevented the actions". |
| S10 Teaching Claude why "largely responsible", S8 | A | Now "the authors' inference from evidence that includes" the name result. |
| S10 S7 table, Teaching Claude why | A | Chief limit now says the production claim compares model generations (with E7). |
| S11 added hedge | R (no change needed) | Supported by constitutional-classifiers note, line 109 ("The authors suggest"). |
| T1 Sleeper Agents, Sycophancy to subterfuge | AP | Recoded, Kind "Sentence(s) inserted in hidden reasoning", Reader "Trained model". Coded **Yes**, not "Partly": under the written rule only the inserted text differs between arms (Figure 25; Appendix E), the same design as the incident replays, which are "Yes". |
| T2 Constitutional Classifiers, Next-generation | A | Reader "Feedback model; classifier (prompt wrapper)" and "Feedback model". |
| T3 Model-written evaluations | A | Reader "Generator model" (the intro's reader list now defines it). Varied: "Partly: persona phrasing, across different datasets", since the phrasings belong to different behavior datasets (note, line 104). |
| T4 Petri, Petri 2.0, Bloom | A | "Auditor model; judge", "Auditor model", "Evaluator model; judge" (Bloom's evaluator runs the rollouts, bloom note line 21). Intro's reader list extended. |
| T5 Subliminal learning count sentence | A | Reader now "Teacher model (the student never reads it)"; the count paragraph says the teacher's prompt "reaches the student only through filtered generated data". |
| T6 undefined "Open" | A | Defined in the table intro: open-weight models from other developers, which some studies fine-tune; "Research" now explicitly Anthropic models. |
| T7 Reasoning models don't always say | A | "Open and production" (DeepSeek R1). |
| T8 HHH prompt, Red teaming 2022 | A | "Prompt (example conversations)". |
| T9 Global workspace | R | The row's text is the constitution's principles in reflections, and the note reports no arm without them; the phrasing observations are about other text (instructions) and about representations, not behavior. Stays "No"; its Models cell was corrected (E5). |
| N1 "only two analyses" | A | "These two analyses and the unintended-actions report below are the collection's only entries about actions on real systems." |
| N2 Global workspace row in S7 table | O | Owner's judgment. Kept: it is a method built on written principles with a reported positive result, and its row states its two main limits. |
| N3 to N5 | R (no change needed) | N3 is handled by the recoding; N4 and N5 are supported or framing only, as the audit says. |

#### Emphasis memo (02-emphasis.md)

| Item | Bin | What changed |
|---|---|---|
| E1 Section 8 pointers without numbers | A | Pointers now carry the headline number and the key limit in one sentence: alignment faking (quote plus the AUROC 0.62 classifier caveat; the note gives no number for this variant), Shortcuts (single run per framing), reward seeker (4.0% to 18.9%, one run), inoculation (two of six, partly single runs), RLHF sweep (15% to 10%, one run), momentum (90% to 40%), AISI (16 edits; 3 of 25), agentic prompts (none to 12%). |
| E2 bold run-in labels | A | MSM and Teaching Claude why sub-labels are now italic, as in the incident entries. Section 2's first heading reads "Controlled comparisons of principle texts in training, with Model Spec midtraining's other results", its intro says the largest effect compares midtraining with none, and that sub-label reads "Midtraining against none (not a comparison of texts)". Teaching Claude why now sits under its own heading ("Teaching Claude why: results in research models, a production claim and an account of the cause"), which closes the intended-direction group before it. |
| E3 incident pointers | A | S2 pointer gives both directions (69% to 0% and 23%; 90% to 40%; abort clause 46% then none; 16 edits; 3 of 25; 5% against 95% to 100%, baselines 1%, 10%, 62%). S8 AISI pointer gives the 16-edit and 3-of-25 results. Home stays in Evaluation. |
| E4 count invites vote-counting | A | Added the not-a-vote sentence (ignores seeds, run counts, sample sizes and direction; a single run counts like four seeds; several "No" rows are documents cited for what they state). Statement-only rows kept, since the table's job is to list every study the map relies on. |
| E5 inconsistent codings | AP | One rule written and applied to all 107 rows. Opus 4.5 to "Yes"; Prompt injection to "Partly"; Constitutional AI to "Yes: number of principles sampled (main result not text-controlled)"; Sleeper Agents and Sycophancy to subterfuge to "Yes" (see T1); Global workspace Models to "Research (from Haiku 4.5); production (Sonnet 4.5, for the lens and ablation)"; Teaching Claude why Models to "Research (from Sonnet 4 and Haiku-class checkpoints); production claim across generations". Not as proposed: Persuasiveness stays "Yes" and Sabotage goes **up** to "Yes" (each compares prompts with everything else fixed; sabotage note lines 52 and 78), and Subliminal learning stays "Yes" because the rule codes the text "whoever reads it" (the same basis as Model Spec midtraining, whose spec reaches the model only through generated text); the Reader cell now says the student never reads it. |
| E6 awareness group one-sided | A | The pointer bullet now has 55.1%/6.5% (with the faithfulness caveat), 71% to 3% and 0 to 13 of 180 with "the large majority" still declining and "one causal contributor", Anthropic's 6% and "doubt that evaluation awareness fully explains", 30% to 58% and no correlation across 1,300 scenarios, and Petri 2.0's 47.3% drop with misbehavior "broadly similar". The S8 pointer paragraph now names results on both sides. |
| E7 S7 chief limits | A | All five cells rewritten: Constitutional AI (crowdworkers told to prefer less evasive responses), Teaching Claude why (cross-generation; series begins with Haiku 4.5, one of the two production models trained on honeypot-like data; "may be confounded"; awareness suppression raised blackmail), Agentic misalignment ("did not come close" with goal and threat; one set of prohibitions), Constitutional Classifiers (44% prototype refusals; one universal demo jailbreak), Inoculation (two of six models). |
| E8 sort S7 by kind | R | The "Kind of text" column and the chief-limit cells already state the mechanism (the classifier row says it "does not change the model"); date order keeps the table parallel with the at-a-glance table. |
| E9 placements accepted | O | No action requested. |

#### Recoding

Definition (now under the table): "Yes" when the study reports at least one comparison in which only the text named under "Kind of text" differs between arms (presence, amount, placement, content or wording), whoever reads it; "Partly" when versions of that text are compared but the arms also differ in something else, or the comparison is informal (development runs, or many generated prompts not compared by content); "No" when no compared versions of that text are reported. "Open" is defined in the table intro.

Changes beyond those the reviewers named, made to apply the rule to every row:
- To "Yes": SHADE-Arena (nine monitor prompts), Introspection (prompt variants), Constitutional Classifiers (harmless lists added or removed, Appendices E.5 and E.6), Persona vectors (graded system prompts, Section 3.3), Data poisoning (100, 250 or 500 poisoned documents, Section 3.1, not a governing text).
- To "Partly": Forecasting rare behaviors (about 100,000 generated prompts, not compared by wording), Project Vend phase two (the CEO agent's instructions arrive with the agent, before and after), Economic primitives (two prompts, in development validation).
- The count paragraph now says nine "Yes" rows vary a text used in training (the lead's five swaps, Constitutional AI's number of principles, Constitutional Classifiers' lists, data poisoning, subliminal learning's teacher prompt) and 27 vary text at inference time. The lead's "five experiments" sentence is unchanged: it concerns texts written to govern behavior swapped whole, which the count paragraph distinguishes.

Counts: before 26 Yes / 11 Partly / 70 No; now **36 Yes / 8 Partly / 63 No** (107 rows; parsed from the table). The only sentence citing the counts is the paragraph under the table; no other sentence on the page cites them.

#### Final figures

- Words (wc -w, whole file): 30,351 (was 28,993).
- Quotations: every quoted string on the page appears character-exact on the previous page except the five column labels ("Kind of text", "Partly", "Reader", "Varied under control", "Yes"). Numbers: none lost; new numbers are only "107" and "63" (counts) and "6.3.2.3," (a punctuation artifact of an existing citation).
- Tests: see below.

#### Tests

Run from the worktree root with `.venv` Python (log: `memos/emap-restructure/03-tests.log`):
- `tools/search/test_search.py`: 492 articles; 0 failures.
- `tools/search/test_parity.py`: 1575 typed queries compared; 0 differ.
- `bin/checks.py`: CHECKS OK (pages 506, bad []; assets 629, missing []; no nested lists; em-dash warnings only in claude-mythos-preview-system-card.md and pilot-sabotage-risk-report.md, which this round did not touch).

#### Ledger line

```
written-principles-and-model-behavior	research-1	restructure respondent: 2 reviews sorted (audit 01, emphasis 02); caveats rejoined to results in pointers (S2, S3, S5, S8), numbers on S8 and incident pointers, awareness group both ways, S7 chief limits, Collective CAI Elo gap; table recoded by one written rule (36/8/63) with a not-a-vote sentence
```


