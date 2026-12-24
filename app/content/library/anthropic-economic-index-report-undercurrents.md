---
title: Anthropic Economic Index report: Undercurrents
summary: The Anthropic Economic Index report of December 2026 compares US productivity, unemployment and pay across industries and occupations grouped by a Claude-usage measure of AI exposure; it finds faster labor productivity growth since 2025 in the most exposed industries (which it does not attribute wholly to AI, settling on 0.3 to 1 percentage point a year of added growth), no visible change in unemployment or pay by exposure, falling enrollment in computing majors, and, among about 650 survey respondents interviewed in April and October 2026, a rise from 36% to 44% in the share of their tasks they say AI could do alone; its companion data release restarts the Index as a monthly series classified by one model, to be treated as a fresh baseline.
tags: economics, anthropic economic index, labor market, productivity, surveys, usage data, difference-in-differences
parent: anthropic-research
date: 2026-12-15
authors: Russell Legate-Yang, Eva Lyubich, Ryan Heller, Maxim Massenkoff, Peter McCrory (Anthropic)
source: https://www.anthropic.com/research/economic-index-december-2026-report
---

Anthropic's Economics team's Economic Index report "Undercurrents" (15 December 2026) asks whether AI has yet moved US productivity, unemployment and pay. Grouping industries by observed exposure (how often Claude is used for their workers' tasks), it finds labor productivity in exposed industries up more than 20% since late 2022 against 3% elsewhere, with a break from trend since 2025. Because the cross-industry estimate loses significance under controls for remote work and worker and firm surveys point lower, it settles on 0.3 to 1 percentage point a year of added US growth, "plausible but far from certain" (appendix A.3). Unemployment and pay show no change by exposure. Among about 650 Claude users surveyed in April and October, the share of their tasks they said AI could do alone rose from 36% to 44%. Computing enrollment fell almost 20% from its 2024 peak. The same-day data release restarts the Index as a monthly series and asks readers to treat it as a fresh baseline.

The report is the seventh in the Index's series (the dataset's README numbers it so) and the first since [[anthropic-economic-index-report-cadences|Cadences]] (June 2026). Much of its evidence is public US statistics (Bureau of Economic Analysis output, Current Population Survey and Current Employment Statistics hours and pay, National Student Clearinghouse enrollment), joined to Anthropic's own exposure measure; Claude usage data and the Economic Index Survey supply the rest. This note follows the web page, the 17-page PDF of the report and the 19-page appendix (both linked from the page and read 23 December 2026), and, for the data release, its own page and the Hugging Face README.

## Terms used in this note

- **Observed exposure.** Anthropic's occupation-level measure of how much of an occupation's tasks appear in Claude usage, defined in [[labor-market-impacts-of-ai|Labor market impacts of AI]] and updated here to count tasks that O\*NET reworded between versions (appendix C). An industry's exposure averages its occupations' exposure, weighted by employment and wages from the 2021 to 2022 Occupational Employment and Wage Statistics (footnote 4); a college major's averages the jobs held by its recent graduates (footnote 24).
- **Reported and anticipated exposure.** Survey answers: the share of their own work tasks respondents say AI could do "entirely on its own" now, and in 12 months. The report states that both are "distinct from the observed exposure measure" (Figure 5 caption).
- **Labor productivity.** Real value added per hour worked. **Total factor productivity (TFP)** removes the contributions of capital and labor quality; **utilization-adjusted TFP** also removes unmeasured changes in how intensively labor and capital are used (appendix A.4).

## Labor productivity

### Method

Productivity is computed for 63 industries through the second quarter of 2026 (Figure 1 caption). Industries are split at average exposure, with each group's average weighted by value added and by distance from the average exposure, which the appendix presents as a visual analogue of a continuous difference-in-differences estimate (footnote 5; appendix A.2). The main specification treats the first quarter of 2025 as the start of any AI effect. The report states that this date was chosen "in part by looking at the data" and that earlier start dates show smaller breaks (text before Figure 2); the appendix calls the choice "admittedly somewhat data-driven" while reporting that the 2025 estimate stays significant after adjusting for multiple testing over start dates since late 2022 (appendix A.2, footnote 14).

### Results

- Since November 2022, productivity in above-average-exposure industries rose by more than 20%, against 3% in the others (text with Figure 1). The report notes that technology and finance were already growing faster "long before ChatGPT."
- Against the 2020 to 2024 trend, exposed industries would have gained 5 points on the others since 2025; they gained 13 (text after Figure 1). The appendix gives this as an 8.4-point total speedup (appendix A.2).
- Across industries, 10 percentage points more observed exposure goes with 2.4 points a year faster productivity growth since 2025 (95% interval 1.2 to 3.5). Extrapolated to the economy, this implies 4.4 points a year of added growth, which the report calls hard to square with other evidence and the appendix calls "implausibly large": actual growth in its data was 1.9% a year, so productivity would have fallen without AI (appendix A.3).
- The most exposed quarter of industries (eight industries, a quarter of business output, footnote 6) grew 6.3 points a year faster than the rest above trend, and this estimate stays significant under all controls (appendix Table 1, bottom panel). Counting only this group gives about 1.5 points a year, which the appendix treats as an upper bound.

### Robustness and the authors' doubts

Controls for interest-rate sensitivity, import shares and offshorability leave the estimates mostly unchanged; controls for teleworkability, work-from-home share or college share make the continuous-exposure estimate insignificant, and with all controls it is "insignificant, though of similar size" (appendix A.3). The authors write that the results "cannot rule out that remote work drives recent productivity gains," while noting that work-from-home rates have been flat or declining and that micro studies favor AI. TFP has grown about twice as fast since 2024 as before the pandemic but "has not clearly picked up since 2025," and utilization-adjusted TFP "has barely grown" in two years, a gap the appendix traces mostly to the least exposed third of industries (motor vehicles, construction, food manufacturing; appendix A.4). International comparisons, the appendix says, "make it more likely" that some of the US gain had other causes.

### The headline estimate

The range of 0.3 to 1 point a year combines inputs of different kinds (appendix A.3): a worker-survey figure of 0.4 points, derived from another study's time-savings data under assumptions the report states (time saved goes to production, capital fixed, a labor share of 0.58; footnote 8); the low end of an OECD estimate (0.2); and, at the top, the most exposed quarter's growth above its own trend (4.1 points a year), scaled by its quarter share of output (1 point). The range is therefore the authors' judgment across measured, model-based and assumed quantities rather than a single estimate with an interval.

## Survey evidence

The Economic Index Survey invites a new random sample of Claude users on personal plans (Free, Pro or Max) each month; interviews are run with [[introducing-anthropic-interviewer|Anthropic Interviewer]], a classifier drops interviews it rates as likely bad faith (about 2% to 3%), and Claude assigns each respondent's job description to an occupation code (appendix C). The April to October analysis sample is about 34,000 people in more than 100 countries, 16% of them in the US; the appendix states that respondents "are not representative of workers in any of these countries" and are unweighted. In October about a fifth of April respondents were re-interviewed, which gives the panel of about 650 employed people behind Figures 3 and 5.

- **Productivity.** In every month more than two thirds said AI raises their productivity "a lot" or "enormously." In the panel, the share rose from 73% to 84% in more exposed jobs and from 61% to 67% in less exposed jobs; the report says the sample "is too small to rule out an equal increase in both groups" (Figure 3 and text). Among new respondents the rise was smaller (72% to 76%), following Claude Opus 5.5, the merging of chat with Cowork and other companies' releases; "We cannot attribute it to any one change" (footnote 11).
- **Reported exposure.** The panel's average reported exposure rose from about 36% in April to 44% in October, about halfway to the 51% they had predicted for April 2027 (Figure 5; responses were ranges coded at midpoints). For the full sample the appendix gives 38% overall and 32% for US respondents (appendix C); the report's key findings give the panel's 36% and 44% as "across all jobs" without naming the panel.
- **What users bring to Claude.** Linking about 17,650 respondents to their Claude conversations from 7 October to 13 November 2026, 49% of computing workers' work conversations are about computing, about 30% of legal and education workers' conversations match their own occupation, and for other groups computing exceeds own-occupation tasks (34% against 6% for sales workers; Figure 4). The report does not name the model that classified these conversations or report its validation. The report notes two reasons the own-occupation share may be understated: only personal-plan conversations are seen, and the classifier labels the work Claude does, so a sales bot counts as coding.
- **Job loss and pay.** The share rating loss of a job they want to keep as likely held near 10% from April to October; it was 11% in more exposed jobs against 7%, and neither this gap nor the gap in reported slower hiring (34% against 25%) clearly grew (Figure 10, footnote 21). In the US subsample the job-loss gap is "only barely statistically significant" (appendix C). Employees report large productivity gains nearly as often as the self-employed and owners (70% against 77% and 78%), but 49% of employees expect AI to be good for their pay, against 69% and 78% (Figure 8).

## Unemployment and pay

Current Population Survey unemployment rates by occupational exposure show the exposed group's historically lower rate, with the difference between groups "steady since the end of the pandemic" (Figure 6). Real hourly pay has grown "nearly in lockstep" for both groups since 2012 and has stagnated for both since 2025 (Figure 7). Employment in exposed industries has fallen since about 2023, but the appendix finds the post-pandemic decline not significantly steeper than the 2012 to 2019 trend (appendix B). The labor share has fallen sharply in exposed industries since about 2022, and the most exposed quarter accounts for about 90% of the economy-wide decline since early 2022 (2.2 of 2.5 points, appendix footnote 28); the authors qualify that labor share is hard to measure and that AI "is not necessarily the reason."

## What might be ahead for jobs

The report states that its method "can't measure unemployment impacts on first-time workers" and that graduates aged 22 to 24 are about 2% of the labor force, so its null findings can coexist with a weaker market for young exposed graduates. It cites the New York Fed's Survey of Consumer Expectations (expected chance of higher unemployment 42% in November; expected chance of finding a job within three months 47%, down about 10 points since 2023) as evidence of rising worker pessimism (Figure 9). Fall enrollment in four-year computing majors fell by a little less than 20% from its 2024 peak after rising 54% from 2017 to 2024, with the fall 2026 count estimated from a preliminary early-reporting sample (footnote 22). Across majors, 10 points more exposure predicts a 3.1% fall in enrollment between spring 2025 and spring 2026 (Figure 11). The report names demographic demand for health majors and the unwinding of pandemic demand for digital skills as possible other causes.

## Glimpses from the usage data

The report describes a growing share of first-party API transcripts that appear to automate front-desk and clerical tasks, and a rise after the release of Claude Opus 5.5 in sessions whose main output is a video, animation or game (Figure 12). It links outsourceable work such as one-off animation and call handling to the theme of [[working-with-ai-enterprise-interviews|Working with AI]], and cites Revelio Labs data that global call-center employment began falling, for the first time in over ten years, around the time of the March 2026 report. These are descriptive observations; the report gives no test of either link.

## The companion data release

"Anthropic Economic Index data release: December 2026," published the same day, moves the Index to monthly releases about 45 days after each month ends, with data through October 2026: chat back to April 2024, and the first-party API and Claude Code from April 2026. It lists the method changes from earlier reports: hourly sampling aggregated by month instead of a one-week sample; one classifier model (Claude Sonnet 4.6) for every month, where past reports used the latest Sonnet at the time of classification; more of each transcript shown to the classifier; newer O\*NET and occupational classifications; usage-policy filtering applied uniformly to the full history; and a newer location database. It states that past data may be revised, with a changelog, and that the release "should be treated as a fresh baseline rather than a continuation of earlier reports." The Hugging Face README labels the release v1.0 (release-2026-10) and says the version will change when revised months or a new classifier, prompt or sampling method change the data.

The release reports four patterns; all but the cross-country one rest on Claude's classification of conversations into tasks, whose agreement with human coding the release does not report:

- The most common 1% of tasks fell from about 32% of conversations in October 2024 to 26% in October 2026, and the top 10% from 79% to 68%.
- The share of occupations with at least 25% of their tasks seen in chat and Cowork at any point since April 2024 rose from 4.6% to 10.5%; counting only tasks seen in the month, from 4.6% to 7.7%. This note observes that the first version is cumulative and so cannot fall, and that Cowork enters the sample in April 2026 (the dotted line in Figure 2).
- Usage per working-age person rises about 0.7% for each 1% of income across countries, and income explains 66% of cross-country variation in October 2024 against 85% in October 2026.
- In Claude Code, the share of sessions fixing, building or configuring software fell from 56% in May to 45% in October 2026, while documents, reports and analysis rose from 19% to 23%.

## Discussion and the Riemann hypothesis example

The report's discussion contrasts capability progress with economic data that has been "surprisingly unaffected." As its example it states that, a month after forecasters gave 20% odds, "an Anthropic mathematician working with Claude released a proof" of the Riemann hypothesis. The document it links is a four-page remark without a byline (PDF dated 20 November 2026) in which the writer says "I believe I have, working with Claude, discovered a proof" and presents the argument only as a Lean formalization, offered as fourteen archive files. The report cites no verification, but one exists: a joint statement by the Lean FRO and the Mathlib Initiative (21 November 2026) attributes the library to Levent Alpöge and certifies "that both the statement and the proof of the Riemann Hypothesis are correct," reporting that the proved theorem was matched to Mathlib's statement with two independent tools and the exported proof checked by several independent proof checkers. The certification concerns the formal proof; the remark says a readable account is still to be written. The joint statement is also cited in [[tools-for-a-golden-library-of-mathematics]].

## Limitations and open questions

- **Exposure is a usage measure.** Industry and major exposure inherit observed exposure, which is built from Claude's classification of Claude conversations into O\*NET tasks; the report does not reassess that classifier here.
- **Causal identification.** The industry estimate rests on a start date the authors partly chose from the data, is sensitive to remote-work controls, and is not mirrored in TFP. The authors present the 0.3 to 1 point range as cautious and uncertain.
- **The survey.** Respondents are paid-plan and free users of Claude on personal accounts, worldwide and unweighted; reported exposure and expected job loss are self-assessments. The panel has about 650 people.
- **Series breaks.** Under the data release's own guidance, its figures should not be compared with earlier reports' levels.
- **Interest.** The report is a model developer's assessment of its products' economic effects, drawing in part on surveys run inside those products. The productivity analysis uses public data and states its specifications, so it can be rerun outside Anthropic.

## Research questions

1. **Does the productivity break survive a pre-specified start date?** Fixing the treatment date in advance for the next year of data would remove the data-driven choice the authors acknowledge.
2. **Is the most exposed quarter's growth AI or industry-specific capital?** Firm-level productivity within those eight industries, split by measured AI adoption, would separate the two.
3. **How accurate is observed exposure at the industry level?** Comparing it with firm surveys of AI use by industry (the Census Business Trends and Outlook Survey the report cites) would show whether Claude usage ranks industries as other sources do.
4. **Does reported exposure track capability or familiarity?** Following the same panel through further waves, with respondents' usage, would show whether the rise from 36% to 44% continues and whether it differs by tenure on Claude.
5. **How large is the classifier effect in the new baseline?** Classifying one month with two models would show how much of a future change in the monthly series comes from a model switch, which the release says will be documented.

## How it connects

- The report follows [[anthropic-economic-index-report-cadences|Cadences]] (June 2026), which first reported the Economic Index Survey ([[announcing-the-anthropic-economic-index-survey]]) and reported exposure. Observed exposure comes from [[labor-market-impacts-of-ai]]; the report's unemployment comparison updates that study's analysis.
- Its worker-survey productivity figure can be set beside the conversation-based estimate in [[estimating-ai-productivity-gains-from-claude-conversations]], which the report links; this comparison is the note's.
- The interview evidence on hiring and roles is [[working-with-ai-enterprise-interviews|Working with AI]] (November 2026). The report also links [[how-employment-is-changing-at-anthropic]], [[what-81-000-people-told-us-about-the-economics-of-ai]] and [[scenarios-for-our-economic-future]].
- The earlier series: [[the-anthropic-economic-index]], [[anthropic-economic-index-insights-from-claude-3-7-sonnet]], [[economic-index-geographic-and-enterprise-adoption]], [[anthropic-economic-index-report-economic-primitives]] and [[anthropic-economic-index-report-learning-curves]]. The data release's statement that its figures are a fresh baseline applies to comparisons with all of them.
- An earlier Claude-assisted result on the Riemann zeta function is described in [[claude-improves-a-lower-bound-for-riemann-zeta-zeros]] (August 2026); that note concerns a bound on the fraction of zeros, not a proof of the hypothesis.

## References

- Legate-Yang, R., Lyubich, E., Heller, R., Massenkoff, M., and McCrory, P. (2026, December 15). *Anthropic Economic Index report: Undercurrents*. Anthropic. https://www.anthropic.com/research/economic-index-december-2026-report. PDF (17 pp.): https://www.anthropic.com/document/economic-index-december-2026-report. Appendix (19 pp.): https://www.anthropic.com/document/economic-index-december-2026-appendix.
- Anthropic. (2026, December 15). *Anthropic Economic Index data release: December 2026*. https://www.anthropic.com/research/economic-index-data-release-december-2026
- Anthropic (2026). EconomicIndex dataset, v1.0 (release-2026-10), README. https://huggingface.co/datasets/Anthropic/EconomicIndex
- Lean FRO and Mathlib Initiative. (2026, November 21). Lean verification of the Riemann Hypothesis. Lean community blog. https://leanprover-community.github.io/blog/posts/riemann-hypothesis/
