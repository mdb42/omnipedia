---
title: Can coding agents accelerate social science?
summary: A December 2026 post and Anthropic Institute working paper (No. 2026-03) reporting a preregistered randomized trial in which 400 of 960 quantitative social scientists not yet using coding agents received two months of Claude Max with Claude Code; after six months treated researchers had started about 14% more empirical projects than controls but had not submitted or posted more papers, and their papers' quality and effort, scored by Claude Opus 5.5, did not differ, while 248 self-selected early adopters produced more and higher-scored work; the study was funded by MIT Sloan, with Claude seats and tokens from Anthropic, where two of the three authors work.
tags: randomized controlled trial, social science, coding agents, Claude Code, research productivity, adoption, LLM grader
parent: anthropic-research
date: 2026-12-07
authors: Thomas Lyttelton, Maxim Massenkoff, Nathan Wilmers
source: https://www.anthropic.com/research/social-science-rct
---

Lyttelton (University of Kentucky), Massenkoff (Anthropic) and Wilmers (MIT Sloan and Anthropic) report a preregistered randomized trial among quantitative social scientists in the US and Canada (post of 7 December 2026; Anthropic Institute Working Paper No. 2026-03). Of 960 researchers not yet using coding agents, 400 got two months of free Claude Max with Claude Code, randomized by department. At six months they had started about 14% more empirical projects than the 560 controls but had not submitted or posted more papers (+3.5%, 95% CI −6.4% to +14.5%). Paper quality and effort, scored by Claude Opus 5.5, showed no effect, with tight confidence intervals. Treated researchers used AI mainly for coding steps. In the same period, 248 early adopters, who chose coding agents themselves, produced more and higher-scored work. Regular agent use among untreated participants rose from 20% to 40%.

The post, "Can coding agents accelerate social science?" (about 4,100 words), appeared on 7 December 2026; its suggested citation names The Anthropic Institute as the institution. The version of record is the working paper "Coding agents in the social sciences" (dated December 2026, main text and supplementary materials), which gives the design, the participant flow, the preregistration and the robustness checks. Its title page states: "This study was reviewed by MIT COUHES (protocol 2603001942) and funded by MIT Sloan. Anthropic provided Claude Max seats and analysis tokens, but no funding." The post says Wilmers and Lyttelton began the study as an MIT project and Massenkoff "helped initiate a collaboration in which Anthropic provided accounts and tokens." It is the follow-up to the baseline survey in [[coding-agents-in-the-social-sciences|Coding agents in the social sciences]] (May 2026).

## Design

- **Recruitment and eligibility** (working paper, Section 1 and Materials and Methods). The authors emailed 44,782 researchers between 18 February and 19 March 2026; 1,789 completed the baseline survey and 1,212 were eligible: doctoral students from the third year, postdocs, faculty and other research staff at US or Canadian universities, PhD after 1990 or still a student, quantitative, spending some time coding, and sharing an empirical paper from the previous six months. Most were told about the experiment, and its Claude accounts, in the recruitment email.
- **Assignment.** The 249 respondents who already used Claude Code, Cursor, Codex or comparable tools were classed as early adopters and not randomized. Of 963 randomized by department (772 departments), 400 were assigned treatment: two months of Claude Max and a Claude Code tutorial. After dropping a duplicate record and three who withdrew consent, the analysis has 400 treated, 560 control and 248 early adopters, 1,208 in all. A data-cleaning error admitted 44 respondents whose paper they said was not empirical; excluding the 17 whose papers were indeed not empirical does not change the results (Fig. S15).
- **Outcomes.** Surveys at baseline, three and six months; self-reported counts of empirical projects started and of "papers out" (submissions, resubmissions and posted working papers) in the previous six months; and LLM scores of a paper shared at baseline and at six months. Models are Poisson for counts and OLS for scores, controlling for discipline, career stage, prior AI use and the baseline outcome, with standard errors clustered by department (Fig. 2, Table S2).
- **Response.** At six months 84.8% of treated and 80.9% of control researchers answered the output questions, and 73.5% and 72.5% had a scored paper pair (Supplementary Text, "Robustness"); the post gives response to the six-month survey as 82%, 79% and 70% for early adopters.
- **Preregistration** (Materials and Methods). Three registrations on the Open Science Framework: a minimal plan on 25 March 2026 before treatment; the full analysis plan on 8 July, before the three-month survey; and an amendment on 29 September, before the six-month survey, which added a control for when the scored paper was drafted, redefined the instrumental-variable treatment as hours of Claude Code use, and "replaced the registered effort index with a holistic LLM rating." This note could not open the registrations themselves (the OSF API refused unauthenticated access) and relies on the working paper's account.

## The grader

An "automated grader (Claude Opus 5.5)" rated quality as the mean of six dimensions (importance, theoretical grounding, research design, data, execution and robustness, alignment of claims with evidence) and effort as what "a competent team using pre-2023 tools would have needed" relative to published papers in the discipline (post, "More and better research?"). The validation (Supplementary Text) used 1,562 open-access published papers, 751 of them by enrolled researchers, stripped of author and journal names. Quality separated flagship-journal papers from others (concordance 0.92), also for papers published after the model's training cutoff (0.94) and for papers whose journal the model could not name (0.89). Effort scores predicted team size, research assistants thanked and replication-package size on 491 papers. The validation papers were scored with an earlier model, Claude Opus 4.8, and the study's papers with Opus 5.5; on 131 papers scored by both, the scores correlate 0.96. No validation against expert human ratings of the same papers is reported; the amendment states that an expert-rated effort index "would require an unfeasibly large sample of expert judgments." Quality and effort correlate 0.80 across the 1,400 analyzed papers.

## Results

- **Adoption** (post, Figure 1). Regular coding agent use among untreated participants (controls upweighted, plus early adopters) rose from 20% in March to 40% in early October. Treated researchers reached 80% during the free period and 46% in October, against 27% of controls; 31% of treated and 14% of controls paid for Claude Max afterward. The authors note that the sample, recruited with the offer of a Claude account, likely overstates adoption in the wider population. The six-month question counted use through any interface, while earlier waves asked only about command-line agents (Fig. 1 note).
- **How AI was used** (post, Figure 4). Treated researchers were more likely than controls to use AI for data cleaning (34% against 25%), analysis (42% against 35%) and robustness checks (39% against 28%), with no difference in ideation or research design.
- **Output** (Table S2). Projects started rose 13.6% (p = 0.005; randomization-inference p = 0.005; Holm-adjusted p = 0.010), which the post and Figure 2 round to 14%. Papers out rose 3.5%, not distinguishable from zero. An instrumental-variable estimate puts one extra project in six months at about three more hours of daily Claude Code use (first-stage F = 15.9).
- **Quality and effort.** No detectable effect: 95% intervals from 0.10 SD below to 0.13 SD above zero for quality and from 0.08 SD below to 0.17 SD above for effort (working paper, Section 2).
- **Early adopters**, compared with controls by the same models net of baseline output, started 24% more projects and had 27% more papers out, with quality +0.28 SD and effort +0.24 SD (Figure 2). They were not randomized; the authors read the contrast with the treated group as suggesting positive selection into early adoption, together with a gain relative to their own baseline.
- **Bottlenecks and views.** Participants named finding and accessing data and writing, not coding, among the main constraints (Figure 7). Most attitude questions were not preregistered and are treated as exploratory; treated researchers were slightly more optimistic than controls, "marginally significant" (Figure 8).

## The sample, compared with the baseline post

The baseline post reported an analytic sample of 1,260 after its screener and the removal of incomplete responses; the working paper reports 1,212 eligible and 1,208 analyzed. The working paper's eligibility adds conditions the baseline appendix did not list as a screen (a PhD after 1990, some time spent coding, and a shared empirical paper), and its early-adopter definition includes nine users of other advanced tools; this may account for the difference, but neither document reconciles the two counts. The baseline note's figures (20% agent use, the subgroup gaps) are on the 1,260 sample.

## Limitations and open questions

- **Six months** may be too short for submissions; the authors say treated researchers may submit more later.
- **Self-reported counts** of projects and papers.
- **A model grader validated against proxies** (journal placement, team size) rather than expert ratings of the same papers, and with an earlier model for the quality validation.
- **A volunteer sample** recruited with the offer of a Claude account; reweighting to the population by discipline and career stage leaves the estimates close (projects started +14.8%, 95% CI 1.5% to 30.0%), and the working paper reports that the quality and effort effects become distinguishable from zero only in populations reweighted to be a full (quality) or 0.8 (effort) standard deviation more optimistic about AI than the sample.
- **Early-adopter comparisons are observational.**
- **Interest.** Two of the three authors work at Anthropic, which supplied the accounts whose effect is measured and whose model graded the papers; MIT Sloan funded the study.

## Research questions

1. **Do treated researchers submit more papers after a longer follow-up?** A twelve- or eighteen-month wave on the same panel would show whether the extra projects become papers.
2. **Does the LLM quality score agree with expert referees?** Blind expert ratings of a random sample of the scored papers would validate the grader on the study's own data.
3. **Would training in broader workflows close the gap with early adopters?** A trial arm that pairs access with instruction on data acquisition and writing, the bottlenecks participants named, would test the authors' suggestion that workflow change, not access, drives gains.
4. **Why do adoption gaps by gender and institution persist under random access?** Measures of time, support and research type at baseline would show what predicts continued use among the treated.

## How it connects

- [[coding-agents-in-the-social-sciences|Coding agents in the social sciences]] is the baseline survey of the same panel, on a larger analytic sample (see above).
- [[how-scientists-use-claude|AI for scientific discovery: How researchers use Claude]], cited in the post, reports patterns of Claude use across disciplines that the post calls consistent with its Figure 4.
- [[anthropic-economic-index-ais-impact-on-software-development|Anthropic Economic Index: AI's impact on software development]] studies coding-agent use in software work, the setting the post contrasts with research. The connection is the note's.

## References

- Lyttelton, T., Massenkoff, M., and Wilmers, N. (2026, December 7). Can coding agents accelerate social science? The Anthropic Institute. https://www.anthropic.com/research/social-science-rct
- Lyttelton, T., Massenkoff, M., and Wilmers, N. (2026, December). Coding agents in the social sciences. Anthropic Institute Working Paper No. 2026-03. https://www.anthropic.com/research/working-papers/2026-03/coding-agents-in-the-social-sciences.pdf
- Lyttelton, T., Massenkoff, M., and Wilmers, N. (2026, May 27). Coding agents in the social sciences. Anthropic. https://www.anthropic.com/research/coding-agents-social-sciences
- Brodeur, A., Valenta, D., Marcoci, A., et al. (2026). AI-assisted teams outperform AI-led teams but not human-only teams in assessing research reproducibility in quantitative social science. PNAS 123 (22): e2524747123. Cited in the post; not read for this note. https://doi.org/10.1073/pnas.2524747123
