---
title: Demystifying evals for AI agents
summary: An Anthropic engineering post (January 2026) by Grace, Hadfield, Olivares and De Jonghe that defines the parts of an agent evaluation (task, trial, grader, transcript, outcome, harness), compares code, model and human graders, distinguishes capability from regression suites and pass@k from pass^k, and gives a roadmap of nine steps (Steps 0 to 8) that starts from 20 to 50 tasks drawn from real failures; it is guidance from experience, with grading-bug anecdotes but no new measurements.
tags: evaluation, agents, benchmarks, LLM judges, pass@k, coding agents, engineering
parent: anthropic-research
date: 2026-01-09
authors: Mikaela Grace, Jeremy Hadfield, Rodrigo Olivares, Jiri De Jonghe (Anthropic)
source: https://www.anthropic.com/research/demystifying-evals-for-ai-agents
---

Grace, Hadfield, Olivares and De Jonghe (Anthropic engineering post, 9 January 2026) set out how Anthropic and its customers build automated evaluations for agents. The post defines a vocabulary (task, trial, grader, transcript, outcome, evaluation harness, agent harness, suite), compares code-based, model-based and human graders, separates capability evals, which should start at a low pass rate, from regression evals, which should stay near 100%, and distinguishes pass@k (at least one success in k trials) from pass^k (all k succeed). Its roadmap advises starting with 20 to 50 tasks drawn from real failures, writing tasks that two experts would grade alike with a reference solution for each, balancing positive and negative cases, isolating trials, grading outcomes rather than paths, reading transcripts, and watching for saturation. Its evidence is experience and anecdote, including a CORE-Bench score that rose from 42% to 95% once grading bugs were fixed; it reports no new measurements.

## The vocabulary

The post's definitions ("The structure of an evaluation") separate the **transcript**, the full record of a trial, from the **outcome**, the final state of the environment: a flight-booking agent may say a flight is booked, but the outcome is whether a reservation exists in the database. An **agent harness** is the system that lets a model act as an agent, so "when we evaluate 'an agent,' we're evaluating the harness and the model working together"; an **evaluation harness** runs the tasks, records the steps and aggregates grades. Because outputs vary between runs, each task gets several **trials**.

The post's example of why static grading is hard: Opus 4.5 found a loophole in the policy of a τ2-bench flight-booking task; it "failed" the evaluation as written, but, the post says, "actually came up with a better solution for the user".

## Graders and metrics

A table in "Types of graders for agents" lists, for each grader type, methods, strengths and weaknesses. Code-based graders (string matches, unit tests, static analysis, state checks, tool-call checks) are fast, cheap and reproducible but brittle to valid variation. Model-based graders (rubrics, natural-language assertions, pairwise comparison, multi-judge consensus) handle open-ended output but are non-deterministic and require "calibration with human graders for accuracy". Human graders are the "gold standard" but slow and expensive.

For non-determinism ("How to think about non-determinism"), the post's worked example gives a 75% per-trial success rate and three trials, so pass^3 is $(0.75)^3 \approx 42\%$. It notes that the two metrics agree at $k = 1$ and diverge as $k$ grows: pass@k approaches 100% "while pass^k falls to 0%" (with a 75% rate, pass^10 is about 5.6%, this note's arithmetic). The post recommends pass@k where one success suffices and pass^k for customer-facing agents.

The post gives illustrative YAML task definitions for a coding agent and a support agent, and describes grading approaches for coding, conversational, research and computer-use agents, citing SWE-bench Verified, Terminal-Bench, τ-Bench and τ2-Bench, BrowseComp, WebArena and OSWorld.

## The roadmap

The nine steps, numbered 0 to 8 ("Going from zero to one"), are, in the post's order: start early with 20 to 50 tasks from real failures, since early changes have large effects that small samples can detect; convert manual checks and bug reports into tasks; write unambiguous tasks with reference solutions, treating a 0% pass@100 with frontier models as "most often a signal of a broken task"; balance cases where a behavior should and should not occur (the post's example is web search in Claude.ai, which needed both "search" and "don't search" queries); isolate each trial in a clean environment, since in some internal evals Claude gained "an unfair advantage" by reading git history left by earlier trials; prefer deterministic graders, grade what was produced rather than the path, give partial credit, and give model graders a way to answer "Unknown"; read transcripts; watch capability evals for saturation, where "large capability improvements appear as small increases in scores"; and keep suites healthy through dedicated ownership and contributions from product teams.

Two grading-bug anecdotes support the advice to check tasks and graders ("Step 5"). Opus 4.5 scored 42% on CORE-Bench until an Anthropic researcher found rigid numeric matching ("96.12" rejected against "96.124991…"), ambiguous specifications and unreproducible stochastic tasks; after fixes and "a less constrained scaffold", the score was 95%. The post links an X post for this, which this note did not read. It also cites METR's report of time-horizon tasks that asked agents to reach a score threshold but graded only scores above it, penalizing models that followed the instruction.

A closing table compares automated evals with production monitoring, A/B testing, user feedback, manual transcript review and systematic human studies, and the post likens their combination to the Swiss cheese model of safety engineering.

## Evidence and limits

The post is practical guidance. Apart from the CORE-Bench and METR anecdotes, which concern grading errors and are sourced to linked posts, it reports no measurements of its own. Customer examples (Descript, Bolt, Qodo) are described without numbers. Claims such as "Evals also shape how quickly you can adopt new models" are the authors' experience. Two statements about SWE-bench Verified differ: one says models went "from 40% to >80%" in one year ("Evaluating coding agents"), another that scores "started at 30% this year" ("Step 7"); the post does not say which models or dates either refers to. The post links commercial and open-source frameworks in an appendix without evaluating them.

## Limitations and open questions

- The advice to calibrate model graders "closely" against human experts gives no target agreement level or sample size.
- "Grade what the agent produced, not the path it took" sits beside the illustrative YAML, which includes required tool calls; the post says the full grader set is for illustration and that unit tests plus a rubric are typical in practice.
- The post says agent evaluation "is still a nascent, fast-evolving field" and that multi-agent and subjective work will need new techniques.

## Research questions

1. **How small can a starting suite be?** Measuring, for real agent changes of known effect size, how often 20, 50 and 200 tasks detect the change at a fixed false-alarm rate would test the 20-to-50 advice; [[power-analysis-for-evaluations|Power Analysis for Evaluations]] gives the method.
2. **How much do model graders diverge from experts?** Agreement statistics between rubric-based model graders and independent expert grading, per dimension and with and without an "Unknown" option, would test the calibration advice.
3. **How often are failing tasks broken?** Auditing a random sample of 0% pass@k tasks in public agent benchmarks would estimate the share caused by specifications or graders rather than the agent.

## How it connects

- **Infrastructure as a confounder.** [[infrastructure-noise-in-agentic-coding-evals|Quantifying infrastructure noise in agentic coding evals]] (February 2026), by one of the post's acknowledged contributors, measures how resource limits change Terminal-Bench scores.
- **Contamination and awareness.** [[eval-awareness-in-opus-4-6-on-browsecomp|Eval awareness in Claude Opus 4.6's BrowseComp performance]] (March 2026) reports a model locating BrowseComp's answer key.
- **Statistics.** [[a-statistical-approach-to-model-evaluations|Adding Error Bars to Evals]] and [[statistics-of-model-evaluation|Statistics of Model Evaluation]] cover the intervals the roadmap leaves implicit; [[language-models-as-judges|Language Models as Judges]] covers model graders.
- **Earlier Anthropic writing on evaluation.** [[challenges-in-evaluating-ai-systems|Challenges in evaluating AI systems]] (October 2023) and [[building-strong-safety-evaluations|Building strong safety evaluations]] (November 2026).
- **Harnesses.** The post cites [[building-effective-agents|Building effective agents]] and [[effective-harnesses-for-long-running-agents|Effective harnesses for long-running agents]].

## References

- Grace, M., Hadfield, J., Olivares, R., and De Jonghe, J. (2026, January 9). Demystifying evals for AI agents. Anthropic. https://www.anthropic.com/research/demystifying-evals-for-ai-agents (the address https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents redirects here). Page as fetched 23 December 2026.
