---
title: Anthropic Economic Index report: Learning curves
summary: The fifth Anthropic Economic Index report, on Claude usage in February 2026, finds Claude.ai use more diverse and slightly lower in task value than in November 2025, shows that users choose Opus more often for higher-wage tasks, and finds that users who signed up at least six months earlier have more successful conversations, by about 3 to 5 percentage points depending on controls, which the authors read as consistent with learning-by-doing while noting selection and survivorship as alternatives.
tags: economics, anthropic economic index, AI adoption, model selection, learning by doing
parent: anthropic-research
date: 2026-03-24
authors: Maxim Massenkoff, Eva Lyubich, Peter McCrory, et al. (Anthropic)
source: https://www.anthropic.com/research/economic-index-march-2026-report
---

Massenkoff, Lyubich, McCrory and colleagues (Anthropic, 24 March 2026, not peer reviewed) analyze a million Claude.ai conversations and a million API records from 5 to 12 February 2026. Claude.ai use grew more diverse: the ten most common tasks fell from 24% to 19% of conversations, and average task value from $49.3 to $47.9 an hour (Chapter 1). Each $10 of hourly task value adds 1.5 percentage points of Opus share among paid Claude.ai users and 2.8 on the API (Figure 2.2). Users who signed up six or more months earlier succeed more often by Claude's judgment (73.1% against 66.7%), a gap of about 3 to 5 points with task, model and country controls (Figure 2.4). The authors read this as consistent with learning-by-doing, with selection and survivorship as alternatives.

If using AI well is a skill, people who have used it longer should get more out of it, and the benefits of early adoption could compound. The Anthropic Economic Index report published on 24 March 2026, subtitled "Learning curves," looks for evidence of this in Claude usage data. Its lead authors are Maxim Massenkoff, Eva Lyubich and Peter McCrory, with Ruth Appel and Ryan Heller. The report has two chapters: the first updates the index's standard measures, and the second studies how users choose between models and how their usage differs with tenure on the platform. It builds on the "economic primitives" framework of the previous report, published in January 2026 with November 2025 data ([[anthropic-economic-index-report-economic-primitives|Anthropic Economic Index report: Economic primitives]]).

This note follows the 20-page PDF and its separate 6-page appendix of methods and definitions (dated 24 March 2026; a 23 March copy differs only in wording); the web page has the same text.

## Data and measures

The sample covers 5 to 12 February 2026, three months after the release of Claude Opus 4.5 and coinciding with the release of Claude Opus 4.6 (Introduction). As in earlier reports, Anthropic samples 1 million conversations from Claude.ai (Free, Pro and Max plans), its consumer product, and 1 million records from its first-party (1P) API, the developer interface, which includes Claude Code traffic, and classifies them with its privacy-preserving analysis system, so that behavior is described in aggregate without exposing individual transcripts ("Diversification of use cases in Claude.ai"; appendix, "Methodology"). Each API record is a single prompt and response, sometimes from the middle of a longer session. The listed plans do not include Claude.ai's Team or Enterprise plans, and the 1P API excludes third-party platforms such as Amazon Bedrock and Google Cloud Vertex (footnote 1). The classification is done by Claude; this report does not name the classifying model or report any check of the classifiers against human coding.

Conversations are mapped to tasks in **O\*NET**, the US occupational task database, and described by **primitives**, measures introduced in the previous report. Those used here include the use case (work, personal or coursework), the collaboration mode, AI autonomy on a 1 to 5 scale, the years of education needed to understand the human's prompt, estimated task time with and without AI, and task success, which is Claude's own assessment of whether a conversation succeeded ("Experience effects"), in answer to the Yes/No question "Did the Assistant complete the task provided by the User successfully?" (appendix, Table A.1). Five interaction types are grouped into **automation** (directive and feedback loop) and **augmentation** (task iteration, validation and learning) (Figure 1.3). The value of a task is the average hourly wage of US workers who do it, from May 2024 BLS wage data (footnote 6).

## Chapter 1: what changed since November 2025

### Claude.ai use became more diverse

The ten most common O\*NET tasks fell from 24% of Claude.ai conversations in November 2025 to 19% in February 2026 (Figure 1.1 and text). The report gives two reasons. Coding work is moving from Claude.ai to the API, where Claude Code splits it into many small calls labeled as distinct tasks, so API concentration stayed roughly flat despite more coding. And the mix of use changed: coursework fell from 19% to 12% of conversations and personal use rose from 35% to 42% (Figure 1.2 and text), partly because students in some countries were on break (the coursework drop was 5 percentage points where school was in session and 12 points where it was not, footnote 4) and partly because sign-ups rising from around February brought more casual users; footnote 11 notes that the sampling period overlapped Anthropic's Super Bowl advertisements, "which brought many first-time users." Computer and Mathematical tasks accounted for 35% of Claude.ai conversations; this figure uses the 2019 O\*NET occupation codes, where earlier reports used the 2010 codes (footnote 3), so it is not directly comparable with earlier reports' figures.

Almost all tasks in the sample had appeared in earlier samples. The report's previous estimate that 49% of jobs have seen at least a quarter of their O\*NET tasks appear in Claude usage barely changed. This is a cumulative count over all samples since January 2025, Claude.ai and API together; 24% of occupations reach half their tasks and 7% three quarters (appendix, Figure A.2). It measures which tasks appear in conversations, not how much of those jobs' work is done with Claude.

### Collaboration, task value and complexity

Augmentation on Claude.ai rose slightly, from 52% to 53%, driven by small increases in validation and learning, while automation in API data fell from 75% to 68% (Figure 1.3; appendix Figure A.3). These shares are Claude's classifications of each conversation's interaction pattern. Since August 2025 the share of Computer and Mathematical tasks has risen by 14% in the API and fallen by 18% in Claude.ai, relative changes in each platform's share (appendix, Figure A.1, which recodes all reports to the 2019 codes); the report links this to its labor-market report's expectation that migration to the API "may signal more imminent transformation of work for the associated jobs." Management tasks on Claude.ai rose from 3% to 5% of traffic.

The average value of Claude.ai tasks fell slightly, from $49.3 to $47.9 per hour, mainly because of more simple factual questions (sports results, weather) and less coding (Figure 1.4 and text). The figure marks the US average hourly wage at $37.3, below both platforms. Several primitives point the same way (Table 1.1 and text): the education level of prompts fell from about 12.2 to 11.9 years, users granted slightly more autonomy to the AI, and the estimated time for a human to do the task alone fell by about 2 minutes. One moved the other way: tasks were judged slightly less possible for a human without AI. The table note says all differences are statistically significant at p < 0.001, except human-only time at p < 0.05.

### Emerging API workflows

Two API workflows at least doubled their share since November ("Emergent automation patterns"): business sales and outreach automation (lead research, data enrichment, cold-email drafting) and automated trading and market operations. The filter required tasks seen at least 300 times with at least twofold growth (footnote 7).

### Geography

Within the United States, per-capita usage continued to converge, more slowly than before (Figure 1.5 and text). The share of population-adjusted usage going to the top five states fell from 30% to 24% between August 2025 and February 2026, and the state Gini coefficient fell from 0.37 to 0.29 over that period. At the current pace the report estimates states would reach roughly equal per-capita usage in 5 to 9 years, rather than the 2 to 5 years estimated earlier. Across countries the pattern reversed: the Gini rose from 0.48 in August to 0.50 in February, and the top 20 countries' share of population-adjusted usage rose from 45% to 48%.

## Chapter 2: learning to use AI

### Users choose Opus for higher-value tasks

Claude comes in three model classes, Haiku, Sonnet and Opus, with Opus the most capable and most expensive per token. Among paid Claude.ai accounts, which can use all three, 51% of usage is Opus overall, 55% for Computer and Mathematical tasks and 45% for Educational tasks (Figure 2.1 and caption). By occupation, 34% of Software Developer tasks use Opus against 12% of Tutor tasks (text before Figure 2.2). Each additional $10 of hourly task value goes with a 1.5 percentage point higher Opus share on Claude.ai and 2.8 points in API traffic, about twice as steep (Figure 2.2 and text). The report offers several explanations without choosing among them: technical users may notice the difference and switch from Sonnet, the default; cost-conscious users may save Opus for hard tasks; educational tasks may be easy enough for Sonnet; and programmatic users may have more reason to switch models.

### How high-tenure users differ

The report defines **high-tenure** users as those who signed up at least six months before the data pull, and everyone else as low-tenure; footnote 10 says the results are similar under other definitions, without showing them. The low-tenure group therefore includes the first-time users drawn in by the advertising during the sample week (footnote 11). Table 2.1 compares the two groups; the report does not say whether it covers Claude.ai, the API or both, though the use-case shares are close to Claude.ai's. High-tenure users make markedly less use of the directive mode (about 9 percentage points less) and more of task iteration and learning, are 7 percentage points more likely to be using Claude for work, use it less for personal matters, and bring prompts requiring more education (text before Table 2.1). Their usage is also slightly less concentrated: the top 10 O\*NET tasks are 20.7% of their usage against 22.2%. Their task success rate is 73.1% against 66.7% (Table 2.1).

The summary at the start of the report expresses some of these as relative differences: high-tenure users have "10% fewer personal conversations," a "6% higher education level" in their inputs, and "a 10% higher success rate" ("Learning curves" summary). The table reports the same comparisons in percentage points or percentages of the low-tenure value.

Binned by days since sign-up, the education level of prompts rises by almost one year for each additional year of use, and personal use falls from 44% for the newest users to 38% for those who signed up a year earlier (Figure 2.3 and text). The "almost one year" is the slope of a fitted line; the binned points rise from about 11.5 to about 12.5 years over the first year and then level off up to 18 months, where the plot ends (read from Figure 2.3, which prints no values). Request clusters with the highest average tenure include AI research, git operations, revising manuscripts and startup fundraising; those with the lowest include writing haikus, checking sports scores and suggesting food for a party.

### Tenure and success with controls

The central test regresses conversation success on the high-tenure indicator, using conversation-level data under the same privacy thresholds (footnote 9), with increasingly strict controls (Figure 2.4 and text):

1. With no controls, high-tenure users are about 5 percentage points more likely to have a successful conversation (about 4.7, with a 95% interval of roughly 4.5 to 4.9).
2. Adding fixed effects for O\*NET task and request cluster, which compares users within the same narrowly defined task (the report's example is a cluster for corporate financial analysis and valuation), brings the estimate closer to 3 points (about 3.1, roughly 2.7 to 3.5).
3. Adding fixed effects for model, use case and country (the text also mentions language) raises it slightly, to about 4 points (about 3.8, roughly 3.4 to 4.2).

The values in parentheses are read from Figure 2.4, which prints no numbers. The report gives no sample size for the regressions and does not say how the intervals were computed; the appendix says fixed-effect groups that fail the privacy thresholds are dropped before estimation. The outcome is Claude's own success judgment, and the regressions are associations: none of the three specifications compares the same user at different tenures. A fixed effect adds an indicator variable for each group, so the tenure coefficient is estimated within a task, model or country; [[multiple-linear-regression]] explains indicator variables and what holding the other inputs constant means.

The report concludes that high-tenure users' greater success "is not due to simple factors like language or the task being performed," and offers as "One intriguing potential explanation" that they have learned to get what they want from AI. Its summary goes further, calling the association one "that is not explained by their task selection, country of origin, or other factors." On the report's own numbers, task fixed effects remove about a third of the raw difference (from about 4.7 to about 3.1 points), so task choice accounts for part of the gap but not all of it (this note's arithmetic from values read from Figure 2.4).

## How the authors interpret it

The Discussion reads the tenure results as consistent with **learning-by-doing**, and notes that they push back against a hypothesis the authors made the previous year, that automated use may be more typical of experienced, sophisticated users: instead, the most experienced users iterate with Claude more. It also states the alternatives plainly. High-tenure users are self-selected and may differ in stable ways, for example by being programmers who adopted early; and there is survivorship bias, since people who signed up a year ago and stopped using Claude are not observed ("Learning curves"). The report says its controlled regressions rule out simple versions of this confounding, such as different task choice, and that future data will allow cohort and survivorship effects to be separated more cleanly.

The report connects this to **skill-biased technological change**, the idea that some innovations raise wages for high-skill workers while depressing them for others. It suggests that early adopters with high-skill tasks having more successful interactions is one channel through which such change "may already be unfolding," and that the same users may be both the most exposed to disruption and the most helped by AI in the current augmentative phase (Discussion).

## Limitations and open questions

- **Success is the model's own judgment.** The outcome is Claude's Yes/No assessment of whether a conversation succeeded, not an external measure, and this report gives no agreement figures against human raters. The previous report describes its validation of the classifiers as checks of "directional accuracy" ([[anthropic-economic-index-report-economic-primitives|Economic primitives]]). If high-tenure users write prompts whose success is easier for a model to judge, the classifier could produce part of the gap.
- **Comparisons over time.** The Chapter 1 trends compare samples one week long, classified by Claude, and partly across a change of O\*NET coding from the 2010 to the 2019 codes (footnote 3). This report does not name the classifier model, so whether it changed since November is not stated.
- **Released data.** The Hugging Face release for this report contains the aggregated task and primitive tables; it has no tenure or model-choice fields, so the Chapter 2 results cannot be checked from released data.
- **Tenure is not randomly assigned.** The authors name selection and survivorship; the fixed-effects design addresses task choice but not unobserved user differences such as profession or prior skill.
- **One week of data.** The sample covers 5 to 12 February 2026, a period the report notes was affected by school breaks and advertising-driven sign-ups.
- **Raw estimates differ by data source.** Table 2.1 shows a 6.4-point raw difference in success rates in the aggregated data, while the conversation-level regression's raw estimate is about 5 points; the report does not discuss the difference, which may reflect the different data used for the regressions, including the cells dropped for privacy before estimation (appendix, "Methodology").

## Research questions

1. **Does individual users' success rise over time?** The report compares cohorts at one moment. Following the same users across report periods, which would separate learning from selection, would show whether success grows with experience for a given person.
2. **What do high-tenure users do differently in their prompts?** The report points to iteration and learning modes. Comparing prompt features (context given, follow-up corrections, stated success criteria) within the same task cluster across tenure groups would identify candidate skills.
3. **Does Claude's self-assessed success agree with human or task-based judgments?** Validating the success classifier on a sample with independent ratings, separately for high- and low-tenure users, would show whether the tenure gap is a measurement artifact.
4. **Can short training reproduce the tenure gap?** If the gap reflects learnable skill, giving new users brief guidance and measuring their success against a control group would test it.
5. **Does Opus selection track task difficulty or task wage?** Value is measured by occupational wage. Relating model choice to an independent difficulty measure within the same occupation would show which drives it.
6. **Does cross-country concentration keep rising?** The country Gini rose from 0.48 to 0.50 while US states converged. Repeating the Lorenz analysis in later reports would show whether the two trends persist.

## How it connects

- [[anthropic-economic-index-report-economic-primitives|Anthropic Economic Index report: Economic primitives]] is the previous report, which introduced the primitives used here and the task-success measure; this report also says its tenure findings mirror that report's observation that early adopters in lower-income countries often have complex, technical use cases.
- [[labor-market-impacts-of-ai|Labor market impacts of AI]] is cited for the expectation that coding's migration to the API may signal faster change in the associated jobs, and for the point that early adopters may be the most exposed to disruption.
- The privacy-preserving analysis system is Clio ([[clio-privacy-preserving-insights|Clio: A system for privacy-preserving insights into real-world AI use]]), linked from the report.

## References

- Massenkoff, M., Lyubich, E., McCrory, P., Appel, R., and Heller, R. (2026, March 24). *Anthropic Economic Index report: Learning curves*. Anthropic. https://www.anthropic.com/research/economic-index-march-2026-report. PDF: https://cdn.sanity.io/files/4zrzovbb/website/4053bf3440c0c85b8852052770c5b4cf882689c3.pdf. Footnote numbers in this note follow the web page, which numbers them consecutively; the PDF restarts the numbering in each chapter.
- Anthropic. (2026, March). Appendix to "Anthropic Economic Index report: Learning curves." https://cdn.sanity.io/files/4zrzovbb/website/a3cdcd9e67c3c4c51440429dd016cacba514b35b.pdf
- Data: https://huggingface.co/datasets/Anthropic/EconomicIndex, folder `release_2026_03_24` (PDF, Data availability).
