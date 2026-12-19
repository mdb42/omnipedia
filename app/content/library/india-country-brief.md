---
title: India Country Brief: The Anthropic Economic Index
summary: A short Economic Index brief on Claude.ai use in India in November 2025, which finds India second in total use but 101st of 116 countries per working-age person, use concentrated in four states and in software tasks, and, on the report's economic primitives, longer estimated unassisted task times, a 15x estimated speedup, more work use and more delegated autonomy than the global average.
tags: economic index, India, geographic adoption, deployment data, economic research
parent: anthropic-research
date: 2026-02-16
authors: Ruth Appel (Anthropic)
source: https://www.anthropic.com/research/india-brief-economic-index
---

Ruth Appel's short brief (Anthropic, 16 February 2026) applies the fourth Economic Index report's November 2025 Claude.ai sample, 58,098 conversations from India, to one country. India is second in total Claude.ai use (5.8%) but 101st of 116 countries per working-age person, about what its income predicts (Figure 1). Four states hold over half of India's use, and India leads all countries in the software share of tasks, 45.2% (Figures 2 and 3). On Claude's estimates, Indian tasks would take a professional 3.8 hours without AI against 3.1 globally, with a 15x estimated speedup against 12x, more work use (51.3% against 46%) and more delegated autonomy (3.60 against 3.38 of 5) (Figure 4). The brief covers Claude.ai only and reports no uncertainty.

The fourth Anthropic Economic Index report released country and region breakdowns of its new "economic primitives" for the first time ([[anthropic-economic-index-report-economic-primitives]]). This brief applies them to one country. It describes India as already the world's largest exporter of IT services and home to one of the fastest-growing AI user bases, and sets out to show how Claude.ai use there differs from the global pattern, for readers concerned with AI policy, investment and deployment in India. It is a short post with figures, by Ruth Appel, published on 16 February 2026.

## Data and method

The brief uses the same sample as the January 2026 report: Claude.ai Free, Pro and Max conversations from 13 to 20 November 2025, about one million globally (Executive summary and Methodology; Figure 1 gives N = 975,160), of which 58,098 came from India (Figure 4). Countries and Indian states are assigned by IP geolocation; tasks are mapped to O\*NET tasks and occupation groups; the primitives are computed as in the full report, by asking Claude questions about each conversation. Country rankings include only countries with at least 200 observations.

The full report names the classifying model (Sonnet 4.5, Chapter 1, note 7) and says the new classifiers were checked against a human researcher on "a small set of transcripts" from users who had given feedback, and kept when "directionally accurate" (Chapter 2); it gives neither the number of transcripts nor an agreement rate. Two of the primitives the brief leans on are estimates of this kind: "human time" is Claude's estimate of the hours a competent professional without AI would need for the tasks in the conversation, and "human with AI time" its estimate of the minutes the user spent (the full report's Table 2.1). Shares of use are shares of all sampled conversations, including those with no assigned country: in the released data about 16% of the November sample has no country (this note's count).

## What it finds

**Large in total, small per person.** India accounts for 5.8% of Claude.ai use, second to the United States (Figure 1). Adjusted for working-age population, it ranks 101st of 116 countries with enough observations, below Singapore and Malaysia. The brief notes that India's per-capita use is about what its per-capita income predicts, given the strong global correlation between the two.

**Concentrated in four states.** Maharashtra (15.5%), Tamil Nadu (13.2%), Karnataka (12.7%) and Delhi (10.5%) together hold over half of India's use (Figure 2). The brief reads this as adoption driven by the established technology workforce rather than broad consumer uptake, and describes the four states as home to Bangalore, Hyderabad, Chennai, Mumbai and Delhi NCR; Hyderabad is in Telangana, which is not one of the four (about 6% of India's use in the released data, this note's count).

**Software-heavy.** India ranks first of all countries in the share of use on software-related tasks, 45.2% of O\*NET-mapped tasks, ahead of Vietnam (42.1%) and Egypt (39.2%); the 45.2% is the Computer and Mathematical occupation group's share in Figure 3. Educational tasks also appear among the most common (Table 1, Figure 3), though Figure 3 puts the Educational Instruction and Library group at 11.6% of India's use, below its global average marker (about 15%, read from the figure, which prints no value for the global marks).

**Differences on the primitives** (Figure 4, India against the global average):

- Claude estimates 14.8 minutes of user time with AI for tasks it estimates would take a professional 3.8 hours without, which the brief calls a 15x speedup, against 15.4 minutes and 3.1 hours (12x) globally. The ratio is of the two averages (228 / 14.8 is about 15.4, this note's arithmetic), and both times are model estimates, not measured durations.
- Use is 51.3% work, 20.9% coursework and 27.8% personal, against 46%, 19.3% and 34.7% globally.
- Autonomy delegated to Claude averages 3.60 on the 1 to 5 scale, against 3.38.
- 84.6% of tasks could have been completed by the user alone, against 87.9%.
- Prompts need an estimated 12.2 years of education to understand, the same as the global average in Figure 4, and responses 12.5 years against 12.2; India ranks in the top 10% of countries on the education level of Claude's responses.
- Two panels of Figure 4 that the text does not discuss: Claude judged 64% of Indian tasks completed successfully, against 67% globally, and multitasking is 9% in both.

## How the brief interprets the results

The Implications section draws five conclusions: broader impact will require use beyond software and IT services; investing in AI can bring substantial productivity gains, which the brief says India is already extracting (the 15x estimated speedup); closing the gap between total and per-capita use requires addressing income, digital infrastructure and awareness outside the IT sector; AI autonomy appears to be serving Indian users well; and training in effective AI use could pay off, given the global correlation between prompt sophistication and response quality. For the fourth conclusion the brief cites India's higher autonomy score, longer baseline task times and "frequent use for tasks humans could do alone", although its findings section reports the opposite direction (84.6% of Indian tasks could be done alone, below the global 87.9%). The figures it reports for India are averages; it does not break outcomes such as task success down by autonomy level, and its text does not mention that India's task success rate in Figure 4 is below the global one. For context, the full report found that countries with higher usage per capita delegate less decision-making autonomy to Claude (Chapter 3), and it describes its primitives, including the time and education estimates, as directionally accurate estimates made by Claude rather than exact measures (Chapter 2), and states that the primitives "are not necessarily causal factors" in adoption (Chapter 3). The "productivity gains" in the Implications are the estimated speedups above; the brief does not measure output, wages or employment.

## Limitations

The brief inherits the full report's limits: one week of data, Claude-estimated primitives validated for direction rather than precision, and Claude.ai only (no API traffic). The brief itself reports no uncertainty for the India-versus-global differences. The released data (Hugging Face, `Anthropic/EconomicIndex`, release of 15 January 2026) give 95% confidence intervals for the country means ([[confidence-intervals-for-a-mean]] explains how such intervals are built from a sample mean and its standard error), and for India's estimated human time, AI autonomy and response education years they do not overlap the global intervals (this note's reading); those intervals cover sampling only, not error in Claude's classifications. The sample reflects people already using Claude.ai, concentrated in the IT sector, so the primitives describe that population rather than Indian workers or India's economy generally, and API and enterprise use, which IT services firms may rely on, is excluded. The brief is a model developer's report on use of its own product.

## Research questions

1. **Are the India-versus-global differences larger than sampling noise and classifier error?** The brief gives point estimates only (Figure 4). The released data's 95% intervals settle sampling noise for the averaged primitives; re-running the classifiers with another model or prompt wording, or comparing them with human coding of Indian conversations, would show whether the differences survive measurement error.
2. **Do the differences survive controlling for task mix?** India's use is more software-heavy than the global average. Comparing primitives within the same O\*NET tasks would show whether Indian users delegate more autonomy and bring longer tasks, or simply bring more coding tasks.
3. **Is higher delegated autonomy associated with better outcomes for Indian users?** The brief draws this conclusion from India's average figures (Implications). Comparing task success rates across autonomy levels within India would test it directly.
4. **Does use spread beyond the four leading states over time?** Tracking state shares across future Economic Index samples would answer whether adoption is broadening.

## How it connects

- **Source report.** All data and methods come from [[anthropic-economic-index-report-economic-primitives]], which Anthropic summarized in [[economic-index-new-building-blocks]].
- **A second country brief.** This note connects the brief to [[how-australia-uses-claude]], which applies the same primitives to Australia but on the February 2026 sample of [[anthropic-economic-index-report-learning-curves]]; global averages differ between the two samples, so the two briefs' figures are not directly comparable.

## References

- Appel, R. (2026). India Country Brief: The Anthropic Economic Index. Anthropic, 16 February 2026. https://www.anthropic.com/research/india-brief-economic-index (figure numbers in this note refer to the brief).
- Appel, R., Massenkoff, M., McCrory, P., et al. (2026). Anthropic Economic Index report: Economic primitives. https://www.anthropic.com/research/anthropic-economic-index-january-2026-report.
- Anthropic (2026). EconomicIndex dataset, release of 15 January 2026 (Claude.ai sample, 13 to 20 November 2025). https://huggingface.co/datasets/Anthropic/EconomicIndex.
