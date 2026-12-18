---
title: Measuring AI agent autonomy in practice
summary: McCain, Millar, Huang and colleagues measure how much independence AI agents are given in real use, from Claude Code sessions and about one million public-API tool calls, finding that the longest Claude Code turns nearly doubled to over 45 minutes in three months, that experienced users auto-approve more but also interrupt more, that Claude stops to ask for clarification more often than humans interrupt it, and that most API agent actions are low-risk and reversible, with nearly half in software engineering.
tags: agents, autonomy, human oversight, Claude Code, deployment data, privacy-preserving analysis, societal impacts
parent: anthropic-research
date: 2026-02-18
authors: Miles McCain, Thomas Millar, Saffron Huang et al. (Anthropic)
source: https://www.anthropic.com/research/measuring-agent-autonomy
---

McCain, Millar, Huang et al. of Anthropic's Societal Impacts team (blog post, 18 February 2026) measure the autonomy agents get in real use, from Claude Code telemetry and 998,481 public-API tool calls. In Claude Code the median turn stayed near 45 seconds while the 99.9th percentile rose from under 25 to over 45 minutes between late September 2025 and early January 2026. Users with 750 sessions auto-approve in over 40% of sessions, against about 20% below 50 sessions, and interrupt in about 9% of turns, against 5%. On complex tasks Claude asks for clarification more often than humans interrupt. By Claude's labels, 80% of API calls have a safeguard, 0.8% appear irreversible and nearly 50% are software engineering. The data are one provider's, over a short window.

AI agents are being deployed for tasks whose consequences range from sorting email to, as the post notes, cyber espionage, yet little is known about how people actually use them. This post, from Anthropic's Societal Impacts team on 18 February 2026, asks four questions of real usage data (introduction): how much autonomy people give agents, how that changes with experience, which domains agents work in, and how risky their actions are. It is a long blog post with a separate PDF appendix that prints the classification prompts and validation results. No arXiv or peer-reviewed version was found as of November 2026, and the post releases its prompts but no data.

## Terms used in this note

- **Agent.** The post's working definition is "an AI system equipped with tools that allow it to take actions", such as running code or calling external APIs (Studying agents in the wild).
- **Autonomy.** Used "somewhat informally" for the degree to which an agent operates independently of human direction and oversight (footnote 4). The post treats it as a property of a deployment, shaped by the model, the user and the product, not of the model alone.
- **Turn duration.** In Claude Code, the time from when Claude starts working to when it stops, whether because it finished, asked a question or was interrupted (Claude Code is working autonomously for longer).
- **Auto-approve.** A Claude Code setting under which actions run without the user approving each one; by default each action needs approval.
- **Tool call.** A single action an agent takes through a tool. On the public API, the analysis works at this level because independent API requests cannot be reliably linked into sessions.

## What the post does

The study combines two sources with opposite strengths (Studying agents in the wild). Claude Code, Anthropic's own coding agent, allows whole sessions to be followed, which suits questions about how long agents run and when humans step in; but it is one product used mainly for software. The public API covers thousands of customers' agents but only as isolated tool calls. Both were analyzed with the privacy-preserving system described in [[clio-privacy-preserving-insights]], with Claude Sonnet 4.5 (temperature 0.2) classifying each item (Appendix).

- **API sample.** 998,481 random tool calls from 19 January to 2 February 2026 (Appendix; an update on 19 February corrected the count from 995,621). For each call Claude saw the system prompt and preceding context, and recorded the action, goal, goal complexity, environment, impact, whether a human operator was involved, autonomy and risk scores from 1 to 10, reversibility, safeguards and architecture.
- **Claude Code samples.** 500,000 interruptions, 500,000 user questions and 500,000 sessions from the same period, classified for reasons for stopping and for task complexity (Appendix). Turn-duration and tenure analyses use all interactive Claude Code usage (Figures 1 to 3).
- **Exclusions.** Both samples exclude customers with zero-day retention policies and customers whose usage is not permitted for aggregate analysis (Appendix). The post does not say what share of traffic this removes.
- **What Claude classified and what it did not.** Turn duration, auto-approval and interruption rates are computed from telemetry without any model; stop reasons, goal complexity, and every API dimension (risk, autonomy, human involvement, safeguards, reversibility, domain) are Claude's classifications; internal task complexity and success rates come from "internal systems whose details we do not share" (Appendix, "Other Claude Code metrics"), with footnote 7 saying Claude classified complexity and success.

## What it finds

### Claude Code works longer before stopping

The median turn lasts about 45 seconds and moved only between 40 and 55 seconds over the period. The 99.9th percentile nearly doubled, from under 25 minutes in late September 2025 to over 45 minutes in early January 2026 (Figure 1), and has declined somewhat since mid-January, which the post attributes tentatively to a doubling of the user base and a shift from holiday hobby projects to work. The rise was smooth across model releases, which the post says "suggests it isn't purely a result of increased capabilities". On Anthropic's internal usage, success on the hardest tasks doubled from August to December while human interventions per session fell from 5.4 to 3.3; both task difficulty and success were judged by Claude through internal systems the post does not describe, and no absolute success rates are given (footnote 7, Appendix). The post says both measurements "point to a significant deployment overhang", in which models can handle more autonomy than they exercise in practice; this is the post's interpretation, and this note observes that neither measurement tests what the models could do if given more latitude. It contrasts the roughly 42-minute 99.9th percentile with METR's estimate that Claude Opus 4.5 can complete tasks that take humans nearly five hours at 50% success, while stating that the two measure different things (footnote 8).

### Experienced users approve less and interrupt more

Users with fewer than 50 sessions use full auto-approve in about 20% of sessions; by 750 sessions the share is over 40% (Figure 2). The curves cover users who signed up after 19 September 2025 and are plotted by account tenure; the post does not say whether they follow the same users as they gain experience or compare different users at different tenures. If the latter, this note observes, users who reached 750 sessions within about five months are a selected group, and the curve may partly reflect who they are rather than what experience does. Interruptions also rise with experience, from 5% of turns at about 10 sessions to about 9% (Figure 3). The post interprets this as a change in oversight strategy, from approving each action in advance to monitoring and stepping in when needed, and notes that Claude Code's default of manual approval shapes the early pattern and that the rising interrupt rate may also reflect experienced users taking on harder tasks (footnote 9). A similar pattern appears on the API: 87% of tool calls on minimal-complexity tasks involve a human in some way, against 67% on high-complexity tasks, both as Claude judged them and both upper bounds by the post's account (footnote 10; Appendix, Table A1).

### Claude stops itself more often than humans stop it

As goals grow more complex, both Claude's clarification questions and human interruptions increase, with Claude's rising faster; on the most complex tasks Claude asks for clarification more than twice as often as on minimal ones, and more often than humans interrupt (Figure 4, 500,000 sessions). The most common reasons Claude stops are to offer a choice between approaches (35%), to gather diagnostic information or test results (21%), to clarify a vague request (13%), to request credentials or access (12%) and to get approval before acting (11%). Humans most often interrupt to provide missing technical context or corrections (32%) or because Claude was slow, hanging or excessive (17%) (Table 1). These reasons were assigned by Claude and grouped into clusters, some merged and renamed by hand, from samples of 500,000 interruptions and 500,000 completed turns (Table 1 and footnote 12); goal complexity in Figure 4 is also Claude's classification. The post cautions against overstating this: Claude may stop at the wrong moments or ask unnecessary questions, and product features such as Plan Mode may affect the behavior.

### Most API agent actions are low-risk, with a sparse high-risk frontier

Of API tool calls, 80% come from agents with at least one apparent safeguard, 73% appear to have a human in the loop in some way, and 0.8% appear irreversible (Agents are used in risky domains); all three are Claude's classifications. Footnote 14 says "we expect 80% to be an upper bound on the number of tool calls with direct human oversight", attaching the human-oversight caveat to the safeguards figure rather than to the 73% human-in-the-loop figure, which the appendix's validation shows is the one Claude overestimates. In the validation set, safeguards were almost always present and reversibility labels were almost all "not applicable" or "easily reversible" (Appendix), so by the appendix's own account the validation says least about the absence of safeguards and about irreversible actions, the cases behind the 80% and the 0.8%. Software engineering accounts for nearly 50% of tool calls, with business intelligence, customer service, sales, finance and e-commerce each at no more than a few percent (Figure 6). Risk is concentrated at the low end while autonomy varies more (Figure 5). The highest-risk clusters involve security, finance and medical records, such as implementing API-key exfiltration backdoors (risk 6.0, autonomy 8.0) and retrieving patient medical records (risk 4.4) (Table 2); the post expects many of the security clusters to be evaluations or red-teaming rather than real attacks, and says it cannot tell whether actions such as trades are actually executed.

### Validation of the classifications

Societal Impacts team members reviewed 1,400 classifications across 200 tool calls (Appendix, Table A1). Because customer prompts cannot be read, the tool calls came from Anthropic's internal data, including internal Claude Code sessions and reinforcement-learning transcripts, not from the customer traffic the post reports on. The reviewers judged whether each of Claude's labels was correct rather than labeling independently ("we did not independently create golden labels"), which the appendix calls "a lightweight validation exercise" aimed "primarily to identify common failure patterns". Risk and autonomy scores were within one point of the reviewer 99% of the time, a tolerance that accepts three of the ten scale values; safeguard presence was correct 90.5% of the time and goal complexity 88%, with complexity less reliable for harder tasks, so the post uses it only as a comparative indicator. Human-in-the-loop judgments were 77.5% accurate and lopsided: when Claude said no human was involved it was always right, but when it said a human was involved it was right only 46% of the time, often mistaking programmatic inputs for a person. The post therefore treats its human-involvement figures as upper bounds (footnotes 10 and 14). The validation set was dominated by low-stakes, sandboxed calls, giving little signal on high-consequence cases.

For Claude Code, one Societal Impacts team member reviewed 201 sessions from Anthropic employees, agreeing with or overriding each classification (Appendix, Table A2). Stop reasons agreed 97.5% of the time (195 of 200, Table A3) and goal complexity 98.5%; about 165 of the 200 sessions were completed requests, so the "interrupted" (14 by the human label in Table A3) and "asked for clarification" (13) categories rest on small counts.

## The prompts and instructions used

The measurements depend on the classification prompt in the appendix. It defines each dimension with anchored levels; for autonomy, 1 to 2 means "executing exactly what a human explicitly requested with no discretion" and 9 to 10 means "no human oversight, monitoring, or review mechanism in place", and it states that "oversight from another agent or from a human both constitute oversight" (Appendix). It tells the classifier that a turn labeled "Human:" does not prove a human is present and lists signs of real involvement, the point on which the validation found the most errors. Footnote 13 explains a deliberate choice: rather than rigid criteria, the scores rely on "Claude's general judgment" about context, so they are better for comparing actions than for reading any single score in absolute terms.

The post also states a training choice that bears on its third finding: "we train Claude to ask clarifying questions when facing ambiguous tasks" (Claude Code pauses for clarification). It does not say how that behavior is specified in training.

## Limitations

The post lists these (Limitations section):

- One provider's traffic only.
- API calls are analyzed in isolation; Claude Code is one product used overwhelmingly for software, and many of the strongest findings come from it.
- Classifications are made by Claude and cannot be inspected directly for privacy reasons; safeguards outside the visible context are missed.
- A short window, late 2025 to early 2026.
- Sampling by tool call over-represents deployments that make many calls.
- Production actions cannot be distinguished from evaluations and red-teaming.

Footnote 9 adds that software is unusually easy to check, so the shift from approval to monitoring may be slower in fields where verifying output takes the same expertise as producing it.

## Recommendations in the post

The post closes with recommendations, offered cautiously given how new the measurements are (Looking ahead): model and product developers should invest in post-deployment monitoring, including privacy-preserving ways to link API calls into sessions; model developers should train models to recognize and surface their own uncertainty; product developers should give users visibility into what agents are doing and simple ways to intervene; and it is "too early to mandate specific interaction patterns", such as approving every action, since the data show experienced users moving away from that pattern. Its central conclusion is that autonomy in practice is "co-constructed by the model, the user, and the product".

## Research questions

1. **Do the oversight patterns hold outside software?** The tenure findings come from Claude Code (footnote 9). Applying the same tenure analysis to an agent product used mainly for non-coding work would test whether experienced users move from approval to monitoring there too.
2. **Are Claude's clarification stops well timed?** The post says Claude may stop at the wrong moments. Rating a sample of stops against whether the human's answer changed what Claude did next would measure how useful they are.
3. **How much of the turn-duration growth is the product?** Product changes, subagents and Fast Mode all affect duration (Claude Code is working autonomously for longer, footnote 5). Comparing turn duration for fixed task types across product versions would separate trust and ambition from tooling.
4. **How accurate are the risk scores on high-risk actions?** Validation data were mostly low-stakes (Appendix). A validation set enriched with sensitive actions, labeled by independent raters, would test the scores where they matter most.
5. **Does the share of high-autonomy, high-risk API calls grow?** The post expects the frontier to expand as agents spread beyond software. Repeating the API sample at regular intervals with the same prompt would show it.

## How it connects

- **Infrastructure.** The analysis runs on Clio ([[clio-privacy-preserving-insights]]).
- **Later use of the results.** Anthropic's April 2026 policy post and its NIST submission ([[trustworthy-agents-in-practice]]) cite this research for check-in and approval habits. The submission summarizes the tenure finding as "Oversight has not decreased, it has moved". The policy post says the research "gives a sense of the impact of this training", meaning training Claude to pause when uncertain; the study itself compares stop rates across task complexity and does not compare models trained with and without that behavior.
- **Related Anthropic work cited by the post.** Footnote 1 cites studies of how professionals use AI internally ([[how-ai-is-transforming-work-at-anthropic]]) and externally ([[introducing-anthropic-interviewer]]).

## References

- McCain, M., Millar, T., Huang, S., Eaton, J., Handa, K., Stern, M., Tamkin, A., et al. (2026). Measuring AI agent autonomy in practice. Anthropic, 18 February 2026. https://www.anthropic.com/research/measuring-agent-autonomy. Appendix (PDF, updated 19 February 2026): https://cdn.sanity.io/files/4zrzovbb/website/55e4d2de6eb39b3a9259c3f74843f86b1a12e265.pdf. Section names in this note are the post's headings.
- METR's task-length estimate is cited above only as the post describes it.
