---
title: Donating Agent Skills to the Agentic AI Foundation
summary: A short Anthropic announcement of 22 October 2026 that it is donating Agent Skills, the open standard in which a skill is a folder with a SKILL.md file that teaches an agent a task, to the Agentic AI Foundation under the Linux Foundation, including the name, logo, GitHub organization and agentskills.io domain, with maintainers from several companies serving as individuals and a proposed roadmap of versioned releases, a formal proposal process and security guidance; the adoption figures it gives are Anthropic's own and unsourced.
tags: Anthropic, Agent Skills, agents, open standards, Linux Foundation, policy
parent: anthropic-research
date: 2026-10-22
authors: Anthropic
source: https://www.anthropic.com/news/donating-agent-skills-to-the-agentic-ai-foundation
---

This Anthropic announcement of 22 October 2026 reports that the company is donating Agent Skills, "the open standard that gives AI agents specialized knowledge and workflows", to the Agentic AI Foundation (AAIF), the Linux Foundation body Anthropic co-founded with Block and OpenAI in December 2025 and to which it had already donated the Model Context Protocol (MCP). A skill, in the post's definition, is "a folder containing a SKILL.md file that teaches an agent a specific task or domain, along with any scripts or reference material it needs". The donation covers the name and logo, the GitHub organization and the agentskills.io domain. Engineers from Anthropic, Google, OpenAI and other companies are to maintain the standard "as individuals", with David Soria Parra and Mahesh Murag as lead maintainers. Anthropic proposes a first roadmap of versioned releases, a formal proposal process and security guidance for skill authors and users. The post reports adoption figures (more than 70 platforms, 1 million skills published, nearly 280 million installed) without saying how they were counted.

## What the post reports

- **Origin.** Anthropic "developed skills while working on Claude Code", which "handled general knowledge work well, but often lacked the procedural knowledge that real business tasks need". Skills launched in October 2025; within weeks, the post says, developers had published thousands on GitHub and written loaders for Codex, Cursor and OpenCode. Anthropic then published Agent Skills as an open standard in December 2025, "under its own GitHub organization and domain".
- **Adoption, as Anthropic reports it.** "More than 70 agent platforms, including ChatGPT, Cursor, GitHub Copilot, and VS Code, have integrated Agent Skills", and "1 million skills have been published and nearly 280 million installed". The post does not say where skills are counted as published, what counts as an install, or whether repeated installs of one skill are counted once.
- **Terms of the donation.** Anthropic says it is "committed to keeping Agent Skills open, community-driven, and vendor-neutral", and that the AAIF will give the community "a say in where Agent Skills go next". Using or contributing to the standard does not require joining the AAIF.
- **Roadmap.** Anthropic has "proposed starting with" versioned releases, a formal proposal process, and "security guidance for people who write and install skills". These are proposals; the post does not say the foundation has adopted them.

## Limitations and open questions

The donor is the post's author and the standard's originator, and it does not say which companies employ the two lead maintainers it names. Vendor neutrality is a stated commitment; how decisions are made after the donation depends on the project's governance documents, which the post does not link (it links the specification, its GitHub repository and a Discord server). Security guidance is listed as future work, so the post makes no claim about current protections against skills that carry harmful scripts or instructions, a risk that follows from a format in which a downloaded folder can include executable code (this observation is the note's).

## Research questions

1. **How are the adoption figures measured?** A count by registry or repository, with a definition of an install, would make the 280 million figure checkable.
2. **What security guidance does the project adopt?** A comparison of the eventual guidance with the threat of untrusted scripts inside skills would show what it covers.
3. **Does governance change who decides?** The record of accepted proposals over the first releases would show whether contributors outside Anthropic shape the specification.

## How it connects

- **The standard itself.** [[equipping-agents-with-agent-skills|Equipping Agents for the Real World with Agent Skills]] (October 2025) is Anthropic's engineering post introducing Agent Skills, the format donated here.
- **The earlier donation.** [[trustworthy-agents-in-practice|Trustworthy agents in practice]] (April 2026) describes Anthropic's donation of MCP to the AAIF and argues that open protocols let security be designed in.
- **Another standard headed for open source.** [[advancing-the-model-hardware-standard-with-arm]] (December 2026) plans to open-source the Model Hardware Standard (this connection is the note's).
- **A tool handed to an outside steward.** [[donating-our-open-source-alignment-tool|Donating our open-source alignment tool]] (May 2026) records Anthropic giving Petri to Meridian Labs, with a stated aim of neutrality (this comparison is the note's).

## References

- Anthropic. (2026, October 22). Donating Agent Skills to the Agentic AI Foundation. https://www.anthropic.com/news/donating-agent-skills-to-the-agentic-ai-foundation
- Anthropic. (2025, December 9). Donating the Model Context Protocol and establishing the Agentic AI Foundation. https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation
- Agent Skills. (n.d.). Specification. https://agentskills.io (linked from the post; not read for this note).
