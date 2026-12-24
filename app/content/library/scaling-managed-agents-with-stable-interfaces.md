---
title: Scaling Managed Agents: Decoupling the brain from the hands
summary: An Anthropic engineering post (April 2026) by Martin, Cemaj and Cohen describes the design of Claude Managed Agents, a hosted agent service that separates the session log, the harness and the sandbox behind small interfaces so each can fail or be replaced on its own, keeps credentials out of the sandbox, treats the session as a context store outside the model's window, and reports median time to first token down about 60% and 95th percentile down over 90% after decoupling.
tags: agents, harnesses, infrastructure, sandboxing, context management, Claude Platform, engineering
parent: anthropic-research
date: 2026-04-08
authors: Lance Martin, Gabe Cemaj, Michael Cohen (Anthropic)
source: https://www.anthropic.com/research/managed-agents
---

Martin, Cemaj and Cohen (Anthropic engineering post, 8 April 2026) explain the design of Claude Managed Agents, a hosted service on the Claude Platform that runs long-horizon agents for customers. Their premise is that harnesses "encode assumptions about what Claude can't do on its own" that go stale as models improve; their example is context resets added for Claude Sonnet 4.5's "context anxiety" that became "dead weight" on Claude Opus 4.5. The service therefore fixes interfaces rather than a harness, on the model of operating-system abstractions such as the process and the file. It separates three components: the **session**, an append-only event log; the **harness**, the loop that calls Claude and routes its tool calls; and the **sandbox**, where code runs. A first design put all three in one container, which made containers irreplaceable "pets", hard to debug without touching user data, and tied to Anthropic's network. After decoupling, the post reports that median time to first token fell "roughly 60%" and the 95th percentile "over 90%". It gives no other measurements.

## The design

- **From one container to three parts** ("Don't adopt a pet"). With everything in one container, a failed container lost the session, an unresponsive one had to be nursed, and the only debugging window was an event stream that could not distinguish harness bugs, dropped packets and dead containers; opening a shell meant touching user data. Customers wanting Claude to work in their own virtual private cloud had to peer networks with Anthropic or run the harness themselves.
- **The harness calls the sandbox as a tool** ("Decouple the brain from the hands"). The container is reached through `execute(name, input) → string`, and a failed container surfaces to Claude as a tool error; a new one is made with `provision({resources})`. Because the log lives outside the harness, a crashed harness is replaced with `wake(sessionId)`, reads the log with `getSession(id)` and resumes; it records events with `emitEvent(id, event)`.
- **Credentials out of reach** ("The security boundary"). In the coupled design, a prompt injection "only had to convince Claude to read its own environment" to obtain tokens. The post rejects relying on narrowly scoped tokens alone, since that "encodes an assumption about what Claude can't do with a limited token". Instead, Git tokens are used at sandbox setup to wire the remote, so push and pull work without the agent handling the token, and tokens for MCP tools sit in a vault reached through a proxy keyed to the session; "The harness is never made aware of any credentials."
- **The session as a context store** ("The session is not Claude's context window"). Compaction, memory files and trimming each discard or transform context irreversibly, and "It is difficult to know which tokens the future turns will need." The session log keeps everything; `getEvents()` lets the harness read positional slices (resume, rewind, reread), and the harness decides what to place in Claude's window. The post likens this to work that stores context as an object in a code environment, which it links.
- **Many brains, many hands** ("Many brains, many hands"). Since containers are provisioned only when Claude calls for one, sessions that never need a sandbox skip its setup, which the post credits for the latency gains. One harness can reach many sandboxes, and "brains can pass hands to one another". The post says this was not the starting design because earlier models could not reason about many execution environments.

The authors call the service "a meta-harness", "unopinionated about the specific harness", and name Claude Code and task-specific harnesses as things it can host ("Conclusion").

## Evidence and limits

The post is a design description by the team that built and sells the service. Its one measurement, the change in time to first token, gives no baseline values, period, workload or sample size. The security design is described, not tested: the post reports no red-teaming or incidents. Claims that the interfaces will "outlast any particular implementation" are the authors' aim. The context-anxiety example is drawn from the earlier harness post, which reports it from the author's testing without numbers.

## Limitations and open questions

- Moving context management into the harness leaves open which policies work; the post guarantees only that the log is durable and readable.
- Many execution environments per agent are, by the post's account, harder for the model; it reports no measurement of how well current models handle them.
- The proxy design keeps tokens from the sandbox but not from misuse through the tools they authorize, a point the post does not discuss.

## Research questions

1. **Does a durable log beat compaction?** Comparing long tasks where the harness can reread raw events against compaction-only harnesses, on completion and token cost, would test the design's premise.
2. **How well do models use many sandboxes?** Tasks that require routing work among several environments, scored by success and misrouted actions across model generations, would measure the capability the post assumes.
3. **What do the latency figures rest on?** Reporting time to first token before and after, by session type and over a stated period, would let readers judge the 60% and 90% figures.

## How it connects

- **Harness posts it builds on.** [[building-effective-agents|Building effective agents]], [[effective-harnesses-for-long-running-agents|Effective harnesses for long-running agents]] and [[harness-design-for-long-running-apps|Harness design for long-running application development]], the last for the context-anxiety example.
- **Context management.** [[compacting-conversation-history|Compacting Conversation History]], [[long-context-and-context-management|Long Context and Context Management]] and [[memory-for-language-model-agents|Memory for Language Model Agents]], which cites the Managed Agents memory documentation.
- **Containment.** [[how-we-contain-claude-across-products|How we contain Claude across products]] (May 2026) describes Anthropic's sandboxing across products; [[trustworthy-agents-in-practice|Trustworthy agents in practice]] (April 2026) describes agents as model, harness, tools and environment.

## References

- Martin, L., Cemaj, G., and Cohen, M. (2026, April 8). Scaling Managed Agents: Decoupling the brain from the hands. Anthropic. https://www.anthropic.com/research/managed-agents (the address https://www.anthropic.com/engineering/managed-agents redirects here). Page as fetched 23 December 2026.
