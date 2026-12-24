---
title: Building a C compiler with a team of parallel Claudes
summary: Nicholas Carlini's Anthropic engineering post (February 2026) reports that 16 Claude Opus 4.6 agents, run in an endless loop in containers over a shared git repository with lock files and no orchestrator, wrote a 100,000-line Rust C compiler in nearly 2,000 sessions over two weeks for a little under $20,000, which builds a bootable Linux 6.9 on x86, ARM and RISC-V with listed limits (GCC still supplies 16-bit x86 code, the assembler and linker for the demo, and its output code is slower than GCC's unoptimized output); one run, verified by test suites and the author.
tags: agents, multi-agent systems, coding agents, compilers, harnesses, capability evaluation, engineering
parent: anthropic-research
date: 2026-02-05
authors: Nicholas Carlini (Anthropic)
source: https://www.anthropic.com/research/building-c-compiler
---

Nicholas Carlini (Anthropic Safeguards team, engineering post, 5 February 2026) describes "agent teams": many Claude instances working in parallel on one codebase without a human in the loop. Sixteen agents running Claude Opus 4.6, each in its own container and restarted in an endless loop, wrote a C compiler in Rust from scratch with no internet access. Over nearly 2,000 Claude Code sessions across two weeks they used 2 billion input and 140 million output tokens, at a little under $20,000. The author reports that the 100,000-line compiler builds a bootable Linux 6.9 on x86, ARM and RISC-V, compiles QEMU, FFmpeg, SQLite, PostgreSQL and Redis, passes 99% of most compiler test suites including the GCC torture suite, and runs Doom. He lists its limits: it calls GCC for 16-bit x86 boot code, it "does not have its own assembler and linker" (Claude's attempts at them, begun last, are "still somewhat buggy", and the demo video used GCC's), and its output is less efficient than GCC's with optimizations off. The project is one run, used as a capability benchmark.

## The harness

Each agent runs Claude Code with permission checks disabled in a bash loop that starts a new session as soon as one ends ("Enabling long-running Claudes"); the post advises running it in a container. A bare git repository is shared: each agent clones it, claims a task by writing a file under `current_tasks/`, works, merges others' changes, pushes and removes the lock, with git's synchronization forcing a second agent to choose another task ("Running Claude in parallel"). There is no orchestrating agent and no other channel between agents; the author calls it "a very early research prototype".

Most of the effort, the author writes, went into the environment rather than the loop ("Lessons from programming with Claude agent teams"):

- **Tests as the specification.** "It's important that the task verifier is nearly perfect, otherwise Claude will solve the wrong problem." Near the end, new features often broke old ones, and a continuous-integration gate was added.
- **Designing output for the model.** Test harnesses print a few lines and log the rest; errors carry `ERROR` on the same line for grep; a `--fast` option runs a 1% or 10% sample that is deterministic per agent but random across machines, because Claude "can't tell time" and will spend hours running tests.
- **Making parallelism possible.** With many failing tests, agents took different ones; once the suite passed at 99%, each took a different open-source project. Compiling the Linux kernel is one task, and all 16 agents hit and fixed the same bug, overwriting each other. The fix was to use GCC as an oracle: compile most kernel files with GCC and a random subset with the new compiler, so that each agent could localize a different failing file, followed by delta debugging for files that failed only in pairs.
- **Roles.** Further agents were assigned to remove duplicate code, speed up the compiler, improve its generated code, critique the design "from the perspective of a Rust developer", and maintain documentation.

## Results and limits as reported

The post presents the C compiler as a benchmark run across the Claude 4 series ("Stress testing the limits of agent teams"): earlier Opus 4 models were "barely capable of producing a functional compiler", and Opus 4.5 produced one that passed large test suites but could not compile large real projects. These are the author's summaries; no scores for earlier models are given.

The reported limits for the Opus 4.6 compiler ("Evaluation"): no 16-bit x86 code generator good enough to boot Linux from real mode (its 16-bit output exceeds 60 kB against a 32 kB limit, so it "simply cheats here and calls out to GCC", on x86 only); no assembler and linker of its own, the last parts Claude started automating and "still somewhat buggy", with the demo video made using GCC's; it builds "many projects, but not all" and is "not yet a drop-in replacement"; its code is less efficient than GCC with optimizations disabled; and its Rust is "nowhere near" expert quality. The author writes that the compiler "has nearly reached the limits of Opus's abilities": new features and fixes "frequently broke existing functionality".

## The repository

The post links the code at github.com/anthropics/claudes-c-compiler. As read through the GitHub API on 23 December 2026, the repository was created on 4 February 2026 and last pushed on 5 February 2026 (head commit `6f1b99a`, 17:07 UTC), with 3,982 commits. The post says that "over the coming days" Claude would continue pushing changes; no commit after 5 February 2026 appears. The README carries a note that, apart from that paragraph, all code and documentation were written by Opus 4.6, that "None of it has been validated for correctness", and that "The docs may be wrong and make claims that are false". The Claude-written README describes an assembler and linker implemented from scratch, ELF output "without any external toolchain", and use as "a drop-in GCC replacement", which differ from the post's list of limits.

## Evidence and limits

The compiler was verified by test suites, builds of named open-source projects and the author's own checks; the post reports no independent evaluation. It is one run, after the author had iterated on the harness and tests across earlier models; "99% pass rate on most compiler test suites" does not name the suites or the exceptions. The author's setup included human-written tests and harness changes during the run, such as the CI gate and the GCC oracle, so the run was autonomous within an environment a human kept improving. Claims of a "clean-room implementation" mean, in the post, that Claude had no internet access during development; the model's training data is a separate question.

**An outside reading.** Chris Lattner (Modular blog, 18 February 2026), after reading the repository and its history, calls the compiler "real progress, a milestone" and "a competent textbook implementation", with an LLVM-like design. He reports design choices he reads as optimization toward passing tests: an optimizer that reparses assembly text, poor parser error recovery, and system-header declarations hard-coded for the tests, which he says the bug tracker confirms will limit generalization. He writes that LLVM and GCC are "clearly part of the training set" and that "Claude effectively translated large swaths of them into Rust", and cites observers who found generated artifacts, such as standard headers, "strongly resembling existing implementations", "despite claims of 'clean room' development".

## Limitations and open questions

- The author writes that autonomous development "comes with real risks": "it is easy to see tests pass and assume the job is done, when this is rarely the case" ("Looking forward").
- The cost comparison ("a fraction of what it would cost me to produce this myself") is the author's estimate; no human-effort figure is given.
- How much of the result depended on GCC as an oracle and on existing test suites, which make compiler work unusually verifiable, is not tested.

## Research questions

1. **How much did the harness contribute?** Rerunning the same specification with one agent against 16, with and without the GCC oracle and CI gate, and recording test pass rates over time, would separate the effects.
2. **How general is the compiler?** Compiling a random sample of C packages not used during development, and reporting failures by cause, would test Lattner's generalization concern.
3. **How similar is the code to its likely training sources?** A code-similarity audit against GCC, LLVM and public headers would bear on the clean-room question.
4. **How reproducible is the run?** Several independent runs with the same prompt and harness would show the spread of outcomes for one model.

## How it connects

- **Harness lineage.** [[effective-harnesses-for-long-running-agents|Effective harnesses for long-running agents]] (November 2025) uses progress files and git for one agent; [[harness-design-for-long-running-apps|Harness design for long-running application development]] (March 2026) and [[long-running-claude-for-scientific-computing|Long-running Claude for scientific computing]] (March 2026) carry the same ideas forward.
- **Verifiers.** [[migrating-the-messages-api-to-rust|Migrating our Messages API to Rust]] (November 2026) uses a production system as the oracle for another Rust rewrite; [[llms-are-making-formal-software-verification-feasible|LLMs are making formal software verification feasible]] treats proofs as verifiers.
- **Model.** [[claude-opus-4-6-system-card|System Card: Claude Opus 4.6]] covers the model the agents ran on, released the same day.

## References

- Carlini, N. (2026, February 5). Building a C compiler with a team of parallel Claudes. Anthropic. https://www.anthropic.com/research/building-c-compiler (the address https://www.anthropic.com/engineering/building-c-compiler redirects here). Page as fetched 23 December 2026.
- Anthropic (2026). claudes-c-compiler [source code repository]. GitHub. https://github.com/anthropics/claudes-c-compiler, head commit 6f1b99acb2f4ec2414592136c2009fe7713deec3 (5 February 2026), README read 23 December 2026.
- Lattner, C. (2026, February 18). The Claude C Compiler: What It Reveals About the Future of Software. Modular. https://www.modular.com/blog/the-claude-c-compiler-what-it-reveals-about-the-future-of-software
