---
title: How We Built Our Multi-Agent Research System
summary: Anthropic's June 2025 engineering post describes the orchestrator-worker design behind Claude's Research feature (a lead agent that plans and spawns parallel search subagents, then a citation agent) and reports internal figures without methods: the multi-agent system scored 90.2% higher than single-agent Claude Opus 4 on an internal research evaluation, token usage explained 80% of performance variance on BrowseComp, and multi-agent runs used about 15 times the tokens of chat.
tags: agents, multi-agent systems, orchestrator-workers, search, evaluation, LLM-as-judge, tool design, prompting
parent: anthropic-research
date: 2025-06-13
authors: Jeremy Hadfield, Barry Zhang, Kenneth, Florian Scholz, Jeremy Fox, Daniel Ford (Anthropic)
source: https://www.anthropic.com/research/multi-agent-research-system
---

This Anthropic engineering post of 13 June 2025 describes the system behind Claude's Research feature. A lead agent (Claude Opus 4 in the reported comparison) plans a search strategy, saves the plan to memory, and spawns subagents (Claude Sonnet 4) that search in parallel with their own context windows and return condensed findings; a separate citation agent then attaches sources to claims. The post reports that this system "outperformed single-agent Claude Opus 4 by 90.2% on our internal research eval"; that on BrowseComp, a benchmark of hard-to-find web information, three factors explained 95% of performance variance and token usage alone 80%; and that multi-agent runs used about 15 times the tokens of a chat. None of these numbers comes with a method, sample size or interval. The rest of the post is prompting, evaluation and engineering lessons from Anthropic's experience.

## The design

The post argues that research suits agents because the steps cannot be predicted in advance, and that "the essence of search is compression": subagents explore separate aspects in their own context windows and pass only the most important tokens to the lead agent (section "Benefits of a multi-agent system"). The architecture is the orchestrator-worker pattern described in [[building-effective-agents|Building effective agents]]. The lead agent saves its plan to memory because a context above 200,000 tokens "will be truncated"; subagents use interleaved thinking after tool results; the lead decides whether to spawn more subagents; a CitationAgent then locates citations in the gathered documents (process diagram caption). Subagents run synchronously: the lead waits for each batch to finish, which the post names as a bottleneck it expects to remove (section "Production reliability").

## The reported numbers

- **Multi-agent against single agent:** "90.2%" better on "our internal research eval", with Claude Opus 4 leading Claude Sonnet 4 subagents against a single Claude Opus 4 agent. The evaluation, its size and its scoring are not described, and "outperformed by 90.2%" is not defined (relative improvement in a score, presumably). The example given is a query to list the board members of the companies in the S&P 500 Information Technology sector, which the multi-agent system answered and the single agent did not.
- **What explains performance on BrowseComp:** token usage "by itself explains 80% of the variance", with the number of tool calls and the model choice as the other two of three factors explaining 95%. The analysis (which runs, which regression) is not given. The post reads this as validating the architecture, since separate context windows let a system spend more tokens. It adds that upgrading to Claude Sonnet 4 "is a larger performance gain than doubling the token budget on Claude Sonnet 3.7".
- **Cost:** agents use "about 4× more tokens than chat interactions", multi-agent systems "about 15×" (from "our data", unspecified).
- **Tool-description rewriting:** a tool-testing agent that used a flawed MCP tool dozens of times and rewrote its description produced "a 40% decrease in task completion time for future agents using the new description".
- **Parallelism:** running 3 to 5 subagents at once, each using 3 or more tools in parallel, "cut research time by up to 90% for complex queries".
- **Use:** a Clio analysis (figure caption, closing section) gives the most common uses of Research, led by "developing software systems across specialized domains (10%)".

The post also states where the design does not fit: tasks in which all agents need the same context or have many dependencies, such as most coding, and tasks whose value does not justify the token cost.

## Prompting and evaluation lessons

The prompting principles, from observing agents step by step in simulations of the production prompts and tools, include: give each subagent an objective, output format, tool guidance and boundaries (vague delegation led subagents to duplicate one another's searches); embed scaling rules in the prompt (one agent with 3 to 10 tool calls for a simple fact, more than 10 subagents for complex research); give heuristics for choosing tools; let Claude 4 models diagnose failing prompts and rewrite them; and start with short, broad queries before narrowing (section "Prompt engineering and evaluations"). The post's summary is that it encoded "good heuristics rather than rigid rules". Early failures it lists include "spawning 50 subagents for simple queries".

On evaluation, it recommends starting with about 20 queries drawn from real usage, because early changes have large effects (a prompt change "might boost success rates from 30% to 80%"); grading with a single LLM judge that scores factual accuracy, citation accuracy, completeness, source quality and tool efficiency from 0.0 to 1.0 with a pass or fail, which it found "the most consistent and aligned with human judgements" (no agreement figures are given); and human testing, which found that early agents chose "SEO-optimized content farms" over academic PDFs and personal blogs (section "Effective evaluation of agents"). The appendix adds end-state evaluation for agents that change state, and subagents that write outputs to a filesystem and return references, to avoid a "game of telephone".

## Limitations and open questions

Every number in the post comes from internal evaluations, analyses or usage data (BrowseComp is public, but the runs and the analysis are not), without sample sizes, grader validation or variance, so none can be checked or compared with other systems. The 90.2% comparison holds the model family fixed but changes both architecture and total tokens, and the post's own variance analysis, on BrowseComp rather than the internal evaluation, attributes most of the variance to tokens; the evaluation does not separate the effect of the architecture from the effect of spending more. The judge's agreement with human graders is asserted, not reported. The post is a developer's account of its own product.

## Research questions

1. **Architecture or budget?** Comparing a multi-agent system with a single agent given the same total token budget (for example through compaction or longer runs) on a public benchmark would test whether the 90.2% gain survives once spending is equal.
2. **How reliable is the single LLM judge?** Reporting agreement between the rubric judge and independent human graders, by criterion, would show where automated grading of research reports can be trusted.
3. **What does the citation step catch?** Measuring citation accuracy with and without the separate citation agent would show what the extra pass adds.

## How it connects

- **Patterns.** The orchestrator-worker pattern is defined in [[building-effective-agents|Building effective agents]]. [[patterns-and-problems-in-multiagent-systems|Patterns and problems in emerging multiagent systems]] (August 2026) reports later experiments with groups of Claude agents, including coordination failures.
- **Context.** [[effective-context-engineering-for-ai-agents|Effective context engineering for AI agents]] (September 2025) cites this post for sub-agent architectures that return condensed summaries.
- **Tools.** The tool-testing agent anticipates the evaluation-driven method of [[writing-tools-for-agents|Writing effective tools for agents]] (September 2025). This connection is the note's.
- **Retrieval.** The post contrasts its multi-step search with static retrieval-augmented generation; see [[retrieval-in-a-loop|Retrieval in a Loop]].

## References

- Hadfield, J., Zhang, B., Kenneth, Scholz, F., Fox, J., and Ford, D. (2025, June 13). How we built our multi-agent research system. Anthropic. https://www.anthropic.com/research/multi-agent-research-system. Read as fetched 23 December 2026; compared with the earliest Internet Archive capture found, 7 August 2025, https://web.archive.org/web/20250807031043/https://www.anthropic.com/engineering/multi-agent-research-system, which has the same text and numbers.
- Wei, J., et al. (2025). BrowseComp: A simple yet challenging benchmark for browsing agents. OpenAI. https://openai.com/index/browsecomp/
