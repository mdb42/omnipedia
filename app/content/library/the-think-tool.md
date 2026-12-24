---
title: The Think Tool for Complex Tool Use
summary: Anthropic's March 2025 engineering post describes a "think" tool, a no-op tool whose only input is a thought, and reports that with it Claude 3.7 Sonnet scored higher on τ-bench's airline and retail domains and, by a Welch test on 30 against 144 samples, about 1.6% higher on SWE-bench; the airline numbers in the text differ from the post's own table, and a December 2025 note on the page now recommends extended thinking instead in most cases.
tags: tool use, agents, reasoning, extended thinking, τ-bench, SWE-bench, prompting
parent: anthropic-research
date: 2025-03-20
authors: Anthropic
source: https://www.anthropic.com/research/claude-think-tool
---

Anthropic's engineering post of 20 March 2025 (no author named) describes a **"think" tool**: a tool definition that changes nothing in the environment and only appends the model's input "thought" to the log, giving Claude a designated place to reason between tool calls. With Claude 3.7 Sonnet on τ-bench, a benchmark of simulated customer-service conversations under written policies, the post reports pass^1 rising in the airline domain from 0.332 (no think tool, no extended thinking) to 0.584 with the tool and a prompt of worked examples (the post's table; its text gives 0.370 and 0.570), and in the retail domain from 0.783 to 0.812 with the tool alone. On SWE-bench it reports that the tool raised performance "by 1.6% on average" (30 samples with the tool, 144 without). It also gives guidance on when the tool helps. A note added to the page on 15 December 2025 says extended thinking has since improved and is now recommended "instead of a dedicated think tool in most cases".

## What the post proposes

The post separates the think tool from **extended thinking**, the mode in which Claude reasons before it starts responding (see [[claudes-extended-thinking|Claude's Extended Thinking]]). The think tool is for reasoning in the middle of a response, after new information arrives from tool results: checking whether all needed information is in hand, which rules apply, and whether a planned action complies with them (section "What is the 'think' tool?"). The definition printed in the post comes from τ-bench's own environment, where such a tool is part of the standard setup; its description reads, in part, "It will not obtain new information or change the database, but just append the thought to the log."

The post recommends the tool for analysis of tool output, "policy-heavy environments" and sequential decisions where mistakes are costly, and says it gave no improvement for single or parallel tool calls or for simple instruction following (sections "When to use" and "When not to use"). It advises putting long instructions about the tool in the system prompt rather than the tool description, which "was more effective" in its tests; no numbers are given for that comparison.

## The evidence

**τ-bench.** The metric is pass^k: the probability that all k independent trials of a task succeed, averaged over tasks, which rewards consistency rather than a single success. The model is Claude 3.7 Sonnet throughout. The post's tables (scores as proportions):

- **Airline**, pass^1: baseline 0.332; extended thinking 0.412; think tool alone 0.404; think tool with an optimized prompt 0.584. At pass^5 the same four are 0.100, 0.160, 0.100 and 0.340.
- **Retail**, pass^1: baseline 0.783; extended thinking 0.770; think tool alone 0.812. At pass^5: 0.583, 0.548 and 0.626.

The optimized airline prompt, printed in the post, tells the model to list the applicable rules, check that required information is collected, verify policy compliance and iterate over tool results, and gives two worked examples (a cancellation and a booking with baggage fees). The post attributes the size of the airline gain to the domain's "high complexity" policy, where the model benefited "from being given examples of how to 'think'"; that is the authors' interpretation. The post does not report the number of tasks or trials behind each cell, or intervals.

**A discrepancy in the airline numbers.** The text says the think tool with the optimized prompt "achieved 0.570 on the pass^1 metric, compared to just 0.370 for the baseline—a 54% relative improvement". The table directly below gives 0.584 and 0.332, a relative improvement of about 76% (this note's arithmetic: 0.584 / 0.332 = 1.76). The 54% follows from the text's numbers (0.570 / 0.370 = 1.54). The Internet Archive capture of 26 March 2025 has the same text and table, so the mismatch was there within six days of publication. The retail numbers agree between text and table.

**SWE-bench.** A think tool adapted for code (its description suggests brainstorming several fixes for a bug, or ways to fix failing tests) was part of the setup behind Claude 3.7 Sonnet's reported score of 0.623. The post reports the isolated effect from "n=30 samples with 'think' tool, n=144 samples without": an improvement of "1.6% on average", Welch's t(38.89) = 6.71, p < .001, d = 1.47. It does not say whether 1.6% is in percentage points or relative, or what a sample is (a full run over the benchmark is likely, given the effect size, but the post does not say).

**Other models.** A footnote states that Claude 3.5 Sonnet (New) "is also able to achieve performance gains with the same configuration"; no numbers are given.

## Limitations and open questions

The comparisons are on two τ-bench domains and one coding benchmark, by the developer of the model, with no intervals on τ-bench and no task counts. The largest gain combines the tool with a domain-specific prompt of worked examples, so the airline result does not separate the effect of the tool from that of the prompt; the tool alone (0.404) and extended thinking (0.412) were close. The post's claim that the improvements "were maintained for pass^k up to k=5" holds for the prompted tool and for retail, but in the airline table the unprompted tool ends at pass^5 level with the baseline (0.100 and 0.100). The text's airline figures do not match its table (above). The page's December 2025 note changes the recommendation for later models without giving new measurements, so the 2025 numbers describe Claude 3.7 Sonnet only.

## Research questions

1. **Tool or prompt?** Running the optimized airline prompt without the think tool, with the reasoning written in ordinary output instead, would separate the effect of the designated space from the effect of the worked examples.
2. **Does the effect hold for later models?** Repeating the τ-bench comparison on models with improved extended thinking, as the page's update implies, would show whether the tool still adds anything.
3. **What is in the thoughts?** Coding the content of think-tool calls (rule lists, missing-information checks, plans) against task success would show which kinds of reasoning carry the gain.

## How it connects

- **Extended thinking.** The comparison condition is the mode described in [[claudes-extended-thinking|Claude's Extended Thinking]]; the page's December 2025 note now recommends that mode in most cases.
- **SWE-bench.** The coding setup continues the agent described in [[raising-the-bar-on-swe-bench-verified-with-claude-3-5-sonnet|Raising the bar on SWE-bench Verified with Claude 3.5 Sonnet]].
- **Later engineering posts.** [[multi-agent-research-system|How we built our multi-agent research system]] (June 2025) uses interleaved thinking after tool results for the same purpose, and [[writing-tools-for-agents|Writing effective tools for agents]] (September 2025) recommends reasoning and feedback blocks before tool calls in evaluation agents. These connections are the note's.

## References

- Anthropic (2025, March 20). The "think" tool: Enabling Claude to stop and think in complex tool use situations. https://www.anthropic.com/research/claude-think-tool. Read as fetched 23 December 2026, including the "Extended thinking update" dated 15 December 2025; compared with the Internet Archive capture of 26 March 2025, https://web.archive.org/web/20250326061548/https://www.anthropic.com/engineering/claude-think-tool.
- Yao, S., Shinn, N., Razavi, P., and Narasimhan, K. (2024). τ-bench: A benchmark for tool-agent-user interaction in real-world domains. arXiv:2406.12045. https://arxiv.org/abs/2406.12045
