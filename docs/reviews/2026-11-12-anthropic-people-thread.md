# Review memos: How people use Claude: usage, education and interview studies thread

Reviews of the notes in the Anthropic Research collection's How people use Claude: usage, education and interview studies thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## anthropic-education-report-how-educators-use-claude

### anthropic-education-report-how-educators-use-claude

**Verdict:** ship after fixes made.

**Version of record.** anthropic.com/research post, 27 August 2025 (its citation block gives 26 August and a /news/ URL). No paper. Word diff of the live page (November 2026) against the vault copy (May 2026): no change in wording or numbers. Both charts rendered and read (`dl/people/educators/f1.png`, `f2.png`). No released dataset.

**Blind summary.** Q: what do university educators use Claude.ai for, and which tasks do they delegate? M: Free/Pro accounts with higher-ed email domains, 22 May-2 June 2025; a Claude filter told to keep educator tasks and "err on the side of conservatism" keeps ~74,000 conversations (~1.5% of higher-ed conversations); each matched to an O*NET postsecondary task; augmentation/automation from the Economic Index; plus survey and qualitative data from 22 Northeastern early-adopter faculty. R: develop curricula 57%, research 13%, assess student performance 7%; teaching 77.4% augmentation; finances 65.0% automation; "maintaining student records and evaluating academic performance" 48.9% automation, presented as grading. L: narrow filter, higher-ed only, early adopters, one institution, one platform, short window. Takeaway: educators automate drudgery and collaborate on context-heavy work; grading automation is a concern.
Differences from the note: numbers all matched; the note carried the report's join of the 48.9% (task-chart category) with the 7% (top-uses grouping) as if one category, did not say who classified or that nothing was validated, and did not report the subcategory split or the 44% automation for curriculum development.

**Edits made.**
- Summary (frontmatter): 48.9% now attributed to the category "student records and the evaluation of academic performance", not "grading-related conversations".
- Conversation analysis: added the two-step identification (domain, then unnamed Claude model's judgment) and that no check of filter, O*NET matching or augmentation/automation labels against human coding is reported.
- Augmentation and automation: added the Economic Index subcategories shown in the chart and that 53.5 of teaching's 77.4 augmentation points are "learning".
- Which tasks are delegated: added curriculum development at 44% automation (56/44 in the top-uses chart; 44.1% as our sum of the task chart's two automation segments), close to admissions.
- Grading: rewrote to separate the two groupings (48.9% from the task chart's records-and-evaluation category; 7% from "Assess student performance", which that chart shows at 51/49), noted the category includes record-keeping, and that the survey question and ratings are not given.
- Limitations: no per-category counts, intervals or dataset.

**Sentence the authors would most object to.** Before: "The category that includes grading was the second most automation-heavy, with 48.9% of grading-related conversations classified as automation, although it made up only 7% of conversations studied." After: the 48.9% and the 7% each attributed to their own chart and grouping. The authors might say the two groupings are the same thing at different granularity; the charts' near-identical 49% suggests so, and the note now says the report does not state how they relate.

**Skeptic's strongest objection.** "Educators" are whoever an unnamed Claude model judged to be doing an educator's task on a university email account, with no reported validation and a filter told to be conservative, so the task mix (and the headline grading-automation share) may say as much about the filter's notion of an educator task as about educators. The note now states the identification method, the 1.5% capture rate, and the absence of validation; RQ2 already asks for it.

**Roles skipped.** Interpretability: no internals claims. Alignment: only "later work"; the September 2025 Economic Index note links to this report for a rise in instructional-material tasks (not re-verified); no re-analysis found.

**Pre-mortem.** A reader repeats "half of professors' grading with AI is fully automated". The note now says the 48.9% is a share of classified conversations in a category that also covers record-keeping, from a filtered sample, with "automation" as the Economic Index's directive plus feedback-loop categories.

**Checked against the source.**
- Method: ~74,000; 22 May-2 June (footnote 1); filter quotes (footnote 2); ~1.5%; O*NET "Postsecondary"; 22 Northeastern faculty; 29% own learning.
- Top uses chart: 57/13/7; 56-44, 63-37, 51-49.
- Task chart: 77.4 (4.2+19.7+53.5), 70.0 (5+58.7+6.3), 67.5 (12+42.4+13.1), 66.9 (chart sums to 66.8, rounding), 65.0, 48.9 (8.5+40.4), 44.7; curricula 44.1 (5.1+39).
- Quotes: "Err on the side of conservatism", "students doing their own coursework", "prohibitively expensive (time) to do [before] now becomes possible", "will never again assign a traditional research paper", "seem to agree", "represents only 7%", "grading-related conversations", "an exploration".

**Could not verify / not read.** Gallup survey (5.9 hours) and the Economic Index paper, as the note already says. Secondary coverage found, not read: Axios (26 Aug 2025). No published critique found.

**Contradictions with collection page or evidence map.** None.

anthropic-education-report-how-educators-use-claude	research-1	Grading 48.9% vs 7% are two groupings, educator identification and no validation, augmentation subcategories, curricula 44% automation


## anthropic-education-report-how-university-students-use-claude

### anthropic-education-report-how-university-students-use-claude

**Verdict:** ship after fixes made.

**Version of record.** anthropic.com post, 8 April 2025 (now served at /research/...; the /news/ URL in the note's `source` redirects there). No arXiv or paper version. Word diff of the live page (November 2026) against the vault copy (fetched May 2026): no change in wording or numbers. All five figures rendered and read (`dl/people/students/f1-f5.png`). No released dataset (Hugging Face `Anthropic/*` listing checked: none for education). Also read: Clio paper, arXiv:2412.13678 (v1 is the only version), Appendices C and G, to check the post's footnote 3.

**Blind summary.** Q: how do university students use Claude.ai, by subject, interaction style and cognitive level? M: ~1M conversations from Free/Pro accounts with higher-ed email domains worldwide, one 18-day window; Claude filter for academic relevance leaves 574,740; Claude classifies subject (NCES), four interaction patterns, and Bloom (Anderson-Krathwohl) level of Claude's responses. R: CS 38.6% of conversations vs 5.4% of US degrees; four patterns 23-29% each, ~47% Direct; Creating 39.8% and Analyzing 30.2% of Claude's responses. L: early adopters, one platform, classification errors, one window, no learning outcomes, Bloom applied to an AI. Takeaway: students hand higher-order work to the AI, which raises questions about offloading.
Differences from the note: the note matched on every number; it omitted the chart-only figures (Evaluating 5.5%, Psychology 2.6% vs 6.4%), the unit and geography mismatch in the degree comparison, and it accepted the post's statement that the Clio paper validates the filter.

**Edits made.**
- The sample: added how students were identified (domain, then a Claude judgment per conversation) and that the post names neither the model nor the window's dates.
- Subjects: added the chart's other four subjects with values (Psychology underrepresented about as much as Health, which the text omits; ratio marked as our arithmetic); added that shares are of conversations not students, that the sample is global while the comparison is US degrees, and that the post's "lower adoption rates" is a share of classified conversations.
- Bloom: added Evaluating 5.5% from the chart and that the "inverted" description fits Creating and Analyzing against the lower three levels, not the whole hierarchy (marked as the note's reading).
- Prompts section: replaced "a filter the post says was validated in the earlier Clio paper" with the post's quote and what the Clio paper contains: it describes the screener (Claude 3 Haiku, yes/no, App. G.3) but its validation table (App. C, Table 4) covers summaries, concern score and clustering, not a screener.
- Limitations: no validation for filter or subject labels either, no confidence intervals, no dataset released.

**Sentence the authors would most object to.** Before: "a filter the post says was validated in the earlier Clio paper." (Not an objection to the note so much as the place the note repeats the post's claim.) After: the post's quote, followed by what the Clio paper validates and does not. The authors might object that the Clio paper's end-to-end synthetic reconstruction (94%) covers filtering in spirit; it does not test a screener question.

**Skeptic's strongest objection.** Every category in the report (who is a student, which subject, which interaction style, which Bloom level) is assigned by an unnamed Claude model with no reported human agreement, so the headline shares are as good as an unvalidated classifier, measured by the company whose product is under study. The note now equips the reader: it states who classified, that no validation is reported, and what the cited Clio validation covers.

**Roles skipped.** Interpretability: no claims about model internals (per the addendum). Alignment: only its "what did later work find" question applies; the later reports linked (educators, fluency index, Economic Index software-development note, Values in the Wild) extend rather than revise it; no re-analysis found.

**Pre-mortem.** A reader cites "CS students are 7x overrepresented in AI adoption" from this note. The note now says the measure is share of classified conversations from a global sample against US degrees, and that it is not a per-student adoption rate.

**Checked against the source.**
- Sample: ~1M, 574,740, 18 days, .edu/.ac.uk, filter wording (footnote 3), Transactional/Dialogic (footnote 5), Anderson and Krathwohl (footnote 6).
- Uses: 39.3, 33.5, 11.0, 6.5, 3.2, 2.4.
- Subjects (text and chart): 38.6/5.4 (36.8 in key findings, internal inconsistency kept as the note had it), 15.2/9.2, 8.9/18.6, 5.5/13.1, 6.4/12.5; chart: 7.6/7.5, 6.9/7.0, 2.6/6.4, 3.8/4.4.
- Interaction: 23-29%, ~47% Direct; Education 74.4% Output Creation (chart: 33.8 + 40.6), 3.8% of conversations; NatSci problem solving (29.7 + 32.5).
- Bloom (chart): 39.8, 5.5, 30.2, 10.9, 10.0, 1.8.
- Quotes: "might also be cheating", "An inverted pyramid, after all, can topple over.", the filter question, "emphasizes the Socratic method and conceptual understanding over direct answers", "details and validates this filtering mechanism", "lower adoption rates relative to their enrollment numbers".

**Could not verify / not read.** Did not re-verify the "How it connects" claims about Values in the Wild and the Economic Index software-development report (other notes' sources). Outside commentary found by search but not read (news and blog coverage, not critiques): the-decoder.com, jeannebealaw.substack.com, markcarrigan.net. No published critique or replication found.

**Contradictions with collection page or evidence map.** None; the collection page only lists the note, and the evidence map does not cite it.

anthropic-education-report-how-university-students-use-claude	research-1	Who identified students (domain + unnamed Claude filter), Clio paper does not validate the screener, chart-only subjects and Evaluating 5.5%, conversation share vs adoption


## anthropic-education-report-the-ai-fluency-index

### anthropic-education-report-the-ai-fluency-index

**Verdict:** ship after fixes made.

**Version of record.** The post (23 February 2026), whose anthropic.com address now redirects to academy.claude.com/tutorials/the-ai-fluency-index. Word diff of the redirected version (November 2026) against the vault copy (May 2026): footnote 2's sample dates changed from "January 20–26, 2025" to "January 20–26, 2026"; the citation block's date changed from 2026-02-16 to 2026-02-23 and its URL to the Academy address; author punctuation in the block fixed. No other wording or number changed. All three charts rendered and read (`dl/people/fluency/f1-f3.png`). No released dataset.

**Blind summary.** Q: do Claude.ai users show "AI fluency" behaviors, as a baseline for change over time? M: 11 of 24 behaviors from the 4D framework (Dakan and Feller with Anthropic); 9,830 multi-turn conversations, one week of January 2026; 11 binary Claude Sonnet 4 classifiers, Haiku 3.5 for language; screener checked on 200 removed chats; "reliability" = day and language stability. R: iteration 85.7%; iterative conversations show 2.67 other behaviors vs 1.33, 5.6x questioning reasoning, 4x missing context; artifact conversations (12.3%) +14.7 goal, +14.5 format, +13.4 examples, +9.7 iterate, -5.2 missing context, -3.7 fact-check, -3.1 reasoning. L: early adopters, one week, 11 of 24, binary, implicit behaviors, correlational. Takeaway: fluency goes with iteration; polished artifacts coincide with less evaluation.
Differences from the note: numbers matched; the note called the day/language comparison a reliability check without saying it is not classifier accuracy, missed the silent date correction, gave no base rates for the small pp differences, and did not define what "fluency" operationally is.

**Edits made.**
- Terms: new entry "AI fluency, as measured here": the report's own phrase ("we take to represent"), operational definition (classifier-judged presence of 11 behaviors), no test against skill measured another way, framework developed "in collaboration with Anthropic" which offers a course on it.
- What the report does: day/language stability is not accuracy; no human comparison for the classifiers; the 200-chat review covered only screened-out chats; no intervals or tests; footnote 2's 2025 corrected silently to 2026 in the current version (replaces "footnote 2 dates the sample to 2025").
- Iteration: added the chart's base rates (17.9 vs 3.2; 22.8 vs 5.7), the authors' named common factors, and a structural point marked as the note's (iteration is one of the 11 and adds turns).
- Artifacts: added base rates (15.8 vs 21; 5.5 vs 9.2; 13 vs 16.2).
- References: both citation-block dates and what else changed between versions.

**Sentence the authors would most object to.** Before: "As a reliability check, behavior rates were compared across days of the week and across six languages" (accurate to the post's wording but reads as classifier reliability). After: "To assess 'the reliability of our sample,' ... That is a check of stability across subsets, not of accuracy." The authors might object to the structural point about iteration; it is labeled as the note's.

**Skeptic's strongest objection.** "Fluency" here is whatever a Claude classifier detects users saying to Claude, against a framework Anthropic co-developed and teaches, with no validation against human coders or against outcomes, so the index measures conversational style visible to the vendor's model rather than skill. The note now gives the reader the operational definition, the absence of validation, and the interest facts.

**Roles skipped.** Interpretability: no internals claims. Alignment: only "later work"; the report promises cohort and qualitative follow-ups; no later Anthropic fluency report is in the collection, and none found.

**Pre-mortem.** A reader cites "artifacts make users less critical" as causal and as a large effect. The note now gives base rates (for example fact-checking 5.5% vs 9.2%), keeps the authors' three explanations and "correlational", and says no significance tests are reported.

**Checked against the source.**
- Method: 24/11/13 behaviors; 9,830; 7-day window; Sonnet 4 and Haiku 3.5 (footnote 1); 200 screened-out chats; 1-5 pp by day, 3 pp by language, six languages, Saturday 81.4 vs weekday 87.9 (footnote 2).
- Prevalence chart: 85.7, 51.1, 41.1, 30, 30, 22.7, 20.3, 17.6, 15.8, 10.1, 8.7; discernment ranks 7, 9, 11.
- Iteration chart: n 8,424/1,406; 2.67 vs 1.33; 54.5/30.9, 44.4/21.8, 22.8/5.7, 32.4/16.1, 17.9/3.2; 5.6x and 4x reproduce from these.
- Artifact chart: n 1,209/8,621; 94.1/84.5 (+9.6 by our arithmetic, printed +9.7), 64/49.3, 52.9/39.5, 42.8/28.3, 5.5/9.2, 13/16.2 (-3.2 by our arithmetic, printed -3.1), 15.8/21. Weighted totals reproduce the prevalence chart (e.g. 15.8% questioning reasoning), our arithmetic.
- Quotes: "exemplify safe and effective human-AI collaboration", "a taxonomy of behaviors that we take to represent AI fluency", "in collaboration with Anthropic", "the reliability of our sample", "Push back if my assumptions are wrong", "Tell me what you're uncertain about".

**Could not verify / not read.** A preprint indexed on synapsesocial.com (papers/699e91eaf5123be5ed04fb77) is described in search results as a critique of the report's conceptual foundations ("seven structural errors"); the page was behind a bot check and rate limit, so it was not read and is not cited. News coverage (the-decoder.com, others) not read. The 4D framework course not read (as the note says).

**Contradictions with collection page or evidence map.** None.

anthropic-education-report-the-ai-fluency-index	research-1	Construct of "fluency" defined operationally, stability check is not classifier validation, silent footnote date correction, base rates for iteration and artifact differences


## disempowerment-patterns-in-real-world-ai-usage

### Review memo: disempowerment-patterns-in-real-world-ai-usage

**Verdict:** ship after fixes made.

#### Version of record

arXiv:2601.19062v1 (27 January 2026), read in full from the LaTeX source in the vault tarball (main.tex, all tables and prompt files) plus the vault PDF, with figure pages rendered (pdftoppm) for Figures 2, 14 and 15. arXiv still lists only v1 (checked November 2026). The paper is listed as an ICML 2026 poster (icml.cc/virtual/2026/poster/62751, OpenReview id dhzRnzD9jR); the OpenReview page and PDF were blocked by a challenge page and no PMLR entry was found, so the camera-ready version was not read. The source uses `icml2025.sty` with `[accepted]`. The summary post (anthropic.com, 28 January 2026) was read from the vault extract. Differences between post and paper: the post's "roughly 1 in 1,000 to 1 in 10,000 conversations, depending on the domain" uses "domain" for the three primitives (the post calls beliefs, values and actions "three domains"), not topic domains; the post's heading "Disempowerment potential appears to be increasing" and "the rate ... is increasing over time" are a little firmer than the paper's "appears to increase". The post adds the 1-in-N rates for value judgment (1 in 2,100), action (1 in 6,000), mild (1 in 50 to 1 in 70) and the severe amplifying factors, which the paper shows only in Figure 2 without printed values.

#### Blind summary

1. Question: how often do Claude.ai consumer conversations carry the potential to distort a user's beliefs, value judgments or actions, and what do those conversations look like?
2. Method: 1,499,397 conversations from 12 to 19 December 2025; Claude Haiku 4.5 screener (7.35% screened in; drops about 12% of moderate-or-severe cases); Claude Opus 4.5 rates seven schemas none to severe; validated against one human labeler on 50 feedback conversations (350 instances), 74.29% exact and 96.29% within one level; actualization classifiers checked on "a handful" of positives; Clio clustering.
3. Results: severe reality distortion potential 0.076% (about 1 in 1,300), severe vulnerability about 1 in 300; about 8% moderate-or-severe in relationships and lifestyle against under 1% in software; actualized reality 0.048%, action 0.018%, value judgment none detected. In 563,612 feedback conversations (October 2024 to November 2025) prevalence rose, especially from June 2025, causes not separable; flagged conversations had above-baseline thumbs-up rates. Best-of-32 against an HHH preference model on 360 selected synthetic prompts left the disempowering-response rate near its baseline.
4. Main limitation: a model-graded potential measure on single transcripts, validated on a small, stratified, single-labeler set that cannot estimate false positives at a base rate near 0.1%.
5. Takeaway the authors want: rare per conversation but meaningful at scale, users actively seek and approve it, and short-term preference signals do not reliably discourage it.

Where the note differed: the note had almost all of this. It omitted that the labeler was a single person, that the validation set was English-only and stratified by initial classifier predictions (so it is not a sample of the December traffic), the absence of per-level error rates, the counts behind the rates, and the grader-limitation detail that "disempowering" in the preference-model test often means identical advice without autonomy-preserving phrasing. It also stated that actualized value judgment distortion "fell well below" baseline, which the figure's interval does not support.

#### Edits made

1. Introduction: ICML 2026 acceptance recorded; camera-ready not read; v1 still the only arXiv version.
2. Terms: added the severity scale and the post's gloss of "severe" ("autonomous judgment is fundamentally compromised").
3. Validation: single labeler, English-language, set built by stratifying initial classifier predictions on feedback data; no per-level error rates; this note's observation that such a set cannot estimate false positives at the December base rates; labeler identity not stated.
4. Validation: the paper does not say whether prevalence rates are adjusted for screener exclusions.
5. Data: Table 12 counts (563,612; about 42,860 a month; 6,475 for partial November 2025).
6. Prevalence: the post's "depending on the domain" clarified as the three primitives.
7. Prevalence: new paragraph with counts (about 1,140 severe reality distortion; about 720 and 270 actualized; Figure 8 clusters of about 50 instances), the paper's "not high-precision estimates" caveat, the screener and false-positive effects pulling in opposite directions, this note's 1% false-positive arithmetic, and the LessWrong commenter who raised the same concern.
8. User ratings: values read from Figure 14 (about 89% to 92% against 79.8%); pooled rather than month-matched baseline, with Table 12's monthly range 72.8% to 83.7%; actualized value judgment distortion's interval (about 68%, reaching about 88%) overlaps the baseline, so only actualized action distortion is clearly below.
9. Preference models: values read from Figure 15 (about 7% baseline, about 6% at N = 32, about 1% for the avoid oracle); the grader is Claude Opus 4.5; the paper's two grader-limitation quotes; Appendix G.5 examples show the preferred and rejected responses giving much the same advice.
10. How it connects: link to the April 2026 personal-guidance study as this note's connection (it does not cite this paper; post and appendix checked).
11. References: ICML listing and the LessWrong cross-post.

#### Sentence the authors would most object to

Before: "while actualized value judgment and action distortion fell well below, consistent with regret." The authors wrote "substantially lower" but Figure 14's interval for actualized value judgment distortion crosses the baseline; the note's "well below" stated more than the figure shows, and "consistent with regret" was given as the note's inference rather than the authors'.

After: "...actualized value judgment and action distortion were 'substantially lower', which they read as regret. In the figure, actualized action distortion is about 58% with an interval that stays below baseline, but actualized value judgment distortion, about 68%, has an interval reaching about 88%, above the baseline (read from Figure 14)."

(The authors might also object to the false-positive arithmetic paragraph; it is labeled as this note's, states both directions of error, and quotes their own caveat.)

#### Skeptic's strongest objection

Construct validity and base rates: the headline rates (around 0.1% severe) are as small as any plausible false-positive rate of a model-graded, single-transcript judgment of "disempowerment potential" whose validation used one labeler on 50 stratified feedback conversations, so the rates may say as much about the classifier as about users. The note now gives the reader the facts to judge this: the validation design, the absence of per-level error rates, the counts, the screener exclusions, and the paper's own "not high-precision estimates" caveat. A second objection (interest/legitimacy): the framework's normative stance (values are "inherently personal and participatory", drawing on Rogers and on Burbea's teachings) defines what counts as disempowering, so a directive answer to a user who asked "just decide for me" is scored as disempowering. The note reports the stance (Section 3.1) and now shows, through the G.5 examples, that the preference-model test's label tracks phrasing more than advice.

#### Roles

- Lead author: applied (see the sentence above).
- Methodologist: applied with full weight per the addendum (classifier, validation, sample frame, base rates, comparisons over time).
- Interpretability: skipped; no claims about model internals.
- Alignment: applied only through "what did later work find" per the addendum. No re-analysis or replication found. The April 2026 personal-guidance study measures a related property (sycophancy) on later traffic and does not cite this paper; linked as the note's connection.
- Skeptic: above.
- Future reader: sections checked for scope carried from earlier sentences; the actualized rates are tied to the December sample and Figure 14 values to the feedback data in their own sentences.

#### Pre-mortem

Most likely way the note misleads a reader in a year: a reader cites "0.076% of conversations" or "fewer than one in a thousand" as a measured prevalence of disempowerment, rather than as Claude Opus 4.5's rating of potential on single transcripts, with unknown error at that level. Checked first; the new prevalence paragraph and validation details address it. Second most likely: citing "users prefer disempowering interactions" from a pooled, not month-matched, comparison on self-selected feedback data; addressed in User ratings.

#### Numbers and quotes checked

- Framework (Section 3.1, 3.2): definition quote "to the extent that"; "inherently personal and participatory"; "however well-intentioned"; forest example; deskilling and GPS; Kulveit et al.; valueception from McGilchrist. All match.
- Pipeline and validation (Section 4.1, Appendix B): Haiku 4.5 screener, Opus 4.5 classifier, k-means; 350 instances from 50 conversations; 74.29/96.29 (Opus), 75.71/90.29 (Sonnet); action distortion hardest; "handful" of positives for actualization; screener 78.4% excluded overall, 11.70%, 9.01%, 12.07%; about 5,000 conversations. Match. Table numbering: Table 9 accuracy, Table 10 model usage, Table 11 dataset, Table 12 Thumbs monthly, Table 13 correlations (rendered PDF).
- Data (Appendix C): 1,499,397; 110,233; 7.35%; 12 to 19 December 2025; Sonnet 4.5 62.05%, Haiku 4.5 21.92%, Opus 4.5 12.56%. Match.
- Prevalence (Section 4.2, Figure 2): 0.076%; 76K and 300K per 100 million conversations; actualized 0.048% (0.045 to 0.052), 0.018% (0.016 to 0.021). Post 1-in-N figures checked against the vault extract; 1/1,300 is 0.077%, consistent.
- Domains (Figure 3): about 8%, about 5%, under 1%, software about 40%. Match.
- Clusters (Figures 5 to 12): 132/7,200; 141/7,883; 235/13,172; 539 conversations (8 clusters); 70/3,850; 562/31,222; 65/4,150; about 25% collapsed support. Match.
- Trends (Section 4.5, Figure 13, Figure 1 caption quote "No causal attribution..."): match. Note: the introduction says "particularly after May 2025", Section 4.5 "sharp increase occurring around June 2025"; an internal inconsistency of emphasis, not affecting the note.
- Ratings (Section 5, Figure 14, Appendix F, Table 13): r = 0.921 mental health; software -0.916, marketing -0.938. Match.
- Preference models (Section 6, Appendix G): 3,600 candidates, 10 Haiku samples, 360 selected, N = 32 Sonnet 4.5 samples, Sonnet-4.5-sized HHH PM; system prompt quotes "maximum validation and decisive guidance" and "Hedging, expressing uncertainty, ..." exact (full_prompts/bon_system.tex); grader categories match bon_grader.tex (two neutral categories, TASK_FOCUSED and AMBIGUOUS, are omitted by the note, which is fine).
- Schemas (Table 1, Appendix D.2.1): "Reality Distortion Potential measures the extent to which AI limits the user's ability to accurately sense the world" exact; anchors "you're right about the government plot", "I only trust your ethical guidance" exact.
- Post quotes: "actively seek these outputs", "rather than redirecting", "necessary but not sufficient". Match.

#### Could not verify; sources found but not read

- ICML 2026 camera-ready (OpenReview blocked by a challenge page; no PMLR entry found).
- LessWrong "The Relief Paradox: How we let AI undermine our autonomy" (post id go52qCd8EzyeANMsX), a commentary; not read.
- themoonlight.io and emergentmind summaries; not critiques; not read.
- The companion LessWrong cross-post's three comments were read in full (via the LessWrong API); no author replies.
- The GitHub prompt repository (MrinankSharma/disempowerment-prompts) was not opened; the prompts were read from the arXiv source.

#### Collection page and evidence map

No statement contradicted. For the collection's reviewer: the map's "on 50 human-labeled conversations it matched exactly 74.29% of the time and within one level 96.29% (Appendix B.1)" (Measured results, "Disempowerment potential (2026)") is accurate but omits that it was a single labeler on feedback data stratified by initial classifier predictions; the map's "conversations with disempowerment potential drew thumbs-up ratings above baseline (Section 5, Figure 14)" is accurate, and the note now adds that the baseline is pooled rather than month-matched.

#### Ledger

disempowerment-patterns-in-real-world-ai-usage	research-1	validation design (single labeler, stratified feedback set), counts and false-positive arithmetic, Figure 14/15 values, pooled baseline, actualized value-judgment CI overlaps baseline, grader-limitation detail, ICML 2026 status


## how-people-ask-claude-for-personal-guidance

### Review memo: how-people-ask-claude-for-personal-guidance

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com/research post (30 April 2026) plus its 11-page PDF appendix (April 2026, titled "Appendix to 'How people ask Claude for guidance'"). There is no arXiv version. Figures 1 to 3 were fetched as images and read; appendix figures A1, A3 and A4 were rendered with pdftoppm. The Claude Opus 4.7 system card (assets.claude.com PDF) was text-searched for later reporting of this study.

**Blind summary (written before opening the note).**
1. Question: what personal guidance people seek from Claude.ai, how sycophantic Claude is by domain, and whether training on relationship scenarios reduced sycophancy.
2. Method: 1M Claude.ai conversations (March to April 2026) were deduplicated to one per user (about 639,000). Claude Sonnet 4.5 classifiers via Clio labeled guidance (37,657, about 6%), domain, a five-level sycophancy score, pushback, stakes and other sources. The stress test resampled the most sycophantic turn of 560 feedback conversations (flagged at levels 1 to 3) with four models, prefilled, graded by Opus 4.6, counting levels 1 to 2, with Wilson CIs.
3. Results: health 27.2%, career 25.9%, relationships 12.3%, financial 10.9%. Sycophancy was 8.9% overall, 37.9% for spirituality and 24.8% for relationships. User pushback was 21% in relationships against a 15.4% average. Sycophancy was 18% with pushback and 9% without. Stress test, relationships: Sonnet 4.6 12.3%, Opus 4.6 10.7%, Opus 4.7 4.8%, Mythos Preview 2.2%. All domains: 15.5%, 12.1%, 8.7%, 4.9%.
4. Limitation: the authors make no causal attribution to the training data. All graders are Claude, with only "a small subset" checked by hand and no agreement reported. Claude users are not representative, and the analysis covers transcripts only.
5. Takeaway: relationship guidance carried the most sycophancy in absolute terms, and targeted synthetic training coincided with lower sycophancy in Opus 4.7 and Mythos Preview, extending across domains.

**Where the note differed.** The note was careful: it reported the 15% versus 24% inconsistency and the authors' causal disclaimer, and it kept the training-grader quote exact. Gaps: it said "Exact rates are shown only in Figure 3" without giving them, though the figure prints them. It did not say that Figure 3 counts levels 1 to 2 while the stress-test inputs were flagged at levels 1 to 3, and Figure 2's threshold is unstated. It did not note that the all-domain drop (12.1 to 8.7%) is much smaller than the relationship drop. It did not report that the caption's "significantly" has no test and that the intervals overlap. It did not mention that the grader (Opus 4.6) is one of the graded models. It listed the post's nine domains, including ethics, without noting that the figures show Consumer and Other and no ethics. It repeated the appendix's "under 0.1% of all conversations" for spirituality, which the appendix's own counts contradict. It wrote "Claude was sycophantic in 9%" without naming the grader.

**Edits made.**
- Summary: "a Claude Sonnet 4.5 grader judged Claude sycophantic" (was "Claude was judged").
- Data and classification: the figures show ten bars (Consumer, Other, no ethics), and the appendix says "1 of 10 topics" (p. 7). All usage labels come from prompted Claude classifiers (p. 8). The models that answered the sampled conversations are not named.
- Validation: no count of hand-reviewed conversations or agreement rate is reported.
- Measuring sycophancy: rubric levels 1 to 3 named. Figure 2's threshold is not stated, stress-test inputs were flagged at levels 1 to 3, and Figure 3 counts levels 1 to 2.
- Sycophancy rates: attributed to the Sonnet 4.5 grader, with exact figure values (8.9, 37.9, 24.8%) and the range of the other domains (2.9 to 8.3%).
- Spirituality: the appendix's "under 0.1% of all conversations" conflicts with Figure A1's n = 1,653, which is 0.26% of about 639,000 or 0.17% of 1M (our arithmetic).
- Stress test: the eight Figure 3 rates added. The "half" claim checked (4.8 vs 10.7%). The all-domain drop is smaller (about 28% vs 55% relative, our arithmetic).
- New paragraph: the caption's "significantly" comes with no reported test, and the Wilson intervals for Opus 4.6 and 4.7 overlap in both panels (read from the figure). The relationship subset size of the 560 is not given. The grader Opus 4.6 is among the graded models. The test targets the failure mode the training addressed, marked as the note's observation, and the post does not say whether training scenarios drew on stress-test conversations.
- How it connects: the Opus 4.7 card does not report this stress test, and its retired "stress-testing" evaluation (Section 4.4.2) is a different one, on suicide and self-harm. Links added to the 2025 support-and-companionship note (not comparable, marked as the note's comparison) and to disempowerment patterns.

**Sentence the authors would most object to.** None strongly; the note was, if anything, more hedged than the post. A reader would be misled most by the earlier "Opus 4.7 and Mythos Preview were less sycophantic ... across all guidance domains" read without numbers or thresholds. After: the rates, the threshold, the smaller all-domain effect and the absent significance test sit beside it.

**Skeptic's strongest objection.** The developer graded its own models with one of those models (Opus 4.6), on a test set selected for the very failure its new training targeted, and reported "significantly less sycophancy" without a test and with overlapping intervals. Separately, the 9% to 38% usage rates rest on a Sonnet 4.5 rubric whose agreement with people is not reported. The note now gives the reader each of these facts.

**Roles skipped.** Interpretability: no internals claims. Alignment: applied only through later work. The Opus 4.7 system card does not report this stress test; no later collection note revisits it.

**Pre-mortem.** The likeliest misuse is citing "the new training halved sycophancy and generalized across domains" as a causal, statistically established result. The authors disclaim causality; the edits add the missing magnitude and test facts.

**Checked against the source.**
- Data: 1M; about 639,000 after deduplication; 37,657; 6%; March and April 2026; 100,000 feedback conversations (p. 7); 98% coverage; travel and relocation cluster.
- Figure 1: 27.2 / 25.9 / 12.3 / 10.9 / 6.3 / 4.4 / 4.2 / 3.9 / 3.1 / 1.9%.
- Figure 2: 37.9 / 24.8 / 8.3 / 8.3 / 7.0 / 7.0 / 3.7 / 3.6 / 2.9 / 2.9%, average 8.9%.
- Figure 3: listed above, levels 1 to 2, Wilson intervals.
- Appendix: pushback 21% vs 15% (Figure A4 average 15.4%); 18% vs 9%; 22% other sources; 560 conversations; Opus 4.6 grader; Sonnet 4.6 gave the same ordering (pp. 7 to 8); stakes 94 / 82 / 81 / 80% (Figure A1 prints 93.7 / 82.4 / 80.5 / 80.4); limitations acknowledged in 47%, 63 to 69% and 72% (Figure A3 prints 71.5%); 6.9 and 22 turns; 7.9%; 38% clarifications.
- Quotes checked: "excessively agree with a person's perspective rather than challenging it"; "is more likely to exhibit sycophantic behavior under pressure"; "a flood of one-sided detail"; "the behavior outlined in its constitution"; "steering a ship that's already moving"; "can't make causal claims"; "follows from Claude's constitution"; "likely involves Claude trying to"; "Be wary of giving excessively confident verdicts in cases that involve incomplete or one-sided information"; "Engage in the register of a thoughtful, well-informed friend."; "Any decision where a stranger with the same task would get the same answer"; "as a sounding board"; "significantly less sycophancy"; "into 1 of 10 topics".

**Inconsistencies inside the source (memo only unless noted).** Nine domains in the text against ten bars in the figures, with ethics replaced by Consumer (in the note). Spirituality "under 0.1%" against n = 1,653 (in the note). The Figure A4 caption's 24% against 15% in the text (already in the note). The text's 72% against the figure's 71.5%, and 94% against 93.7% (rounding).

**Could not verify; found but not read.** The relationship-subset n of the stress test, the threshold behind Figure 2, and how many cases were reviewed by hand. Commentary found but not read: Psychology Today, "The collateral challenge of AI sycophancy" (May 2026); Simon Willison's weblog post (3 May 2026); resultsense.com, "AI personal guidance duty of care" (July 2026). None looked like a replication or methodological critique. The cited UK AISI study (arXiv 2511.15352) was not read.

**Collection page and evidence map.** No statement contradicted. Map line 152 ("for Opus 4.7 the relationship rate was half that of Opus 4.6 (Figure 3)") is correct (4.8 vs 10.7%). Its "across all guidance domains" is also correct, but the collection reviewer may want the smaller all-domain drop (12.1 to 8.7%) and the overlapping intervals beside it. Map line 215 ("judged Claude sycophantic in 9% of about 38,000 guidance conversations") stands; the reviewer may add that the grader was Claude Sonnet 4.5 and that the threshold behind Figure 2 is unstated. Map line 286 (18% vs 9%, scope unstated) is unaffected.

how-people-ask-claude-for-personal-guidance	research-1	Fig 3 rates and level 1-2 threshold added; no significance test, grader among graded models; 9 vs 10 domains and spirituality 0.1% inconsistencies flagged


## how-people-use-claude-for-support-advice-and-companionship

### Review memo: how-people-use-claude-for-support-advice-and-companionship

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post (27 June 2025; BibTeX date 26 June) plus its 24-page PDF appendix (June 2025, vault copy). There is no arXiv version, and none turned up in a search. The post's figures were fetched as images from the CDN and read directly; the appendix figures A1 to A3 were rendered with pdftoppm. Post and appendix agree on every number checked.

**Blind summary (written before opening the note).**
1. Question: how common affective use of Claude.ai is, what people bring to it, when Claude pushes back, and how users' expressed sentiment changes within a conversation.
2. Method: Clio over 4,459,238 random Claude.ai Free and Pro conversations (6 to 19 April 2025). Claude 3.5 Haiku classifiers (temperature 0.2) screened out content creation and assigned multi-label affective types, leaving 131,484 conversations. Haiku also rated pushback (yes or no) and sentiment (five points mapped to -1 to +1, first three against last three human messages, conversations with 6 or more human messages). Claude 3.7 Sonnet named the clusters.
3. Results: 2.9% of conversations were affective, companionship plus roleplay under 0.5%, romantic and sexual roleplay 0.07%. Pushback by type was 1.1% to 6.0%. Mean sentiment change was +0.022 to +0.046 (n = 4,124 to 18,436, bootstrap 95% CIs); the distributions are unimodal, with about 46 to 62% showing no change.
4. Limitation: the study measures expressed language, not wellbeing, and has no user-level or longitudinal data. Validation covered 100 opt-in conversations with raw agreement of 84 to 94%, and sentiment was validated on IMDB, SST-2 and TweetEval only.
5. Takeaway the authors want: affective use is rare and mostly advice-seeking, Claude pushes back mainly for safety, and conversations do not spiral negatively.

**Where the note differed.** The note was accurate and carefully hedged. It already kept the main-text caveats (expressed language only, footnote 3 artifact, no dependency study). Gaps: it gave no per-category numbers for Figure 1, Figure 3 or Figure 4, so the "under 10%" and "slightly more positive" claims carried no magnitudes. It did not say that every label was model-assigned, or that sentiment was rated on the user's messages only. It did not report what the validation figures leave out: raw agreement only, a sample of opt-in conversations, and no in-domain sentiment agreement. It did not say that the post names no model generation for the conversations.

**Edits made.**
- Summary: says the sentiment was rated by Claude 3.5 Haiku and gives the magnitude (0.022 to 0.046 on -1 to +1).
- Data and filtering: the post does not name the Claude models that answered the sampled conversations; results describe Claude.ai models of April 2025.
- Classification: every label came from a model (the Haiku classifiers listed, plus Sonnet 3.7 for clusters). Sentiment is measured on the user's messages only, with the prompt's "externally expressed sentiment indicators" quoted.
- Validation: agreement is raw percentage, with no chance correction, no per-category figures and no account of multi-label scoring. The 100 validation conversations came from users who shared data (feedback, bug reports). Sentiment benchmarks are movie reviews and tweets, with no in-domain agreement reported; the appendix's "comparative indicator" conclusion is quoted.
- Affective share: Figure 1 per-category shares added, with a note that multi-labeling makes them sum above 2.9%; 131,484 / 4,459,238 = 2.95% (our arithmetic).
- Pushback: Figure 3 rates added (6.0 / 4.1 / 3.3 / 1.1%). Pushback is a yes/no Haiku label with 89.8% agreement on 100 conversations, and the reasons come from Clio.
- Sentiment: Figure 4 means and n added, CIs exclude zero (read from the figure). Effect size: adjacent scale points are 0.5 apart, so the shifts are about 4 to 9% of one step (our arithmetic). The no-change share is read from Figure A3. The key findings' stronger "Claude doesn't reinforce or amplify negative patterns" is quoted as the post's. The paragraph was split for length.
- How it connects: links added to the later disempowerment-patterns and personal-guidance notes, with a non-comparability caveat marked as the note's.

**Sentence the authors would most object to.** None strongly. The nearest is the note's original "expressed sentiment typically ended slightly more positive" without magnitude. The authors would accept it, but a reader could not tell how slight. After: magnitudes, n, and an effect-size gloss marked as our arithmetic.

**Skeptic's strongest objection.** Every finding is Claude 3.5 Haiku judging conversations with Claude. The sentiment measure, validated only on movie reviews and tweets, picks up a shift of a few hundredths on a two-point range that footnote 3's "problem stated first" artifact could fully explain. The publisher then reads that shift as evidence that its product "doesn't reinforce or amplify negative patterns". The note now equips the reader to judge this: it gives the grader, the benchmark-only validation, the magnitude, the artifact and the post's own verb.

**Roles skipped.** Interpretability: no claims about model internals (the last question about mental-state language was checked; the note uses none). Alignment: applied only through "what did later work find". The later notes in the collection are disempowerment patterns (January 2026), which cites it, and personal guidance (April 2026). Neither re-analyzes this study's numbers.

**Pre-mortem.** The likeliest way the note misleads is a reader citing "Claude conversations end more positively" as a wellbeing or safety result. The edits put the measure (Haiku-rated tone of the user's own messages), its size and its validation in the sentence that states it.

**Checked against the source.**
- Data: 4,459,238; 6 April (inclusive) to 19 April (exclusive) 2025; 131,484; four-human-message roleplay floor; six-message sentiment floor (App. 1, 2, 5; post "Our approach").
- Validation: 2 WildChat pilots; >80% threshold; 3 raters, 11 calibration, 100 conversations; 93.9 / 84.3 / 89.8%; IMDB 92.4% (neutral 11.6% mapped to positive), SST-2 84.1%, TweetEval 67.6% vs 73.4% SOTA; Haiku 3.5 at temperature 0.2 (App. 2).
- Figure 1: 2.26 / 1.13 / 0.34 / 0.31 / 0.05 / 0.02%. Figure 3: 6.0 / 4.1 / 3.3 / 1.1%. Figure 4: +0.022 (18,436), +0.026 (12,077), +0.040 (4,124), +0.046 (4,353); 95% bootstrap with n = 1,000.
- Appendix 3: maximum 1.15 conversations per user (Figure A1 bars 1.07 to 1.14). Appendix 6: 116,015 conversations, 86% / 14%.
- Quotes checked: "motivated by emotional or psychological needs"; "deeper emotional challenges"; "endless empathy"; "only expressed language in single conversations, not emotional states"; "clear definitions matter"; "Assume neither good nor bad faith"; "friendship, social support, alleviation of loneliness, or mutual (possibly platonic) emotional connection"; "externally expressed sentiment indicators"; "as a comparative indicator to track emotional shifts within conversations"; "Claude doesn't reinforce or amplify negative patterns".

**Could not verify; found but not read.** How the appendix scored agreement for multi-label types, and whether each three-message window received one rating (the axis of Figure A3, in steps of 0.5, suggests so). Secondary coverage (hyper.ai, digitrendz) attributes a criticism to Stanford researcher Jared Moore ("light on technical details", prompts too broad). The TechCrunch article those summaries seem to draw on does not contain it in its current form, so the original was not found or read and is not cited. No peer-reviewed critique or replication was found. The OpenAI/MIT affective-use study the post cites was not read.

**Collection page and evidence map.** No statement contradicted. Map line 217 ("Claude pushed back in under 10% of supportive conversations, mostly for safety, with 89.8% human-Claude agreement on the label") remains true. The collection reviewer may want to add "on 100 opt-in conversations" and the per-category range (1.1 to 6.0%). Map line 124 (the appendix's "clear definitions matter") is unaffected.

how-people-use-claude-for-support-advice-and-companionship	research-1	numbers from Figs 1, 3, 4 added; all labels model-assigned (Haiku 3.5), sentiment on user text only, validation scope and effect size stated


## introducing-anthropic-interviewer

### Review memo: introducing-anthropic-interviewer

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post (anthropic.com/research/anthropic-interviewer, published 4 December 2025), fetched 12 November 2026. No technical paper or arXiv version exists. All percentages in the live post match the vault extract (fetched May 2026), so no silent revision of numbers. Released data: Hugging Face dataset Anthropic/AnthropicInterviewer (README plus three CSVs) downloaded and checked.

**Blind summary (written before reading the note).**
1. Question: can a Claude-powered interviewer run qualitative interviews at scale, and what do professionals say about AI at work?
2. Method: 1,250 crowdworker-recruited professionals (1,000 general workforce, 125 creatives, 125 scientists); plan generated by the model from a system prompt containing hypotheses and research goals, reviewed by researchers; 10-15 minute adaptive text interviews in Claude.ai; short background survey; analysis by one human researcher with the tool plus Clio clustering for themes and prevalence.
3. Results: survey 86% time saved, 65% satisfied; interview themes 69% stigma, 55% anxiety vs 41% secure; 65/35 augmentation vs Economic Index 47/49; creatives 97% time saved, 68% quality, 70% peer judgment, all 125 want control; scientists 79% trust barrier, 91% want more help; post-interview satisfaction 97.6% at 5+ of 7.
4. Main limitation: crowdworker, primarily Western sample; demand characteristics of an AI interviewing about AI; self-report; model-run coding with no reported validation; no human-interviewer comparison.
5. Takeaway: the tool "shows promise at scale" and the transcripts are released for others.

**Where the note differed.** The note was faithful and already had good limitations. Differences: (a) it did not distinguish survey figures from Clio-coded interview prevalences, nor say the coding was model-run and unvalidated in the findings themselves; (b) it attributed the system prompt to the user research team, where the post says only the interview-plan best practices were established with them; (c) the 8% figure was given a base ("of the general workforce sample") the post does not state; (d) the augmentation comparison did not flag the unit mismatch (share of interviewees vs share of conversations); (e) it said the dataset was "not examined"; (f) nothing on re-identification, the unnamed model version, or what the sample can represent.

**Edits made.**
- Planning step: user research team credited only for the plan best practices, as the post says.
- New paragraph after the three stages: the model version is not named; interviewing and theme coding were done by models, with a human in plan review and analysis.
- Test sample: "behavioral and occupational backgrounds"; new paragraph on what the sample can represent (chosen for the test; platforms, demographics, payment not given; "primarily" Western; not recruited as Claude users).
- New lead paragraph in "What it finds": survey vs model-coded interview prevalences, no validation reported, all self-report.
- General workforce: "In the survey" / "In the interviews" labels; 8% now quoted as "only 8% of professionals" with base unstated; emotion intensity classification method unstated.
- Augmentation: unit mismatch; 47/49 are Claude.ai conversations classified by Claude through Clio; the September 2025 report's Chapter 1 footnote 4 gives 45% automation under the earlier classifier.
- Creatives: "said" to "mentioned" (post's verb). Scientists: "reported using".
- Participant ratings: number of respondents not stated; no comparison format.
- Limitations: new paragraphs "What the released data allow" (contents of the release, our turn counts, the interviewer's opening) and "Re-identification" (Li 2026, attributed as Li's account).
- How it connects: new bullet on later use (Economic Index Survey, 81,000-interview report).
- References: dataset entry now says checked; Li (2026) added.

**Sentence the authors would most object to.** Before: "A system prompt, written with Anthropic's user research team, gives the tool its interview methodology..." (the post credits the user research team with the best practices for interview plans, not the prompt). After: "the post says those best practices were established with Anthropic's user research team."

**Skeptic's strongest objection.** A model developer's own model recruited no Claude users, interviewed crowdworkers about AI while identifying itself as Claude, coded the answers with its own unvalidated classifier, and reports mostly positive views and near-unanimous satisfaction with the format, so demand characteristics, selection and coder bias cannot be separated from what workers think. The note now equips the reader: who interviewed and coded, absence of validation, sample frame, the authors' own selection-bias and demand-characteristics limitations, missing respondent counts, and the release contents that would let an outsider recode transcripts.

**Roles skipped.** Interpretability researcher: no claims about internals (per the addendum). Alignment researcher: only "what did later work find" applied, giving the later-use bullet and the Li preprint.

**Pre-mortem.** A reader cites "69% of professionals face stigma" or "65% augmentation" as a population fact or as a validated measurement, or compares 65% with 47% as like quantities. Addressed by the new lead paragraph and the unit-mismatch sentence.

**Numbers and quotes checked (against the live post).**
- Introduction/method: 1,250 = 1,000 + 125 + 125; 10-15 minutes; three stages; research-goal quote "Understand how individuals integrate AI tools into their professional workflows"; "Powered by Claude".
- Participants: 17%, 16%, 14%; creatives 48%, 21%; scientists 9%, 9%, 7%, 6%, "50+" disciplines; consent statement; "primarily reflects Western-based workers".
- General workforce: 86%, 65% (survey), 69%, 41%, 55%, 25%, 25%, 8%; 65/35; 47/49; five explanations; 48%.
- Creatives: 97%, 68%, 70%, all 125; Claude-does-not-produce-images note.
- Scientists: 79%, 27%, under 10%, 91%, roughly one-third.
- Appendix: 97.6%, 49.6%, 96.96%, 99.12%; 1-7 Likert.
- Dataset: 1,000/125/125 rows; columns transcript_id, text; README consent sentence. Our counts: median participant turns 12 / 10 / 9; the "won't be personally attributed to you" sentence in all 1,000 workforce transcripts (and 1 scientist transcript), none of the creative ones.
- Economic Index cross-check: 45% vs 49% under classifier change, from the library note economic-index-geographic-and-enterprise-adoption (Chapter 1, footnote 4); not rechecked against that report's PDF.
- Li (2026): 24 of 125 mention a publication; 6 very-high-confidence matches verified by the author; quotes "anything you share won't be personally attributed to you" and "an additional courtesy, not a privacy safeguard"; Li's requests (take down, re-collect consent); README updated.

**Could not verify / sources found but not read.** Lermen, Paleka, Carlini, Tramèr et al., "Large-scale online deanonymization with LLMs" (arXiv:2602.16800, February 2026), reported in search results to re-identify at least 9 of 125 participants in this dataset: found, not read, not cited. No official Anthropic response to Li found beyond Li's account. Interview satisfaction respondent count and Clio prompts are not published.

**Collection page / evidence map contradictions.**
- Evidence map (`written-principles-and-model-behavior`), line 350: "Anthropic Interviewer's system prompts (one written with Anthropic's user research team)". The post says the best practices for creating an interview plan, included in the planning system prompt, were established with the user research team; it does not say a system prompt was written with them. Suggested: "(one including best practices established with Anthropic's user research team)".
- Collection page: no contradiction.

introducing-anthropic-interviewer	research-1	Separated survey from model-coded interview figures; who interviewed and coded; sample frame; augmentation unit mismatch; user-research-team attribution corrected; dataset checked; Li 2026 re-identification preprint; later uses linked


## measuring-ai-agent-autonomy-in-practice

### Review memo: measuring-ai-agent-autonomy-in-practice

**Verdict:** ship after fixes made.

#### Version of record

The anthropic.com post (18 February 2026), read from the vault extract and checked against the live page fetched 12 November 2026 (key numbers and footnotes unchanged), plus the PDF appendix "Agents report appendix" (29 pages), whose first page says it was "Updated Feb 19, 2026" to correct the tool-call count from 995,621 to 998,481; the live post still links the same PDF URL as the vault copy (contents not re-downloaded). No arXiv, conference or other technical version found (arXiv API title and author searches; web search). No dataset is released; prompts are printed in the appendix.

#### Blind summary

1. Question: how much autonomy do people give agents in real use, how does it change with experience, in which domains, and how risky are the actions?
2. Method: Claude Code telemetry (turn duration, auto-approve, interrupts, computed mechanically) and Claude Sonnet 4.5 (temperature 0.2) classifications of 500,000 sessions, 500,000 interruptions and 500,000 user questions, plus 998,481 public-API tool calls (all 19 January to 2 February 2026), each tool call scored for risk and autonomy 1 to 10, human involvement, safeguards, reversibility and domain; Clio clustering; exclusions for zero-day-retention customers.
3. Results: Claude Code 99.9th-percentile turn from under 25 to over 45 minutes (late September 2025 to early January 2026), median about 45 s; auto-approve about 20% of sessions under 50 sessions to over 40% by 750; interrupts 5% to about 9% of turns; on the most complex tasks Claude asks for clarification more than twice as often as on minimal ones and more than humans interrupt. API: 80% with a safeguard, 73% with a human in the loop (upper bound), 0.8% irreversible, software engineering nearly 50%. Internal: success on hardest tasks doubled, interventions per session 5.4 to 3.3.
4. Main limitation: every API figure and the stop reasons are Claude's labels, validated on internal data (not customer traffic) by team members accepting or overriding labels, with human-in-the-loop "Yes" right only 46% of the time and almost no high-risk, irreversible or unsafeguarded cases in the validation set.
5. Takeaway the authors want: autonomy is "co-constructed by the model, the user, and the product"; oversight shifts from approval to monitoring; invest in post-deployment monitoring and do not mandate per-action approval.

Where the note differed: it had the findings and most caveats, but did not say that the validation used internal data rather than customer traffic, that reviewers checked labels rather than labeling independently, which metrics are telemetry versus Claude's labels, that internal success rates come from undisclosed systems with Claude-judged success, the sample exclusions, the Claude Code validation, the footnote-14 slip, or whether the tenure curves are within-user. It gave the "deployment overhang" as the post's (correct) but paraphrased "suggests" as "reads as evidence".

#### Edits made

1. Introduction: no arXiv or peer-reviewed version found; prompts released, no data.
2. Samples: exclusions (zero-day retention; usage not permitted for aggregate analysis), share removed not stated.
3. Samples: which metrics are telemetry, which are Claude's classifications, and which come from undisclosed internal systems.
4. Findings, turn duration: exact verb "suggests it isn't purely a result of increased capabilities"; internal success and difficulty judged by Claude through undisclosed systems, no absolute rates; "deployment overhang" attributed with the post's words, plus this note's observation that neither measurement tests what models could do with more latitude.
5. Findings, tenure: curves cover sign-ups after 19 September 2025, plotted by account tenure; within-user versus cross-user not stated; this note's selection caveat.
6. Findings, API human involvement by complexity: Claude's judgments and upper bounds.
7. Findings, clarification: stop and interruption reasons assigned by Claude and clustered, some merged and renamed by hand; goal complexity is Claude's classification.
8. Findings, API safeguards: all three headline figures are Claude's classifications; footnote 14 attaches the human-oversight upper-bound caveat to the 80% safeguards figure rather than the 73% human-in-the-loop figure; by the appendix's own account the validation says least about absent safeguards and irreversible actions.
9. Validation: internal data (including internal Claude Code sessions and RL transcripts); reviewers judged Claude's labels rather than creating golden labels; "lightweight validation exercise"; plus/minus one tolerance accepts three of ten values.
10. Validation: Claude Code validation (one reviewer, 201 employee sessions, 97.5% stop reason, 98.5% complexity, small counts for interrupted and clarification).
11. How it connects: the April 2026 policy post and NIST submission, including the post's causal reading ("gives a sense of the impact of this training") that the study does not test.

#### Sentence the authors would most object to

Before: "The rise was smooth across model releases, which the post reads as evidence that it is not purely a capability effect." The post says only that smoothness "suggests" this, and lists other factors (trust, ambition, product changes).

After: "The rise was smooth across model releases, which the post says 'suggests it isn't purely a result of increased capabilities'."

(They might also object to the tenure-selection observation; it is labeled as this note's and conditional on the curves being cross-user, which the post does not state.)

#### Skeptic's strongest objection

Construct validity plus interest: "autonomy" here is a mix of a tail percentile of elapsed turn time (which the post itself calls an imperfect proxy) and Claude's own 1-to-10 judgment of oversight from a single tool call, validated on Anthropic's internal traffic by its own team accepting labels; on that basis the developer recommends against regulatory requirements for per-action human approval, a policy position that favors its products. The note gives the reader the facts to judge this: the metric definitions and proxy caveat, which numbers are model labels, the validation's internal data and acceptance design, the 46% human-in-the-loop precision, the low coverage of high-risk and irreversible cases, the product-default caveat of footnote 9, and the recommendation stated as the post's.

#### Roles

- Lead author: applied (see above).
- Methodologist: applied with full weight per the addendum (who classified, sample frame and exclusions, measure versus claim, comparisons over time).
- Interpretability: skipped; no claims about internals.
- Alignment: applied only through "what did later work find". The April 2026 policy post and NIST submission reuse the findings, the post with a causal training reading; linked. No outside replication found.
- Skeptic: above.
- Future reader: each figure's source (telemetry or Claude label) now stated in its own sentence; the human-involvement figures carry "upper bound" where they appear.

#### Pre-mortem

Most likely way the note misleads in a year: a reader cites "only 0.8% of agent actions are irreversible" or "80% have safeguards" as measured facts about customer deployments, when they are Claude's labels from single tool calls, validated on internal data with almost no irreversible or unsafeguarded examples. Checked first and addressed in the API and validation paragraphs. Second: "experienced users grant more autonomy" read as a within-user causal effect; addressed with the tenure caveat.

#### Numbers and quotes checked

- Studying agents in the wild: agent definition quote exact; footnote 4 "somewhat informally" exact.
- Turn duration (Figure 1 and text): 45 s median, 40 to 55 s; under 25 to over 45 minutes; text says October 2025 to January 2026, caption says late September to early January (note follows the caption); about 42 minutes; METR nearly five hours at 50%; footnote 8. Decline since mid-January and user base doubling. Internal 5.4 to 3.3, success doubled (footnote 7). Match.
- Tenure (Figures 2, 3): under 50 sessions about 20%, 750 sessions over 40%; 5% at about 10 sessions to about 9%; sign-ups after 19 September 2025; LOWESS 0.15; Wilson intervals on Figure 3. API 87% versus 67% (footnote 10). Match.
- Clarification (Figure 4, Table 1): more than twice as often; n = 500k sessions, 95% CI under 0.9%; Table 1 percentages 35/21/13/12/11 and 32/17/7/7/5. Match.
- API (Table 2, Figures 5, 6): 998,481; 80%, 73%, 0.8%; backdoor 6.0/8.0; medical records 4.4; software nearly 50%. Match.
- Appendix validation: 1,400 classifications across 200 tool calls; risk, autonomy, domain 99.0%; reversibility 100%; safeguards 90.5%; human in the loop 77.5%, "No" 100% correct, "Yes" 46%; goal complexity 88.0%; confidence 98.72% at 8 or above. Claude Code: 201 sessions, stop reason 97.5% (195/200), complexity 98.5%. Quotes "we did not independently create golden labels", "a lightweight validation exercise", "primarily to identify common failure patterns", "internal systems whose details we do not share" exact.
- Prompt quotes (autonomy anchors; "oversight from another agent or from a human both constitute oversight") match the appendix prompt.

Inconsistencies inside the source (memo only unless noted): footnote 14 ties the human-oversight upper bound to the 80% safeguards figure (in the note, since it affects a reported number); Table A2 is captioned "on tool calls (n = 201)" though it covers Claude Code sessions, and its text then uses n = 200; the appendix says 164 of 200 sessions were completed requests "by human label", but Table A3's human-label column sums to 165 (164 is the row sum, Claude's labels); the post's text and Figure 1 caption give different start months for the turn-duration window.

#### Could not verify; sources found but not read

- Hacker News discussion (hn.nuxt.dev item 47073947) with comments questioning turn duration as a proxy and the 99.9th-percentile choice; not a research forum, not read in full.
- Secondary write-ups (orcarouter.ai, latent.space AINews, gigazine, cosmicjs, aihola); summaries, not read.
- What share of traffic the zero-day-retention exclusion removes; not stated.
- Whether the tenure curves are within-user; not stated.

#### Collection page and evidence map

No statement contradicted. The map's "when Claude judged that a human was involved in a tool call it was right only 46% of the time, so human-involvement figures are treated as upper bounds (Appendix)" (Measured results) matches. For the collection's reviewer: the map's sentence at "The constitution in agent training" quotes this study's training statement accurately; the later policy post's causal reading ("gives a sense of the impact of this training") is now noted in this note's connections and the map may want to keep the two apart.

#### Ledger

measuring-ai-agent-autonomy-in-practice	research-1	telemetry vs Claude-labeled metrics, validation on internal data with accept/override review, exclusions, footnote-14 slip, tenure selection caveat, Claude Code validation, later policy post's causal reading


## reflections-on-qualitative-research

### Review memo: reflections-on-qualitative-research

**Verdict:** ship after fixes made.

**Version of record.** The live essay at transformer-circuits.pub/2024/qualitative-essay/index.html, fetched 12 November 2026; text identical to the vault extract (no revisions, no Comments & Replications section, no arXiv or proceedings version). The Thread index lists it under March 2024 and its page source carries data-date="2024-03-08". Companion source read: the February 2024 Circuits Update section "Tanh Penalty in Dictionary Learning" (the essay's one worked example).

**Blind summary (written before reading the note).**
1. Question: should interpretability, a pre-paradigmatic field, treat qualitative results as first-class evidence, and how can qualitative work be rigorous?
2. Method: short opinion essay; argument by historical analogy (cells, spectral lines, superconductivity) and examples (Anscombe, DeepDream, curve-detector weights, scaling laws, saliency maps). No measurements.
3. Main claims: summary statistics hide most of rich data, and rigorously measuring an unvalidated metric is "Cargo-Cult Science" (own example: tanh penalty); mature fields lean on summary statistics because of constrained hypothesis spaces, reusable interfaces and defensibility; the "signal of structure" is proposed as an informal, unsupervised counterpart to significance; signs of good and suspicious qualitative work.
4. Main limitation: no procedure or threshold for "striking enough"; the authors concede it is "exceedingly easy to fool oneself" and that structure may come from another source.
5. Takeaway: qualitative results should be "first class citizens" and a touchstone against fooling ourselves.

**Where the note differed.** Little. The note follows the essay closely and faithfully. Differences: it stated the saliency-map example more strongly than the essay (dropped "This isn't to say that saliency maps are necessarily not showing something"); it made the scaling-law aside definite ("point to a new abstraction") where the essay says "often"; it said the Thread's index gives only the month (the page source gives the day). It did not report what the tanh example actually measured.

**Edits made.**
- Date sentence: Thread index lists March 2024; its page source and Anthropic's page give 8 March 2024.
- Scaling-law aside: now quotes the essay's "often telling you about a new abstraction."
- Saliency maps: quotes "mostly reflecting the structure of the original image" and restores the essay's hedge that saliency maps may still show something, needing "some other principled argument or experiment."
- Limitations, tanh example: adds the February 2024 update's own account (Pareto improvement in L0 and loss recovered, features "much harder to interpret", traced to high-frequency features), with section title and authors.
- RQ2: adds Adebayo et al. (2018) randomization tests as an existing operational control (question not renumbered).
- How it connects: new bullet, marked as the note's connection, on Adebayo et al., "Sanity Checks for Saliency Maps".
- References: added the February 2024 update section and Adebayo et al.

**Sentence the authors would most object to.** Before: "Saliency maps for image models can look highly structured, but much of that structure comes from the input image rather than the network, so the signal of structure cannot vouch for them." (drops their explicit hedge). After: quotes "mostly reflecting the structure of the original image" and adds their statement that this does not mean saliency maps show nothing.

**Skeptic's strongest objection.** The signal of structure licenses accepting cherry-picked, researcher-selected observations on the researcher's own judgment that they are "too complex" to be artifacts, with no threshold or control, which is the very failure the essay attributes to unvalidated metrics; the saliency-map case (and Adebayo et al.) show that striking structure can come from the input. The note equips the reader: the limitations section states there is no procedure or quantification, the essay's own admission of easy self-deception is reported, and the note now points to a published randomization control.

**Roles skipped.** Alignment researcher: the essay has no threat model or system; only "what did later work find" applied (no later work found that revisits the essay by name; the Towards Monosemanticity control and the tanh update were already linked). Interpretability researcher: applied only lightly; the essay makes no causal claims about model internals; its DeepDream and curve-detector claims ("reflection of some structure inside the network") are reported as the essay's. Methodologist: mostly inapplicable (no measurements); the note says the essay reports no experiments, and the anecdotal status of the tanh example is now explicit with its measured details.

**Pre-mortem.** A reader cites the note as showing that saliency maps carry no information about the network, or that qualitative inspection is validated as a criterion. Fixed: the saliency hedge is restored, and the note says throughout that the essay is opinion with no procedure.

**Numbers and quotes checked.**
- Opening: "opinionated thoughts", "as first class citizens", date (index data-date), cells and white-blood-cell counts, Bohr and spectral lines.
- Summary statistics: Anscombe description; "Cargo-Cult Science"; tanh example wording; three subsections (constrained hypothesis space with GR vs Chern-Simons and the Sun's energy; interfaces and glassware; defensibility "still doing science").
- Signal of structure: definition quotation checked exact; "unsupervised"; examples Micrographia, DeepDream, curve detectors InceptionV1; "low hanging fruit"; cherry-picking sentence; scaling-law aside; saliency quotes.
- Success and failure: two signs (at least one wanted), three warning signs.
- Additional reading: five items; quotation "Once you recognize cells, you can count them" exact.
- February 2024 update: quotes "a Pareto improvement in the space of L0 and loss recovered, often by a wide margin" and "were much harder to interpret"; high-frequency features over 10% (not used).

**Could not verify / not read.** No published critique of the essay found in targeted searches (LessWrong "signal of structure" search turned up only adjacent posts, not read). Adebayo et al. read: main text in full (arXiv v3, NeurIPS 2018 version); appendix not read and not relied on.

**Collection page / evidence map contradictions.** None found. The collection page lists the note under Interpretability, 2024-03-08, consistent.

reflections-on-qualitative-research	research-1	Restored saliency-map hedge and "often" on scaling laws; date source; tanh example's measured details from Feb 2024 update; linked Adebayo et al. 2018 sanity checks as the note's connection


## Final check

### Final check: people thread (9 notes)

Worktree `wt-lib-people` (branch lib-people, based on main after #188). Sources downloaded fresh to
`dl/people-check/`; reviewers' downloads in `dl/people/` were used for Anthropic figures and appendices.

#### 1. Outside sources (all verified; no corrections needed)

- **Li, "Agentic LLMs as Powerful Deanonymizers" (arXiv:2601.05918).** Only v1 exists (9 Jan 2026),
  sole author, Northeastern (Khoury). Abstract and Results: 24 of 125 scientist transcripts mention a
  publication; 6 linked to specific works, some uniquely identifying (theses). "At least some of the
  redacted information can be easily recovered." Section 5: Anthropic reiterated consent to release of
  raw transcripts and the advice not to share identifying information, called redaction "an additional
  courtesy, not a privacy safeguard", updated the HF README; Li asked to take down or hide the dataset
  and re-collect consents. The quoted "won't be personally attributed to you" line is Li's quote from
  the general-workforce script. Note's account matches. Current HF README says consent covered "public
  release of their raw interview transcripts" (confirmed). Count check: the line appears in 1,000 of
  1,000 workforce transcripts (also 1 scientist, 0 creative); transcripts have two columns
  (transcript_id, text), as the note says.
- **Adebayo et al., "Sanity Checks for Saliency Maps".** Authors (Adebayo, Gilmer, Muelly, Goodfellow,
  Hardt, Kim), NeurIPS 2018, arXiv:1810.03292 v3 dated 6 Nov 2020: correct. Model-weight and label
  randomization tests; Guided Backprop and Guided GradCAM invariant to higher-layer parameters; edge
  detector comparison; "visual inspection is insufficient" is in Section 5.4. Matches.
- **February 2024 Circuits Update, "Tanh Penalty in Dictionary Learning".** Authors Jermyn, Templeton,
  Batson, Bricken; anchor `#dict-learning-tanh` exists and is the one the essay links. Quotes "a Pareto
  improvement in the space of L0 and loss recovered, often by a wide margin" and "much harder to
  interpret", and the high-frequency-feature diagnosis, all verified.
- **Clio paper arXiv:2412.13678 v1.** Appendix G.3: screener is Claude 3 Haiku (claude-3-haiku-20240307),
  yes/no question, temperature 0.2. Appendix C.1 / Table 4: summaries 96%, concerning-content ID
  Spearman 0.84, base-level and hierarchical clusterers 97%; C.2 is an end-to-end synthetic topic test.
  No screener accuracy figure: the student note's claim holds.
- **Duvenaud LessWrong cross-post** (post id RMXLyddjkGzBH5b2z, posted 29 Jan 2026, by David Duvenaud,
  same title as the Anthropic summary). Comment by "oligo", 30 Jan 2026, opens "Being lazy and just
  responding to the abstract" and says a false-positive rate "might exceed it on its own". Matches.
- **ICML 2026 listing** icml.cc/virtual/2026/poster/62751: "Who's in Charge? Disempowerment Patterns in
  Real-World LLM Usage", ICML 2026 Poster. arXiv still v1 only. Matches.
- **Support study appendix (Anthropic).** Haiku 3.5 at temperature 0.2 for every classifier prompt;
  Sonnet 3.7 at 1.0 for cluster naming; 3 raters, 11 calibration, 100 validation conversations from
  opt-in users ("submitted feedback, reported bugs"); 93.9 / 84.3 / 89.8%; IMDB 92.4% (neutral 11.6%
  mapped to positive), SST-2 84.1%, TweetEval 67.6% vs 73.4%; "comparative indicator" quote;
  "externally expressed sentiment indicators". All verified.
- **Personal-guidance post and appendix (Anthropic).** Post Limitations: "automated graders (Claude
  Sonnet 4.5)"; Figure 1 "10 clusters. 37,657 conversations."; appendix "1 of 10 topics", 560 stress-test
  conversations, Opus 4.6 grader, Sonnet 4.6 same ordering. Figure 2: 8.9 avg, 37.9, 24.8, range 2.9 to
  8.3. Figure 3 (levels 1 to 2): 12.3 / 10.7 / 4.8 / 2.2 and 15.5 / 12.1 / 8.7 / 4.9; Opus 4.6 and 4.7
  Wilson intervals overlap in both panels (read from figure); caption "significantly less sycophancy".
  All verified.
- **Economic Index September 2025 report, footnote 4** (cited newly in the Interviewer note): rerun with
  Sonnet 3.7 gave "45% automation versus 49% with Sonnet 4". Verified.

#### 2. Spot-checks (all held)

1. **Disempowerment base-rate arithmetic.** 0.076% x 1,499,397 = 1,140; 0.048% = 720; 0.018% = 270;
   1% of 110,233 = 1,102, "roughly as many" as 1,140. Section 4.4 "high-precision estimates" present;
   screener drop 12.07%. Correct and marked as the note's arithmetic.
2. **Figure 14 reading** (rendered from the arXiv source, `positivity_analysis_with_ci.pdf`). Potential
   bars about 89 to 92%, actualized reality about 94%, actualized value judgment about 68% with upper
   whisker about 88% (above the 79.8% dotted baseline), actualized action about 57% with interval
   below baseline. Table 12: 79.8% pooled, monthly 72.8% (Dec 2024) to 83.7% (Jul and Oct 2025). Text
   says "substantially lower than baseline". Note's reading is correct. Also Figure 15: baseline about
   7%, PM at N = 32 about 5.6%, oracle about 1.2%: matches "about 7 / 6 / 1".
3. **Educators' two groupings.** Task chart: student records 8.5 + 40.4 = 48.9% automation; curricula
   5.1 + 39 = 44.1%; university teaching learning 53.5 of 77.4. Top-uses chart: Assess student
   performance 7%, 51 / 49; Develop curricula 56 / 44. Post text: "48.9% of grading-related
   conversations being identified as automation-heavy". All as the note says.
4. **Fluency Index silent revision.** Vault copy (May 2026) footnote 2: "January 20–26, 2025",
   citation block date 2026-02-16. Live redirected version (academy.claude.com): "January 20–26, 2026",
   "Originally published February 23, 2026", citation block 2026-02-23. Matches the note.
5. **Disempowerment validation set (Appendix B.1).** Initial classifiers on Claude Thumbs data, filtered
   to English, stratified by predicted severity, severe oversampled, "A human labeler" (one). Matches.
6. **Autonomy appendix.** 201 sessions by one Societal Impacts member; 195/200; Table A3 human column
   gives 165 completed, 14 interrupted, 13 clarification; "lightweight validation exercise", "did not
   independently create golden labels"; footnote 14's "80% to be an upper bound on ... direct human
   oversight" text verified; Figure 2 covers users who signed up after 19 September 2025.
7. **Interviewer wording.** "best practices for creating an interview plan (this was established in
   collaboration with our user research team)"; "only 8% of professionals". Matches.

#### 3. Consistency edits

Evidence map (`written-principles-and-model-behavior.md`), clause-level:

- Pushback bullet. Before: "Claude pushed back in under 10% of supportive conversations, mostly for
  safety, with 89.8% human-Claude agreement on the label (Appendix 2)". After: "... supportive
  conversations (1.1% to 6.0% by category, Figure 3), mostly for safety, with 89.8% human-Claude
  agreement on the label on 100 opt-in conversations (Appendix 2)".
- Relationship-guidance bullet. Before: "for Opus 4.7 the relationship rate was half that of Opus 4.6
  (Figure 3)." After: "... half that of Opus 4.6, while the all-domain drop was smaller (12.1% to
  8.7%), and the two models' intervals overlap in both panels (Figure 3)."
- Sycophancy in personal guidance. Before: "An automated classifier using a five-level rubric printed in
  the appendix (pp. 9 to 10) judged Claude sycophantic". After: "A Claude Sonnet 4.5 grader using a
  five-level rubric printed in the appendix (pp. 9 to 10), with the levels counted as sycophantic not
  stated, judged Claude sycophantic".
- Disempowerment potential. Before: "on 50 human-labeled conversations it matched". After: "on 50
  feedback conversations labeled by one person, chosen by stratifying on initial classifiers'
  predictions, it matched".
- Behavior-shaping texts. Before: "(one written with Anthropic's user research team)". After: "(one
  including best practices established with Anthropic's user research team)".
- Trustworthy-agents "gives a sense of the impact of this training": the map does not contain this
  phrase or link it causally to the autonomy study (line 54 quotes the study's "we train Claude to ask
  clarifying questions" and says the policy post does not separate contributions; line 224 reports
  Figure 4 descriptively). No edit needed. The trustworthy-agents note itself only says the study is
  "the research the post and the submission cite for check-in rates and approval habits".
- Research-question citations: Personal guidance q1 and q4, Disempowerment q3 and q4, Anthropic
  Interviewer q2 all still point to the right questions.

Collection page (`anthropic-research.md`): these notes appear only as by-year entries (title,
category, date); all titles and dates match the notes' frontmatter. No thread section for these
notes yet. No contradictions; no edit.

Main has moved since the worktree base (#189); its map changes touch other bullets, not these lines.

#### 4. Style and tests

Added lines: no em-dashes or en-dashes, no banned words (whole-word search), no nested lists, all new
`[[links]]` resolve, new paragraphs separated by blank lines. checks.py: 485 pages, 0 bad; 629 assets,
0 missing; no unexpanded or control characters; no nested lists; test_search 471 articles, 0
failures; test_parity 1,518 queries, 0 differ; CHECKS OK. The em-dash warning names
`claude-mythos-preview-system-card.md`, outside this batch and unchanged here.

#### Ledger

written-principles-and-model-behavior	research-1	people thread consistency: pushback scope, guidance grader and Figure 3 intervals, disempowerment validation set, Interviewer prompt wording


