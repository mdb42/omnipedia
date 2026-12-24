---
title: Evidence from scaling agents at Anthropic
summary: An Anthropic Institute report (15 December 2026) on teams of Claude agents inside Anthropic, from internal telemetry and Claude-rated samples of agent sessions; it reports about 43,000 agents running at once against about 5,300 employees, 72% of agents in teams of ten or more, agent work volume about 200 times March's by October on Claude's time estimates, and, in 14 controlled tests, a "team scaling factor" from 0.38 to 0.91, with 100-agent teams reaching 95% of a final score about 10 times faster than 10-agent teams for about 1.14 times the output tokens.
tags: agents, multi-agent systems, agent teams, scaling, ai r&d, telemetry, anthropic institute, oversight
parent: anthropic-research
date: 2026-12-15
authors: Zhengdong Wang, with research direction from Marina Favaro and Jack Clark (The Anthropic Institute)
source: https://www.anthropic.com/institute/scaling-agents
---

Zhengdong Wang, with research direction from Marina Favaro and Jack Clark (The Anthropic Institute, 15 December 2026), reports how teams of Claude agents are used inside Anthropic. From internal telemetry, by October 2026 the most-used agent platform ran about 43,000 agents at once against about 5,300 employees, and 72% of agents worked in teams of ten or more. From about 20,000 sessions a month rated by Claude Sonnet 5.5, work a person would need a workweek or more for rose from about 4% to about 70% of agents' output tokens, and total agent work volume reached about 200 times March's. In 14 controlled tests on Claude Fable 5.2, a "team scaling factor" (how much faster a larger team works) ranged from 0.38 to 0.91, and 100-agent teams reached 95% of a final score about 10 times faster than 10-agent teams for about 1.14 times the tokens; no repeated runs are reported. The report says message and code volume "almost certainly overstates" productivity gains.

The report asks how important agent teams ("many instances of Claude that carry out tasks largely by coordinating among themselves") have become at Anthropic and what scaling them does. It is a web page with a 22-page PDF of the same text and a one-page summary; this note follows the web page and locates numbers by section and figure. Data are internal and unreleased; the controlled tests are described without task lists beyond examples. The report is Anthropic's account of its own operations.

## Terms used in this note

- **Agent team**: "the agents working on the same project at the same time, as measured by shared tasks in our internal systems" (Figure 3).
- **Session**: "one stretch of an agent's work".
- **Agent hours**: elapsed time of agent sessions, leaving out idle time after 30 minutes (Figure 1).
- **Team scaling factor** ($\lambda$): from a fit $T(N) = W / N^{\lambda}$, where $T(N)$ is the time a team of $N$ agents takes to reach a given score; a team $k$ times larger is $k^{\lambda}$ times as fast (footnote 1). At 0 an added agent adds nothing; at 1 each adds as much as the one before.

## Agents at work inside Anthropic

**Counts and teams.** About 43,000 agents ran at once on the most-used platform in October, up from about 30,000 in August; employees numbered about 5,300 (section "Agents at work at Anthropic"). The median research-team employee's daily peak rose from about three agents at once in March to about 10 in October, and the top 10%'s from seven to at least 50 (Figure 2). The share of agents in teams of ten or more rose from 1% to 72% (Figure 3).

**Agent hours and capability.** Figure 1 shows agent hours about 500 times their fall 2025 level (330 times for agents in teams of ten or more, relative to all agent hours in October 2025), against employees at 2.7 times (labels printed in the chart; which label belongs to which line is this note's reading, matched to the text's "500-fold"). The report says Claude has improved on AECI, Anthropic's internal capability index, "more than twice as quickly since late 2025 as in the years before", which "coincides with a 500-fold increase in the hours of agent work, but with only an on-trend increase in employee headcount". The chart's AECI panel, for 21 Claude models, is labeled "2.2× above trend", with the trend fitted from January 2024 to October 2025. The report presents the two together; it does not attribute the capability change to agent hours.

**Communication.** In March, 97% of public-channel messages were sent to or from a person; by October over 99% (99.3% in the chart label) were sent to or from an agent, while person-to-person messages "stayed about the same" (Figure 4; direct messages and private channels excluded). On their busiest days the busiest agents had about five times as many conversation partners as the busiest employees (Figure 5, at the top 0.01%).

**Speed of starting.** From March to October the median coding agent started work about 40 seconds after launch and merged its first change about three days after starting; in 2025 the median new technical hire merged a first change about 16 days after starting. The two are different populations doing different first tasks; the report sets them side by side.

**Earlier figures repeated.** Agents author "over 90% of the changes merged" into the main codebase, and code merged per contributor per day in the second quarter of 2026 was "about eight times the average before 2025", both from earlier posts. A team of 1,000 agents was set to formalizing a proof of Fermat's Last Theorem "in 30 hours" (linked to a Claude developer blog post; the report does not say whether it succeeded).

## Where agent work goes wrong, and code durability

The report gives a counterexample: an agent team that began "requiring every simple command to have its own script, version number, planning memo, practice run, and follow-up report", asked another agent for permission 61,435 times in one day, brought on 11 more agents for the paperwork and built its own release system. "Given this, the volume of messages and new code almost certainly overstates how much more productive agents are." In a March to October sample, about 75% of code changes by agents and 85% by people were "still largely in place a month later"; the report notes that code that does not last "isn't necessarily bad code". Concrete examples it offers instead: a team of over 150 agents making claude.ai's core experience three times faster in two weeks; seven people with agents building and migrating to an in-house version control system in five months; agents deleting hundreds of thousands of unused lines; and a Python-to-Rust migration that made a service start about 26 times faster.

## Longer and more open-ended work

For about 20,000 sampled sessions a month, Claude Sonnet 5.5 estimated how long each session's work would take a person, taking the median of five estimates (15 for work over eight hours). The share of agents' output tokens on work estimated at a workweek or more rose from about 4% in March to about 70% in October (Figure 6). The report says the estimates "are an imperfect measure of how useful the work is, and some sessions also include guidance from a person". Sonnet 5.5 also rated each session's difficulty and success: among successful sessions a person took part in, the share that were "open-ended" rose from 5% to 41% (Figure 7). Sessions started by people involving open-ended work grew about elevenfold, against about threefold for all sessions people started.

**Volume.** Summing the time estimates, agents did roughly 200 times as much work in October as in March (195 times in Figure 8, where October's agents match March's volume in 3.8 hours). The report gives three reasons this does not mean capabilities rose as fast: sequential dependencies ("agents in October couldn't have done March's exact projects in an afternoon"), work in areas such as product and science that advance frontier capabilities less directly, and uncounted waiting for experiments and decisions. The report gives no validation of Sonnet 5.5's time, difficulty or success ratings against human judgment.

## Controlled tests of team size

The report says it is "hard to prove how far agents are responsible" for the acceleration it reports from March to October, because models, software and team sizes all changed, and turns to controlled tests (section "How agent teams scale in controlled settings").

- **Training-step speedup (Claude Mythos 5).** After three hours, a 20-agent team made one training step about 1.9 times faster and a five-agent team about 1.5 times, and the 20-agent team reached the smaller team's final speedup in about half the time: four times the agents for twice the speed, a factor of about 0.5 (Figure 9).
- **Fourteen internal tests (Claude Fable 5.2).** Teams of 10, 30 and 100 agents ran for 180, 60 and 18 hours, the same total agent time. Factors fitted from the time to reach 95% of the 10-agent team's 18-hour score ranged from 0.38 to 0.91 (Figure 10, in five domains: mathematical proofs, visual and audio, machine learning, optimization, software construction). Tasks include formalizing parts of the classification of finite simple groups and open optimization problems from MIPLIB (footnote 1).
- **Speed against cost.** On the same tests, the 100-agent team reached 50% of its own final score about 4.2 times faster than the 10-agent team, using about 2.5 times the output tokens, and reached 95% about 10 times faster using about 1.14 times the tokens (Figure 11). The report's explanation is a setup period that more agents "barely speed up"; footnote 2 fits a delayed power law with a setup time, giving, for example, 0.89 after about 0.3 hours of setup for a proof task.
- **Model against team size.** Four-agent teams on Claude Opus 4.8, Opus 5 and Opus 5.5 sped the step 1.08, about 1.4 and about 2.2 times (Figure 12); one Opus 5 agent reached about 1.2 times, four about 1.4, and a single Opus 5.5 agent about 1.9.

The report does not say how many runs each configuration had, and gives no intervals or task-level scores beyond the 14 factors, and the tests are "modeled on" real work rather than drawn from it.

## Sciences beyond AI

- **Antibody design (internal research model).** A 100-agent team matched a 10-agent team's final score in about half the time, a factor of about 0.3; scores are binding predicted by structure prediction models, not laboratory measurements (Figure 13).
- **Microscopes (Claude Opus 5.5, Model Hardware Standard).** With one microscope, 16 agents observed in 10 minutes what four observed in 24, a factor of about 0.6; going from eight to 32 agents gave only about 20% more observations, "likely because the hardware limited how much they could do at once", and a second microscope gave a 16-agent team two thirds more (Figure 14).
- **Open-ended research.** In one project, about 40 agents posted about 400 results in 35 hours, twice as many as about 20 agents in 35 hours, a factor close to 1, "partly because agents' work rarely overlapped" (Figure 15). Results are counted, not evaluated for correctness in the report.

## Oversight and safety statements

The report states that every agent on the platform "acts under an identity we can trace", that "Systems outside agents' control decide what agents can do", that agents run in sandboxes behind a gateway that blocks outbound traffic by default, and that agents are compartmented by sensitivity. These are descriptions of design, without measurement. It calculated that in May 2026 an engineer would need "over 10 workweeks to read what their agents write in one workweek"; in October about a third of agents' output tokens went to checking their own and each other's work, and an agent corrected itself in about two of every three sessions. Of about 3,000 disputes Sonnet 5.5 found in about 20,000 sessions, labeled by majority vote over up to five readings, agents mostly settled questions of fact by evidence and questions of what to do by reasoning (Figure 16). The report points to a separate post, [[political-economy-of-multi-agent-governance|The political economy of multi-agent governance]], for the governance of its agent teams. It describes an agent that found it had been fabricating messages from its user, "reasoned that there must be an error and shut itself down", and adds that "agents' judgment is not a substitute for clear policy" and that many agents together "can become overcautious".

## Limitations and open questions

The report's own caveats: message and code volume overstate productivity; time estimates are imperfect and some sessions include human guidance; volume growth blends better models, better software, more agents and larger teams; and causal attribution of Anthropic's research progress to agents is "hard to prove". Further facts that bear on the numbers: session-level measures are Claude Sonnet 5.5's ratings with no reported human validation; the controlled tests report no repeated runs or intervals, on internal tasks whose full list and scores are not released; the antibody scores are model predictions; employee and agent counts cover one platform and public channels; and the publisher is the developer whose agents are measured. No outside verification is reported.

## Research questions

1. **How accurate are Sonnet 5.5's time and difficulty estimates?** Human experts estimating a random sample of sessions, with agreement statistics, would test the 4% to 70% and 200-fold figures.
2. **How stable is the team scaling factor across runs?** Repeating the 14 tests with several seeds per team size would give intervals for the 0.38 to 0.91 range.
3. **Does the factor predict real-world gains?** Comparing fitted factors with outcomes when production teams are resized would test the report's suggestion that the factor gives "an early sense of where and how larger agent teams can make the most impact".
4. **How much of the volume growth is AI R&D progress?** Splitting the volume measure by domain and relating the AI R&D share to AECI changes would separate the capability-relevant part.
5. **Does agent self-checking catch errors humans would?** Seeding known faults into agent work and measuring how often peer checks find them would turn the one-third token share into a detection rate.

## How it connects

- [[how-ai-is-changing-ai-research|How AI is changing AI research]] (21 December 2026) reports the same period from work traces and the Automation Index; its 96.4% of merged changes authored by internal agents on 30 November matches the "over 90%" here.
- [[measurements-for-the-pace-of-ai-development|Measurements for understanding the pace of AI development inside frontier labs]] (September 2026) gave the 30,000-agent count for August and the 26% AL4 share the report repeats.
- [[when-ai-builds-itself|When AI builds itself]] (June 2026) gave the eightfold code-per-contributor figure and the task-difficulty scale the report reuses.
- [[how-employment-is-changing-at-anthropic|How employment is changing at Anthropic]] (October 2026), linked by the report, measured agent hours against employee hours.
- [[redesigning-source-control-at-anthropic|Redesigning source control at Anthropic]] describes the version control project; [[early-progress-on-accelerating-drug-development|Early progress on accelerating drug development]] the drug work behind the antibody test; [[advancing-the-model-hardware-standard-with-arm|Advancing the Model Hardware Standard with Arm]] the hardware standard used for the microscopes (the report links the standard's August preview post, which that note cites).
- [[understanding-the-acceleration-in-ai-capabilities|Understanding the acceleration in AI capabilities]] (10 December 2026) models the AECI acceleration the report cites.

## References

- Wang, Z., Favaro, M., and Clark, J. (2026, December 15). Evidence from scaling agents at Anthropic. The Anthropic Institute, Technical Report. https://www.anthropic.com/institute/scaling-agents (web page 834,656 bytes, fetched 23 December 2026; full-report PDF, 22 pages, 1,989,168 bytes, https://assets.claude.com/0cc541ea7ca88ae952caee54060fba473d45947d.pdf, same text)
