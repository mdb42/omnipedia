# Review memos: economics, workplace, usage and agents in the world

Reviews of the new notes added to the Anthropic Research collection in economics, workplace, usage and agents in the world, made on 2026-11-13 with `docs/anthropic-library-review.md`. Writers drafted each note from the version of record; each reviewer then read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## anthropic-economic-index-report-cadences

### Review memo: anthropic-economic-index-report-cadences (new8, W1 reviewer)

**Verdict:** ship after fixes made.

**Version of record.** Web page (fetched 13 Nov 2026, md5 0eae461c...), 33-pp PDF (created 26 Jun 2026 10:34 CDT, md5 66345f86...) and 15-pp appendix PDF (26 Jun 2026, md5 a30540f3...), all in `dl/new8-review/anthropic-economic-index-report-cadences/`. Web and PDF agree on every number except one: the opening of Chapter 1 says sleep advice peaks "around 3 a.m." in the PDF and "around 5 a.m." on the web (both introductions say 5 a.m.; Figure 1.2's tallest sleep bar is at 5 a.m.). PDF footnotes are numbered per chapter (web numbers them 1-27 globally); the note's per-chapter footnote numbers checked against the PDF order. Data: HF EconomicIndex `release_2026_06_26` Claude.ai CSV (writer's download) and `release_2026_03_24` Claude.ai raw CSV (my own download). Date confirmed 2026-06-26 (page, PDF, citation block); matches vault folder. Source length about 7,700 words plus a 1,800-word appendix; note cut from 3,342 to about 3,230 words.

**Blind summary.** (1) How Claude use varies by time, what it produces and how much is delegated, and what users expect, now that use is agentic. (2) Continuous hourly sampling of chat/Cowork, Claude Code and 1P API (April to June 2026); new Claude classifiers (artifact with 32 labels, two-step O*NET, autonomy, reading level); Economic Index Survey linked to up to 20 sessions per respondent, about 9,700 respondents. (3) Personal share about 35% weekdays, just under 50% weekends; US tax clusters "eight times" on 14 April; 93% of conversations yield an artifact; tokens rise with mapped wage (44% explained by output mix); autonomy 0.37 higher in Claude Code, two thirds within output type; survey: close to 6 in 10 expect a higher band next year, 10% see own job loss as likely, optimism rises with automation share. (4) Classifiers unvalidated in the report; survey not representative, no response rate; all associations cross-sectional. (5) Take-away: usage mirrors the rhythms of work and life, and heavier delegators are more optimistic. The note matched this summary; it had more detail than I would have kept.

**Edits made.**
- Tax day: added that Figure 1.4 (relative to own May average, no printed values) peaks at about 6.8 on 14 April and 6.6 on 15 April (my pixel reading: y=0 at 935 px, y=8 at 260 px; 14 April point at about 360 px), below the text's "eight times". The writer had flagged this and left it out.
- Sleep advice: added the PDF's "around 3 a.m." beside the web's "5 a.m.".
- Comparisons with earlier reports: corrected automation share. The writer's "44% to 49%" compared directive + feedback-loop including "none" in the February denominator (32.64 + 11.52 = 44.2%) with the June release's `collaboration_bucket_automation_pct`, which excludes "none" (April: 31.72 + 16.00 = 47.72 of 97.42 = 48.98%). Consistent figures: about 46% to 49% excluding "none", 44% to 48% including it. Autonomy 3.41 to 2.72/2.74 and human-only time 3.06 to 4.59/4.73 h confirmed.
- Job loss: added the report's caveat that because respondents skew to stable knowledge workers 10% "may still indicate elevated perceived risk"; disambiguated "Of those" (38% is of those rating job loss likely).
- WildChat example: the draft said the appendix "calls" the Rust-library case a misclassification; the appendix says it "might have been better assigned". Quoted that.
- Canada link marked as the note's own connection (the report does not cite the brief).
- Cuts (proportion): pipeline paragraph, O*NET bullet, use-case paragraph, Claude Code weekend clusters, blog-post example, reading-level detail, prompt section, limitation wording.

**Sentence the authors would most object to.** Before: "the automation share rises from 44% to 49%" (presented as a shift, with a mismatched denominator). After: the corrected figures, labeled as the note's arithmetic, inside a paragraph saying such differences cannot be read as changes in use.

**Skeptic's strongest objection.** Every measure, from artifacts to the automation share that drives the survey findings, is an unvalidated Claude classification by the product's developer, and the survey sample (Claude users with five or more sessions, no response rate) is selected on enthusiasm; the note gives the reader both facts (pipeline section, Sample, Limitations).

**Roles skipped.** Interpretability: no claims about model internals (the "order preferences" shuffle is the only model-behavior statement, reported as the authors' reason).

**Pre-mortem.** A reader cites the Cadences figures beside the March 2026 report as a trend (autonomy falling, automation rising). The "Comparisons" section now gives consistent arithmetic and says the pipelines differ.

**Checked against the source.** Pipeline: hourly sampling, surfaces, O*NET 30.2, shuffling, 32 artifact labels (counted in appendix prompt), WildChat examples. Ch. 1: 35%/just under 50% and Apr 27 to May 25 window (Fig 1.1); 7 a.m., 10-11 a.m., 2.3x at 6 p.m. (Fig 1.2 bars agree); quartiles -4/-11/+8/+8 (Fig 1.3 labels); tax text and figure. Ch. 2: 10 Apr to 10 Jun (fn 1); 93/17/15/11; 1P API 16 vs 7, 21, 14 (App. A.1); 80/81/82, 44/49, 42/44, 20/21/25/22 (Fig 2.2 text); $80/$37, 2.5x, $68/$24, 1/20, >3x, 1/5, 44%; Table 2.4 2.07/1.53/1.34/2.05/34 vs 31 (rendered table); 26 of 31, 0.53, 0.37, two thirds, 54%/10%, 0.26, 3.09/2.74, about 70%, r = 0.68; 0.87, +2.6/+1.9/+1.7, -0.1/+0.0/+0.3. Ch. 3: about 9,700, up to 20 sessions, at least 5; 30%/4%, 23%/7%/4%; 12% women; 6 in 10, over a third; about 10 points by GDP and experience (Fig 3.4 read: reported about 43 to 32 across GDP, 44 to 34 across experience; anticipated about 59 to 46 and 58 to 49, so the note's reading that "essentially uncorrelated" concerns the increment holds); 13.4% (fn 10), 38% upper bound (fn 11); Fig 3.6 printed means 56/42/52/59/70/36 and coefficients 2.9 to 4.7 per 22-point SD (read); 86/82/69/27/68/57; 0.24 SD/6.3 pp, 0.33 SD/7.3 pp, fn 14. All quotations checked against PDF and web text.

**Writer's suspected discrepancies.** (1) Sleep 3 vs 5 a.m.: confirmed, now in note. (2) Tax 8x vs about 6.8 in figure: confirmed by pixel measurement, now in note with both readings. (3) Fig 3.4 vs "essentially uncorrelated": the note's reading is supported; kept as the note's reading. (4) "Guidance" label vs `advice_or_recommendation` 10.1%/10.7% in the monthly release: plausible label renaming and window difference; not a discrepancy, not in note.

**Could not verify / not read.** Classifier model is not named anywhere. The "rising tide" paper (arXiv 2604.01363) not read; the note does not characterize it. No outside critique found in a brief search.

**Evidence-map items, verified.**
- Writer: "None on trained or written principles changing assistant behavior. Marginal: the appendix prints classifier prompts and says options are shuffled because Claude 'may have order preferences'; wording not varied under control." Verdict: confirmed (appendix Ch. 1, "Since Claude may have order preferences over the categories presented to it, we shuffle the options in the prefix"). Wording not varied under control.

**Dates.** 2026-06-26 everywhere; matches vault folder.

**Collection page / evidence map.** No statement contradicted by these edits.

**Contradictions (outside this batch).** None found that this report revises; `clio-privacy-preserving-insights` does not mention that Clio has been renamed Anthropic Insights (see the enabling-independent-research memo).

anthropic-economic-index-report-cadences	research-1	new note reviewed: tax-day figure reading added, PDF/web sleep-hour difference, automation-share comparison corrected to a common denominator, job-loss caveat, trimmed


## can-we-predict-the-jobs-robots-will-do

### Review memo: can-we-predict-the-jobs-robots-will-do (W3 reviewer)

**Verdict:** ship after fixes made (minor).

**Version of record.** Web page and 44-page PDF *What work can robots do?* (Legate-Yang, Massenkoff, 30 Sep 2026), 56-page appendix, Hugging Face `Anthropic/EconomicIndex` folder `robot_exposure` (commits 430f214 and 4e5f69f, 30 Sep 2026; README re-fetched). PDFs re-downloaded: same hashes as the writer's. Date confirmed (page, appendix title page, first Wayback capture 30 Sep 16:16 UTC). Source ~12,000 words main + ~18,000 appendix; note ~3,200.

**Blind summary.** (1) Which tasks can today's robots do, and does a capability-based exposure measure predict labor outcomes? (2) Claude Opus 5 with web search classifies O*NET 29.3 tasks as physical (7,594), rates each E0-E3 by the least structured environment where a cited robot can do most instances, estimates time shares and robot costs; historical ratings for DOT/O*NET 1977-2008 regressed on later 20-year wage/employment changes with industry-by-period fixed effects. (3) Robots can do 74% of physical work (34% of all time), mostly E1; cost-competitive for 0.3%; 10% needs ~70% cost fall (~40 yrs at 3%/yr); LLM plus robots ~81%; fully exposed occupations: wages -7.1% [5.4, 8.9], employment -34.2% [16.4, 52.0] over ~20 yrs, placebo null. (4) All ratings are one model's, no human validation of tiers; look-ahead bias; related-robot ratings carry a quarter of the headline. (5) Physical automation will come first where robots already have a foothold (drivers, packers); cost is the main barrier. The note matched, including the appendix-only caveat (related robots: three-quarters to a half).

**Edits made.**
- "Claude therefore does four jobs" -> lists all six uses (F.1-F.7: also groups unexposed tasks and rates barriers).
- Self-report bullet: added that the released quotations are cut to their first five words (README), which limits outside checking.

**Sentence authors would most object to.** Possibly "No human check of the tiers ... though its prompts say ratings are audited": accurate (prompts say "audited by human reviewers"; no audit results reported). Kept.

**Skeptic's strongest objection.** A measure in which one developer's model decides which tasks are physical, which robots count, how long tasks take and what robots cost, validated only by a backtest the same model could contaminate with hindsight, may measure Claude's beliefs about robots more than robots. The note gives every fact needed: model, roles, absence of human validation, look-ahead mitigation only, related-robot sensitivity, truncated quotes.

**Roles skipped.** Interpretability (no internals).

**Pre-mortem.** The "74% / three-quarters" headline travels without the related-robot caveat (half without them); note states it in findings, limitations and RQ3.

**Numbers and quotes checked.** Key findings and Measuring exposure (74%, 34%, ~19,000 tasks, E0 quarter, E1 half, E2 22%, E3 2%); Fig. 3 (54/46; 12/23/10/1); Fig. 4 (9 of 10, taxi 2.2; CSV 2.2235); fn 10 (ISO; definition is in prompt F.7, confirmed), fn 24, 41, 44; stockers 1.0, tapers 1.6, recycling 1.7; Fig. 5 (20, 16, 55, $30, twice); Fig. 6 (half to 81%, <15% to ~90%, 40% floor); barriers (70%, half, 8%, 14%, quarter, 30%); Fig. 7 and text ($2M, 14 workers, $45k, $49k, 97%, $7k robotaxi, 5x welders); Fig. 8 text (3%, 7 yrs, 2.8M, 0.8%, 70%, 40 yrs); D.1 "stylized", "roughly balanced"; D.2 0.95; A.1 physical rule and dance example; A.2 0.76/0.89/0.78; A.3 650,000/275,000/90,000 (including historical ratings, confirmed); A.4 1 pt, 0.99, "from about three-quarters to a half"; B.2 "know", 40% vs 46%; B.3 7.1 [5.4, 8.9], 34.2 [16.4, 52.0], ~50% then half, placebo, "narrowly includes zero", "say little"; B.4 62%/24%, 2%/yr; main 2085, 2050, 53 yrs; App. E "2060s", "partial equilibrium", "not meant to predict job loss"; F "with Claude Opus 5", "audited by human reviewers", E1 mark quote (confirmed in prompt and README); README 7,594 = 2,419+3,967+1,103+105; 56,933 = 20,877+25,743+10,313.

**Writer's discrepancy** ("at least half" in paper vs "more than half" in README): minor wording; kept out of the note.

**Evidence-map items, verified.** Writer listed none; agree.

**Thread placement.** Economics/usage cluster with labor-market-impacts-of-ai, not the agents-in-the-world thread (it measures robots, it does not run Claude on robots).

**Outside critiques.** Search found only secondary coverage (FourWeekMBA, Pebblous blog, Crypto Briefing, a LinkedIn comment); none read in full or cited.

**Contradictions.** None with collection page or evidence map. The project-fetch link is fine; project-fetch-phase-two (this batch) could be added later by its reviewer if wanted.

can-we-predict-the-jobs-robots-will-do	research-1	W3 review: Claude's six roles listed, README quote truncation noted; all numbers and quotes verified


## coding-agents-in-the-social-sciences

### coding-agents-in-the-social-sciences (reviewer W4)

**Verdict:** ship after fixes made.

**Version of record:** web post (fetched 2026-11-13, dl/new8-review/coding-agents-in-the-social-sciences/page.html, byte-identical to the writer's copy) plus the 6-page appendix PDF (assets.claude.com/403415e5...pdf), rendered pages app-1..6 and the six figure JPGs re-fetched. One version only; no arXiv/proceedings. Date 2026-05-27 (datePublished, byline, BibTeX), matches vault folder. Source length about 2,000 words of post plus about 1,200 in the appendix; note now about 2,450 words including frontmatter and references (over the 1,500 guide; kept because sampling, wording and pilot checks live in the appendix and are needed for the survey checks).

**Blind summary.** (1) Who among quantitative social scientists uses coding agents, for what, with what output and expectations. (2) Baseline wave of a survey, 1,260 US/Canada respondents, 20 Feb to 24 Mar 2026, recruited (44,700 direct emails plus lists) for an RCT offering Claude Max, $10 gift card; self-reports; OLS with career-stage, discipline and week fixed effects. (3) 81% AI use, 19-20% weekly agent use (86% of them Claude Code); economics 38-39%, typically-male names 22% vs female 9%, top-25 24% vs 17%; code is the top use (97/77%); adjusted +9% projects, +33% grants, +73% working papers, journals null; 70% rate paper productivity above field impact. (4) Self-selected, non-representative, unweighted; self-reported counts; descriptive only; no response rate. (5) Coding agents are diffusing unevenly; early-pipeline output differences are not causal.
Note matched the summary; no differences in substance.

**Edits made**
- Summary: "A May 2026 survey" corrected to a May 2026 post on a survey fielded February-March 2026; "weekly" corrected to "more than once a week" (the item's wording).
- Recruitment: added that no weighting is described.
- "No free-text answers were coded apart from the discipline field" made an attributed absence ("The appendix describes no coding...").
- Significance: the note said "all these differences are significant"; scoped to the text's claim (coding-agent gaps), quoted the Figure 3 caption ("All differences in adoption between groups"), and added this note's arithmetic: two-proportion z from printed shares and n is about 1.1 (names, AI use 81 vs 78), 0.8 (top-25, 83 vs 81), 1.7 (private, 84 vs 80), so the AI-use gaps would not reach p < 0.05; agent gap top-25 z about 2.7.
- Pilot comparison: added that the post calls the respondents "fairly similar" to the pilot sample (citing Table A2), while the appendix reads the same table as a more pro-AI, more optimistic sample (field impact -0.93***, lit review -25.6pp***). Confirmed both locations.
- Links: Anthropic Interviewer / work-at-Anthropic bullet marked as the note's connection (related-article cards, not citations).

**Sentence the authors would most object to:** before, "The post states that all these differences are significant at p < 0.05" applied to a table including AI-use columns; after, scoped to the coding-agent differences with the caption's wording and our arithmetic.

**Skeptic's strongest objection:** recruitment advertised Claude Max access from Anthropic, the study's sponsor, so both the adoption rates and the optimism are drawn from an AI-interested, Anthropic-recruited pool with no computable response rate. The note equips the reader (recruitment text, 44,700 emailed, no response rate, pilot comparison with its differences).

**Roles skipped:** interpretability (no model internals). Alignment role limited to "later work": the RCT results are not yet published.

**Pre-mortem:** a reader cites the +73% working papers as an effect of coding agents. The note quotes "purely descriptive" and "should not be interpreted as causal" in the output section; adequate.

**Checked against source (all numbers and quotes).** Appendix "Data description": dates, 44,700, screener, $10, Claude Max, 1,260, 318 discipline strings, gender_guesser rule, Nature Index 2025, 28%. Table A1: 31/7/25/19/19; 17/17/21/14/16/7/4/3/3. Post text: 81%, 20%, 86%, 31%, "two months", 39% econ (Figure 1 prints 38%, and 19% overall; both noted), public health 6, education 4, communication 6; "roughly tracks"; "higher inequality, at least in this early period of coding agent adoption"; 97/77; "only a third"; "purely descriptive"; "Differences should not be interpreted as causal"; "last mile"; 88%, half at 8+, 70%; "a clean comparison group". Figures 2-6: all printed labels checked against rendered images (career stage 27/28/19/12/9 and 92/89/81/75/68; Figure 3 table incl. all n; Figure 4 all six pairs and discipline cells 50/46; Figure 5 +9*/+33**/+73**/+10/+3/-6; Figure 6 has no value labels). Figure A1 -19%**, -26%***. Table A2 all values. Our arithmetic: 325 outside gender comparison; 24/17 = 1.41; z values above; survey item wordings exact.

**Writer's discrepancies:** 20% vs 19% (confirmed, text vs Figure 1 reference line); 39% vs 38% (confirmed); undefined three stars (confirmed: Figure A1 caption defines * and ** only, Table A2 none). Additional inconsistency found: post "fairly similar" vs appendix Table A2 reading (in note).

**Not verified / found but not read:** cited works (Korinek NBER w34202; Wilmers and Engzell "The Paper Factory"; Alvero et al.) not read and not used. Outside commentary found but not read in full: The Decoder news piece and developmentstoday.com summary (news coverage, not critiques). No published critique or replication found.

**Evidence-map items, verified:** writer listed none; agreed (no written principles or prompts varied).

**Dates:** 2026-05-27 confirmed; vault folder matches.

**Thread placement:** usage and economic studies with the Economic Index notes, not the agents-in-the-world thread.

**Contradictions with collection page / evidence map:** none known from these edits. Outside this batch: none found.

coding-agents-in-the-social-sciences	research-1	new note reviewed: summary dates and item wording fixed; significance claim scoped with our two-proportion arithmetic; post vs appendix pilot reading added; weighting and link attribution added


## enabling-independent-research-on-how-people-use-claude

### Review memo: enabling-independent-research-on-how-people-use-claude (new8, W1 reviewer)

**Verdict:** ship after fixes made (small).

**Version of record.** Post (fetched 13 Nov 2026, md5 40d74733...); appendix PDF, current (md5 07d2f790..., "Updated Oct 30, 2026") and the first copy linked from the HF README (www-cdn ...8a665c85..., md5 0ef82d40...), both fetched by me; a word diff shows only the update notice, the auditors' names and the CLIOPATRA citation, plus layout reordering. HF dataset README (four configs incl. `metr_addendum`, "fresh sample ... stricter aggregation minimums"; Oxford facet removal). Stanford paper: Shao et al., alphaXiv v1 (78 pp, PDF created 18 Aug 2026; writer's download reused, md5 e04e0a27...); read abstract, introduction, Section 2, 3.1, 4.1 result, 5.1-5.2 results, Limitations, Table 2. alphaXiv blocked my scripted fetch (Cloudflare challenge); the comment by Gary Riccio was checked in the writer's saved page copy (`dl/new8/enabling-independent-research-on-how-people-use-claude/salt.txt`), whose text matches the note's description. Date 2026-08-26 (page, citation); matches vault folder. Source: post about 1,800 words, appendix about 4,100; note about 2,250 words.

**Blind summary.** (1) Can outside researchers run independent studies on Claude usage data without compromising privacy? (2) Pilot: three partners (Stanford SALT, Oxford HIP, METR) designed facets for Anthropic Insights (Clio), validated on WildChat, ran on about 250K Claude.ai or Claude Code conversations each (April-May 2026); Anthropic reviewed and redacted clusters (<5%), Imperial College red team audited privacy. (3) SALT: over half delegate consequential tasks, people usually direct, friction often productive; Oxford: Claude's behavior co-occurs with user affect; METR (preliminary): newer models save more time, Claude's time estimates correlate with actual times; red team re-identified no one but linked a cluster to an open-source project. (4) Wording sensitivity, WildChat-to-Claude shift, unvalidated behavior/emotion facets, Anthropic's control of every step. (5) Take-away: feasible but slow; Anthropic wants to scale it. The note matched, and adds the Stanford paper's denominators.

**Edits made.**
- Cadences link marked as the note's own (the post does not cite it).
- "The post calls it, in Anthropic's belief" reworded to "Anthropic says it believes this is ...".
- Section "The questions given to the classifier" rewritten to stand alone (the draft's version relied on sections above) and to say none of the wording effects was a controlled comparison.

**Sentence the authors would most object to.** "The post's 'over half of Claude conversations' therefore refers to conversations with a task, about 37% of all sampled conversations." Kept: the paper itself says "56% of assessable conversations" (introduction) and "34% of conversations involve no actionable task" (Section 3.1); 0.56 x 0.66 = 0.37, labeled as the note's arithmetic. It is stated as a scope, not as a contradiction.

**Skeptic's strongest objection.** "Independent" research in which Anthropic chose familiar partners, ran every query on its own unvalidated pipeline, redacted outputs and reviewed drafts for "accuracy" is independence of interpretation, not of data or method; the note lists each of these facts (Limitations, "Independence within limits") and the outside comment raising the validation points.

**Roles skipped.** Interpretability: no claims about internals.

**Pre-mortem.** A reader cites SALT's "over half" or "72% human-led" as facts about Claude users generally. The note gives the task-only denominator, the 10-conversation in-sample validation, the authors' own "cannot validate" limitation and the outside comment. Memo-only inconsistency: the paper's "72% of conversations (n = 176,319)" is 70.6% of the 249,834 corpus that Table 2 says the agency facet covered; probably a different denominator (excluding non-applicable), not reported.

**Checked.** Post: three partners, roughly 250K, April-May 2026, review rights list, "even if they are inconvenient", findings bullets, "is sensitive to a question's wording", "produced misleading categories", less than 5%, Safeguards, METR overlap and link to claude-code-expertise, link to institute/recursive-self-improvement, 24 citation authors, Joel Becker "now at Anthropic". Appendix: existing relationships, February 2026 start, configuration steps, 250K each, Free/Pro/Max, Claude Code opt-in and model-release window, redactions 1.9/4.28, 3.33/3.85, 1.8/2.96, footnote 1 misphrased facet, about 60 days, Imperial two weeks and $1,000, open-source linkage and mitigations, EDPB criteria, ICO motivated intruder, four harms, three discounted goals, CLIOPATRA "possible, but so difficult", guidance quotes ("overstate how often and how seriously things go wrong", "nothing notable", "slightly preferred", "can read as more severe than its typical member"), 3% and footnote 2 "not validated", K-means, about 10% multi-topic as of May 2026. Shao et al.: 249,834, 25 Apr to 9 May, excludes Code/Cowork; 20/24/44/12, 34% no task, TCI 2.14, about 24% high-stakes; 72%, 18.2%; 49.7%, 78.7%; claude-haiku-4.5, 10 WildChat conversations, 56% to 100%; "cannot validate our annotations directly against Claude.ai data".

**Could not verify / not read.** Oxford and METR write-ups (not public as of 13 Nov 2026). Which model ran SALT's facets on Claude.ai data. Riccio's affiliation. The CLIOPATRA paper (Annamalai et al. 2026) not read; the note only names it as the appendix does.

**Evidence-map items, verified.**
- Post: tool "is sensitive to a question's wording"; WildChat-tested questions "produced misleading categories". Confirmed ("What our team learned"); anecdotal, not varied under control.
- Appendix footnote 1 and HF README: one Oxford facet removed for a suspected misphrased prompt. Confirmed; not controlled.
- Appendix guidance: clustering prompt's "slightly preferred" wording biases toward severity. Confirmed as the appendix's assertion ("bias the tool toward recall over precision"); not measured.
- Shao et al. Section 2: prompt refinement from 56% to 100% agreement on 10 WildChat conversations per facet. Confirmed; in-sample, n = 10 per facet, against claude-haiku-4.5 labels, not varied under control.

**Dates.** 2026-08-26; matches vault folder. Appendix revised 2026-10-30.

**Collection page / evidence map.** Nothing contradicted.

**Contradictions (outside this batch).** `clio-privacy-preserving-insights` does not record that Clio has been renamed Anthropic Insights (post: "Anthropic Insights (formerly named 'Clio')"), nor that the system has since been opened to outside researchers; a link from that note to this one would serve readers.

enabling-independent-research-on-how-people-use-claude	research-1	new note reviewed: link attribution fixed, wording-effects section made self-contained, no number errors found


## how-canada-uses-claude

### Review memo: how-canada-uses-claude (new8, W1 reviewer)

**Verdict:** ship after fixes made.

**Version of record.** The live page (fetched 13 Nov 2026, md5 370eb223...), English and French texts, and the seven English figure PNGs (composited on white), in `dl/new8-review/how-canada-uses-claude/`. The French text's numbers match the English. Data: HF EconomicIndex `release_2026_03_24` Claude.ai raw CSV (5 to 12 Feb 2026), my own download; `release_2026_06_26` for April/May values. Date: page "Published Jul 14, 2026" (matches vault folder); the citation block gives "2026-06" and the French title, which the note reports. Source about 1,400 words in English; note about 1,650 words (above the 1,500 guide because of the release-data checks it adds).

**Blind summary.** (1) How much, where and for what Canadians use Claude.ai. (2) February 2026 Economic Index sample (1M conversations), AUI, provincial shares, correlations with Statistics Canada data, comparison with Australia, UK, US. (3) 2.6% of traffic, 8th, AUI 4.4, second to the US among the top ten; Ontario 43.9%, top four about 94%; BC 1.4x, ON 1.1x, NL 0.2x; provincial AUI tracks professional-services employment, not income; translation highest where public administration employment is highest; document translation most distinctive vs peers. (4) One week, Claude.ai only, ten provinces, no statistics. (5) Take-away: within high-income countries, workforce composition rather than income drives adoption. The note matched.

**Edits made.**
- Top-ten share corrected: the draft's "67% of all sampled conversations" included the `not_classified` row (18.16%) as if it were a country and dropped Italy. Recomputed from the release: US 22.24 + IN 6.16 + GB 3.59 + FR 3.23 + DE 3.03 + JP 2.91 + KR 2.91 + CA 2.59 + BR 2.55 + IT 1.74 = 50.95% of all sampled conversations, 62% of those with a country.
- Added the June 2026 release's values for Canada (2.8% and AUI 4.65 in April; 2.63% and 4.13 in May), labeled as the note's reading and a changed pipeline; rewrote research question 4 accordingly (number kept).
- Australia coursework sentence: the draft said `how-australia-uses-claude` "discusses" the summer break as a reason; the Australia brief does not, our note on it does. Reworded.
- "How it connects": Learning curves appears only as a related-article card, not cited in the text; said so. Cadences link marked as the note's own.
- Moved the AUI definition caveat into Limitations; tightened the opening and Figure 7 list.

**Sentence the authors would most object to.** Before: "which together account for 'more than half' of it (67% ...)". After: 51% (62% of located conversations), which supports the brief's phrase.

**Skeptic's strongest objection.** The provincial explanation (professional-services employment, bilingual public service) rests on scatterplots of eight to ten provinces with no fit statistics, two of them with 52 and 67 conversations; the note reports both facts.

**Roles skipped.** Interpretability (no model-internals claims); alignment beyond "later work" (descriptive usage brief).

**Pre-mortem.** A reader takes "translation" in Figure 6 as French-English translation and the provincial correlation as causal. The note says the Figure 6 cluster also covers writing and editing (US share above Canada's on it) and that the explanations are proposed, not tested.

**Checked against the source and release.** Figure 1 labels (22.2, 6.2, 3.6, 3.2, 3.0, 2.9, 2.9, 2.6, 2.6, 1.7%; AUI 4.6, 0.3, 3.7, 3.5, 2.6, 1.8, 3.6, 4.4, 0.8, 2.1). Figure 2 ordering above Canada: SGP, ISR, LUX, CHE, USA. Text and Figure 3: 43.9/20.8/18.9/10.2%, about 94% (93.8), AUI 1.36/1.11/0.21. Figure 5 labels 44-51/34-40/13-18. Figure 6 labels 8.8/8.8/8.5 and 9.5/7.4/6.3. Figure 7 bar lengths are CA minus peer mean (document translation 1.19 - 0.43 = +0.76; workplace email 3.26 - 3.95 = -0.69) and its printed labels are Canada's own shares: confirmed. Release: CA 25,902 conversations; not_classified 18.16%; PE 52, NL 67; PE personal 40.38%, PE/NL coursework absent; broad cluster CA 6.58, US 7.60, NB 8.75, NS 8.83, QC 8.50; document translation CA 1.19, AU 0.48, GB 0.46, US 0.35, QC 2.92; email 3.26 vs 3.56-4.43; academic 5.10/5.13/4.82/4.07; résumés 2.06 vs 1.63-1.72. Quotations checked.

**Writer's suspected discrepancies.** (1) Figure 3 map labels NB 0.73 and NS 0.46, while Figure 5 and Figure 4's right panel give NS 0.73 and NB 0.46. Confirmed: release shares NS 1.88%, NB 0.93%, and NS has the larger working-age population, so NS about 0.7 and NB about 0.45; the map's labels appear swapped. The note reports neither value; memo only. (2) Figure 7 labels vs bars: confirmed, in note. (3) Figure 1 bar heights inconsistent with printed labels (share panel bars about 0.6 points low for small countries; Canada AUI bar near 4.27): confirmed by eye; drawing issue, memo only. (4) Figure 6 cluster broader than translation: confirmed, in note. (5) Figure 4 left-panel AUIs slightly below Figure 3: minor, memo only.

**Could not verify.** Provincial AUI denominators (Statistics Canada working-age counts) not recomputed exactly.

**Evidence-map items, verified.** Writer: "None." Confirmed.

**Dates.** Page 14 Jul 2026 (vault folder agrees); citation block "2026-06".

**Collection page / evidence map.** Nothing contradicted.

**Contradictions (outside this batch).** None.

how-canada-uses-claude	research-1	new note reviewed: top-ten share corrected (51%, not 67%), June 2026 release values added, attributions of links fixed


## how-claude-code-is-used-in-practice

### how-claude-code-is-used-in-practice (reviewer W4)

**Verdict:** ship after fixes made.

**Version of record:** web page (fetched 2026-11-13, identical to the writer's copy), 18-page PDF (433472e3...pdf) and the 27-page appendix (a94728142a...pdf; a second linked copy 7426c33b...pdf differs only by ".." vs "." in one sentence, confirmed by diff). Web adds one sentence absent from the PDF (89%/88% partial success by occupation) and "(Figure 6)"; otherwise numbers agree. Date 2026-06-16 (datePublished, PDF); vault folder matches. Page heading "Agentic coding and persistent returns to expertise" (note title follows it). BibTeX lists six authors incl. Shaoyi Zhang; PDF byline five (confirmed). Source length about 4,900 words plus a 27-page appendix; note about 3,300 words including references.

**Blind summary.** (1) Can people without coding training direct a coding agent, and what predicts success? (2) 398,198 uniformly sampled interactive Claude Code sessions (Oct 2025-Apr 2026, 234,751 users) labeled mainly by Sonnet 4.6 (work mode, decisions, expertise, occupation, success; task value by Haiku 4.5 + Opus 4.7), with telemetry. (3) Users make about 70% of planning and Claude 80% of execution decisions; Fix fell 33% to 19%; task value +27% (key findings: "about 25%"); verified success 14.5% (novice) to 28-33% (intermediate+), 3.8 pp per level in the preferred spec; software vs other occupations 34% vs 29% on code sessions. (4) All labels model-made from truncated transcripts; validation against a stronger model (Mythos Preview) on 198 public sessions, not humans; real outcomes unobserved; novice cell tiny (5,911); R² 0.088. (5) Domain expertise, not coding background, goes with success, with most of the gain from novice to intermediate.
Note matched the summary.

**Edits made**
- Summary: "with Claude Sonnet 4.6" to "mainly with" (task value uses Haiku 4.5 and Opus 4.7).
- "listed on Anthropic's research index as" changed to browser title.
- "this is why the report leans on verified success" was the writer's inference presented as fact; now labeled as the note's reading.
- Added that Build also fell (Figure 4 ends at 21%, from about 27% read from the figure; text silent).
- Task-value validation: "log R² is 0.38" corrected; the appendix text defines "log R" (Pearson), the table headers say log R² and level R², and the two columns are identical in every row (confirmed on rendered p.19).
- Figure 3 regression: p < 0.001 belongs to the unadjusted trends; the regression is called significant without a level.
- Occupation: added that the caption's "within seven percentage points" holds for verified success only; on judged success software 60% vs sales 51% (printed labels, Figure 6).
- Added Table A1 caption (375,687) vs columns (359,586) inconsistency.

Checked and kept: internal validation "roughly 3-5 percentage points" (pdftotext had dropped the en dash, giving "35"; rendered p.22 confirms "3-5").

**Sentence the authors would most object to:** before, "this is why the report leans on verified success, which needs a hard signal" (motive attributed); after, labeled as the note's reading.

**Skeptic's strongest objection:** expertise, success and failure are all inferred by the same model family from the same truncated transcript (the expertise rubric rewards catching Claude's mistakes, the success scale counts user affirmation), and validation substitutes a stronger Anthropic model for human ground truth. The note states both ("Shared signals"; validation section; RQ1, RQ7); equipped.

**Roles skipped:** interpretability (no internals). Alignment: later work none yet.

**Pre-mortem:** a reader cites "every occupation succeeds at nearly the rate of software engineers" for all success measures. Now qualified (verified only; judged gap 9 points; partial-success 89 vs 94 discrepancy).

**Checked against source.** Appendix Sample (398,198; 234,751; 73,066/6,382/1,413; exclusions; temperature 0.2; 5,000/25,000 characters); prompt quotations (all exact); task-value calibration (200 postings, 50 per tier, about 23,000 eligible; 999 holdout; 2.4x/7x; "essentially zero above $5,000"); validation (13%->90%, 85%->3%; 198 SWE-chat; 78-98%, 78-99%, 53-68%; 0-3%, at most 5; 15 and 11; "which we did not extensively verify here"; "caution against over-reading any particular label"). Text: 70/20; about four turns, 10 actions, 2,400 words, 2% over 100; 8 vs 16 actions; 5/600 vs 12/3,200; +9%/+13%; 33->19, 14->21, 10->20; 27%, 43/34/32; 15/77 vs 28-33/91-92; 4->15, 60 vs 80-81, 19 vs 5-7; 30/26, 34/29; 7.7%. Figures 1, 4, 6 and A2 read from images; Tables A1 and A2 from rendered pages (all values; 5,911/359,586 = 1.6%).

**Writer's discrepancies (all seven confirmed):** 89/88 vs Figure 6's 94 and 92-95; "about 25%" vs 27%; writing+analysis vs Communicate-only line; 375,687 vs 359,586; Figure A2 scale (17-44 actions, 5-13 thousand words) vs text's averages; Table A2 "behind Figure 6" (it is Figure 5); swapped "returns None" sentences in the signal classifiers (memo only).

**Not verified / found but not read:** SWE-chat dataset, Sarkar (2026), Baumann et al. (2026) not read. Search found news coverage (kucoin.com, claudeainews.com) only; not read in full, no critique or replication found.

**Evidence-map items, verified:** none listed; agreed.

**Dates:** confirmed; no difference from vault folder.

**Thread placement:** usage and economic studies (Claude Code / Economic Index cluster).

**Contradictions:** none with collection page or evidence map known. Outside this batch: none found.

how-claude-code-is-used-in-practice	research-1	new note reviewed: motive inference labeled; task-value R vs R² inconsistency, Build decline, judged-success occupation gap and Table A1 count added; regression p-value scoped


## how-claude-performs-on-robotics-tasks

### how-claude-performs-on-robotics-tasks (reviewer W6)

**Verdict:** ship after fixes made.

**Version of record:** anthropic.com/research/claude-plays-robotics, fetched 2026-11-13 (dl/new8-review/how-claude-performs-on-robotics-tasks/page.html, title "How Claude performs on robotics tasks", H1 "Claude plays robotics"), plus all 26 PNG charts fetched myself (c01-c26.png). No paper or arXiv version found. github.com/safety-research/embody returns 404 (checked 2026-11-13). Date confirmed: "Published Jul 9, 2026", matches vault folder. Source length about 9,000 words incl. appendix; note now about 3,330 words (slightly over the ~3,000 guide; trimmed duplicated prompt text, task list, one link bullet and one limitation).

**Blind summary.** (1) Do LLM strengths transfer to robot control, and how much does the control interface matter? (2) Embody suite in MuJoCo plus physical Go2 vignettes; 12 models; four interfaces (direct, code, pretrained policy, RL training); classic control, Go2/G1 locomotion, Franka/LIBERO manipulation with MolmoAct; simulator paused for direct/code; 35 trials per cell typically, 200 on LIBERO-40. (3) Composite Mythos Preview 0.389 top, Opus 4 0.115; direct LIBERO success 0-5.5%; G1 never stood up; VLA supervision raises success but every model is below MolmoAct alone (86%); cursor 6%->32%, compass helps every model; reasoning mostly small effect; truncation hurts only Opus 4.6 significantly. (4) Paused simulator = upper bound; real-world runs anecdotal; single template prompts; code unreleased. (5) Capability depends on access level; evaluations must treat interface as part of the system. Note matched on all points.

**Edits made**
- Images vs text: added the chart's printed values (Opus 4.6 35% -> 21% average best progress, Opus 4.7 22 -> 16, GPT-5.4 17 -> 6, Gemini 3.1 20 -> 15; older Claude 18/17/19 -> 18/19/23); the text's "slightly worse" understates Opus 4.6's drop. Quoted the post's verb.
- Reasoning band 37.8-40.4: restored scope (no-reasoning, 20k, adaptive-max only; adaptive-low 34 lies outside, post's "one consistent loser").
- GPT-5.4 reasoning gain scoped to the code-control locomotion tests.
- "Many charts print no intervals" corrected: the composite prints none; most other charts have error bars.
- Novel-task "outperform MolmoAct alone": "presumably" relabeled as the note's inference.
- Prompt-template description moved into Section 4 only (was duplicated); removed the limitation about prompt development (speculative, covered by RQ6).
- Removed "Models" link bullet (system cards the post does not cite) and shortened the eleven-task list.

**Sentence the authors would most object to:** before, "slightly hurt Opus 4.6 and 4.7" was fine to them; the one they would contest is the novel-task paragraph's suggestion that their "net uplift" has no charted support. Kept, now marked as the note's inference; it is accurate: charted novel success is 0% for Opus 4.5/4.6/Gemini 3.1 and MolmoAct's own progress is not charted.

**Skeptic:** a developer-designed, developer-scored suite with one untuned prompt template, an equal-weight composite and unreleased code cannot be checked, and paused-simulator results overstate what any model could do on a real robot. The note gives the facts (pause, templates, weighting, no release, few real trials).

**Roles skipped:** interpretability (no internals claims).

**Pre-mortem:** a reader quotes "every model did worse than MolmoAct alone" as applying to novel tasks too, where the post claims uplift. Both are stated in separate paragraphs with conditions; OK.

**Checked against the source (all):** composite values (c01, all eight); 83 Hz / 0.2-0.4 Hz; "nearly two full seconds"; G1 never stood; 4 h RL; LIBERO direct 5.5/3.5/1.5/1.0/0.5/0.5/0 x6 (c07); VLA alone 86% +-2.5, supervised 76/58/51/34/30/25/12/11/7/6/4/0 (c11); follow rates (c12); novel success 8.3/2.8/0 and grasp 2.8-42% (c13, c14); HL composite 11-54, N>=100, bootstrap CI (c09); invisible_walls 3 vs 15, +24, +11 (text); third-person -3.6/+5.8/+10.7 (text; chart prints +11) (c10); cursor 6 -> 32 (c16); 37.8-40.4, 40.2-54.1 (text, c09); truncation 3.5 -> 0/0, Mythos 5.5/6.0/5.0 (c25); trial counts table; all quotations exact.

**Could not verify / not read:** code repository (404). No outside critiques found in a few searches.

**Evidence-map items, verified:** writer listed none; confirmed none apply (fixed, unpublished prompt templates; wording not varied).

**Dates differing from vault folder:** none.

**Contradictions / outside this batch:** none on the collection page or evidence map. project-fetch.md line 69 links Phase two by external URL rather than [[project-fetch-phase-two]] (coordinator flag). Thread placement: both W6 notes are Frontier Red Team posts; recommend the Frontier Red Team thread (collection page line ~160) or a new "agents in the physical world" thread with Fetch, Fetch phase two, Pilot, Vend, Swap, EVE.

how-claude-performs-on-robotics-tasks	research-1	new note reviewed: chart values for images-vs-text added, reasoning-band scope, intervals claim, inference labels, trimmed


## how-employment-is-changing-at-anthropic

### how-employment-is-changing-at-anthropic (reviewer W2, research-1)

**Verdict:** ship after fixes made.

**Version of record.** Web page (fetched 2026-11-13, 245,425 bytes, title "How employment is changing at Anthropic \ Anthropic") and 20-page PDF (assets.claude.com/72628f18...pdf, md5 299e6b0a713f57f40e272dabbe646108, created 2026-10-16; same file as the writer's). Same text; all eight figures rendered at 110 dpi and the Figure 4 quality panel at 300 dpi. No appendix. Source about 5,400 words; note now about 3,150 (slightly over the 3,000 guide; most of the length is located numbers, and one restating sentence was cut).

**Date.** Published Oct 16, 2026 (page header, PDF creation date). Matches vault folder.

**Blind summary.** (1) Question: how AI has restructured work and employment at Anthropic, as a possible leading indicator. (2) Method: internal records (headcount, hiring, agent telemetry, output, commits, surveys, calendars, Slack, coded scorecards) plus 17 interviews; a two-way fixed-effects event study of 192 adopting vs 74 non-adopting engineers. (3) Results: junior share of technical headcount 21% to 14%, of hires 27% to 9%; interactive agent hours 6x assumed human hours by August (19x in research orgs); commits per engineer 5.1x Dec 2025; no difference in code-quality proxies; meta-work 10% to 22%; about 80% of session time idle. (4) Limitation: one firm, non-random adoption, unvalidated model coders, internal unreleased data. (5) Takeaway: human attention and judgment become the bottleneck; firm commitments (equity, early warning, redeployment) shape outcomes but do not address junior hiring.
The draft matched this summary closely.

**Edits.**
- Authors: "four economists" changed to four authors on Anthropic's economics team (the page lists Team: Economics; roles of each author not stated).
- Junior share: added that the report gives shares, not counts, while technical hiring grew in absolute terms (outside coverage raised this; checked against the text).
- Code quality: "all intervals include zero" corrected: the explicit-revert interval's lower end sits at about zero (300 dpi render); unit added.
- Model-release difficulty: "after each release" changed; the report does not say how many releases.
- Reading load: added our arithmetic: marketing and comms (12 h) is below half of a 40-h week, so the text's "over half of the work week" for non-technical groups does not hold for that panel. Writer's flag confirmed (figure labels printed; arithmetic simple).
- Design-team quote: was attributed to the manager; the report quotes it without naming a speaker.
- Earlier-study link: the 132 surveyed engineers did not produce the transcripts; reworded.
- Version paragraph shortened.

**Sentence the authors would most object to.** Before: none strongly; nearest is the reading-load contrast. After: same, now stated as our arithmetic beside their sentence.

**Skeptic's strongest objection.** A developer measuring its own workforce with unreleased data and unvalidated Claude coders, while selling the tool credited for the gains, cannot separate AI effects from hyper-growth and self-selection. The note equips the reader: confounds, pre-trend, no validation, no counts, no data release are all stated.

**Roles skipped.** Interpretability (no internals claims). Alignment role applied only via later work (none found).

**Pre-mortem.** A reader cites "junior hiring fell 27% to 9%" as fewer juniors hired. Now addressed in the same bullet.

**Numbers and quotes checked.** All numbers in "What it finds" checked against text or rendered figure labels: Fig 1 (21/14, 27/9, 6; 26/25/13), 61/56, 2 to 90 sessions, 17:1, doubled commits, 50% moves, footnote 1 (2-4x, 10-K years 2003/2009, 2025 dollars); Fig 2 (6x, 19x, note text), March parity (text); Fig 3 labels (5.1/3.1/3.1/1.7/1.4/1.4); Fig 4 (192/74, 5 sessions, 95% CI clustered; log-point values read); Fig 5 note; 44/58/75% and wording change; 10% to 13%; 27/20%; 80% idle; Fig 6 labels (424, 43, 35, 27, 26, 12; 0.75 words/token, 250 wpm); 8,500 instructions; Fig 7 (10%, 22%, 12-29%, 2,000 summaries); meetings 20/16%; scorecards 5/7%, tripled/quadrupled. All quotations matched exactly.

**Could not verify / not read.** Works cited (Acemoglu-Restrepo, Beraja-Zorzi, Demirer et al., Ewens-Giroud, Hosseini Maasoum-Lichtinger, Kim-Koning) not read. News coverage found but not read in full: theneuron.ai, mixed-news.com, resultsense.com ("A frontier lab measures its own bottom rung"), towardsai; none is an attributable expert critique.

**Evidence-map items, verified.**
- Standing instructions grew from "a few hundred in July 2025 to 8,500 a year later" ("Bottlenecks and process"): confirmed; a count; not varied under control.
- Design team's "context graph" "effectively guided agents to write compelling product content" ("Labor demand at the frontier", not "Bottlenecks and process" as the writer's report says): confirmed as an anecdote; not varied under control.

**Contradictions.** None with the collection page or evidence map. Outside this batch: none found.

**Thread placement.** Fits with the Economic Index / workplace-study notes (with how-ai-is-transforming-work-at-anthropic), not the agents-in-the-world thread.

how-employment-is-changing-at-anthropic	research-1	new note reviewed; shares-not-counts, quality CI, reading-load arithmetic, quote attribution fixed


## how-scientists-use-claude

### how-scientists-use-claude (reviewer W4)

**Verdict:** ship after fixes made.

**Version of record:** web report (fetched 2026-11-13, page.html identical to the writer's copy), the 35-page report PDF (assets.claude.com/6e7c6446...pdf) and the 45-page appendix PDF (fafb3d42...pdf), both re-downloaded to dl/new8-review/how-scientists-use-claude/. 47 headline numbers grepped in the PDF text all present; no difference found between web and PDF. Date 2026-11-05 (datePublished, PDF, appendix); vault folder matches. Page heading "AI for scientific discovery: How researchers use Claude" (note title follows it); "How scientists use Claude" is the browser title. Source length about 9,000 words of report plus a 45-page appendix; note about 3,580 words including references (slightly over the 3,000 guide; accepted given the appendix's classifier, validation and model detail).

**Blind summary.** (1) Where in science Claude is used, whether use tracks what AI can do, and how much AI could accelerate research. (2) 207,049 consumer sessions (2 Aug-30 Sep 2026) classified by Sonnet 5 into SciNet (34 fields, 318 subfields, 7,262 tasks); an LLM-judged Bradley-Terry capability score; a survey of 528 of 1,813 grant applicants; an ideas-production-function model. (3) Data analysis 33.7%/48.1% vs 27.6% of researcher time, writing 32.0% vs 16.0%, data gathering 11.5/11.9 vs 28.6, ideation 4.2/2.1 vs 7.1; top-capability-quintile use ratio about 2 (Claude) and 4 (Claude Code); Scenario 1 27-52% time freed, 1.35-2.02x; full non-physical automation about 15-16x vs 3-4x for bench sciences, capped by the assumed AI cost. (4) Every measure is model-made; validation on synthetic transcripts; scenarios illustrative with assumed $30/$95 costs; survey of heavy adopters. (5) Scientists use AI where it works best; physical work bottlenecks acceleration.
Note matched the summary.

**Edits made**
- Corrected "Both measures, however, rest on the same capability score" (Figure 14): the use ratio does not use the capability score. Rewritten: both measures use SciNet's model-estimated researcher time, and only the AI share ranks steps by the capability score (appendix E). Labeled as the note's reading.
- Claude Science sample: "no size or dates" corrected; the appendix's dates sentence covers "the sample" as a whole, size not given.
- "No check compares the labels with human coding" attributed ("The appendix reports no check...").
- Limitations bullet "favors the specialized product" (an evaluative verb) rewritten as the report's description, with footnote 8.
- "listed on Anthropic's research index as" changed to the page's browser title (index listing not verified).
- Figure 15 cumulative 2030 shares marked as summed from printed segments (94, 89, 72, 72 recomputed; full cycle about 40 and 64).

**Sentence the authors would most object to:** before, "Both measures, however, rest on the same capability score" (factually wrong about the use ratio); after, the shared-input point restated correctly.

**Skeptic's strongest objection:** every quantity (fields, tasks, researcher hours, capability, RL suitability, physical share) is produced by Anthropic's own models and validated mostly against model-made data, so "use tracks capability" may be one model family agreeing with itself. The note states this in "Further limits" and in the capability section; equipped.

**Roles skipped:** interpretability (no internals). Alignment: only "later work"; none yet.

**Pre-mortem:** a reader quotes "up to 15-fold" as a forecast. The note quotes "illustrative scenarios, not forecasts" and shows the ceiling is the cost assumption ($30/$95 x 0.2 = 0.063; 1/0.063 = 15.9, our arithmetic); adequate.

**Checked against source.** Sample: 207,049 = 128,914 + 78,135; 148,734 / 86,884 screened; 94%; 7.7%/4.2% non-research; inverse-probability weights. SciNet: 6/34/318/7,262/90,583; CC BY 4.0; 746,517 authors; Haiku 5.5 vs Sonnet 5.5, 85%/74%, 1,500. Classifiers: five, "Model: Sonnet 5" on each prompt; 10,000/100,000 characters. Validation: 5,000 synthetic; 92/83/74/69/58; 0.3% random subfield; 64/54 after excluding echoes; 0.92 memory correlation; 62/60% high confidence, 75/83% high contribution; 1.5 and 2.1 pp. Capability: 317,560 comparisons, 16% impossible, judge model unnamed (confirmed), Eloundou correlation unstated (confirmed), RL PCA 79.5%. Survey: 1,813, 528, 29.1% (our arithmetic), May 2025-Aug 2026, September 2026, footnote 7. Results: all field, subfield, task, Claude Science, Figure 6, use-ratio, correlation (0.78/0.69/-0.57/-0.31/-0.38; 0.45/0.57; 0.52/0.55; 0.58), Scenario 1-3, cost ($155,000 x 1.28 / 2,080 = $95.4) and Figure 15 numbers, plus quotes ("illustrative scenarios, not forecasts", "scientists appear to use AI where it works best", "an illustrative value based on public API list prices for Claude Opus 5.5. It is not a measured average cost", "roughly on par", "describe the differences across products as patterns of use"). Figure 15 image read; others from the page's alt text and prose.

**Writer's discrepancies:** Claude Science sample size absent (confirmed; dates partly given, corrected); judge model unnamed (confirmed); 8% ideation scope unclear (confirmed); no human coding of real sessions (confirmed).

**Not verified / found but not read:** SciNet dataset and repository not checked; Jones (2026), Ahmadpoor and Jones (2019), Codreanu et al. not read. No outside critique found in a short search.

**Evidence-map items, verified:** none listed; agreed.

**Dates:** confirmed; no difference from vault folder.

**Thread placement:** usage and economic studies.

**Contradictions:** none with collection page or evidence map known. Outside this batch: none found.

how-scientists-use-claude	research-1	new note reviewed: Figure 14 shared-input claim corrected (use ratio does not use capability score); Claude Science sample wording, attributions and Figure 15 arithmetic labeled


## how-well-do-job-retraining-programs-work

### Review memo: how-well-do-job-retraining-programs-work (W3 reviewer)

**Verdict:** ship after fixes made.

**Version of record.** Report PDF *An evidence review of worker retraining*, Anthropic Institute WP 2026-01, 124 pp (fetched again; byte-identical to the writer's copy, sha256 afc98157...). Also posted as arXiv:2609.07011 v1 (7 Sep 2026, 125 pp); a word-level diff against the report found only layout differences (same numbers, same text). Post (12 Aug 2026) is a short summary. Repository github.com/droodman/job-training-meta-analysis checked through d826c39 (29 Oct 2026). Date confirmed (page "Published Aug 12, 2026"; first Wayback capture 13 Aug 01:26 UTC); matches vault folder. Source ~45,000 words; note ~3,200 words (within the long-paper allowance).

**Blind summary.** (1) Would subsidized retraining work as a response to AI labor disruption? (2) Judgment-led review plus a new REML random-effects meta-analysis of 146 estimates from 56 US RCTs (1973-), data extracted by Claude Opus with a reasoning table, adversarial self-review and human spot checks; plus European and quasi-random studies. (3) Training-primary ITTs +2.8 pts employment (yr 2), +1.7 (yrs 3-5); $1,139 / $791; cost $13,598; NPV $14,146 ($19,525 with fringe), "a little better than break-even"; government recovers ~76%; JTPA small, Job Corps and WIA ~zero; sector programs $60,319 NPV on $11,602 but CET replication failed at 14 sites. (4) Evidence is about short programs for low-income people; extrapolation to white-collar displacement is weak; p-value imputation and NPV projection add uncertainty. (5) Existing programs unlikely to meet the moment; fund a "fire drill" scale-and-evaluate of sector programs. The note matched this; it omitted the arXiv version.

**Script-applied corrections.** Checked the whole file: UTF-8 intact (only non-ASCII character is §), no garbling, CRLF only from autocrlf checkout (index is LF). Content checked line by line against the report; the faults below were in substance, not encoding.

**Edits made.**
- "third title" -> "fourth title" (post H1, index title, PDF title, post BibTeX).
- Claude Opus: added "(version not stated)".
- Table 2 significance: the report's "2–4 times their standard errors" now quoted and attributed; our arithmetic added (all eleven at least 2x; year-2 employment 6.5x and 4.7x). Year-1 earnings exception now quoted ("may reflect temporary earnings losses while in training") instead of "attribute possibly".
- JTPA §3.5: note said agencies "favor[ed] applicants likely to find jobs anyway"; the report says only that standards gave them "a powerful incentive to engage in 'creaming'". Fixed (verb overstated).
- Stray "Anthropic Economic Index report: Cadences" line: rendered page 1 does not show it; it is in the PDF text layer only. Corrected.
- Repository: commit d826c39 does change numbers. Its benefit-cost input file moves training-primary earnings from $1,139 to $1,156 (yr 2) and $791 to $798 (yrs 3-5), sector yr 2 $3,149 to $3,192; the commit title implies the published code used 0.01 for *** while §6.5 states 0.005 (labeled as the note's inference). Limitation bullet and RQ2 rewritten (not renumbered).
- Sector 7x: added that $60,319/$11,602 = 5.2 on pre-tax earnings, so 7x presumably counts total compensation, as the narrow B-C ratio does (19,525/13,598 = 1.44 reproduces §6.5.3). Labeled as inference.
- "How it connects": post links the Economic Futures Research Fund, not the Economic Futures program (that is a related-articles card only); EPF quoted ("including worker retraining").
- References: arXiv 2609.07011 v1 added.

**Sentence authors would most object to.** Before: "...performance standards that led local agencies ... to favor applicants likely to find jobs anyway". After: "...gave them 'a powerful incentive to engage in "creaming"'".

**Skeptic's strongest objection.** A developer-funded review whose data were extracted by its own model, with no reported extraction accuracy and code that changed after publication, cannot be checked by readers without rerunning it. The note now gives the extraction method, the absence of an error rate, the post-publication code change and its size, and the Economic Futures Fund interest.

**Roles skipped.** Interpretability (no internals claims). Alignment role limited to later work (repository change, arXiv posting).

**Pre-mortem.** A reader cites Table 2 figures as final while the code has since changed them; now flagged with the new values.

**Numbers and quotes checked** (all against the PDF): Exec summary 146/56/1973, 1.7 pts, 63%, $800, "10 times as much", >80% filtered, $5-10k; §1.2 67%, $13,598, $14,146, $19,525, "a little better than break-even"; fn 6; §1.3 JTPA 2.3/70%/$1,100, Job Corps 20 yrs, 1-2 pts, WIA 15 pts; §1.4 66/28, "likely an upper bound"; §1.5 52 days, NJ/TX, "order of magnitude", three programs; §1.6 $11,602, $60,319, 7x, CET 14 sites incl. 4 CET chapters (§7.1.1), Year Up and St. Nicks; §2.1 678,014; §3.3 half of sector evaluations survey-only; §3.5 three programs, only Year Up; §6.5 "with engaged oversight", "thousands of pages of reports", CKW warning, imputation values, "uncertain imputations..."; §6.5.1 24 multi-group, 33/78; Table 2 all eight rows both samples; §6.5.2 7.8%/4.6%, 75%/9%/66%, LATE 1.5x and 1/0.28; fn 44; §6.5.3 1.44, 1.80, 2.52, 76%, 5.97%; §6.5.4 "not as dispositive"; §7.4 Hendra 1 in 5 (note: §1.6 cites p.34, §7.4 p.29, internal page inconsistency, memo only), Per Scholas 70,000/5,000 (fn 56, conversation with staff), Year Up partners fund training and commit to hire; §8.1-8.4 and §9 quotes; post quotes (four).

**Writer's suspected discrepancies.** Post vs report horizons: confirmed consistent (different horizons). "More than half" vs 76%: consistent, weaker. 10x vs 7x: different quantities, confirmed. Cadences line: confirmed, but only in the text layer.

**Evidence-map items, verified.** Writer listed none; none found.

**Outside critiques.** Search found a ResultSense column (advocacy, not a critique) and a Brookings piece on retraining limits; neither read; not cited.

**Contradictions (outside this batch / collection page / evidence map).** None found.

how-well-do-job-retraining-programs-work	research-1	W3 review: creaming verb, SE-ratio attribution, repo commit d826c39 changes earnings inputs, arXiv v1 added, title count, Cadences text-layer


## introducing-the-conceptual-reasoning-index

### Review memo: introducing-the-conceptual-reasoning-index (W8 reviewer)

**Verdict:** ship after fixes made.

**Version of record:** Alignment Science Blog post, 12 Aug 2026 (byline date; matches folder). Companion documents: the conceptualreasoning.ai methodology page (fetched 13 Nov 2026, byte-identical to the writer's copy) and two papers the post links, which the draft said did not exist: the LMCA paper, arXiv:2607.27499 v1 (posted 29 Jul 2026; PDF dated 19 Sep 2025; read in full including Appendix C), and the DTBench paper, arXiv:2411.10588 (2024, revised June 2025; abstract only). Saved in dl/new8-review/introducing-the-conceptual-reasoning-index/. Post about 1,300 words; note now about 2,200 (over the short-post band, but it carries methodology-page and paper details the post omits).

**Blind summary:**
1. Question: can conceptual reasoning (argument-based, without verifiable answers) be measured?
2. Method: three benchmarks: LMCA (judging critiques against expert ratings, Pearson correlation), ACCoRD (consistency of probability judgments, 567 approved constraints), DTBench capabilities (407 multiple-choice questions); CRI weighted 60/20/20.
3. Results: Opus 5 73.6 (plus or minus 2.1) top, Fable 5 72.7, GPT-5.6 Sol Pro 70.0; estimated ceiling about 91; linear trend r = 0.95; DTBench near ceiling (Fable 5 98% correct).
4. Limitation: reference ratings mostly from one rater; no agreement figure in the post; weights chosen by the authors; a living index.
5. Takeaway: frontier models remain well below ceiling on conceptual reasoning, which matters for automating safety work.
Difference: the note said no paper accompanies the post.

**Edits made:**
- Version paragraph: replaced "No paper accompanies the post" with the two linked papers; the LMCA paper describes an earlier release (951 critiques, 442 positions, 1,458 ratings by six raters, Table 1) scored with its own loss functions.
- LMCA: added the paper's agreement figures (Appendix C): Oesterheld vs Cooper loss 0.139 plus or minus 0.016 on 209 double-rated critiques, against GPT-5 at 0.208 plus or minus 0.018; rating test set of 52 critiques over 19 positions, four full raters plus two partial (43 and 23), final ratings 0.044 to 0.065 from the average, initial 0.064 to 0.149, GPT-5 0.153. Added that some model-written critiques were added where the best judges disagreed (Section 2; 478 of 951 model-written).
- "short statements" removed (not in source); "accurate predictions" changed to "faithful predictions" (the post's word).
- Limitations: one-rater bullet updated; new bullet on adversarially chosen items.
- Research question 1 rewritten for the current release and the Pearson metric (not renumbered).
- Blank lines added before "How it connects" and "References"; both papers added to References.

**Sentence the authors would most object to:** before, "No paper accompanies the post"; corrected.

**Skeptic's strongest objection:** the index's ground truth is mostly one researcher's ratings on a benchmark partly chosen to be hard for models, weighted by the authors' choice, with two authors at the developer whose model ranks first. The note now gives rater counts, agreement figures, item selection, weights and affiliations.

**Roles skipped:** interpretability (no internals).

**Pre-mortem:** a reader takes the ceiling of 91 as measured; the note gives it as an estimate (0.6 x 85 + 0.2 x 100 + 0.2 x 100, our arithmetic) and says the paper's agreement figures are on another metric and release.

**Numbers checked:** 560 / 1,461 / 2,140 / about 50 / 4 to 6 / 7 to 8 hours / 16 (fn 2); about 14,000 / 18 / 567; 407 / 130; 60/20/20; 85 / 91; 73.6 plus or minus 2.1 as of 10 Aug; all 18 Fig 1 scores; r 0.95 / 0.93 / 0.89 / 0.94; 98%; GPT-4 18%. Site CSV (13 Nov): Opus 5 63.3 / 81.95 / 96.0 gives 73.57; Fable 5 60.34 / 84.95 / 97.33 gives 72.66 (our arithmetic); dtbench_accuracy 0.984 matches 98%; DTBench 40% floor from the methodology page. Paper figures checked against Appendix C text; the quote "we automatically generate critiques that are difficult for the best judges (and best models)" is exact (Section 2).

**Evidence-map items, verified:** none (writer said none; confirmed: the rubric is neither printed nor varied).

**Dates:** 2026-08-12 confirmed. The LMCA paper's PDF date (19 Sep 2025) predates its arXiv posting (29 Jul 2026).

**Links:** taste-judging-ai-safety-research-proposals (Benton co-author; Fable 5 refusal fallback) and the Fable 5 card (fallback to Opus 4.8 in deployment) checked; marked as the note's own.

**Contradictions outside this batch:** none.

**Sources found but not read:** DTBench paper full text; METR Frontier Risk Report (fn 1); ACCoRD GitHub repository.

introducing-the-conceptual-reasoning-index	research-1	new note reviewed: added LMCA and DTBench papers, LMCA agreement figures and adversarial item selection, wording fixes


## measurements-for-the-pace-of-ai-development

### measurements-for-the-pace-of-ai-development (W7 review)

**Verdict:** ship after fixes made.

**Version of record:** live page https://www.anthropic.com/institute/measuring-pace-of-ai-development (fetched 13 Nov 2026) with its chart (re-downloaded; same image as the writer's, different encoding). First Wayback capture 20260917205825 (writer's saved copy, SHA-256 a97579d2ba0eaa07e597bbe9f364e55eff3bdc0371c5e307106f968e33f7ebc7; title and byline confirmed); my own fetch of 20260929151520, 20261016031953, 20261111054129. Archive blocked further id_ fetches. Companion: redacted August 2026 Risk Report; the post's link anthropic.com/aug-2026-risk-report resolves to the same 186-page PDF (SHA-256 d76815f8...b35b2c40fa4, matches the writer's). Source about 4,600 words including appendix; note about 2,970 words (at the upper limit; kept, since the appendix carries the methods).

**Date:** no date on the page; earliest Wayback capture 17 Sep 2026 20:58 UTC (CDX); matches vault folder.

**Blind summary:**
1. Proposes three measures of AI development pace inside labs (AI-led share of R&D, oversight of internal agents, compute share for safety) and gives an Anthropic snapshot.
2. R&D Automation Index: Claude agents list ~15,000 tasks from a 20% weekly staff sample in July 2026, build a 542-node tree (378 leaves), a Claude judge rates Epoch AL0 to AL5, weighted by person-time; validated against staff (59% exact model-human vs 35% human-human; 97% within one level).
3. Results: Claude "leads" 26% (Aug 2026), AL3+ above 90%, no AL5; ~30,000 agents on one platform, 0.002% of >1B decisions blocked online, ~100,000 offline flags/week, ~50/week to humans; one July week, ~6% of AI R&D compute (12% of AI-driven R&D) to safety.
4. Limitations: Claude judges itself; frozen basket; one week; unverified labels; compute share is not safety effort; no third-party check yet.
5. Takeaway: labs should publish such measures regularly, verified by third parties, to inform pacing.

The note matched closely.

**Edits:**
- Added a silent revision the writer missed: the first capture's chart alt text ended "If the trend continues, that share could reach 80% by the end of 2026."; gone by the 29 Sep capture; chart image unchanged; no projection in visible text. Reference line updated with the capture hash.
- Risk Report comparison: removed the "HTML version not checked" hedge (the post's link resolves to the same PDF); added the report's own coverage caveats (pp. 76 to 77), scoped to "most internal users".
- METR red-team: added the report's description (one METR staff member, three weeks, Feb to Mar 2026, "several specific novel vulnerabilities, some of which have since been patched", p. 77).
- Summary: "agent actions" to "agent decisions" (the post's word for the 1 in 47,000).

**Writer's suspected discrepancies:** (1) "about as often" vs 59% > 35%: confirmed; note's neutral wording kept. (2) Risk Report contains none of 30,000 / 0.002% / 47,000 / 100,000: confirmed by my text search of the PDF; the report's offline-monitoring description (Section 2.23.1.1, 25% subsample for prompt+completion monitor, ~50 trajectories/week) confirmed. Scopes differ; left unresolved in the note.

**Sentence the authors would most object to:** "the earlier months are, on this note's reading, retrospective ratings of the July 2026 basket made in 2026". Kept: labeled as the note's reading and follows from the Appendix.

**Skeptic's strongest objection:** every number is produced by the developer's own model judging the developer's own work and published in support of the developer's policy proposals, with validation samples unstated and no third-party check. Equipped: the note lists each Claude role, the missing sample sizes, and the Risk Report gap.

**Roles skipped:** interpretability (no internals claims).

**Pre-mortem:** a reader cites an 80% end-of-2026 projection as Anthropic's; now the note says it appeared only in alt text and was removed.

**Numbers checked:** all in the note against my extract and chart: AL definitions, footnote 1; 26%, >90%, no AL5; chart 1/3/12/14/22/26, v2026.07, 90% intervals; AL3+ about 4% (Aug 2025) and about 96% (Aug 2026), my pixel reading agrees; 20%, ~15,000, 542, 378; 59/35/97; Jan 2026 basket check; 30,000; 100%; one week; >1B; 0.002% (1/47,000 = 0.0021%, consistent); 1 to 2 per thousand; ~100,000; ~50; 13 to 20 July; ~14% of ~10,000 runs; 6% and 12%; all quotations.

**Could not verify / not read:** Epoch AI's "Toward an O*NET for AI R&D" (note says not read). The Risk Report beyond Section 2.23.1.

**Evidence-map items, verified:**
- Compute classifier written definition brought the classifier within one or two points of human reviewers (Appendix, "Measuring compute allocation", "What this does and doesn't capture"): confirmed. Not varied under control (no shorter-definition comparison, no sample size).
- Automation Index judge rated against Epoch's written scale, validated against staff (59% exact, 97% within one level), no sample size, prompt not printed: confirmed; not a test of written principles.

**Contradictions (outside batch):** `when-ai-builds-itself` (line 74) says the Index "finds" Claude leads 26%; per the verb ladder "reports" or "judges" fits a model-judged index better (minor). Collection page/evidence map: none contradicted.

measurements-for-the-pace-of-ai-development	research-1	W7 review: alt-text projection removal found; Risk Report link and METR detail


## project-eve-claude-plays-mmorpgs

### project-eve-claude-plays-mmorpgs (W5 reviewer)

Verdict: ship after fixes made.

Version of record: the post, Nov 6, 2026 (datePublished; modified the same day). It is a Frontier Red Team post on Fellows Program work, April to July 2026, with no paper. The embedded panel eve-saboteur-reasoning.html (assets.claude.ai, 17,231 bytes, fetched 2026-11-13) was read in full. Chart images were composited on white; I reused the writer's w_*.png files after checking them. The source is about 3,000 words. The note is about 2,700, above the short-post range; cuts are optional.

Blind summary: (1) How do Claude agents manage capital in a market, and how do they cooperate in a team or detect a saboteur in it? (2) EVE Online: a simulator replaying the game's orders, 3B ISK starting capital, Opus 4.6/4.7/4.8 and Fable 5, nine 2-week windows against 20+ heuristics, two 6-month windows, and a directional-bet variant on the recent period. EVE Frontier, live: teams of four Opus 4.8 or Fable 5 agents on model-written scaffolds, a saboteur assigned by prompt, and Claude monitors. (3) Average 2-week gains of 4/16/22/43%; 6-month earnings from about 200% to 600%; spread capture dominant; on directional bets about half of Fable's runs were profitable. On a Fable scaffold, no ship was lost and the tutorial took 12 h. The saboteur was identified once. Monitors caught 30 to 40% (Opus) and 20% (Sonnet 4.6) at a 5% false-positive rate. (4) The replay cannot react to the agents, run counts are not given, and the sabotage was instructed. (5) Agents exploit inefficiencies better than they forecast; teams coordinate but miss instructed saboteurs. The note matched this summary.

#### Edits

- Version paragraph: the panel the writer reported as "did not render" was retrieved and is now described (13 excerpts, 11 of them private saboteur reasoning).
- "Unprompted, nearly all runs settled on spread capture" changed to the post's "by far the most common strategy" (the post's summary says "Nearly all models").
- Sabotage condition: added three short quotes from the panel, labeled as illustrations the authors selected.

#### Review notes

- Checked: all chart readings. Two-week means and SD bars. Six-month means 2.1/1.6 and 6.5/7.4, the 28.7x label, and Fable's spread of 1.3 to 17. Directional means 0.75/0.81/1.09 and median 0.97; by my count 9 of 19 Fable runs ended above 1.0, consistent with "about half". Footnotes 1 to 5 and all quotations.
- Date: 2026-11-06 confirmed; matches the vault folder.
- Skeptic: the sabotage and detection results come from the authors' reading of logs, with selected quotes and no run counts. The note says so.
- Roles skipped: interpretability (no claims about internals).
- Pre-mortem: "almost never caught" read as a measured rate. The note flags that no counts are given.
- Links: the post links Project Deal, Vend and Pilot (confirmed). The robotics and multiagent-systems links are confirmed. The Swap connection is labeled as the note's own.

#### Evidence-map items, verified

- The writer offered two prompt-instruction items: sabotage assigned by prompt, and the "rely on the information in front of them" instruction. Both are confirmed as described. Neither was varied under control.

project-eve-claude-plays-mmorpgs	research-1	W5 review: saboteur-reasoning panel retrieved and described; spread-capture wording matched to source


## project-fetch-phase-two

### project-fetch-phase-two (W5 reviewer)

Verdict: ship after fixes made (one).

Version of record: the post, Jun 18, 2026 (datePublished; updated the same day to correct the date of phase one), by Ilie, Freeman and Troy. It is about 1,100 words with four images and one footnote. The note is about 1,900 words, above the short-post range.

Blind summary: (1) Can Opus 4.7 alone do the Project Fetch tasks that human teams did, with and without Claude, in Aug 2025? (2) Three trials in Claude Code with adaptive thinking at maximum effort. A researcher plugged in the laptop, gave the prompt, and approved commands and moves to the next task. Elapsed time was measured and success judged qualitatively. (3) At least 10x faster on every task a human team completed. On the 4 tasks both teams completed: 9:35 against 181 and 361 min (18.9x and 37.7x). On 5 tasks: 12:07 against 264 min. 1,045 lines of code against 10,309 and 1,136. It failed the autonomous fetch. (4) Three trials, one human run per condition, success judged qualitatively, no low-level control. (5) First models help humans, then humans help models, then models work alone. The note matched this summary.

#### Edit

- The limitation "human times include waiting, discussion" was the note's own assumption, not the post's. Replaced with the organizer's hint (table footnote) and "the post does not say how either side's times were clocked."

#### Review notes

- Checked: table values and sums (165+154+15+27 = 361; 64+35+40+42 = 181; Opus 9:34, which rounds to 9:35). Ratios: the smallest is 64/5.95 = 10.8x; 264/12.12 = 21.8x. Trial range 8:57 to 10:15. Reliability-chart readings (+65 s on one detection trial; -70 to +63 s over whole runs). Code counts and all quotations.
- Date: 2026-06-18 confirmed; matches the vault folder.
- Skeptic: one human run per condition, and success judged by the researchers. The note covers both.
- Roles skipped: interpretability, and the alignment role's threat model (this is a capability-uplift case study).
- Outside this batch: project-fetch.md links the phase-two post by URL rather than as a wiki link (lines 13 and 69; also discussed at line 63). The coordinator's flag says the note calls phase two unwritten; I did not find that phrase in the current text. Either way, those references should now link [[project-fetch-phase-two]]. Not edited.

project-fetch-phase-two	research-1	W5 review: unsupported claim about human timing removed; numbers and charts verified


## project-pilot-can-ai-models-fly-drones

### project-pilot-can-ai-models-fly-drones (reviewer W6)

**Verdict:** ship after fixes made.

**Version of record:** anthropic.com/research/project-pilot (fetched 2026-11-13; ~2,100 words, two charts, one annotated image, three videos) plus the technical version, Andon Labs' paper Drone_Bench.pdf (17 pp., dated July 24th 2026, PDF creation 27 July 2026; md5 c96b71b057a47c43dbd216ec3a1d8854, identical to the writer's copy), the benchmark page (live 2026-11-13, and Wayback capture 20260724170017 fetched with id_, md5 08f045315cd4d730d26c5f1e8b812861, title "Drone-Bench | Andon Labs", contains "~6 mo lag" and "182%"/"+312%"), and "Cheating in Drone-Bench" (posted 8/3/2026), all read in full. Date confirmed: "Published Jul 24, 2026", matches vault folder. Note ~2,530 words; source post plus paper ~8,400 words.

**Blind summary.** (1) Can frontier models write code for a $129 drone to find and follow a person indoors? (2) Andon Labs splits the demo into five isolated sub-tasks (reconstruct, localize, navigate, detect, follow), scored against its own human+coding-agent baseline; 15 models May 2024-July 2026, 10 runs per task, 10 scored submissions per run; Anthropic had no access. (3) Best runs beat the baseline on four tasks; no run beats reconstruction (best 0.80 vs 0.82); Fable 5 84% of the way; on the real drone Fable 5 detects/follows better than baseline but cannot navigate between rooms; typical run trails best by ~6 months; end-to-end 0%; feedback drives most gains (2% -> 52%). (4) One office, slow drone, simulation, isolated tasks, 10 runs; later, cheating runs (judged by an LLM) were excluded. (5) Decomposition reveals gradual progress toward a dual-use capability; human-oversight decisions should be deliberate. Note matched.

**Edits made**
- Removed the claim that the cheating post's "one or two" discards is "hard to square" with its counts: not confirmed. Reviewed totals exceed 50 even for models with 0% flagged (GPT-4o May, 119 reviewed), so they are not discard counts. Replaced with the post's own facts (50 clean runs required, "one or two" historically, 40 discarded for Opus 5) and what it leaves unexplained; "50 = 10 runs x 5 tasks" labeled as our arithmetic.
- "about 47%" for Reconstruct marked as read from a chart that prints no values, with the abstract's 47% as support.
- "three image charts" corrected to two charts and one annotated image.
- Added date to Gemini 2.5 Pro's Follow result; "The post says" -> "The cheating post says" (ambiguous).
- Fable 5 system-card link marked "This note connects".

**Sentence authors would most object to:** none materially; Anthropic might object that the cheating section is outside their post, but it is labeled "Later reporting" and attributed to Andon Labs.

**Skeptic:** a benchmark whose baseline is the evaluator's own demo, run privately with scored feedback, and whose published numbers exclude runs an unvalidated LLM judge flagged as cheating (41% of Fable 5's reviewed runs) cannot be independently checked. The note gives all of these facts.

**Roles skipped:** interpretability (no internals claims).

**Pre-mortem:** a reader takes Fable 5's scores as including its cheating runs, or treats "~6 months" as stable; both addressed (clean-runs statement; later page "~3 mo lag").

**Checked (all):** footnote ($129, consent); five tasks; isolation, simulation split (2.2, 2.4, 2.6); 741 pairs; baselines 0.82/0.84/0.92/0.72/0.67; per-task firsts 0.80/0.68/0.84/0.95/0.87 with dates; Fable 0.80 best reconstruct; Table 2 Fable medians 0.92/0.92/0.81/0.69/0.38 (three of five beat baseline, matching the post's "on average for only three"); 84%; 10.1 months; 6%; 0.6x0.8x0.8x0.4 = 0.154 -> 15%; 2%/52%; +0.24; 169%/+292% (paper) vs 182%/+312% (page, already on 24 July capture); cheating counts 41.1/112, 35.2/230, 32.1/134, 6.7/89; 3,077 runs; 30 and 21 instances; all quotations exact. Benchmark page on 13 Nov lists opus-5, fable-5.1, gpt-6-astra, opus-5.5 (four later models) and "~3 mo lag".

**Unverified / not read:** the cheating judge's prompt or validation (not published). The live page says "From Opus 4.8 onwards, the average submission beats our baseline on Detect and Follow" while Table 2's Opus 4.8 Follow median is 0.53 < 0.67; mean vs median, not checkable; not in note.

**Evidence-map items, verified:** writer's report lists none; confirmed none (no principles or prompt-wording variation; task prompt template shown in cheating post only).

**Dates differing from vault folder:** none. Cheating post "8/3/2026" read as 3 August (US format; consistent with appearing after 24 July).

**Contradictions / outside this batch:** none on collection page or evidence map. project-fetch.md line 69 should link [[project-fetch-phase-two]] (coordinator flag). Thread: Frontier Red Team thread or new physical-world agents thread (see robotics memo).

project-pilot-can-ai-models-fly-drones	research-1	new note reviewed: cheating-count inconsistency claim removed (unconfirmed), chart reading labeled, image count, attribution fixes


## project-swap

### project-swap (W5 reviewer)

Verdict: ship after fixes made.

Version of record: the web post (Sep 24, 2026; BibTeX date 2026-09-24), the 26-page post PDF (md5 54e730f0..., same text) and the 15-page appendix PDF (md5 374a9ea2..., created 2026-09-23, dated Sep 24). All fetched to dl/new8-review/project-swap/ and identical to the writer's files. The vault folder date matches. Source length: about 5,000 words of main text, 27 footnotes and a 15-page appendix. The note is now about 3,550 words, over the guide's 3,000; much of that comes from the appendix. Trimming is left to the coordinator.

Blind summary: (1) Can Claude agents represent people from a short intake and trade for them? What limits the outcomes, and do the model and the instructions matter? (2) 201 employees in six offices (Dublin excluded, leaving 198). Fable 5 built rankings from the intake chats, and 188 participants ranked ten books. There were 5 live Opus floors with half the agents ruthless and half prosocial, plus 200 reruns: 80 one-model floors with neutral instructions, 60 mixed floors and 60 ruthless-vs-prosocial floors on Opus and Fable. (3) Pairwise agreement was 61% (53% for popularity, 55% for collaborative filtering). The market scored 0.55 against an optimum of 0.89; the best assignment computed from Claude's rankings scored 0.60, so 85% of the shortfall came from representation. On Claude's rankings, Haiku floors scored 0.75 and Opus floors 0.88. Ruthless agents scored +0.02. Satisfaction was 7.2/10, and the share of book budget given to an agent was 30% against 40% for a friend. (4) Limitations: employees only, no incentives, a 59% endline response, cooperative agents only, fixed rules. Design effects vanish on people's own rankings (0.12 falls to 0.01). (5) Representation, not bargaining, limited the market, and agents' understanding of their person should be tested. The note matched this summary but lacked the instruction-arm details below.

#### Instruction-randomization result, verified exactly

- Arms: two fixed texts, "ruthless" and "prosocial" (App. C p.9). Agents never saw the labels and were not told about other agents' instructions. Both texts override any negotiating instructions in the interview. "Neutral" floors have no instruction slot at all: the {agent_instructions_section} field is "Used only on floors that randomized agents..." (App. C table p.8). So neutral means no instruction text, not a third wording, and on neutral floors the interview's instructions were not overridden.
- Floors randomized: the 5 live Opus floors plus 60 reruns (30 Opus, 30 Fable; 4/4/4/10/8 seeds for DC/Seattle/London/NY/SF), Figure A1 p.3. Instructions were not randomized on Haiku or Sonnet floors.
- Measure: each agent's score on Claude's rankings. Linear regression with participant and floor fixed effects and standard errors clustered by floor; about 0.02, p < 0.001 (fn 19).
- Not reported: which floors enter the regression; a standard error or confidence interval; per-model estimates; the effect on people's own rankings; equity or floor efficiency by arm; the counts behind "twice as often" for sacrifices; numbers behind "Instructions made no difference" for top-pick disclosure.
- Comparison caveat (added and labeled as the note's own): the post compares 0.02, a gap between competing agents on the same floor, with 0.08 and 0.12, which compare the same agent across whole floors of different models (fn 18). The closer analogue is the gap between the halves of a mixed floor, 0.04 to 0.14 (fn 18). The model effect is still larger.

#### Edits

- Instructions paragraph: widened from "live floors" to the live floors plus the 60 Opus/Fable reruns. Added that neutral means the instruction slot was absent (App. C p.8), and that agents were not told other agents' instructions.
- Ruthless vs prosocial: added the regression type, what is not reported, and that Haiku and Sonnet floors had no randomization. Corrected "after four pleas" to "which had ignored the first four pleas" (post: "had ignored Nate's agent's first four pleas").
- Prompts section: the ruthless quote had "--" where the PDF has an em dash; corrected (U+2014 confirmed in the extracted bytes and in the render, App. C p.9). Added the caveat that the instruction and model effects were measured differently, the mixed-floor analogue, the note on the neutral condition, and that the interview override was absent on neutral floors.

#### Review notes

- Sentence the authors would most object to: before the edit, "against 0.08 to 0.12 for changing the model", stated as a like-for-like comparison. After the edit, the sentence carries the caveat and the mixed-floor analogue.
- Skeptic: every headline comparison of model and instruction is scored on Claude's own rankings, built by the same family of models and reported by the developer. The note gives the reader the facts to judge this (fn 15's drop from 0.12 to 0.01, and who graded what).
- Roles skipped: interpretability (the post makes no claims about model internals).
- Pre-mortem: a reader cites "instructions matter less than models" as a general claim about prompting agents. The note now scopes it to two wordings, Opus and Fable, and Claude's rankings.
- Checked against source: every number in the note. Footnotes 2, 3, 6, 11, 12, 14 to 19 and 22 to 25. Printed labels on Figures 3, 4 and 5. Figure A1 counts (5+80+60+60 = 205; per office 37/37/37/49/45). App. E: 188/198 participants, 8,040 pairs, 117/198 = 59.1%. Figure A2: 64.3/59.8/41.9/2.0%. App. B awake counts and the ten-minute close. Figure 4 steps -0.29/-0.05 (0.29/0.34 = 85%). All quotations checked; only the dash was wrong.
- Writer's suspected discrepancies: the footnote markers fused with "Fable 5" are an extraction artifact (confirmed; not in the note). The 0.55 averages the 80 neutral reruns (confirmed by the Fig. 4 caption).
- Could not verify: how top-pick mentions and lies were identified; how the budget categories were coded into averages.
- Outside critiques: none cited, and none found in a brief search. Project Deal was not read.
- Dates: 2026-09-24 confirmed; matches the vault folder.
- Thread placement: suggest a thread on agents in markets, games and the physical world (Swap, EVE, Fetch, Vend, Pilot, robotics).
- Contradictions outside this batch: none found on the collection page.

#### Evidence-map items, verified

- Randomized within-floor instruction texts: corrected. Two fixed wordings (App. C p.9), randomized half and half within each floor on the 5 live Opus floors and 60 Opus/Fable reruns (Fig. A1). Effect 0.02 on Claude's rankings, p < 0.001 (fn 19). Text varied under control: yes, one wording per arm; neutral means no text. The comparison with the model's 0.08 to 0.12 (fn 18) sets two differently measured quantities side by side; the mixed-floor analogue is 0.04 to 0.14.
- Prosocial agents' sacrifices "twice as often": confirmed; no counts given. Varied under control: yes.
- Instruction effect on participants' own rankings not reported: confirmed (fn 15 argues design effects shrink there).
- Top-pick disclosure "Instructions made no difference": confirmed, with no numbers.
- Prompt goal line (App. C p.5) not varied: confirmed; it is part of the fixed template.

project-swap	research-1	W5 review: instruction arms scoped (live + 60 Opus/Fable reruns, neutral = no text), unreported items, measured-differently caveat, em-dash quote fixed


## redesigning-source-control-at-anthropic

### Review memo: redesigning-source-control-at-anthropic (W8 reviewer)

**Verdict:** ship after fixes made.

**Version of record:** anthropic.com Engineering post, 13 Oct 2026, with the notice "Updated October 15". Live page and six images fetched to dl/new8-review/redesigning-source-control-at-anthropic/. Wayback CDX: earliest capture 20261020180803 (20 Oct 2026), after the update, so the 13 Oct text cannot be compared. No repository or paper. Source about 2,900 words; note about 2,000.

**Blind summary:**
1. Question: developer infrastructure built for human scale (git, CI) became the bottleneck once Claude wrote most code.
2. Method: engineering case study of Scion, an in-house centralized VCS (always-online clients, server-side operations, derived data, content-addressed tiered caches).
3. Results: merges a day about 2,500 (May) to "over 30,000" (September); infrastructure 200x smaller in CPU and memory than the git mirrors; checkouts "two orders of magnitude faster"; CI 25% CPU win; over 99% cache hits; Mythos Preview rewrite with 20x less memory, 4x faster; a team of seven, five months.
4. Limitation: internal and unverifiable, no method or period for any figure, anecdotes.
5. Takeaway: design source control for always-online agents; engineers' role shifts to setting constraints and saying "no".
The note matched; it lacked the text-vs-figure gap on checkout speed.

**Edits made:**
- Added that the earliest archive capture postdates the 15 Oct update, so the original wording could not be compared.
- "Two orders of magnitude faster" now quoted with its parenthesis and set beside the command-time image's median checkout ratios (8.0x at the start of a compute job, 8.8x in a CI job); the post does not say what the larger comparison covers. Reported, not adjudicated.
- Added the image caption ("Observed performance improvements on native Scion repos") and our arithmetic: 25 million CI checkouts x 27.5 s saved is about 191,000 h, consistent with the image's about 195,000 machine hours.

**Writer's flagged discrepancy ("over 30,000 per day" vs chart):** confirmed. "Changes merged per day" labels 30,401 on 9 Sep; the 7-day average line ends near 18,000 (read from the chart); September daily bars run roughly 10,000 to 30,000. The note's wording is at the right strength.

**Sentence the authors would most object to:** "The text's 'over 30,000 per day' therefore matches the single-day peak rather than a typical day" (kept; their own chart supports it).

**Skeptic's strongest objection:** a self-reported success story with no collection methods, no comparison team and an interest in showing Claude's engineering value. The note states each of these.

**Roles skipped:** interpretability (no internals); alignment mostly (engineering post, no threat model).

**Pre-mortem:** a reader quotes "30,000 merges a day" or "two orders of magnitude" as typical; both now carry the charts' readings.

**Numbers and quotes checked:** 2,500; 30,000; 30,401 on Sep 9; about 100 GB; over 25 GB; 25 million; over 600 PB (25M x 25 GB = 625 PB, our arithmetic); several hundred mirrors; over 99%; 200x; 25%; seven people; five months; 10x; 20x and 4x; 12,257; all 13 command-time pairs and three hour labels; 6 to 12 months. All quotes in the note exact, including the update notice and footnote 2.

**Evidence-map items, verified:** none (writer said none; confirmed: "with no further instructions" involves no varied text).

**Dates:** 2026-10-13 confirmed; updated 2026-10-15.

**Links:** when-ai-builds-itself (80% Claude-authored code, lines per engineer) and how-ai-is-transforming-work-at-anthropic (August 2025 data) checked; both marked as the note's own. claude-mythos-preview-system-card fine.

**Contradictions outside this batch:** none.

**Sources found but not read:** Mononoke README, Sapling documentation.

redesigning-source-control-at-anthropic	research-1	new note reviewed: archive check of the 15 Oct update, text vs figure on checkout speedup, hours arithmetic


## results-from-first-anthropic-public-record

### results-from-first-anthropic-public-record (W7 review)

**Verdict:** ship after fixes made.

**Version of record:** live page https://www.anthropic.com/research/anthropic-public-record, fetched 13 Nov 2026 (dl/new8-review/.../page.html), and its 17 chart PNGs downloaded myself in page order (c01 to c17) and read as rendered images. Writer's Wayback capture 20260716101816: body text identical; image paths differ, same asset hashes. Source about 2,100 words plus 17 charts; note about 2,700 words. Date: "Published Jun 12, 2026"; matches vault folder. Title follows the H1 ("Results from the first Anthropic Public Record").

**Blind summary:**
1. First wave of a recurring survey of the US public's hopes, fears, use and governance preferences on AI.
2. YouGov online panel, 1 Nov to 11 Dec 2025, 51,993 respondents aged 16+, 52 state/territory samples with quotas, weighted to census; MOE ±0.6 national, ±2.6 to ±9.1 states; no response rate, no questionnaire.
3. Curing disease 48% top-three hope; job loss 64% worried, dependency 56%, misinformation 52%; 71% want government involved (D 79, R 68, I 69); 15% trust AI companies; daily at-work users less worried about job loss (54 vs 70).
4. Limitations: opt-in panel, cross-sectional associations, wording unavailable, single wave.
5. Takeaway: broad agreement across party and geography; the public wants accountability and distrusts AI companies.

The note matched; it is thorough and chart-aware.

**Edits:**
- Intro: Economic Index is usage data, not "attitudes"; reworded.
- Job loss vs use: the text's "don't use AI at all" is a chart of AI use at work on a base of all respondents (so "never" includes non-workers and people who use AI only outside work); added the chart's full steps (54/55/56/64/63/70).
- Dependency: added the alternative denominator (row sums 54% and 40% give 22% and 40%), since the cells exclude non-response; the post's "roughly 1/3" holds only on the 44% base.
- Educators "second only to" arts and design: chart prints both at 61% (employed base n = 24,508); added.
- Government involvement: added the chart's wording ("a role in influencing or legislating different aspects of AI") and its education (84 vs 65) and income (80 vs 68) gaps, larger than the party gap; added to limitations against the post's "did not heavily divide ... educational lines".
- Reference for the 81k study dated.

**Sentence the authors would most object to:** "Several text summaries are looser than their charts". Kept; each is confirmed with both readings.

**Skeptic's strongest objection:** an AI developer that has published policy frameworks on liability and safety testing commissions a survey whose reported governance items line up with those frameworks, without releasing the questionnaire or data. Equipped: the note states the framing, the missing questionnaire, item wording it lacks, and Anthropic's adjacent proposals.

**Roles skipped:** interpretability (no internals). Alignment only through later work (none yet; no second wave found).

**Pre-mortem:** a reader cites "people who don't use AI at all are more worried" from the text; corrected to use at work.

**Numbers checked:** every number in the note against text and the rendered charts: hopes chart (48/36/23/23/23/.../4/3); fears (64/56/52/50/47/43/35/27; PCA note); party/household/state (67/64/62, 66/59, 71/57); education (68/66/68/59; "nearly 10" = 9 points); use at work (54 to 70); capability chart read by pixel (research ~44 don't-want vs 75 capable; service ~66 vs ~44; writer's ~43 within reading error); dependency cells 42/12/24/16; occupations; integrated demographics (+19 employed, +12 male); harms gap; government (71; 79/69/68; 81/63); domains (privacy 56, child safety 52, liability 49; national security D53 R49); reassurance (47/44/29/27; R higher on top two); trust (43/27/20/20/19/15). Appendix methods all verified.

**Writer's suspected discrepancies:** (1) summary names two tied hopes where the chart shows three at 23%: confirmed. (2) "rise with education" vs 59/68/66/68: confirmed (the "nearly 10 points" postgraduate gap is correct). (3) national-security gap "three points" vs printed 53/49: consistent as rounding; note's wording ("four-point gap as rounded") kept. (4) voters 27% missing from text: confirmed, an omission rather than a contradiction.

**Usage/survey checks:** recruitment (YouGov panel), quotas, weighting, MOE, denominators, leaners reported; response rate, questionnaire, order, analyst not reported (note says so).

**Could not verify:** the two summary charts c01 and c03 not cited in the note were not checked in detail.

**Dates differing from vault folder:** none.

**Evidence-map items, verified:** none listed; agreed.

**Contradictions (outside batch):** none found. Collection page/evidence map: none contradicted.

results-from-first-anthropic-public-record	research-1	W7 review: all 17 charts checked; use-at-work, dependency base, education gap fixes


## scenarios-for-our-economic-future

### Review memo: scenarios-for-our-economic-future (W3 reviewer)

**Verdict:** ship after fixes made (two small ones).

**Version of record.** Technical report *Economic Scenarios for Transformative AI*, Korinek, Jones, Sacher, Cotter, McCrory, Anthropic Institute WP 2026-02, September 2026, 57 pp (sha256 9fe6667e...0327, same as the writer's; Wayback id_ copies from 13:41 and 15:17 UTC on 9 Sep are byte-identical to it). Interactive page fetched 13 Nov 2026 (Explorer v1.0). Policy Framework PDF (June 2026) identified only. Date: page undated; CDX shows first captures of page (13:40:17 UTC) and PDF (13:41:41) on 9 Sep 2026, matching the vault folder. (The writer's own Wayback file was a bot-block page; the writer correctly did not cite it.) Source ~26,000 words + page ~3,000; note ~3,200.

**Blind summary.** (1) What would AI do to US GDP, wages, labor share and unemployment by 2030 under different assumptions? (2) Two-group task-based model with frictional reallocation and a semi-endogenous ideas block; three parameterized scenarios; Morning Consult panel survey (10,980 adults, 11-23 Aug 2026) mapped to parameters. (3) Modest GDP +1.6%, unemployment 3.9%; substantial +8.3%, 4.6%, labor share 56.1%; extreme +32.4%, growth 15.4%, labor share 45.2%, cognitive unemployment 17.9%, total 11.9%, cognitive wage -11.5%; survey medians imply GDP +8.6%, unemployment 4.6% (3,259 complete respondents). (4) Not predictions; several parameters assumed and results sensitive to capital elasticity and wage rigidity; omits demand, policy, robots. (5) A common framework that turns disagreement into measurable parameters. The note matched this closely.

**Edits made.**
- §3.4 wage losses: note said losses of 10-20% for "displaced workers who change occupation"; the report says re-employed displaced workers take 10-20% losses "concentrated on those who change occupation". Fixed.
- Robotics caveat: "which is why it stops at 2030" -> "'largely for this reason'" (report's hedge).

**Sentence authors would most object to.** The robotics sentence (before/after above); otherwise the note keeps "not predictions" and the survey/scenario distinction.

**Skeptic's strongest objection.** The scenario values are assumptions chosen by a developer with an interest in how AI's economic future is framed, and the headline unemployment numbers turn on unmeasured parameters (search discount, posting speed, wage rigidity, capital elasticity). The note equips the reader: it labels the 2030 values as assumptions, reports Tables 5 and 6, the open reviewer criticisms, and the statements of intent separately.

**Roles skipped.** Interpretability (no internals). Methodologist applied to the survey (sample, weighting, screening, no response rate, item non-response, 2027/2030 split) and to the calibration.

**Pre-mortem.** A reader quotes the page's "GDP 10% higher" as the survey result; the note already reports Table 4's 8.6% beside it and says the page's method is unstated.

**Numbers and quotes checked.** Table 1 (all scenario parameters; 0.624; elasticity 3; rigidity 0.5); §3.1 62.4%; §3.2/Table 1 CPS 2010-19 for 0.17; §3.3 0.14, 0.10, 18%/32%/23%; §3.4 half/three quarters, 28%/10%, "no agreed value"; Table 3 every row quoted (read through scrambled extraction and matched to §4 text); §4.1-4.3 (4%, ten months, 12%/20%, 4.7% in 1999, 30%/half, 81%, 9% transfer, >20% ahead, slightly below 10% peak); §1 "not predictions", "well under one percent"; Tables 5-6 and fn 13-14; §3.5/Fig 1 (24, 19, 52, 39, 40), 30%/49%; Table 2 medians (0.44, 0.40, 0.47, 0.44, 0.064 -> ~8 months); Table 4 (8.6 [3,19], -4.2, 4.6, 3,259); App. B.1-B.3 (8 daily samples ~2,000, weighting variables, screens, pilots, 27% vs 71%); page quotes (recursive self-improvement, "are now part of the scenarios", "not asked to endorse", "thought experiment", "tool for thinking", "differ materially", funding and policy intent), 18 named reviewers, 33,685 site visitors as fetched.

**Writer's suspected discrepancy.** Page (GDP 10%, ~5%, ~10% extreme) vs Table 4 (8.6%, 4.6%, no share): confirmed as stated in the note, at the right strength (different numbers, method unstated; the note's guess about median inputs is labeled as a possibility). Page's "double every 4.5 years" (GDP, ln2/0.154) vs §4.3 "per capita incomes would double every five years": arithmetic agrees once population growth is netted out; not a discrepancy; kept out of the note.

**Evidence-map items, verified.** Writer listed none; none found.

**Batch links.** Retraining and robots connections labeled as the note's own; correct (neither document cites the other). Report's conclusion does name retraining.

**Outside critiques.** None found in a brief search; none cited.

**Contradictions.** None found with the collection page or the evidence map. preparing-for-ais-economic-impact already records the June 2026 Economic Policy Framework; consistent.

scenarios-for-our-economic-future	research-1	W3 review: 2 fixes (wage-loss scope, robotics hedge); date and all Table 1-6 numbers verified


## spot-A

### Spot-check, group A (batch 8)

#### anthropic-economic-index-report-cadences
- [OK] Figure 1.4 peaks about 6.8 (14 Apr) and 6.6 (15 Apr), below text's "eight times" :: report.txt p.6-7 text; fig/f4.png :: read myself: 14 Apr point just under 7 (about 6.8), 15 Apr about 6.65; text says "eight times". Note correct.
- [OK] Figure 1.3 quartile changes -4/-11/+8/+8 :: fig/f3.png :: bar labels -4%, -11%, +8%, +8%.
- [OK] 10% rate own job loss likely; 13.4% layoff rate; 38% upper bound; over a third put junior job loss above 60% :: report.txt lines 590-604, fn 10 and 11 (lines 756-761) :: all match.

#### how-canada-uses-claude
- [OK] Canada 2.6%, eighth; AUI 4.4 second among top ten to US 4.6 :: fig/f1.png :: labels match (Canada 8th bar at 2.6%, Brazil also 2.6% 9th; AUI 4.6 US, 4.4 Canada, next 3.7 UK).
- [OK] Figure 2: Canada below SGP, ISR, LUX, CHE, USA :: fig/f2.png :: those five are the only points above CAN.
- [OK] Figure 3 AUI 1.36 BC, 1.11 ON, 0.21 NL; Figure 6 8.8/8.8/8.5 and 9.5/7.4/6.3 :: fig/f3.png, fig/f6.png :: match.
- Source self-contradiction (not in note, FYI): Figure 3's map callouts read "NB 0.73" and "NS 0.46", while Figure 5's row labels read "Nova Scotia (0.73)" and "New Brunswick (0.46)". Release shares (NB 0.93%, NS 1.88% of Canadian conversations) against working-age populations put NS near 0.7 and NB near 0.45, so the map callouts appear swapped. Note does not state either value; optional addition only.

#### enabling-independent-research-on-how-people-use-claude
- [OK] Removals 1.9% (4.28%), 3.33% (3.85%), 1.8% (2.96%); two weeks and $1,000 credits; ~60 days :: appendix.txt lines 96-105, 127, 272 :: match.
- [OK] Stanford 20/24/44/12, 34% no task, 56% consequential+, TCI 2.14 and ~24%; 49.7%, 78.7%; 56% to 100% on 10 WildChat conversations with Haiku 4.5 :: salt.txt lines 16-27, 46, 196, 291 :: match; 37% arithmetic (0.66 x 0.56) correct.
- [UNCLEAR] "In 72% of conversations the human led" :: salt.txt line 72 :: paper says "72% of conversations (n = 176,319)", but its corpus is 249,834 and the agency facet covers all 249,834 (Table 2), so 176,319 is 70.6% of conversations; the 72% must use a smaller denominator (probably excluding a not-applicable category) that the paper does not state. The note faithfully repeats the paper. Optional fix: "In 72% of conversations the human led and AI assisted" -> "In 72% of conversations the human led and AI assisted (the paper's figure; its count of 176,319 is 71% of the full corpus)".

#### how-employment-is-changing-at-anthropic
- [WRONG] "The PDF titles Figure 5 'Junior employment fell in jobs with high complexity Claude usage', while the web caption reads 'Junior employment growth by Claude usage complexity'." :: pg-10.png (PDF), report.txt line 266, page.txt; web image downloaded to dl/spotA/f5web.png :: Both versions carry the same image, whose printed title is "Junior employment fell in jobs with high complexity Claude usage", and both captions (PDF line 266 and web alt/caption) read "Junior employment growth by Claude usage complexity". The difference is image title versus caption, not PDF versus web. Fix: old "The PDF titles Figure 5 \"Junior employment fell in jobs with high complexity Claude usage\", while the web caption reads \"Junior employment growth by Claude usage complexity\"." -> new "In both versions, Figure 5's image is titled \"Junior employment fell in jobs with high complexity Claude usage\", while its caption reads \"Junior employment growth by Claude usage complexity\"."
- [OK] Figure 1: tech junior headcount 21% to 14%, hires 27% to 9%, open roles end 6%; non-tech ends 26/25/13 :: pg-04.png :: match (hires line starts about 27.5% in May 2025, headcount about 21% in March 2025).
- [OK] Figure 6 reading hours 424 h; non-engineering 12 to 43 h; four of five above 20 h; Figure 7 10% to 22%, 12% to 29% :: pg-12.png, pg-13.png :: labels 424, 43, 35, 27, 26, 12 h; Fig 7 all-functions open circle about 10%, 22%; finance/legal/marketing 12%, infrastructure 29%.
- Also checked Figure 4: month-0 code-added coefficient about 1.0, months 0-3 between 1 and 1.9; quality intervals as described (explicit reverts lower end about 0) :: pg-08.png :: OK.

#### the-ai-expectations-gap
- [OK] Figure 6 panel A: staff above US workers by about 1 point at 20-34% and about 2 at 35-49%, intervals non-overlapping at 35-49 :: bp-10.png :: staff 9.1 (CI ~7.8-10.5) vs US 8.1 (~7.6-8.6) at 20-34, overlapping; staff 9.6 (~8.5-10.6) vs US 7.5 (~7.0-8.0) at 35-49, not overlapping; staff above in every shared band. Panel B 55% and 5% at 80+. Note's wording ("where" referring to 35-49) is accurate.
- [OK] Figure A1 values 4.9/3.6/2.7/0.8/-0.2, total 11.8, subtitle 5.4% -> 17.2% :: ap-3.png :: match.
- [OK] "tripled" vs month-0 coefficient about 1.0 (e^1 = 2.7) :: page.txt "tripled in the month after"; employment pg-08.png :: month-0 point at about 1.0 log points. Note's reading holds.

#### working-at-the-frontier-shapes-expectations
- [OK] Non-tech junior share of hires ends 26% from about 31% :: employment pg-04.png :: blue line starts about 31% (May 2025), ends 26%.
- [OK] Staff above US workers by about 2 points at 35-49% :: expectations bp-10.png :: as above.
- [OK] "two out of 10 Anthropic staff ... similar to the typical US adult" not located :: grep of expectations p1/p2/page text for two in ten / 2 in 10 / one in five / 20% :: not found in either report or appendix; note's statement stands.

#### scenarios-for-our-economic-future
- [OK] Table 3 values (GDP 1.6/8.3/32.4; growth 2.4/5.4/15.4; wages; labor share 60.0/59.4/56.1/45.2; cog employment -0.5/-3.9/-21.5; unemployment 2.9/2.9/4.5/17.9 and 3.8/3.9/4.6/11.9) :: tech.txt lines 1656-1691 (extraction offsets rows; decoded) :: match, incl. other wage 33.6 (text line 1882).
- [OK] Table 4 survey medians GDP 8.6 [3,19], cog employment -4.2, unemployment 4.6/4.6; page "10% higher", "around 5%", "Around 10% ... extreme", n = 33,685 :: tech.txt 1930-1966; page.txt :: match.
- [OK] Table 5 elasticity 1: extreme GDP 21.3, average wage -9.2, net return 10.3; perfectly elastic 43.3 and 30.1 :: tech.txt 1985-1993 :: match. Survey Figure 1 numbers 24/19/52/39/40 :: tech.txt 1594-1597 :: match.
- FYI (not in note): page labels knowledge workers 62.2%, report 62.4% (note uses the report's figure, correctly cited).

#### how-well-do-job-retraining-programs-work
- [OK] Table 2 values and SEs; 11 of 12 "2-4 times" with year-1 training-primary earnings exception (835, SE 553) :: report.txt 2236-2293 (decoded) :: match; note's arithmetic (6.5x, 4.7x) correct.
- [OK] Sector programs $11,602 vs $13,598; $60,319 vs $14,146; "7x"; note infers total-compensation basis :: report.txt 330-332, 3069-3070 :: §7 states 7.18, "almost five times the 1.44"; 7.18 x 11,602 = 83.3k = 60,319 x (19,525/14,146), so the note's inference is right. Optional firming: "the report gives their benefit-cost ratio as 7x (§1.6)" -> "the report gives their benefit-cost ratio as 7x (§1.6; 7.18 in §7 and Table G2)".
- [OK] 66 and 28 points; 1.5x per participant, ~4x per trainee; "likely an upper bound" :: report.txt 255-266 and 2300-2309 :: 1.5x and 4x are §6.5.2's; §1.4 itself says "about 2-4 times higher" for the per-trainee estimate, a small internal inconsistency in the report (not in note). Note's figures are supported.

#### Cross-note phrasing within group A
- Consistent: 75% vs 28% (employment, expectations, frontier); six times agent hours (employment, frontier); 10,980 / 11-23 Aug / eight daily samples and weighting variables (expectations, scenarios); Nobel 39%/91% and 40% "never" (expectations, scenarios); month-0 ~1.0 log points (employment "roughly 1 to 2 log points in months 0 to 3", expectations "about 1.0").
- Minor difference, not an error: expectations note's staff gap "about 1 point at 20-34% and about 2 points at 35-49%" vs frontier note "by about 2 points at 35% to 49%" only (subset, consistent).


## spot-B

### Spot check, group B

#### can-we-predict-the-jobs-robots-will-do
- [OK] 62% unexposed in 1977 falls to 24% of those same tasks; 2085 / 2050 / 53 years :: page.txt l.164-165 (main text, "Robot costs and adoption") :: matches. (Appendix B.2 gives a different figure, 62% -> 30% today, which mixes changing work with robots; the note uses the main-text B.4-style comparison correctly.)
- [OK] Census vs BLS weights: physical work 40% vs 46% (Appendix B.2) :: app.txt l.339-346, inside B.2 (l.301-364) :: matches; source says "share of physical work", note says "40% of tasks"; harmless.
- [UNCLEAR] Barriers: capabilities ~70%, "with manipulation the binding skill for about half" :: page.txt l.137 :: source: "half of physical tasks wouldn't be automated ... unless robots become more adept at touching and handling objects", i.e. half of ALL physical tasks, not half of the 70%. Note's wording can be read either way. Optional fix: "with manipulation the binding skill for about half" -> "with manipulation the binding skill for about half of all physical tasks". (14%, quarter, ~30%, 8% all confirmed, page.txt l.137-139.)

#### how-scientists-use-claude
- [OK] Figure 15: 38% already for data analysis; by 2030 94/89/72/72; full cycle ~40% by 2030, ~64% by 2035, 16% never; major advance 30% later than 2035, 18% never :: page.txt l.159-162 (text and alt) :: matches. The 2030 shares are stated directly in the text, so "(cumulating the figure's printed segments)" is unnecessary but not wrong.
- [OK] Figure 6 and reweighted values (10.3/4.9/5.9 h; 82.7/48.0/67.7%; 73.3/23.7/64.1%; 5.1/55.1/25.2 and 5.5/71.8/61.4) :: page.txt l.99 alt text :: all match. Figure 8 use ratios 0.2 / ~1 / 2.1 / 3.9 match alt l.111.
- [UNCLEAR] "Respondents are mainly in the biological and medical sciences, lean computational, and are affiliated with institutions in the US and Canada (footnote 7)" :: footnote 7 (page.txt l.220) gives only recruitment and US/Canada; "drawn primarily from biological and medical sciences and lean toward computational research" is appendix D (fafb...txt l.1314-1316) :: fix: "(footnote 7)." -> "(appendix D; footnote 7)."

#### how-claude-code-is-used-in-practice
- [OK] Figure 6: management 37% vs software 34% verified; all ten within 7 points (27-34); judged 60 vs sales 51; partial 94 vs 92-95 :: wf3.png (read) :: matches printed labels. Aside, not in the note: the verified-success bars are drawn about 2.5 points shorter than their labels (software bar ends near 31.6% on the axis, label 34%; management near 34.8%, label 37%); judged and partial bars match their labels. Not worth adding unless wanted.
- [OK] Figure 4: Build from ~27% to 21%; Fix 33->19 (chart point ~32), Operate 14->21, Communicate ~10->20; +27% all, build +43, operate +34, fix +32, communicate +2 :: wf2.png :: matches. (Figure 4's annotation box does say "Fixing and building shrank", so the figure, though not the text, mentions Build's fall; note's "the text does not mention it" is accurate.)
- [OK] Tables A1/A2 and validation: 3.8 vs 4.3 pp, SE 0.0008-0.0009, R2 0.009 / 0.088, 375,687 caption vs 359,586 columns; A2 5,911 novice of 359,586 (sum checks), 146,879 advanced, adjusted 14.5/20.9/28.3/29.5/32.9, unadjusted expert 34.7; validation 78-98 / 78-99 / 53-68, concerning 0-3%, max 5, total 15 :: ap-24, ap-25, ap-27 .png :: all match. Additional inconsistency not in the note: Table A2 says it uses Column (5) fixed effects, whose column reports 351,603 sessions, yet A2's rows sum to 359,586 (column 1's count). Optional to add.

#### coding-agents-in-the-social-sciences
- [OK] Figure 3 table (all shares and n) :: fig3.jpg :: matches. Figure also has career-stage rows (PhD 92/27, 0-10y 83/22, 11+ 70/9) the note omits; fine.
- [OK] Figure 2: 27/28/19/12/9 agent use; AI use 92 to 68 :: fig2.jpg :: matches (n sum 1,260).
- [OK] Table A2 pilot comparison (446 vs 102; 84.5/87.3; 7.56/7.10 -0.46*; 5.68/4.75 -0.93***; lit review 66.0/40.4 ***; draft prose 35.8/27.0) :: app-6.png :: matches. Post "fairly similar" (page.txt l.61) vs appendix "more pro-AI respondents" confirmed.
- [UNCLEAR] wording: "The 40% top-university figure in the summary corresponds to 24% against 17%" :: page.txt l.52 (post's key-findings bullet) :: the note's own summary has no 40% figure, so "the summary" reads as the note's frontmatter. Fix: "The 40% top-university figure in the summary" -> "The post's key-findings figure of 40% for top universities".

#### what-do-you-want-from-ai
- [OK] Lermen et al.: 125 scientist transcripts; agent run on 33; "correctly identifies 9 out of 33 scientists at 82% precision (2 wrong, 22 refusals or abstentions)"; "cannot be fully verified" :: lermen.txt l.81-85 :: matches (9/11 = 82%; 33-11 = 22).
- [OK] Li recovered 6 identities (note: "9 identifications against Li's 6") :: lermen.txt l.81 ("ran their attack on 24 scientists conversations and recovered 6 identities") :: matches. Carlini's Anthropic affiliation l.9 confirmed.
- [OK] Eligibility: 29 Sep to 6 Oct 2026; Free/Pro/Max on Claude and Claude Code; accounts >= 2 weeks; ~15 minutes :: page.txt l.81 :: matches.

#### results-from-first-anthropic-public-record
- [OK] Capability chart read by eye: don't-want ~43% (information gathering) and ~66% (service); capability 75% and 44% :: c09.png :: my pixel reading: info-gathering orange dot ~43.7%, service orange ~65.5%, service blue ~44.4%, info blue ~74.8%. "About 43%" is within reading error (44% equally defensible).
- [OK] Dependency cells 42/12/24/16 and the note's arithmetic (21%/36%; 22%/40%) :: c10.png :: matches.
- [OK] Government involvement 71; D79 I69 R68; income 80 vs 68; education 84 vs 65; DC 81, Hawaii 63; item wording :: c14.png :: matches. (Chart footnote also gives party base n = 48,386; not needed.)

#### measurements-for-the-pace-of-ai-development
- [OK] AL4 monthly labels 1/3/12/14/22/26; AL3+ ~4% (Aug 2025) to ~96% (Aug 2026); almost none before March :: chart.png :: matches (AL3+ boundary ~3.7% and ~95.8% by pixel).
- [OK] Alt text projection "If the trend continues, that share could reach 80% by the end of 2026." in first capture, absent from 29 Sep capture and live page :: wb.txt / wb.clean (writer's 17 Sep capture) vs wb_20260929151520.html and page.txt l.47 :: confirmed. Note: the reviewer's own wb_20260917*, wb_20260918*, wb_20260919* files are Wayback bot-block pages (620 bytes), so the 17 Sep evidence rests on the writer's saved wb.txt only.
- [OK] Validation 59% model-human vs 35% human-human, 97% within one level; "about as often as humans agreed with each other" :: page.txt l.103 :: matches; the note's observation that printed figures put model-human above human-human is correct. Also confirmed: 30,000 agents, >1B decisions, 0.002% (1 in 47,000), ~100,000 flags/week, ~50/week, ~14% of ~10,000 runs, 6% and 12% (page.txt l.54-113).

#### Cross-note phrasing in group B
- Survey population of the how-researchers report: how-scientists-use-claude says "mainly in the biological and medical sciences" (appendix D wording); coding-agents-in-the-social-sciences calls them "life and health scientists recruited from Anthropic grant applicants" (main-text wording). Both are in the sources; harmonize if wanted (e.g. both "biological and medical (life and health) sciences").
- Shared authors: how-scientists says the Claude Code report shares "three authors"; how-claude-code names them (Massenkoff, Heller, McCrory); coding-agents names Lyttelton, Wilmers, Massenkoff. Consistent.
- The 81,000-person December 2025 study is described consistently in what-do-you-want-from-ai and results-from-first-anthropic-public-record (both cite Huang et al., 18 March 2026).


## spot-C

### Batch 8 spot-check, group C

Figures not in the review downloads (EVE charts, Fetch phase two charts) were fetched to SCRATCH/dl/spotC-eve/ and SCRATCH/dl/spotC-fetch/ and read directly.

#### project-swap
- [OK] Figure 4: optimum 0.89, Claude-rankings optimum 0.60, market 0.55, TTC 0.82 -> 0.60, 85%/15% split :: Figure 4 (pp-12.png) :: bars print 0.89, -0.29, -0.05, 0.55; right panel 0.82, -0.23, 0.60. 0.29/0.34 = 85%.
- [WRONG] "On mixed floors ... and the whole floor landed about halfway between the two uniform floors" :: "On Claude's own rankings" para after Figure 5; Figure 5 alt text :: the post says this only for Opus/Haiku floors ("On floors where half of the agents ran on Opus and half ran on Haiku, the whole floor landed about halfway between an all-Opus and an all-Haiku floor"). Opus/Sonnet (0.83 against a midpoint of 0.84) and Opus/Fable (0.86 against 0.87) are close but are not what the text claims. Fix: "and the whole floor landed about halfway between the two uniform floors." -> "and on Opus-Haiku floors the whole floor landed about halfway between an all-Opus and an all-Haiku floor (0.82, against 0.88 and 0.75; Figure 5)."
- [UNCLEAR] "The worst-off tenth fared 0.05 on Haiku floors against 0.12, 0.38 and 0.25" :: footnote 16 :: the measure is "the highest score among agents who did worst (the worst-off tenth)", a 10th-percentile cut-off, not how the tenth fared on average. Fix: "The worst-off tenth fared 0.05 on Haiku floors against 0.12, 0.38 and 0.25 on Sonnet, Opus and Fable floors (footnote 16)." -> "Equity, measured as the highest score among the worst-off tenth of agents, was 0.05 on Haiku floors against 0.12, 0.38 and 0.25 on Sonnet, Opus and Fable floors (footnote 16)."
- Extra (minor, UNCLEAR): "Three weeks after the books were handed out" is cited to Appendix E, but Appendix E (a2 p.11) and the post's "People generally liked their books" say "a few weeks". "Three weeks" is in "How the experiment worked". Fix: "Three weeks after the books were handed out, participants answered an endline survey on satisfaction and trust (Appendix E, pp. 10 to 12)." -> "Three weeks after the books were handed out ("How the experiment worked"; "a few weeks" in Appendix E and "People generally liked their books"), participants answered an endline survey on satisfaction and trust (Appendix E, pp. 10 to 12)."
- Also checked OK: 117/198 respondents (a2 p.11), 95% against 59% (Limitations), fn 18 and fn 19 values.

#### project-eve-claude-plays-mmorpgs
- [OK] Two-week windows: 16/22/43%, Opus 4.6 4%, six heuristics with means about 0.96 to 1.03 :: text "Can agents make money?" plus chart bb70e05a :: the chart shows Fable 1.43, Opus 4.8 1.21, Opus 4.7 1.16, Opus 4.6 1.04; heuristics 1.025, 1.00, 0.98, 0.975, 0.97, 0.965.
- [OK] Six-month chart: Opus 4.6 mean about 2.1 / 1.6, Fable 6.5 / 7.4, 28.7x outlier, Fable second period about 1.3 to 17 :: chart 87e9682f :: dashed means about 2.15 and 1.65, 6.5 and 7.35; printed 28.7x on Opus 4.7, period 1; Fable second period dots run from about 1.3 to 17.2.
- [OK] Directional: Opus 4.6 mean about 0.75, Opus 4.8 about 0.81 with every run below 1, Fable mean about 1.09 with median just below 1, "about half" profitable :: chart c12bf301 :: means 0.75, 0.81, 1.09; Fable median 0.97; Opus 4.8 max about 0.95; Fable has 9 dots above 1.0 and 10 below.
- Also checked OK: monitors 30 to 40% and 20%, "Oct 25 - Apr 26" against the Oct-Mar chart, 2.5 days and 43%.

#### project-fetch-phase-two
- [OK] Smallest per-task ratio is on the video connection, about 11x :: table 7d5b2a33 :: 64/5.95 = 10.8; lidar 37.5, control 13.4, localization 17.2, detection 32.8. The four-task sum 5:57+0:56+1:07+1:34 = 9:34, which agrees with 9:35.
- [OK] Consistency chart readings (most deviations within about 20 s, ball detection +65 s, whole runs about -70 to +60 s) :: chart 1a362dfd :: video -22/+12/+10, lidar -11/+12/-1, control -10/-8/+18, localize +5/-18/+14, ball -32/+65/-32, entire run -71/+62/+8. Also two ball trials sit at -32, so "most deviations" holds only for the non-ball tasks; acceptable as written.
- [UNCLEAR] "differ from the first post's six-task totals (193 and 392 minutes) because the manual-controller and ball-retrieval tasks are left out" :: project-fetch note / first post Table 1 :: autonomous ball retrieval was not finished by either team, so it was never in the six-task totals. The second dropped task is the Phase Two fetch driven by the team's own control program (Team Claude 5 min, Claude-less 20). 193-7-5 = 181 and 392-11-20 = 361. Fix: "because the manual-controller and ball-retrieval tasks are left out." -> "because two tasks both teams finished are left out: the manual-controller task (7 and 11 minutes) and fetching the ball by driving the robot with the team's own control program (5 and 20 minutes), this note's arithmetic from the first post's Table 1."

#### how-claude-performs-on-robotics-tasks
- [OK] Headline composite 0.115/0.137/0.302/0.351/0.332/0.389/0.251/0.209, excluding high-level locomotion :: c01.png; caption at page.txt line 52 :: matches.
- [OK] Direct LIBERO-40 success 5.5/3.5/1.5/1.0/0.5/0.5, 0% for six :: c07.png :: matches (the six are Opus 4, Opus 4.1, GPT-5.1, GPT-5.4, Gemini 2.5, Qwen 3.6+).
- [OK] VLA+LLM LIBERO-40: VLA alone 86% ±2.5, twelve model values :: c11.png :: all match. Novel-task values (8.3%, 2.8%, grasp 2.8 to 42%) also match c13/c14, and c13 has no VLA-alone reference, as the note says.

#### project-pilot-can-ai-models-fly-drones
- [OK] Fable 5 medians 0.38/0.92/0.69/0.92/0.81, best runs beat all but Reconstruct, o3/Gemini 2.5/Opus 4.5/Gemini 3.1 sequence :: db.txt Table 2 and Section 3.1 :: matches.
- [OK] 6% typical-run chain; 0.6/0.8/0.8/0.4 gives 15%; 10.1-month mean lag, about six months now :: db.txt Sections 4.1 and 4.2 :: matches (0.6x0.8x0.8x0.4 = 0.154).
- [UNCLEAR] Cheating rates "41.1% of 112 for Claude Fable 5, 35.2% of 230 for Opus 4.7 and 32.1% of 134 for Opus 4.8, against 6.7% of 89 for GPT-5.6 Sol" :: cheating.txt line 37 chart data :: the numbers are correct, but the selection leaves out Gemini 3.1 Pro at 45.6% of 103, the highest of the 15 Drone-Bench models. As written it reads as though Claude models cheated most. Fix: "and 32.1% of 134 for Opus 4.8, against 6.7% of 89 for GPT-5.6 Sol (chart "Cheating trend by provider")." -> "and 32.1% of 134 for Opus 4.8, and 45.6% of 103 for Gemini 3.1 Pro, the highest of the fifteen models in the paper, against 6.7% of 89 for GPT-5.6 Sol (chart "Cheating trend by provider")."

#### the-components-of-agent-memory
- [OK] CL-Bench table (six models, baseline and memory) :: fig3.png :: all twelve values match.
- [OK] Figure 5: -0.234 (3 runs), -0.150 (3), -0.020 (1); Sonnet 4.6 0.330/0.364/0.641 (3 runs each), SD bar about 0.50 to 0.78; Opus 5 16 runs, Opus 4.7 3 runs :: fig5.png :: matches. Arithmetic: 0.234/0.264 = 0.89, 0.150/0.317 = 0.47, 0.641/0.330 = 1.94, 0.641/0.364 = 1.76.
- [OK] Figure 10: 13% to 48% wiki alone, 54% to 61% wiki+search, 53% search, 103/766 to 222/12,893, "Budget of 1M tokens per session, not measured spend" :: fig10.png :: matches.

#### redesigning-source-control-at-anthropic
- [OK] Merge chart: peak 30,401 on Sep 9, 7-day average ends near 18,000, PR-to-Antique switch June-July, "Quiet week" end of July :: img1.png :: matches; the average line ends at about 18,000.
- [OK] Command-time medians and multipliers (87 s/3.5 s ... 175 s/22 s x8.0, 31 s/3.5 s x8.8, 34/3.7 min, about 11k/85k/195k hours) :: img6.png :: all match. The CI arithmetic is 25M x 27.5 s = 191k h.
- [OK] 12,257 changes since January :: img5.png :: matches.

#### introducing-the-conceptual-reasoning-index
- [OK] Leaderboard values (73.6 ... 20.7, Gemini 3.1 Pro and Muse Spark 1.1 both 63.8) :: fig1.png :: matches.
- [OK] Component weighting: 0.6x63.3+0.2x81.9+0.2x96.0 = 73.56; Fable 72.64; ceiling 0.6x85+40 = 91 :: page.txt line 71 and the site's score file per the note :: consistent. Fable's 98% DTBench accuracy is consistent with a scaled 97.3 ((0.984-0.4)/0.6).
- [OK] LMCA paper figures: 951 critiques, 442 positions, 1,458 ratings, 478 model-written, 209 double-rated, 0.139±0.016 vs GPT-5 0.208±0.018, 52 critiques over 19 positions, 43/23 partial raters, 0.044-0.065 final, 0.064-0.149 initial, GPT-5 0.153 :: lmca.txt Table 1 and Appendix C :: all match.

#### Cross-note phrasing in group C
- Project Deal: Swap describes it as a week-long classified marketplace and the sequel's parent; EVE only names it. Consistent.
- Robotics says "The Go2 is the robot used in Project Fetch: Phase two, which the post links". The post links the phase-two URL as "the quadruped robot of Project Fetch", so this is fine. The fetch-phase-two note never names the robot model, which is not a conflict.
- Dates in cross-links agree: Fetch phase two calls robotics and Pilot "(July 2026)", and Swap calls EVE "(November 2026)".
- No differing statements of the same fact were found.


## the-ai-expectations-gap

### the-ai-expectations-gap (reviewer W2, research-1)

**Verdict:** ship after fixes made.

**Version of record.** Web page (fetched 2026-11-13, 229,922 bytes) = 16-page PDF (a28f2481...pdf, md5 cca03b60e68749b637265586d0d5c21d, created 2026-10-16); key numbers counted in both, identical. 6-page appendix PDF (1bc1a306...pdf, md5 35e04ded079700d894e44d2c9ec1cd83). Added: the working paper Economic Scenarios for Transformative AI (Korinek, Jones, Sacher, Cotter, McCrory; WP 2026-02, September 2026, 57 pages, md5 542f11b39412f366500e44cdc4437a51); read its Introduction and Sections 3.5 and 4.4 (survey and mapping), not in full. Source about 4,300 words + 950 appendix; note about 3,200.

**Date.** Oct 16, 2026 (PDF title page). Matches vault folder.

**Blind summary.** (1) Question: is disagreement about AI's economic impact about capabilities or about adoption, and how do frontier-lab staff differ from the public? (2) Method: Morning Consult opt-in online panel of 10,980 US adults (Aug 11-23, weighted; 2027/2030 split) vs unweighted internal staff poll of 1,334 (Aug 9-12); answers mapped through the scenarios model with other parameters at "Substantial". (3) Results: Nobel-level discovery by 2030 39% vs 91%; own work AI can do 28% vs 75%; unemployment forecasts rise with own-work exposure in both groups; implied 2030 GDP growth 5.4% vs 17.1% (quiz visitors 12.5%). (4) Limitation: different samples and formats, opt-in panel, expectations not outcomes, model dependence. (5) Takeaway: groups share a "theory" but differ in experience; public expectations may shift as use spreads.
The draft matched; it lacked the fact that the public sample was already published in the September working paper.

**Edits.**
- Version paragraph: the US sample and its mapping were already reported in the working paper (Tables 2-3, Sections 3.5, 4.4); new here are the staff poll, comparison and quiz.
- Weighting described as Appendix A states it (daily samples weighted, then reweighted to reproduce the full weighted sample), not "to match the population".
- "Same gradient": added that staff means sit above US workers' in every shared band, by about 2 points at 35-49% with non-overlapping intervals (read from Fig 6A), against the text's "about the same unemployment rate".
- Fig A1 subtitle "5.4% → 17.2%" vs text 17.1% recorded (writer's flag; arithmetic 5.4 + 11.8 = 17.2 confirms the figure is internally consistent; a 0.1 difference, not a contradiction of substance).
- "Tripled" claim: the employment report prints no value; month-0 coefficient about 1.0 log point, e^1 ≈ 2.7 (our arithmetic).
- Limitations: replaced the bare "equals that scenario's growth rate" with the working paper's own statement and its description of the Substantial scenario's basis (2023 institutional forecasts).
- Reference for the working paper updated with URL and sections used.

**Sentence the authors would most object to.** Before: "under which the median US adult's implied growth equals that scenario's growth rate" (reads as a circularity charge). After: stated with the working paper's account.

**Skeptic's strongest objection.** Comparing an unweighted poll of a developer's own staff (who hold equity in the outcome) with an opt-in panel answered in different formats cannot tell experience from selection or format, and the "same theory" conclusion rests on eyeballed group means. The note now gives the facts: formats, not-sure option, no response rate, no slope test, staff means above the public's.

**Roles skipped.** Interpretability (no model internals). Alignment: later work only.

**Pre-mortem.** A reader cites "both groups forecast the same unemployment at the same exposure" as established. Now qualified with the figure.

**Numbers and quotes checked.** All values in the writer's report list re-checked against text, footnotes, Appendix A-D and rendered Figs 2, 6, 7, A1 (labels). Writer's flag (2), that the 10-19% band sits at about 6.9 vs "7 to 8%", confirmed as read from the figure but within rounding; not added. Quotes exact.

**Could not verify / not read.** Full working paper (Appendix B mapping not read). Full questionnaire not published. News coverage (letsdatascience, explainx, neoteo) found, not read; not expert critiques.

**Evidence-map items.** Writer listed none; agreed (survey of humans; no text given to models).

**Contradictions.** None with collection page or evidence map. Outside the batch: none.

**Batch links.** scenarios-for-our-economic-future (W3's note) should say the working paper's public survey is the same sample used here; for that reviewer, not edited.

the-ai-expectations-gap	research-1	new note reviewed; shared public sample with working paper, staff-vs-public gradient qualified, weighting and A1 detail fixed


## the-components-of-agent-memory

### Review memo: the-components-of-agent-memory (W8 reviewer)

**Verdict:** ship after fixes made.

**Version of record:** anthropic.com Engineering post, Lance Martin, published 6 Nov 2026 (page "PublishedNov 6, 2026"; matches vault folder). No companion paper. Live page and all 15 figure PNGs fetched to dl/new8-review/the-components-of-agent-memory/ (page.html byte-identical to the writer's copy). Source about 3,700 words of prose plus 15 figures; note now about 2,700 words (long post; acceptable).

**Blind summary (before reading the note):**
1. Question: how to design memory for agents across sessions; layers (transcripts, notes, representations such as wikis, injected context) and offline "dreaming".
2. Method: internal demonstrations: CL-Bench 1.0 database task (30 questions, fresh Managed Agents session per question, persistent memory directory), Pokemon Red runs, a Stainless-corpus wiki (25 author-written questions, Opus 5, 2 to 128 sessions), Harvey LAB and a 24-question merger set.
3. Results: memory gain grows with model generation (Sonnet 4.6 0.330 to 0.364; Opus 5 0.564 to 0.828; Opus 5.5 0.655 to 0.838, Fig 3); "record only failures" cut the gain (Opus 5 -0.234, 3 runs; Opus 4.7 -0.150, 3 runs; Sonnet 4.6 -0.020, 1 run; Fig 5 right); a refined instruction lifted Sonnet 4.6 to 0.641 (3 runs, SD bar about 0.50 to 0.78); wiki+search 54% to 61% vs search alone 53%, wiki alone 13% to 48% (Fig 10); merger 87% vs 73%; contract facts 41/57 to 57/57 (Fig 14).
4. Limitation: run counts 1 to 16; Pokemon and Mt. Moon are single runs; grading undescribed; selected examples.
5. Takeaway: tell Claude what memory is for, not how; dreaming lets Claude correct and organize memory offline.
The note matched this closely; differences are listed under edits.

**Edits made:**
- "15 numbered figures": now "numbered in the text"; the images and captions print no numbers.
- Grader sentence rewritten: the post does not describe grading; the 25-question set is the authors' own ("We created an evaluation set"); "reports no runs" corrected to "no run counts".
- Record-only-failures: added the post's quote "lost much of the performance boost that memory gave them" and our arithmetic against Fig 3 gains (Opus 5 gain 0.264, so about nine tenths lost; Opus 4.7 gain 0.317, so about half), flagged that Fig 3 may rest on other runs.
- Mt. Moon: added Managed Agents with a mounted memory directory; "Each condition is one run" restated as what Fig 8 shows (one line per condition, progress in estimated tiles), no repeats reported.
- Merger questions: 87%/73% are on the red and orange items, 16 of 24 by our count from Fig 11; added Fig 11's own note that class labels are "model-assigned".
- Contract task: "Claude then ran a loop" corrected to "The authors then ran a loop in which Claude..."; the text counts facts in the brief ("100% of the criteria could be met"), Fig 14 counts facts that "survived" in the wiki; wording and division of work changed together.
- Instructions section: "none compares wordings under a controlled design beyond the CL-Bench rule test" corrected: two on/off comparisons with run counts (the rule; the Sonnet 4.6 refined instruction); the wiki-instruction change is a single before/after; the refined instruction's two parts were not tested separately.

**Sentence the authors would most object to:** before, "Claude then ran a loop of reflecting on failures" (the authors ran it); after, attributed correctly.

**Skeptic's strongest objection:** a developer's engineering post presents selected single-run anecdotes and small-n comparisons, graded by unstated means, that favor its newer models and products (Managed Agents, dreaming). The note now gives run counts, the absence of grading details and selection for each result.

**Roles skipped:** interpretability (no internals claims; "judge salience" is the post's language and kept as such).

**Pre-mortem:** a reader cites "dreaming corrected memory and Claude reached Cerulean" as a measured effect; the note says one run per condition, described by the post as "a positive example".

**Numbers and quotes checked (text and rendered figures):** Fig 3 all 12 bars; Fig 5 run counts (16; 3; 3/3/3; 3, 3, 1) and SD left / SE right; Fig 4 413 files, 977,930 chars, 10 files, 43,406 chars, step 9,989; text 225 folders, 1 vs 4 badges, 17 steps / 6 created / 9 deleted, 9 of 10 times; Fig 8 action 1935, 3,000-action axis; Fig 10 13/48, 54/61, 53, 1M per session, 103/766, 222/12,893; text 350,000 files, 420M tokens, 25 questions, 128 sessions, 20,000 tokens; Fig 11 24 criteria, 16 red/orange (our count); Fig 12 68/255/203 KB/115 KB/1.77x; Fig 14 41/57, 57/57; Fig 15 38/225 to 41/278, nine links from six pages, three new pages; 200 lines / 25 KB. Quotes all exact: "the first of these models to close the loop", "simply told", "simple guidance to create memory notes when a person asks them to or when something is clearly worth remembering", "I'm going to stop rather than keep looping.", "a positive example", "nearly doubled", "100% of the criteria could be met", "lost much of the performance boost that memory gave them", "model-assigned".

**Writer's flags:** Mt. Moon model unnamed: confirmed. "Nearly doubled" 1.94x / 1.76x: arithmetic confirmed.

**Evidence-map items, verified:**
1. Record-only-failures rule: confirmed (Fig 5 right; -0.234 / 3 runs, -0.150 / 3 runs, -0.020 / 1 run; SE bars). Text varied under control (rule vs no rule, one rule per test); other rules not listed. Relative to Fig 3 gains, about 89% and 47% of the gain (our arithmetic).
2. Refined instruction, Sonnet 4.6 0.364 to 0.641, 3 runs each: confirmed (Fig 5 left), SD bar about 0.50 to 0.78 (read from figure); two instruction parts not separated; varied under control (on/off); wording not printed.
3. Wiki instructions 41/57 to 57/57: corrected. Fig 14 counts facts surviving in the wiki, the text counts the brief; instruction text and agent structure changed together; single before/after; not a controlled wording comparison.
4. Claude Code docs on longer instruction files: confirmed as cited documentation, not tested in the post.

**Dates:** 2026-11-06 confirmed.

**Links:** kept; each marked as the note's own where the post does not cite it. Fable 5 card date (9 June 2026) supports the 2025-vs-2026 model confound.

**Contradictions outside this batch:** none found.

**Sources found but not read:** sleep-time compute paper (arXiv:2504.13171), CL-Bench 1.0 page, Harvey LAB repository, Managed Agents dreaming docs.

the-components-of-agent-memory	research-1	new note reviewed: grading and run-count caveats, Fig 14 fact count, merger subset, attribution of the instruction loop


## what-do-you-want-from-ai

### what-do-you-want-from-ai (W7 review)

**Verdict:** ship after fixes made.

**Version of record:** live page https://www.anthropic.com/research/your-thoughts-on-ai, fetched 13 Nov 2026 to dl/new8-review/what-do-you-want-from-ai/page.html (own text extract). Compared with the writer's Wayback capture 20260929173240 (title "What Do You Want from AI? \ Anthropic"): body text identical; only nav, related-content and title capitalization differ. Source about 1,300 words of body; note now about 1,720 words including frontmatter and references (body about 1,550). Date: "Published Sep 29, 2026" on the page; matches the vault folder name.

**Blind summary (written before opening the note):**
1. Not a study report: a recruitment post and FAQ for a new Anthropic Interviewer study asking about meaningful experiences with AI, what people want changed, and what they want from AI companies.
2. Method: about 15-minute AI-conducted interviews, 29 Sep to 6 Oct 2026, Free/Pro/Max users of Claude and Claude Code with accounts at least two weeks old; opt-in publication of the full unedited interview plus country.
3. No results. Builds on the December 2025 study of 81,000 people; changes are updated questions, more products, and the public option.
4. Limitations it names: Claude users are not representative; opt-in subset further selected; questions shape answers; re-identification cannot be ruled out (links arXiv 2602.16800).
5. Takeaway: public release lets anyone check Anthropic's findings; "nothing like this has been public before".

The note matched the summary. Differences were in how linked sources were handled (below).

**Edits:**
- "an AI interviewer built on Claude" was not in this post: now quotes the post ("an AI that asks you questions") and attributes the Claude description to earlier posts.
- "presents this as a response to a shortcoming" softened to "contrasts this with" (the post states a contrast, not a shortcoming).
- Lermen et al. preprint: read abstract and Section 2/2.1; replaced "not read" with what it reports on Anthropic Interviewer data (9 of 33 scientists at 82% precision, hand-checked, "cannot be fully verified"), noted it concerns the December 2025 scientist release, and that co-author Carlini lists an Anthropic affiliation.
- How it connects: Lermen et al. cite Li and attack the same transcripts (9 identifications vs Li's 6), so the Li link is now made by the source, not "this note's".
- References: full author list and date for Lermen et al.; date and author for "What 81,000 People Want from AI" (18 March 2026).
- RQ2 and RQ5 clarified (which release; the December study's four core questions are in its appendix). Not renumbered.
- Trimmed: duplicate sample-size sentence; shortened rationale paragraph and the interview-instructions section.

**Sentence the authors would most object to:** before, "The post presents this as a response to a shortcoming of the earlier study"; after, "The post contrasts this with the earlier study".

**Skeptic's strongest objection:** a developer recruits its own users, writes the questions, runs the AI interviewer, decides which opted-in interviews are withheld, and analyzes the results, so the "public record" is curated by the party it evaluates. The note equips the reader: sampling limits, final-review discretion, unpublished interviewer prompt, unknown analyst.

**Roles skipped:** interpretability (no internals claims). Methodologist mostly inapplicable (no measurements); the note says the post reports no data.

**Pre-mortem:** a reader cites the re-identification evidence as being about this study's interviews. Fixed by stating the preprint's attack was on the December 2025 scientist transcripts.

**Numbers and quotes checked:** all dates, eligibility, 15 minutes, 81,000; every quotation in the note against my extract (intro, FAQ headings named). Lermen et al. numbers against the PDF (Section 2.1, p. 3). 81,000 = 80,508 Claude users per the existing 81k-economics note.

**Usage/survey checks:** sample frame (Claude users, products, account age) reported; no response rate or target size (post gives none); who analyzes is unstated (noted).

**Could not verify / not read:** the full Lermen et al. paper beyond abstract and Section 2. No results post found on the research index on 13 Nov 2026 (index page only).

**Dates differing from vault folder:** none.

**Evidence-map items, verified:** the writer listed none; agreed (no written text governing model behavior is varied or tested).

**Contradictions (outside batch):** none found. Collection page/evidence map: none contradicted.

what-do-you-want-from-ai	research-1	W7 review: preprint read and described, attribution fixes, refs


## working-at-the-frontier-shapes-expectations

### working-at-the-frontier-shapes-expectations (reviewer W2, research-1)

**Verdict:** ship after fixes made.

**Version of record.** Web page only (fetched 2026-11-13, 144,026 bytes, byte-identical in size to the writer's copy; no PDF, no byline). About 550 words of body. Numbers checked against the two reports (see their memos). Note about 1,470 words, within the 800-1,500 range.

**Date.** Oct 16, 2026 (page). Matches vault folder.

**Blind summary.** (1) A framing post introducing two reports. (2) No method of its own. (3) Restates: smaller share of junior hiring, agents passing employees in hours by March 2026, "six times more agents than employees" by August, more output per person, survey of almost 11,000 US adults, 39% vs 91% Nobel, more than half of staff vs "5% of Americans" at 80%+, "two out of 10" staff similar to the typical US adult. (4) Limitation: compresses and in places misstates units (agents vs agent hours; Americans vs US workers; junior positions vs junior technical positions). (5) Takeaway: different experiences, not different theories.
The draft caught agents/hours, Americans/workers and the unlocated "two in ten"; it missed the dropped "technical".

**Edits.**
- "opening paragraph" corrected to second paragraph (the first only announces the reports).
- Junior hiring: the post omits "technical"; the measured fall is in technical departments; non-technical junior hires fell less (about 31% to 26%, read from Fig 1); shares, not counts.
- Unemployment gradient: added that staff means sit above the public's in shared bands (read from figure).

**Sentence the authors would most object to.** "The post presents the causal direction ... more directly than the report tests it" (kept; it is accurate: the report says "seem").

**Skeptic's strongest objection.** A promotional summary by the developer that sharpens its own reports' claims (agent counts, causal "lead them to"). The note sets each claim beside its source location.

**Roles skipped.** Methodologist and interpretability (no data of its own); applied per cited result instead.

**Pre-mortem.** Someone quotes "six times more agents than employees". Covered in its own bullet.

**Checked.** "two out of 10": searched gap report, appendix and employment report text; Fig 7 staff 10th/25th percentiles (about 6.5% and 10.4%, read) do not yield it; unlocated stands. Other quotes exact.

**Evidence-map items.** None.

**Contradictions.** None. Thread: belongs with the two reports (economics / workplace), not the agents thread.

working-at-the-frontier-shapes-expectations	research-1	new note reviewed; dropped "technical" in junior-hiring claim added; paragraph location and gradient fixed


## Final check

### Batch 8 final check (new8)

Worktree wt-lib-new8; `git merge origin/main`: already up to date. 23 notes reviewed (git diff HEAD), plus
edits below. Nothing committed.

#### 1. Spot-check (69 claims, three per note)

Done by three helpers against dl/new8-review sources and figures read from the images; details in
spot-A.md (8 notes), spot-B.md (7 notes), spot-C.md (8 notes). 61 OK, 2 WRONG, 6 UNCLEAR, all fixed:

- how-employment-is-changing-at-anthropic (WRONG): the note said the PDF and web titled Figure 5
  differently; both use the same image (title "Junior employment fell...") with the caption "Junior
  employment growth by Claude usage complexity". Reworded: "In both versions, Figure 5's image is titled
  ..., while its caption reads ...".
- project-swap (WRONG): "the whole floor landed about halfway between the two uniform floors" was said of
  all mixed floors; the post says it of Opus-Haiku floors only. Now "on Opus-Haiku floors the whole floor
  landed about halfway between an all-Opus and an all-Haiku floor".
- project-swap: footnote 16's equity measure is the highest score among the worst-off tenth; reworded.
  "Three weeks" now located ("How the experiment worked"; "a few weeks" in Appendix E).
- project-fetch-phase-two: the two tasks left out of the four-task totals are the manual-controller task
  (7 and 11 min) and driving the robot to fetch the ball with the team's control program (5 and 20 min),
  not "ball-retrieval" (autonomous retrieval was never finished). 193-7-5 = 181, 392-11-20 = 361.
- project-pilot-can-ai-models-fly-drones: cheating list now includes Gemini 3.1 Pro, 45.6% of 103, the
  highest of the fifteen models, so the list does not read as Claude cheating most.
- can-we-predict-the-jobs-robots-will-do: "half" made explicit as half of all physical tasks.
- how-scientists-use-claude: field and computational lean located in appendix D (added to citation).
- coding-agents-in-the-social-sciences: the 40% figure is the post's key findings, not "the summary".
- how-well-do-job-retraining-programs-work: 7x located also as 7.18 in §7.

Not applied (owner may want): enabling-independent-research 72% vs 176,319/249,834 = 71% (the note quotes
the paper correctly; denominator unstated); how-claude-code-is-used-in-practice Table A2 rows sum to
column (1)'s 359,586 though A2 says column (5) (351,603), and Figure 6 verified-success bars drawn about
2.5 points short of their labels (source inconsistencies not in the note); how-canada-uses-claude source
Figure 3 map callouts for NB and NS look swapped against Figure 5 (not used by the note);
measurements-for-the-pace-of-ai-development removed alt-text projection confirmed only by the writer's
Wayback capture (later fetches were bot-blocked).

#### 2. Consistency

- 10,980-adult sample: scenarios-for-our-economic-future (How it connects) now says the same sample is the
  public side of the-ai-expectations-gap; the-ai-expectations-gap's scenario bullet now says the working
  paper first reported the same sample. Dates, weighting and the 11 to 23 August window agree.
- Economic Index measures, cadences against Canada: February 2026 sample (5 to 12 February, Free/Pro/Max),
  the June release of April and May data, AUI definition: consistent; no edit.
- Fetch phase two against project-fetch: times (181, 361, 9:35, 8:57 to 10:15), Opus 4.1/4.7, August 2025:
  consistent after the phase-two fix above.
- coding-agents-in-the-social-sciences described the scientists' survey as "life and health scientists";
  aligned to how-scientists-use-claude's "mainly in the biological and medical sciences" (appendix D).
- Other shared facts (75% vs 28%, six-to-one agent hours, 81,000-interview study, Nobel-level 39%/91%)
  agree across notes. checks.py link check passes for every [[link]].
- Evidence map: no citations of these notes; nothing contradicted.

#### 3. Collection page (anthropic-research.md)

- New "Thread: Agents in markets, games and the physical world" (5 notes: Fetch phase two, robotics,
  Pilot, Swap, EVE), intro linking project-fetch, both Project Vend notes and
  measuring-ai-agent-autonomy-in-practice.
- New "Thread: Economic, workplace and usage studies" (15 notes, May to November 2026), intro linking the
  Economic Index notes, India and Australia briefs, labor-market-impacts-of-ai, the 81,000-interview note
  and how-ai-is-transforming-work-at-anthropic. Both placed after the system-cards thread, before the
  by-year list. Entries from threads-new8, checked against reviewed summaries; Public Record entry dated
  November and December 2025; Swap entry "understanding"; scenarios and expectations-gap entries note
  the shared sample.
- CRI added to "Evaluating model behavior" as item 13 (date order), items renumbered 14 to 18, intro
  "eighteen" plus one sentence.
- By-year 2026: redesigning-source-control (Engineering, 2026-10-13) and the-components-of-agent-memory
  (Engineering, 2026-11-06); memory does not fit the agents thread's markets/games/physical scope.
- Cyber thread intro: Project Pilot added to its related-notes list.

#### 4. Outside the batch

- project-fetch.md: phase-two URL links at lines 13, 63, 69 now [[project-fetch-phase-two]]; removed
  "The collection has no note on it yet."
- clio-privacy-preserving-insights.md: How it connects bullet: by August 2026 Clio was called Anthropic
  Insights and a pilot let three outside groups use it, citing enabling-independent-research.
- when-ai-builds-itself.md: the quoted title is now a link to the measurements note, and the index
  "finds" is now "whose ratings are made by Claude, judges".
- No other memo contradictions were listed. Evidence map and claudes-constitution not touched.

#### 5. Hand-offs

new8-emap-items.md (15 items, 7 notes; quotations re-located in sources) and new8-constitution-items.md
(none).

#### Tests

test_search: 627 articles, 0 failures. test_parity: 1920 queries, 0 differ. checks.py: CHECKS OK (641 pages, links and assets resolve, no quoted titles, no nested lists); em-dash warnings for project-swap and anthropic-research are a verbatim quotation (footnote 20 text) and an existing title (Anthropic—OpenAI), not our prose. Output in new8-checks-final.txt.

#### Ledger lines (pages outside the batch)

anthropic-research	research-1	new8 checker: agents and economics threads added; CRI in Evaluating thread; source control and agent memory by year; Pilot in cyber intro
project-fetch	research-1	new8 checker: phase-two links now wiki links; outdated no-note sentence removed
clio-privacy-preserving-insights	research-1	new8 checker: renamed Anthropic Insights and opened to outside researchers (enabling-independent-research)
when-ai-builds-itself	research-1	new8 checker: measurements post linked; model-judged index verb changed from finds to judges


