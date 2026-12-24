---
title: Claude Code: Best Practices for Agentic Coding
summary: Boris Cherny's April 2025 Anthropic engineering post collects practices for Claude Code as it stood then (CLAUDE.md files, permission allowlists, custom slash commands, explore-plan-code-commit and test-first workflows, headless mode, and several Claude instances working in parallel), reports no measurements, and has been marked unmaintained since January 2026 in favor of the product documentation.
tags: Claude Code, agentic coding, CLAUDE.md, permissions, workflows, multi-agent, prompting
parent: anthropic-research
date: 2025-04-18
authors: Boris Cherny (Anthropic)
source: https://www.anthropic.com/research/claude-code-best-practices
---

Boris Cherny's engineering post of 18 April 2025 gathers practices for Claude Code, Anthropic's command-line tool for agentic coding, which it describes as "intentionally low-level and unopinionated". The advice falls into six groups: tune the context Claude Code loads (CLAUDE.md files and a permission allowlist); give it more tools (shell utilities, MCP servers, custom slash commands); follow workflows that have worked (explore, plan, code, commit; write tests first; iterate against screenshots); write specific instructions and correct course early; automate with a non-interactive "headless" mode; and run several Claude instances in parallel, including one that reviews another's work. The post presents these as "starting points", not rules, and reports no measurements: its evidence is the experience of Anthropic engineers and outside users. Since 26 January 2026 a banner says the post "is no longer maintained" and points to the product documentation, so the commands it names describe Claude Code in 2025.

## What the post recommends

**Context the tool loads.** A CLAUDE.md file is pulled into the prompt at the start of every session; the post lists what to put there (common commands, code style, testing instructions, repository conventions, environment quirks) and where it may live (repository root, parent and child directories, the home folder). Because these files "become part of Claude's prompts", it says they should be refined like any frequently used prompt, and reports that Anthropic sometimes runs them through a prompt improver and adds emphasis such as "IMPORTANT" or "YOU MUST" "to improve adherence" (section 1b). No measurement of adherence is given.

**Permissions.** By default the tool asks before any action that might modify the system, an approach the post calls "deliberately conservative" for safety. Users can allowlist tools they consider safe or easy to undo (section 1c). The post also describes running with all permission checks skipped ("Safe YOLO mode") and advises doing so only "in a container without internet access", naming data loss, system corruption and exfiltration through prompt injection as the risks (section 3d).

**Workflows.** The post's recommended sequence is to have Claude read relevant files without writing code, then plan (using the word "think" to request extended thinking, with "think" < "think hard" < "think harder" < "ultrathink" mapped to increasing thinking budgets), then implement, then commit. It says that without the first two steps "Claude tends to jump straight to coding", and that researching and planning first "significantly improves performance for problems requiring deeper thinking upfront" (section 3a); this is stated, not measured. Test-driven development is called "an Anthropic-favorite workflow": write tests, confirm they fail, commit them, then write code until they pass without modifying the tests, optionally checking with "independent subagents that the implementation isn't overfitting to the tests" (section 3b).

**Instructions and correction.** Specific instructions raise the success rate "significantly", with three pairs of poor and good prompts as illustration (section 4a). The post recommends interrupting, rewinding and clearing context often, and using a Markdown checklist as a scratchpad for long tasks (sections 4e to 4g).

**Several instances.** One instance writes code and another, with a fresh context, reviews it; "This separation often yields better results than having a single Claude handle everything" (section 6a). Engineers also run three or four checkouts or git worktrees with a session in each (sections 6b and 6c), and use headless mode to fan out over thousands of files in a migration (section 6d).

## The instructions the post recommends writing

Much of the post concerns text written for the model: the CLAUDE.md file, slash-command templates (Markdown files with an `$ARGUMENTS` placeholder) and prompts for headless runs that must end with a fixed string such as "OK" or "FAIL" so a script can check the result. Its guidance on that text is to keep it "concise and human-readable", to iterate on it against observed behavior, and to add emphasis where instructions are not followed.

## Limitations and open questions

The post reports no comparisons. Claims such as "significantly improving ramp-up time" for onboarding, Anthropic engineers using Claude for "90%+" of their git interactions, and the benefit of a separate reviewing instance are reported experience, with no method given. The command names have changed since publication: the Internet Archive capture of 20 April 2025 names an `/allowed-tools` command where the live page now says `/permissions`, and the page no longer tracks the product. The post is written by the developer of the tool it recommends.

## Research questions

1. **Does emphasis in instruction files improve adherence?** The post reports adding "IMPORTANT" and "YOU MUST". Measuring compliance with the same instructions with and without emphasis, across model versions, would test the practice.
2. **Does a separate reviewing context catch more errors?** Comparing defects found by a fresh-context reviewer, the same session reviewing itself, and a human reviewer on the same changes would test section 6a.
3. **Does planning before coding raise task success?** Running the same tasks with and without an explicit read-and-plan phase would measure what the post states.

## How it connects

- **Use in practice.** [[how-claude-code-is-used-in-practice|Agentic coding and persistent returns to expertise]] (June 2026) classifies real Claude Code sessions; [[measuring-ai-agent-autonomy-in-practice|Measuring AI agent autonomy in practice]] studies how much users let agents act without approval.
- **Permissions and containment.** The permission prompts this post describes are what [[claude-code-sandboxing|Making Claude Code safer with sandboxing]] (October 2025) aims to reduce, and [[how-we-contain-claude-across-products|How we contain Claude across products]] (May 2026) gives the later account. These connections are the note's.
- **Context files.** [[effective-context-engineering-for-ai-agents|Effective context engineering for AI agents]] describes CLAUDE.md files as context "dropped into context up front" beside retrieval at run time.
- **Prompting.** The general practice is in [[prompt-engineering|Prompt Engineering]].

## References

- Cherny, B. (2025, April 18). Claude Code: Best practices for agentic coding. Anthropic. https://www.anthropic.com/research/claude-code-best-practices. Read as fetched 23 December 2026, with the "no longer maintained" banner dated 26 January 2026; compared with the Internet Archive capture of 20 April 2025, https://web.archive.org/web/20250420034405/https://www.anthropic.com/engineering/claude-code-best-practices.
