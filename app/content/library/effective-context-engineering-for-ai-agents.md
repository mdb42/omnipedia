---
title: Effective Context Engineering for AI Agents
summary: Anthropic's September 2025 engineering post by its Applied AI team defines context engineering as curating the tokens a model sees at each step, argues from "context rot" and the transformer's pairwise attention that context is a finite "attention budget", and recommends minimal system prompts at the right "altitude", small tool sets, canonical examples, just-in-time retrieval by agents, and three techniques for long tasks (compaction, structured note-taking and sub-agents); it reports no measurements of its own.
tags: context engineering, agents, prompting, compaction, agent memory, retrieval, multi-agent systems, tool use
parent: anthropic-research
date: 2025-09-29
authors: Prithvi Rajasekaran, Ethan Dixon, Carly Ryan, Jeremy Hadfield (Anthropic)
source: https://www.anthropic.com/research/effective-context-engineering-for-ai-agents
---

This engineering post of 29 September 2025, by four members of Anthropic's Applied AI team, presents **context engineering** as the successor to prompt engineering: the set of strategies "for curating and maintaining the optimal set of tokens (information) during LLM inference", including system instructions, tools, external data and message history, not only the prompt. Its premise is that a model's ability to use its context declines as the context grows ("context rot", a term it takes from outside needle-in-a-haystack studies), so context is "a finite resource with diminishing marginal returns". Its guiding principle is to find "the smallest possible set of high-signal tokens that maximize the likelihood of some desired outcome". It applies this to system prompts, tools and examples; describes agents that retrieve "just in time" through identifiers such as file paths rather than retrieving everything up front; and gives three techniques for tasks longer than a context window: compaction, structured note-taking and sub-agent architectures. The post reports no measurements; its evidence is cited outside work and Anthropic's product experience.

## The argument for a finite context

The post cites needle-in-a-haystack benchmarking for the finding that recall from context falls as the number of tokens grows, and says the effect appears "across all models", more gently in some (section "Why context engineering is important"). Its explanation is architectural: attention relates every token to every other, giving n² pairwise relationships for n tokens; training data has more short sequences than long ones, so models have "less experience with" long-range dependencies; and position-interpolation methods extend context "with some degradation". The result, in the post's words, is "a performance gradient rather than a hard cliff". These are the authors' explanations, offered without experiments; the cited context-rot study is an outside report by Chroma.

## Recommendations for each part of the context

- **System prompts** at the "right altitude": between "hardcoded complex, brittle logic" and "vague, high-level guidance that ... falsely assumes shared context". Start with a minimal prompt on the best available model and add instructions and examples for the failures observed. "Minimal does not necessarily mean short." Sectioning with XML tags or Markdown headers is suggested, although "the exact formatting of prompts is likely becoming less important as models become more capable" (section "The anatomy of effective context").
- **Tools** that are self-contained and unambiguous, with a minimal set: "If a human engineer can't definitively say which tool should be used in a given situation, an AI agent can't be expected to do better."
- **Examples**: a few "diverse, canonical examples" rather than "a laundry list of edge cases".

## Retrieval at run time

The post adopts "a simple definition for agents: LLMs autonomously using tools in a loop" (a definition it links to Simon Willison) and describes a shift from embedding-based retrieval before inference toward agents that keep "lightweight identifiers (file paths, stored queries, web links, etc.)" and load data with tools when needed (section "Context retrieval and agentic search"). Metadata such as folder names and timestamps then guides the agent, and exploration enables "progressive disclosure". The trade-off it names is speed: exploring at run time is slower than reading precomputed results, and an agent without guidance can waste context on dead ends. Claude Code is its example of a hybrid: CLAUDE.md files are loaded up front, while glob and grep retrieve files on demand.

## Techniques for long tasks

- **Compaction**: summarize a conversation near the context limit and start a new window with the summary. In Claude Code the model summarizes the history, keeping "architectural decisions, unresolved bugs, and implementation details", and continues with the summary "plus the five most recently accessed files". The post advises tuning a compaction prompt first for recall, then for precision, and names clearing old tool results as "one of the safest lightest touch forms of compaction".
- **Structured note-taking**: the agent writes notes outside the context and reads them back later. The example is Claude playing Pokémon, which the post says keeps tallies across thousands of steps and, "without any prompting about memory structure", maps explored regions. No measurement of the effect of the notes is given.
- **Sub-agents**: subagents explore with clean contexts, using "tens of thousands of tokens or more", and return summaries of "often 1,000-2,000 tokens". The post cites [[multi-agent-research-system|How we built our multi-agent research system]] for "a substantial improvement over single-agent systems on complex research tasks".

The post matches each to a kind of task: compaction for long back-and-forth, notes for iterative development with milestones, sub-agents for research where parallel exploration pays.

## Limitations and open questions

The post is guidance. Its claims about degradation rest on outside benchmarks it does not describe, its mechanism for the degradation is offered without evidence, and none of its recommendations is compared with an alternative. The sub-agent claim inherits the unpublished evaluation of the multi-agent post. The post also announces product features (tool result clearing and a memory tool on the Claude Developer Platform, released with Claude Sonnet 4.5) that it recommends; the author's stake is that of a developer describing its own platform.

## Research questions

1. **When does compaction lose what matters later?** The post warns that aggressive compaction loses context "whose importance only becomes apparent later". Measuring task success after compaction as a function of how far back the needed fact lies would quantify the risk.
2. **Does prompt "altitude" predict robustness?** Writing the same instructions as rules, heuristics and vague guidance, and measuring performance on held-out cases, would test the post's central prompting advice.
3. **Retrieval at run time or up front?** Comparing agentic retrieval with precomputed retrieval on the same corpus, measuring accuracy, latency and tokens, would locate the trade-off the post names.

## How it connects

- **Information Retrieval collection.** [[long-context-and-context-management|Long Context and Context Management]], [[measuring-long-context-use|Measuring What a Model Reads in a Long Context]] and [[compacting-conversation-history|Compacting Conversation History]] treat the same problems with published measurements. [[long-context-versus-retrieval|Long context versus retrieval]] compares placing material in the prompt with retrieving it.
- **Earlier posts.** The post builds on [[building-effective-agents|Building effective agents]] and [[writing-tools-for-agents|Writing effective tools for agents]], Its contrast with embedding-based retrieval before inference describes pipelines such as that of [[contextual-retrieval|Introducing Contextual Retrieval]], which it does not cite; that connection is the note's.
- **Later posts.** [[equipping-agents-with-agent-skills|Equipping agents for the real world with Agent Skills]] (October 2025) applies progressive disclosure to packaged instructions; [[the-components-of-agent-memory|The components of agent memory]] (November 2026) reports small tests of agent memory. These connections are the note's.
- **Memory.** [[memory-for-language-model-agents|Memory for Language Model Agents]] surveys note-taking and memory systems.

## References

- Rajasekaran, P., Dixon, E., Ryan, C., and Hadfield, J. (2025, September 29). Effective context engineering for AI agents. Anthropic. https://www.anthropic.com/research/effective-context-engineering-for-ai-agents. Read as fetched 23 December 2026; compared with the Internet Archive capture of 29 September 2025, https://web.archive.org/web/20250929172515/https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents, which has the same text apart from one example path.
- Hong, K., Troynikov, A., and Huber, J. (2025, July 14). Context rot: How increasing input tokens impacts LLM performance. Chroma technical report. https://research.trychroma.com/context-rot. Cited by the post; checked for authors and date only.
