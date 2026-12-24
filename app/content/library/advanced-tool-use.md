---
title: Introducing Advanced Tool Use on the Claude Developer Platform
summary: Bin Wu's November 2025 Anthropic engineering post releases three beta API features (a tool search tool that loads deferred tool definitions on demand, programmatic tool calling from Python in a sandbox, and tool use examples in tool definitions) and reports internal results without setups, among them MCP-evaluation accuracy rising from 49% to 74% for Opus 4 and from 79.5% to 88.1% for Opus 4.5 with tool search, and a 37% cut in tokens with programmatic calling.
tags: tool use, agents, Model Context Protocol, code execution, context engineering, Claude Developer Platform, evaluation
parent: anthropic-research
date: 2025-11-24
authors: Bin Wu (Anthropic)
source: https://www.anthropic.com/research/advanced-tool-use
---

This engineering post of 24 November 2025, written by Bin Wu, announces three beta features of Anthropic's API for agents with many tools. The **Tool Search Tool** lets developers mark tools `defer_loading: true`; Claude sees only the search tool and a few always-loaded tools, searches by regex, BM25 or a custom method, and receives full definitions only for matches. **Programmatic Tool Calling** lets Claude write a Python program, run in Anthropic's code execution sandbox, that calls the developer's tools and processes their results, so that only the program's output enters Claude's context. **Tool Use Examples** adds an `input_examples` field to tool definitions, to show conventions a JSON schema cannot express. For each, the post reports internal results with no task counts, graders or variance: tool search raised accuracy "on MCP evaluations" from 49% to 74% for Claude Opus 4 and from 79.5% to 88.1% for Claude Opus 4.5; programmatic calling cut average tokens from 43,588 to 27,297 "on complex research tasks" and raised two accuracy scores by 3 to 5 points; examples raised accuracy "from 72% to 90% on complex parameter handling". The features implement ideas from Anthropic's [[code-execution-with-mcp|Code execution with MCP]] post of three weeks earlier.

## Tool Search Tool

**The problem.** The post's illustration is a five-server setup (GitHub, Slack, Sentry, Grafana, Splunk) with 58 tools taking about 55,000 tokens before a conversation starts, and it says Anthropic has "seen tool definitions consume 134K tokens before optimization". It names wrong tool selection and incorrect parameters as "the most common failures", especially between similarly named tools (section "Tool Search Tool: The challenge").

**The reported effect.** In the post's comparison, loading all definitions for "50+ MCP tools" takes about 72,000 tokens and about 77,000 in total before work begins; with the search tool, about 500 tokens for the tool plus about 3,000 for three to five discovered tools, about 8,700 in total. The post calls this "an 85% reduction in token usage" and says it preserves "95% of context window". The accuracy figures (Opus 4, 49% to 74%; Opus 4.5, 79.5% to 88.1%) are from "MCP evaluations when working with large tool libraries"; which evaluations, how many tasks and how many tools are not stated.

The post recommends the feature when definitions exceed about 10,000 tokens or there are more than ten tools, and keeping the three to five most used tools always loaded. Deferred tools do not break prompt caching, a note on the live page says, because they are not in the initial prompt; that note is absent from the Internet Archive capture of publication day.

## Programmatic Tool Calling

**The design.** Developers opt tools in with an `allowed_callers` field. Claude writes Python that calls them (in parallel where possible); when the code calls a tool, the API returns a tool request to the developer marked with the calling code block, the developer returns the result to the running program, and only the program's final output reaches Claude (section "How Programmatic Tool Calling works"). The worked example finds team members over their travel budget by fetching 20 people's expenses, about 2,000 line items, and summing them in code.

**The reported effect.** Average token usage fell from 43,588 to 27,297 "on complex research tasks" (37%; this note's arithmetic agrees: 16,291 / 43,588 = 0.374). "Internal knowledge retrieval" accuracy rose from 25.6% to 28.5%, and "GIA benchmarks" from 46.5% to 51.2%; "GIA" is probably the GAIA agent benchmark, which the post does not name in full. The latency claim ("you eliminate 19+ inference passes" for 20 tool calls) is an argument from the design, not a measurement.

## Tool Use Examples

The example is a ticket-creation tool whose schema leaves date formats, ID conventions and the relation between priority and escalation unstated; three sample calls (a critical bug with full contact and escalation details, a feature request without them, a title-only task) show the conventions. The post reports that examples "improved accuracy from 72% to 90% on complex parameter handling" in internal testing, with no further detail. It recommends one to five realistic examples per tool, only where the schema leaves usage ambiguous.

## Evidence and limits

All accuracy figures are internal, with no description of the evaluations, task counts, graders, runs or intervals, and the token-reduction figures come from the post's own illustrative configurations. The post does not name the model behind the programmatic-calling and tool-use-example results. Two of the illustration's numbers do not agree with others in the post, and one summary of the earlier post is loose:

- The "85% reduction" does not follow from the two totals the post gives: 8,700 against about 77,000 is a reduction of about 89% (this note's arithmetic: 1 − 8.7 / 77.2 = 0.887, using the 77.2K implied by the figure caption's 122,800 tokens preserved out of 200,000).
- The budget example says the traditional approach puts "2,000+ expense line items (50 KB+)" into context, and later that programmatic calling reduces consumption "from 200KB of raw expense data to just 1KB".
- The opening says the earlier code-execution post "discussed how tool results and definitions can sometimes consume 50,000+ tokens before an agent reads a request"; that post gave "hundreds of thousands of tokens" for definitions with thousands of tools and 50,000 tokens for one intermediate transcript, so the summary combines its two examples.

The post presents product features by their developer. Claude for Excel is given as an internal user of programmatic calling, without numbers.

## Research questions

1. **How does tool-search accuracy fall with library size?** Reporting tool-selection accuracy as the number of deferred tools grows, for regex, BM25 and embedding search, would show where on-demand discovery breaks down.
2. **Where does programmatic calling lose accuracy?** Tasks in which Claude should see intermediate results, which the post lists as less suited, could be measured directly to locate the trade-off.
3. **Do examples beat better descriptions?** Comparing tool use examples with expanded natural-language descriptions of the same conventions, at equal token cost, would show which form teaches usage better.

## How it connects

- **The proposal it implements.** [[code-execution-with-mcp|Code execution with MCP]] (November 2025) proposed loading tool definitions on demand and orchestrating tools in code, with an illustrative figure only.
- **Tool design.** [[writing-tools-for-agents|Writing effective tools for agents]] (September 2025) and [[building-effective-agents|Building effective agents]] (December 2024) treat tool definitions as text to be engineered; tool use examples extend that to sample calls.
- **Retrieval.** The tool search tool is a retrieval problem over tool definitions, with BM25 as one built-in option; see [[okapi-bm25|Okapi BM25]]. This connection is the note's.

## References

- Wu, B. (2025, November 24). Introducing advanced tool use on the Claude Developer Platform. Anthropic. https://www.anthropic.com/research/advanced-tool-use. Read as fetched 23 December 2026; compared with the Internet Archive capture of 24 November 2025, https://web.archive.org/web/20251124190613/https://www.anthropic.com/engineering/advanced-tool-use, which lacks the prompt-caching note.
- Mialon, G., Fourrier, C., Swift, C., Wolf, T., LeCun, Y., and Scialom, T. (2023). GAIA: A benchmark for general AI assistants. arXiv:2311.12983. https://arxiv.org/abs/2311.12983. Identified by this note as the probable referent of "GIA"; not cited by the post.
