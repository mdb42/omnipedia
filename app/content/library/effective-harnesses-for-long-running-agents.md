---
title: Effective harnesses for long-running agents
summary: Justin Young's Anthropic engineering post (November 2025) describes a two-prompt harness for coding agents that work across many context windows, an initializer session that writes a JSON feature list, a progress file, an init script and a first git commit, and coding sessions that take one feature at a time, test it end to end in a browser and leave a commit and notes; the evidence is the team's experience building a claude.ai clone, with no measurements.
tags: agents, harnesses, long-running agents, context windows, Claude Agent SDK, coding agents, engineering
parent: anthropic-research
date: 2025-11-26
authors: Justin Young (Anthropic)
source: https://www.anthropic.com/research/effective-harnesses-for-long-running-agents
---

Justin Young (Anthropic engineering post, 26 November 2025) describes how the team got a coding agent built on the Claude Agent SDK to make steady progress on a project too large for one context window. Run in a loop with compaction and a one-line prompt ("build a clone of claude.ai"), Claude Opus 4.5 failed in two ways, the post reports: it tried to build everything at once and ran out of context mid-feature, and later sessions saw partial progress and declared the job done. The fix is two prompts over the same harness: an initializer session that writes a list of over 200 end-to-end features, all marked failing, a progress file, an `init.sh` script and a first git commit; and coding sessions that read those files, check that the app still runs, implement one feature, test it through browser automation and leave a commit and progress notes. The post reports no measurements; its evidence is the team's own runs.

## What the post addresses

The problem is that each agent session starts with no memory of earlier ones, like "engineers working in shifts" with no handover ("The long-running agent problem"). Compaction, which summarizes earlier context in place, "isn't sufficient", the post says, because it "doesn't always pass perfectly clear instructions to the next agent". The post's goal is a "clean state" at the end of every session: code fit to merge to a main branch, without major bugs and documented well enough that the next session can start a new feature at once.

Footnote 1 says the initializer and coding agents are separate "only because they have different initial user prompts"; the system prompt, tools and harness were otherwise identical. Code examples are in Anthropic's `claude-quickstarts` repository (`autonomous-coding`), which the post links; this note did not check the repository.

## The harness

- **Feature list** ("Feature list"). The initializer expands the user's prompt into a JSON file of end-to-end features, each with steps and a `passes` field set to false. Coding agents may change only that field, under the instruction "It is unacceptable to remove or edit tests because this could lead to missing or buggy functionality." The post says JSON was chosen because the model was "less likely to inappropriately change or overwrite" it than Markdown, a judgment from experimentation that it does not quantify.
- **One feature at a time** ("Incremental progress"). Each coding session takes the highest-priority unfinished feature, commits with a descriptive message and updates the progress file, so that later sessions can revert bad changes with git.
- **End-to-end testing** ("Testing"). Without explicit prompting, Claude tended to mark features complete after unit tests or `curl` checks while the feature did not work end to end. Told to test with browser automation (the Puppeteer MCP server) "as a human user would", it "mostly did well", and the post says these tools "dramatically improved performance". It names a remaining gap: Claude cannot see browser-native alert dialogs through Puppeteer, and features relying on them "tended to be buggier".
- **Getting up to speed** ("Getting up to speed"). Each session starts by running `pwd`, reading the git log and progress file, reading the feature list, starting the server with `init.sh` and running a basic end-to-end test before new work, so that a broken app is fixed before it is built upon.

A table in the post pairs four failure modes (declaring victory early, leaving bugs or undocumented progress, marking features done prematurely, spending time working out how to run the app) with what the initializer and the coding agent each do about them.

## Evidence and limits

The post reports no success rates, feature counts completed, costs or comparisons between harness versions; "dramatically improved" and "critical" are the author's assessments of runs the post does not quantify. Its one worked case is a claude.ai clone, and the post itself says the demonstration "is optimized for full-stack web app development". It calls the work "one possible set of solutions".

## Limitations and open questions

- The post leaves open whether one general coding agent or a team of specialized agents (testing, quality assurance, cleanup) works better ("Future work"). The later [[harness-design-for-long-running-apps|Harness design for long-running application development]] (March 2026) takes up that question with a separate evaluator agent.
- It hopes the lessons carry to "scientific research or financial modeling", which it does not test.
- The post never says which model ran the finished harness. It names a model once, for the baseline failures in the opening: "even a frontier coding model like Opus 4.5" running in a loop with compaction. The March 2026 post says this earlier harness "used Sonnet 4.5" and had "context resets between sessions" ("The architecture"), and Scaling Managed Agents (April 2026) repeats that account. This post speaks of compaction and fresh context windows, not of resets; a reader citing the model should cite the March post for it and note the difference.

## Research questions

1. **How much does each component contribute?** An ablation removing the feature list, the progress file, the start-of-session test or browser testing in turn, on a fixed set of build prompts with repeated runs, would measure each one's effect on completed features.
2. **Does JSON resist unwanted edits better than Markdown?** Counting unauthorized changes to the same feature list stored in each format, across sessions and models, would test the post's claim.
3. **Do the practices transfer outside web development?** Applying the same harness to long tasks with other verifiers (data analysis, scientific code) and reporting completion would answer the post's hope.

## How it connects

- **Later harness posts.** [[harness-design-for-long-running-apps|Harness design for long-running application development]] (March 2026) builds a planner-generator-evaluator harness on this one; [[scaling-managed-agents-with-stable-interfaces|Scaling Managed Agents: Decoupling the brain from the hands]] (April 2026) cites both as the background for a hosted service. [[long-running-claude-for-scientific-computing|Long-running Claude for scientific computing]] (March 2026) applies a progress file, test oracle and git to scientific code, and [[building-a-c-compiler-with-parallel-claudes|Building a C compiler with a team of parallel Claudes]] (February 2026) runs a similar loop with many agents in parallel. [[demystifying-evals-for-ai-agents|Demystifying evals for AI agents]] (January 2026) names this harness as one built on Claude Code's primitives.
- **Earlier guidance.** [[building-effective-agents|Building effective agents]] (December 2024) sets out the workflow and agent patterns these harnesses extend.
- **Context management.** Compaction and memory files are treated in [[compacting-conversation-history|Compacting Conversation History]], [[long-context-and-context-management|Long Context and Context Management]] and [[the-components-of-agent-memory|The components of agent memory]].

## References

- Young, J. (2025, November 26). Effective harnesses for long-running agents. Anthropic. https://www.anthropic.com/research/effective-harnesses-for-long-running-agents (the address https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents redirects here). Page as fetched 23 December 2026.
- Rajasekaran, P. (2026, March 24). Harness design for long-running application development. Anthropic. https://www.anthropic.com/research/harness-design-long-running-apps. Checked for its description of the earlier harness.
