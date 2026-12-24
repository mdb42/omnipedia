---
title: Code Execution with MCP: Building More Efficient Agents
summary: Adam Jones and Conor Kelly's November 2025 Anthropic engineering post proposes presenting MCP servers to an agent as code APIs on a filesystem, so the agent reads only the tool definitions it needs and filters large tool results in a sandbox before they reach the model, and claims further benefits for privacy (tokenizing personal data) and state (saving code as skills); its one figure, a drop from 150,000 to 2,000 tokens, is an illustrative example with no setup given.
tags: Model Context Protocol, code execution, tool use, agents, context engineering, privacy, Agent Skills
parent: anthropic-research
date: 2025-11-04
authors: Adam Jones, Conor Kelly (Anthropic)
source: https://www.anthropic.com/research/code-execution-with-mcp
---

This engineering post of 4 November 2025, by Adam Jones and Conor Kelly, names two costs of connecting agents to many Model Context Protocol (MCP) servers in the usual way: every tool definition is loaded into the context up front, and every intermediate result passes through the model, sometimes twice (once when read and again when written into the next call). Its proposal is to present MCP servers to the agent as code: a file tree with one file per tool, which the agent explores and imports, writing a program that calls the tools and processes their results in an execution environment, so that only what the program prints enters the context. The post says that letting the agent load only the definitions it needs "reduces the token usage from 150,000 tokens to 2,000 tokens—a time and cost saving of 98.7%" (the sentence follows its Google Drive to Salesforce example); no setup is given for that figure. It also claims benefits for privacy (personal data can be tokenized by the client and never seen by the model) and state (agents can save working code as reusable functions, or skills), and states the cost: running model-written code needs a sandbox, resource limits and monitoring. It notes that Cloudflare published similar findings as "Code Mode".

## The two costs

**Tool definitions.** Most MCP clients load all definitions into the context, and agents "connected to thousands of tools ... need to process hundreds of thousands of tokens before reading a request" (section "Tool definitions overload the context window"). This is an estimate, not a reported measurement.

**Intermediate results.** In the post's example, an agent asked to attach a meeting transcript from Google Drive to a Salesforce record reads the full transcript into context and then writes it out again as the argument of the next call; for "a 2-hour sales meeting, that could mean processing an additional 50,000 tokens". The post adds that models "may be more likely to make mistakes when copying data between tool calls"; this is stated as a possibility, without a measurement.

## The proposal

The agent sees a directory such as `servers/google-drive/getDocument.ts`, each file a typed wrapper around one MCP tool call, and writes code like a short script that reads the document and passes its content to the Salesforce update (section "Code execution with MCP improves context efficiency"). It finds tools by listing directories and reading only the files it needs. The post also suggests a `search_tools` tool with a detail-level parameter (name only; name and description; full schema) as an alternative to browsing.

The benefits it lists (section "Benefits of code execution with MCP"):

- **Progressive disclosure** of definitions, loaded on demand.
- **Filtering results in code**: from a 10,000-row spreadsheet, the agent prints five matching rows instead of reading all of them.
- **Control flow in code**: loops, conditionals and polling run in the environment rather than as successive model turns, which also saves "time to first token" latency.
- **Privacy**: intermediate results stay in the environment by default, and "the agent harness can tokenize sensitive data automatically", so that names, emails and phone numbers flow from one system to another with the model seeing placeholders such as `[EMAIL_1]`. The post describes this in a hypothetical scenario ("imagine you need to import customer contact details") as something a harness or MCP client can do; it does not say that any Anthropic client ships it.
- **State and skills**: the agent can write results to files to resume later, and save working functions in a `skills/` folder with a `SKILL.md` file.

## The 98.7% figure

The figure compares 150,000 tokens with 2,000 (this note's arithmetic: 1 − 2,000 / 150,000 = 0.987). The post does not say what the 150,000 tokens consist of (how many tools or servers, whether results are included), what model or client was used, or whether the 2,000 includes the code the agent wrote and the files it read. It also calls the token reduction "a time and cost saving" of the same size, which assumes time and cost scale with input tokens; neither was reported as measured. The figure is best read as an illustration of the mechanism.

## Limitations and open questions

The post reports no task-success comparison between direct tool calls and code execution, so it gives no evidence that agents complete tasks as reliably when they must write code against tool files. The privacy design moves trust to the client and the execution environment, which must intercept and untokenize data correctly; the post does not discuss failure cases, such as code that logs raw values. The post states its own caveat: code execution "introduces its own complexity" and "operational overhead and security considerations that direct tool calls avoid".

## Research questions

1. **Does task success hold when tools become code?** Running the same tasks with direct tool calls and with code execution, measuring success, tokens and latency, would test whether the efficiency comes at a cost in reliability.
2. **How do agents find the right tool in a file tree?** Measuring discovery accuracy by browsing, by a search tool, and by full definitions in context, as the number of tools grows, would compare the post's options.
3. **Does client-side tokenization leak?** Testing whether personal data reaches the model through model-written code (logging, error messages, string formatting) would show how far the privacy claim holds.

## How it connects

- **The productized version.** [[advanced-tool-use|Introducing advanced tool use]] (November 2025) releases a tool search tool and programmatic tool calling on Anthropic's API, implementing both halves of this proposal, and reports measurements.
- **Skills and sandboxing.** The post links the Skills product documentation for saved functions (the format is introduced in [[equipping-agents-with-agent-skills|Equipping agents for the real world with Agent Skills]]) and [[claude-code-sandboxing|Making Claude Code safer with sandboxing]] for executing agent code safely.
- **Tool design.** [[writing-tools-for-agents|Writing effective tools for agents]] (September 2025) addresses the same token costs by consolidating tools and limiting response sizes. [[effective-context-engineering-for-ai-agents|Effective context engineering for AI agents]] describes the just-in-time loading this post applies to tool definitions. These connections are the note's.

## References

- Jones, A., and Kelly, C. (2025, November 4). Code execution with MCP: Building more efficient agents. Anthropic. https://www.anthropic.com/research/code-execution-with-mcp. Read as fetched 23 December 2026; compared with the Internet Archive capture of 4 November 2025, https://web.archive.org/web/20251104231604/https://www.anthropic.com/engineering/code-execution-with-mcp, which has the same text.
- Varda, K., and Pai, S. (2025, September 26). Code Mode: The better way to use MCP. Cloudflare Blog. https://blog.cloudflare.com/code-mode/. Cited by the post; checked for authors and date only.
