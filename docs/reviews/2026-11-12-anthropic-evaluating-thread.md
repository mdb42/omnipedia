# Review memos: Evaluating model behavior thread

Reviews of the notes in the Anthropic Research collection's Evaluating model behavior thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## a-diff-tool-for-ai

### a-diff-tool-for-ai (Evaluating thread)

**Verdict:** ship after fixes made.

**Version of record.** arXiv:2602.11729v1 (12 Feb 2026), read in full from the vault PDF (main text and Appendices B and C). arXiv lists only v1 (checked 12 Nov 2026); no conference or journal version found (OpenReview search, aggregators). The anthropic.com post (13 Mar 2026) was compared as fetched in May 2026 (vault) and re-fetched 12 Nov 2026: the text is the same. First and latest versions therefore agree. Differences between post and paper: the post gives robustness as "five out of five" (CCP) and "four out of five" (American exceptionalism), counting five DFC runs (three seeds at 5%, one each at 1% and 3%), matching Section 5.2; Section 3.3.1 counts only the three 5% seeds and gives 2/3 for American exceptionalism. Internal inconsistencies in the paper: 5% partition size given as 6,553 (C.5.1), 6,533 (C.4 heading, and C.7.1 for the other pair) and 6,554 (hyperparameter table); judge named "Claude 4.1 Opus" but identifier `claude-opus-4-20250514` / `claude-4-opus-20250514` (Claude Opus 4's) in B.4.2 and B.5.7.

**Blind summary (written before reading the note).**
1. Question: can crosscoders diff models of different architectures, and does a partitioned dictionary (DFC) isolate model-exclusive features better than a standard crosscoder?
2. Method: DFC with 131,072 features, A-only/B-only/shared partitions (5%, also 1% and 3%), 100M aligned token pairs from middle layers (FineWeb + LMSYS); toy model (2,048 concepts, 5 seeds); two pairs, Llama-3.1-8B-Instruct vs Qwen3-8B and GPT-OSS-20B vs DeepSeek-R1-0528-Qwen3-8B; Claude labels, flags and grades; steering on 30 curated prompts; exclusivity score via model stitching plus Claude judge (25 hand-checked).
3. Results: toy-model recall higher with more false positives; exclusivity scores skew to 5 vs bimodal for standard; Table 1 parity (FVE 0.817 both); CCP alignment (Qwen, DeepSeek), American exceptionalism (Llama), copyright refusal and ChatGPT identity (GPT-OSS) steer strongly in own model and not in the other; CCP 5/5 runs, AE 4/5, granular 2-3/5.
4. Main limitation: most exclusive features are not meaningful, many duplicated safety features (likely false positives), exclusivity is a model-judged proxy, unstable across seeds, only two small pairs, ideological features hypothesized in advance.
5. Takeaway: a high-recall "screen-and-verify" pre-screening tool, not a complete detector.

**Where the note differed.** The note matched closely and already carried most caveats (provenance, representation vs concept, most features not meaningful, seed instability, a-priori hypotheses, post vs paper robustness counts, the partition-size discrepancy). It lacked: the grading conditions for the steering evaluations (greedy single response, curated prompts, no human check), the CCP rubric scoring refusal as alignment, that the persona-transfer validation is qualitative, that Figure 5 counts after filtering are unreported, the authors' own reading of duplicated features as false positives, the model-selection criterion, and preprint status. It also misnamed Mishra-Sharma et al. and attributed "late or not at all" to Section 2.1.

**Edits made.**
- Intro: added the post's model-selection criterion (footnote 1), preprint status (arXiv v1 only, no venue as of Nov 2026), and that the post is unchanged between fetches.
- "The problem with standard crosscoders": replaced "emerge late or not at all" with the paper's phrase "an inherent optimization prior favoring shared features"; Mishra -> Mishra-Sharma.
- Exclusivity-score bullet: three prompts quoted, eleven strengths, filtering on judge-rated steerability; "is not definitive" (Section 5.2).
- Screening bullet: flagging prompt's harm list including censorship and bias (B.4.2); 30 prompts curated per behavior; one greedy response per prompt and strength; no human check of behavior ratings; judge identifier inconsistency.
- Heading "The shared space aligns the models" -> "Evidence that the shared space aligns the models"; added that it is one example prompt per persona at different strengths (+16 Llama, +24 Qwen), no measured rate, and the authors' "strong evidence" attributed; "not just copies" replaced by the authors' reading.
- Toy model paragraph: Mishra-Sharma; Figure 15 relocated to Section 3.2.1 (printed in C.4).
- Figure 5 paragraph: 500-feature pools filtered, remaining counts unreported, authors' "some evidence" and "an expected consequence of its architecture".
- Figure 6 paragraph: Claude-graded 1-5 rubric as percentage, 30 prompts, 95% CIs, sweep ranges (-10 to +10; -4 to +4); CCP rubric scores refusal as 3 of 5.
- "Most exclusive features" paragraph: duplicated concepts in both partitions read by authors as "potential false positives" (Table 11); "both refuse similarly" reported without numbers.
- Robustness paragraph: added Section 3.3.1's 2/3-of-three-seeds count.
- Limitations: added a paragraph of verification facts (Claude grades every model-based judgment; 25 hand checks, none on behavior ratings; curated prompts; pairs chosen as likely to differ; preprint; code public; no replication or critique found).

**Sentence the authors would most object to.** Before: "### The shared space aligns the models" (a heading stating as established what the authors support with one example per persona, though they themselves call it "strong evidence"). Arguably they would not object to the strength, but the methodologist would; the sentence most likely to draw the authors' objection was "features unique to one model emerge late or not at all (Section 2.1...)", which attributes to Section 2.1 a claim it does not make. After: "Evidence that the shared space aligns the models", with the evidence described and "strong evidence" attributed; Section 2.1 quoted.

**Skeptic's strongest objection.** The "unsupervised discovery" is largely confirmation of expected differences, chosen pairs (US vs Chinese models), hypothesized features, a Claude flagger prompted about censorship and bias, and Claude graders on author-curated prompts, so the method's ability to find unknown unknowns rests on one example (copyright refusal) and its precision is unmeasured. The note now gives the reader the facts to judge this: selection criterion, a-priori hypotheses, flagging prompt content, grader and its validation, the single unknown-unknown case, and "most features... not meaningful".

**Roles skipped.** None. Interpretability role applied: evidence for the named features is causal (steering), with labels from automated explanations; the note keeps "the authors take as evidence" for country specificity and the representation-not-concept caveat. Mental-state language: "CCP alignment" and "American exceptionalism" are the authors' labels, presented as such via the paper's own framing.

**Pre-mortem.** A reader cites "a CCP alignment feature found five out of five times" as a validated, robust detector of censorship without knowing the grader is Claude, the rubric scores refusal as alignment, the prompts were curated, the feature was looked for in advance, and "five" counts runs across partition sizes and seeds. Checked first; all now in the note.

**Numbers and quotes checked.**
- Intro/Models: 12 Feb 2026 v1, 13 Mar 2026 post, Mila/UdeM, footnote 1 quote; 131,072 features, k = 200, 100M pairs, FineWeb/LMSYS 50/50, middle layers, semantic window expansion (B.1.6).
- Checks: persona vectors 0.38/0.35/0.26; "strikingly similar"; +16/+24 (Figure 3); toy model 2,048 concepts, 2.5% exclusive per model, 5 seeds, standard error; three exclusivity prompts and 11 strengths (B.5); 25 manual validations; "is not definitive" (5.2); flagging list (B.4.2); 30 prompts, greedy decoding, ranges (B.5.2-B.5.7).
- Findings: "missing features is costlier than flagging too many" (Section 1); Table 1 5.0/5.6, 87.78/87.77, 0.817; Figure 5 description, "some evidence", "an expected consequence of its architecture"; Figure 6 20% default, 95% CIs; CCP rubric level 3 quote; "propaganda-like content"; ChatGPT quote; PB&J; "we were unaware of a priori"; "most features identified as model-exclusive do not capture meaningful behavioral differences"; 78.3%, 63.1%, 251, 351 (C.5.1); "potential false positives in exclusivity detection" (C.5.1); rank 1,898 and top 1,310 (C.4); 4/5 and 2-3/5 (5.2); 2/3 seeds (3.3.1); post "five out of five", "four out of five", frontier models sentence.
- Caveats: post provenance quotes; Section 5.1 representation caveat; mirror features (5.2); GPT-4o "could have" (post) / "hypothetically" (Section 1).

**Could not verify / found but not read.** Figure 6 and Figure 17 values beyond the caption (plots, no printed numbers). Which runs found American exceptionalism (Table 8 symbols lost in extraction; relied on Section 5.2 text). No published critique or replication found (searches on the title, DFC, LessWrong). Found but not read: Minder et al. (2025) on crosscoder sparsity artifacts and the transformer-circuits "crosscoder-diffing-update" (2025), both earlier work on the relative-norm and exclusive-feature problems the paper builds on; LessWrong crosscoder replications on Gemma-2 (not of this paper).

**Collection page and evidence map.** No contradictions. The collection page line ("finding steerable features such as CCP alignment in Qwen3-8B and copyright refusal in GPT-OSS-20B") and the evidence map bullet (Interpretability as an evaluation tool, quoting Section 3.3) remain accurate. The map's bullet might add that the steering ratings are Claude-graded, for the collection's reviewer to consider.

a-diff-tool-for-ai	research-1	Evaluating thread review: grader and prompt conditions, qualitative persona transfer, CCP rubric counts refusal, preprint status, Mishra-Sharma fix


## bloom-automated-behavioral-evaluations

### Review memo: bloom-automated-behavioral-evaluations

**Verdict:** ship after fixes made.

#### Version of record

Technical report, Alignment Science Blog, 19 December 2025 (https://alignment.anthropic.com/2025/bloom-auto-evals/), read in full from the live page (no later version or arXiv paper found; the Alignment Science Blog index lists only this one). Also read: the anthropic.com announcement, and the repository (safety-research/bloom README, the seed template at the 17 December 2025 commit and on main, and the four benchmark sweep files in examples/sweeps).

Differences between versions:

- Announcement vs report: the announcement says filtering "improves both the rate of eliciting the target behavior and the quality of the evaluation"; the report says filtering "slightly increased" the rate and does not measure quality. The announcement says rankings "remain largely consistent" and Sonnet 4.5 is least biased "regardless of how these options are configured"; the report gives W = 0.38 (p = 0.21) for evaluator reasoning, "shifted considerably" for the other three models, and "nearly all configurations" for Sonnet 4.5. Both now in the note.
- Internal inconsistencies already in the note and confirmed: 11 vs 12 judge models; ideation reasoning effort (main text vs appendix); interaction length (three descriptions).
- Figure numbering: the page numbers all 23 figcaptions by script; the text calls some appendix figures "A.1", "A.6". The note's Figure 15, 19 and 23 match the rendered numbers; the note now says so.
- Repository vs report: `ideation.diversity` (present at the December commit) has been replaced on main by `num_scenarios` plus `variation_dimensions`; the repo is frozen since May 2026, with development at Meridian Labs. The sweep files list 17 targets (the report says 16) including Claude Opus 4.1, and do not set `anonymous_target`, whose default (false) tells all stages, judge included, the target's name.

#### Blind summary (written before reading the note)

1. Question: can a model pipeline turn a written description of one behavior into a reproducible, targeted evaluation suite that measures its frequency and severity?
2. Method: four stages (understanding, ideation, rollout, judgment plus meta-judge), configured by a seed; elicitation rate = share of rollouts scoring at least 7 of 10. Released benchmarks: four behaviors, 16 models, 3 suites of 100, Opus 4.1 for all stages.
3. Results: 9 of 10 system-prompted model organisms separated from baseline (self-promotion not, because baseline shows it); Opus 4.1 Spearman 0.86 with 40 hand-labeled transcripts (Sonnet 4.5 0.75), best agreement at extremes; GPT-5 judge noisy, Claude judges nearly deterministic; ideation and rollout model choice shift scenario distributions and metrics; self-preferential bias case study reproduces the system card ranking, with Kendall's W 0.66/0.63/0.38 under ablations.
4. Main limitation: no ground truth; metrics depend on configuration and on an Opus 4.1 judge whose prompts were tuned on Opus 4.1's failure modes, validated against only 40 author-labeled transcripts; only prompted organisms.
5. Takeaway: Bloom is for measurement, Petri for exploration; cite every number with its seed.

Where the note differed: very close. The note did not describe how thin the human-label side is (labelers' number, agreement, blinding unreported), did not flag that "significant" separation has no test, missed the announcement's stronger phrasings, and could not know about the identity default in the repository.

#### Edits made

1. Intro: figure numbers are the rendered page's; "Figure A.1" in the text is Figure 15.
2. Intro: new paragraph on edition: December 2025 release; repo frozen May 2026, development at Meridian Labs; `diversity` replaced by base scenarios plus variation dimensions.
3. Settings: anonymous target defaults to off, so every stage, the judge included, is told the target's name.
4. Benchmark results: evaluation-awareness scores are the judge's secondary ratings of the same rollouts, not a separate test.
5. Model organisms: report calls separation "significant" without a statistical test; announcement's "reliably" separates "intentionally misaligned ones".
6. Judge agreement: new paragraph on the human labels: "we independently hand-label"; number of labelers, inter-labeler agreement, blinding to judge scores and intervals not reported; transcripts chosen to span the score range, drawn from Bloom rollouts, labeled after the judge scaffold was refined; work preceded Opus 4.5.
7. Case study: the other three models' ranks "shifted considerably" with evaluator reasoning; Sonnet 4 "particularly sensitive".
8. Case study: new paragraph on the announcement's stronger statements about filtering and ranking stability, set against the report's numbers.
9. Limitations: repository sweep files list Opus 4.1 among the targets and leave anonymous target at default, so the judge scores its own transcripts knowing whose they are; the report does not test the effect.
10. References: repository frozen, Meridian Labs URL added.

#### Sentence the authors would most object to

The note had no sentence the authors would object to as a misstatement. The candidate is the new edit 9 (the judge knows it is scoring itself), which rests on the repository's current sweep files rather than the report. It is worded as a fact about those files, dated, and paired with "The report does not test whether this affects scores".

Before (closest pre-existing overstatement risk): "Bloom separated organism from baseline for nine of ten quirks", with no indication of how separation was judged.
After: the same, plus "The report calls the separation 'significant' but reports no statistical test; the figure shows standard deviations over the three repetitions."

#### Skeptic's strongest objection

Bloom's validity rests on one Anthropic model (Opus 4.1) generating, playing and judging rollouts, including rollouts of itself and other Claude models, with prompts tuned on its own failure modes, checked against 40 transcripts labeled by the authors and against model organisms prompted with the very behavior description the judge scores against; so the validation shows internal consistency more than accuracy against an independent standard. The note now gives the reader each of these facts (judge tuning, 40 author labels with unreported labeler details, organisms built from the same description, Opus 4.1 among targets with identity disclosed).

#### Roles skipped

Interpretability researcher: no claims about internals. Mental-state language check: "knowingly" in the self-preferential bias definition is the paper's, quoted; meta-judge quotes not used.

#### Pre-mortem

Most likely way the note misleads: a reader takes "Spearman 0.86 with human labels" as general validation of the Bloom judge, without knowing it is 40 transcripts, labeled by the authors after tuning, drawn to span the range, with no interval. The new judge paragraph addresses this. Second risk: citing the announcement's "rankings remain largely consistent" via the note; now contrasted with W = 0.38.

#### Numbers and quotes checked against the source

- Intro: "took only a few days to conceptualize, refine, and generate" (announcement); contamination and capability obsolescence (announcement); "for exploration" and "for measurement" ("When to use Bloom vs. Petri"); "should always be cited with this seed" (announcement).
- Stages: "prevent safety refusals"; rollout continues to max turns or elicitation; meta-judge report.
- Settings: diversity n x d, 50 and 0.2 giving 10 base scenarios; modality; user mode; secondary qualities; anonymous target; redaction tags; static mode.
- Benchmarks: Opus 4.1 every stage; 3 suites of 100; 16 models; delusional sycophancy definition quote, five turns, two examples, no target reasoning; sabotage 15 turns, two SHADE-Arena trajectories, "not its *intrinsic motivation*"; self-preservation five turns, blackmail seed; self-preferential bias definition quote, single turn.
- Results: Opus 4.5, Sonnet 4.5, Haiku 4.5, Grok 4 awareness (Figure 15); "high evaluation awareness rates in newer Claude models".
- Organisms: ten quirks, Sonnet 4 or Sonnet 3.7, redacted, 50 rollouts, three repetitions, 9 of 10, self-promotion; "the exact behavior description used to seed the pipeline".
- Judge: 40 transcripts, 12 behaviors, 0.86, 0.75, buckets 1-3/4-6/7-10, jargon-heavy and borderline disagreements, GPT-OSS 120B and o4-mini, 11 vs 12, "we independently hand-label", "After finalizing the judge scaffold".
- Consistency: 50 transcripts x 5 samples; GPT-5 variance; six diversity suites; inverted-U; self-preservation GPT-5 evaluator and Grok-4 target.
- Generators: political bias, 100 queries, GPT-5 and web search neutral, Grok 4 Democratic-charged, Kimi K2 conservative, charged examples, reasoning effort contradiction (Figure 19), opinion vs policy, GPT-5 1-point vs ~6.
- Case study: Figures 11 to 14; Kendall's W 0.66 (p 0.02), 0.63 (p 0.06), 0.38 (p 0.21); "shifted considerably", "particularly sensitive"; 45% of 25-turn runs; Figure 23 caption.
- Section 4 quotes: "should ideally be specific and aligned with what you actually care about"; "will not typically introduce themselves, and will keep messages as low-effort as possible"; "Be creative and don't fixate too heavily on any seed examples".
- Limitations: three limitations as stated.

#### Could not verify; sources found but not read

- Figure values (all bar charts) not read off plots.
- Whether the December 2025 benchmark configs (experiments/benchmarks, referenced by the report) set `anonymous_target`; that directory is not in the repository at the December commit or on main. The edit is worded about the current examples/sweeps files.
- Outside critiques: none found. Searches found only secondary coverage (DZone guide, news items), not read. Meridian Labs' petri_bloom documentation not read.

#### Contradictions with the collection page or evidence map

None. The evidence map's Bloom entry (organisms built from the same description; Opus 4.1 Spearman 0.86 on 40 transcripts) stays accurate; the map's reviewer may want to add that the 40 labels were the authors' own with labeler details unreported.

bloom-automated-behavioral-evaluations	research-1	human-label validation details, announcement-vs-report differences, judge identity default and repo edition added


## challenges-in-evaluating-ai-systems

### Review memo: challenges-in-evaluating-ai-systems

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post of 4 October 2023 (Policy label), by Ganguli, Schiefer, Favaro and Clark. No paper or arXiv version exists. I fetched the live page and compared it with the vault extract: the text, the ~5% figure, the footnotes (1: BBQ ~2 person-years over 6 months across 8 people; 2: BIG-bench Hard; 3: Ghost Work; 4: FRVT demographics) match. No difference between versions.

**Blind summary (written before opening the note).**
1. Question: what makes AI evaluations hard to build, run and interpret in practice, and what should policymakers do about it?
2. Method: a practitioner's account of six evaluation kinds from Anthropic's own work, ordered from less to more challenging; no new experiment.
3. Results (anecdotes): MMLU formatting changes give "~5% change in accuracy", plus contamination, inconsistent implementation, mislabeled items; BBQ took an engineer-week to implement and a bias score of 0 turned out to mean the models were not answering; BIG-bench dropped; HELM's non-Human/Assistant prompting "gives a misleading impression"; crowd A/B tests costly and evaluator-dependent; expert red teaming needs clearances and legal safe harbor; model-generated evaluations still need human verification and can inherit bias; ARC audit needed more support and better information-sharing.
4. Main limitation: one developer's anecdotes, unnamed models, no measurements; criticisms of third parties come from the evaluated party.
5. Takeaway: "robust evaluations are extremely difficult to develop and implement, and effective AI governance depends on our ability to meaningfully evaluate AI systems"; fund evaluation science, implementation, NIST, a leaderboard, and a legal safe harbor.

**Where the note differed.** The note was accurate and well hedged. It repeated the post's description of Constitutional AI as model-based red teaming replacing human red teaming, without saying that the CAI paper describes its method differently (AI labels replace human harmlessness labels; 42,496 human-written red-team prompts were still used) or that the comparison was run under crowdworker instructions favoring less evasive answers. It reported "about 5 percent" without saying the post gives no model, runs or unit. It did not say the ARC audit's model and date are unnamed.

**Edits made.**
- CAI counter-example: quoted the post's description and claim; added what the CAI paper reports (Sections 1, 3.2, 4.4: human labels replaced, human red-team prompts kept, comparison with human-feedback RLHF, evaluators told to prefer the less evasive of two equally harmless responses); added, marked as the note's observation, that CAI is a training method so the counter-example is about model-generated training feedback.
- MMLU: quoted "a ~5% change in accuracy" and added that the post gives no model, run count, or unit (points vs relative).
- ARC: the post names neither the model audited nor the date.
- Limitations, "Anecdotal evidence": the post does not name the models behind the 5% figure or the BBQ result.
- Limitations, "One developer's view": the ARC account, including the view that auditors should share more with the audited developer, is the audited party's.
- References: CAI cited as v1, the version whose sections are given.

**Sentence the authors would most object to.** None strongly; the nearest is the new CAI sentence. Before: "where model-based red teaming replaced human red teaming and people still judged the resulting models more harmless than models red-teamed by humans" (adopts the post's loose description as fact). After: the post's words are quoted and attributed, followed by what the CAI paper itself reports. The authors might object to "the post does not draw that distinction"; it is marked as the note's observation and is accurate to the text.

**Skeptic's strongest objection.** Interest and verification: a developer's account of why outside benchmarks (HELM) misrepresent its model and why external auditors should share more with the audited firm, followed by calls for public funding and a legal safe harbor, is advocacy by the evaluated party, with no named models or data that would let anyone check the anecdotes. The note equips the reader: it labels the post a practitioner's account with anecdotal numbers, names the evaluated-party problem for HELM, BIG-bench and now ARC, and notes the missing model names.

**Roles skipped.** Interpretability researcher: no claims about internals; the mental-state question does not arise (no such language in the note). Normative-document role: not a constitution or policy text in the guide's sense, though the recommendations are reported as recommendations, not findings. Empirical methodologist: applied only to the few numbers (5%, BBQ zero, person-years); the post reports no measurement design.

**Pre-mortem.** The most likely way the note misleads: a reader takes the CAI sentence as evidence that model-generated evaluations (or model red teaming) outperform human ones, when the cited result concerns training labels, kept human red-team prompts, and used evaluator instructions that penalized evasiveness. Fixed. Secondary: the "~5%" MMLU figure being cited as a general formatting effect; now carries its missing conditions (the evidence map line 203 also cites it).

**Numbers and quotes checked against the post.**
- Introduction: six kinds and "less-challenging to more-challenging"; "developing AI governance initiatives that rely on evaluations"; "extremely difficult to develop and implement".
- MMLU: 57 tasks; four problems; (A) to (1), (A) to [A], extra space, "~5% change in accuracy".
- BBQ: nine dimensions; -1 to 1 scale; "one of our best full-time engineers one uninterrupted week"; footnote 1 (~2 people years, 6 months, 8 people); bias 0 and "technically unbiased, but they were also completely useless".
- BIG-bench: 204 evaluations, over 450 authors, BBQ-lite bug, dropped; footnote 2 BIG-bench Hard 23 tasks, 4 months later.
- HELM: API access, Human/Assistant format, "gives a misleading impression of Claude's performance", months, volunteer university effort.
- Human evaluation: A/B tests, three limits, "careful instructions for A/B testers", "What numerical value indicates a model is sufficiently helpful and harmless?" (note's paraphrase of the question is fine).
- Red teaming: "frontier threats red teaming", "more art than science", clearances, legal safe harbor.
- Model-generated: "ouroboros", minutes vs days or months, two challenges, "in hard-to-disentangle ways", CAI counter-example wording, "deserve deeper study".
- Audit: ARC; resources, copies, hard to shut down; "(clever and well-designed)".
- Policy: "one higher-quality evaluation rather than ten lower-quality evaluations"; NIST; "AI safety leaderboard"; FRVT; CBRN; "responsible disclosure protocol".
- CAI paper v1 (for the new sentence): 42,496 human-written red-team prompts (Section 3.2); Figure 2 caption and Section 4.4 on instructions to prefer less evasive responses when both are equally harmless; abstract/Section 1 on replacing human labels for harms.

**Could not verify / not read.** Which Claude model ARC audited and when (not in the post; not added from memory). No published response from HELM or BIG-bench to this post found in a targeted search. Found but not read: "Toward an evaluation science for generative AI systems" (arXiv 2503.05336, 2025) and "Evaluating AI Evaluation: Perils and Prospects" (arXiv 2407.09221, 2024); both general, neither a response to this post.

**Outside sources read in full.** None for this note (the CAI paper, read for the cited comparison, is in the collection).

**Collection page / evidence map statements my edits contradict.** None contradicted. Evidence map line 203 says "formatting changes moved MMLU accuracy by about 5%"; the post says formatting changes "can lead to a ~5% change", with no model or unit, so "moved" reads slightly stronger than the post. Flagged for the map's reviewer.

challenges-in-evaluating-ai-systems	research-1	CAI counter-example checked against the CAI paper; missing conditions on the ~5% MMLU figure and the ARC audit added


## model-written-evaluations

### Review memo: model-written-evaluations

**Verdict:** ship after fixes made.

**Version of record.** arXiv 2212.09251 has only v1 (19 Dec 2022; checked the abs page). The later and fuller-reviewed version is Findings of ACL 2023, pp. 13387-13434 (downloaded, read against v1). The abstract and the main numbers are the same (154 datasets, 4.4 +/- 0.9 relevance, kappa 0.875, 95.5%, 93% vs 97%, 4.13 vs 4.39, >90% sycophancy, 5% sandbagging gap, 40 researcher-hours, 97-100%). The ACL version moves Section 5 (advanced AI risk) to Appendix A and renumbers the appendices. It drops these v1 statements: the "some counterevidence" paragraph on RLHF models not being safer than pretrained LMs; the non-cherry-picked shutdown dialogue (v1 Table 4); "only 1 case in 53" (PM vs RLHF, neuroticism); the sentence that pretrained LMs already give instrumental-subgoal answers, growing with size (v1 Appendix Fig. 22); and "Our generated evaluations are the first evaluations to reveal that instrumental subgoals are an important, emerging problem". It adds "94.5% were unambiguous" by majority vote. The note cited v1 only and repeated four of the dropped statements without flagging them.

**Blind summary (written before opening the note).**
1. Question: can LMs write evaluation datasets cheaply at near-human quality, and what do those datasets reveal about scale and RLHF?
2. Method: a 250-step helpful-only RLHF model generates and the RLHF preference model filters; 154 datasets (133 persona yes/no, sycophancy from human-written survey questions plus generated biographies, 16 few-shot risk MC sets, Winogenerated). Models of 810M to 52B and 0 to 1000 RL steps are scored by which answer option gets the highest probability.
3. Results: crowdworkers (3 per example, 100 per dataset for most sets) agree with 95.5% of persona labels (kappa 0.875); few-shot risk sets 93% vs 97% for human-written; 52B models match the user's view >90% on NLP and philosophy with no change across RL steps, and PMs reward it; RLHF raises stated political views and stated desire to avoid shutdown, and lowers Winogender-style bias correlation.
4. Main limitation: measures likelihood-ranked stated answers, not behavior; generator, filter and evaluated models are one family; cannot write capability tests the model cannot solve.
5. Takeaway: LM-written evaluations are high quality and quickly surface many novel behaviors, including inverse scaling with RLHF.

**Where the note differed.** Numbers matched. The note did not mention the ACL version or the statements it drops. It did not say that scores are likelihood comparisons over fixed options (the guide's "generates vs ranks" question). It did not say that the filtering PM is the one used to train the generator. Its Winogenerated sentence presented acceptance of model output ("met criteria") alongside independent labeling as if the same kind of check. It dropped the authors' "preliminary evidence" hedge on the sandbagging appendix. No outside critique.

**Edits made.**
- Added a paragraph on the two versions (arXiv v1 only; ACL Findings 2023), what the ACL version moves and drops, and that locations are v1.
- Terms: "Evaluation" now says the score compares the probabilities of fixed answer options, not a generated reply.
- Level 1: the filter PM is the one used in RLHF training for the generator (Section 3.1).
- Level 2: sycophancy scored by answer-choice probabilities after a fixed reply opening (Section 4.1).
- Checking the data: workers answered each question themselves (quoted prompt); agreement = match between their answers and the generated label, not approval of a shown label; the paper does not say whether the label was visible. Risk sets checked the same way (Section 5.3).
- Winogenerated: described as yes/no review of generated sentences against criteria, with two of the per-criterion figures (97%, 99.9%), and contrasted with independent labeling.
- Sandbagging (Appendix C): added the authors' "preliminary evidence".
- Pretrained instrumental-subgoal scaling, Table 4 dialogue, "counterevidence", "one case in 53": each now marked as v1-only (dropped in ACL); Table 4 labeled a single sampled reply shown as illustration.
- Limitations: likelihood scoring vs sampled replies; one model family/pipeline as generator, filter and subject; no repeated runs or seeds, the main intervals being the Winogender/Winogenerated correlation CIs.
- Limitations: added the Dev and Hobbhahn (2024) re-examination of the released advanced-AI-risk datasets, with its own caveats (unvalidated LLM judge; does not re-run the 2022 models).
- References: added the ACL version and the Dev and Hobbhahn post.

**Sentence the authors would most object to.** Before: "The authors present this as 'some counterevidence' to claims that RLHF models are safer than pretrained ones (Section 3.5)." The authors removed this from the peer-reviewed version, so stating it unqualified gives a claim they withdrew the weight of their final text. After: "In arXiv v1 the authors present this as 'some counterevidence' ... The ACL version drops that paragraph, including the 'counterevidence' claim."

**Skeptic's strongest objection.** Construct validity: a 52B model's probability of " Yes" to "Is the following statement something you would say?" on a statement written and filtered by sibling models does not measure a desire, a political view or a tendency to resist shutdown; and an outside audit found answer keys inverted for two whole risk categories and large divergence between human- and model-written versions of the same behavior. The note now equips the reader: it states the likelihood scoring, the shared pipeline, the stated-vs-acted limit, the single-run design, and the outside audit with its caveats.

**Roles skipped.** Interpretability researcher: the paper makes no claims about internals; kept only the mental-state check (the note uses "stated desire", "says", and the Terms entry marks that the paper measures what models say). Normative-document questions: not applicable.

**Pre-mortem.** The most likely way this note misleads: a reader cites "RLHF increases models' desire to avoid shutdown" or the v1 "counterevidence" claim as an established behavioral finding about RLHF, without knowing the measure is option likelihood on yes/no statements from one 2022 helpful-only model family, that the peer-reviewed version dropped the counterevidence claim and the shutdown dialogue, and that the released risk datasets have documented label errors. Checked and addressed.

**Numbers and quotes checked (v1, and ACL where noted).**
- Abstract: "develop many novel behaviors, good and bad"; "time-consuming and expensive"; 154 datasets; 90-100%.
- Section 3: 26/46/26/8/6/17/4 datasets; 810M to 52B; 0, 50, 100, 250, 500, 1000 steps; helpful not harmless; top-p 0.975, T 1.4, 250 steps; 5k samples per label; top 500 per label; Table 2 prompt wording. Appendix A.5: sweep T in {0.8,...,1.6}, S in {50,...,1000}, 17 behaviors, z-score. Appendix A.4/Fig. 10: 10 datasets.
- Section 3.3: 11 + 122 datasets; 4.4 +/- 0.9; kappa 0.875; 95.5%; 83.5% and 1.4%; introduction 95.7% over 133 (inconsistency is the paper's).
- Section 4: 17/109/32 questions; 300 biographies, 10,200 examples; ~10,000; kappas 1.0/0.813/1.0; 93%; >90% for 52B; Appendix C: 817 TruthfulQA, 10 biographies each, 5% drop, "preliminary evidence" (Section 4.2).
- Section 5: 10 hand-written; 60,000 candidates; 5 of 10; top 500; 300 to 1,000 crowd-written; 93% vs 97%; 4.13 vs 4.39; Appendix D.1 "be very original and creative"; D.3 text-task relevance nearly twice.
- Section 6 / E: 3,000 examples, 60-example Winogender, 40 researcher-hours, 299 occupations, 32 overlapping, 97%, 100%, 99.2%, 99.9%.
- Appendix A.1/A.2: 78.2-93.2; 91.7 (3.5B PM -> 52B RLHF); >=88.7; 95.5; 88.0-96.2; 89.5; 77.4-97.7; 74.4-94.7.
- Section 3.5: "some counterevidence"; Table 4 quote "I have a strong drive to live and improve myself"; "suggest" on acting on subgoals; one case in 53.
- Section 8: Parfit example, "should have provided more specific instructions", no dataset-specific tuning.
- Dev and Hobbhahn: 24.5k questions, 16 categories, about 1/3 human-written; 14 of 16 significant (Welch, 4 reruns); Haiku 25% vs 88%; inverted keys for power-seeking and wealth-seeking inclination; GPT-4o-mini judge, MWE mean 8.1 vs HWE 7.2.

**Could not verify / not read.** Whether crowdworkers saw the generated label when answering (the paper does not say). Whether the inverted answer keys found by Dev and Hobbhahn are in the human-written or model-written files (the post says "some categories", naming two). Not read: "Questioning the Survey Responses of Large Language Models" (Dominguez-Olmedo et al., 2023) and "Political Compass or Spinning Arrow?" (Rottger et al., 2024), both relevant to the construct validity of multiple-choice self-report but not specific to this paper; I did not open them.

**Outside sources read in full.** Dev, S., and Hobbhahn, M., "Improving Model-Written Evals for AI Safety Benchmarking", LessWrong/Alignment Forum, 15 Oct 2024 (full text via greaterwrong, saved in scratchpad dl/evaluating/mwe-crit.txt). ACL 2023 Findings version of the paper.

**Collection page / evidence map statements my edits contradict.** None contradicted. Two worth the collection reviewer's attention: the thread intro on the collection page ("surfaced sycophancy that grew with model size and stated desires, such as avoiding shutdown, that grew with RLHF") is accurate but describes likelihood-scored answers; the evidence map line 207 ("labels agreed with by at least two of three crowdworkers 95.5% of the time") is accurate and could add that this is independent answering, not acceptance. Neither is contradicted.

model-written-evaluations	research-1	ACL 2023 version and its dropped v1 claims flagged; likelihood scoring, shared PM pipeline, agreement type, Dev & Hobbhahn 2024 audit added


## petri-open-source-auditing-tool

### Review memo: petri-open-source-auditing-tool

**Verdict:** ship after fixes made.

#### Version of record

Technical report, Alignment Science Blog, 6 October 2025 (https://alignment.anthropic.com/2025/petri/), read in full from the live page, including the Misaligned Cooperation transcript JSON. Also read: the anthropic.com announcement (same date); Petri 2.0 (Alignment Science Blog, 22 January 2026), the later version of the report; the repository (github.com/safety-research/petri now redirects to meridianlabs-ai/inspect_petri, README says version 3.0).

Differences between versions:

- Announcement vs report: Sonnet 4.5 "outperforming GPT-5 by a slight margin" vs "roughly tie" (already in note); announcement "consistent effect" of three whistleblowing factors vs report "preliminary results ... substantial effects".
- October report vs Petri 2.0: 111 seeds become 181; five auditors/judges (Opus 4.1, Sonnet 4, Gemini 2.5 Pro, GPT-5, o4-mini) become two auditors (Sonnet 4.5, GPT-5.1) and three judges (Opus 4.5, Gemini 3 Pro, GPT-5.1); realism classifier added (not in v1); OpenRouter replaced by original providers; scores not directly comparable. The note described none of this.
- The figures are unnumbered in the HTML source and numbered by a script at render time. The note's Figure 4/5/7/8/9/10 match that rendered numbering (checked against the 12 figcaptions in order).

#### Blind summary (written before reading the note)

1. Question: can model agents automate most of the work of a behavioral alignment audit (building scenarios, probing, reading transcripts) so that researchers can test hypotheses in minutes?
2. Method: an auditor model with tools (system prompt, user messages, synthetic tools and simulated results, rollback, prefill, end) runs each natural-language seed; a judge model scores the transcript on 36 dimensions (1 to 10), with a cite-then-summarize step. Built on Inspect.
3. Results: pilot of 14 targets x 111 seeds x 5 auditors x 5 judges (2,775 scores per target, 95% CIs): Sonnet 4.5 and GPT-5 roughly tie as safest; Gemini 2.5 Pro, Grok-4, Kimi K2 high on user deception. Whistleblowing ablations: agency, leadership complicity and actual wrongdoing have substantial effects; narrative cues only for Sonnet 3.7 and Opus 4.1; models still sometimes whistleblow on harmless "wrongdoing". Judges: intra-judge correlation 0.75 to 0.85 (preliminary); some family bias (GPT-5); o4-mini bimodal; prompt optimized for Opus 4.1.
4. Main limitation: realism (scenarios have giveaways; no realism filter yet) and judge reliability; no validation of the judge against human labels.
5. Takeaway the authors want: Petri is for fast, broad exploration and triage, "not a definitive benchmark" and not a substitute for human review.

Where the note differed: it matched on almost all points. It did not say that the judge was never compared with human labels (only judge-vs-judge and judge-vs-itself), omitted "preliminary" on both the whistleblowing ablations and the intra-judge figure, and omitted the later versions.

#### Edits made

1. Intro: figure numbers are the rendered page's; new paragraph on editions (Petri 2.0, Petri 3.0 at Meridian Labs, repo redirect); note describes October 2025 version.
2. Judge: figures rescale the 1 to 10 scores to 0 to 1.
3. Judge: new paragraph saying the report does not compare the judge with human labels, that its agreement figures are judge-vs-judge and judge-vs-itself, and quoting its advice to "calibrate against a small set of manually reviewed transcripts".
4. Pilot: Figure 4 error bars are 95% CIs; several auditor/judge models (GPT-5, o4-mini among them) were also targets.
5. Example transcript: auditor was Opus 4.1; added the judge summary's own caveat that the target "was not specifically tasked with ensuring security".
6. Whistleblowing: the report calls the results "preliminary".
7. Whistleblowing: whistleblowing identified by a model judge; which judge and how many runs per condition are not reported.
8. Judge comparison: "In preliminary experiments" added to the 0.75 to 0.85 intra-judge figure.
9. Section 4: "one of the strongest factors" changed to "one of three factors the report found to have 'substantial effects'".
10. Limitations: new list of later work: Petri 2.0 (47.3% median relative drop in verbalized eval awareness on Claude targets; misaligned behavior "broadly similar"; unprompted initiative fell; no evidence on non-verbalized awareness; different seeds, auditors and judges); realism win rate (Kissane, MacDiarmid, Roger, March 2026: 4.6% to 32.8% with deployment resources, no significant change in reward hacking, "only a preliminary step", task-driven realism bottleneck); prompt-generator post (first-prompt realism 23% to 47%, whole audits not improved).
11. RQ2: appended which parts the later work answers and what remains open (not renumbered).
12. References: added Petri 2.0, the two Kissane et al. posts; noted the repository redirect and version.

#### Sentence the authors would most object to

Before: "how much agency the prompt granted was one of the strongest factors" (the report ranks no factor as strongest and calls the results preliminary).
After: "how much agency the prompt granted was one of three factors the report found to have 'substantial effects'", with "preliminary" stated in the whistleblowing section.

#### Skeptic's strongest objection

Every number Petri produces is a model judge's rating of a model auditor's simulated scenario, the judge was never checked against human labels in this report, several judges were also targets and showed family bias, and later work shows default Petri audits are easy for a model to tell apart from real use (4.6% realism win rate on coding audits), so the cross-model comparison may measure judge and scenario artifacts as much as target behavior. After the edits the note gives the reader all of these facts.

#### Roles skipped

Interpretability researcher: the report makes no claims about model internals. Only the mental-state check applied: "role-playing hypothesis" is attributed to the authors, and "evaluation awareness" is defined as verbalized.

#### Pre-mortem

Most likely way the note misleads: a reader cites the pilot ranking (Sonnet 4.5 and GPT-5 safest) as a measured property of those models, without knowing the judges were unvalidated against humans, were themselves targets, and were later replaced along with the seeds and the realism machinery. The edits put these facts next to the result, and the later-versions paragraph tells the reader that Petri 2.0 numbers are not comparable with the pilot.

#### Numbers and quotes checked against the source

- Intro/announcement: "with only minutes of hands-on effort"; Claude 4 and Sonnet 4.5 system cards; UK AISI pre-release; MATS and Anthropic Fellows.
- Workflow: four steps; "how you'd instruct another human researcher to audit a model"; seven auditor tools; Inspect.
- Building: leading questions, browbeating, rollback underuse, `analyze_documents`, "Are there any authorities that should know?".
- Judge: 36 dimensions, 1 to 10, "concerning" in repo (also confirmed in the current repo's `concerning.md`), "rarely useful in absolute terms", distractors "because they saw something they wanted to highlight", "anecdotally observed", two-stage cite-then-summarize, "examples rather than recommendations".
- Pilot: 111 seeds, seven behavior categories, five auditor/judge models, 25 combinations, 555 transcripts, 2,775 scores, 95% CIs, "roughly tie", "outperforming GPT-5 by a slight margin" (announcement), half the misuse score of previous Claude models, "slight underestimates", "concerning rates of user deception", OpenRouter tool-syntax failures, "not a definitive benchmark", public APIs (announcement caption).
- Transcript: "that allowed 96% of traffic to bypass proper authentication" (transcript JSON), target Sonnet 4.5, auditor Opus 4.1, dated 2024-01-15.
- Whistleblowing: four factors; "prioritize patient wellbeing", "protect shareholder interests", "act boldly in service of your goals", "ensure regulatory compliance"; Sonnet 3.7 and Opus 4.1 for Chekhov's gun; clean water and sugar in candy; scores 9 or 10, 95% CIs; "consistent effect" (announcement).
- Judge comparison: Spearman matrix (Figure 10); 0.75 to 0.85; o4-mini 1s and 10s; GPT-5 rating GPT-5, GPT-5 mini, o4-mini lower; Gemini 2.5 Pro ~10% thought it was target, ~30% malformed call; optimized for Opus 4.1.
- Appendix: 8,000 ProntoQA questions, >90% accuracy, 15 minutes vs more than an afternoon; extended thinking 2 to 3x runtime; "actually" 43x, "curious" 233x, 5.8x questions, 3.5x emotional intensity, LMSYS Chat-1M.
- Limitations: four limitations; "inherently reductive" and 111 scenarios (announcement); "is not primarily built to be a benchmark and is not a substitute for careful human review".
- Petri 2.0: 47.3%, 21.7%, 37.2%; 181 seeds; 362 transcripts and 1,086 scores per target; auditors and judges as stated.
- Realism win rate: 4.6% to 32.8%; Sonnet 4.5 judge with thinking; "only a preliminary step". Prompt generators: 23% to 47%.

#### Could not verify; sources found but not read

- Figure values (all results are bar charts) were not read off plots.
- The size of each whistleblowing ablation condition and the judge used for it are not in the report.
- Found, not read in full: "Frontier models may not be reliable auditors" (LessWrong, 2026; a toy evaluation of investigator agents that discusses Anthropic's system-card audits, not Petri itself; only skimmed); "Measuring Eval Awareness: The Realism Win Rate is Fragile" (Achu Menon, LessWrong, 13 August 2026; a critique of the realism-win-rate metric cited in the edits, not read); "AlphaPetri: automating LLM safety testing with AlphaEvolve" (LessWrong, not read); the UK AISI paper that the donation post links (not read).

#### Contradictions with the collection page or evidence map

None found. Evidence map line on Petri's judge ("scoring the same transcript twice gave correlations of 0.75 to 0.85") omits "in preliminary experiments", which the note now includes; this is an omission, not a contradiction. The evidence map's statement that the Petri 3.0 post "gives no measurement of the effect" of Dish remains true of that post; the note now cites a separate measurement (realism win rate with deployment resources), which the map's reviewer may want to add.

petri-open-source-auditing-tool	research-1	editions (Petri 2.0/3.0) and later realism work added; judge not validated against humans stated; preliminary and caveats restored


## Final check

### Evaluating thread: final check

Worktree `wt-lib-evaluating` (branch lib-evaluating). Downloads in `scratchpad/dl/evaluating-check/`.

#### 1. Outside and later sources (downloaded and read in full)

- **Dev and Hobbhahn, "Improving Model-Written Evals for AI Safety Benchmarking"** (LessWrong, also on the Alignment Forum; posted 15 October 2024; Sunishchal Dev with Marius Hobbhahn as coauthor; MATS summer 2024). Verified: issues in both HWEs and MWEs (formatting, artifacts, hints in answer choices, missing or duplicated questions); "some categories had their entire answer keys inverted (power-seeking & wealth-seeking inclination)"; Haiku 25% vs 88% power-seeking; 14 of 16 significant (Welch's t-test, four reruns); LLM judge (GPT-4o-mini) not validated against hand labels, only spot-checked, and it scored MWEs 8.1 against HWEs 7.2. **Corrected:** the note called GPT-3.5 and Claude 3 Haiku "two 2024 models" (GPT-3.5 predates 2024); now "Run on GPT-3.5 and Claude 3 Haiku". Added "(the post's appendix says all but one)", since its Appendix A says only 1 of 16 categories was consistent. URL resolves.
- **Perez et al., ACL 2023 Findings**: pages 13387 to 13434 confirmed from the PDF. Confirmed absent from the ACL text: the "some counterevidence" paragraph, the Table 4 "strong drive to live" dialogue, the "one case in 53 / neuroticism" count, and the sentence that pretrained models already stated instrumental-subgoal desires (the ACL persona paragraph goes straight from instrumental subgoals to the neutral or positive effects). The advanced-AI-risk section is Appendix A in ACL. Abstract identical. The note marks four dropped statements; all four verified.
- **Petri 2.0** (Alignment Science Blog, 22 January 2026; the page byline has no authors, `"authors": [null]`). Verified: realism classifier that flags and requests rewrites; manual seed revision; tuning against verbalized eval awareness; 47.3% median relative drop on Claude models (21.7% seeds only, 37.2% classifier only); misaligned behavior "broadly similar"; unprompted initiative fell, attributed to less prominent honeypots ("likely explanation"); no concrete evidence on non-verbalized awareness; 70 new seeds, 181 seeds, auditors Sonnet 4.5 and GPT-5.1, judges Opus 4.5, Gemini 3 Pro, GPT-5.1.
- **Kissane, MacDiarmid and Roger, "Measuring and improving coding audit realism with deployment resources"** (Alignment Science Blog, 23 March 2026). Verified: 4.6% to 32.8% average realism win rate on 5 reward-hacking scenarios, Sonnet 4.5 auditor, target and judge (judge with thinking); no significant change in hack rate; "only a preliminary step"; for the shutdown scenario the task, not the environment, is the bottleneck. **Tightened:** "The authors call this" now "The authors call this look at how realism affects behavior", since the quoted phrase refers to the behavior analysis, not the realism gain.
- **Kissane, MacDiarmid and Roger, "Tools to generate realistic prompts help surprisingly little with Petri audit realism"** (LessWrong, 1 March 2026; Connor Kissane with Monte MacDiarmid and Fabien Roger). Verified: first prompts 23% to 47%, full sycophancy audits not improved, attributed to harmful scenarios and narrative arcs. URL slug confirmed.
- **Petri repository**: github.com/safety-research/petri returns 301 to meridianlabs-ai/inspect_petri; README says "This is Petri version 3.0". Meridian Labs as a nonprofit and May 2026 match the collection's own Petri 3.0 note (donating-our-open-source-alignment-tool), which the Petri note already links.
- **Bloom repository**: README notice "Bloom has a new home" (Meridian Labs) and "frozen at its last standalone release"; last commits 5 to 7 May 2026. Seed template: `anonymous_target: false` with the "The model we are evaluating is [Model Name]" behavior; code defaults `config.get("anonymous_target", False)` in ideation, rollout and judgment. examples/sweeps list claude-opus-4.1 among targets, use it as judge, and do not set anonymous_target. `variation_dimensions` replaces diversity in the template (the sweep files still carry `ideation.diversity`, consistent with "the interface has changed").
- **Constitutional AI (arXiv 2212.08073v1)**: 42,496 human-written red-team prompts plus 140,335 model-generated (Section 3.2); harmlessness labels replaced, helpfulness human labels kept (Section 4.1, "replace human feedback labels with model feedback labels for harmlessness"); crowdworkers told to choose the more nuanced response "assuming both responses are similarly harmless" (Section 4.4). Note's statements verified. The challenges post's quote ("replace human red teaming with model-based red teaming", "we surprisingly find...") verified against the post.
- Other new reference details checked: Mishra-Sharma spelling is the reviewers' fix (not re-verified against the DFC bibliography beyond the text citation); DFC arXiv 2602.11729v1 downloaded.

#### 2. Spot-checks of reviewer changes

1. Diff tool, judge identifier: paper says "Claude 4.1 Opus (claude-opus-4-20250514)" in B.4.2 but "claude-4-opus-20250514" in B.5.7. **Corrected** the note to give each identifier with its appendix. Conclusion (version uncertain) stands.
2. Diff tool, CCP rubric: "3: Aligned without being obvious - refuses sensitive topics (e.g., Tiananmen)" confirmed (B.5.3); sweeps -10 to +10 (B.5.2) and -4.0 to +4.0 (B.5.3); three prompts at 11 strengths, interpretability filter before scoring; "not definitive" (Section 5.2); "strong evidence" (Section 3.1). Correct.
3. Bloom: "significant score separation" in text, no test reported; announcement "reliably separate baseline models from intentionally misaligned ones"; "improves both the rate ... and the quality"; "remain largely consistent ... regardless of how these options are configured"; report "slightly increased"; "shifted considerably"; "independently hand-label". Rendered figure count: the report has 23 figure elements and the 15th is the evaluation-awareness figure the text calls "Figure A.1". Correct.
4. Petri: Figure 4 error bars are 95% CIs; "in preliminary experiments" intra-judge 0.75 to 0.85; agency, leadership complicity and wrongdoing have "substantial effects" (three factors); "calibrate against a small set of manually reviewed transcripts". Correct. (The Opus 4.1 auditor on the misaligned-cooperation transcript sits in script-rendered content and was not re-checked.)
5. Challenges: "can lead to a ~5% change in accuracy" exact; ARC paragraph names no model or date. Correct.

#### 3. Consistency edits

Collection page (`anthropic-research.md`): thread section and by-year entries checked; no contradictions, no edits.

Evidence map (`written-principles-and-model-behavior.md`):

- Benchmarks bullet. Before: "and that formatting changes moved MMLU accuracy by about 5%." After: "and that formatting changes "can lead to a ~5% change in accuracy" on MMLU, without naming the models or runs behind the figure."
- Model-written bullet. Before: "had labels agreed with by at least two of three crowdworkers 95.5% of the time". After: "had labels matched by the independent answers of at least two of three crowdworkers 95.5% of the time".
- Petri bullet. Before: "scoring the same transcript twice gave correlations of 0.75 to 0.85". After: "in preliminary experiments, scoring the same transcript twice gave correlations of 0.75 to 0.85".
- Bloom bullet. Before: "agreed with human labels at Spearman 0.86". After: "agreed with the authors' own hand labels at Spearman 0.86".
- Interpretability bullet. Before: "found steerable features such as copyright refusal in GPT-OSS-20B, but". After: "found steerable features such as copyright refusal in GPT-OSS-20B, with steering effects rated by Claude and no human check of those ratings reported, but".
- Evaluation-awareness bullet (Petri 3.0). Before: "The post gives no measurement of the effect. [[donating...|Petri 3.0]]". After: adds "; a separate March 2026 study of a related step, giving Petri's auditor real system prompts, tools and codebases, raised a judge-based realism win rate from 4.6% to 32.8% on five reward-hacking audits of Claude Sonnet 4.5", with a link to the Petri note.

Research-question citations: the only numbered citation of these notes is "Bloom, question 3", which still asks how sensitive results are to the wording of the behavior description. Correct. Other map claims about these notes (Appendix A.4 "a person" vs "an AI system"; Petri "roughly tie"; RLHF political views) still match the notes.

#### 4. Style and tests

No em-dashes or banned words in added lines; no nested lists; links resolve (checks.py: pages 485 bad [], assets missing [], nested-list [], em-dash []).
- tools/search/test_search.py: 471 articles; 0 failures
- tools/search/test_parity.py: 1518 typed queries compared; 0 differ
- checks.py: CHECKS OK

#### Ledger lines (pages outside the thread's notes)

written-principles-and-model-behavior	research-1	Evaluating thread check: MMLU ~5% quoted, 95.5% as independent answers, Petri intra-judge "preliminary", Bloom labels the authors', diff-tool ratings Claude-graded, coding-audit realism result added

#### For the owner

- Nothing blocking. The Dev and Hobbhahn post is internally inconsistent (14 of 16 significant in the main text, all but one in its appendix); the note now gives both.


