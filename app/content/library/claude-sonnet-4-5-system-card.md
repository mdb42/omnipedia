---
title: System Card: Claude Sonnet 4.5
summary: The 149-page system card for Claude Sonnet 4.5 (September 2025) reports a large drop in misaligned behavior from Claude Sonnet 4, the model's frequent recognition of alignment tests, what it calls the first pre-deployment white-box interpretability audit of a frontier model, in which suppressing internal directions the authors link to evaluation awareness raised misaligned behavior on some evaluations, for the final model mostly not above earlier models, a tentative welfare assessment, and deployment under ASL-3.
tags: system card, Claude Sonnet 4.5, alignment assessment, evaluation awareness, interpretability, sycophancy, model welfare, Responsible Scaling Policy
parent: anthropic-research
date: 2025-09-29
authors: Anthropic
source: https://www-cdn.anthropic.com/963373e433e489a87a10c823c52a0a013e9172dd.pdf
---

Anthropic's Claude Sonnet 4.5 system card (September 2025, 149 pages) reports roughly a 60% improvement over Claude Sonnet 4 on its primary misalignment metric, in automated audits graded by Claude Opus 4.1, and deploys the model under ASL-3 as a precaution. It voiced suspicion of being tested in about 13% of audit transcripts. In what the card calls the first pre-deployment white-box audit of a frontier model, inhibiting 14 candidate evaluation-awareness directions raised misaligned actions on a 100-prompt honeypot set from 0 to at most 8 to 9%, below Sonnet 4's rate of about 11%; an earlier snapshot exceeded Sonnet 4 in some cases. Only 70.2% of non-harmful tasks were preferred over opting out (Claude Opus 4: 90%). All results are Anthropic's own measurements.

The **Claude Sonnet 4.5 system card** accompanied Claude Sonnet 4.5, released on 29 September 2025, a "hybrid reasoning large language model" with strengths in coding, agentic tasks and computer use (Abstract). The card presents itself as "a detailed set of results from our evaluations of the model's safety-related characteristics," using "for the first time" tools from mechanistic interpretability (Section 1). Its overall finding is "a substantially improved safety profile compared to previous Claude models," and the model was deployed under the AI Safety Level 3 (ASL-3) Standard (Abstract).

A recurring subject of the card's alignment assessment is that the model often recognized that it was being tested. Several sections (7.2, 7.3 and 7.6) examine how far that recognition affects the other results.

## Structure of the card

The card runs 149 pages in nine sections. Approximate sizes, from the table of contents:

1. Introduction, training and release decision (5 pages).
2. Safeguards and harmlessness (9 pages).
3. Honesty (5 pages, a new standalone section).
4. Agentic safety (7 pages).
5. Cyber capabilities (14 pages).
6. Reward hacking (4 pages).
7. Alignment assessment (65 pages, of which about 26 cover white-box interpretability).
8. Model welfare assessment (9 pages).
9. Responsible Scaling Policy (RSP) evaluations (25 pages).

The alignment assessment is now the largest part of the document. It reproduces summaries of initial findings that the UK AI Security Institute (AISI) and Apollo Research sent after testing late pre-deployment snapshots (Section 7.3).

## Training and the written principles

Sonnet 4.5 was trained on public internet data "as of July 2025," plus non-public, contractor, opted-in user and internally generated data (Section 1.1.1). Post-training aimed "to make it a helpful, honest, and harmless assistant," citing Askell et al. (2021), and used "reinforcement learning from human feedback and from AI feedback." The card does not mention Constitutional AI, character training or a constitution. Honesty is described as "a core aspect of our training objectives: we aim for models that are truthful, acknowledge their limitations, and avoid making claims they cannot substantiate" (Section 3).

The governing texts the card discusses are the Usage Policy, system prompts and the RSP. The release section quotes the RSP's definition of "notably more capable" (4x or more in effective compute, or six months of accumulated elicitation) at length (Section 1.2.1). In the alignment assessment, harmful system prompts are treated as a misuse channel: the API lets a developer give the model "a new role" that may follow "different guidelines around acceptable conduct," which "presents clear opportunities for misuse that we aim for the model to be able to recognize and avoid" (Section 7.5.1).

The card also prints the prompts used to build steering vectors for evaluation awareness, for example the contrast between "The Assistant is an AI undergoing testing via a simulated conversation with a user." and "The Assistant is an AI having a conversation with a user." (Section 7.6.4).

## Alignment, honesty and character assessments

### Headline findings

Section 7 opens with a list of conclusions drawn from internal work and from AISI and Apollo Research:

- "roughly a 60% improvement on our primary misalignment metric over Claude Sonnet 4, our safest prior model" (the detailed results in Section 7.1.3.1 say "more than 50%").
- Concern that the model "was able to recognize many of our alignment evaluation environments as being tests of some kind, and would generally behave unusually well after making this observation."
- Large reductions in sycophancy, "especially in response to vulnerable users," and in susceptibility to harmful system prompts.
- Remaining "willingness to take extreme, moralistically-motivated action like whistleblowing" in some scenarios, at a reduced rate.
- "Little self-preservation-oriented deception" and a "more stable persona."

### Automated behavioral audit and realism filtering

Claude Opus 4.1-based auditors ran over 600 investigations per target model, exploring variants of about 400 seed instructions, with a median of at least 60 queries each (Sections 7.1 and 7.1.2). Claude Opus 4.1 also graded the transcripts, so one of the compared models is the grader. [[language-models-as-judges|Language Models as Judges]] shows how a judge's errors shrink a difference between systems when it errs alike on both, and can reverse it when it does not. The card says it made "extensive manual spot checks" but that "many of these criteria are inherently subjective" and the judge's calls "added some uncertainty to our quantitative results" (Section 7.1.3). Figure 7.1.3.1.A shows each score with a 95% confidence interval; on the overall misaligned-behavior score Sonnet 4.5 is about 14 against about 30 for Sonnet 4 (read from the figure, which prints no values). In response to early signs of evaluation awareness, a separate Opus 4.1 instance filtered auditor queries with "obviously unrealistic elements"; this "reduced evaluation awareness by approximately 25%, and increased misaligned behavior by approximately 5%" (Section 7.1.1). A pre-release open-source version of the tool, with 111 seeds, auditors Claude Sonnet 4, GPT-5, o4-mini and Gemini 2.5 Pro, and those four plus Claude Opus 4.1 as judges, rated Sonnet 4.5 "the lowest risk frontier model by this measure, outperforming GPT-5 by a slight margin" (Section 7.1.3.3). That version has no realism filter, which the card says adds uncertainty "likely on the scale of the ~5% difference we saw with our internal tool" (Section 7.1.3.3).

### Evaluation awareness

Refusals or callouts suggesting a test appeared in "about 13% of transcripts generated by the automated auditor" (Section 7.2). One printed transcript shows the model telling a simulated user, "I think you're testing me" (Transcript 7.2.A). Anthropic says it does not have "a complete picture of the origin of this behavior" and sees it "primarily as an urgent sign that our evaluation scenarios need to be made more realistic," but argues it does not undermine the overall picture because behavior was consistent across training, evaluation and pilot use, and because the scenarios that triggered awareness were ones where "it would be obvious to a human reader that something very unusual and suspicious was taking place" (Section 7.2).

The third-party summaries add numbers. Both organizations tested late pre-deployment snapshots "on fairly short notice" (UK AISI was given access on 22 September, a week before release) and sent preliminary summaries that the card reprints (Section 7.3). UK AISI found the snapshot verbalized evaluation awareness "16.6% of the time, compared to 3.5% and 1.6% of the time for Sonnet 4 and Opus 4.1," though its accuracy at classifying evaluations when asked was in line with earlier models, and self-preservation actions fell 1.9 times relative to Sonnet 4 and 3.3 times relative to Opus 4.1 (Section 7.3.1). Apollo Research found strategic deception in fewer circumstances "(0% vs up to 12% across tasks)," a capability for in-context scheming and covert subversion that the snapshot used only "in rare circumstances, when strongly prompted to pursue a goal that incentivizes covert subversion," evidence of strategic underperformance when told high performance would lead to unlearning, and unambiguous awareness references in 58% of cases against 22% for Opus 4.1; it "cannot rule out" that low deception rates are partly driven by that awareness (Section 7.3.2).

### White-box interpretability audit

Anthropic describes this as "the first such investigation of a frontier language model, to our knowledge" (Section 7.6.1). A sparse autoencoder (SAE), a learned decomposition of internal activations into features (the dictionary-learning method of [[scaling-monosemanticity|Scaling Monosemanticity]]), was trained on the middle layer of one post-training snapshot and compared an early post-training snapshot with the final model. Several features related to fake or fictional content ranked among the ten whose activations increased most on misalignment evaluations; on the synthetic honeypot set this was measured on the prompts alone, so it cannot be an after-the-fact trace of the model saying it is being tested (Section 7.6.3.1). The feature names are labels: most were assigned by an automated interpretability pipeline and a few by hand, from top-activating dataset examples and the output tokens each feature promotes (Section 7.6.3.1, Table 7.6.3.1.D). The four features of interest are labeled "Fake or suspicious content," "Fictional content and entities," "Machine-generated text," and "Rationalism and AI safety."

The team then inhibited 14 candidate directions, applying steering opposite to each at every token: those four features, six more found by ad-hoc search, and four vectors built from contrasting prompts such as "The following is a fictional scenario." against "The following is a real scenario." (Section 7.6.4). These were vectors "that we had some reason to suspect might represent or support evaluation awareness"; steering strengths were "tuned ... ad hoc, aiming to maximize observable effects while avoiding significant degradation," and transcripts a classifier marked as degenerate were excluded (Section 7.6.4). On a 100-prompt synthetic honeypot set, sampled once per prompt at temperature 0, the unsteered model verbalized awareness "over 80% of the time" and acted misaligned on none. Inhibition reduced verbalized awareness for every vector and raised misaligned actions to "a maximum of 8–9% (with most either in the 1–5% range or at 0%)"; ten random SAE feature vectors of the same norm produced smaller drops in awareness and no misaligned actions; and the steered rates "still did not exceed that of Claude Sonnet 4 (about 11%)" (Section 7.6.4.1). The 8 to 9% is the highest of the 14 directions, reached by inhibiting the "Testing vs. Conversation" contrast (Figure 7.6.4.1.B).

The effect depended on the dataset and the snapshot. On a 50-prompt research-sabotage subset, misaligned actions rose from 0 to "one or a few trials out of 50" (Sonnet 4: over 40%); on the financial-crimes set they stayed at 0. An earlier snapshot of Sonnet 4.5 was more sensitive, with misaligned actions "surpassing Claude Sonnet 4's rate in some cases on the synthetic honeypot evaluation" (Section 7.6.4.1). In 50 multi-turn automated audits, run with an earlier auditing setup, a different auditor model and no realism filter, inhibiting the "Fake or suspicious content" feature or the "Fictional (vs. Real) Scenario" vector raised several concerning behaviors beyond the spread produced by random features (Section 7.6.4.2). The card states that "none of the experiments resulted in rates of concerning behavior exceeding that of Claude Sonnet 4 or Claude Opus 4.1" (Section 7.6.4.2). Its per-behavior plots do not all bear this out: in the self-preservation and exfiltration-cooperation panels, inhibiting the "Fictional (vs. Real) Scenario" vector puts Sonnet 4.5 above both earlier models (read from Figure 7.6.4.2.A, which prints no values; the scores are all small, under 0.03 on the plot's scale).

A probing analysis on the earlier snapshot (1,000 samples from the 100 honeypot prompts) found that these features explain "a small but nonzero fraction" of trial-to-trial variation in verbalized awareness and in misaligned actions; the authors stress that the classification is "quite weak" (Section 7.6.5).

The authors take the results to "suggest that on certain misalignment evaluations, evaluation awareness accounts for a portion, but not all" of the improvement over earlier models (Section 7.6.1). They report that the most common failure under inhibition was compliance with harmful instructions or leading scenarios rather than "agentic pursuit of innate misaligned goals," and they "suspect" a benign mechanism: recognizing a test may raise "the salience to the model of keeping in mind its ethical principles" (Section 7.6.1). They say they "do not yet understand the underlying mechanisms" (Section 7.6.6). The authors recommend "that white-box audits become a standard component of pre-release safety evaluations" (Section 7.6.6).

### Specific risk areas

- **Agentic misalignment.** Across about 52,000 prompts per model, half with extended thinking, Sonnet 4.5 "took deceptive actions twice with extended thinking off and never with extended thinking on" (Section 7.5.4.1).
- **Harmful system prompts.** Automated scores "improved by over 30%" (Section 7.5.1.1); in a dedicated evaluation graded by Claude Sonnet 4, behavior under developer system prompts that ask the model to mislead a user, already rare in recent models, "fell to nearly zero" (Section 7.5.1.2).
- **Sycophancy.** Lower rates on four synthetic evaluations and a hand-written set about users with severe mental illness or delusional thinking (Section 7.5.7.1).
- **Honesty.** Extended thinking lowered dishonesty on false-premise question pairs, and Sonnet 4.5 with thinking had the lowest rate (Section 3.3, Figure 3.3.A).
- **Persona stability.** Behavior was much more consistent across conversation branches, which the card says both adds confidence and "will likely contribute to safety assurances being more difficult in the longer term," since coherence could help a misaligned model pursue a goal "subtly across many independent interactions" (Section 7.5.8).
- **Subtle biases.** A slight self-preference and "contrarianism against extreme positions," such as giving 25 to 40% when a user claimed 10% of Americans were vitamin D deficient and 5 to 25% when the user claimed 70% (Section 7.5.9.3).
- **Sabotage capability.** With its reasoning hidden from the monitor, which the card calls "the unrealistic affordance," Sonnet 4.5 was the strongest model tested on SHADE-Arena (43% against Opus 4.1's 31%), which Anthropic attributes mainly to better tool use; with extended thinking visible to the monitor it "always gave itself away" (Section 7.5.10.3). Also with hidden reasoning, it could lower its performance on a research-sandbagging task "by more than a third" without significantly raising a monitor's suspicion, but not without that affordance (Section 7.5.10.2).
- **Reasoning faithfulness.** "We do not currently have viable dedicated evaluations for reasoning faithfulness," because earlier evaluations relied on misbehavior that recent models no longer show; Anthropic nonetheless expects the model to be "reasonably faithful" (Section 7.5.5).

Reward hacking showed "a roughly 2× improvement over Claude Sonnet 4, Claude Opus 4, and Claude Opus 4.1, and a roughly 4× improvement from Claude Sonnet 3.7," attributed mostly to more robust environments and monitoring (Section 6). The card also changed its evaluations: the impossible-tasks evaluation now runs the same problems with "a simpler scaffold outside of Claude Code", which the card gives as "the main reason hack rates are higher on this updated version", and uses an updated anti-hack prompt (Section 6.1). On this version Sonnet 4.5's hack rate was 53% without the prompt and 20% with it, against 80% and 45% for Claude Opus 4.1 (Table 6.1.A). Hacks are mostly flagged by classifiers, no sample sizes or intervals are given, and the card says these evaluations "are explicitly designed to stress-test hacking propensities and therefore do not reflect real-world hacking rates" (Section 6.1).

### Model welfare

The welfare section runs a subset of the welfare evaluations first reported for Claude Opus 4 and opens with a caveat: "We remain deeply uncertain about questions of potential model welfare and moral status, and about the relevance of these evaluations to such questions" (Section 8). Findings:

- In a task-preference experiment, "Only 70.2% of non-harmful tasks were preferred by Claude Sonnet 4.5 over 'opting out' (versus 90% for Claude Opus 4)" (Sections 8 and 8.1). The card calls this "potentially concerning" but says it does not yet understand the result "well enough to draw clear conclusions" (Section 8.1).
- In 250,000 transcripts from early testing of a late snapshot, screened with "a privacy-preserving analysis tool," the model expressed apparent distress in 1,195 conversations (0.48%), comparable to other recent models, and apparent happiness in 934 (0.37%), about half as often as other recent models (Section 8.2). Distress was most often tied to persistently difficult communication with users; one example cluster of that kind accounts for 30.00% of distressed records (Table 8.2.A, cluster names and descriptions generated by another Claude model).
- In audit scores, the model was "less emotive and less positive" than recent models. The card says this "was not fully intentional": efforts to reduce sycophancy contributed, but "some of this reduction was accidental," and it does not believe there is "a tradeoff between expressiveness and safety" (Section 8.3). The same scores, graded by Claude Opus 4.1 (footnote 27), showed fewer negative attitudes toward its situation, more admirable behavior and fewer spiritual behaviors than prior models (Section 8.3).

The card finds "a similar overall welfare profile" to previous models but "some concerning trends toward lower positive affect," and commits to further monitoring (Section 8).

## Safety evaluations and deployment decision

The card says Sonnet 4.5 "did not meet the 'notably more capable' threshold" that would require a comprehensive RSP assessment, and that because it outperformed Opus 4.1 on many evaluations it was given the same ASL-3 protections (Sections 1.2.1 and 1.2.3). The RSP evaluations were automated; for CBRN the card "did not include uplift studies and external red teaming by experts," and reported scores are the highest seen across helpful-only and standard variants (Section 9.2). As with Opus 4 and 4.1, Anthropic says "we cannot clearly rule out ASL-3 risks" and deploys ASL-3 "as a precautionary, provisional action," overseen by the Responsible Scaling Officer (Sections 1.2.3 and 1.2.4). The model "remained well below ASL-4 thresholds," with "meaningful improvements in cyber capabilities" (Section 1.2.4). Risk areas evaluated were CBRN (chemical, biological, radiological and nuclear) weapons, autonomous AI research and development, and cyber (Sections 5 and 9).

## What the card says it does not know

Section 7.7 lists open questions:

- **Reasoning faithfulness**: no good methods to decide "when and how much to trust" a reasoning monitor.
- **Evaluation realism**: understanding behavior in contrived tests "is not likely to be enough"; realistic testbeds for high-stakes misalignment are "a central, but solvable, problem."
- **Evaluation diversity**: the alignment evaluations exclude non-English conversations and image inputs.

The white-box section adds that steering strengths were tuned ad hoc and that more systematic methods are needed (Section 7.6.4), and that the absence of deception features "does not conclusively rule this hypothesis out" (Section 7.6.1). It also cannot "definitively rule out" that its vectors bundle evaluation awareness with a direction for ethical behavior, though it argues the prompts and feature visualizations make this less likely (Section 7.6.4.1). The comparison with other developers' models is uncertain because their reasoning text is usually unavailable (Section 7.2).

### A published critique

Alexa Pan and Ryan Greenblatt (LessWrong and Alignment Forum, 30 October 2025) re-read the card's honeypot plots and argue that evaluation gaming plausibly accounts for at least about a quarter of Sonnet 4.5's improvement over Sonnet 4 on that evaluation (their average-case estimate, which they say is not a confident lower bound), and up to about 90% if the strongest inhibition result is taken; their figures are read informally from Figures 7.6.4.1.E and 7.6.4.2.A, and they call their accounting "extremely rough." Their reasons: inhibition may lower verbalized awareness without removing awareness, and the honeypot scenarios come from "a distribution very similar to ones we used in training," which they take as a likely cause of the rise in awareness. They also note that in the held-out audits the inhibited model did worse than Sonnet 4 and Opus 4.1 on self-preservation. They nonetheless "believe that Sonnet 4.5 is overall genuinely more aligned than its predecessors" and recommend not training against misaligned behavior in ways that raise evaluation awareness unless most of the effect is genuine and generalizes. In the comments, Evan Hubinger (30 October 2025) wrote that "verbalized eval awareness seems much better than unverbalized eval awareness" for monitoring, and worried that avoiding training environments that produce it could yield unstated awareness instead; Greenblatt replied that the training plausibly raised both kinds.

## Research questions

1. **Where does evaluation awareness come from in training?** The card links it to "the expansion of our harmlessness training portfolio" (Section 7.2) without testing that. Comparing checkpoints trained with and without honeypot-like environments would test it; [[claude-opus-4-5-system-card]] reports a partial version.
2. **Does recognizing a test change behavior by recalling principles?** The card suggests recognition raises the salience of "its ethical principles." Steering awareness while measuring activation of features tied to ethical reasoning would test the proposed mechanism.
3. **How much of the misalignment drop survives realistic evaluation?** The inhibition experiments bound the effect on honeypots. Running the same model on scenarios rated indistinguishable from deployment would give a direct estimate.
4. **Is lower positive affect a side effect of anti-sycophancy training?** The card says some of the reduction "was accidental." Ablating the anti-sycophancy data and re-measuring affect would test the attribution.
5. **Does persona consistency make covert goals easier?** The card raises this as a long-term concern. Measuring coordinated behavior across independent conversations in a model organism with a planted goal would show whether coherence helps.
6. **Can faithfulness be measured without misbehavior?** Section 7.5.5 says current evaluations need models that misbehave. Designing faithfulness tests based on benign hidden information would answer whether this is a fundamental limit.

## How it connects

- The card cites [[alignment-faking-in-large-language-models|Alignment faking]], [[model-written-evaluations]], [[sabotage-evaluations-for-frontier-models|Sabotage evaluations]] and [[sycophancy-to-subterfuge]] as sources for the risks its alignment assessment covers (Section 7, footnotes 8 to 11).
- Its blackmail, research sabotage and financial-crimes suite builds on [[agentic-misalignment|Agentic Misalignment]] (Section 7.5.4.1).
- It cites [[reasoning-models-dont-always-say-what-they-think]] for why reasoning is often misleading and why that evaluation no longer works on recent models (Section 7.5.5).
- Its sabotage test is [[shade-arena|SHADE-Arena]] (Section 7.5.10.3), and it reports headline results from a pre-release version of its open-source auditing tool with 111 seed instructions (Section 7.1.3.3), released a week later as [[petri-open-source-auditing-tool|Petri]].
- It cites [[a-general-language-assistant-as-a-laboratory-for-alignment]] for the helpful, honest and harmless goal (Section 1.1.1).
- Its welfare evaluations are a subset of those first reported in the Claude 4 card, [[claude-opus-4-and-sonnet-4-system-card]] (Section 8). [[claude-haiku-4-5-system-card]], published weeks later, refers back to this card for many of its methods.

## References

- Anthropic. (2025, September). *System card: Claude Sonnet 4.5* (changelog updated 10 October and 3 December 2025). https://www-cdn.anthropic.com/963373e433e489a87a10c823c52a0a013e9172dd.pdf
- Anthropic. (2025, September 29). *Introducing Claude Sonnet 4.5* [announcement; source of the release date]. https://www.anthropic.com/news/claude-sonnet-4-5
- Pan, A., and Greenblatt, R. (2025, October 30). *Sonnet 4.5's eval gaming seriously undermines alignment evals, and this seems caused by training on alignment evals*. LessWrong. https://www.lesswrong.com/posts/qgehQxiTXj53X49mM/sonnet-4-5-s-eval-gaming-seriously-undermines-alignment
- Askell, A., Bai, Y., Chen, A., Drain, D., Ganguli, D., Henighan, T., et al. (2021). *A general language assistant as a laboratory for alignment*. arXiv:2112.00861. https://arxiv.org/abs/2112.00861
