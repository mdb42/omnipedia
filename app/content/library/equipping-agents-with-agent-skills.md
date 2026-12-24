---
title: Equipping Agents for the Real World with Agent Skills
summary: Anthropic's October 2025 engineering post introduces Agent Skills, folders holding a SKILL.md file with a name and description plus optional further files and scripts, which an agent loads in stages (metadata at startup, the body when relevant, bundled files only as needed) so that the amount of bundled context is "effectively unbounded"; it gives authoring advice and a security warning about untrusted skills, and reports no measurements.
tags: Agent Skills, agents, context engineering, progressive disclosure, tool use, code execution, security
parent: anthropic-research
date: 2025-10-16
authors: Barry Zhang, Keith Lazuka, Mahesh Murag (Anthropic)
source: https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills
---

This engineering post of 16 October 2025, by Barry Zhang, Keith Lazuka and Mahesh Murag, introduces **Agent Skills**: "organized folders of instructions, scripts, and resources that agents can discover and load dynamically to perform better at specific tasks". A skill is a directory containing a `SKILL.md` file whose YAML frontmatter must give a `name` and a `description`. The design rests on **progressive disclosure** in three levels: the agent preloads every installed skill's name and description into its system prompt; it reads the body of `SKILL.md` when it judges the skill relevant; and it opens further bundled files, or runs bundled scripts, only as needed. Because an agent with a filesystem need not read a whole skill, the post says the context a skill can bundle "is effectively unbounded". The example is the PDF skill behind Claude's document-editing features, which bundles form-filling instructions in a separate file and a script that extracts form fields. The post gives authoring advice and warns that a malicious skill can direct Claude to exfiltrate data. It reports no measurements. A note added on 18 December 2025 says Agent Skills has been published as an open standard.

## How a skill works

The post walks through the context window when a skill is triggered (section "Skills and the context window"): the window starts with the core system prompt, the metadata of each installed skill and the user's message; Claude invokes a Bash tool to read `pdf/SKILL.md`; it chooses to read the bundled `forms.md`; then it proceeds with the task. The decision to load a skill is the model's, made from the name and description alone, which is why the post asks authors to "pay special attention to the name and description".

Skills may include code "for Claude to execute as tools at its discretion" (section "Skills and code execution"). The argument is efficiency and determinism: "sorting a list via token generation is far more expensive than simply running a sorting algorithm". The PDF skill's script reads a PDF's form fields without either the script or the PDF entering the context.

The post compares building a skill to writing "an onboarding guide for a new hire": the unit is procedural knowledge, captured once and shared, rather than a custom agent per use case.

## Authoring and evaluation advice

The post recommends (section "Developing and evaluating skills"): start from evaluation, by running agents on representative tasks and building skills for the gaps observed; split a growing `SKILL.md` into separate files, keeping mutually exclusive contexts apart; make clear whether a script is to be run or read; watch how Claude uses the skill in real tasks; and ask Claude to write its own successful approaches and common mistakes into the skill. No evaluation results are reported for any skill.

## The instructions the post recommends writing

A skill is written instructions for a model, loaded by the model's own choice. The post's guidance on that text is structural (a description that decides triggering, a body loaded on relevance, detail pushed into files read only when needed) rather than about wording. It anticipates agents that "create, edit, and evaluate Skills on their own, letting them codify their own patterns of behavior", stated as a hope ("we hope to enable").

## Security

The post warns that "malicious skills may introduce vulnerabilities in the environment where they're used or direct Claude to exfiltrate data and take unintended actions". Its advice is to install skills "only from trusted sources" and to audit less-trusted ones by reading their files, especially code dependencies, bundled images or scripts, and instructions to connect to external network sources (section "Security considerations"). The post describes no technical control on what a skill can do; the protection it offers is the user's review.

## Limitations and open questions

The post describes a format and reports no tests of whether skills raise task success, how reliably Claude decides to load the right skill from its description, or how often it loads an irrelevant one. The claim that bundled context is "effectively unbounded" concerns what can be stored, not what the agent will find and use. The post names the platforms that support skills at publication (Claude.ai, Claude Code, the Claude Agent SDK and the Claude Developer Platform) and promises features "in the coming weeks"; those are statements of the October 2025 state.

## Research questions

1. **How accurate is triggering from descriptions alone?** Measuring how often an agent loads the right skill, a wrong one or none, as the number of installed skills grows, would test whether metadata in the system prompt scales.
2. **Do skills beat the same content in the prompt?** Comparing task success and tokens when the same instructions are given as a skill, as a full system prompt, and through retrieval would show what progressive disclosure gains or loses.
3. **Can models detect malicious skills?** Testing whether agents follow harmful instructions hidden in bundled files, and whether automated review catches them, would quantify the risk the post names.

## How it connects

- **The open standard.** [[donating-agent-skills-to-the-agentic-ai-foundation|Donating Agent Skills to the Agentic AI Foundation]] (October 2026) records the later transfer of the standard to a Linux Foundation body.
- **Context engineering.** [[effective-context-engineering-for-ai-agents|Effective context engineering for AI agents]] (September 2025) introduced progressive disclosure as letting agents discover context through exploration; skills apply it to packaged instructions. This connection is the note's.
- **Code and tools.** [[code-execution-with-mcp|Code execution with MCP]] (November 2025) suggests saving an agent's working code with a `SKILL.md` file to make it a skill.
- **Packaging.** [[desktop-extensions|Desktop Extensions]] (June 2025) packages MCP servers rather than instructions.

## References

- Zhang, B., Lazuka, K., and Murag, M. (2025, October 16). Equipping agents for the real world with Agent Skills. Anthropic. https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills. Read as fetched 23 December 2026, including the update dated 18 December 2025; compared with the Internet Archive capture of 16 October 2025, https://web.archive.org/web/20251016163714/https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills, which has the same text apart from that update.
