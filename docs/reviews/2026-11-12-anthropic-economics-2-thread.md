# Review memos: Economic Index reports and studies (2026) thread

Reviews of the notes in the Anthropic Research collection's Economic Index reports and studies (2026) thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## announcing-the-anthropic-economic-index-survey

### Review memo: announcing-the-anthropic-economic-index-survey (Anthropic Economic Research, 22 April 2026)

**Verdict: ship after fixes made.** The note was accurate about the post. The main fix is that its account was frozen at the announcement: the survey's first results (Cadences, 26 June 2026) supply most of the methods the post omits (sample size, linking, representativeness, structured questions, model coding), and show the survey is not purely qualitative. One attribution was tightened (Clio).

**Version of record.** The anthropic.com post, fetched live on 12 Nov 2026; text identical to the vault extract (fetched 9 May 2026). No PDF, no revision notice. The live page now lists "The AI expectations gap" (16 Oct 2026) as related; that report uses a Morning Consult panel and a staff poll, not this survey, so it is not later work on this survey. The survey's own first results are in "Anthropic Economic Index report: Cadences" (26 June 2026), web and 33-page PDF, Chapter 3 (pp. 19 to 30) and its footnotes read in full; the 15-page Cadences appendix searched for survey methods.

**Blind summary (written before opening the note).**
- Question: none tested; an announcement of a monthly survey, run through Anthropic Interviewer, of how AI is changing people's work and what they expect.
- Method: each month a "small, randomly selected group" of users with personal accounts at least two weeks old; rotated monthly; invited by banner (claude.ai; the FAQ adds Cowork) or email for mobile users ("primarily" in the body, "only" in the FAQ); questions on work, observed changes, one-year expectations, ten-year hopes; to be combined with usage data "in a privacy-preserving way" (linked to Clio).
- Results: none.
- Main limitation: no sample size, response rate, weighting or coding method; personal accounts only; run by the vendor inside its own product.
- Takeaway: first-hand accounts, collected monthly, "can surface change before it shows up in aggregate labor market data".

**Where the note differed from my summary.**
- "analyzed through the privacy-preserving methods of Clio" was stronger than the post, which says "in a privacy-preserving way" and links the Clio paper. Fixed with the post's words.
- The note blended the body's and FAQ's invitation channels; the two differ (Cowork; "primarily" versus "only" on mobile). Recorded.
- No later work. Added a "First results (June 2026)" section.

**Edits made.**
- Summary (frontmatter): "Claude users" became "personal Claude accounts"; added that the post gives no sample size, response rate or coding method and that the first results describe a linked sample of about 9,700 that is not representative.
- Intro: says the note also summarizes the methods given with the first results.
- Clio sentence: replaced with the post's phrase and the fact of the link.
- Invitation bullet: added the body-versus-FAQ difference.
- Limitations: added that the December 2025 study invited everyone over one week while the monthly survey samples at random, so the two are not drawn the same way.
- New "First results (June 2026)" section: banded closed-ended questions besides open-ended ones; linking window, up to 20 sessions across Claude.ai, Cowork and Claude Code, exclusion of under five sessions, "about 9,700"; no number invited, completions before linking, response rate, or weighting described; "is not representative of the general population" with the occupational and gender figures; free text tagged by a classifier, transcripts "only read by another instance of Claude", no human validation described.
- RQ1 and RQ4: one sentence each on what the first results now report. No renumbering.
- References: added Cadences.

**Sentence the authors would most object to.**
- Before: "Combined with Claude usage data, analyzed through the privacy-preserving methods of Clio ..." (attributes a specific method the post does not name).
- After: "Combined with Claude usage data 'in a privacy-preserving way' (the phrase links to the Clio paper) ...".

**Skeptic's strongest objection.** A survey of a vendor's own users, recruited inside its product, interviewed by its model, coded by its model, unweighted and with no response rate, cannot measure "the economy"; at most it measures that user base, and early signals from it may reflect who is selected (heavy users, coders, managers) rather than change in the labor market. Does the note equip the reader? Yes, now: the frame, the exclusion of enterprise accounts and infrequent users, the stated non-representativeness with the occupational skew, the missing response rate and weighting, and the model-only coding are all stated, alongside the post's own claim. The note does not argue the objection.

**Roles skipped.** Interpretability researcher and alignment researcher: no claims about model internals, no threat model. Methodologist applied to the first results rather than to the post, which has no measurements (stated in the note: "reports no results").

**Pre-mortem.** A reader cites the survey as a random-sample, qualitative barometer of workers' experience, then compares its monthly numbers with the December 2025 81,000-interview results as if both were drawn the same way. Addressed: the note now says the first results are from a non-representative linked sample with closed-ended items, and that the December study was recruited differently.

**Checked against the source.**
- Post: "a monthly survey conducted through Anthropic Interviewer"; "often with meaningful delay"; "substantial uncertainty"; "on a cadence that can identify changes as they emerge"; "a rich new corpus of qualitative data"; "surface change before it shows up in aggregate labor market data"; "small, randomly selected group"; "personal account at least two weeks old"; banner and email wording in body and FAQ; FAQ questions; use of data; supplemental privacy policy; opt-in de-identified quotes; companion link "an economic lens" and "in December".
- Cadences (web; PDF pp. 19 to 30; web footnotes 2, 15): linking window and session sampling; "about 9,700"; "is not representative of the general population"; about 30% computer and mathematical vs 4%; management 23% vs 7%; women 12% of linked sample; five bands, "entirely on its own", "almost none" to "nearly all"; final open-ended question and classifier tagging; "are only read by another instance of Claude".
- focus-areas link: its note (lines 27, 59) describes the survey as a monthly source; consistent.

**Could not verify / not read.**
- Monthly fielding after June 2026: I did not find later reports using the survey besides Cadences (one targeted search). The Anthropic Public Record survey (Cadences footnote 14, "nationally representative survey of more than 50,000 Americans") is a separate instrument; not read.
- Supplemental Anthropic Interviewer privacy policy: not read.
- Secondary write-ups found in search (scalevise.com, blockchain.news, fourweekmba.com, dev.to) were not read; they are news summaries.

**Outside sources added (read in full).** None beyond Anthropic's own Cadences report.

**Statements on the collection page or evidence map contradicted.** None. The collection page lists the note by title; the evidence map does not cite it; the focus-areas note's description remains accurate.

announcing-the-anthropic-economic-index-survey	research-1	Added first results (Cadences, June 2026): linked n about 9,700, not representative, banded questions, model coding unvalidated; Clio attribution tightened


## anthropic-economic-index-report-learning-curves

### Review memo: anthropic-economic-index-report-learning-curves

**Verdict:** ship after fixes made.

#### Version of record

- Main PDF dated 24 March 2026 (cdn.sanity.io ...4053bf34..., byte-identical to the vault's `Economic-Index-5-v2 (1).pdf`), 20 pp. Web page text and footnotes 1-11 match (web numbers consecutively).
- Appendix: two copies, 23 March (...f065d6e6...) and 24 March (...a3cdcd9e...), 6 pp.; they differ only in wording ("Our analysis is based on" vs "Our results are based on"; "In the analysis described in Chapter 2" vs "When we analyze log-level data"). Read the 24 March copy in full; it was not previously read for the note.
- Released data: HF `release_2026_03_24` (aggregated raw CSVs for Claude.ai and 1P API plus `data_documentation.md`); no tenure or model-choice fields.

#### Blind summary

1. Question: how did Claude usage change Nov 2025 -> Feb 2026, and do model choice and user tenure relate to task value and success?
2. Method: 1M Claude.ai (Free/Pro/Max) + 1M 1P API records, 5-12 Feb 2026, classified by Claude into O*NET tasks and primitives; tenure = signed up >= 6 months; linear regressions of Claude-judged success on high tenure with task, model, use-case, country FEs.
3. Results: top-10 task share 24% -> 19% on Claude.ai; task value $49.3 -> $47.9; Opus +1.48 pp per $10/hr (Claude.ai) vs +2.79 (API); success 73.1% vs 66.7% in Table 2.1; regression ~4.7 raw, ~3.1 with task FE, ~3.8 full (read from Figure 2.4).
4. Limitation: success is Claude's own Yes/No judgment with no reported validation; tenure confounded with selection, survivorship and the Super Bowl influx of new users; one week; O*NET vintage change.
5. Takeaway: "consistent with learning-by-doing"; possible channel for skill-biased change.

Differences from the note: the note matched on the main numbers and already carried selection/survivorship and the 6.4 vs ~5 discrepancy. It lacked the appendix (sample frame, success prompt), the O*NET vintage change, the classifier-validation gap, the Super Bowl effect on the low-tenure group, the intervals, the fact that task FE removes about a third of the raw gap (against the summary's "not explained by their task selection"), and it asserted Table 2.1 was Claude.ai, which the report does not say.

#### Edits made

1. Version paragraph: appendix read, two dated copies.
2. Data: Free/Pro/Max plans; 1M API records as single prompt-response pairs; Team/Enterprise and third-party platforms not in the listed frame; classification by Claude, model unnamed, no human-agreement figures in this report.
3. Success prompt quoted from appendix Table A.1.
4. Computer & Math 35%: dropped "still"; added 2019 vs 2010 O*NET-SOC caveat (fn 3).
5. 49% coverage: clarified as tasks appearing in usage, cumulative since Jan 2025, plus 24% / 7% thresholds (Appendix Figure A.2); measure-vs-claim sentence.
6. Collaboration: 52% -> 53% Claude.ai augmentation; API automation 75% -> 68% (Figure 1.3, Appendix Figure A.3); shares are Claude's classifications; 14% / 18% marked as relative changes, Figure A.1 recoded to 2019 codes.
7. Tenure definition: footnote 10's robustness not shown; low-tenure group includes Super Bowl first-time users (fn 11); removed the unsupported "on Claude.ai" and noted the platform is unstated.
8. Figure 2.3: "almost one year" is a fitted slope; binned points level off after a year (read from figure).
9. Regressions: point estimates and 95% intervals read from Figure 2.4; no sample size or SE method given; privacy-threshold cell dropping; associations only. "full controls" described as fixed effects.
10. Added the summary's stronger claim ("not explained by their task selection, country of origin, or other factors") with our arithmetic that task FE removes about a third of the raw gap.
11. Limitations: success classifier unvalidated in this report, "directional accuracy" from the previous report (quote verified in the January PDF), possible classifier-driven gap; new "Comparisons over time" and "Released data" items; privacy-cell dropping added to the raw-estimate item; removed "Appendix not reviewed".
12. References: appendix URL; HF folder.

#### Sentence the authors would most object to

- Before: none strongly overstated; the note's weakest sentence was "Table 2.1 compares the groups on Claude.ai" (unsupported). After the edit, the authors might object to "task fixed effects remove about a third of the raw difference ... task choice accounts for part of the gap"; it is marked as our arithmetic from Figure 2.4 and is consistent with their own "brings it closer to 3 percentage points".

#### Skeptic

Strongest objection: a model-judged success rate, compared across self-selected and survivorship-filtered cohorts in one week that included an advertising-driven influx of first-time users, cannot distinguish learning-by-doing from who stays, and the developer reports it as "most strikingly" a learning signal while releasing no data to check it. The note now gives all of those facts (grader, no validation figures, Super Bowl, survivorship, no released tenure data, no within-user comparison) without arguing the objection.

#### Roles skipped

- Interpretability researcher: no claims about internals; no mental-state language beyond "learned", which is the report's and attributed.
- Alignment researcher: no threat model or trained system under study; later-work check done (no later revision of this analysis found; the 81,000-respondent note links it).

#### Pre-mortem

Most likely misleading use: citing "experienced users are 10% more successful" as a measured skill effect. The note now carries, in the same section, the relative vs pp framing, the controls' effect, the grader, and the association-only status.

#### Numbers and quotes checked

- Introduction / Chapter 1: 5-12 Feb 2026; 24% -> 19% (Figure 1.1 labels); API 28% -> 33% (Discussion); coursework 19 -> 12, personal 35 -> 42 (Figure 1.2); fn 4 5 pp / 12 pp; 35% (fn 3 vintage); 49%; augmentation 52 -> 53, automation 45 -> 44 (Figure 1.3); API 75 -> 68 (A.3); 14% / 18%; management 3% -> 5%; $49.3 -> $47.9, US $37.3 (Figure 1.4); Table 1.1 rows (rendered: 12.21 -> 11.92; 3.38 -> 3.41; 185.53 -> 183.77; 15.35 -> 14.30; 12.09 -> 12.24; p-values in caption); fn 7 300 times / 2x; Lorenz Gini states 0.37/0.31/0.29, countries 0.48/0.46/0.50; top-5 states 30 -> 24%; 5-9 vs 2-5 years (fn 8); top-20 countries 45 -> 48%.
- Chapter 2: 51% Opus; +4.4 / -6.5 pp (Figure 2.1); 55% vs 45%; 34% vs 12%; slopes +1.48 / +2.79 (Figure 2.2 printed); Table 2.1 (rendered): directive 38.1 vs 29.4, work 41.6 vs 48.9, personal 44.3 vs 40.3, success 66.7 vs 73.1, top-10 22.2 vs 20.7, education 11.5 vs 12.3; Figure 2.3 text 44% / 38%; Figure 2.4 read from plot; quotes "is not due to simple factors like language or the task being performed", "One intriguing potential explanation", "may already be unfolding", "more imminent transformation of work for the associated jobs", "which brought many first-time users".
- Appendix: sample frame and API record definition; privacy-cell dropping; Table A.1 success prompt.

#### Could not verify / not read

- Which platform(s) Table 2.1 and Figure 2.4 cover; regression N; SE computation; classifier model.
- Internal inconsistency (memo only): summary says "10% fewer personal conversations" (Table 2.1: 44.3 -> 40.3, a 9% relative fall) and Table 2.1 vs Figure 2.4 raw success (6.4 vs ~4.7 pp; already in the note).
- Outside work: searches found only summaries (a businessdatasolutions.github.io wiki page, a marketnews page); no published critique or replication found; none read or cited.

#### Collection page / evidence map

The collection page only lists the note; nothing contradicted. The evidence map does not cite this note.

anthropic-economic-index-report-learning-curves	research-1	appendix read; sample frame, success prompt, classifier-validation and O*NET-vintage caveats; Figure 2.4 intervals; task FE removes a third of raw gap; Table 2.1 platform unstated


## how-ai-assistance-impacts-the-formation-of-coding-skills

### Review memo: how-ai-assistance-impacts-the-formation-of-coding-skills (Shen and Tamkin, arXiv 2601.20245v2)

**Verdict:** ship after fixes made.

**Version of record.** arXiv v2 (1 February 2026; PDF in the vault), compared word by word with v1 (28 January 2026). The only differences are Table 1 typos (for example the control's 7+ years count, the 0-2 async-quiz cell) and the OSF link (v1 linked the project page pk6a5; v2 links the registration w49e7). arXiv comment: "V2: Fixed typos in Table 1 (Balance Table), corrected osf link". Also read: the Anthropic summary post (vault extract), the OSF registration w49e7 with its full revision history through the OSF API (original 9 June 2025; revisions 10 June and 5 August 2025, two on that date), and the GitHub repository README. No proceedings version found.

**Blind summary (from the PDF before opening the note):**

1. Question: does AI assistance speed up a coding task that needs a new skill, and does it reduce learning of that skill?
2. Method: between-subjects randomized experiment, 52 crowdworker developers (26/26; 58 invited, 53 completed, 1 excluded by a preregistered rule), Python Trio library, 35 minutes for two tasks, treatment had a GPT-4o chat sidebar, then a 14-question, 27-point quiz without AI; four pilots (two platforms) fixed non-compliance and local item dependence; screen recordings of 51 annotated by the authors.
3. Results: quiz 4.15 points lower with AI (d = 0.738, p = 0.010; adjusted for warm-up time d = 0.725, p = 0.016); task time not significantly different (p = 0.391); exploratory: largest gap on debugging; control met more errors (median 3 vs 1); six interaction patterns of 2 to 7 people each, high scorers 65 to 86%, low scorers 24 to 39%.
4. Main limitation: small sample, one library, one hour, immediate quiz designed by the authors, chat assistant (not agentic, not Claude), crowdworkers without job incentive; patterns observational.
5. Main claim: AI-assisted completion of a learning task reduced immediate mastery without a significant speed gain, and how people used AI was associated with how much they learned.

**Where the note differed.** The note was accurate and careful on almost every number, and already flagged GPT-4o, the exploratory status of Figure 8, and the small clusters. Differences: (a) the summary's "scores 17% lower" reads as a relative drop; the paper's 17% does not follow from its own 4.15/27 (15.4%, our arithmetic), and the post's 50 vs 67 is a 17-point gap in percentage points; (b) the note repeated the post's "mostly junior" without noting that the paper's Table 1 shows 29 of 52 with 7+ years and only 4 with 1 to 3 years; (c) nothing on how the preregistration relates to the paper; (d) no interval for the effect; (e) the six patterns sum to 24 of 25 recordings, unremarked; (f) internal ethics review not mentioned.

**Edits made:**

- Summary: "scores 17% lower" replaced by "4.15 points lower on a 27-point quiz, which the paper reports as 17%".
- Introduction: registration ID; v1/v2 differences; internal ethics review (Appendix A.1), no external board mentioned.
- Participants: Table 1 experience counts (29/19/4) set against the post's "mostly junior"; the paper's own "Most participants are professional programmers" (Figure 17 caption).
- New subsection "Preregistration": original filing (100 participants, five tasks, 16 questions), 10 June revision (50, two, 14 questions, 27 points), August revisions (Scale to Surge; RQ3 on interface changes dropped; secondary analyses revised); primary tests reported; secondary analyses (heterogeneity by skill and by self-reported generation habit, causal forests) and the FDR correction not reported; the revised timing field "Registration following analysis of the data" beside the field saying data not yet collected.
- Results: our arithmetic 15.4%; Figure 6 means (about 50% and 65%) and effect interval (about 0.2 to 1.2 s.d.) read from the figure; wide-interval sentence.
- Six patterns: 24 of 25; patterns coded by the authors with no reported second coder; self-selected patterns may differ in prior skill.
- Limitations: author-designed quiz validated in own pilots; internal ethics review; registration revised and differing in secondary analyses; no outside replication found.
- References: registration dates and the v1 project link; the post's "mostly junior" flagged as unsupported by Table 1.

**Sentence the authors would most object to.** Before (summary): "the AI group scores 17% lower on a follow-up quiz". The paper says "a 17% score difference" on a 27-point quiz; "17% lower" invites reading it as a relative drop (which would be about 23%). After: "scores 4.15 points lower on a 27-point follow-up quiz, which the paper reports as 17%". (Second candidate, now resolved: attributing "mostly junior" without the Table 1 counts.)

**Skeptic's strongest objection:** a single small study (26 per arm) by the developer's fellows program, with an author-built quiz given minutes after the task, a preregistration that was revised and whose secondary analyses go unreported, and an effect interval that runs from small to very large, cannot support the post's workplace advice ("Managers should think intentionally..."). The note now gives the sample, the interval, the quiz's origin and timing, the registration history and the internal ethics review. Interest family: the result is unfavorable to AI assistance in general and the assistant was GPT-4o, so a commercial-interest objection is weak; noted, not argued.

**Roles skipped:** interpretability researcher (no claims about model internals); only the last question (mental-state language) applied, and the note uses "cognitive offloading" as the paper's term, defined.

**Alignment researcher:** the motivating risk (human ability to oversee AI-written code, citing Bowman et al. 2022) is stated in the note; no later work re-analyzing the study was found.

**Pre-mortem:** a reader cites "AI use makes junior developers learn 17% less" as a general result. Fixed by: points not percent in the summary; experience counts showing the sample was mostly experienced; the interval; the one-library, one-hour, immediate-quiz conditions; the registration caveats.

**Checked against the source:**

- Abstract, Sections 1.1, 4.1 (GPT-4o; full solution available), 4.2 (14 questions, 27 points, code writing excluded, five quiz versions), 4.3 (35 minutes, as fast as possible, inclusion criteria, 150 USD flat, 58.5-minute average), 5.1 (35%, about 25%, Pilot D d = 1.11 p = 0.03 and d = 1.7 p = 0.003, d = 0.85 assumption), 5.2.1 (58 invited, 53 completed, 1 excluded), 5.2.2 (4.15 points, 17%, d = 0.738 p = 0.01, d = 0.725 p = 0.016, 4 of 26 controls unfinished, n = 4 novices), 6 (51 recordings; six patterns and n), 6.1 (up to 11 minutes; up to six minutes per query; median 19 minutes; 79/51/9/4/4 queries; 21 of 25 and 16 of 25; paste n = 9, retype n = 9, hybrid n = 4), 6.2 (Table 4 medians; 12 error-free, 2 controls), 6.4 quotes "lazy" and "there are still a lot of gaps in (their) understanding", 7 (19.5 vs 23 minutes; 65-86% and 24-39%), 7.1 limitations, Appendix A.1, B.1, footnotes 2 to 5.
- Rendered page 7 (Table 1) and page 10 (Figures 6 and 7) as images; table counts verified; Figure 6 values read from the plot.
- Post: 50% vs 67%; "mostly junior"; "relatively small"; footnote 1 "likely to be more pronounced"; no causal claim for patterns.
- OSF: all four response versions read field by field.

**Could not verify / not read:** the paper's power calculation for d = 0.85 (not in the registration text I read; may be in an attached file); when the main study ran relative to the August 2025 revisions; why the Discussion's control mean (23 minutes) differs from Figure 6's plotted mean (about 24.7; perhaps a median). Found but not read or not citable as published critiques: personal blog reviews (jenniferplusplus.com, smbadiwe.github.io, engineerscodex.com) and press coverage; no LessWrong or Alignment Forum post found.

**Internal inconsistencies (memo only):** introduction says some participants spent "more than 30% of the total available task time" composing queries (up to 15 queries), Section 6.1 says up to 11 minutes, Discussion says "e.g., 10 minutes"; Figure 20 caption lists "code writing" though Section 4.2 excludes it; Appendix B.3 says the AI group's average completion was faster though the difference is not significant.

**Collection page / evidence map:** the collection page lists the note by title only; the evidence map does not cite it. The AI Fluency Index note's description ("the effect of AI-produced code on learning") is not contradicted. No contradictions.

how-ai-assistance-impacts-the-formation-of-coding-skills	research-1	Preregistration history and unreported secondary analyses; 17% vs 4.15/27; "mostly junior" vs Table 1; effect interval; 24 of 25 in patterns


## how-ai-is-transforming-work-at-anthropic

### Review memo: how-ai-is-transforming-work-at-anthropic (Huang et al., Anthropic, 2 December 2025)

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post (vault extract fetched 9 May 2026; no long-line failures) and the published questionnaire (Claude_at_Work_Survey.pdf, read in full). No arXiv or longer technical version exists. Figure values are images in the post; the numbers used are those printed in the text.

**Blind summary (from the post and questionnaire before opening the note):**

1. Question: how is AI use changing work for Anthropic's own engineers and researchers?
2. Method: August 2025 named (non-anonymous) survey of 132 staff (68 via Slack posts, 64 of 207 directly messaged, 31%), 53 interviews with the first respondents, and Clio analysis of 200,000 internal Claude Code transcripts from February and August 2025; classifier model and validation not stated.
3. Results: self-reported use 28% to 59% of work and productivity +20% to +50% over 12 months (key findings round to 60% and "2-3x"); 27% of Claude work would not otherwise have been done; most can "fully delegate" only 0-20%; transcripts: model-rated complexity 3.2 to 3.8, max consecutive tool calls 9.8 to 21.2, human turns 6.2 to 4.1; feature work 14.3% to 36.9%, design/planning 1.0% to 9.9%; 8.6% papercut fixes.
4. Main limitation: convenience and purposive sample of the developer's own staff, non-anonymous, retrospective recall, self-rated productivity; usage shares are proportionate, not volumes.
5. Main claim: AI is changing engineering work at Anthropic (more output and breadth) while raising concerns about skill atrophy, supervision, mentorship and careers.

**Where the note differed.** Accurate on every number, and its limitations section already carried the appendix's caveats in the authors' words. Differences: "In December 2025 ... turned the question on its own staff" dated the study by its post; "with the gap between them discussed openly" was the note's favorable characterization; nothing on who classified the transcripts or whether that was validated; the 67% merged-PR figure was presented without saying it is not measured in this study; the authors' statement that the usage data "corroborate" the survey and "seems plausible" to drive productivity was not reported, nor that usage measures are not productivity measures; the questionnaire's name field (Q1) was not mentioned.

**Edits made:**

- Opening: "In a post of 2 December 2025" (data are from August 2025).
- Second paragraph: removed "discussed openly"; added blog post without peer review, developer studying its own staff and product, data unreleased except the questionnaire.
- Survey bullet: questionnaire Q1 asks for the respondent's name.
- Usage-data bullet: split of transcripts between months, classifier model, and validation against human coding not reported.
- Usage and productivity: 67% PR figure not measured here, no period or data, linked to an outside newsletter; self-estimates; "12 months ago" answered from memory in the same survey.
- Usage data: the authors' "corroborate" and "seems plausible" quoted and attributed; usage measures (model-rated complexity, tool calls, human turns) are not output or productivity and no linking test is reported.
- Limitations: no outside analysis or replication found.
- Connections: link to the skill-formation experiment, marked as the note's connection (the post predates it).
- References: the newsletter source of the 67% figure listed as not read.

**Sentence the authors would most object to.** Hard to find one; the note is faithful. The authors might object to the new sentence that the usage measures "are not of output or productivity" as understating their corroboration claim; it is stated as a description of what was measured, beside their own words. Before/after for the earlier fault: "with the gap between them discussed openly" (an evaluation of the authors) became a factual statement of genre and data availability.

**Skeptic's strongest objection:** a company's named survey of its own employees about its own product, sampled partly through internal channels and analyzed with its own unvalidated classifier, cannot distinguish real productivity change from enthusiasm, social desirability and recall bias, and its headline 50% figure is the kind of number that also markets the product. The note now gives the sampling, response rate, non-anonymity (questionnaire Q1), recall design, unvalidated classification, the external-source status of the 67% figure, and the authors' own caveats.

**Addendum checks:** who classified: Clio, model not named, no validation reported (now in the note). Sample frame: Anthropic staff in research and engineering roles, August 2025, Claude Code transcripts from two months; the authors say the findings "likely don't generalize". Measure versus claim: kept self-reported productivity, usage share and transcript metrics distinct. Estimates on estimates: no wage multiplication here; averages from binned answers computed by an unstated method (already in the note). Comparisons over time: the February/August comparison uses proportionate samples (in the note); whether the classifier was the same in both periods is not stated. Released data: none beyond the questionnaire. Outside work: none found.

**Roles skipped:** interpretability researcher (no model-internals claims). Alignment researcher: largely not applicable (no threat model; the "paradox of supervision" is reported in the note as an interview theme).

**Pre-mortem:** a reader cites "Anthropic engineers are 50% more productive with Claude" as a measured result. The note now states it is a binned self-estimate from a named survey of selected staff, with recall for the earlier year, and that the transcript data do not measure productivity.

**Checked against the source:** introduction (privileged position; Sonnet 4 and Opus 4); Key findings (60%, 50%, "2-3x", 27%, 0-20%); Survey data (132; 55%, 42%, 37%; 28% and +20%, 59% and +50%; 67% merged PRs; 14% above 100%; time and output; 27%; 44%; "fully delegate" interpretation); Qualitative interviews (53; delegation criteria quotes; "paradox of supervision"; "my ability to safely use AI for the tasks that I care about"; about half unchanged collaboration; "70%+ to being a code reviewer/reviser rather than a net-new code writer"); Claude Code usage trends (200,000; 3.2 to 3.8; 116%, 9.8 to 21.2; 33%, 6.2 to 4.1; 14.3% to 36.9%; 1.0% to 9.9%; 8.6%; 54.6%, 7.5% and 7.4%, 48.9%, 51.5% and 12.7%); Appendix Limitations (68; 20 teams; 5-10 per team; 207; 31%; 64; first 53; quoted "does not necessarily indicate that more total feature work is being done"). Questionnaire: 24 questions, eleven task categories, Q1 name, Q7, Q8, Q15, Q16, Q17, Q19, Q20, Q22.

**Could not verify / not read:** the Pragmatic Engineer newsletter source of the 67% figure; the METR study (cited by the post); whether interviews were human- or model-conducted (the acknowledgments mention "infrastructure for the interviewing process"; the Anthropic Interviewer note says findings were "previewed"); Figure 2's values (image only). Press and summary coverage found (letsdatascience.com, entrepreneur.com, howaiworks.ai) is not a published critique.

**Internal inconsistencies (memo only):** key findings "60%" and "2-3x" versus body "59%" and "more than 2x" (the note already reports both); Figure 3 caption says "between August 2025 and February 2025".

**Collection page / evidence map:** listed by title only on the collection page; not cited in the evidence map. No contradictions.

how-ai-is-transforming-work-at-anthropic	research-1	Non-anonymous survey (Q1 name); unvalidated Clio classification; 67% PR figure external; usage metrics not productivity; genre and interest stated


## how-australia-uses-claude

### Review memo: how-australia-uses-claude

**Verdict:** ship after fixes made.

**Version of record.** anthropic.com post, McCrory (31 Mar 2026), live page fetched 12 Nov 2026 at /research/how-australia-uses-claude; text identical to the vault extract. The citation block's URL (/research/australia-brief-economic-index-march-2026) returns 404; the note already records it. Figures 1 to 7 fetched and read as images. Methods: Learning curves report (Economic-Index-5-v2 PDF, vault) and its appendix (dates, Table A.1 definitions); January 2026 report Table 2.1 and Ch. 2 (classifier validation). Released data: HF `Anthropic/EconomicIndex` release_2026_03_24 Claude.ai file (Feb 5 to 12, 2026), plus the Nov 2025 release for the coursework comparison. September 2025 report PDF (linked from the June 2026 report page) for the earlier AUI.

**Blind summary (written before opening the note).**
1. Question: how Australia uses Claude.ai, published alongside a Sydney office and a government MOU.
2. Method: Feb 2026 one-week sample of 1M Claude.ai conversations (15,906 Australian in the release); AUI (usage share / working-age population share); Claude-classified primitives; O*NET top-100 concentration; request clusters.
3. Results: 1.6% of use (11th), AUI 4.1 (7th); NSW 37.2%, VIC 30.8%, only states with AUI > 1, NT 0.12; income does not appear to predict state adoption (n = 8, "suggestive"); 46/7/47 work/coursework/personal; autonomy 3.38; 2.7 h vs 3.3 h cross-country; 11.9 schooling years; top-100 tasks 47.3% vs 52.3% global; Computer and Mathematical -8.0 pp in top-100 composition.
4. Limitation: state explanations untested; single week; model-estimated measures; diversity measure depends on privacy filtering (found in the release, not in the brief).
5. Authors' takeaway: Australia is a leading per-capita adopter whose use resembles Anglosphere peers but is more diverse, with state adoption tracking workforce composition rather than income.

**Where the note differed.** Numbers all correct. The note stated the diversity finding and "income does not predict" as fact, presented the brief's four primitives without saying the January report defines five, linked the income relationship to the wrong September 2025 note, lacked any link to the Learning curves note that supplies the sample, and had no caveat on seasonality, classifier validation, unlocated traffic or interest.

**Edits made.**
- Summary (frontmatter): diversity finding now "reports", with the sample-size caveat.
- Intro: sample dates and surfaces from the Learning curves appendix, 15,906 Australian conversations (our count), "descriptive ... offers explanations but does not test them".
- Measures used: brief's four primitives vs the January report's five (schooling under "human and AI skills", Table 2.1); classifiers Claude-run, validated on "a small set of transcripts" for direction only.
- High adoption: IP geolocation; ~18% of the Feb sample has no country (our count); AUI is not a measure of how many Australians or firms use AI.
- Income: verbs restored to the brief's ("does not appear to predict", "a likely factor", "likely reflects").
- Coursework: added the sample week's timing (Australian summer break), the Learning curves report's own attribution of the global coursework fall to academic calendars (Ch. 1), Australia's 14.4% in Nov 2025 and low February shares in NZ, AR, CL, BR (our reading of the two releases).
- Autonomy: global conversation-weighted mean 3.41 and median country 3.46 (our computation).
- Time: 3.3 h is the unweighted cross-country average (our computation 3.34); conversation-weighted global 3.06 h, Australia ~13% below.
- Top-100 concentration: new paragraph. Denominator includes not_classified/none conversations (AU 44%, UK 30%, US 13%, global 7%); among task-labeled conversations the ordering reverses (AU 85%, US 55%, global 56%); neither version separates diversity from sample size; Fig. 6 caption says "classified usage" but the published numbers match shares of all conversations.
- Figure 6 sentence: "The brief attributes", with the 171 vs 3,258 distinct tasks.
- Limitations: sample week, Super Bowl ads overlap ("brought many first-time users", Learning curves Ch. 2 note); no uncertainty reported, CIs in release cover sampling only; model-estimated measures; usage shares are not the economy; interest bullet.
- RQ4 updated (number kept) with the Nov 2025 figure and a matched-calendar design.
- How it connects: link fixed to economic-index-geographic-and-enterprise-adoption (the report the brief links), with the Sept 2025 AUI of 4.10 for Australia (then 3rd, Fig. 2.2); added learning-curves and india-country-brief links.
- References: Learning curves report and HF releases.

**Sentence the authors would most object to.** After: "The released data suggest this measure reflects sample size more than diversity of use (this note's computation...)". It is labeled as ours and shown with numbers. Before: "Australian usage is more diverse than that of its peers and the world as a whole" stated as fact; the authors would not object to that, but it is the sentence most likely to mislead.

**Skeptic's strongest objection.** A brief published to mark a commercial expansion and a government MOU reports a flattering "more diverse" use profile from a concentration metric whose denominator is inflated by privacy-filtered conversations in a small country sample, and draws income and coursework comparisons from one week in the Australian summer holidays. The note now gives the facts to judge it (denominator shares, seasonality, occasion of publication).

**Roles skipped.** Interpretability: no internals claims. Alignment: no threat model or system under test; "later work" applied (Sept 2025 earlier AUI; June 2026 "Cadences" report changed the pipeline to daily sampling, not read in full for Australia figures).

**Pre-mortem.** A reader cites "Australia's AI use is unusually diverse" or "Australian students barely use Claude (7% coursework)". Both now carry the caveats that most likely undo them.

**Numbers and quotes checked.**
- Release (Feb 2026) matches brief: AU usage_pct 1.591 (11th among countries; "not_classified" geography sits 2nd in raw ranking), work 45.95, coursework 6.86, personal 47.17, autonomy 3.384 (CI 3.372 to 3.398; 103rd of 118), human time 2.672 h (99th of 118), human education 11.90, task success 71.4%; top-100 shares AU 47.35, US 47.73, GB 48.31, CA 50.15, global 52.29; distinct tasks AU 171, global 3,258; NZ and IE have 29 and 25 distinct tasks (<100, consistent with the Fig. 5 omission). State shares NSW 37.16, VIC 30.85, QLD 17.67, WA 7.58, SA 4.57.
- Fig. 4 printed labels: AUI 4.11, 46%, 7%, 47%, 3.38, 71%, 2.7 h, 11.9. Fig. 6 printed labels match the text (+2.3, +1.3, +1.3, -2.7, -8.0).
- Nov 2025 release coursework: AU 14.4, NZ 9.6, AR 23.2, CL 24.1, BR 11.8; Feb: AU 6.9, NZ 5.9, AR 7.1, CL 4.9, BR 5.7, US 12.5, GB 9.7, CA 14.7, global 12.4.
- Learning curves: dates Feb 5 to 12 (Appendix); coursework 19% to 12%, "academic calendars" (Ch. 1); Super Bowl note (Ch. 2). Sept 2025 report: Australia AUI 4.10 (Ch. 2).
- Quotes: "suggestive rather than conclusive", "does not appear to predict adoption", "a likely factor", "roughly 20% less", "classified usage", "brought many first-time users", "filtered for privacy protection or could not be classified" (data documentation): exact.

**Could not verify / not read.** State AUIs (need ABS population; not recomputed). AUI rank 7th (no population column in release). Press coverage (SmartCompany, IT Brief, CFOtech) found, not read; the search summary claims later "Cadences" (June 2026) coverage gives Australia over six times per-capita use: not verified, not added. June 2026 report itself not read in full (only its page text, which does not mention Australia). No independent economic critique of the brief found.

**Collection page / evidence map.** No statement contradicted.

**Guide observation.** "Released data" checks were decisive for both notes; for small-country briefs, the guide could add: check whether a share's denominator includes privacy-filtered or unlocated rows, and whether the sample week coincides with a seasonal break in the country's hemisphere.

how-australia-uses-claude	research-1	Top-100 diversity measure shown sensitive to privacy-filtered share (release); coursework seasonality; primitives/classifier caveats; verbs restored; link fixed to Sept 2025 report


## india-country-brief

### Review memo: india-country-brief

**Verdict:** ship after fixes made.

**Version of record.** anthropic.com post, Appel (16 Feb 2026), live page fetched 12 Nov 2026; text identical to the vault extract (fetched 9 May 2026). No later revision found. Figures fetched from the CDN and read as images (Figures 1 to 4, Table 1). Methods source: the January 2026 report PDF (Economic-Index_v4, vault copy), including the rendered Table 2.1 (page 20). Released data: Hugging Face `Anthropic/EconomicIndex`, release_2026_01_15, `aei_raw_claude_ai_2025-11-13_to_2025-11-20.csv` and its data_documentation.md.

**Blind summary (written before opening the note).**
1. Question: how Claude.ai use in India differs from the global pattern (one-week Nov 13 to 20, 2025 sample, 58,098 Indian conversations of ~975k).
2. Method: country by IP geolocation; O*NET/SOC task mapping and nine "economic primitives", all Claude (Sonnet 4.5) classifications of conversations, validated only "directionally" against a human researcher on a small, uncounted set of transcripts.
3. Results: India 5.8% of use (2nd) but 101st of 116 per working-age capita; four states over half of use; Computer and Mathematical 45.2% (1st of all countries); estimated human time 3.8 h vs 3.1 h, with-AI 14.8 vs 15.4 min (15x vs 12x), work 51.3% vs 46%, autonomy 3.60 vs 3.38, could-do-alone 84.6% vs 87.9%; Figure 4 also shows task success 64% vs 67%, not discussed in the text.
4. Limitation: all primitives are model estimates; consumer Claude.ai only; no uncertainty reported; "speedup" is a ratio of model-estimated times, not measured productivity.
5. Authors' takeaway: Indian use is narrow (IT, four states) but "at the frontier" with large productivity gains; broadening requires addressing structural barriers.

**Where the note differed.** The note was accurate on every number. It omitted the classifier identity and validation detail, the definitions of the two time estimates (professional time vs user's time), the task-success panel, the brief's internal inconsistency on could-do-alone, and that "productivity gains" are estimated speedups. It said the brief reports no uncertainty, true, but the released data do give 95% CIs.

**Edits made.**
- Data and method: added classifier (Sonnet 4.5, Ch. 1 n. 7), validation description and absence of counts/agreement (Ch. 2), definitions of human time and human-with-AI time (Table 2.1), and that ~16% of the sample has no country (our count).
- Four states: added that the brief's "home to ... Hyderabad" is wrong (Hyderabad is in Telangana, ~6% of India's use in the release, our count).
- Software-heavy: located the 45.2% as the Computer and Mathematical group (Fig. 3); added that Educational Instruction is 11.6%, below its global marker (about 15%, read from figure).
- Speedup bullet: reworded as model estimates, ratio of averages (our arithmetic 228/14.8 = 15.4).
- Education bullet: human education equals the global 12.2 (Fig. 4).
- New bullet: Fig. 4 task success 64% vs 67%, multitasking 9% both.
- Interpretation: quoted the brief's "frequent use for tasks humans could do alone" and its contradiction with its own 84.6% vs 87.9%; noted the text omits lower task success; added the full report's "are not necessarily causal factors" (Ch. 3) and that "productivity gains" are estimated speedups, not output/wages/employment.
- Limitations: released data's 95% CIs (sampling only) and our reading that India's human time, autonomy and AI education intervals do not overlap global; population is Claude.ai users, not Indian workers or the economy; API/enterprise excluded; interest sentence.
- RQ1 reworded (number kept): intervals settle sampling noise; open question is classifier error.
- How it connects: link to how-australia-uses-claude with a comparability warning (different sample).
- References: added the HF data release.

**Sentence the authors would most object to.** Before: none strongly; closest is the Limitations line "it is not clear which are statistically meaningful" (the released data answer this for sampling noise). After: "although its findings section reports the opposite direction (84.6% ... below the global 87.9%)" in the interpretation section; it is accurate to the brief's own text.

**Skeptic's strongest objection.** The brief turns model-estimated task durations from one week of a developer's own consumer-chat logs into claims of "substantial and measurable productivity gains" and policy advice for a country, without human-measured durations, outcome data, or a validation count. The note now gives the reader the facts to judge it: who estimated the times, how they were validated, what the speedup is a ratio of, the lower task success, and the population sampled.

**Roles skipped.** Interpretability researcher: no claims about model internals (kept the future-reader link check). Alignment researcher: no threat model or model organism; applied only the "later work" question (no later revision of the India figures found).

**Pre-mortem.** A reader cites "AI gives Indian workers a 15x productivity speedup" from the note. Fixed by labeling both times as Claude's estimates (professional time vs user's time), the ratio as ours, and the productivity language as the brief's.

**Numbers and quotes checked against the source.**
- Data/method: N = 975,160 (Fig. 1 caption, note the typo "975, 160" in the post), India N = 58,098 (Fig. 4), dates Nov 13 to 20, 200-observation threshold, Free/Pro/Max; Sonnet 4.5 (Jan report fn 7); "a small set of transcripts", "directionally accurate" (Jan Ch. 2); "are not necessarily causal factors" (Jan Ch. 3, p. 31); higher-AUI countries delegate less autonomy (Jan Ch. 3).
- Findings: 5.8%, 2nd; 101st of 116; state shares 15.5/13.2/12.7/10.5 (match release: MH 15.50, TN 13.24, KA 12.70, DL 10.51; sum 51.9%); Telangana 5.98% (release); 45.2/42.1/39.2; Fig. 3 Educational 11.6.
- Primitives (all match release to rounding): human time 3.814 vs 3.092 h; with-AI 14.79 vs 15.35 min; work 51.3/46.0, coursework 20.9/19.3, personal 27.8/34.7; autonomy 3.601 vs 3.382; could-do-alone 84.6/87.9; human education 12.25/12.21; AI education 12.49/12.20 (India 9th of 118 countries with 200+ obs, top 10%); task success 63.6/66.9 (India 108th of 118); multitasking 9.4/9.3.
- Quote "frequent use for tasks humans could do alone" (Implications) exact.

**Could not verify / not read.** The 101st-of-116 AUI ranking (needs the working-age population series; the release here has no per-capita index column). Press coverage (CIOL, MIT Sloan ME, telecomlive) found by search, not read; no independent economic critique or replication of the India brief found in a few targeted searches. The global "N = 975,160" vs 999,875 conversations in the release: difference not explained.

**Collection page / evidence map.** No statement contradicted. Note for the collection reviewer: the economic-primitives note (line 115) says the India brief "applies the primitives to India", still accurate.

Other observations: the brief's own Figure 2/text are internally consistent; the only factual slip in the source is the Hyderabad attribution.

india-country-brief	research-1	Added classifier, validation and time definitions, task-success panel, brief's could-do-alone inconsistency, Hyderabad slip, released-data CIs; link to Australia brief


## labor-market-impacts-of-ai

### Review memo: labor-market-impacts-of-ai

**Verdict:** ship after fixes made.

#### Version of record

- Main PDF dated 9 March 2026 (cdn.sanity.io ...2b5bbaf2..., byte-identical to the vault's `Nowcasting_Econ-Report-v16.pdf`), 17 pp.
- Appendix PDF dated 4 March 2026 (cdn.sanity.io ...e5f77fc0...), 11 pp. Not previously read for the note; read in full now.
- 6 March PDF (cdn.sanity.io ...a42bc3fc..., same as the "v12" copy circulated by innovationpost.it): text identical to 9 March; Figure 7 legend has the two series' labels swapped (verified by rendering p. 13 of both). The vault extract records the page's notice "Updated Mar 8, 2026: Corrected Figure 7, which incorrectly reversed the labels..."; the live page fetched 12 Nov 2026 (Sanity `_updatedAt` 2026-10-23) no longer shows the notice. Web text otherwise matches the PDF.
- Released data: Hugging Face `Anthropic/EconomicIndex/labor_market_impacts/` (`job_exposure.csv`, 756 occupations, 411 with score 0; top five match Figure 3 exactly; `task_penetration.csv` not opened).

#### Blind summary (written before reading the note)

1. Question: build a usage-based occupational AI exposure measure and check for early labor-market effects.
2. Method: task counted if Eloundou beta > 0 and work-related Claude.ai + all 1P API count >= 100 (Aug + Nov 2025 samples, ~4M records), weighted 0.5-1 by automation share, time-weighted to occupations; CPS 2016-2025 difference-in-differences, top quartile vs the 30% of workers with zero exposure, pooled post-ChatGPT.
3. Results: Programmers 74.5%, CSRs 70.1%, data entry 67.1%; BLS projection slope -0.6 pp per 10 pp (SE 1.32 per unit, R^2 0.027); unemployment pooled +0.0020 (SE 0.0019), detectable effect ~1 pp; young (22-25) job starts -14.3% of baseline (SE 7.2), "just barely" significant, none for >25.
4. Limitation: descriptive DiD with groups that differ sharply; classifier-built exposure from one platform; survey mismeasurement; job-start result sensitive to reference period.
5. Takeaway: a monitoring framework set up before effects are large; no unemployment effect yet, suggestive slowdown in young hiring.

Differences from the note: the note had no appendix content (the gate, formula, imputation, API-counted-regardless rule), no standard errors, repeated footnote 9's "flat or negative" (contradicted by the appendix figure), repeated "exceedingly high" without the appendix heatmap's 0.66-0.73 values, did not state the parallel-trends assumption or the classifier provenance, and did not note the pre-2022 pattern in Figure 7. Otherwise it matched.

#### Edits made

1. Version paragraph: names the 9 March PDF and appendix as read; records the 6 March label swap.
2. Design paragraph: quotes the report's "isolate the effect of AI from confounding forces"; states the parallel-trends assumption and that it is not tested beyond the pre-2022 series.
3. Data source bullet: classification by Claude via the privacy-preserving system; ~2M + 2M records (appendix fn 3); August work-share imputed (appendix fn 1, quoted); no classifier accuracy figures.
4. New list of the appendix's exposure definition (gate of 100 / 0.0025%; API counted regardless of work status; beta > 0 treated as feasible; alpha from 0.5 to 1; time weights from Tamkin and McCrory) and the appendix's own caution that the score "is not a pure percentage of task coverage" and "does not measure the intensive margin of AI use."
5. "Exceedingly high" qualified with Appendix Figure 4: 0.97-1.00 for success/weight variants, 0.66-0.73 for imputation and DWA/IWA aggregation, 0.81 for raw usage; task-granularity caveat.
6. Released-data count: 411 of 756 occupations at zero (our count).
7. BLS regression: printed slope -6.07 (SE 1.32), R^2 0.027; ~3% of variance marked as our reading.
8. Unemployment: pooled +0.0020 (SE 0.0019). Footnote 9's "flat or negative" quoted and set against Appendix Figure 2 (all point estimates positive, ~+0.0003 to +0.0028, all CIs include zero; read from figure). Young-worker unemployment -0.0023 (SE 0.0058); UI claims +0.001 (SE 0.002).
9. Job starts: SE 7.2 added; "no such decrease for >25" flagged as shown without a figure; new paragraph, marked as this note's reading, that pre-2022 quarterly DiD coefficients average roughly -13% (read from Figure 7), close to the pooled -14.3%, and that the reference period is not stated beyond "compared to that in 2022."
10. Correction paragraph rewritten: 6 March vs 9 March PDFs, the notice, and its absence from the current page.
11. Limitations: lead-in now says which items are the note's; added "Descriptive comparisons, not a causal estimate", "Classifier-built exposure", "Footnote 9 and the appendix disagree on sign"; "Weak hiring evidence" extended with the pre-period reading.
12. RQ1 text extended (re-estimate against the whole pre-2022 period); not renumbered.
13. Connections: Tamkin and McCrory as source of time shares; link to `what-81-000-people-told-us-about-the-economics-of-ai` (later report using observed exposure).
14. References: dated PDF, appendix URL, HF folder.

#### Sentence the authors would most object to

- Before: "(the effect is flat or negative in every case)", repeated from their footnote 9 without qualification. Actually they would most object, after the edit, to the new Figure 7 paragraph. After: the paragraph is marked as this note's reading of a figure without printed values, says the report does not discuss it, and does not claim the result is spurious.

#### Skeptic

Strongest objection: the young-worker hiring "signal" is a barely significant difference-in-differences between groups that differ on almost every observable, whose pre-2022 coefficients are about as negative as the post-period ones, so it may reflect the choice of 2022 as reference rather than any change after ChatGPT. The note now gives the SE, the pre-period reading, the group differences (Figure 5) and the parallel-trends assumption, so the reader can judge it. Interest objection (a developer measuring exposure with its own product's usage): the note states the single-platform source and the unvalidated classifiers; it does not argue it.

#### Roles skipped

- Interpretability researcher: no claims about model internals. The last question (mental-state language) does not arise.
- Alignment researcher: largely inapplicable (no threat model or model organism); its "later work" question was applied (the 81,000-respondent report uses the measure; no later update of this analysis found).

#### Pre-mortem

Most likely way the note misleads: a reader quotes "hiring of young workers into exposed occupations fell 14%" as an established AI effect. Checked: the note now carries SE, "just barely," alternatives, and the pre-period caveat in the same section and in Limitations.

#### Numbers and quotes checked against the source

- Intro / Counterfactuals: "limited evidence that AI has affected employment to date"; offshorability and robots/China-shock examples; "isolate the effect of AI from confounding forces".
- Measuring exposure: ~800 occupations; beta 1 / 0.5 / 0; 2,000-word input limit (fn 4); Aug and Nov 2025 datasets (fn 5); 68% / 29% / 3% (Figure 1 printed labels); 97%; drug-refill example; "exceedingly high" (fn 6).
- Appendix: gate 100 = 0.0025% of 2M + 2M (fn 3); formula for r_t, alpha_t, R_o (rendered pp. 2-4); HIT example (not used); Spearman matrix (Appendix Figure 4 printed labels); UI quartile coverage 1% vs 31%; pooled UI +0.001 (SE 0.002); young unemployment -0.0023 (SE 0.0058); Appendix Figure 2 values read from plot.
- Figure 2 text: 94%, 90%, 33%. Figure 3: 74.5, 70.1, 67.1 (also in released CSV: 0.7451, 0.7011, 0.6707). 30% zero.
- Figure 4: slope -6.07 (SE 1.32), R^2 0.027; text 0.6 pp per 10 pp.
- Figure 5: female 38.8 vs 54.4 (+15.5; text says 16), white +10.6 (text 11), Asian 4.7 vs 9.1, wage $22.23 vs $32.69 (47%), graduate 4.5 vs 17.4, age 41.0 vs 42.9.
- Figure 6: pooled +0.0020 (SE 0.0019); 1 pp detectable; 3%->43%, 4%->13%; 5%->10%, 3%->6%.
- Figure 7: -14.3 (SE 7.2); "just barely statistically significant"; 2% per month; half a point; Brynjolfsson 6-16% (fn 10).

#### Could not verify / not read

- The age >25 job-start comparison: stated, no figure or estimate given.
- What exact period Figure 7's coefficients are normalized to.
- Outside sources: searches found only press coverage (The Register, Fortune, the-decoder, HR Dive, City AM, eWeek); no economist's critique or replication found. Not read in full and not cited. Cited works (Brynjolfsson et al. 2025; Gimbel et al. 2025; Eloundou et al. 2023) not read.

#### Internal inconsistencies in the source (memo only unless noted)

- Footnote 9 "flat or negative" vs Appendix Figure 2 positive estimates (in the note: affects a reported result).
- Figure 1 uses "previous four" reports; the measure uses the previous two (fn 5). Note already distinguishes.
- Text says top quartile compared "to those in the bottom"; figures compare with the zero-exposure 30%.
- Text "16 percentage points" vs table +15.5.
- Appendix "Baseline + Ridge impute ... looks very similar to [symbol dropped]"; the heatmap shows 0.73 with baseline and 0.92 with Eloundou beta.

#### Collection page / evidence map

The collection page only lists the note by title and date; nothing contradicted. The evidence map does not cite this note.

labor-market-impacts-of-ai	research-1	appendix read; footnote 9 vs appendix sign conflict; SEs; parallel-trends and Figure 7 pre-period caveats; classifier provenance; 6 Mar label swap verified


## two-scenarios-for-global-ai-leadership

### Review memo: two-scenarios-for-global-ai-leadership (Anthropic, 14 May 2026)

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com web essay, which calls itself "a new paper"; read in the vault extract (fetched copy, no long-line failures) and in the live HTML fetched on 12 November 2026 to recover the linked sources for each figure. No PDF or other version is linked. No sign of revision between the two copies in the passages checked.

**Blind summary (from the essay before opening the note):**

1. Question: what will US-China AI competition look like in 2028, and what policies would keep democracies ahead?
2. Method: argumentative policy essay with two hypothetical scenarios; no original measurement; figures from linked outside sources (CFR, IFP, Epoch AI, CAISI, Concordia AI, press) and Anthropic's own posts.
3. Main claims: compute is the decisive input; export controls have been "incredibly successful"; Chinese labs stay close via smuggling, offshore data centers and distillation attacks; Huawei at 4% (2026) and 2% (2027) of NVIDIA compute; 11x compute with stronger restrictions; US models "at least several months ahead"; closing the channels may "lock in a 12-24 month lead"; three recommendations (close loopholes, deter distillation, champion export of American AI).
4. Main limitation: scenarios without method or probabilities; the author is a US frontier developer with commercial stakes in each recommendation.
5. Main takeaway: policymakers must act in 2026 to secure a commanding lead by 2028.

**Where the note differed.** The note was already careful to attribute every claim to the essay and to say it does not evaluate it. Differences: the essay's own characterization of export controls as "incredibly successful" and its framing of why Chinese labs are close were missing from the opening; "estimates US frontier models to be at least several months ahead" made the essay the estimator (it cites Epoch AI and says "are estimated"); the author's interest was stated only as "a company that develops the models it discusses", without saying that the recommendations bear on its own commercial position, that its first evidence for distillation is its own post, or that it aligns itself with the administration; no outside critique.

**Edits made:**

- Opening: the essay's self-description as "a new paper" quoted exactly; web page is the only version.
- Second paragraph: "incredibly successful" and the essay's account of why Chinese labs are close, attributed.
- Compute section: "cites an estimate (linked to Epoch AI)"; "necessarily uncertain" quoted.
- Distillation: the essay's first reference is Anthropic's own post on distillation attacks.
- Limitations, genre: no probabilities, not peer reviewed.
- Limitations, new "The author's position": Anthropic is a party (named distillation target, cites its own post, export promotion covers its products, CEO's public support for controls noted by the essay); the essay does not discuss its commercial stake; it aligns with "Many in Congress and the Trump administration".
- Limitations, second-hand figures: IFP (11x) and Epoch AI (gap) named as sources.
- Limitations, new "A published critique": Jeffrey Ding (ChinAI #360, 26 May 2026), summarized as his arguments: diffusion over decades, adoption gap, two scenarios too few, interdependent AI stack, controls may hinder safety cooperation; his partial concession on the Mythos point.
- References: Ding added.

**Roles.** Methodologist: applied per cited figure (each is second-hand; the note names sources and says it did not check them); otherwise skipped, since the essay reports no measurements of its own. Interpretability researcher: skipped, no claims about model internals; no mental-state language. Alignment researcher: the threat model (authoritarian use, military use, racing pressure on safety) is in the note; no later Anthropic work revisiting the essay found. Skeptic: legitimacy and interest families apply, see below.

**Sentence the authors would most object to.** After the edits, probably "The essay does not discuss how its recommendations bear on Anthropic's commercial position." It is a factual statement of absence (true of the text) and is placed in Limitations, not in the description of the argument. Before the edits, none stood out; the note's attribution was consistent.

**Skeptic's strongest objection:** a frontier developer that competes with Chinese labs, names itself a victim of their distillation, and sells the American AI it urges governments to export, presents a binary of its preferred policy versus authoritarian AI dominance, with a short timeline that makes the policy urgent, and does not engage the evidence that technology diffusion and adoption are slow. The note now gives the author's position, the recommendations' bearing on it, the absence of scenario method or probabilities, the sources of each figure, and a named outside critique, without arguing the objection.

**Pre-mortem:** a reader quotes "US models could be 12 to 24 months ahead by 2028" or "Huawei will produce 4% of NVIDIA's compute" as findings. The note keeps "may be possible" and attributes figures to the essay's linked sources; the second-hand-figures bullet says they were not checked.

**Checked against the source:** introduction ("a new paper that explains our views on the competition on AI between the US and China"; "incredibly successful"; "large-scale distillation attacks"); Summary ("not seek to undermine the interests or ingenuity of the Chinese people"; 12-24 month lead; "Many in Congress and the Trump administration"); The imperatives of staying ahead ("automated repression on a far greater scale"; Mythos "can autonomously discover and chain software vulnerabilities"; 3 of 13; CAISI 94% vs 8%; open weights); The Mythos Preview wake-up call (Firefox, almost 20 times; "the breakaway opportunity for American AI"); Four fronts; The state of the competition (4% and 2% with CFR link; 11 times with IFP link; "at least several months ahead" with Epoch link; "necessarily uncertain"; "little evidence"; "a function and a multiplier of compute, not a substitute for it"); policy loopholes (Supermicro, $2.5 billion; FT, Southeast Asia; footnote 369-22; "systematic industrial espionage"; OpenAI, Google, Anthropic, Frontier Model Forum); both scenarios; Ensuring democracies lead (three areas; legislative clarification; threat-intel sharing); Conclusion quote. Ding's post read in full, including footnotes; his description of the essay checked against it (his "Support Anthropic's leadership" paraphrase is his, and the note does not repeat it).

**Could not verify / not read:** none of the outside sources the essay cites (CFR, IFP, Epoch, CAISI, Concordia, FT, Mozilla) were read; the note says so. Found but not read: Nathan Lambert's piece on distillation language (cited by Ding); a Science and Technology Daily commentary (stdaily.com, 1 June 2026); Matthew Berman's video review; press summaries (eWeek, ThePrint).

**Collection page / evidence map:** listed by title only on the collection page; not cited in the evidence map. No contradictions.

two-scenarios-for-global-ai-leadership	research-1	Author's commercial position and alignment with administration stated; sources of figures named; "incredibly successful" framing; Ding critique added


## what-81-000-people-told-us-about-the-economics-of-ai

### Review memo: what-81-000-people-told-us-about-the-economics-of-ai (Massenkoff and Huang, 22 April 2026)

**Verdict: ship after fixes made.** No number in the note was wrong, and every quotation and page location checked out. The faults were of the kinds the guide predicts: a broad measure and a narrow one presented as one (the "one fifth" concern and the much rarer "personal job threat" in the figures), figure-only results described without values or uncertainty, a key-findings claim (U shape across wages) softened into "highest-paid largest", and no account of the survey frame, response rate, weighting or classifier validation.

**Version of record.** The 15-page PDF (Econ81K-042226F.pdf, created 22 April 2026). It is byte-identical (MD5 9f732746...) to the PDF currently linked from the live post (cdn.sanity.io/.../3a8d990b...pdf). The live web post (fetched 12 Nov 2026) matches the PDF text; its appendix says only "See the final section of the linked PDF". No later revision or correction notice. Methods for the underlying data come from the companion "What 81,000 People Want from AI" (18 March 2026, corrected 19 March) and its 14-page appendix PDF, both read in full.

**Blind summary (written before opening the note).**
- Question: do economic concerns and experiences in ~80,508 open-ended Anthropic Interviewer transcripts (December 2025, personal Claude.ai accounts) relate to occupation-level observed exposure, career stage and wage?
- Method: Claude classifiers infer occupation (39% labeled; 11% explicit), career stage (~half), personal job threat, productivity 1 to 7, gain type (one label), speedup, beneficiary; no validation against humans reported for these; robustness check on the 11% explicit-occupation subset for Figs 1 and 3.
- Results: one fifth voiced displacement concern; +10 pp exposure goes with +1.3 pp perceived threat; top exposure quartile 3x bottom; early career > senior (Fig 2 about 8/7/4%); mean productivity 5.1 (3% negative/neutral, 42% unclear); wage quartiles U-shaped over a narrow range (about 5.1, 4.9, 4.95, 5.2); scope 48%, speed 40%; ~70% name themselves as beneficiary, 10% employer/clients; early 60% vs senior 80% self-benefit; speedup vs personal threat U-shaped (about 4.1% at 1, 1.3% at 2, rising to 4.3% at 7).
- Main limitation: self-selected personal-account users, no response rate, no weighting; variables inferred, not asked; mention-based measures.
- Takeaway the authors want: "people's intuitions track the usage data".

**Where the note differed from my summary.**
- It ran "One fifth ... voiced concern" straight into "the share expressing job threat rose with exposure", inviting the reader to treat 20% as the job-threat rate. Figures 1, 2, 6 measure "personal job threat", a few percent in most occupations (max about 17%, web developers). Fixed.
- It gave no values or uncertainty for Figures 2 and 6 and no CI for the 1.3 slope. Added read values marked as read, and stated what is not reported.
- Wage result: the note said the highest-paid reported the largest gains; the key findings say highest- and lowest-paid. Added the quartile values (read), the truncated axis (4.7 to 5.4), the quarter-point spread and the overlapping CIs.
- Sample frame, response rate, weighting, question wording and classifier validation were missing. Added from the companion appendix: 112,846 interviews received over one week, 80,508 kept; "everyone with a Claude.ai account" invited; no number invited, no response rate, no weighting; representativeness asserted against weekly active users by tier and region without numbers; four core questions, none asking about jobs, pay or productivity; companion classifiers validated at "at least 90% agreement with a human on 25 labels". This report's added classifiers have no reported validation and no model name.

**Edits made.**
- Summary (frontmatter): added unvalidated classifiers, self-selected personal accounts, the "few percent" scale of personal job threat, and restated the speedup result so the slowed-down arm is not dropped.
- New paragraph in "The data and how it was coded": sample frame, quality filter, no response rate or weighting, core questions, companion classifier validation, this report's description of the sample.
- "Those variables" became "The variables this report adds".
- Footnote 3 wording: replaced "uncentred ... nearly all answers" with the footnote's own phrase "almost entirely 6s and 7s" (also fixes British spelling).
- Exposure finding: separated the broad 20% measure from "personal job threat"; added the range read from Figure 1; added that no SE, CI or n is given for the slope and that the fit is "a simple linear fit" through occupation points.
- Career stage: added Figure 2 values (read), overlapping error bars of unstated type, and the six-label prompt versus three plotted stages.
- Productivity: added that the report does not say whether the 5.1 mean excludes the 42%; quoted the key-findings U claim; quartile values (read), narrow axis, CIs overlapping; right panel lacks the error bars its caption mentions; group range (read).
- Beneficiary: added about 70% "me" (read from Figure 4).
- Scope: Figure 5 quality and cost (read); single-label classifier, so shares of one primary label.
- Speedup: added the 1/4/7 text versus seven plotted levels, values read from Figure 6, no error bars, no counts, prompt not printed; marked our inference that the slowed-down group is small.
- Prompts: added that the job threat, productivity rating, speedup and beneficiary prompts are not printed and no model is named.
- Limitations: rewrote the lead-in; added no response rate/weighting/few intervals (with the companion's "skews toward people who have found enough value"), question-order priming (companion p. 8), occupation and exposure sharing a source (marked as the note's observation, with the 11% check), and the Cotter, De and Kumar critique of AI interviewing.
- New "Later work" section: Cadences (26 June 2026) Chapter 3, early-career concern consistent; 10% rate own job loss likely; "people who delegate to Claude the most are the most optimistic", with the note stating that it does not test Figure 6 directly and that the juxtaposition is the note's.
- RQ1: one sentence on the monthly survey now asking about job loss directly. No renumbering.
- References: added the companion post and appendix, Cadences, and Cotter et al.

**Sentence the authors would most object to.**
- Before: "One fifth of respondents voiced concern about economic displacement. Across occupations, the share expressing job threat rose with observed exposure..." (reads as if 20% is the job-threat rate the gradient is measured on).
- After: the two measures are named separately, with the personal-job-threat scale stated and marked as read from Figure 1.
- Runner-up: "the highest-paid occupations reported the largest gains", which dropped the authors' "highest- and lowest-paid" key finding; now quoted.

**Skeptic's strongest objection.** A model developer used its own model, unvalidated against human coding for these variables, to infer occupation, career stage, threat and productivity from interviews that never asked about them, among self-selected users of its own product with no response rate or weighting, and then correlated the results with an exposure measure built from the same product's usage. Does the note equip the reader? Yes, now: it states the frame, the absence of a response rate and weighting, which classifiers were validated and which were not, the unasked questions, the shared-source issue, the robustness check, and the authors' own call for structured confirmation. Interest family: the "signs that Claude empowers its users" sentence from the Discussion is not repeated in the note; the productivity results carry the authors' own self-selection caveat.

**Roles skipped.** Interpretability researcher: no claims about model internals (kept only the future-reader questions). Alignment researcher: no threat model or model organism; the "later work" question was applied (Cadences).

**Pre-mortem.** A reader quotes "one fifth of Claude users fear AI will take their job" and "the gradient of that fear with exposure" as one number. Fixed by separating the measures. Second risk: citing the wage-quartile result as a strong income gradient when the spread is about 0.25 on an inferred 7-point scale; now stated.

**Checked against the source (PDF unless stated).**
- p. 2: key findings wording; "people's thoughts and impressions of AI"; "initial evidence"; "consistent with people being broadly aware of AI's diffusion and potential impacts".
- p. 3: one fifth; exposure definition quote; teachers vs software engineers; 1.3 per 10 pp; three times top vs bottom quarter.
- p. 4: Figure 1 caption ("simple linear fit", coding definition); career stage inferred for about half; "much more likely". Figure 1 rendered and read (y axis 0 to 18; web developers about 17).
- p. 5: Figure 2 rendered (about 8.2, 7.1, 4.0; error bars, type unstated); 1 to 7 scale examples; 5.1 "substantially more productive"; self-selection quote; 3%.
- p. 6: 42%; top-quartile holds without computer and math; Figure 3 rendered (left: about 5.10, 4.91, 4.95, 5.17, axis 4.7 to 5.4, CIs; right: no error bars, legal about 4.65, management about 5.37).
- p. 7: management mostly entrepreneurs; science and legal mildest; lawyer quote; about a quarter named a recipient; 10%; 60% vs 80%.
- p. 8: Figure 4 rendered (me about 70, employer/clients about 10.5, AI companies about 9.5, nobody about 8, consumers about 1.5); scope 48%, speed 40%.
- p. 9: Figure 5 rendered (about 48, 40, 12, 2); speedup coded 1, 4, 7; U-shaped; creative workers.
- p. 10: Figure 6 rendered (about 4.1, 1.3, 2.1, 2.75, 2.95, 3.15, 4.3; no error bars).
- p. 11: three caveats and quotes; "strong signal in itself".
- p. 12: 80,508; author roles. p. 13: footnotes 1 to 5. p. 14: 61% / 39% / 11% / 28%; robustness check. p. 15: both prompts verbatim.
- Companion appendix: pp. 3 (112,846 / 80,508; one week December 2025; four questions; tier and region match), 4 (90% on 25 labels), 8 (limitations quotes, ordering effects). Companion post: "everyone with a Claude.ai account".
- Cadences (web and PDF pp. 19 to 30): quotes and 10% verified.

**Could not verify / not read.**
- Which Claude model ran the classifiers (not stated anywhere I found).
- Whether the companion's 90%-on-25-labels validation covered any classifier reused here (the occupation classifier here appears different: 39% labeled vs the companion's 72% with "some job information").
- Found but not read in full: towardsai.net "What 81,000 People Actually Want From AI" post, flyingpenguin.com "Anthropic Says Claude Scores Itself Best Claude", kargichauhan.github.io "light and shade" blog, extrasmall0.github.io "the census" post. All concern the companion study; none is a replication. No economist's re-analysis of this report was found.
- The Introducing Anthropic Interviewer methodology page (linked from the companion appendix) for interviewer prompts was not re-read for this review.

**Outside sources added (read in full).** Cotter, De and Kumar, "Qualitative researchers point out the limitations of AI's contributions", Social Science Space, 26 May 2026 (from The Conversation). Its description of the companion study (claim of the largest qualitative study, core questions, follow-up prompts not specified) matches the companion post and appendix.

**Statements on the collection page or evidence map contradicted.** None. The collection page lists the note by title only; the evidence map does not cite it.

what-81-000-people-told-us-about-the-economics-of-ai	research-1	Separated 20% concern from personal job threat; survey frame, no response rate or weighting, unvalidated classifiers; figure values read; Cadences and Cotter et al. added


## Final check

### economics-2: final check

Worktree: wt-lib-economics-2 (branch lib-economics-2, based on main after #188). Downloads in
dl/economics-2-check/. Nothing committed.

#### Outside sources verified

- **OSF w49e7** (API: registration plus 4 schema responses). Original 9 June 2025: 100 participants,
  Scale, 5 tasks, 16-question quiz (27 points), three RQs, timing "Registration prior to creation of
  data". Second response: created 10 June, **submitted 23 July 2025**: target 50, 2 tasks, 14
  questions, 27 points, timing changed to "Registration following analysis of the data", data-status
  field still "not yet been collected" (pilot n=20). It already names Surge in one field (q10).
  5 August (two responses): Surge throughout, RQ3 dropped, heterogeneous effects revised. Secondary
  analyses (skill level, AI-generation habit, causal forests) and FDR are as stated.
  **Corrected:** dates ("begun on 10 June 2025 and submitted on 23 July"; Surge named in one field
  then, completed 5 August); "the paper does not report these" now reads "apart from scores by years
  of coding experience (Figure 7), the paper does not report these" (the registration lists
  experience subgroups, and Figure 7 shows them); limitations "revised between June and August";
  reference "revisions begun 10 June and 5 August".
- **arXiv 2601.20245 v1/v2.** v1 28 Jan, v2 1 Feb 2026; v2 comment "Fixed typos in Table 1, corrected
  osf link" (v1 linked osf.io/pk6a5). 4.15 points, 27-point quiz, "17% score difference" (Sec. 5.2.2).
  Table 1 v2: 1-3 yrs 2+2, 4-6 yrs 10+9, 7+ yrs 14+15, so 4/19/29. Figure 17 caption "Most participants
  are professional programmers". Appendix A.1 internal review. Patterns total 24 vs 25 AI recordings.
  Confirmed.
- **Ding, ChinAI #360** (26 May 2026, title "Anthropic's Dogma on US-China AI Competition"; assistant
  professor of political science, GWU). Diffusion over decades vs "weeks, not years"; cloud adoption
  lag; two scenarios too few and full-stack separation (Perplexity hosting Kimi/DeepSeek); footnote 4
  on controls undermining cooperation; footnote 2 "some validity" on Mythos. Confirmed; the note's
  summary is neutral and attributed.
- **Cotter, De and Kumar, Social Science Space** (26 May 2026, republished from The Conversation).
  Positionality, reflexivity, and "did not specify what prompts ... fed the system" for follow-ups.
  Confirmed.
- **81k companion appendix** (14 pp.). 112,846 received, 80,508 kept, one week December 2025, four
  core questions, "closely matched" by tier and region, "at least 90% agreement with a human on 25
  labels" (p. 4). **Corrected:** the "skews toward people..." and ordering-effects limitations are on
  p. 9, not p. 8 (two places).
- **Cadences report** (26 June 2026; web and 33-page PDF, Chapter 3 = pp. 19-30). About 9,700 linked;
  up to 20 sessions, fewer than five dropped, mid-May to early June; "not representative"; 30% vs 4%;
  23% vs 7%; women 12%; five bands "almost none" to "nearly all"; 10% likely/very likely job loss;
  "most optimistic"; footnote 2 "only read by another instance of Claude"; free text tagged by a
  classifier. Authors match. Confirmed.
- **Labor-market appendix and PDF.** Appendix Figure 2 points all positive, about +0.0003 (p84) to
  +0.0028 (p70), all intervals include zero; App. Fig. 1 −0.0023 (SE 0.0058); App. Fig. 3 +0.001
  (SE 0.002); App. Fig. 4 baseline column 0.97-1.00 (success/weights), 0.66-0.73 (ridge, DWA, IWA),
  Claude.ai 0.81; gate 100 = 0.0025% of 4M; footnote 1 imputation wording. Main PDF (9 March): Fig. 4
  slope −6.07 (SE 1.32), R² 0.027; Fig. 6 +0.0020 (SE 0.0019); Fig. 7 −14.3 (SE 7.2); pre-2022
  quarterly coefficients average about −13% on my own reading. `job_exposure.csv`: 411 of 756 zero.
  Confirmed.
- **Hugging Face releases.** November 2025: India task success 63.6% vs 66.9%, rank 108 of 118
  (countries with 200 or more), multitasking 9.4/9.3; Telangana (IN-TS) 6.0%; no country 15.7%.
  February 2026: Australia 15,906; no country 18.4%; unclassified task share AU 44.5%, GB 30.0%,
  US 13.0%, global 7.0%; top 100 of all 47.3/47.7/48.3/50.2/52.3 (match the brief), of classified
  85.3% AU, 54.9% US, 56.2% global; AU coursework 14.4% Nov and 6.9% Feb (NZ, AR, CL, BR also low in
  Feb); autonomy GLOBAL 3.41, median country 3.46; human-only time GLOBAL 3.06 h, AU 2.67 h (12.7%
  below; the note's "3.1 h ... about 13%" holds), unweighted 3.33.
- **Arithmetic.** 4.15/27 = 15.4%; 228/14.8 = 15.4; 100/4M = 0.0025%.

#### Spot-checks of reviewer claims (5)

1. Learning curves Figure 2.4 values (4.7 [4.5, 4.9]; 3.1 [2.7, 3.5]; 3.8 [3.4, 4.2]) and "fixed
   effects" for model, use case, country (caption). Confirmed.
2. Learning curves augmentation 52% to 53% (Fig. 1.3), API automation 75% to 68% (App. Fig. A.3),
   cumulative coverage 49/24/7% (A.2), 2019 vs 2010 codes (A.1 footnote), Table A.1 question.
   Confirmed.
3. Australia: September 2025 AUI 4.10, third behind Israel and Singapore (Figure 2.2). Confirmed.
4. Work at Anthropic: questionnaire question 1 is "Name". Confirmed.
5. 81k Figure 2 (about 8/7/4%, early and mid error bars overlap) and Figure 6 (4.1, 1.3, 2.75, 4.3).
   Confirmed.

#### Other corrections

- how-australia-uses-claude: a duplicated clause ("Australian prompts, by contrast, need ... but
  Australian prompts need ...") cut to one.

#### Consistency

- (1) Australia note: links the full September report
  (economic-index-geographic-and-enterprise-adoption) in How it connects (done by reviewer). Added a
  clause noting the January 2026 revision. Before: "...then third among countries behind Israel and
  Singapore (its section on per-capita usage, Figure 2.2)." After: adds "The January 2026 report
  repeats the income relationship on November 2025 data, a 1% higher GDP per capita going with a 0.7%
  higher AUI (its Chapter 3), and revises the September report's automation trend (its Chapter 1)."
  The note uses no September delegation finding (its autonomy figures are from the February sample).
- (2) Collection page lists all nine notes by title and date only; the evidence map cites none of
  them. No contradictions; no edits. focus-areas-for-the-anthropic-institute (lines 27, 59) calls the
  survey a source of monthly signals; still accurate.
- (3) Two-scenarios: claims attributed to the essay, Ding's critique attributed and marked as
  argument; the only group reference is the essay's own quoted CCP vs "the Chinese people"
  distinction. Neutral; no edits.

#### Style and tests

No em-dashes, banned words or heading-spacing problems in the nine notes; no nested lists.
test_search 471 articles, 0 failures; test_parity 1518 queries, 0 differ; checks.py CHECKS OK (its
em-dash warning is on claude-mythos-preview-system-card.md, not in this batch).

#### Ledger lines

None: only the thread's notes changed.


