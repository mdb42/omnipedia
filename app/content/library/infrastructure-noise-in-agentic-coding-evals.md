---
title: Quantifying infrastructure noise in agentic coding evals
summary: Gian Segato's Anthropic engineering post (February 2026) reports that running Terminal-Bench 2.0 under six container resource settings, from per-task specs enforced as a hard limit to uncapped, with the same Claude model and harness, moved infrastructure errors from 5.8% to 0.5% and success by 6 percentage points (p < 0.01), with success flat within noise up to 3x headroom; a SWE-bench crossover moved 1.54 points; the post recommends separate guaranteed and kill limits and skepticism toward leaderboard gaps under 3 points.
tags: evaluation, benchmarks, agents, coding agents, Terminal-Bench, SWE-bench, reproducibility, engineering
parent: anthropic-research
date: 2026-02-05
authors: Gian Segato (Anthropic)
source: https://www.anthropic.com/research/infrastructure-noise
---

Gian Segato (Anthropic engineering post, 5 February 2026) reports that how an evaluation's containers are resourced can move agentic coding scores by more than the margins that separate models on leaderboards. Anthropic ran Terminal-Bench 2.0 on Google Kubernetes Engine under six resource settings, from the benchmark's per-task CPU and memory specs enforced as both guarantee and kill limit ("1x") to no cap, with the same Claude model, harness and tasks. Infrastructure errors fell from 5.8% at 1x to 0.5% uncapped; from 1x to 3x, success changed within noise (p = 0.40), and above 3x it rose faster than errors fell, for a total gain of 6 percentage points (p < 0.01). A crossover on SWE-bench (227 problems, 10 samples each, RAM up to 5x) moved scores 1.54 points. The post recommends specifying a guaranteed allocation and a separate kill threshold per task, and treating leaderboard differences under 3 points with skepticism until configurations are documented and matched. It does not name the model or the number of runs per setting.

## How the effect was found

While calibrating its setup, the team found its Terminal-Bench 2.0 scores did not match the official leaderboard and that up to 6% of tasks failed on pod errors "unrelated to the model's ability" ("How we got here"). The cause was enforcement. Container runtimes take two parameters, a guaranteed allocation and a hard limit at which the container is killed. Anthropic's setup set both to the task's spec, leaving "zero headroom for transient spikes", while the leaderboard's sandboxing provider allows temporary overallocation.

## Results

- **Terminal-Bench 2.0, six settings** (1x, 1.5x, 2x, 3x, 4x, uncapped). Infrastructure errors fell monotonically, from 5.8% at 1x to 2.1% at 3x (p < 0.001) and 0.5% uncapped. Success from 1x through 3x fluctuated "within the margins of noise (p=0.40)"; the post says most tasks that crashed at 1x "would have failed regardless", which it says it observed in the data. From 3x to uncapped, errors fell a further 1.6 points while "success jumps almost 4 percentage points"; the total gain over 1x was 6 points (p < 0.01). Named tasks that gained with memory headroom include rstan-to-pystan and compile-compcert.
- **The chart.** The post's one figure (Success rate vs infra error rate) plots mean reward and infrastructure error at each setting without printing values. Measured in pixels against its axis ticks by this note, it shows mean reward of about 64% at 1x, 66% at 1.5x and 2x, 67% at 3x and 4x, and 69% uncapped, and infrastructure errors of about 5.8%, 3.3%, 3.0%, 2.0%, 1.6% and 0.6%. These are this note's approximate readings, not the post's numbers. The error bars agree with the text's figures to within about 0.1 point; the reward bars do not. On that reading the gain from 1x to uncapped is about 5 points and from 3x to uncapped about 1.6 points, smaller than the text's 6 and "almost 4"; the figure does not say whether it shows the same runs as the text.
- **Other models.** "We replicated the core finding across different Anthropic models": the direction held and the magnitude varied. For models other than Claude, "The same trends seem to hold", but "we haven’t rigorously tested them."
- **SWE-bench crossover.** With total RAM varied up to 5x baseline over 227 problems and 10 samples each, scores rose monotonically with RAM but were only 1.54 points higher at 5x than at 1x.

The post does not name the Claude model behind the Terminal-Bench results, the number of runs per setting, or the test behind each p-value. Grading is the benchmarks' own test-based checking.

## The interpretation

Up to about 3x, the post argues, extra resources fix reliability ("the eval gets more stable without getting easier"); above it, they let agents use strategies that only work with generous allocations, such as installing large dependencies or running memory-heavy test suites, so "limits can actually change what the eval measures" ("How this affects measurement"). Its example is bn-fit-modify, a Bayesian-network task in which some models first install pandas, networkx and scikit-learn, which runs out of memory under tight limits, while a standard-library solution exists. Tight limits reward lean strategies and loose ones reward heavy ones; "Both are legitimate things to test", but one score without the configuration hides which was tested.

Other sources of variance are named but not quantified: time limits in some configurations, cluster health, concurrency, egress bandwidth, and pass rates that fluctuate with time of day, observed "anecdotally" and attributed to API latency ("Other sources of variance").

## Recommendations

The post recommends that evals specify both a guaranteed allocation and a kill threshold per task, calibrated so that scores at floor and ceiling "fall within noise of each other"; for Terminal-Bench 2.0 it offers 3x as such a setting, which cut errors by about two-thirds while the score lift stayed within noise ("What we recommend"). It asks labs to treat resource configuration as "a first-class experimental variable" and benchmark maintainers to specify enforcement. Its rule of thumb ("Why we care"): differences below 3 points "deserve skepticism until the eval configuration is documented and matched". It notes that naive binomial intervals already span 1 to 2 points and that the infrastructure effects "stack on top of that".

The post observes that a model provider can shield its evaluations by dedicating hardware, which external evaluators "can't easily do". Anthropic publishes scores on these benchmarks for its own models.

## Limitations and open questions

- The evidence is internal runs with unstated replication; the p-values are reported without the tests or sample sizes behind them.
- The cross-model claim rests on Anthropic models; the effect on other developers' models is "not rigorously tested".
- The text's success gains and the chart's bars differ as described above; the reader should cite the text's figures as the post's and note the chart.

## Research questions

1. **How large is the effect across models and benchmarks?** Running several developers' models on Terminal-Bench and other agentic benchmarks at fixed resource settings, with repeated runs and reported intervals, would test generality.
2. **How much does time of day matter?** Scheduled repeated runs with API latency logged would quantify the anecdote.
3. **Does the 3x setting generalize?** Calibrating floor and ceiling per benchmark by the post's within-noise rule and comparing the resulting multipliers would test whether one setting can be recommended.

## How it connects

- **Evaluation practice.** [[demystifying-evals-for-ai-agents|Demystifying evals for AI agents]] (January 2026) advises isolated trials and stable environments; this post measures what happens when the environment varies.
- **Statistics.** [[a-statistical-approach-to-model-evaluations|Adding Error Bars to Evals]] (November 2024) argues for reported intervals; [[statistics-of-model-evaluation|Statistics of Model Evaluation]] and [[power-analysis-for-evaluations|Power Analysis for Evaluations]] give the methods.
- **Published scores.** The same day's [[claude-opus-4-6-system-card|System Card: Claude Opus 4.6]] applies this configuration to its Terminal-Bench 2.0 result (Section 2.5): guaranteed resources at 1x the task specs with a kill ceiling at 3x, all 89 tasks run 15 times in three batches at different times (1,335 trials), for a 65.4% average pass rate at max effort, and it links this post for the rationale.

## References

- Segato, G. (2026, February 5). Quantifying infrastructure noise in agentic coding evals. Anthropic. https://www.anthropic.com/research/infrastructure-noise (the address https://www.anthropic.com/engineering/infrastructure-noise redirects here). Page and its chart image as fetched 23 December 2026.
