---
title: Harness design for long-running application development
summary: Prithvi Rajasekaran's Anthropic engineering post (March 2026) separates the agent that builds from an agent that grades, first for frontend design (four written criteria, a Playwright-equipped evaluator, 5 to 15 iterations) and then for full-stack apps (planner, generator and evaluator); single runs it reports cost $9 for a solo agent against $200 for the harness on one game-maker prompt, and $124.70 for a simplified harness on Opus 4.6, with quality judged by the author.
tags: agents, harnesses, long-running agents, evaluators, LLM judges, frontend design, Claude Agent SDK, engineering
parent: anthropic-research
date: 2026-03-24
authors: Prithvi Rajasekaran (Anthropic Labs)
source: https://www.anthropic.com/research/harness-design-long-running-apps
---

Prithvi Rajasekaran (Anthropic Labs, engineering post, 24 March 2026) argues that agents grading their own work "reliably skew positive", and that a separate evaluator agent tuned to be skeptical is "far more tractable" than a self-critical generator. For frontend design, four written criteria (design quality, originality, craft, functionality) were given to a generator and to an evaluator that inspected the live page with Playwright, over 5 to 15 iterations per run of up to four hours. For full-stack apps, a planner expands a one-to-four-sentence prompt into a spec, and a generator and evaluator agree a "sprint contract" before each chunk of work. On one prompt for a retro game maker, a solo Claude Opus 4.5 agent ran 20 minutes for $9 and produced a game that did not respond to input; the harness ran 6 hours for $200 and produced one that played. A simplified harness on Opus 4.6 built a browser audio workstation in 3 hours 50 minutes for $124.70. Each result is one run, judged by the author.

## What the post reports

The post names two failure modes in long agentic coding ("Why naive implementations fall short"). The first is loss of coherence as context fills, including "context anxiety", in which some models "begin wrapping up work prematurely as they approach what they believe is their context limit". In earlier testing, the post says, Claude Sonnet 4.5 showed it strongly enough that compaction was not sufficient and context resets (a fresh agent with a structured handoff) became essential; Opus 4.5 "largely removed that behavior on its own", so this harness dropped resets and relied on the Claude Agent SDK's compaction ("The architecture"). The second is self-evaluation: agents "confidently praising the work" even when it is mediocre, especially on subjective tasks.

### Frontend design

The four criteria, given to both agents, ask whether the design is coherent, whether it shows "custom decisions" rather than "template layouts, library defaults, and AI-generated patterns", whether the craft is sound, and whether it is usable ("Frontend design: making subjective quality gradable"). The author weighted design quality and originality above craft and functionality, which Claude already did well, and calibrated the evaluator with few-shot examples carrying score breakdowns "aligned with my preferences".

The author reports that scores improved over iterations and then plateaued, not always linearly, and that a middle iteration was sometimes preferable to the last. Wording mattered: "the best designs are museum quality" pushed designs toward "a particular visual convergence". Even first iterations were "noticeably better than a baseline with no prompting at all", which the author reads as the criteria themselves steering the model. The post gives no scores, run counts or blind human ratings.

### Full-stack apps

The planner was told to be ambitious about scope, to stay at product level rather than detailed implementation, and to weave AI features into the spec. The generator worked one feature per sprint on a React, Vite, FastAPI and SQLite stack. The evaluator clicked through the running app with Playwright and graded each sprint against bugs found and criteria with hard thresholds; agents communicated through files ("The architecture").

On the game-maker prompt ("Running the harness"), the planner produced a 16-feature spec over ten sprints. In the author's assessment the harness's app had a usable layout, richer editors, built-in Claude features and a working play mode, while the solo app's entities "appeared on screen but nothing responded to input". Sprint 3 alone had 27 contract criteria; the post shows three evaluator findings with file-level diagnoses. Tuning the evaluator took "several rounds": out of the box, the author writes, "Claude is a poor QA agent" that would identify real issues, then "talk itself into deciding they weren't a big deal and approve the work anyway".

### Simplifying for Opus 4.6

Arguing that "every component in a harness encodes an assumption about what the model can't do on its own", the author removed components one at a time ("Iterating on the harness"). With Opus 4.6 the sprint construct was dropped and the evaluator moved to a single pass at the end; the planner stayed because without it the generator "under-scoped". The author concludes that the evaluator "is worth the cost when the task sits beyond what the current model does reliably solo". On a prompt for a browser digital audio workstation (a run the post implies, without naming the model, was on Opus 4.6: the builder ran "without the sprint decomposition that Opus 4.5 had needed"), the run took 3 hours 50 minutes and $124.70, of which three build rounds were $113.85 and three QA rounds $10.39 (this note's sums from the post's table), and QA caught display-only features and stubs. The author calls the result "far from a professional music production program" and notes that "Claude can't actually hear".

## Evidence and limits

Every comparison is one run per configuration, on one prompt, judged by the author, who also wrote the criteria and calibrated the evaluator to the author's preferences. The solo and harness runs differ in model calls, duration (20 minutes against 6 hours) and cost (over 20 times), so the comparison is of two budgets as well as two designs. No pass rates, evaluator-human agreement or repeated runs are reported. The evaluator and generator are both Claude, and the post itself notes the evaluator "is still an LLM that is inclined to be generous towards LLM-generated outputs".

## Limitations and open questions

- The post reports that criteria wording shaped outputs but does not measure how much of the gain came from the evaluator loop and how much from the criteria text in the generator's prompt.
- The evaluator missed small layout issues and "undiscovered bugs in more deeply nested features", by the author's account.
- On the earlier harness, this post says it used Sonnet 4.5 with context resets; the November 2025 post it describes names Opus 4.5 in its failure examples and does not mention resets (see [[effective-harnesses-for-long-running-agents|Effective harnesses for long-running agents]]).

## Research questions

1. **How large is self-evaluation leniency?** Scoring the same outputs by the generating agent, a separate evaluator and blind human raters, with agreement statistics, would measure it.
2. **Criteria or loop?** Runs with criteria in the generator's prompt only, the evaluator only, and both, on a fixed prompt set with repeated runs and blind raters, would separate the two effects.
3. **Where is the evaluator worth its cost?** Measuring defects caught per dollar across tasks of graded difficulty, for successive models, would locate the boundary the post describes.
4. **Is context anxiety a measurable behavior?** Recording premature wrap-up against context fill, with and without resets, across models, would test the post's account of Sonnet 4.5 and Opus 4.5.

## How it connects

- **Predecessor and successor.** It builds on [[effective-harnesses-for-long-running-agents|Effective harnesses for long-running agents]] (November 2025) and is cited by [[scaling-managed-agents-with-stable-interfaces|Scaling Managed Agents: Decoupling the brain from the hands]] (April 2026) for the context-anxiety example.
- **Simplicity.** It quotes [[building-effective-agents|Building effective agents]] (December 2024): "find the simplest solution possible, and only increase complexity when needed".
- **Model graders.** The evaluator is an LLM judge; [[language-models-as-judges|Language Models as Judges]] treats calibration against human raters, and [[demystifying-evals-for-ai-agents|Demystifying evals for AI agents]] (January 2026) gives Anthropic's advice on model-based graders.

## References

- Rajasekaran, P. (2026, March 24). Harness design for long-running application development. Anthropic. https://www.anthropic.com/research/harness-design-long-running-apps (the address https://www.anthropic.com/engineering/harness-design-long-running-apps redirects here). Page as fetched 23 December 2026.
- Young, J. (2025, November 26). Effective harnesses for long-running agents. Anthropic. https://www.anthropic.com/research/effective-harnesses-for-long-running-agents
