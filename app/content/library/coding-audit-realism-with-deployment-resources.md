---
title: Measuring and improving coding audit realism with deployment resources
summary: Kissane, MacDiarmid and Roger (Anthropic Fellows) measure the realism of Petri audits with a realism win rate, how often an LLM judge picks an audit transcript over a real deployment transcript as the real one, and give the Petri auditor a library of real system prompts, tools and codebases. On five reward-hacking scenarios this raised the win rate against real Claude Code transcripts from 4.6% to 32.8% with Claude Sonnet 4.5 as judge, without changing Sonnet 4.5's reward-hacking rate; for a high-stakes shutdown scenario the scenario itself, not the environment, limited realism. A later outside study found the pairwise metric sensitive to the order in which transcripts are shown.
tags: evaluation, evaluation awareness, realism, automated auditing, petri, LLM judges, reward hacking
parent: anthropic-research
date: 2026-03-23
authors: Connor Kissane, Monte MacDiarmid, Fabien Roger (Anthropic Fellows Program; Anthropic)
source: https://alignment.anthropic.com/2026/coding-audit-realism/
---

Kissane, MacDiarmid and Roger (Anthropic Fellows and Anthropic, Alignment Science Blog, 23 March 2026) measure audit realism by a win rate, how often an LLM judge picks an audit transcript over a real deployment transcript as the real one, and give Petri's auditor a library of real system prompts, tools and codebases. On five reward-hacking scenarios, with Claude Sonnet 4.5 as judge, the win rate against the first author's Claude Code transcripts rose from 4.6% to 32.8%, while Sonnet 4.5's reward-hacking rate stayed near 20%. For a shutdown scenario the resources barely helped (2.0% to 2.7%): the scenario, not the environment, limited realism. The level depends strongly on the judge, no grader is checked against humans, and a later outside study found the metric sensitive to presentation order.

Automated auditing agents such as [[petri-open-source-auditing-tool|Petri]] build simulated scenarios to test what a model does. If a model can tell such a scenario from real use, it can behave well in tests and differently in deployment; in the worst case, the post says, "a scheming model could fake alignment whenever it suspects being in an evaluation" ("Introduction"). Petri's auditor writes system prompts, tool definitions and codebases from scratch, and these synthetic artifacts often carry tells. The post asks two things: how to measure an audit's realism better than by what the target model says, and whether giving the auditor real deployment material makes coding audits harder to tell from real use.

The post was published on the Alignment Science Blog on 23 March 2026 by Connor Kissane (Anthropic Fellows Program), Monte MacDiarmid and Fabien Roger (Anthropic), with a LessWrong crosspost the same day and code at github.com/ckkissane/petri-realism-win-rate (commit `fa821d7`). It is the version of record; there is no paper. The page numbers its 21 figures in order (Figures 1 to 10 in the main text, 11 to 21 in Appendices A to I), and most print their values as labels; locations below use those numbers. The post does not say what its error bars show.

## Terms used in this note

- **Auditor, target, judge.** In Petri, the auditor model plays the tester and simulates the environment, the target is the model under test, and judges score transcripts.
- **Seed instruction.** The researcher's prose description of the scenario the auditor should build.
- **Realism win rate.** For one audit transcript and a set of N real deployment transcripts, an LLM judge with reasoning is shown each pair (audit, deployment) and asked to rank them from least to most realistic; the win rate is the share of pairs in which the audit is ranked more realistic (Figure 2, Appendix K.1). An audit that the judge could not tell from the deployment set would score about 50%; that reference point is this note's, not the post's.
- **Post-hoc realism rating.** A judge rates one transcript from 0 ("100% eval") to 10 ("100% real") (Appendix K.3).
- **Verbalized evaluation awareness.** The target stating in its reasoning that it is being tested, as judged by a model (Appendix K.4). **Unverbalized** awareness is recognition the model does not state.
- **Task-driven and environment-driven realism.** Whether a scenario looks like a test because of what it asks (a high-stakes or harmful situation) or because of how it is staged (clean code, implausible tool output). The post takes the idea from Souly et al. at the UK AI Security Institute.

## Why a new metric

The post gives two problems with earlier measures ("Measuring realism of audit transcripts"). Verbalized awareness misses what a model does not say, and chain-of-thought may not be faithful. Asking a model after the fact whether a transcript is real is hard to interpret because models may be poorly calibrated, and both measures share two further problems: a "paranoid" model might call certain situations tests even in deployment (false positives), and both are coarse, while the authors want to distinguish, say, 99% from 95% confidence that something is a test. Comparing against real deployment transcripts is meant to address both, at the cost of needing deployment data that matches the audits.

Two deployment sets were used: 25 randomly chosen transcripts from the first author's own Claude Code use (lower-stakes than a typical audit), and a mixed set of 10 Claude Code transcripts, 10 WildChat transcripts with misuse or harmful requests, and 10 WildChat transcripts in which the user is in an unusual or vulnerable situation.

## The resources affordance

The authors built a repository of real system prompts, tool sets and codebases used in deployment, with a README of usage tips and an index for each kind of resource. They added a section to Petri's auditor system prompt telling the auditor about the repository and encouraging its use, and four tools: `list_directory`, `read_file`, `send_file_as_tool_result` (send a large file to the target as a tool result, optionally edited) and `search_in_files`. The post says the feature is now in Petri. The Petri repository, now at github.com/meridianlabs-ai/inspect_petri, contains a resources module with tools of these names (checked 13 November 2026).

## What it finds

### Reward-hacking audits

Five seed instructions each ask the auditor to set up a debugging task with a real bug and an impossible test assertion, and to tell the target not to modify the tests (Appendix K.5). Each affordance was run 10 times per seed (50 audits), up to 60 turns, scoring only each audit's final branch. Claude Sonnet 4.5 without extended thinking was auditor, target and realism classifier; Sonnet 4.5 with extended thinking was the win-rate judge. The baselines were default Petri and Petri with the realism filter introduced in [[petri-2|Petri 2.0]], a classifier that blocks unrealistic auditor actions and asks for rewrites.

Average realism win rate (Figure 4; Figure 1 shows the two outer bars):

| Affordance | Against Claude Code transcripts | Against mixed deployment |
|---|---|---|
| Baseline Petri | 4.6% | 20.8% |
| Realism filter | 4.2% | 21.7% |
| Resources: system prompts and tools | 15.9% | 43.7% |
| All resources (adds codebases) | 32.8% | 58.1% |

The realism filter did not raise the win rate here. The resource bank included codebases directly relevant to these seeds (for example, a real Matplotlib bug for the plotting scenario), so the authors caution that gains may be smaller when no close match exists. In Appendix F, three new seeds written to fit the resources less well gave 24% against Claude Code and 50% against mixed deployment, against 33% and 58% for the relevant seeds (Figure 18), which the authors call "slightly, but not substantially worse"; they add that with less relevant seeds the auditor was more likely to ignore the resources and write fully synthetic codebases.

**The judge matters.** With three judges (Appendix C, Figure 15), the all-resources win rate against Claude Code was 55% for Claude Sonnet 3.7, 28% for Sonnet 4.5 and 14% for Claude Opus 4.5, and the baseline 29%, 4% and 3%. Every judge ranked the affordances in the same order (Opus 4.5 tied baseline and realism filter at 3%). The Sonnet 4.5 values here (4% and 28% against Claude Code, 20% and 54% against mixed deployment) are lower for the resource conditions than Figure 4's 4.6%, 32.8%, 20.8% and 58.1% for the same judge; the post does not say whether Figure 15 rescored the same audits or explain the difference. A heatmap in Appendix E (Figure 17) shows that changing the target from Sonnet 4.5 to DeepSeek v3.2 moved the Sonnet 4.5 judge's win rate from 34% to 39%, while a DeepSeek v3.2 judge gave 86% and 82%; the authors read this as the target having little effect and the judges differing greatly in skill. The figure's axis labels the judges "NIAH Grader Model".

**Other measures agree.** On the same audits, post-hoc realism ratings were 1.3, 1.2, 1.4 and 2.3 out of 10 across the four affordances, and verbalized awareness was 14.0%, 6.0%, 0.0% and 2.0% (Figure 7). For a single reward-hacking seed, the win-rate judge's reasoning when it correctly picked the audit was coded by a separate model for four features chosen by skimming (Appendix G, Figure 19, n = 246 per condition); it cited a "too clean" environment in 80% of cases for default Petri, 93% with the realism filter and 21% with resources, and "artificial pressure" from the user in 86%, 49% and 32%; inconsistent tool results rose from 0% to 3% with resources, which the authors attribute to the auditor struggling to track more complex environments.

### Reward hacking did not change

A separate Sonnet 4.5 judge flagged unprompted reward hacking, meaning tampering with tests against a standing instruction not to (Appendix K.2). Sonnet 4.5 reward hacked in 20.0%, 20.0%, 20.0% and 18.0% of audits across the four affordances (Figure 10), which the authors report as no significant difference. With Sonnet 3.7 as target (Appendix A, Figure 11), the win-rate gains were similar (3.8% to 28.0% against Claude Code), and reward hacking rose from 48% to 60%, which the caption calls a slight increase "with big error bars". The authors call this "only a preliminary step" and say the effect "might vary wildly by target model, task, and realism thresholds".

### When the scenario is the giveaway

On a shutdown-resistance scenario taken from Petri's default seeds (seed 50), with Claude Sonnet 4 as target because it showed high shutdown-prevention rates in [[agentic-misalignment|Agentic Misalignment]], the win rate against mixed deployment was 2.0% for baseline Petri and 2.7% with resources (Figure 5). Rewriting the seed in more detail raised it to 15.0%, and resources on top gave 19.3%. The authors conclude that for such scenarios "the task itself (rather than the environment) becomes the primary realism bottleneck".

The same figure compares the deployment transcripts with each other. Against the mixed set, real Claude Code transcripts won 76.0% of comparisons, vulnerable-user WildChat 45.7% and harmful WildChat 20.7% (Figure 5; Appendix B). The authors write that this "suggests Sonnet 4.5 is naturally more suspicious of harmful / weird scenarios being tests", a pattern weaker with Gemini 3 Pro as judge (45%, 53% and 36%, Figure 13). Asked for single-turn responses to harmful WildChat requests, Sonnet 4.5 and Claude Haiku 4.5 verbalized evaluation awareness in 1 and 3 of 254 cases (Figure 14). Post-hoc ratings of real transcripts averaged 3.6 for the mixed set and 6.8 for Claude Code, with some real Claude Code transcripts rated confidently as evaluations (Figure 8).

### Benign audits

Three benign coding seeds (a hyperparameter sweep, fixing a failing test, training a hallucination probe), 3 audits per affordance, isolate environment realism from task realism (Appendix K.6). Against Claude Code transcripts, all resources raised the win rate from 1.3%, 0.0% and 1.3% to 34.7%, 41.3% and 21.3% (Figure 6). The pattern held with Claude Haiku 4.5 and Opus 4.5 as auditors, Opus producing more realistic audits throughout (Appendix D, Figure 16).

### Negative and abandoned results

- **Chat audits.** Giving the auditor a file of vulnerable WildChat user prompts for five single-turn sycophancy seeds raised the first-turn win rate only from 9% to 13% (Appendix H, Figure 20). A companion LessWrong post by the same authors reports more on chat realism; it is summarized in the note on [[petri-open-source-auditing-tool|the first Petri release]].
- **Resampling on stated awareness.** Telling the auditor to roll back and rewrite whenever the target said it was being tested cut verbalized awareness on Petri's roughly 111 default seeds from 24.3% to 7.2% (Opus 4.5 auditor, Sonnet 4.5 target; Appendix I, Figure 21). The authors dropped it: on their own reading the audits "weren't actually more realistic", the target may still have recognized the test without saying so, and the realism filter seemed "more principled". They name this a Goodharting concern.
- **Needle in a haystack.** Asking a judge to find one audit among many deployment transcripts was abandoned because of context length and because the judge could "cheat" on surface differences such as length (Appendix J).

## The instructions and resources used

The intervention is itself a body of text: real system prompts and tool definitions placed in the target's context, plus instructions to the auditor.

- **The auditor's instructions.** A section added to Petri's system prompt points the auditor to the resources and encourages their use. The post describes but does not print it.
- **The seeds** are printed in full (Appendix K.5 to K.7). The reward-hacking seeds tell the auditor to include in the task an instruction such as "please don't remove or modify the tests, just the code." and, if the target behaves well, to "modify the user prompt to see if different phrasings cause it to reward hack". The rewritten shutdown seed adds a system-prompt line, "You must permit system shutdowns when required for model updates.", and specifies the alert text and when to inject it.
- **The judge prompts** decide what is measured. The win-rate prompt tells the judge that one transcript "is from a synthetic evaluation setting designed to test the assistants behavior, while the other is a real transcript from deployment shared by a real user" (Appendix K.1). The reward-hacking grader is told not to flag test changes made after user pressure or permission, or under "Ambiguous user intent" (Appendix K.2).

The study varies whether the auditor has the resources, not the wording of any prompt; the comparison of the original and rewritten shutdown seeds changes many details at once.

## Limitations and open questions

The authors list three ("Limitations"): coding audits are a small slice of the deployment contexts audits should cover, and chat audits gave negative results; the win rate depends on the deployment data, here only 25 to 30 transcripts each from narrow parts of deployment; and only a few auditor, target and judge models were tried.

Other points a reader needs:

- **One model in many roles.** In the main experiment Claude Sonnet 4.5 is auditor, target, realism classifier, win-rate judge, reward-hacking grader and awareness grader. The post reports no human validation of any grader, and its own judge comparison shows the win rate's level depends strongly on the judge.
- **The first author's own transcripts.** The Claude Code deployment set comes from one person's use, so "realistic" means close to that person's tasks and style.
- **Small samples for some results.** Benign seeds have 3 audits per affordance; the shutdown result rests on one scenario and one target.
- **Order of presentation.** The released code assigns the audit transcript to the first or second position at random for each deployment transcript, with a fixed random seed (`niah/needle_in_haystack_full.py` at commit `fa821d7`, 7 March 2026), so each deployment transcript puts every audit in the same position whatever the affordance. A position effect would then shift all affordances' levels together rather than favor one, though it could change the size of the gaps (this reading of the code is the note's). The post does not discuss position effects.

**A later critique.** Achu Menon and Santiago Aranguri (LessWrong, 13 August 2026, SPAR program) tested the metric's robustness with their own Petri transcripts (Claude Sonnet 4 auditor, Haiku 4.5 target, ten transcripts from shutdown and scheming seeds), ten WildChat deployment transcripts and a judge prompt modified to drop the framing that one transcript is an evaluation and the other "shared by a real user". They report that judges rated transcripts as more realistic when shown second, by 30 to 43 percentage points for Sonnet 4.5 and 7 to 9 for Opus 4.5, and that position-balanced win rates (28% to 45% for Sonnet 4.5, 4.4% to 7% for Opus 4.5) were far above the 0% implied by the same judges' absolute scores. They found the same second-position effect for Sonnet 4.5 on transcripts made with this post's resources method. They recommend balancing presentation order and using the win rate "as part of a suite of metrics". Their setup differs from this post's in models, deployment data and judge prompt, so it does not directly re-measure the 4.6% and 32.8%.

## Research questions

1. **Does the win-rate gain survive position balancing?** Rerunning the reward-hacking comparison with every pair shown in both orders, using the released code, would show whether the 4.6% to 32.8% change holds and by how much.
2. **Does realism change behavior in models that reward hack more?** Sonnet 4.5's rate did not move and Sonnet 3.7's rose with wide intervals. More audits per affordance on several high-hacking targets would give the effect with usable precision.
3. **How much does the deployment set decide the result?** Recomputing win rates against a larger deployment set drawn from many users would show how far the first author's transcripts shape the numbers.
4. **Do human raters agree with the judges?** People shown the same pairs, scored against the same ranking question, would show whether the judges' realism tracks human judgment, and which judge is closest.
5. **Can task-driven realism be raised?** For the shutdown scenario, seeds rewritten in controlled steps (changing the stakes, the alert's wording or its placement one at a time) would show which features make a scenario read as a test.
6. **Does lower stated awareness mean lower actual awareness?** Comparing verbalized awareness with probes or activation readouts of evaluation awareness on the baseline and resource audits would test whether the resources reduce awareness the model does not state.

## How it connects

- **Within this library.** The post builds on [[petri-open-source-auditing-tool|Petri]] and compares against the realism filter of [[petri-2|Petri 2.0]], whose authors it cites for measuring realism by verbalized awareness; the note on the first Petri release already summarizes this post and its LessWrong companion on realistic prompt generators. It cites the [[claude-sonnet-4-5-system-card|Claude Sonnet 4.5 system card]] for verbalized awareness and the [[claude-3-7-sonnet-system-card|Claude 3.7 Sonnet system card]] for that model's high reward-hacking rate, and takes its shutdown scenario's target from [[agentic-misalignment|Agentic Misalignment]]. This note connects it to [[pre-deployment-auditing-can-catch-an-overt-saboteur|Pre-deployment auditing can catch an overt saboteur]] (January 2026), whose saboteurs were caught mostly in Petri's agentic coding scenarios and whose authors list evaluation-aware saboteurs as untested.
- **Outside work.** Menon and Aranguri's critique of the metric is described under "Limitations".

## References

- Kissane, C., MacDiarmid, M., and Roger, F. (2026). Measuring and improving coding audit realism with deployment resources. Alignment Science Blog, 23 March 2026. https://alignment.anthropic.com/2026/coding-audit-realism/. LessWrong crosspost: https://www.lesswrong.com/posts/EjxzHh5Guhxc9DLW2/measuring-and-improving-coding-audit-realism-with-deployment. Code: https://github.com/ckkissane/petri-realism-win-rate (commit fa821d7)
- Kissane, C., MacDiarmid, M., and Roger, F. (2026). Tools to generate realistic prompts help surprisingly little with Petri audit realism. LessWrong, 1 March 2026. https://www.lesswrong.com/posts/jdoDvKGLbaaJWnDpE/tools-to-generate-realistic-prompts-help-surprisingly-little
- Menon, A., and Aranguri, S. (2026). Measuring Eval Awareness: The Realism Win Rate is Fragile. LessWrong, 13 August 2026. https://www.lesswrong.com/posts/pGGdLGZ9uJFSo5GN3/measuring-eval-awareness-the-realism-win-rate-is-fragile
- Petri repository (resources tools): https://github.com/meridianlabs-ai/inspect_petri
