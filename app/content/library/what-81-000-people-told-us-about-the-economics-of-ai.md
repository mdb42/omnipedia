---
title: What 81,000 people told us about the economics of AI
summary: Massenkoff and Huang use Claude-based classifiers, not validated against human coding in the report, to code economic themes in about 81,000 open-ended interviews with self-selected users of personal Claude accounts, finding that the share who see their own job as threatened (a few percent in most occupations) rises with an occupation's observed AI exposure and is higher early in careers, that reported productivity gains are highest at the top and bottom of the wage distribution and come mostly from doing new tasks, and that perceived threat rises with reported speedup apart from respondents who say AI slows them down, who also report high threat.
tags: economic index, labor market, job displacement, productivity, surveys, anthropic interviewer, classifiers
parent: anthropic-research
date: 2026-04-22
authors: Maxim Massenkoff, Saffron Huang
source: https://www.anthropic.com/research/81k-economics
---

Massenkoff and Huang (Anthropic, 22 April 2026, not peer reviewed) reanalyze about 81,000 open-ended interviews from self-selected users of personal Claude.ai accounts (December 2025), with Claude-based classifiers that infer occupation, career stage, job threat and productivity, unvalidated against human coding in the report. Personal job threat, a few percent in most occupations, rose 1.3 points for each 10 points of observed exposure, and the top exposure quarter mentioned it three times as often as the bottom (Figure 1). The mean productivity rating was 5.1 of 7, with wage-quartile means within about a quarter point. Scope gains (48%) outnumbered speed (40%). Perceived threat rose with reported speedup, apart from respondents slowed down by AI, who also reported high threat (Figure 6).

Anthropic's Economic Index measures what work Claude is asked to do and in which occupations it handles the largest share of tasks. What it could not show, the authors write, is how those usage patterns relate to "people's thoughts and impressions of AI". This report, published on 22 April 2026 by Maxim Massenkoff and Saffron Huang of Anthropic's Economic Research team, connects the two. It reanalyzes an earlier Anthropic survey in which about 81,000 Claude users described their hopes and fears about AI in open-ended interviews, and asks three questions: who worries about losing their job to AI, who reports benefiting, and how the kind of benefit relates to the worry.

The report was published as a web post and a 15-page PDF with an appendix; page numbers below refer to the PDF. It appeared alongside [[announcing-the-anthropic-economic-index-survey|Announcing the Anthropic Economic Index Survey]], which launches a monthly survey built on the same interview tool.

## The data and how it was coded

The underlying data come from Anthropic's earlier study "What 81,000 people want from AI", run through Anthropic Interviewer; the acknowledgements thank "the 80,508 Claude users who shared their stories" (p. 12). The appendix (p. 14) refers readers to that study and its appendix for the sample, survey method and limitations, and says this report uses the same data with additional variables.

That study's appendix (Anthropic, March 2026, pp. 3 to 4) gives the sample frame. Over one week in December 2025 Anthropic invited "everyone with a Claude.ai account" (the companion post's words) to an interview with four core questions: what the respondent last used an AI chatbot for, what AI would do for them with "a magic wand", whether AI had taken a step towards that vision, and whether AI might be developed in ways contrary to their vision or values. The interviewer, a prompted Claude, asked follow-up questions on each. None of the four core questions asks about jobs, pay or productivity. Of 112,846 interviews received, 80,508 met a quality threshold that removed spam and minimal answers. The appendix reports no response rate (the number invited is not given) and no weighting; it says respondents "closely matched" that week's active users by plan tier (Free, Pro, Max) and region, without printing the comparison. Unweighted shares describe the respondents, not all users; weighting by inverse inclusion probabilities, as in [[survey-weights]], needs probabilities that a self-selected sample does not have. This report describes the sample as "users of personal accounts on Claude.ai who chose to respond" (p. 11). The companion study's own classifiers were each "validated for at least 90% agreement with a human on 25 labels" (appendix, p. 4).

The variables this report adds were not asked directly. They were inferred from the free-text answers by Claude-powered classifiers:

- **Occupation.** Inferred mainly from the first survey question ("What's the last thing you used an AI chatbot for?") and incidental mentions (footnote 1). Claude was told to leave occupation blank when unclear, which happened for 61% of respondents. Of the 39% with a label, about 11% of all respondents stated their occupation explicitly and 28% had it inferred from clues (appendix, p. 14).
- **Career stage.** Inferred for about half of respondents (p. 4), for example from mentions of homework (early career) or of running a business or hiring (senior) (footnote 2).
- **Job threat.** A respondent was coded as indicating job threat if they said their role was already being replaced or substantially reduced, or that this was likely soon (Figure 1 caption).
- **Productivity.** Rated by Claude on a 1 to 7 scale where 1 is "less productive", 2 is "no change" and higher values are larger gains up to 7, "transformatively more productive". Footnote 3 explains that the scale is not centered because answers on the original Likert scale were "almost entirely 6s and 7s".
- **Type of gain and speedup.** Gains were classed as scope, speed, quality or cost; speedup was coded from 1 (much slower) through 4 (no change) to 7 (much faster) (pp. 8 to 9).

**Observed exposure**, the measure set against these answers, comes from Massenkoff and McCrory (2026), [[labor-market-impacts-of-ai|Labor market impacts of AI]]; this report describes it as reflecting "the percentage of a job's tasks for which Claude is used" (p. 3).

## What it finds

### Worry about displacement tracks exposure (pp. 3 to 4, Figure 1)

One fifth of respondents voiced concern about economic displacement (p. 3), a broad measure that includes worry in the abstract. The narrower measure in Figures 1, 2 and 6, which the figures title "personal job threat" (the respondent's own role already replaced or substantially reduced, or likely to be soon), is much rarer: a few percent of respondents in most occupations and below 18% in every occupation plotted (read from Figure 1, which prints no values). Across occupations, the share expressing job threat rose with observed exposure: each 10-percentage-point increase in exposure went with a 1.3-point increase in perceived threat, and people in the top quarter of exposure mentioned the worry three times as often as those in the bottom quarter. The report gives no standard error, confidence interval or count of respondents for this slope; Figure 1 shows "a simple linear fit" through occupation points. The report's example is that elementary school teachers worried less than software engineers, consistent with Claude usage skewing toward coding. The authors read this as "consistent with people being broadly aware of AI's diffusion and potential impacts" (p. 2).

### Early-career respondents worry more (p. 4, Figure 2)

Early-career respondents were "much more likely" than senior workers to express concern about displacement. The report links this to its earlier tentative evidence of slower hiring of recent graduates and early-career workers in the United States. The text gives no numbers. Figure 2, which prints no values, shows about 8% of early-career, 7% of mid-career and 4% of senior respondents indicating personal job threat (read from the figure), with error bars of unstated type that overlap for early and mid career. The career-stage prompt has six labels (appendix, p. 15); the report does not say how they were grouped into the figure's three stages.

### Productivity gains (pp. 5 to 7, Figure 3)

The mean productivity rating was 5.1, "substantially more productive". About 3% reported negative or neutral effects, and 42% gave no clear indication; the report does not say whether the mean excludes that 42%. The key findings state that "Those in the highest- and lowest-paid occupations report the largest productivity gains" (p. 2). In the left panel of Figure 3 the mean rating is about 5.1 in the lowest wage quartile, 4.9 in the second, 4.95 in the third and 5.2 in the highest (read from the figure, whose axis runs from 4.7 to 5.4), so the spread across quartiles is about a quarter of a point on the 7-point scale, with 95% confidence intervals that overlap for the top and bottom quartiles. The report says the top quartile's lead holds when computer and math occupations are excluded; its examples of large gains among the lowest-paid include workers using Claude for side businesses. By occupational group (right panel, which shows no error bars although the caption mentions them), means run from about 4.65 for legal to about 5.35 for management (read from the figure). Management ranked highest, mostly entrepreneurs building a business, and remained tied with computer and math occupations when these "solopreneurs" were removed (footnote 4). Scientific and legal workers reported the mildest gains; some lawyers worried about AI's ability to follow precise instructions.

The authors caution that respondents were active Claude users willing to take a survey, which "could make them more likely to report productivity benefits than the average user" (p. 5).

### Who gets the gains (p. 7, Figure 4)

About a quarter of interviews named who benefits from the respondent's productivity gains. Most of these named themselves (about 70% in Figure 4, read from the figure). Ten percent of those who named a recipient said employers or clients were demanding and getting more work; fewer named AI companies, and fewer still called AI a net negative. Career stage mattered: 60% of early-career workers said they personally benefited, against 80% of senior professionals. Footnote 5 notes that enterprise users, absent from this sample, might be more likely to say value goes to their employers.

### Scope more than speed (pp. 8 to 9, Figure 5)

Among respondents who mentioned productivity effects, 48% cited scope (doing things they could not do before) and 40% cited speed; in Figure 5 quality is about 12% and cost about 2% (read from the figure). The classifier assigns one primary dimension per transcript (appendix, p. 15), so these are shares of a single label, not of every gain mentioned. Quality gains often came from more thorough checking of code, contracts and paperwork; a small share mentioned lower cost.

### Speedup and worry form a U shape (pp. 9 to 10, Figure 6)

Respondents who said AI slowed them down were more likely to see it as a significant threat; the examples include fine artists and writers who found AI too rigid for their own work but feared its spread into their fields. Among the rest, perceived threat rose steadily with reported speedup. The authors suggest a reason: when the time a role's tasks require shrinks quickly, its future is less certain.

The text describes the speedup coding as 1 (much slower), 4 (no change) and 7 (much faster); Figure 6 plots all seven levels. Read from the figure, which prints no values and has no error bars, the share indicating personal job threat is about 4.1% at level 1, 1.3% at level 2, 2.8% at level 4 and 4.3% at level 7. The report gives no count of respondents per level and does not print the speedup prompt. Since 3% of respondents reported negative or neutral productivity effects (p. 5), the slowed-down group behind the left arm of the U is probably small (this note's inference).

## The prompts used

The appendix (p. 15) prints two of the classifier prompts. Each is applied to a full interview transcript and returns a single label. The productivity prompt asks "Along which dimension does this respondent say AI improves their work?", tells the model to pick the one the respondent leans on most, and defines speed, quality, scope, cost and not_discussed in a line each (scope, for example, is "doing things they COULDN'T do before"). The career-stage prompt asks the model to "Use any signal you can find", lists cues such as job title and whether the person manages others, and offers five labels from student_or_entry to executive, plus unclear. The report notes that results for Figures 1 and 3 were qualitatively the same when restricted to the 11% who stated their occupation explicitly (p. 14), a check on the occupation inference; it reports no comparable check of the other classifiers against human coding, unlike the companion study's 25-label agreement test, and it does not name the Claude model used. The prompts for job threat, productivity rating, speedup and beneficiary are not printed.

## Limitations

The authors give the first three in the Discussion (p. 11); the fourth follows from how the report describes its main result; the rest come from the companion study's appendix, from outside commentary, or from this note.

- **Sample.** Only users of personal Claude.ai accounts who chose to respond; they may be more inclined to see benefits as flowing to themselves.
- **Inferred variables.** Occupation, career stage and other variables were inferred from contextual clues and "could be wrong".
- **Open-ended answers.** Measures depend on what respondents happened to mention, so the findings "should be confirmed in structured surveys that ask about these topics directly".
- **Correlational design.** The report presents the exposure result as "initial evidence" that observed exposure is correlated with economic concern (p. 2); it does not estimate a causal effect.
- **No response rate, no weighting, few intervals.** The number invited is not reported, responses are not weighted, and only Figure 2 and the left panel of Figure 3 carry error bars. The companion appendix (p. 9) adds that the sample "skews toward people who have found enough value in AI to keep using it".
- **Question order.** The companion appendix (p. 9) notes that respondents state their hopes before the question about AI developed against their values, which may prime the concerns they raise; the economic concerns coded here come from the same interviews.
- **Occupation and exposure share a source.** Occupation is inferred partly from the answer to "What's the last thing you used an AI chatbot for?", and observed exposure is built from the tasks people use Claude for, so a respondent who used Claude for code is more likely both to be labeled a software developer and to land in a high-exposure occupation (this note's observation). The robustness check on the 11% who stated their occupation addresses this for Figures 1 and 3.
- **The interview method.** Qualitative researchers Kelley Cotter, Ankolika De and Priya C. Kumar (The Conversation, republished by Social Science Space, 26 May 2026) argue that an AI interviewer produces qualitative data without the positionality and reflexivity of qualitative inquiry, and note that Anthropic did not say what prompts shaped the companion study's follow-up questions.

The authors also state that the large share of economy-related concerns in an open survey about AI "is a strong signal in itself" (p. 11).

## Later work

The "Cadences" Economic Index report (Massenkoff et al., 26 June 2026, Chapter 3) gives the first results of the monthly survey announced alongside this report. That survey asks some questions directly, in fixed answer bands, and links about 9,700 respondents to their Claude usage. It reports that early-career workers "express the most concern about job loss", in line with Figure 2 here, and that 10% of respondents rated losing their own job in the next year as likely or very likely. It also reports that "the people who delegate to Claude the most are the most optimistic about their future labor market outcomes". That measure comes from logged usage (the share of automated sessions), not from speedup inferred from an interview, so it does not test the U shape in Figure 6 directly; this note sets the two side by side, the report does not.

## Research questions

1. **Does the exposure gradient hold in a structured survey?** The authors call for confirmation with direct questions. Asking a sample of respondents their occupation and perceived job risk explicitly, and comparing the slope with the 1.3 points per 10 points of exposure found here, would test it. The monthly survey (see Later work) now asks about job loss directly, though its first report does not estimate this slope.
2. **How accurate are the Claude-inferred variables?** Hand-coding occupation, career stage and productivity rating on a random sample of transcripts would give error rates for each classifier and show whether errors vary by group.
3. **Why do slowed-down users worry most?** The U shape is shown for one survey. Following the users who reported slowdowns, by occupation, would show whether the pattern reflects creative fields specifically or a broader group.
4. **Is the scope effect stable as users gain experience?** Repeating the scope versus speed classification in the monthly survey would show whether gains shift from new tasks toward faster existing tasks over time.
5. **Do enterprise users report different beneficiaries?** Footnote 5 expects they might. Running the same beneficiary coding on interviews with enterprise users would answer it directly.

## How it connects

- [[labor-market-impacts-of-ai|Labor market impacts of AI: A new measure and early evidence]] (March 2026) introduced the observed exposure measure this report uses.
- [[announcing-the-anthropic-economic-index-survey|Announcing the Anthropic Economic Index Survey]] was published the same day and links to this report as its companion.
- [[introducing-anthropic-interviewer|Introducing Anthropic Interviewer]] (December 2025) describes the interview tool that collected the data.
- [[anthropic-economic-index-report-learning-curves|Anthropic Economic Index report: Learning curves]] (March 2026) is the Economic Index report the web post links in its first sentence.

## References

- Massenkoff, M., and Huang, S. (2026). What 81,000 people told us about the economics of AI. Anthropic, 22 April 2026. https://www.anthropic.com/research/81k-economics. PDF: https://cdn.sanity.io/files/4zrzovbb/website/3a8d990bc90098038eabd77b0d12ff636ed58d50.pdf (page numbers in this note refer to the PDF).
- Huang, S., et al. (2026). What 81,000 People Want from AI. Anthropic, 18 March 2026 (corrected 19 March 2026). https://anthropic.com/features/81k-interviews. Appendix (March 2026): https://assets.claude.com/99156863ed4a812569fe00a2adfb1c93f7e5a911.pdf
- Massenkoff, M., Lyubich, E., Sacher, S., Hitzig, Z., Zhang, S., Heller, R., and McCrory, P. (2026). Anthropic Economic Index report: Cadences. Anthropic, 26 June 2026. https://www.anthropic.com/research/economic-index-june-2026-report
- Cotter, K., De, A., and Kumar, P. C. (2026). Qualitative researchers point out the limitations of AI's contributions. Social Science Space, 26 May 2026, republished from The Conversation. https://www.socialsciencespace.com/2026/05/qualitative-researchers-point-out-the-limitations-of-ais-contributions/
