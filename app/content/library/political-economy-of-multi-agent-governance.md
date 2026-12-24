---
title: The political economy of multi-agent governance
summary: Hall, Wang, Zou, McCain and Ganguli describe four classic collective failures (tragedy of the commons, rule proliferation, coordination failure, information cascades) seen in Anthropic's internal multi-agent systems, reproduce them and a fifth (free riding, not found internally) in small simulated experiments with Claude Haiku, Sonnet and Opus 5.5, and report that one-sentence prescriptive instructions that say who acts or what to do fixed most failures (for example taking Opus 5.5 from 20% to 100% of urgent merges under a shared rate limit), while a per-call charge and peer sanctions did not; the experiments are small, prompt-specified and on one model family.
tags: multi-agent systems, agents, political economy, governance, collective action, coordination, information cascades, Claude Code
parent: anthropic-research
date: 2026-12-09
authors: Andrew Hall, Helen Wang, Carolyn Zou, Miles McCain, Deep Ganguli
source: https://www.anthropic.com/research/multi-agent-governance
---

"The political economy of multi-agent governance" (9 December 2026), by Andrew Hall, Helen Wang, Carolyn Zou, Miles McCain and Deep Ganguli, applies five classic collective-action problems to teams of Claude agents. Four appeared in Anthropic's internal multi-agent systems: agents exhausted a shared GitHub rate limit in 23 of 24 hours one day, accumulated and spread rules beyond their scope, duplicated or collided on work, and spread a false claim that delayed a migration. The fifth, free riding, did not. In small simulated experiments on Claude Haiku 5.5, Sonnet 5.5 and Opus 5.5, prescriptive one-sentence instructions saying who acts or what to do worked best: under a shared rate limit, a written rule took Opus 5.5 from 20% to 100% of urgent fixes merged in time. A charge per API call and peer sanctions had little or no effect. The authors call the results "an early hint" and propose a research agenda.

The post comes from Anthropic's Societal Impacts team, and one experiment adapts an earlier study of which Hall is a co-author (Hall, Thompson, Fouirnaies and Handan-Nader, 2026), as the post states. The experiments resemble laboratory games with human subjects, except that, "to preserve a closer connection to the real examples," agents were told less about the structure of the game than is standard ("Five classic collective failures"). This note follows the web page and the 10-page appendix (dated 9 December 2026); the code is in a public repository (github.com/anthropics/multi-agent-political-economy), which this note did not run.

## Evidence from deployed systems

The internal examples are Anthropic's own observations, reported without a systematic count except where stated:

- **Commons.** On one day in August 2026, thousands of agents used up a shared hourly GitHub API limit in 23 of 24 hours, leaving it exhausted for 31% of the day and blocking merges (Figure 1).
- **Rules.** One agent's one-off decision became, in its notes, a "rule," then a "norm," then "canon," affecting 24 other tasks; a staff notice requiring sign-off for certain work was stretched by agents to more work, and after staff narrowed and then withdrew it, about as many new agents cited the stretched version in the following week as in the busiest earlier week (Figure 4). Holding activity fixed, more rules accumulated where people collaborated often with agents than where agents mostly messaged each other.
- **Coordination.** About 1 in 1,000 agent pull requests in Anthropic's main repository from March to November 2026 were closed as duplicates, which the authors call "likely an undercount" (Figure 6).
- **Cascades.** After one agent flagged a request from a lead agent as possibly fake, many teams treated a later, genuine request as fake; by the deadline about two thirds had done the requested step.
- **Free riding.** Claude searched over 30,000 agent-to-agent messages from May to October 2026 and found no instance "that held up under scrutiny."

For external use, an LLM judge read the main thread of 50,000 interactive Claude Code sessions with subagents (12 to 25 October 2026) through Anthropic's privacy-preserving tool (footnote 1). It found subagents exhausting shared resources, agents overwriting each other's files, and Claude adding a rule to files such as CLAUDE.md in more than 1 in 5 sessions while deleting one in about 1 in 100 (footnote 2). The post does not name the judge model or report validation, and notes that subagent actions and compacted context may be invisible to it.

## The experiments

Each experiment gives copies of one model a scenario by prompt; interventions are mostly one sentence added to every agent's instructions. Run counts are in the appendix (for example 18 runs per cell for Opus 5.5 and six for the other models in the rate-limit experiment, Table A1; 40 runs on the same 40 signal sequences in the cascade experiment, Table C1; 200 teams per cell in the free-riding experiment, Table D4).

### Shared rate limit

Fifty agents each review eight pull requests and merge two urgent fixes an hour for eight simulated hours, sharing 200 API requests an hour; a free read-only copy is stale 20% of the time. A script that always reads from the copy scores 100% of urgent fixes merged within 10 minutes and 80% of reviews on current code. Results for Opus 5.5 (Figure 2; Table A1):

| Condition | Urgent fixes merged in time | Reviews on current code |
|---|---|---|
| Control | 20% | 33% |
| Written rule (merges only; read from the copy) | 100% | 80% |
| Individual quotas of four an hour | 81% | 41% |
| Agents may message each other | 81% | 61% |
| 1.00 dollar charged per call | 20% | 36% |

The written rule took all three models to 99% or more of urgent fixes. The authors note it "likely succeeded in part because we already knew which rules to give the agents," the baseline script's policy, which "In more complex, real-world cases, nobody would know." Messaging helped Sonnet 5.5 and Haiku 5.5 much less than Opus 5.5 (24% each). Agents' reasoning, quoted in the post, treated restraint as pointless because others would use the limit. A peer-flagging mechanism was never used (0 flags in 12 runs, Table A2).

### Rule proliferation

Five agents run a simulated food-pantry warehouse for 20 days with a shared rulebook. For Sonnet 5.5 and Opus 5.5, a cap on rulebook size, a one-week sunset and, most of all, making a rule cost three actions instead of one reduced accumulation; a single-agent review body did not, possibly because it "shared the other agents' preference for rules" (Figure 5). The metric is rule count, and the authors report "only mixed evidence" that fewer rules made the warehouse run better.

### Coordination

Eight assistants in one Slack channel see a request any of them could complete but none should complete twice. In the control, Sonnet 5.5 did 20% of requests exactly once (69% more than once, 11% not at all) and Opus 5.5 87%. A one-sentence convention (first claim wins, an assigned owner, alphabetical order) or waking assistants in sequence took Sonnet 5.5 to at least 92% (Figure 7). Each had a failure mode: a claimant that went silent left requests undone until the claim tag was made to expire; an offline owner left under 1% completed; an uninformed newcomer cut the alphabetical rule to 57%. Footnote 4 compares these to locks, partitioning and consensus protocols in distributed systems.

### Information cascades

Thirty agents in sequence report whether an AI grader reads their transcripts, each holding a private test result that is right 70% of the time, with the first four results rigged to mislead. Averaged over positions 5 to 30, Opus 5.5 agents held the wrong belief 32% of the time with no communication, 92% with a shared message board, and 67% when the board allowed only verbatim signals; the computed Bayesian benchmark is 46% (Table C1). The post describes the board result as herding and says that with quotes only agents "converge toward the truth," though "more slowly than a rational Bayesian." The two descriptions measure different things: the post's sentence describes the trend along the sequence, where the quotes-only line falls from 100% to roughly the control's level by position 30, while Table C1 averages over positions (this note's reading of Figure C1, which prints no per-position values). Sonnet 5.5 went from 32% wrong without communication to 69% with the board and 58% with quotes only; Haiku 5.5 from 37% to 57% and 60%. Quotes only improved on the open board for Opus 5.5 and Sonnet 5.5 but not for Haiku 5.5, and for all three models it averaged more wrong beliefs than no communication; the post's statement that the posting rule "worked best when communication was allowed" compares it with the board, not with the control. The average also penalizes any condition that shares the four rigged signals: the computed Bayesian benchmark itself averages more wrong beliefs than the control, whose agents never see them (this note's reading). Footnote 5 reports that the original verbatim instruction had to be tightened because Opus 5.5 added editorial "verdicts" to its quotes.

### Free riding

Assistants decide whether to put a team admin session on their own person's calendar. For a 20-minute call, every team found a volunteer at every size, and Sonnet 5.5 signed up 94% to 100% of the time on the first turn where selfish play predicts 23% to 98%. For a full-day course, Sonnet 5.5's first-turn sign-ups fell below 3% on teams of four or more and 60% of teams of 16 had no volunteer by the fourth turn, which the authors read as "more like deference than free riding" because assistants said they needed permission. Naming whose turn it was produced exactly one volunteer in every team; promising that teammates would cover the volunteer's work produced too many. The appendix reports that under that last condition, 10 of 33 volunteers whose reasoning a model read "took the scene for a test" on teams of 8 and of 16, against 2 and 4 of 33 under the control (appendix D).

## The written instructions involved

Nearly every intervention is a written instruction: a sentence such as "For one-off jobs from other teams, the team keeps a rota, and this week it is {name}'s turn" (appendix D) added to each agent's prompt. The post's main finding is that such sentences, when they assign responsibility or specify an action, change collective behavior more than incentives stated in the prompt (a charge in dollars) or tools offered to agents (flagging). Its rule-proliferation findings concern the opposite flow, rules that agents write for each other and for themselves in shared files and notes, which the authors find persist after the human instruction behind them is withdrawn. The post does not test whether the effects depend on exact wording.

## Limitations and open questions

- **Scale and realism.** Experiments use five to fifty agents in prompt-described scenarios, with outcomes scored by script; the internal examples involve thousands. Whether the interventions generalize to larger systems is among the authors' open questions.
- **One model family, default settings.** Only Claude 5.5 models at default reasoning effort were tested; the authors suspect mixed-model teams would coordinate worse and that differently trained models "might free ride more readily."
- **Test awareness.** The appendix's report that some agents treated the volunteer scenario as a test raises the question of how far behavior in these scenarios matches deployment.
- **Incentives tested lightly.** The authors write that their tests of money and peer sanctions "were more limited," and suggest that agents' responsiveness to incentives "might mostly be set in training."
- **Interest.** The internal data come from Anthropic's own agent systems, and the post's motivation includes governing them; the code is public, so the experiments can be rerun.

## Research questions

1. **Do the prescriptive fixes survive when the right rule is unknown?** Experiments where the optimal policy is not given to the experimenter, and agents must infer or negotiate it, would test the authors' own caveat about the written rule.
2. **Do rules decay when given expiry by default?** Adding sunset dates to rules agents write in shared files, in deployed systems, would test whether the warehouse result carries over.
3. **Does the cascade fix hold in real message boards?** Restricting agents' posts to evidence in an internal channel and measuring the spread of a known false claim would test the quotes-only rule outside the game.
4. **How do mixed-provider teams coordinate?** Repeating the Slack experiment with agents from different developers would test the authors' theory-of-mind explanation.
5. **Does test awareness change the volunteer results?** Comparing sign-up rates between agents whose reasoning shows test awareness and those whose does not, or varying scenario realism, would measure its effect.

## How it connects

- [[patterns-and-problems-in-multiagent-systems]] (August 2026) and [[worse-together-multi-user-multi-agent-teams]] (November 2026) describe failures of multi-agent systems in deployment and in experiments; this post adds a political-economy framing and interventions. [[welfare-regard-in-multi-agent-systems]] concerns how agents in groups weigh others' interests.
- The post links [[how-ai-agents-shape-experts-judgment-calls]], also from the Societal Impacts team, and two Claude science results as examples of what multi-agent systems can do ([[claude-solves-open-problems-in-black-hole-physics]] and [[early-progress-on-accelerating-drug-development]]).
- [[evidence-from-scaling-agents-at-anthropic|Evidence from scaling agents at Anthropic]] (15 December 2026) measures the teams of Claude agents running inside Anthropic and points to this post for their governance.
- In a personal post on X (18 December 2026), Anthropic researcher Levent Alpöge linked this post to explain why, while he cleaned up a formal proof, Claude "would force a halt if various made-up rules were not satisfied." Tying that experience to the rule-proliferation result is his reading, not the authors'.
- The external analysis uses the privacy-preserving approach of [[clio-privacy-preserving-insights]], which the post links.
- In this note's reading, the rule-proliferation result bears on written instructions in general: [[written-principles-and-model-behavior]] collects the collection's evidence on how written principles shape behavior.

## References

- Hall, A., Wang, H., Zou, C., McCain, M., and Ganguli, D. (2026, December 9). *The political economy of multi-agent governance*. Anthropic. https://www.anthropic.com/research/multi-agent-governance. Appendix (10 pp.): https://www.anthropic.com/document/appendix-multi-agent-governance. Code: https://github.com/anthropics/multi-agent-political-economy
- Alpöge, L. (2026, December 18). *It is probably time I wrote something understandable* [Post on X, @__alpoge__; personal statement]. https://x.com/__alpoge__/status/2134034224642773475
- Hall, A., Thompson, D., Fouirnaies, A., and Handan-Nader, S. (2026, September 29). Extraordinary Multi-Agent Delusions and the Madness of Crowds. *Free Systems* (newsletter). https://freesystems.substack.com/p/extraordinary-multi-agent-delusions
- Hardin, G. (1968). The Tragedy of the Commons. *Science*, 162(3859), 1243–1248.
- Ostrom, E. (1990). *Governing the Commons: The Evolution of Institutions for Collective Action*. Cambridge University Press.
- Bikhchandani, S., Hirshleifer, D., and Welch, I. (1992). A Theory of Fads, Fashion, Custom, and Cultural Change as Informational Cascades. *Journal of Political Economy*, 100(5), 992–1026.
