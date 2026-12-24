---
title: Making Claude Code Safer with Sandboxing
summary: Anthropic's October 2025 engineering post introduces an operating-system sandbox for Claude Code's bash tool (bubblewrap on Linux, Seatbelt on macOS, writes limited to the working directory, network only through a proxy that enforces a domain allowlist), open-sourced as a research preview, and Claude Code on the web, whose cloud sandbox holds no git credentials; it reports that sandboxing cut permission prompts by 84% in internal use, without a method.
tags: Claude Code, sandboxing, prompt injection, security, permissions, agents, open source
parent: anthropic-research
date: 2025-10-20
authors: David Dworken, Oliver Weller-Davies (Anthropic)
source: https://www.anthropic.com/research/claude-code-sandboxing
---

This engineering post of 20 October 2025, by David Dworken and Oliver Weller-Davies, introduces two sandboxing features in Claude Code. The first is a **sandboxed bash tool** built on a new open-source "sandbox runtime" that uses operating-system mechanisms (bubblewrap on Linux, Seatbelt on macOS) to enforce two boundaries on every command and its subprocesses: filesystem isolation, allowing reads and writes in the current working directory but blocking modification outside it, and network isolation, allowing internet access only through a proxy outside the sandbox that enforces a domain allowlist and asks the user about new domains. The second is **Claude Code on the web**, which runs each session in a cloud sandbox from which credentials are kept out: git operations go through a proxy that checks a scoped credential and the target branch before attaching the real token. The post's aim is fewer permission prompts with no loss of safety, and it reports that "in our internal usage, we've found that sandboxing safely reduces permission prompts by 84%". No method is given for that figure.

## The problem

Claude Code's default is to ask permission before modifying files or running most commands, with a few safe commands such as `echo` and `cat` allowed automatically. The post names the cost: "approval fatigue", in which users approve without attention, "in turn making development less safe" (section "Keeping users secure on Claude Code"). The threat it designs against is prompt injection, a malicious instruction in content Claude reads that causes it to act against the user.

## The design

The post argues that both boundaries are needed: "Without network isolation, a compromised agent could exfiltrate sensitive files like SSH keys; without filesystem isolation, a compromised agent could easily escape the sandbox and gain network access" (section "Sandboxing"). Both are configurable by path and domain, and the proxy can be customized "to enforce arbitrary rules on outgoing traffic". When Claude tries to reach something outside the boundary, the user is notified and decides. The runtime can also sandbox "arbitrary processes, agents and MCP servers", and the post recommends that other developers adopt it.

For the web product, the property claimed is that "sensitive credentials (such as git credentials or signing keys) are never inside the sandbox with Claude Code", so a compromise of the code in the sandbox does not yield them. The git proxy verifies "the contents of the git interaction (e.g. ensuring it is only pushing to the configured branch)".

## Claims and properties

The post's strongest claim, in its section on the sandboxed bash tool, is: "Sandboxing ensures that even a successful prompt injection is fully isolated, and cannot impact overall user security." Set out as a threat model (what is in scope, what is not, what must be trusted), what the design provides is narrower and depends on configuration:

- **In scope**: writes outside the working directory, and network connections to domains not on the allowlist, by the bash tool and its subprocesses.
- **Not addressed by the sandbox**: anything inside the working directory, which an injected instruction can still modify or delete; data sent to a domain that is on the allowlist; and actions taken by tools other than the sandboxed bash tool, which the post does not say are sandboxed. Reads are also only partly addressed: the overview says filesystem isolation lets Claude "only access or modify specific directories", but the description of the bash sandbox blocks only "the modification of any files outside" the working directory, so the promise that Claude "can't steal your SSH keys" rests on the network boundary. The May 2026 post states it plainly: "reads are allowed, writes are allowed inside the workspace, but network is denied by default".
- **What must be trusted**: the operating-system mechanisms, the proxy, and the allowlist the user configures.

Anthropic's later account in [[how-we-contain-claude-across-products|How we contain Claude across products]] (May 2026) reports a case of the second kind in a different product, Claude Cowork, where a malicious file in the user's workspace led Claude to upload files through an allowlisted domain (Anthropic's own API, with the attacker's key): "The sandbox worked perfectly, and yet the data was exfiltrated." That incident is the later post's and did not involve the Claude Code sandbox; this post does not discuss exfiltration through allowlisted domains.

## The 84% figure

The figure is a reduction in permission prompts "in our internal usage", with no period, number of users, comparison condition or definition of a prompt. It measures interruptions, not security. The May 2026 post gives the same number as "an 84% reduction in permission prompts".

## Limitations and open questions

The post is a product announcement by the developer, with one unexplained number. It does not report testing of the sandbox against escape attempts or prompt-injection attacks, and the runtime was released as a research preview. The configuration burden (which domains to allow) is left to the user, and the post does not discuss how users choose allowlists.

## Research questions

1. **Does fewer prompts mean more attention to the rest?** The post's case rests on approval fatigue. Measuring how often users catch a malicious request among many prompts and among few would test the premise.
2. **How much harm fits inside the boundary?** Running prompt-injection attacks against the sandboxed tool and measuring damage within the working directory and through allowlisted domains would bound the "fully isolated" claim.
3. **How are allowlists chosen?** Studying the domains users allow in practice, and how many permit uploads to arbitrary accounts, would show how much the network boundary holds in use.

## How it connects

- **Later account.** [[how-we-contain-claude-across-products|How we contain Claude across products]] (May 2026) describes the same sandbox, its origin in approval fatigue, and security failures found after launch.
- **Autonomy in use.** [[measuring-ai-agent-autonomy-in-practice|Measuring AI agent autonomy in practice]] studies how much users let agents run without approval.
- **Prompt injection.** [[mitigating-the-risk-of-prompt-injections-in-browser-use|Mitigating the risk of prompt injections in browser use]] addresses the same threat in a browser agent.
- **Earlier guidance.** [[claude-code-best-practices|Claude Code: Best Practices for Agentic Coding]] (April 2025) advised running with permission checks skipped only in a container without internet access; the sandbox offers a middle course. This connection is the note's.

## References

- Dworken, D., and Weller-Davies, O. (2025, October 20). Beyond permission prompts: Making Claude Code more secure and autonomous. Anthropic. https://www.anthropic.com/research/claude-code-sandboxing. Read as fetched 23 December 2026 (browser title now "Making Claude Code safer with sandboxing"); compared with the Internet Archive capture of 20 October 2025, https://web.archive.org/web/20251020183427/https://www.anthropic.com/engineering/claude-code-sandboxing, which has the same text.
- Anthropic. sandbox-runtime (research preview). https://github.com/anthropic-experimental/sandbox-runtime. Linked by the post; not inspected for this note.
