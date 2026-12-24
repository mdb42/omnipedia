---
title: An update on recent Claude Code quality reports
summary: Anthropic's postmortem (23 April 2026) traces user reports of worse Claude Code responses to three product changes, not to the models or the API: a default reasoning effort lowered from high to medium (4 March to 7 April), a bug that cleared Claude's earlier thinking on every turn after an idle hour (26 March to 10 April), and a system-prompt length limit that cost 3% on one evaluation (16 to 20 April); it lists process changes and reset subscribers' usage limits.
tags: Claude Code, postmortem, incident report, reasoning effort, extended thinking, prompt caching, system prompts, evaluation
parent: anthropic-research
date: 2026-04-23
authors: Anthropic
source: https://www.anthropic.com/research/april-23-postmortem
---

Anthropic's postmortem of 23 April 2026, unsigned, traces a month of user reports that Claude's responses had worsened to three separate changes in Claude Code, the Claude Agent SDK and Claude Cowork; "The API was not impacted", and "We never intentionally degrade our models". First, on 4 March the default reasoning effort in Claude Code went from high to medium to cut long latencies; it was reverted on 7 April (Sonnet 4.6 and Opus 4.6). Second, on 26 March a change meant to clear old thinking once from sessions idle over an hour cleared it on every turn thereafter, making Claude "seem forgetful and repetitive" and draining usage limits through cache misses; it was fixed on 10 April in v2.1.101 (Sonnet 4.6 and Opus 4.6). Third, on 16 April a system-prompt instruction limiting text length, shipped with Opus 4.7, was reverted on 20 April after an ablation showed a 3% drop on one evaluation (Sonnet 4.6, Opus 4.6 and Opus 4.7). Because each affected a different slice of traffic on a different schedule, the post says, the combined effect "looked like broad, inconsistent degradation". Anthropic reset usage limits for all subscribers.

## The three changes

**Default effort** ("A change to Claude Code's default reasoning effort"). Opus 4.6 launched in Claude Code in February with high effort as default; some users saw it think for long enough, "causing the UI to appear frozen". Internal evaluations found medium effort gave "slightly lower intelligence with significantly less latency for the majority of tasks", and it became the default, explained in an in-product dialog. Users reported Claude Code "felt less intelligent", most kept the default despite design changes to make it visible, and the change was reversed on 7 April; defaults are now "xhigh" for Opus 4.7 and high for other models. The post's chart (Agentic coding performance by effort level, Anthropic's internal autonomous agentic coding evaluation) prints no values; measured in pixels against its axis by this note, and so approximate, Opus 4.6 scored about 49% at medium and about 55% at high effort, so "slightly lower" corresponds to roughly 6 points on that evaluation.

**Thinking dropped after idle sessions** ("A caching optimization that dropped prior reasoning"). The intent was that a session idle for over an hour, which would miss the prompt cache anyway, could resume more cheaply by sending only the most recent thinking block once (the `clear_thinking_20251015` API header with `keep:1`). The bug kept the setting on for the rest of the process, so every later request discarded earlier reasoning, and a message sent mid-tool-use dropped even the current turn's reasoning: Claude continued "increasingly without memory of why it had chosen to do what it was doing". The resulting cache misses are, the post says, what it believes drove reports of usage limits draining fast. Two unrelated changes made it hard to reproduce: an internal-only server-side experiment on message queuing, and a change in how thinking is displayed that "suppressed this bug in most CLI sessions". It passed "multiple human and automated code reviews", unit and end-to-end tests and internal use, and took "over a week" to diagnose. Back-tested on the offending pull requests with full repository context, Anthropic's Code Review tool found the bug using Opus 4.7 but not Opus 4.6.

**A length limit in the system prompt** ("A system prompt change to reduce verbosity"). Opus 4.7, the post says, "tends to be quite verbose". Among several measures, the system prompt gained the instruction: "Length limits: keep text between tool calls to ≤25 words. Keep final responses to ≤100 words unless the task requires more detail." After weeks of internal testing with "no regressions in the set of evaluations we ran", it shipped with Opus 4.7 on 16 April. Later line-by-line ablations on a broader set of evaluations found one evaluation with "a 3% drop for both Opus 4.6 and 4.7", and the line was reverted on 20 April. The post does not name the evaluation, say whether the 3% is relative or in points, or say whether it was the only evaluation to move.

## Commitments

The post lists changes ("Going forward"): more internal staff on the exact public build; improved Code Review, including additional repositories as context, shipped to customers; a broad per-model evaluation suite for every system-prompt change, continued ablations, and new review tooling; guidance in Claude Code's CLAUDE.md that model-specific changes be gated to their model; and soak periods, broader evaluations and gradual rollouts for changes that could trade against intelligence. It also announced an @ClaudeDevs account on X and threads on GitHub. Some are reported as done (the review tooling "we have built", the CLAUDE.md guidance, the X account) or under way (repository context for Code Review is "now landing"); the rest are statements of intent, and the post reports no results from any of them.

## Evidence and limits

The post is Anthropic's account of its own product's failures; it reports no measurement of how many users or sessions each change affected. Its attributions of the reports to the three changes rest on its investigation, and its statement that the API and inference layer were unaffected is not supported by data in the post. Reports, it says, were at first hard to distinguish "from normal variation in user feedback", and "neither our internal usage nor evals initially reproduced the issues". The post credits users' /feedback reports and public reproducible examples for the diagnosis.

## Limitations and open questions

- Effort defaults trade capability against latency and usage limits; the post's evaluation chart shows the trade for two models on one internal evaluation.
- That one prompt line could cost measurable performance while passing the evaluations first run bears, in this note's reading, on how system-prompt changes are tested; the commitments address it.
- How large each change's effect was on users is not reported.

## Research questions

1. **How sensitive is agentic performance to system-prompt wording?** Line-by-line ablations of a production system prompt across a broad evaluation suite, reported per line with intervals, would measure the effect the post found once.
2. **Can user reports detect regressions earlier?** Comparing the timing of feedback volume against change dates, for this and other incidents, would show how quickly reports separate from normal variation.
3. **How much does dropped reasoning cost?** Controlled runs with full, once-cleared and per-turn-cleared thinking, scored on long agentic tasks, would quantify the bug's effect.

## How it connects

- **An earlier postmortem.** [[a-postmortem-of-three-recent-issues|A Postmortem of Three Claude Infrastructure Bugs]] (September 2025) traced an earlier wave of degradation reports to three infrastructure bugs; this post's three causes are product changes instead. The comparison is this note's.
- **Models involved.** [[claude-opus-4-6-system-card|System Card: Claude Opus 4.6]], [[claude-sonnet-4-6-system-card|System Card: Claude Sonnet 4.6]] and [[claude-opus-4-7-system-card|System Card: Claude Opus 4.7]].
- **Reasoning and effort.** [[claudes-extended-thinking|Claude's extended thinking]] describes the visible thinking that the bug removed from context.
- **Evaluation practice.** [[demystifying-evals-for-ai-agents|Demystifying evals for AI agents]] (January 2026) recommends balanced suites and transcript reading; this incident is a case where the suites run first did not catch a regression.
- **Prompting.** [[prompt-engineering|Prompt Engineering]] covers system prompts as instructions to the model.

## References

- Anthropic (2026, April 23). An update on recent Claude Code quality reports. https://www.anthropic.com/research/april-23-postmortem (the address https://www.anthropic.com/engineering/april-23-postmortem redirects here). Page and its images as fetched 23 December 2026.
