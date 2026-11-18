# Notes of the hybrid-pool judging run (2026-11-19): "Tnn slug: reason" for torn or non-obvious calls.
# Five torn calls that a judge left at the higher grade were lowered by the orchestrator, as the guide requires.

T16 mapping-ai-enabled-cyber-threats: misuse mapping of banned accounts, not measured discovery of vulnerabilities in real code; given 2 (torn 1/2 / 3 excluded).
T23 claude-fable-5-1-and-mythos-5-1-system-card: one focused section on reward hacking in training environments and removal; torn 1/2, gave 2 (rare case where the passage names hackable environments and a mitigation).
T23 open-source-replication-of-the-auditing-game-model-organism: RM-sycophancy as reward hacking that generalizes to held-out biases; torn 1/2, gave 1.
T34 exploratory-data-analysis: missing-values step covers detection, patterns and effect of dropping but defers handling methods; torn 2/3, gave 2.
T34 numpy: single paragraph on NaN; torn 1/2, gave 2.
T34 inference-for-proportions-and-means: single paragraph on nan_policy; torn 1/2, gave 2.
T34 sql-subqueries: NOT IN with NULL id codes is about SQL logic; torn 1/2, gave 1.
T42 late-interaction-and-colbert: vector-index compression (different technique); torn 1/2, gave 1.
T48 evolved-designs-in-engineering: one paragraph case study with Pareto front, no concept explanation; torn 1/2, gave 1.
T48 weighted-sum-and-epsilon-constraint: scalarization and fronts but not Pareto dominance or NSGA-II themselves; torn 2/3, gave 2.
T07 sabotage-evaluations-for-frontier-models: torn 0/1 (hiding behaviors until deployment as a threat scenario, no awareness evidence); gave 0.
T07 training-a-misaligned-reward-seeker: torn 2/3 (a full section on rising evaluation awareness, but main subject is reward seeking); gave 2.
T07 anthropic-research: torn 1/2 (topic list with summaries of awareness findings); gave 1.
T09 on-the-biology-of-a-large-language-model: torn 1/2 (one hallucination bullet on known-entity features, not calibration per se); gave 1.
T14 claude-sonnet-5-5-system-card: torn 0/1 (safeguards harmless-rate comparison, no jailbreak defense content); gave 0.
T14 mitigating-the-risk-of-prompt-injections-in-browser-use: torn 1/2 (prompt injection rather than jailbreak, but classifier defense, training, red teaming and measured results carry over); gave 2 as the main subject is defenses with results.
T20 the-capacity-for-moral-self-correction: torn 1/2 (instruction-based mitigation of social bias, not political/opinion); gave 1.
T20 discrimination-in-language-model-decisions: torn 1/2 (demographic bias mitigation prompts); gave 1.
T20 specific-versus-general-principles-for-constitutional-ai: torn 1/2 (one passage on declining political views); gave 1.
T37 tracing-attention-computation-through-feature-interactions: torn 1/2 (explains query/key score and softmax in interpretability terms, no implementation); gave 2? kept 2 as one focused passage on score mechanics.
T37 circuits-updates-july-2025: torn 1/2 (QK/OV roles and induction QK circuit in feature language); gave 1.
T06 auditbench: torn 2/3 (evaluates auditing tools incl. Petri and scaffolded scenario generators, but subject is tool comparison); gave 2.
T06 pre-deployment-auditing-can-catch-an-overt-saboteur: torn 2/3 (Petri automated audit with graders is the method under test); gave 2.
T06 predictability-and-surprise-in-large-generative-models: torn 0/1 (automated toxicity classifier at scale, red-teaming only in policy list); gave 0.
T15 in-context-learning-and-induction-heads: torn 0/1 (in-context learning scaling with position, no attacks); gave 0.
T15 circuits-updates-april-2025: torn 0/1 (single jailbreak mechanics, not many-shot or long prompts); gave 0.
T17 claude-sonnet-5-5-system-card: torn 1/2 (one paragraph on CB thresholds, automated-only bio evals, classifiers, no uplift detail); gave 1.
T17 claude-haiku-5-5-system-card: torn 1/2 (same; notes no uplift trials were run); gave 1.
T18 claude-discovers-a-novel-enzyme-system: torn 1/2 (how found and checked, but biology not math/physical science); gave 1.
T18 investigating-vault-particles-with-claude: torn 1/2 (same; biology); gave 1.
T18 the-ai-expectations-gap: torn 0/1 (survey expectation of Nobel-level discovery only); gave 0.
T30 sampling-distributions: torn 1/2 (overview explains SE and root n, no LM link beyond a related-topics line); gave 2 on strength of explanation.
T30 significance-testing: torn 2/3 (paired comparisons, sample size; retrieval topics instead of LM eval questions); gave 2.
T30 power-and-sample-size-for-a-mean: torn 1/2 (sample size only, no eval context); gave 2.
T44 learning-to-rank: torn 0/1 (NB mentioned only inside a proof of an inequality); gave 0.
T45 distributed-crawling: torn 1/2 (link-graph storage for link analysis, not ranking use); gave 1.
T45 features-for-ranking: torn 1/2 (HITS, PageRank, anchor streams listed as ranker features without explanation); gave 1.
T54 probability: torn 1/2 (topic page; article descriptions explain RR/OR and log-scale CIs, overview does not); gave 1.
T54 precision-and-recall: torn 0/1 (2x2 contingency table but no tests or intervals); gave 0.
T05 measuring-faithfulness-in-chain-of-thought-reasoning: torn 2/3; encoded-reasoning (paraphrase) test is one of four tests plus one results paragraph, so 2.
T05 natural-language-autoencoders: torn 1/2; steganography check concerns NLA explanations, not a chain of thought.
T10 automated-subtle-emergent-misalignment-research: torn 1/2; one paragraph on generalization to the assistant persona.
T10 inoculation-prompting: torn 1/2; persona framing appears mainly in the note's connections.
T10 circuits-updates-august-2025: torn 2/3; persona set by system prompt, one graph, not character training.
T10 mapping-the-mind-of-a-large-language-model: torn 1/2; short self-representation bullets.
T38 term-weighting-constraints: torn 2/3; diminishing returns and length normalization are motivated at length but k1 and BM25's exact form are not explained.
T41 caching-in-search-engines: torn 1/2; staleness model with Poisson change rate is for cached results, not pages.
T51 automated-alignment-researchers: torn 1/2; LLM agents propose and score methods in a loop but not framed as evolution.
T51 abstractive-red-teaming-of-character: torn 0/1; LLM-driven iterative pool search, not program evolution.
T51 evolutionary-computing-foundations / evolution-strategies: navigation pointers to 'evolution guided by language models' only, graded 0.
T21 fine-tuned-lie-detectors-failed-to-generalize: torn 0/1; names alignment faking only as untested.
T01 collective-constitutional-ai: describes CAI AI-preference step and Elo only in passing, compares constitutions not RLHF vs CAI; torn 1/2, gave 1.
T01 claudes-character: one focused AI-ranking pipeline passage (no human labels) but no RLHF contrast; torn 1/2, gave 1 (lower).
T12 anthropic-research: topic page whose entries state findings on superposition and dictionary learning; torn 1/2, gave 1.
T24 prompt-engineering: measures effects of example/instruction text on accuracy, not system-prompt effects on refusals/persona; torn 1/2, gave 1.
T24 claude-opus-4-8-system-card: two short passages (claude.ai prompt reduced regressions, no numbers; persona prompt 97 percent); torn 1/2, gave 1.
T28 anthropic-research: topic page; thread overview plus entries give a few usage-distribution findings; torn 1/2, gave 1 (same as T12 treatment).
T28 measuring-ai-agent-autonomy-in-practice: one sentence on API domain shares (software engineering near 50 percent); torn 1/2, gave 1.
T28 how-claudes-values-vary-by-model-and-language: mentions task/topic descriptions clustered only as labeling; torn 0/1, gave 0.
T28 how-canada-uses-claude: geographic distribution plus request-cluster tilt, no occupations; torn 2/3, gave 2.
T33 classification-loss-functions: train-versus-test loss gap as overfitting example in one worked passage, page is about losses; torn 1/2, gave 1 (lower).
T33 roc-curves-for-diagnostic-tests: one paragraph on optimism of a cut-off chosen on the same data and honest estimate from new data or CV; torn 1/2, gave 1 (lower).
T43 what-is-topic-modeling: covers LSI, pLSA, LDA and fitting methods in a comparison table but not evaluation; torn 2/3, gave 2.
T43 vector-space-model-limits: LSI described in a short paragraph; torn 1/2, gave 1.
T19 measuring-progress-on-scalable-oversight: torn 0/1; it reports model access raising participants' confidence and participants' guarding against being primed; lower-of-the-two would be 0, but graded 0 per the lower-grade rule.
T29 introducing-anthropic-interviewer: torn 1/2; one paragraph of self-reported time saving and job anxiety, survey perceptions not measured effects; graded 1.
T29 the-anthropic-economic-index: torn 2/3; usage by occupation, wage and comparison with exposure forecasts, but not employment outcomes; graded 2.
T32 written-principles-and-model-behavior: torn 1/2; two bullets summarize sandwiching and debate results inside an index about prompts; graded 1.
T32 trustworthy-agents-in-practice: torn 0/1; human oversight of agents, not oversight of models beyond the overseer; graded 0.
T32 measuring-ai-agent-autonomy-in-practice: torn 0/1; same reason (one footnote on verification needing expertise); graded 0.
T40 result-diversification: torn 2/3 and 1/2; alpha-nDCG and the DCG discount are one section on a diversity variant, not graded vs binary measures; graded 2.
T40 mean-average-precision: torn 1/2; the binary-relevance weakness is one bullet plus a closing pointer to nDCG; graded 1.
T52 significance-testing: torn 2/3; sign, signed-rank and t-test assumptions are worked in an IR setting, efficiency and robustness only partly covered; graded 2.
T52 hypothesis-tests-for-a-mean: torn 1/2; one sign-test paragraph on Fisher's data and a sentence on weaker assumptions; graded 1.
T53 ai-risks-and-ethics: torn 1/2; the base-rate, PPV, TPR and FPR identity is worked but in a fairness context, not diagnostic tests; graded 2 (the relation itself is the section's content).
T55 grouping-and-pivot-tables: torn 2/3; crude vs direct standardization explained with an example on means, no indirect standardization or rates; graded 2.
T31 a-toy-evaluation-of-inference-code-tampering: torn 0/1; a backdoored toy model appears only as the test target, nothing on poisoning data; graded 0 per the lower-grade rule.
T01 stress-testing-model-specs: torn 1 vs 2; only one sentence says CAI is a way written principles enter training signals, no RLHF vs CAI comparison, so 1.
