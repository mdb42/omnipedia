---
title: Wellbeing and AI use: a study of 2,000 Claude users
summary: Anthropic's Societal Impacts team surveyed and interviewed 2,192 paid Claude.ai volunteers in March 2026 and 624 of them again in September, and reports that self-rated intentionality of AI use correlated with all four of its own wellbeing measures (r = 0.17 to 0.36), that amount of Claude.ai use showed almost no association with wellbeing, that average self-rated capabilities fell by 0.09 points on a five-point scale (0.27 among 18- to 24-year-olds) with no sign that changes in Claude use explained the fall, and that interviews scored by Claude as expressing resignation went with lower scores; the study is observational, its scales are new and unvalidated, and its sample leans to heavy users.
tags: wellbeing, surveys, interviews, usage data, young adults, self-determination theory, societal impacts
parent: anthropic-research
date: 2026-12-02
authors: Saffron Huang, Jerry Hong, Jane Leibrock, et al. (Anthropic)
source: https://www.anthropic.com/research/wellbeing-ai-use
---

Anthropic's "Wellbeing and AI use: a study of 2,000 Claude users" (2 December 2026) is an observational study of 2,192 Claude.ai users surveyed and interviewed in March 2026, 624 of whom answered again in September. Participants who reported using AI more intentionally scored higher on all four of the study's wellbeing measures (correlations of 0.17 to 0.36), and older participants used AI more intentionally. The amount of Claude.ai use (active minutes, days, conversations, tenure) showed no relationship to any score; among Claude Code users, more use went with slightly higher life satisfaction and capabilities. Average self-rated capabilities fell from 4.21 to 4.12 on a five-point scale over six months, and by 0.27 among 18- to 24-year-olds, with no sign that changes in Claude use explained it. The authors stress that the design "can't say whether wellbeing shapes AI use, AI use shapes wellbeing, or something else shapes both," and that the scales are their own, not validated ones.

The study comes from the Societal Impacts team (contributors Saffron Huang and Jerry Hong, co-leads, with Jane Leibrock, Mo Julapalli, Thomas Millar, Jake Eaton and others; Deep Ganguli and Michael Stern advised). It follows the team's interview study of about 81,000 users, which supplied the three areas it measures. This note follows the web page and the 47-page PDF with appendices A1 to A14 (read 23 December 2026).

## Design

### Sample and recruitment

A random sample of about 3% of Free, Pro and Max users worldwide with accounts at least a month old saw a dismissible banner on Claude.ai offering a 15-dollar gift card (appendix A1). Responses were collected from 23 to 31 March 2026, stopping after the target of 2,000; 2,362 people answered and 2,192 (93%) passed an attention check. Team and Enterprise users were not eligible. Compared with active Claude.ai users that week, participants had used Claude on twice as many of the previous 28 days (median 18 against 9) and were less often on the Free plan (41% against 65%); reweighting to match plan and activity moved scores by less than 0.06 points (appendix A1). Men were 77% of participants, women 14% (Table A3.1). Response rates among those who saw the banner are not reported.

For the September follow-up (2 to 14 September), all March participants who had not opted out were invited by banner and email, with a 5-dollar reward; 696 completed it, 653 matched their March records and 624 passed both attention checks, 28% of the March sample. Age, gender and March scores did not predict dropout, but people whose Claude use fell were more likely to drop out (Table 1 caption; appendix A10).

### Measures

- **Wellbeing.** Life satisfaction (one question) and three scores built from the authors' own statements, "loosely based on self-determination theory": capabilities, self-knowledge and relationships. The questions asked how people were doing in general, not how AI had affected them (appendix A1). Internal consistency was "low to moderate (Cronbach's alpha of 0.60 to 0.69)," and some items were saturated (92% agreed they were building new skills) ("Limitations").
- **Intentionality.** Four statements about deliberate choice, control over use, use out of habit and the ability to go a day without AI. A pilot of an established automaticity index (n = 229) found low agreement, which is why the authors wrote their own (footnote 1).
- **Interviews.** Each participant had a short interview with [[introducing-anthropic-interviewer|Anthropic Interviewer]] on one of the four areas, assigned at random.
- **Usage.** Active minutes, days, conversations and tenure on Claude.ai and Claude Code personal accounts, and conversation features (share of work chats, hostility to Claude, sycophantic replies, automation-style chats) from chats sampled in May, analyzed through Anthropic's privacy-preserving tool ("Anthropic Insights," appendix A2).

### Who classified what

Claude did the qualitative coding. The interview sentiment classifier from the 81,000-person study rated each interview on a 1 to 7 scale (appendix A4); Claude grouped answers about skills and relationships into themes ("bottom-up coding," Figures A4.2a and A4.2b); Claude Sonnet 4.6 scored each interview from 0 to 10 for augmentation and for resignation, using one-question prompts printed in appendix A8; and the usage features (sycophancy, hostility, automation) were Claude classifications. The report gives no comparison of any of these labels with human coding.

## Results

### How participants were doing

In March, 70% said life was going well or very well, a distribution the authors compare in shape with the World Values Survey's US and world samples while noting that the scales and wording differ (Figure 2, appendix A4). Ninety-two percent leaned positive on capabilities, 85% on self-knowledge and 60% on relationships. The sentiment classifier rated 80% of participants net positive about AI, 15% neutral and 6% negative; the same classifier rated 67% of the 81,000-person study's interviews net positive (appendix A4). In the bottom-up coding, 13% of those asked about skills said AI had weakened their abilities or made them feel dependent, and 48% of those asked about relationships said nothing had changed.

### The six-month change

Among the 624 who answered twice, the capabilities score fell by 0.09 points (effect size d = −0.16, significant after correction), and the other scores did not change significantly (Table A4.1). The fall was largest for "I'm building new skills and knowledge" (−0.12), which the authors read as possibly "a perceived slowdown in capabilities growth more than a decrease in the absolute level." Rising Claude.ai use went with slightly rising capabilities (standardized β = 0.13), significant when correcting within capabilities but not across all scores (appendix A10). The authors name September's school and job starts as a timing factor and state that without non-users or a causal design they "can't attribute this to AI as opposed to broader trends."

### Intentionality and age

Intentionality correlated with self-knowledge (r = 0.36), relationships (0.29), capabilities (0.21) and life satisfaction (0.17), and these shrank only slightly with age and gender held fixed (Table A5.1). Because the four wellbeing scores correlate with each other, the authors tested for a general tendency to rate oneself favorably; under two such checks, the links with self-knowledge and relationships held and those with capabilities and life satisfaction "were less robust" (Table A5.3). Age correlated with intentionality at r = 0.26, and at 0.20 with the wellbeing scores held fixed.

### Skill change, augmentation and resignation

Participants interviewed about skills who mentioned a skill improving or a new skill reported higher capabilities (+0.33 and +0.27 standard deviations); those who mentioned a skill worsening reported weaker relationships (−0.34) but not clearly lower capabilities (−0.17, p = .20), used AI less intentionally and were younger (25% of 18- to 24-year-olds against 7% of those 45 and over) (Section 3; Table A6.1). Interviews scored higher for augmentation went with slightly higher scores on all four measures (β = 0.09 to 0.17), and those scored higher for resignation with lower scores (β = −0.10 to −0.15) (Table A8.1). The authors set out explanations in both causal directions and a possible loop, and report no clear evidence of the loop in the longitudinal data (appendix A12).

### Usage

Active time, conversation volume and tenure on Claude.ai showed no relationship to any score; among Claude Code users, more minutes and days went with higher life satisfaction (β = 0.12 and 0.11) and more minutes with higher capabilities (0.13), and the heaviest 5% or 1% of users showed no sign of lower wellbeing, though these groups were small (Table A9.1). Higher capabilities went with more work use of personal Claude.ai accounts (β = 0.17), more automation-style use (0.08), fewer sycophantic replies (−0.08) and less hostility to Claude (−0.09) (Table A11.1). Women were less likely to use Claude Code (14% against 36%); in the spring, 8% of women's conversations received clearly sycophantic replies against 2.6% of men's, a gap that shrank to about 2 points after accounting for conversation type and fell to 1% and 0.5% by September (appendix A11). The report does not say what model or product change, if any, came between the two measurements.

## The written instruments

The study's measurements are written statements and prompts, all printed in the appendix: the survey statements (A13), the interview questions (A14) and the two scoring questions given to Claude Sonnet 4.6, for example "Does the participant express resignation or reluctant acceptance about their own AI use -- a sense that they feel they have little real choice, or are going along with it despite reservations?" (A8). The interviewer itself is a prompted Claude model, which introduced the study as being about "how you use technology day-to-day" (A1). The report does not test alternative wordings of any of these.

## Limitations and open questions

The authors list five limitations ("Limitations"): correlation, not causation; their own, unvalidated measures; self-report; selection (paid volunteers, heavier and paying users, 28% retention, no non-user comparison, Claude Code users underrepresented); and timing (seasonal change, six months possibly too short, usage features from May). To these this note adds:

- **Unvalidated classifiers.** Augmentation, resignation, sentiment, skill themes and the usage features are Claude's labels without reported agreement with human coders, and one classifier (sentiment) and the interviewer are Anthropic tools applied to Anthropic's users.
- **Small effects.** Most associations are standardized coefficients near 0.1, in a sample of about 2,000; refitting with only participants who identified as men or women moved no standardized coefficient by more than 0.04 but moved three cells across the significance line "by small amounts" (appendix A2).
- **Interest.** The study is a developer's account of whether its product is good for its users. The authors publish the instruments and coefficient tables, and say they are piloting external researcher access to usage data.

## Research questions

1. **Does the fall in capabilities appear without Claude?** The planned study of young adults "whether or not they are Claude users" would supply the missing comparison group.
2. **Is intentionality a cause or a marker?** The product test the authors describe, letting users tell Claude how they want to interact and having it remember, is a randomized handle on intentionality if it is assigned rather than chosen.
3. **Do the scores hold with validated scales?** Running established measures of basic psychological needs beside the study's items would test whether the new scales measure what their names say.
4. **How accurate are the interview scores?** Independent human scoring of a sample for augmentation and resignation would give agreement rates for the coefficients in Section 3.
5. **What reduced sycophantic replies between spring and September?** Linking the fall to model versions would show whether a training change, rather than user behavior, drove it.

## How it connects

- The three wellbeing areas come from Anthropic's interview study of about 81,000 users (*What 81,000 People Want from AI*, March 2026, which has no note of its own here), whose sentiment classifier is reused; the same interviews' economic themes are in [[what-81-000-people-told-us-about-the-economics-of-ai]].
- [[how-people-use-claude-for-support-advice-and-companionship]] (June 2025) measured affective use and sentiment within conversations and stated that it did not measure wellbeing; this study is the team's first direct survey of wellbeing, a connection this note draws.
- The researcher access program mentioned in the conclusion is described in [[enabling-independent-research-on-how-people-use-claude]].
- The automation and augmentation categories applied to conversations here are the Economic Index's ([[anthropic-economic-index-report-economic-primitives]]).
- Concern about skill loss connects to [[how-ai-assistance-impacts-the-formation-of-coding-skills]], a randomized study of skill formation with AI assistance (this note's connection).

## References

- Huang, S., Hong, J., Leibrock, J., Julapalli, M., Millar, T., Eaton, J., Larsson, C., Handa, K., Lubinski, C., Linthicum, R., Farina, A., Zhang, M., Tuchowska, M., Ganguli, D., and Stern, M. (2026, December 2). *Wellbeing and AI use: a study of 2,000 Claude users*. Anthropic. https://www.anthropic.com/research/wellbeing-ai-use. PDF with appendices (47 pp.): https://assets.claude.com/98080aa210e7f161968ae0e25dc88591353d2c10.pdf
- Huang, S., et al. (2026, March 18). *What 81,000 People Want from AI*. Anthropic. https://www.anthropic.com/features/81k-interviews
- Ryan, R. M., and Deci, E. L. (2000). Self-determination theory and the facilitation of intrinsic motivation, social development, and well-being. *American Psychologist*, 55(1), 68–78.
