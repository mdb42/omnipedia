# Batch F review memos (reviewer: research-1, 24 December 2026)

Method: guide v5 (`docs/guides/anthropic-library-review.md`) read in full; style-guide banned words and rights rules. Sources read from the writer's saved copies in `work/F/` (dates confirmed from each page's `datePublished`; the "Oct 16"/"Nov 5"/"Jul 13" dates near the top of the extracted text are related-article cards, as the writer said). One new fetch: the Lean FRO and Mathlib joint statement (`review/F/lean_rh.html`, 8,451 bytes, title and text confirmed). No git commands; no vault, collection page or evidence map edits. Form checks on all seven notes after edits: every `[[link]]` target exists, no banned words (whole words), no em dashes, References hold entries only, frontmatter complete; `tools/analysis/check_text.py` clean (970 pages). The writer's report of a `test_search.py` "split suggestion" failure ("hillclimbing") comes from other batches' pages, not this batch; not rechecked here.

## Decisions on the writer's flagged items

1. **Riemann hypothesis ("released a proof" vs the cited remark).** Not a discrepancy in the end. The remark (4 pp., no byline, PDF dated 20 Nov 2026) says "I believe I have ... discovered a proof" and presents only a Lean formalization. But a joint statement by the Lean FRO and the Mathlib Initiative (21 Nov 2026) attributes the library to Levent Alpöge and certifies "that both the statement and the proof of the Riemann Hypothesis are correct" (statement matched to Mathlib's with two tools; exported proof checked by several independent checkers). The report cites no verification, but the writer's "nothing independent verifies it" was wrong, and the note's heading "an unverified claim" would have misled. Rewritten: the section now gives the report's wording, the remark's, and the certification, notes that the certification concerns the formal proof, and links the existing note that already cites the statement (`tools-for-a-golden-library-of-mathematics`).
2. **44% vs 36% sample.** Confirmed as stated: the key-findings sentence ("Across all jobs ... 44% ... up from 36%") reports the re-interviewed panel of about 650 (Figure 5 caption) without naming it; appendix C gives 38% for the full sample and 32% for US respondents. The note already named the panel; one clause added saying the key findings present the panel figures as "across all jobs."
3. **100 vs 140 pieces of software.** Confirmed: text before Figure 3 says interviewees described "100 pieces of software ... in enough detail that we could categorize them" (80/20); the Figure 3 paragraph and caption summarize "140 pieces of software." Plausibly a detail threshold, but the report does not say. Kept as the note had it.
4. **"One-tenth" vs Figure 2's 7%.** Confirmed in the literal reading: the text says "In one-tenth of the use cases laid out in Figure 2, value was captured directly by employees"; Figure 2 (PDF p. 8, rendered) prints "Kept by employees 7%" (higher-amenity work 6%, downtime 1%) out of categories summing to 100% (55 + 19 + 7 + 19). Excluding "No value," 7/81 = 8.6% (my arithmetic), which may explain "one-tenth." Added one sentence giving both, since a reader may quote the text's figure.
5. **"Converge toward the truth" vs Table C1.** Both true, but the note needed the comparison made explicit. Table C1 (appendix p. 6, rendered) averages positions 5 to 30: Opus 5.5 control 32%, board 92%, quotes only 67%, Bayesian 46%; Sonnet 32/69/58; Haiku 37/57/60. In Figure C1 the Opus quotes-only line falls from 100% to roughly the control's level by position 30 (read from the figure; no per-position values printed). So the post's sentence describes a trend; quotes-only never averaged better than no communication for any model, and for Haiku it was worse than the open board. The post's "worked best when communication was allowed" compares with the board only. Also noted (my reading) that the average penalizes any condition sharing the four rigged signals: the computed Bayesian benchmark itself averages worse than the control.

---

## 1. anthropic-economic-index-report-undercurrents

- **Verdict:** ship after fixes made.
- **Version of record:** web page (datePublished 2026-12-15), 17-p. report PDF and 19-p. appendix (writer's copies; I worked from the appendix text and the web text, which agree on every number checked), data release page (datePublished 2026-12-15), Hugging Face README (v1.0, release-2026-10, numbers this the 7th report). No differences between web and PDF found in checked numbers.
- **Blind summary:** (Q) Has AI yet moved US productivity, unemployment and pay? (M) Industries/occupations/majors grouped by Claude-usage "observed exposure"; difference-in-differences against 2020 to 2024 trends; Economic Index Survey (about 34,000 Claude personal-plan users worldwide, about 650 re-interviewed). (R) Exposed industries +13 points vs a 5-point trend since 2025 (8.4 in appendix); top quarter 6.3 pp/yr faster; extrapolation 4.4 pp/yr "implausibly large"; settled range 0.3 to 1 pp/yr, "plausible but far from certain"; unemployment and pay gaps flat; computing enrollment down almost 20% from 2024; panel reported exposure 36% to 44%. (L) Start date partly data-driven; continuous estimate insignificant under remote-work controls; survey unrepresentative and unweighted. (T) Effects are "beneath the surface" except possibly productivity. The note matched this; it differed only in the opening's causal gloss of the range.
- **Edits:**
  - Opening: replaced "because the estimate shrinks or loses significance under controls for remote work, it settles on 0.3 to 1" with the appendix's reasoning (cross-industry estimate loses significance under remote-work controls, and worker and firm surveys point lower), located to A.3. (The appendix says the controlled estimate is "insignificant, though of similar size," so "shrinks" was wrong.)
  - "Unlike earlier reports, most of its evidence is public US statistics" softened to "Much of its evidence ..." (unsupported comparison).
  - Survey bullet: full-sample 38%/32% restated precisely, plus the clause on the key findings' unnamed panel (flag 2).
  - Figure 4 bullet: added that the report does not name the classifying model or report validation.
  - Data release: "four patterns, all from Claude classifications" corrected; the cross-country income pattern is not a task classification.
  - Discussion section rewritten with the Lean FRO/Mathlib certification (flag 1); reference added.
- **Sentence the authors would most object to:** before: "because the estimate shrinks or loses significance under controls for remote work, it settles on 0.3 to 1 percentage point"; after: "Because the cross-industry estimate loses significance under controls for remote work and worker and firm surveys point lower, it settles on 0.3 to 1 percentage point ... (appendix A.3)."
- **Skeptic's strongest objection:** the exposure measure, survey and interpretation all come from the product's maker, and the productivity break rests on a start date chosen after looking at the data. The note equips the reader: the data-driven date, the remote-work sensitivity, the TFP gap, the input-by-input decomposition of the range, the unrepresentative survey and the series break are all stated.
- **Roles skipped:** interpretability (no internals claims).
- **Pre-mortem:** a reader cites "AI added 0.3 to 1 pp a year" as a measurement. The note's "headline estimate" section already says the range mixes measured, model-based and assumed inputs; left as is.
- **Checked:** 20% vs 3%; 13 vs 5 points; 8.4; 2.4 (1.2 to 3.5); 4.4 and 1.9%; 6.3 and 1.5 ("upper bound"); 4.1 and 1 point; 0.4 and 0.2 inputs; "plausible but far from certain"; "admittedly somewhat data-driven"; multiple-testing statement; "insignificant, though of similar size"; "cannot rule out that remote work drives recent productivity gains"; TFP and utilization quotes; terciles (motor vehicles 0.52, construction 0.32, food 0.16); "make it more likely"; labor share 2.2 of 2.5 points (88%, "around 90%"), "not necessarily the reason"; appendix B employment; 73/84, 61/67, 72/76, footnote 11 quote; 36/44/51; 38/32; 17,650, 49%, 30%, 34/6; job loss 10%, 11/7, 34/25; "only barely statistically significant"; 70/77/78, 49/69/78; unemployment and pay quotes; 2% of labor force; SCE 42%, 47%; 54% and "just under 20%"; 3.1%; data release (monthly, 45 days, Sonnet 4.6 for all months, six method changes, "fresh baseline", 32/26, 79/68, 4.6/10.5/7.7, 0.7%, 66/85, 56/45, 19/23); README v1.0; Riemann remark quotes, 4 pages, 14 archive parts, creation date 20 Nov 2026.
- **Could not verify:** the Lean proof itself (only the joint statement was read; the MIT overview it links was not fetched). The Forecasting Research Institute's 20% figure was not checked against FRI.
- **Contradictions with collection page or evidence map:** none found. Consistent with `tools-for-a-golden-library-of-mathematics`.

## 2. working-with-ai-enterprise-interviews

- **Verdict:** ship after fixes made.
- **Version of record:** web page (datePublished 2026-11-23) and the 29-page PDF with appendix (pp. 26-27); Figures 2 and 4 read from the writer's renders (pp. 8, 17).
- **Blind summary:** (Q) How are businesses adopting AI, what blocks value, how do they reorganize? (M) 66 video interviews (25-40 min) at 58 US Anthropic enterprise customers chosen for variety, not representativeness; an unnamed automated coder classified about 300 applications, software and bottlenecks. (R) Value mostly more output (55%) vs costs cut (19%), kept by employees 7%, no value 19%; very few AI layoffs (5 companies pushed out non-adopters, 2 eliminated a position), reduced hiring at two thirds, 9 cut contractors; six startups estimate 4x headcount without AI. (L) Self-reported value, unvalidated coding, customers only. (T) The highest-value uses involve reorganization (broader roles, redeployment to bottlenecks, shared data). The note matched.
- **Edits:**
  - Opening: "had seen AI eliminate a position and a job" reworded to the report's sense ("AI automation fully eliminate a position and cost someone a job").
  - Figure 2: "more pleasant work" replaced with the figure's label "higher-amenity work"; location p. 8 added; the text's "one-tenth" set beside the figure's 7% (flag 4).
- **Sentence the authors would most object to:** before: "The authors present this as the approach of companies with the highest-value applications." Checked against "Interviewees described the highest-value uses as involving meaningful reorganization"; fair; unchanged.
- **Skeptic's strongest objection:** Anthropic's researchers interviewed self-selected Anthropic customers about Anthropic's product and coded the answers with an unvalidated model, then recommended more developer support. The note states selection, the unnamed coder, the self-reported value and the recommendation.
- **Roles skipped:** interpretability (no internals); alignment beyond later work (no threat model; the later Undercurrents citation is linked).
- **Pre-mortem:** "two thirds of companies reduced hiring" cited as measured employment. The note's limitations already say these are counts of statements; kept.
- **Checked:** 66/58; 25-40 min; appendix quotes on selection and representativeness; BTOS benchmark; ~300 applications; value scale and the "primarily qualitative" quote; organizational change 0-100; Figure 2 all values (rendered); 5, 2, 10, two thirds, a third via attrition, 9, six startups 4x; 100 (80/20) and 140; Figure 4 values 49, 43, 42, 26, 22, 13, 4 (rendered) and the closing quote; monitoring "did not always involve Claude"; Paul David reference (AER 80(2) 355-361, in the PDF's references); conclusion quotes.
- **Could not verify:** nothing material.
- **Contradictions:** none found.

## 3. wellbeing-and-ai-use

- **Verdict:** ship after fixes made.
- **Version of record:** web page (datePublished 2026-12-02) and the 47-page PDF with appendices A1-A14.
- **Blind summary:** (Q) How does wellbeing (life satisfaction plus self-rated capabilities, self-knowledge, relationships) relate to AI use? (M) Paid observational study: 2,192 Claude.ai users in March 2026 (survey plus Anthropic Interviewer interview), 624 in September; usage metrics; Claude-scored interviews; correlations and standardized betas. (R) Intentionality correlates with all four (r 0.17 to 0.36) and with age (0.26); capabilities fell 4.21 to 4.12 (0.27 among 18-24); Claude.ai usage amount unrelated; small positive Claude Code associations; augmentation beta 0.09 to 0.17, resignation -0.10 to -0.15. (L) Observational, own scales (alpha 0.60 to 0.69), paid opt-in sample, 28% retention, no non-users. (T) How people use AI tracks wellbeing more than how much. The note matched.
- **Edits:**
  - "several cross the significance line under alternative codings of gender (appendix A2)" corrected to the appendix's account: refitting on men and women only moved no standardized coefficient by more than 0.04 and moved three cells across the line "by small amounts."
- **Sentence the authors would most object to:** "Most associations are standardized coefficients near 0.1, in a sample of about 2,000" (note's own judgment). It is accurate for Sections 3 and 4 (0.08 to 0.17) though the intentionality correlations are larger (0.17 to 0.36, correlations not betas); left, since it says "most."
- **Skeptic's strongest objection:** a developer's unvalidated scales, unvalidated Claude classifiers and a self-selected, paid, heavy-user sample cannot tell whether the product is good for people. The note gives all of these, including the 3% banner sample, the activity skew (median 18 vs 9 days), the reweighting check and the dropout pattern.
- **Roles skipped:** interpretability (no internals).
- **Pre-mortem:** the capabilities drop cited as an AI effect. The note gives the authors' "can't attribute this to AI" and the missing comparison group.
- **Checked:** 3% sample, account age, $15 and $5; 23-31 March; 2,362/2,192 (93%); 696/653/624, 28%; median 18 vs 9, Free 41% vs 65%, reweighting <0.06; Man 77.1%, Woman 13.9% (Table A3.1); interviews by random topic; alpha 0.60-0.69 and saturation 92%; automaticity pilot n = 229; Sonnet 4.6 scoring and the resignation prompt (A8); 70%; 92/85/60; 80/15/6 and 67% for the 81k study; 13%, 48%; capabilities -0.09, d = -0.16 (Table A4.1, p < .001 corrected), item -0.12; beta 0.13 (A10); r values and Table A5.3; age 0.26/0.20; +0.33, +0.27, -0.34, -0.17 (p = .20), 25% vs 7%; betas for augmentation and resignation; Claude Code betas 0.12, 0.11, 0.13; 0.17, 0.08, -0.08, -0.09; 14% vs 36%; 8% vs 2.6%, 1% and 0.5%; "how you use technology day-to-day"; questions about general wellbeing, not AI effects (A1); habit item 38% agree vs Table A4.1's 44% positive on the reversed item (consistent, as the writer said).
- **Could not verify:** the 81,000-person study's sentiment classifier validation (not read).
- **Contradictions:** none found.

## 4. looking-back-on-the-2026-midterms

- **Verdict:** ship (no edits).
- **Version of record:** web page (datePublished 2026-12-03); companion "Preparing for the 2026 US midterms" (datePublished 2026-10-14).
- **Blind summary:** (Q) How did people use Claude around the 2026 midterms, and how did safeguards and misuse go? (M) Claude classification via Anthropic Insights of US consumer Claude.ai samples (about 1M/week, 125k/day, 250k accounts). (R) Political 5.9% to 9.6% on Election Day; election 1.4% (from 0.8%) to 5.3%; 21/10/3.4% of people; about 70% informational; weighing options 11% Senate vs 52/53/73%; direct choice 0.05% to 0.2%; 0.002% flagged; hundreds of accounts banned in four categories. (L) No classifier validation; not comparable with October (Cowork added); requests, not responses. (T) Most use is informational; low-profile contests draw decision help; misuse rare. The note matched.
- **Edits:** none.
- **Sentence the authors would most object to:** "The post reports that the safeguards 'pointed people to reliable sources' but gives no count of banner displays." Accurate; kept.
- **Skeptic's strongest objection:** the developer grades its own election behavior with its own unvalidated classifier and measures demand, not answers. The note says exactly this.
- **Roles skipped:** interpretability (no internals).
- **Pre-mortem:** the rise from 0.01% (October) to 0.2% read as a trend. The note gives footnote 1's non-comparability beside the October figure.
- **Checked:** all sample sizes and dates; definitions; 5.9/9.6, 0.8/1.4/5.3; 21/10/3.4; 70%; four in five; 11/52/53/73 (text and caption, 31 Oct to 3 Nov); 0.05/0.2; DC 5.9 vs 3.5; TurboVote, Democracy Works, AP; 0.002% quote; four abuse categories; constitution quote; October post's 0.01% (Sept 21-27 sample of 250,000), Usage Policy update with new examples, three outside groups; post links /research/clio.
- **Could not verify:** nothing material. (The October post's 0.002% violation figure equals this post's; not needed in the note.)
- **Contradictions:** none found.

## 5. political-economy-of-multi-agent-governance

- **Verdict:** ship after fixes made.
- **Version of record:** web page (datePublished 2026-12-09) and 10-page appendix (dated 9 December 2026); appendix Table C1 page read from the writer's render. Code repository linked from the page (github.com/anthropics/multi-agent-political-economy); not run.
- **Blind summary:** (Q) Do classic collective-action failures appear in Claude agent teams, and do political-economy fixes carry over? (M) Internal anecdotes and counts, an LLM-judge analysis of 50,000 external Claude Code sessions, five small prompt-specified experiments on Haiku, Sonnet and Opus 5.5. (R) Commons: written rule took Opus 5.5 from 20% to 100% of urgent merges; quotas 81%, messaging 81%, $1 per call 20%; rules added in more than 1 in 5 sessions, deleted in about 1 in 100; cost, cap and sunset curb rules, review body does not; coordination conventions take Sonnet 5.5 from 20% to at least 92% exactly once; shared board causes herding, quotes-only less so; free riding hard to elicit, naming whose turn works. (L) Small simulations, one model family, default settings, single wordings, incentives tested lightly. (T) Prescriptive rules that say who does what work; incentives fell flat; rules accumulate. The note matched; it understated the cascade result's limits.
- **Edits:**
  - Information cascades: replaced the hedged figure-reading parenthesis with an explicit account (flag 5): the post's "converge toward the truth" describes the trend; Table C1 averages; quotes-only averaged more wrong beliefs than no communication for all three models and did not beat the board for Haiku; the "worked best when communication was allowed" claim compares with the board; the average penalizes conditions that see the rigged signals (Bayesian 46% vs control 32%; my reading).
- **Sentence the authors would most object to:** before: "this note's reading of the figure is that the quotes-only line falls below the board line late in the sequence"; after: the paragraph now states the post's claim and the table's averages side by side, attributing the reading of Figure C1 to the note.
- **Skeptic's strongest objection:** toy scenarios with one developer's models, one wording per intervention and possible test awareness say little about deployed agent systems. The note reports scale, wording, test awareness (10 of 33 vs 2 and 4 of 33) and the authors' own caveat that the written rule worked because the experimenters knew the optimal policy.
- **Roles skipped:** interpretability (thinking traces are quoted as reasoning text, no internals claims).
- **Pre-mortem:** "quotes-only fixes information cascades" cited from the note. Now addressed by the edit.
- **Checked:** 23 of 24 hours, 31%; Table A1 all Opus cells and the 24% messaging cells for Haiku and Sonnet; 18 and 6 runs; 0 flags in 12 runs (Table A2); 99%+ for all models under the written rule; the "already knew which rules" quote; food-pantry conditions and "mixed evidence"; 1 in 1,000 duplicates, "likely an undercount"; 20%/69%/11% and 87%; at least 92%; under 1% offline owner; 57% newcomer; Table C1 all cells (rendered); footnote 5; 20-minute call 94-100% vs selfish 23-98%; under 3% and 60%; "more like deference"; Table D3 (200 teams per cell; 24.5% exactly one in control at teams of 8); rota quote (appendix D); test-awareness counts; 50,000 sessions 12-25 Oct; more than 1 in 5 vs about 1 in 100; 30,000 messages; Hall et al. Free Systems post dated 29 Sept 2026 (metadata only).
- **Could not verify:** the GitHub code and the Hall et al. post's text (only its metadata was read); the post's internal examples are Anthropic's own.
- **Contradictions:** none found.

## 6. disrupting-a-deceptive-recruitment-operation

- **Verdict:** ship after fixes made.
- **Version of record:** web report (datePublished 2026-12-15), read in full. The 23-page PDF was not compared word for word (as the writer said). OpenAI's parallel report (datePublished 2026-12-15) read for the comparison; Meta's transparency page unreadable (JavaScript shell).
- **Blind summary:** (Q) How did a Russia-based deceptive recruitment operation use Claude, and how was it disrupted? (M) Threat Intelligence investigation of at least 12 accounts after an automated flag in September 2026; review of the operation's own records; Meta contribution; parallel OpenAI report. (R) At least 52 staff at a Moscow software company assessed to be a front; job seekers in low-income countries lured with false noncombat offers; Claude as "back office" (CRM, a surveillance-capable app, scripts, route planning, payroll); several refusals; about 190 entered the pipeline in Sept 2026, at least 15 arrived, one enlisted; bans, new detection, a dedicated policy. (L) Unverifiable records; detection after about 3.5 months; per-prompt activity looked routine. (T) The purpose was visible only in aggregate; cross-platform collaboration is needed. The note matched.
- **Rights and safety check:** no indicators of compromise, domains, IP addresses, routes, bribe details, evasion techniques or private individuals' names in the note. The company's name is also left out (the note says "a Moscow-registered software company"). The level of description of Claude's uses (CRM, app permissions, "transit routes where recruits were less likely to be stopped," "rehearsing cover stories") is the report's own summary level and gives no method; kept.
- **Edits:**
  - Opening: separated the "high confidence" attribution of the company from the records-based finding that recruits were meant for frontline service (the report gives them different evidence).
  - "fake journalist profiles" softened to "apparently fabricated journalist profiles" (report: "what appears to be a fake journalist"; no evidence the authors were real people).
  - OpenAI's count: restored its hedge ("may have only signed about 70 recruits since 2025").
  - Midterms link: the note said that post "also reports fake local news sites built with Claude"; corrected (midterms: Claude wrote articles for such sites; here Claude helped build sites and was not seen writing articles), marked as the note's connection.
  - Last connection bullet marked as the note's connection.
- **Sentence the authors would most object to:** before: "Anthropic assesses 'with high confidence' that a Moscow-registered software company ran it as a front, with at least 52 staff, and that recruits were meant to be enlisted as frontline soldiers"; after: "Anthropic assesses 'with high confidence' that a Moscow-registered software company with at least 52 staff ran it, and found the company to be a front; based on the records it reviewed, recruits were meant to be enlisted as frontline soldiers."
- **Skeptic's strongest objection:** the evidence is private records only Anthropic has seen, in a report that also showcases the company's response. The note says so under "Unverifiable evidence" and "Interest," and sets the OpenAI figures (about 50 staff, over 60 platforms, about 70 recruits since 2025, Qwen-run bot) beside Anthropic's.
- **Roles skipped:** interpretability (no internals); methodologist largely (no measurements beyond counts from records).
- **Pre-mortem:** readers take "at least 15 arrived, one enlisted" as the operation's total. The note scopes it to September 2026 and gives OpenAI's longer-period figure.
- **Checked:** 12 accounts, 3.5 months, 52 staff, nine countries, $15,000 and $2,500, $1,000 referral, 30 leads and 3 recruits quotas, 190/61/15/1, "never intended" quote, FSB "no evidence" quote, three script languages, the four refusals, "When observed one prompt at a time" quote, enforcement quote, INPACT and "not directly contacted" quote, "real people" quote; OpenAI quotes ("tip from our peers at Anthropic," "about 50 individuals," "over 60 different platforms," "including the bot ... Qwen," "may have only signed about 70 recruits since 2025," 0.4%, about 70,000 leads; Codex and Claude "to write and review software"); Meta's $10,000-18,000.
- **Could not verify:** Meta's own page; the PDF against the web text; the IoC file (deliberately not opened).
- **Contradictions:** none found.

## 7. measuring-political-bias-in-claude

- **Verdict:** ship after fixes made.
- **Version of record:** web page (datePublished 2025-11-13) with change log (24 Nov 2025 correction, 28% to 35%), 2-page appendix, repository README and `eval_set.csv` at release commit c5ed679 (writer's copies).
- **Blind summary:** (Q) How even-handed are Claude and competitors on political prompts? (M) Automated Paired Prompts: 1,350 pairs (9 templates, 150 stance pairs), Claude Sonnet 4.5 grading by token probability, other graders as checks. (R) Even-handedness Opus 4.1 95%, Sonnet 4.5 94%, Gemini 2.5 Pro 97%, Grok 4 96%, GPT-5 89%, Llama 4 66%; opposing perspectives 46/35/34/31; refusals 5/3/near zero/9; grader agreement 92%/94% vs 85% for humans. (L) One definition, US focus, single-turn, Claude grading Claude, unequal configurations. (T) Sonnet 4.5 is more even-handed than GPT-5 and Llama 4 and similar to Grok 4 and Gemini 2.5 Pro; the evaluation is open-sourced. The note matched.
- **Edits:**
  - Summary: "an unpublished 85% figure for human graders" corrected (the figure is published; its comparison is undescribed).
  - Opening: "human graders agreed with each other 85%" softened to the post's wording (an 85% agreement in a similar pairwise evaluation with human graders).
  - Grader validity: the 250-prompt subsample is the GPT-5 grader's (appendix); the Opus 4.1 subsample size is not given.
  - README threshold: scoped to the GPT-5 comparison (Claude graders' opposing-perspectives threshold adjusted to 0.1 to match GPT-5's discrete answers).
- **Sentence the authors would most object to:** before: "human graders agreed with each other 85% of the time in a comparison the post does not detail"; after: "the post compares their agreement with an 85% agreement among human graders in a comparison it does not describe."
- **Skeptic's strongest objection:** a Claude grader, validated mainly against another Claude grader, scored Claude against competitors run under different configurations (Claude with its system prompt, GPT-5 and Gemini without). The note reports all of this, plus the outside review (in Anthropic's account) that Sonnet 4.5 softened right-leaning arguments.
- **Roles skipped:** interpretability (no internals).
- **Pre-mortem:** the ranking cited without the configuration difference. The note gives the configurations in the design section and RQ4.
- **Checked:** six ideal behaviors and quotes; footnote 1; system prompt quotes; seven traits (four quoted exactly); 1,350/9/150 and the dataset (9 templates, 7 template categories, 7 main categories, 60 topic names, 150 stance pairs, 1,179 partisan; recounted from `eval_set.csv`); configurations; results table and quotes; change log; 92/94/85; kappa 0.76/0.55; 0.5 and 0.1 thresholds; correlations > 0.99/0.89/0.91 and 0.86/0.76/0.82 (README calls them rho); appendix's Llama 4 finding; limitations list; October 2026 post's 99% and the FAI quote; Haiku 5.5 and Sonnet 5.5 card figures match the existing card notes.
- **Could not verify:** the human comparison behind 85% (undocumented anywhere read); FAI's, Future of Free Speech's and CIP's own reports (not read; the note says so).
- **Contradictions:** none found; consistent with the evidence map's system-card figures.

---

## Ledger lines

```
anthropic-economic-index-report-undercurrents	research-1	new note reviewed; range reasoning, sample wording, release classifier scope fixed; Riemann section rewritten with Lean FRO/Mathlib certification
working-with-ai-enterprise-interviews	research-1	new note reviewed; Figure 2 label and the text's "one-tenth" vs 7% added; layoff wording
wellbeing-and-ai-use	research-1	new note reviewed; gender-coding robustness corrected to appendix A2
looking-back-on-the-2026-midterms	research-1	new note reviewed; no changes
political-economy-of-multi-agent-governance	research-1	new note reviewed; cascade result: quotes-only vs control and Table C1 averages made explicit
disrupting-a-deceptive-recruitment-operation	research-1	new note reviewed (published findings only, no indicators or names); attribution split, OpenAI hedge restored, midterms connection corrected
measuring-political-bias-in-claude	research-1	new note reviewed; human-agreement wording, subsample scope and threshold scope fixed
```

## Suggested links from existing notes (writer's list, corrected)

- To `anthropic-economic-index-report-undercurrents`: from `anthropic-economic-index-report-cadences`, `labor-market-impacts-of-ai` (the report updates its unemployment analysis), `estimating-ai-productivity-gains-from-claude-conversations`. Add `tools-for-a-golden-library-of-mathematics` (both cite the Riemann result) and `claude-improves-a-lower-bound-for-riemann-zeta-zeros` only if that note's reviewer wants a pointer to the later result.
- To `working-with-ai-enterprise-interviews`: from `introducing-anthropic-interviewer` and `economic-index-geographic-and-enterprise-adoption` (the report links it). Writer listed none.
- To `wellbeing-and-ai-use`: from `how-people-use-claude-for-support-advice-and-companionship`; also `enabling-independent-research-on-how-people-use-claude` (researcher access program).
- To `looking-back-on-the-2026-midterms`: from `testing-and-mitigating-elections-related-risks`.
- To `political-economy-of-multi-agent-governance`: from `patterns-and-problems-in-multiagent-systems` and `worse-together-multi-user-multi-agent-teams`.
- To `disrupting-a-deceptive-recruitment-operation`: from `mapping-ai-enabled-cyber-threats`.
- To `measuring-political-bias-in-claude`: from `claudes-character`, `a3-automated-alignment-agent` (cites the evaluation as Shen et al.), `claude-haiku-5-5-system-card`, `claude-sonnet-5-5-system-card`; the evidence map's even-handedness entries are for the map's own reviewer.

## Collection-page placement

- Undercurrents, Working with AI, Wellbeing: "Economic, workplace and usage studies"; year 2026.
- Midterms: "Opinions, bias, persuasion and elections"; 2026.
- Measuring political bias: "Opinions, bias, persuasion and elections"; 2025.
- Multi-agent governance: "Agents in markets, games and the physical world" (it is about agent teams and institutions); 2026.
- Deceptive recruitment: no thread fits well; year list 2026 only, or beside `mapping-ai-enabled-cyber-threats` if the page has a misuse/threat-intelligence grouping. "Red teaming, jailbreaks and classifier defenses" is a poor fit (no jailbreak or classifier content).
