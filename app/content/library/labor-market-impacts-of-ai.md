---
title: Labor market impacts of AI: A new measure and early evidence
summary: Massenkoff and McCrory define "observed exposure", an occupation-level measure that combines theoretical LLM capability with automated, work-related Claude usage, and use US survey data to find no detectable rise in unemployment among the most exposed workers since late 2022, with suggestive evidence that hiring of 22 to 25 year olds into exposed occupations has slowed.
tags: economics, labor market, ai exposure, unemployment, anthropic economic index
parent: anthropic-research
date: 2026-03-05
authors: Maxim Massenkoff, Peter McCrory (Anthropic)
source: https://www.anthropic.com/research/labor-market-impacts
---

Massenkoff and McCrory (Anthropic, 5 March 2026, not peer reviewed) define "observed exposure": the time-weighted share of an occupation's tasks that an LLM could theoretically speed up and that appear in work-related, mostly automated Claude use (August and November 2025 data). Claude covers 33% of Computer and Math tasks, against 94% rated theoretically feasible, and 30% of workers have zero coverage (Figures 2 and 3). In US survey data, unemployment in the most exposed quartile has risen no detectably faster than for unexposed workers since ChatGPT's release (+0.2 points, standard error 0.19; Figure 6); about 1 point would be detectable. Job starts by 22 to 25 year olds into exposed occupations are 14% below 2022, "just barely" significant (Figure 7).

By early 2026 a wave of research was measuring and forecasting AI's effects on the labor market. This report, published by Anthropic's Economic Research team on 5 March 2026 as a web page and a 17-page PDF, does not claim to settle the question. Its stated aim is to set up a measurement framework before large effects appear, so that later analyses are less post hoc, and to test it against the data available so far. It opens with a caution drawn from earlier work: a well-known estimate that about a quarter of US jobs were offshorable was followed by healthy growth in most of those jobs, and studies of industrial robots and of the China trade shock still disagree about their employment effects (Introduction). The report finds "limited evidence that AI has affected employment to date" (Introduction).

This note follows the PDF dated 9 March 2026 and its separate 11-page appendix (linked from the report as "Appendix available here"). The web page has the same text with different footnote numbering. An earlier PDF, dated 6 March, has the same text but the two series in Figure 7 labeled the wrong way round (see "Slower hiring of young workers").

## What the report does

### Exposure measured at the task level

The report follows a common design in labor economics: compare outcomes for workers who are more and less exposed to a technology, "in order to isolate the effect of AI from confounding forces" such as the business cycle (Counterfactuals). The design rests on the assumption that, without AI, the two groups' outcomes would have kept moving in parallel; the report does not test that assumption beyond showing the pre-2022 series. Exposure is defined at the level of tasks, not whole jobs; the report's example is that AI can grade homework but not manage a classroom, so teachers count as less exposed than workers whose whole job can be done remotely.

Three data sources are combined (Measuring exposure):

- **O\*NET**, the US Department of Labor's database listing the tasks of about 800 occupations.
- **Anthropic Economic Index usage data**: samples of Claude conversations that Claude itself classifies into O\*NET tasks and use categories through Anthropic's privacy-preserving analysis system. The measure uses the two most recent datasets, covering August and November 2025 (PDF footnote 5), about 2 million Claude.ai conversations and 2 million first-party API records in all (appendix, footnote 3). The work-related share comes from a use-case classifier that, in the appendix's words, "was introduced in the September data"; for the August data the work-related share is imputed "using a model trained on embeddings of the September tasks" (appendix, footnote 1). The report gives no accuracy figures for these classifiers.
- **Eloundou et al. (2023)**, which scored each task with a value $\beta$: 1 if an LLM alone could make the task at least twice as fast, 0.5 if it would need additional tools or software built on the LLM, and 0 otherwise. Their scoring assumed an LLM with a 2,000-word input limit and no access to recent facts (PDF footnote 4).

Theoretical capability and actual use are closely related but not identical. Tasks rated $\beta = 1$ account for 68% of observed Claude usage and tasks rated $\beta = 0$ for 3% (Figure 1 caption); in total, 97% of the tasks observed in the previous four Economic Index reports fall in categories rated feasible ($\beta$ of 0.5 or 1). The gap runs the other way too: Eloundou et al. rate "Authorize drug refills and provide prescription information to pharmacies" as fully exposed, but the authors have not observed Claude performing it. As general reasons why usage can lag theoretical capability, the report names model limitations, legal constraints, specific software requirements and human verification steps.

### The observed exposure measure

**Observed exposure** asks, of the tasks an LLM could theoretically speed up, which are actually being done with Claude in automated, professional settings. An occupation scores higher when its tasks are theoretically feasible, appear with significant usage in the Economic Index, appear in work-related contexts, are carried out in automated rather than augmentative ways (including through the API), and make up a larger share of the job (Measuring exposure). In practice a feasible task counts as covered once it has enough work-related usage; fully automated use gets full weight and augmentative use half weight; and task coverage is averaged to the occupation, weighted by the share of time spent on each task. The mathematical details are in the appendix ("Defining exposure"):

- A task's usage count adds its work-related Claude.ai conversations to all of its first-party API records; API records are counted whether or not they are work-related, because the authors take API calls to signal integration into production workflows.
- A task counts only if that count is at least 100, about 0.0025% of the roughly 4 million records; below the gate its exposure is 0.
- Any task with $\beta$ above 0 is treated as feasible, so tasks Eloundou et al. rated 0.5 (needing tools) count fully.
- The automation weight $\alpha_t$ runs from 0.5 (only augmentative use, no API traffic) to 1 (only automated use), using the share of Claude.ai use classified as automated and counting API traffic as automated.
- The occupation's score is the time-weighted mean of these task scores, with time shares taken from Tamkin and McCrory (2025).

The appendix cautions that the score "can be loosely interpreted as the share of a job being performed or accelerated by an LLM," but because of the automation weight it "is not a pure percentage of task coverage." It is also a measure of which tasks appear in Claude traffic, not of how much of the economy's work in those tasks is done with Claude: the appendix says it "does not measure the intensive margin of AI use."

The authors list the judgment calls this involves, such as how to code $\beta$, what counts as significant use, and how much more automation should count than augmentation, and report that the rank correlation of job exposure across many choices is "exceedingly high" (PDF footnote 6). The appendix heatmap qualifies this (Appendix Figure 4). Variants that change only the success adjustment or the task weights correlate with the baseline at 0.97 to 1.00, but variants that impute usage for unobserved tasks or group tasks into O\*NET work activities correlate at 0.66 to 0.73, and raw Claude.ai usage at 0.81. The appendix also notes that how specifically O\*NET words a task can change its apparent exposure ("Task granularity").

### Outcome: unemployment

The report chooses unemployment as its main outcome because it most directly measures harm to workers: a fall in job postings for one role might be offset by openings in a related one, but an unemployed worker wants a job and has not found one (Prioritizing outcomes). The data are from the Current Population Survey (CPS), in which unemployed respondents report their previous occupation. Treatment is defined by rank: workers in the top quartile of time-weighted task coverage are compared with workers whose occupations have zero coverage, and the cutoff is varied in robustness checks (Initial results). The comparison uses a **difference-in-differences** framework, which measures how the gap between the two groups changed after ChatGPT's release in late 2022 relative to before.

## What it finds

### Coverage is far below theoretical capability

By broad occupational category, the $\beta$ measure shows scope for LLM use in most tasks of Computer and Math occupations (94%) and Office and Administrative occupations (90%), but Claude currently covers 33% of tasks in the Computer and Math category (Figure 2 and text). The most exposed single occupations are Computer Programmers at 75% coverage, followed by Customer Service Representatives, whose main tasks increasingly appear in first-party API traffic, and Data Entry Keyers at 67% (Figure 3 and text). At the other end, 30% of workers have zero coverage because their tasks were too rare in the data to meet the threshold; examples include cooks, motorcycle mechanics, lifeguards and bartenders. In the released occupation file, 411 of 756 occupations have a score of zero (this note's count from `job_exposure.csv` in the Hugging Face dataset).

### Exposure and projected job growth

The US Bureau of Labor Statistics projects employment by occupation for 2024 to 2034. In an occupation-level regression weighted by employment, each 10 percentage point increase in observed coverage goes with a 0.6 percentage point lower projected growth (Figure 4 and text; the figure prints a slope of −6.07 with standard error 1.32 and $R^2 = 0.027$; read as the occupation-level fit, exposure accounts for about 3% of the variation in projected growth, this note's reading). With one predictor, $R^2$ is the squared correlation, the share of variation the fitted line explains ([[simple-linear-regression]]). The authors call this "some validation" that their measure tracks independent analysts' estimates, while noting that the relationship is slight, and report no such correlation for the Eloundou et al. measure alone.

### Who the exposed workers are

Using CPS data from August to October 2022, the three months before ChatGPT's release, the top exposure quartile differs sharply from the zero-exposure group (Figure 5 and text). Exposed workers are 16 percentage points more likely to be female, 11 points more likely to be white, almost twice as likely to be Asian, and earn 47% more on average. Graduate degrees are held by 17.4% of the most exposed group and 4.5% of the unexposed group. The key findings add that exposed workers are more likely to be older.

### No detectable change in unemployment

Unemployment rates for the two groups since 2016 move together apart from COVID-19, when the less exposed group, more often in in-person jobs, saw a much larger rise (Figure 6). The average change in the gap since ChatGPT's release is "small and insignificant": the exposed group's rate rose slightly, but the effect cannot be distinguished from zero. The figure prints the pooled post-release estimate as +0.0020 with standard error 0.0019, a rise of 0.2 percentage points (Figure 6).

The appendix runs three checks, summarized in PDF footnote 9, and none finds a clear effect on exposed jobs:

- **Treatment cutoff.** The cutoff is varied from the median to the 95th percentile (Appendix Figure 2). Footnote 9 says that "In all cases, the impact is flat or negative (meaning that unemployment decreases for the exposed group)." The appendix figure does not match that sentence: every pooled estimate it plots is positive, between about +0.0003 and +0.0028, with every 95% interval including zero (read from Appendix Figure 2, which prints no values). The appendix text itself says the impact "remains small and insignificant."
- **Young workers.** For workers aged 22 to 25 the pooled unemployment estimate is −0.0023 with standard error 0.0058 (Appendix Figure 1).
- **Insurance claims.** Replacing survey unemployment with Department of Labor unemployment insurance claims, which are reported only by major occupation group and state, gives a pooled estimate of +0.001 with standard error 0.002 (Appendix Figure 3).

The report also states what the design could detect (Initial results). From the confidence interval of the pooled estimate, a differential rise of about 1 percentage point would be detectable, a figure the authors call a ballpark that will change with new data. Two benchmarks illustrate the scale: if every worker in the top 10% of coverage lost their job, unemployment in the top quartile would rise from 3% to 43% and aggregate unemployment from 4% to 13%; a doubling like the 2007 to 2009 recession (5% to 10% nationally) would take the top quartile from 3% to 6%, which should also be visible. Because the estimate is differential, a rise in unemployment that hit all workers equally would not be attributed to AI.

### Slower hiring of young workers

Brynjolfsson et al. (2025) had reported a 6 to 16% fall in employment in exposed occupations for workers aged 22 to 25, mainly through slower hiring; the range reflects different counterfactuals (PDF footnote 10). This report finds the unemployment rate of young workers in exposed occupations flat, but notes that slower hiring need not show up as unemployment, since many young people are labor-market entrants with no listed occupation and may leave the labor force instead (Initial results). It therefore uses the CPS panel to measure the monthly rate at which 22 to 25 year olds start a job they did not have the previous month, split by the exposure of the occupation entered (Figure 7).

The two series diverge visibly in 2024. Entry into the least exposed occupations stays at about 2% per month, while entry into the most exposed falls by about half a percentage point. Averaged over the post-ChatGPT period, the job-start rate into exposed occupations is 14% lower than in 2022, an estimate the authors describe as "just barely statistically significant" (the figure prints −14.3% of baseline with standard error 7.2). There is no such drop for workers over 25; the report shows no figure or estimate for that comparison. The authors list alternative explanations: young people not hired into these jobs may be staying in existing jobs, taking different jobs or returning to school, and surveys may mismeasure job transitions.

The estimate depends on the comparison period. Before 2022 the quarterly difference-in-differences coefficients in Figure 7 are mostly below zero as well, several of them as far below as the post-release ones; read from the figure, which prints no quarterly values, their average from 2016 to mid-2022 is roughly −13%, close to the pooled post-release −14.3% (this note's reading). The figure does not state which period the coefficients are measured against beyond the text's "compared to that in 2022." The report does not discuss the pre-2022 coefficients.

The 6 March PDF labeled the two series in Figure 7 the wrong way round; the 9 March PDF corrects the labels with the same numbers, and the web page carried a notice dated 8 March 2026 (in this library's copy of the page; the page as fetched on 12 November 2026 no longer shows it).

## Limitations and open questions

Most of these limits are stated by the authors in the text, discussion or appendix; the second, third and fourth items include points this note adds from the report's own figures, as each says.

- **One platform's usage.** Coverage is measured from Claude traffic only; the measure can incorporate other usage data and other countries (PDF footnote 3), but this version does not.
- **Descriptive comparisons, not a causal estimate.** The report compares groups that differ sharply before treatment (Figure 5) and rests on the two groups trending in parallel without AI; it states its results as "limited evidence" and "suggestive," not as estimated causal effects. The zero-exposure comparison group is largely in-person work, which had a very different COVID-19 shock and recovery (Figure 6). This note adds that observation; the report does not discuss recovery dynamics.
- **Classifier-built exposure.** Task labels, the work-related flag and the automation share come from Claude's classification of conversations; the report gives no validation figures for them. The appendix also notes that tasks worded generically in O\*NET may look more exposed than equivalent tasks worded specifically ("Task granularity").
- **Footnote 9 and the appendix disagree on sign.** The main text says the cutoff checks are "flat or negative"; the appendix figure shows small positive, insignificant estimates (see above). Both support no detectable effect.
- **A dated capability measure.** The Eloundou et al. scores reflect LLM capabilities as of early 2023 and could be updated (Discussion).
- **Unemployment is one channel.** The framework "won't capture every channel" through which AI could affect work (Introduction). Changes in wages, hours or job content within an occupation are not measured.
- **Rank-based treatment.** The analysis assumes the most exposed workers are affected first; if capabilities advance quickly, an absolute threshold might be more informative (Initial results). Other work suggests that effects depend on whether exposure covers all of a job's tasks or only some (Gans and Goldfarb, 2025; Hampole et al., 2025, as cited).
- **Weak hiring evidence.** The young-worker result is barely significant and open to the alternative explanations above, and, on this note's reading of Figure 7, the pre-2022 coefficients are on average about as negative as the post-release ones.
- **Planned updates.** The authors intend to revisit the analysis as usage data accumulate and suggest studying recent graduates with credentials in exposed fields next (Discussion).

## Research questions

1. **Does the job-start gap for young workers persist and grow?** The 14% figure is barely significant, and its size depends on 2022 as the comparison period. Re-estimating it with later CPS months, against the whole pre-2022 period as well as 2022, and with administrative hiring data rather than survey responses, would show whether it is a stable effect or noise.
2. **Does coverage measured on other AI platforms rank occupations the same way?** Observed exposure uses Claude data only. Computing the same measure from another provider's usage data, or from survey data on AI use at work, and comparing occupation rankings would test how platform-specific it is.
3. **How much does the half weight on augmentation matter for the results?** The report says rankings are robust to such choices but the unemployment estimates are not shown for each variant. Re-running the difference-in-differences under alternative weights would show whether conclusions depend on them.
4. **Do wages or hours move before unemployment does?** The report chooses unemployment as the outcome of most concern. Applying the same exposure groups to CPS earnings and hours would show whether effects appear first in channels the main analysis does not track.
5. **Does the projected-growth relationship hold up in realized employment?** The 0.6-point slope compares exposure with BLS projections. Comparing exposure with realized occupational employment in later years would test whether the measure predicts actual change.
6. **Are customer service occupations a leading case?** The report notes that customer service tasks increasingly appear in automated API traffic. Tracking employment and job starts for that occupation separately would show whether high automated coverage precedes measurable change.

## How it connects

- [[anthropic-economic-index-report-learning-curves|Anthropic Economic Index report: Learning curves]], published three weeks later, cites this report when it notes that coding tasks are moving from Claude.ai to the API and suggests that this migration may signal "more imminent transformation of work" for the associated jobs.
- The usage data come from the Anthropic Economic Index series; the report cites the January 2026 report by Appel et al. ([[anthropic-economic-index-report-economic-primitives|Anthropic Economic Index report: Economic primitives]]) and Handa et al. (2025), which introduced the index ([[the-anthropic-economic-index|The Anthropic Economic Index]]). It also cites Tamkin and McCrory (2025) ([[estimating-ai-productivity-gains-from-claude-conversations|Estimating AI productivity gains from Claude conversations]]), the source of the task time shares.
- [[what-81-000-people-told-us-about-the-economics-of-ai|What 81,000 people told us about the economics of AI]] (April 2026) uses observed exposure as the measure it sets survey respondents' economic concern against.
- [[anthropic-economic-index-report-undercurrents|Anthropic Economic Index report: Undercurrents]] (December 2026) updates observed exposure to count tasks that O\*NET reworded between versions and updates this report's unemployment analysis, finding no visible change in unemployment or pay by exposure.

## References

- Massenkoff, M., and McCrory, P. (2026, March 5). *Labor market impacts of AI: A new measure and early evidence*. Anthropic. https://www.anthropic.com/research/labor-market-impacts. PDF (9 March 2026): https://cdn.sanity.io/files/4zrzovbb/website/2b5bbaf2c1eb81dbf6e6fb813c1a24e35a64d376.pdf. Appendix: https://cdn.sanity.io/files/4zrzovbb/website/e5f77fc0e77c0185110b5e4b909602791ae76eae.pdf. Footnote numbers in this note follow the PDF and the appendix.
- Handa, K., Tamkin, A., McCain, M., Huang, S., Durmus, E., et al. (2025). Which Economic Tasks are Performed with AI? Evidence from Millions of Claude Conversations. arXiv:2503.04761.
- Tamkin, A., and McCrory, P. (2025). Estimating AI productivity gains from Claude conversations. Anthropic. https://www.anthropic.com/research/estimating-productivity-gains
- Task- and occupation-level coverage data: https://huggingface.co/datasets/Anthropic/EconomicIndex, folder `labor_market_impacts` (PDF, Data availability).
- Studies cited above only as the report describes them (Brynjolfsson, Chandar and Chen, 2025; Eloundou et al., 2023; Gans and Goldfarb, 2025; Hampole et al., 2025) are listed in the report's references and were not read for this note.
