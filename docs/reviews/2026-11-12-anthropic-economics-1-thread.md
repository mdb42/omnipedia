# Review memos: Anthropic Economic Index (2025-2026) thread

Reviews of the notes in the Anthropic Research collection's Anthropic Economic Index (2025-2026) thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## anthropic-economic-index-ais-impact-on-software-development

### Review memo: anthropic-economic-index-ais-impact-on-software-development

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post (28 April 2025), fetched live on 2026-11-12. Its text matches the vault extract. I fetched and read all five figures, since the extract drops their values. No arXiv or PDF version exists, and no Hugging Face data release goes with this report (the HF `Anthropic/EconomicIndex` tree has releases 2025_02_10, 2025_03_27, 2025_09_15 and later, but none for 2025_04_28).

**Blind summary (written before reading the note).**
1. Question: how does coding use differ between a chat product (Claude.ai Free/Pro) and an agent (Claude Code, first-party API), in mode of collaboration, languages, tasks and project type?
2. Method: Clio, with Claude as the classifier, run on about 500k interactions from 6 to 13 April 2025, split evenly. Claude.ai is filtered for coding. Products are equally weighted where combined. No validation against human coding, no intervals.
3. Results: automation 79% on Claude Code against 49% on Claude.ai (Directive 43.8 vs 27.5, Feedback Loop 35.8 vs 21.3; Learning 25.7 vs 6.9). JS+TS 31% and HTML+CSS 28%. UI/UX 12% and web/mobile 8% of tasks. Startup work is 32.9% of Claude Code against 13.1% on Claude.ai, and enterprise is 23.8% against 25.9% (labeled preliminary).
4. Main limitation: conversation shares labeled by a model, from one week of early adopters. Nothing about quality or productivity.
5. Takeaway the authors want: agents mean more automation, and coding may be a leading indicator for other occupations.

The note matched this summary closely. Differences: the note left the "13%" discrepancy unexplained, while the figure resolves it (see below). The note did not say who classified or that no validation or variance is reported. It also lacked the augmentation subtype values and treated "+18.3%" ambiguously.

**Edits made.**
- Data: said what the 500,000 counts, using the post's two descriptions ("coding-related" and "total"), and that it is unclear whether the count comes before or after the Claude.ai coding filter.
- Method: the classifier is a Claude model, version not named. No prompts, no validation against human coding, no intervals, one week of data.
- Automation: added the augmentation subtype values from the first figure. Added the labeled sums (48.8% and 79.6%, our arithmetic), and that these are classified shares of conversations, not amounts of work automated.
- Appendix: gave both columns of the software vs non-software table and said that +18.3 and -11.2 are percentage-point differences.
- Project types: "nearly 20% higher" is a gap of 19.8 percentage points (32.9 vs 13.1, figure). Added personal projects at 36.0/30.2. The "half" claim is 59.2% on Claude.ai and 39.3% on Claude Code (our arithmetic).
- 13% discrepancy: no enterprise value in the figure is near 13%. The only nearby value is the 13.1% startup share on Claude.ai, so the note now reads the key-findings sentence as a likely mislabel. It is marked as the note's reading, and the body and figure are named as the fuller account.
- Measure vs claim: "main early adopters" rests on conversation composition, not on adoption rates. The Claude Code sample excludes sessions through third-party clouds (footnote 1), and the post does not discuss what that exclusion does to the enterprise share.
- RQ3 reworded (number kept) to reflect the figure's values.
- Opening: "argues" changed to the post's own "might be a leading indicator", and "as agents spread" changed to the post's "rollout of increasingly capable AI models".
- How it connects: added the Sept 2025 report (API 77% automation), the March 2026 report (Claude Code calls now split into separate API tasks, so coding shares are measured differently), and two later outcome studies, marked as this note's connection.

**Sentence the authors would most object to.** Before: "the post does not explain the difference between the 13% and 23.8% figures" (true, but it leaves a reader free to cite "13% enterprise"). After: the note gives the figure's values and flags the 13% as a likely mislabel, attributed to the note. The authors might instead object to our "likely mislabel". It is hedged and attributed.

**Skeptic's strongest objection.** A model developer's classifier labels its own product's conversations, from one week, with no human validation and no intervals. The "automation vs augmentation" and "startup vs enterprise" shares therefore measure how Claude labels sampled sessions, not how coding work or firm adoption is changing. The note now gives the reader these facts: classifier unnamed and unvalidated, sample frame, exclusions, and the conversation-share nature of the measures.

**Roles skipped.** Interpretability: the item makes no claims about model internals. The mental-state check is not needed because the post uses no such language.

**Pre-mortem.** The most likely way this note misleads is that a reader cites "only 13% enterprise" or "79% automation" as the share of coding work automated. Both are now addressed in the text beside the numbers.

**Numbers checked against source.**
- Key findings and "How do developers interact": 79/21, 49, Feedback Loop 35.8/21.3, Directive 43.8/27.5 (text and Figure 1 labels). Learning 25.7/6.9, Task Iteration 21.1/12.7, Validation 4.4 (Claude Code unlabeled) from Figure 1.
- Languages: JS+TS 31%, HTML+CSS 28%, Python 14%, SQL 6% (text). The figures print no values. Read from the plot: JS about 19.8, TS about 12.0, HTML about 16.2, CSS about 13.3, so HTML+CSS reads closer to 29.5. Not put in the note.
- Tasks: UI/UX 12%, Web & Mobile 8% (text). From the plot, about 11.8 and 7.8.
- Project types (Figure 4 labels): personal 30.2/36.0, enterprise 25.9/23.8, startup 13.1/32.9, academic 11.9/2.2, tutorial 12.2/0.7, open source 1.8/4.0, coursework 4.9/0.4.
- Appendix table: 48.8/41.7, 27.5/38.7, 21.3/3.0, 51.2/58.3, 25.7/27.7, 21.1/26.8, 4.4/3.8.
- Footnotes 1 to 3 and the limitations list (Could Not Classify 5%/2%): checked.

**Could not verify / not read.**
- The post's classification prompts and model version are not published.
- No outside critique specific to this report was found in two searches. Leads found but not read: the Justified Posteriors podcast episode "Claude Just Refereed the Anthropic Economic Index" (empiricrafting.substack.com), which concerns the February 2025 report. Not read in full, not cited.

**Inconsistency inside the source (memo only, also now in note).** The key-findings "13% ... enterprise" against the body and figure's 23.8%. The "nearly 20% higher" is in percentage points.

**Collection page / evidence map contradictions.** None. The collection page only lists the note. The evidence map does not cite it.

anthropic-economic-index-ais-impact-on-software-development	research-1	Classifier and validation gaps stated; subtype values from figures; 13% enterprise figure traced to the 13.1% Claude.ai startup label; pp vs %; later reports linked


## anthropic-economic-index-insights-from-claude-3-7-sonnet

### Review memo: anthropic-economic-index-insights-from-claude-3-7-sonnet (post of 27 March 2025)

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post (originally /news, now also /research with the same text; live page checked against the vault extract, fetched 2026-05-09) plus its Hugging Face release `release_2025_03_27`. No paper or arXiv version found. The released files (v1 and v2 collaboration shares, task shares, thinking fractions, replication notebook, cluster-level data) were downloaded and used to check numbers.

**Blind summary (from the post and the release, before opening the note):**

1. Question: did Claude.ai task shares change after Claude 3.7 Sonnet's launch, what is extended thinking used for, and how do automation and augmentation vary by task and occupation?
2. Method: the first report's Clio pipeline on 1M Claude.ai Free and Pro conversations from the 11 days after launch, with two changes: no occupational-relevance screen (only safety-flagged conversations removed) and Claude 3.7 Sonnet replacing Claude 3.5 Sonnet as classifier; plus a bottom-up Clio taxonomy of 630 clusters in three levels.
3. Results: modest share rises for coding (Computer and Mathematical "+3%", the largest absolute), education and science; augmentation "essentially unchanged" at 57%, Learning about 23% to 28%; extended thinking highest for computer and information research scientists (almost 10%), software developers (about 8%), multimedia artists (about 7%), video game designers (about 6%); Community and Social Service near 75% augmentation, Production and Computer and Mathematical near 50-50; librarians about 56% Learning, copywriters about 58% Task Iteration, translators high Directive.
4. Main limitation: data period, user model and measuring instrument all changed at once, with no uncertainty reported and no validation figures for the new classifier.
5. Main claim: modest shifts toward coding, education and science, a stable augmentation balance, and newly released task-level data.

**Where the note differed.** The note was faithful to the post and already flagged the pipeline confound and the share-versus-volume point. It differed from my summary in that it did not report what the released data show beneath "essentially unchanged" (Task Iteration fell from 31.3% to 24.8% while Learning rose; Directive rose and Feedback Loop fell), did not mention that uncertainty is absent, did not note the 17,000 versus 19,530 task count, and reported the September 2025 rise in directive use without its classifier caveat.

**Edits made:**

- Opening: no paper or arXiv version found; post republished at /research unchanged; numbers are the post's unless marked as our arithmetic from the release.
- Method: the first report's hierarchy had 19,530 base-level tasks (post says 17,000); released task files list 3,365 tasks with nonzero share against 3,514 for the first sample (our count).
- Classifier bullet: no human validation of new labels reported; the first paper named a model only for its screen, so this post is the only source found for the earlier use of Claude 3.5 Sonnet, without saying at which steps.
- Automation section: new paragraph with all five pattern shares for both samples, excluding None (our arithmetic from `automation_vs_augmentation_v1.csv` and `_v2.csv`): Learning 23.3 to 28.0, Task Iteration 31.3 to 24.8, Validation 2.8 to 4.1, Directive 27.8 to 30.4, Feedback Loop 14.8 to 12.7, augmentation 57.4 to 56.9; the stable total is the net of offsetting shifts. Noted the v1 file's rows sum to about 84%.
- Extended thinking: the post gives no overall thinking share; released file has values for 415 of 3,365 tasks, median about 5% (our count).
- Limitations: attribution sentence rewritten so each point is marked as the note's, the authors', or outside work; new bullets "No uncertainty" and "Usage share is not adoption" (Bick, Blandin, Deming and Schumacher, 2026, which used this release: correlation 0.34 at 332 intermediate work activities; top ten activities 46.0% against 22.2%; Deming's co-authorship of OpenAI's chat-log study disclosed); "Later data" bullet now says "directive conversations" (the report's phrase), gives the September report's footnote 4 (this report's sample classified with Claude 3.7 Sonnet, V3 with Claude Sonnet 4, rerun 45% versus 49%), and says the V1 to V2 classifier change was not rerun in any report found.
- Summary frontmatter: "more learning and fewer task-iteration conversations".
- References: dataset folder; Bick et al. (2026); the September 2025 report with location.

**Sentence the authors would most object to.** None overstated the post. The closest risk was the note's faithful report of "essentially unchanged," which a reader could take to mean the interaction mix did not change. After: the paragraph of released shares and "The unchanged total is therefore the net of offsetting shifts: Learning grew while Task Iteration shrank by more, and Directive grew while Feedback Loop shrank." The authors might object that this is our arithmetic; it is marked as such and uses their released files.

**Skeptic's strongest objection:** the report compares two samples that differ in time, in the model users talked to, in the screening rule and in the classifier model, with no uncertainty and no validation of the new classifier, so the reported shifts (a few points) cannot be attributed to changes in use; and the shares themselves, by Bick et al.'s comparison, track a representative worker survey only weakly. The note now gives each of these facts.

**Roles skipped:** interpretability researcher (no claims about internals; no mental-state language found). Alignment researcher: no threat model; production usage report; "later work" question applied (September 2025 report, Bick et al.).

**Pre-mortem:** a reader cites "Learning rose from 23% to 28% after Claude 3.7 Sonnet" as an effect of the model, or "the augmentation share did not change" as evidence that how people work with Claude was stable. The note now places the instrument change, the offsetting shifts and the lack of uncertainty next to these numbers.

**Checked against the source:**

- Post opening bullets: coding, education, science, healthcare; extended thinking occupations; copywriters and translators; 630 categories and the two quoted cluster names.
- "What's changed": 11 days, 1M Free and Pro conversations, default model, 17,000 tasks, three explanations for the increases; chart caption ("Dec '25 - Jan '25", a typo in the post for December 2024).
- Extended thinking: almost 10%, around 8%, ~7%, ~6%; 0.5% representation filter.
- Augmentation: "essentially unchanged", 57%, ~23% to ~28%; Community and Social Service ~75%; Production and Computer and Mathematical 50-50; no category dominated by automation; librarians ~56%, copywriters ~58% (captions); fine-artists caveat; researcher input form.
- Bottom-up taxonomy: 630 clusters, three levels, same conversations, the listed clusters.
- Appendix: task curve (x=0.2, y≈0.4; slightly less area); "+3%" caption.
- Methodological details: no occupational screen; safety-classifier filter; Claude 3.7 Sonnet for Claude 3.5 Sonnet; internal benchmarks.
- Release: `automation_vs_augmentation_v1.csv` (sum 84.21) and `_v2.csv` (sum 100.00), computed shares as above; `task_pct_v1.csv` 3,514 rows, `task_pct_v2.csv` 3,365 rows; `task_thinking_fractions.csv` 415 non-null of 3,365, median 0.052; cluster-level README (three levels, bucketed prevalence).
- September 2025 report PDF: Chapter 1 overview (V1, V2, V3 definitions), 27% to 39%, footnote 4.
- Bick et al. (2026): Section 7 footnote 7 (Anthropic data are the March 27, 2025 release), Section 7.2 correlations and concentration figures.

**Could not verify / not read:** which of the two task files in the March release Bick et al. used (they cite the release, not the file). The post's charts beyond their captions were not rendered; the "+3%" is taken from the caption. The VoxEU column (403) and Tomlinson et al. (2025) were found, not read. Bick et al. Sections 3 to 5 skimmed; Sections 1, 2, 7, 8 read.

**Statements on the collection page or evidence map contradicted by these edits:** none found; the collection page lists the note by title only, and the evidence map does not cite it.

anthropic-economic-index-insights-from-claude-3-7-sonnet	research-1	review: released v1/v2 shares show offsetting shifts under unchanged 57%; no uncertainty; classifier caveats incl. Sept 2025 footnote 4; Bick et al. 2026 comparison


## anthropic-economic-index-report-economic-primitives

### Review memo: anthropic-economic-index-report-economic-primitives

**Verdict:** ship after fixes made.

**Version of record.** The PDF (Economic-Index_v4_2026.01.14_g.pdf, "Published January 15, 2026") in the vault, read in full, checked against the web version (anthropic.com/research/anthropic-economic-index-january-2026-report): key numbers and footnotes identical, including the Chapter 4 overview's "roughly halves ... to about 1.0" against the body's 1.2 / 1.0. Online appendix (Hugging Face, release_2026_01_15/aei_v4_appendix.pdf) read for the prompts; it contains no validation figures. data_documentation.md skimmed. Later revision: the fifth report, Learning curves (24 March 2026), introduction and Chapter 1 read.

**Blind summary.**
1. Question: what changed in Claude use from August to November 2025, and what do five new Claude-classified "primitives" (complexity, skills, use case, autonomy, success) show about adoption, task horizons, job exposure and productivity?
2. Method: 1M Claude.ai Free/Pro/Max conversations and 1M 1P API records, 13 to 20 November 2025, classified by Sonnet 4.5 (Sonnet 4 in the previous report); validation against one human researcher on a small set of feedback transcripts (no figures), internal/synthetic data for the API; "directional accuracy".
3. Results: augmentation 52% vs automation 45% on Claude.ai; US convergence in 2 to 5 years; success 67% Claude.ai vs 49% API; 50% horizons 3.5 h (API) and about 19 h (Claude.ai, extrapolated); covered tasks 14.4 vs 13.2 years of education, net deskilling; productivity 1.8 replicated, 1.2 / 1.0 after success adjustment, 0.7 to 0.9 with complements.
4. Main limitation: Claude judges its own success and all primitives without published agreement; user selection; three months of data; threshold dependence.
5. Takeaway: reliability matters; the primitives are directional signals for researchers.

The note matched closely and was already careful (it had the footnote 6 sensitivity, the 1.0 vs 1.2 inconsistency, the classifier-model change, the selection caveat). Differences: it omitted that the threshold was chosen to replicate the earlier result, "small set", the trust-and-safety exclusion, "extrapolating" for the 19 h figure, and the later revision of the convergence estimate.

**Edits made.**
- Data: added the trust-and-safety exclusion and conversation (not user) as the unit (Chapter 3, footnote 2).
- Validation: added "a small set" and that the report gives neither the transcript count nor raters beyond one researcher.
- Diffusion: added the March 2026 revision to five to nine years (Learning curves, "Revisiting geographic convergence"); same in the limitations bullet.
- Task horizons: 19 h marked as an extrapolation of the linear fit, in the report's word.
- Productivity: footnote 6's threshold was chosen "because it replicates our previous results", so the 1.8 replication on Claude.ai holds by construction.
- Chapter 2: new paragraph, marked as the note's: the 3.1 h global average is not a rise from the productivity study's 1.4 h; prompts were "minimally modified" (the human-time prompt adds "No access to AI tools"), and the statistics differ.
- Limitations: the productivity estimate's inputs other than wage and employment data are all Claude estimates.
- How it connects and References: added the Learning curves report.

**Sentence the authors would most object to.** None objectionable in the original. Closest: "the report replicates its earlier estimate" without the footnote's admission that the threshold was chosen to replicate. The authors would likely object to the new "holds by construction" phrasing as too strong, but footnote 6 states the choice directly; kept, with the quote.

**Skeptic's strongest objection.** The report's headline productivity numbers and its "task success" rates come from Claude grading transcripts of its own work with a bare Yes/No prompt, validated against a single researcher on an unstated small sample with no agreement figures, and the baseline replication rests on a threshold picked to reproduce the earlier number. The note equips the reader: the prompt text, the validation description, "no accuracy figures", and the threshold quote are all present.

**Roles skipped.** Interpretability researcher: no claims about internals (the prompt/response education match is observational, and the note says so).

**Pre-mortem.** A reader treats the 1.8 "replication" as independent confirmation, or the 2 to 5 year US parity as a forecast. Both now addressed (threshold quote; Learning curves revision).

**Numbers and quotes checked.**
- Introduction / Chapter 1: Nov 2025, pre-Opus 4.5; 24% (23%, 21%); 32% (28%); 6%; one in ten; 34% (40% peak), 46% (44%); 9% to 15%; 13%; 52% (+5), 45% (-4); directive 27/39/32; Gini 0.37 to 0.32; nearly half / 38%; 0.36%; two thirds; OLS 0.77, WLS 0.76, 2SLS 0.89 / 0.86; only the unweighted 2SLS significant at 10%; "much slower"; footnotes 1, 5, 7. OK.
- Chapter 2: "directional accuracy"; feedback transcripts; chain-of-thought for three facets; nine classifiers; "may somewhat underestimate"; Figure 2.2 (3.1/3.3/1.8 h; 13.8, 9.1 to 9.4 years; 96%/82%; 78%/61%; 3.5); 46/19/35; API 74 vs 46, 64 vs 32, 49 vs 67, 1.7 vs 3.1 h, 5 vs 15 min. OK.
- Chapter 3: 0.7%; r = 0.925 (N = 117), 0.928 (N = 50); footnotes 1, 2, 5, 6. OK.
- Chapter 4: 9x / 12x; 70% / 66%; 60% / 45% / 3.5 h; METR 2 h and about 5 h; 19 h; selection quote; 36% / 49%; data entry 2 of 9; 13.2 / 14.4; ridge on embeddings; 1.8, 1.2, 1.0; 0.7 to 0.9, 0.8 / 0.6; 2.2 to 2.6; footnote 6. OK.
- Online appendix 2.1.4 to 2.2.2 prompt wording. OK.
- Learning curves Chapter 1: "5-9 years, rather than 2-5". OK.

**Internal inconsistencies in the source (memo only).** Chapter 4 overview "roughly halves ... to about 1.0" vs body 1.2 (Claude.ai) / 1.0 (API) (note already reports this). Chapter 1 gives January 2025 augmentation as 56%; the summary post says 55%. Footnote 6's "roughly 5% percentage points" (typo).

**Comparisons over time.** Classifier changed Sonnet 4 to 4.5 (note reports). Learning curves footnote notes it uses 2019 O*NET-SOC codes where earlier reports used the 2010 vintage; relevant to later reports' comparisons, not to this note's numbers.

**Could not verify / not read.** No per-classifier agreement figures exist in the report or appendix. Autor and Thompson, Kalanyi et al., Kwa et al., Microsoft report: not read (note says so). Outside work: only press (The Decoder, "cuts AI productivity forecasts in half") and a Hacker News thread found; a Medium post "Claude reviews Anthropic's Economic Index" found, not read. No paper, preprint or forum critique or replication found.

**Collection page / evidence map contradictions.** None. The evidence map's line 124 (simpler task-success prompt agreed better with human ratings) is unchanged and still accurate.

anthropic-economic-index-report-economic-primitives	research-1	economics-1: threshold chosen to replicate 1.8 (fn 6); small validation set; Learning curves revision of US convergence (5-9 yr); 3.1h vs 1.4h not comparable; T&S exclusion


## economic-index-geographic-and-enterprise-adoption

### Review memo: economic-index-geographic-and-enterprise-adoption

**Verdict:** ship after fixes made.

#### Version of record

The 47-page PDF (assets.anthropic.com/m/218c82b858610fac/original/Economic-Index.pdf), created 18 Sep 2025; the copy downloaded today is byte-identical to the vault copy (no silent revision). The web page (anthropic.com/research/anthropic-economic-index-september-2025-report) has the same captions and per-section footnote numbering, but three in-text figure references are off by one (web cites Figures 3.6, 3.9, 3.10 where the PDF cites 3.5, 3.8, 3.9). The summary post (economic-index-geography) is a separate note. Companion: Hugging Face `Anthropic/EconomicIndex/release_2025_09_15` (README, data_documentation.md, raw Claude.ai and 1P API CSVs), checked.

#### Blind summary (written before reading the note)

1. Question: how Claude.ai use changed V1 to V3, how it varies by country and US state, and how businesses use the 1P API compared with consumers.
2. Method: Claude (Sonnet 4 for V3) classifies 1M Claude.ai Free/Pro conversations (4-11 Aug 2025) and 1M 1P API records (Aug 2025; customers ~half of 1P usage) into O*NET tasks, bottom-up clusters and five collaboration modes via Clio; IP geolocation; AUI = usage share / working-age population share; log-log and partial regressions.
3. Results: directive 27% to 39%, automation 49.1% vs augmentation 47.0% (45% automation if reclassified with Sonnet 3.7); AUI vs GDP per working-age capita slope 0.69, R² 0.71 (countries), 1.8 within US with less than half the variance explained; Israel 7.00, DC 3.82, Utah 3.78 (abuse caveat); lower-AUI countries automate more after task-mix control (β −3.112, R² 0.394); API 77% automation vs 12% augmentation, 44% computer/math; cost vs usage +2.96 across categories but −0.29 within, R² 0.025; input/output elasticity 0.38.
4. Main limitation: one product's users in one week, classified by a model with no validation reported in this round, compared across reports with a changed classifier; correlations only.
5. Takeaway: early AI adoption is uneven (geographically, income-correlated; concentrated in a few tasks), and businesses delegate through the API.

**Differences from the note:** the note was accurate and unusually careful already. It lacked: the regression fit statistics (R² for every slope); the magnitude and units of the automation-by-AUI coefficient; the Figure 1.1 and 1.2 labeled values; the fact that the classifier robustness check covers only V2-to-V3 while the headline compares with V1 (different pipeline, occupational screen); any statement on classifier validation; any statement that AUI measures Claude.ai use rather than AI adoption; the unit difference between an API record (single prompt-response) and a Claude.ai conversation; the later revision of the directive trend.

#### Edits (one line each)

- Summary frontmatter: "directive automation" to "directive conversations", Claude.ai scope, classifier change and later fall to 32%; "API traffic" to "API records".
- Location sentence: PDF is the reference; recorded web in-text figure-reference offsets; PDF unchanged as of Nov 2026.
- Data: V3 classifier is Sonnet 4; no human validation in this report (first report's checks used an earlier pipeline); from the dataset documentation: O*NET Database 20.1, API file dated 4-11 Aug (report says only "August 2025"); labeled record counts (~964k / ~945k, our count); V3 collaboration shares match the 4-11 Aug file, so chapters 1 and 2 share a sample (our check).
- Education/science: all three versions (intro 12.4/7.2, text 12/7, Figure 1.1 labels 12.7/7.4) and labeled business/management values.
- Directive: Figure 1.2 labels (41.1/41.7/49.1 vs 55.5/55.1/47.0), non-summing and difference from first report's 57/43 noted; "rising significantly" quoted with no test reported; check covers only V2-V3; V1 pipeline differed.
- New paragraph: January 2026 report found directive at 32% and said the August spike "overstated" the pace (verified in the v4 PDF, Chapter 1, and its footnote 7 on the Sonnet 4.5 classifier).
- Income: slope 0.690, R² 0.709, ≥200 obs; cross-sectional, one week; AUI is Claude.ai use, not AI use.
- Automation by AUI: β −3.112, R² 0.394, residuals in levels; summary post's "1% ... 3%" uses units the figure does not.
- Fixed comma splice ("10.5% of API use, The text gives").
- API automation: Figure 3.5's 97.9%; dataset breakdown (directive 66.3, feedback 11.1, augmentation 12.4, none 10.2; our count); unit difference API record vs conversation, labeled as the note's point.
- Input/output elasticity R² 0.294; cost slopes with R² 0.228 (category level) and 0.025 (partial), no standard error.
- Limitations: intro sentence marks which items are the note's; added "Claude.ai use, not AI adoption", "Shares, not outcomes", "No validation reported", "Inconsistent figures" (Singapore 4.6/4.5/4.57 etc.); classifier item extended with V1 pipeline and later revision.
- Added outside analysis: Strauss (2026).
- RQ1 wording: "classifier and pipeline", "independent human annotation" (not renumbered).
- How it connects: added the fourth report.
- References: author order corrected to the PDF's (McCain, Neylon, Stern); added dataset and Strauss.

#### Sentence the authors would most object to

Before: summary "it finds directive automation rising from 27% to 39% of conversations" (states the jump without the classifier caveat they themselves footnoted, and without the scope "Claude.ai"). After: "directive conversations rising from 27% to 39% of Claude.ai conversations (across a change of classifier model; the next report found the share back at 32%)". The authors might instead object to the new "Claude.ai use, not AI adoption" item, but the report's own title-level claim ("AI adoption") is exactly the measure-versus-claim gap the addendum targets, and the item cites the report's own "awareness of and access to Claude".

#### Skeptic

Strongest objection: the report calls one week of one company's consumer-chat traffic, labeled by that company's own unvalidated model, "AI adoption" and draws inferences about global divergence and labor markets from cross-sectional correlations that also reflect Claude's market share. The note now gives the reader the facts to judge it: product and week, classifier and lack of validation, R² values, the market-share alternative, Strauss's re-analysis, and the later revision.

#### Roles skipped

- Interpretability researcher: no claims about model internals. Its last question (each section stands alone) was applied.
- Alignment researcher: no threat model or model organism; the "what did later work find" question was applied (fourth report revision).

#### Pre-mortem

Most likely way the note misleads: a reader quotes "automation overtook augmentation" or "directive rose 27% to 39%" as a trend in AI use, unaware that it spans classifier and pipeline changes and was reversed three months later. Checked first; now addressed in the summary, the directive section and limitations. Second: reading AUI as AI adoption; addressed.

#### Numbers and quotes checked against the source

- Introduction: 40% employees (not in note); education 9.3 to 12.4, science 6.3 to 7.2, directive 27 to 39, +4.5pp / −2.9pp; Singapore 4.6x, Canada 2.9x; DC 3.82, Utah 3.78; 77% automation; open questions list.
- Chapter 1: 36%; 9 to 12, 6 to 7, 6 to 3, 5 to 3; 0.03 to 0.49, 0.003 to 0.27, 0.2 to 1.5, 0.16 to 0.55; 4.1 to 8.6 (+4.5), 16.1 to 13.3 (−2.8), "a net 7.4pp shift toward creation over fixing code" (exact); "the first report where automation usage exceeds augmentation usage" (exact); footnote 4 (Sonnet 4 vs 3.7, 45% vs 49%); Figure 1.1 and 1.2 labels (rendered).
- Chapter 2: 21.6, 7.2, 3.7; Israel 7.00, Singapore 4.57, Australia 4.10, NZ 4.05, Korea 3.73, US 3.62, Canada 2.91, UK 2.67, France 1.94, Japan 1.86, Germany 1.84; Bolivia 0.48, Indonesia 0.36, India 0.27, Nigeria 0.2; Figure 2.4 β 0.690, R² 0.709; CA 25.3, NY 9.3, TX 6.7, VA 4.0; DC 3.82, Utah 3.78, CA 2.13, NY 1.58, VA 1.57; 1.8 elasticity; DC job applications 1.84x; Figure 2.11 β −3.112, R² 0.394 (rendered); "somewhat counter-intuitive" (exact); footnotes 1, 2, 4, 7, 9.
- Chapter 3: BTOS 3.7 to 9.7, one in four, ~ten times; ~6%, ~5%, 4.7%, 1.9%; 44% vs 36%, 10%, 12.3 to 3.6, 8.2 to 5.2; 12.7 / 10.5, Gini text 0.84/0.86 vs legend 0.822/0.842; 77/12, 97 (97.9 legend) / 47; >4x 90th vs 10th; 0.38, R² 0.294; >50% cost, β 2.962, R² 0.228; −0.29, R² 0.025 (rendered), "a preliminary exploration" (exact: "should be viewed as a preliminary exploration"); footnotes 2, 10, 13; Table 3.1 caption prompt quote exact.
- Dataset: collaboration counts and shares for both files computed from the raw CSVs.

#### Not verified / found but not read

- The first report's human validation figures are taken from the library note on it, not re-read in the paper.
- Fradkin and Benzell, "Claude Just Refereed the Anthropic Economic Index" (Justified Posteriors, 21 Apr 2025): about the first report, not this one; not cited here (relevant to the first report's reviewer: questions 150 human-checked conversations).
- Strauss's GitHub analysis code was not run; his post was read in full.
- No peer-reviewed re-analysis of the September 2025 report found in a few searches.

#### Collection page / evidence map

No contradictions. One tension with another note (not edited): `economic-index-us-and-global-economy` (lines 25 and 37) describes the post's "1% ... roughly 3% reduction in automation" as a rounding of the 3.112 coefficient; this note now says the post restates it in units the figure does not use (the figure's axes are AUI residuals in levels and automation-share residuals in percentage points).

#### Ledger

economic-index-geographic-and-enterprise-adoption	research-1	fit statistics, classifier and V1-pipeline caveats, later 32% revision, Claude.ai-not-AI scope, dataset checks, Strauss re-analysis


## economic-index-new-building-blocks

### Review memo: economic-index-new-building-blocks

**Verdict:** ship after fixes made.

**Version of record.** The summary post at anthropic.com/research/economic-index-primitives ("Published Jan 15, 2026", team Economics, no named authors), fetched and read in full including its three footnotes. Its version of record for numbers and methods is the full report (reviewed in the companion memo). The vault folder holds the full report PDF, not a separate copy of the post.

**Blind summary.**
1. Question: is AI making people faster, which tasks does it support, how might it change occupations?
2. Method: five Claude-classified primitives on 1M Claude.ai and 1M API records from November 2025 (conversations "predominantly using Claude Sonnet 4.5").
3. Results: 9x / 12x speedups at 12 / 16 years of schooling, success 70% / 66%; 50% horizons 3.5 h (API) and about 19 h (Claude.ai) vs METR's 2 h; coverage 36% to 49%; covered tasks 14.4 vs 13.2 years; productivity 1.8 replicated, 1.2 (Claude.ai) / 1.0 (API) after success adjustment, "about one-third" lower; augmentation 52% vs 45%; US parity in 2 to 5 years.
4. Main limitation stated: coverage maps only Claude.ai tasks, unclear mapping to real work; METR comparison mixes methods.
5. Takeaway: the primitives are a new baseline and "leading indicator".

The note matched this closely and already recorded the 55% vs 56% discrepancy with the report. Differences: it did not report the later revision of the US convergence estimate, and its account of what the post omits did not include the threshold choice behind the replicated 1.8 or the thinness of classifier validation.

**Edits made.**
- Updates paragraph: added the March 2026 revision of US parity to five to nine years ([[anthropic-economic-index-report-learning-curves]]).
- Productivity paragraph: added that the report's footnote 6 says the 1.8 replication rests on a threshold chosen to reproduce the earlier result.
- Framing paragraph: the post omits the validation details (one researcher, small set, no agreement figures), the threshold choice, and that all non-wage inputs are Claude's estimates.

**Consistency with the full report's note.** Checked: no contradictions. Both give 1.8 to 1.2 / 1.0; the post's "about one-third" fits 1.2 for Claude.ai, and the report note records the report's own "roughly halves ... about 1.0" inconsistency. Both give 2 to 5 years for US parity and now both report the five-to-nine revision. Both give 70% / 66%, 3.5 h / 19 h, 14.4 / 13.2, 36% / 49%. The post names teachers and software developers as less affected than coverage suggests; the report text does not name them (likely in Figure 4.4); the note attributes this to the post.

**Sentence the authors would most object to.** None; the note reports the post at its own strength. Closest, after edit: the framing paragraph's "the time, success and task-share inputs to the estimate are all Claude's own estimates", which is accurate per the report and the productivity study.

**Skeptic's strongest objection.** A same-day promotional summary that carries the headline numbers (speedups, 19-hour horizon, 1.2-point productivity gain) while dropping the report's validation thinness and the threshold that produces the baseline, published by the firm whose product the numbers credit. The note now names what the post leaves out and points to the full-report note.

**Roles skipped.** Interpretability researcher: no claims about internals. Methodologist mostly deferred to the full-report memo; the post adds no data of its own.

**Pre-mortem.** A reader quotes the post's "19 hours" or "1.2 points" from this note as measured facts without the report's caveats. Addressed by the existing selection sentence and the new threshold and estimate sentences; the full report note is linked.

**Numbers and quotes checked against the post.** "a leading indicator of AI's potential economic impacts"; "predominantly using Claude Sonnet 4.5"; 9x / 12x; 70% / 66%; "reduces, but doesn't eliminate"; METR 2 h; 3.5 h / 19 h; "might not be as discordant as it seems"; "they're more confident will work"; Rwanda / ALX; 36% / 49%; 14.4 / 13.2; "not necessarily predicting"; 1.8, about one-third, 1.2, 1.0; late 1990s and early 2000s; Opus 4.5; 24% / 21%; 52% / 45%; August 49% / 47%; January 55% / 41%; March 55% / 42%; two to five years; "it's not always clear". All OK.

**Could not verify / not read.** Microsoft report and METR not read (note does not rely on them). Outside work: as in the companion memos, only press and a Hacker News thread found.

**Collection page / evidence map contradictions.** None.

economic-index-new-building-blocks	research-1	economics-1: added Learning curves revision (US parity 5-9 yr) and the threshold behind the replicated 1.8; listed validation and estimate inputs the post omits


## economic-index-us-and-global-economy

### Review memo: economic-index-us-and-global-economy

**Verdict:** ship after fixes made.

**Version of record.** This is the summary post at anthropic.com/research/economic-index-geography (title "Tracking AI's role in the US and global economy"), fetched live on 2026-11-12. The fuller version is the report: the 47-page PDF (Economic-Index.pdf, created 18 Sept 2025), the web report at /research/anthropic-economic-index-september-2025-report, and arXiv 2511.15080 v1 (19 Nov 2025). The arXiv PDF is byte-identical to the anthropic.com PDF (cmp). The CDN PDF's last-modified date is Jan 2026, but its size is the same. I read the whole report. Released data: HF `release_2025_09_15` README and data_documentation.md, read in full.

Vault note: the vault folder "Tracking AI's role..." has source URL `anthropic-economic-index-september-2025-report`, and the folder "Uneven..." has `economic-index-geography`. The titles and URLs are swapped relative to the live pages. The note's source URL is correct for its title.

**Blind summary (written before reading the note).**
1. Question: how does Claude use vary over time, across countries and states, and between Claude.ai and the 1P API?
2. Method: 1M Claude.ai Free/Pro conversations and 1M API records, 4 to 11 Aug 2025. Classified by Claude Sonnet 4 into O*NET (database 20.1) tasks, a bottom-up taxonomy and five collaboration modes. Geography comes from IP addresses. AUI = usage share / working-age population share. No human validation reported, no intervals beyond regression p-values.
3. Results: directive 27% to 39%, automation 49.1 vs augmentation 47.0. AUI vs GDP elasticity 0.69 (R² 0.71). US states 1.8, with income explaining less than half. Automation residual vs AUI residual β = -3.1 (R² 0.39). API: 44% computer/math, 77% automation and 12% augmentation, cost-usage elasticity +3 across categories but -0.29 within (R² 0.025).
4. Main limitation: classifier change between reports (Sonnet 3.7 to Sonnet 4; rerun gives 45% not 49%), one-week samples, Claude-only frame, observational cross-country regressions.
5. Takeaway the authors want: early AI adoption is concentrated and uneven, with a risk of divergence; businesses automate.

The note matched well on the post's content. It already flagged the classifier change and the rounding of shares. It missed three things. First, the post's "1% ... roughly 3%" is a units error, not rounding. Second, the post's task-mix-vs-GDP claim rests on a figure that uses AUI and finds non-significant slopes. Third, the January 2026 report revised the automation trend.

**Edits made.**
- Intro: sample frame (1M Free/Pro conversations, 4 to 11 Aug 2025, T&S-flagged and VPN/hosting traffic excluded, IP geolocation, classified by Sonnet 4). No Team/Enterprise. Geography covers Claude.ai only.
- Countries: fixed the misquote. India is second at 7.2%, then Brazil, Japan and South Korea at 3.7% each; the earlier wording grouped India with the "similar shares". Added Figure 2.4's fit (0.690, R² 0.709, countries with at least 200 conversations).
- US states: "less than half" from the report. Said that the Hawaii, Massachusetts and New York examples are not in the report and were not checked against the website.
- New bullet, "Task mix and income": the post says GDP, the figure uses AUI. Computer/math β = -0.700 (p = 0.385, R² 0.007), education p = 0.858, arts p = 0.146; only office/admin is significant (p = 0.009). The caption says "noisy".
- Collaboration: one-sentence pointer to the January 2026 partial reversal. 49.1 + 47.0 does not sum to 100 ("none" and "not_classified" categories, from the HF docs). Labels are model-assigned shares, not work automated. Classifier names given (Sonnet 3.7 to Sonnet 4). No human validation reported.
- Collaboration by country: the "1% ... 3%" wording does not match Figure 2.11's units. The figure is in AUI index units against automation percentage points, β = -3.112, R² 0.394. Our reading of the axes is marked as ours.
- Business use: dates 4 to 11 Aug from the data documentation. Each API record is a prompt-response pair, sometimes mid-session. The remaining 11% is in neither category. The cost result is +3 across categories (R² 0.228) and -0.29 within (R² 0.025, "a preliminary exploration").
- Differences: removed "roughly 3%" from Rounding and added a "Units and variables" bullet. Added a "Versions" bullet (arXiv v1 identical).
- How it connects: the January 2026 report revises the trend. Directive fell to 32%, augmentation is 52% and automation 45% (Nov 2025, Sonnet 4.5 classifier), and "the August spike overstated how quickly it was materializing". Global AUI concentration is unchanged, US Gini went from 0.37 to 0.32, and tech-worker share explains nearly two-thirds of state variation. The March 2026 report revises US convergence.

**Sentence the authors would most object to.** Before: "'roughly 3%' for the automation reduction (a partial-regression coefficient of magnitude 3.112 ...)". This treated the post's percent-for-percent wording as rounding. After: the note says the wording does not match the figure's units, and attributes the reading of the axes to the note. The authors may object that the post's phrasing was a lay simplification. The note states the units and does not argue the point.

**Skeptic's strongest objection.** The headline "automation now exceeds augmentation" compares classifier outputs across reports that used different classifier models (and later a different one again). It rested on one week of data, and the developer's own next report reversed it within three months. Cross-country regressions on a developer's product share mostly describe who uses Claude, not how economies adopt AI. The note now gives the classifier change, the absence of human validation, the sample frame, the R² values and the January 2026 reversal.

**Roles skipped.** Interpretability: no claims about internals.

**Pre-mortem.** A reader cites "automation overtook augmentation in 2025" or "each 1% more AI use cuts automation by 3%" from this note. Both are now qualified in the same bullet: the reversal is in How it connects, and the units in the bullet itself. The Collaboration bullet now also points to the reversal in one sentence, so a reader of that section alone sees it.

**Numbers checked against source.**
- Post: 27 to 39; 49.1/47; 0.7; 1.8; 3.82; "37-40%"; 9 to 13, 6 to 8, 5 to 3, 6 to 3; 44/36; 5%; 4/12; 5/8; 77/12; about 6x Brazil.
- Report: intro 9.3 to 12.4 and 6.3 to 7.2; Ch1 9 to 12 and 6 to 7; Figure 1.1 labels 12.7, 7.4 (from extracted labels); Figure 1.2 rendered (automation 41.1, 41.7, 49.1; augmentation 55.5, 55.1, 47.0); footnote 4 (Sonnet 3.7/4, 45 vs 49); Figure 2.1 (21.6, 7.2, 3.7 x3); Figure 2.4 (0.690, R² 0.709); Figure 2.7 rendered (betas and p as above); Figure 2.8 (Brazil 6.4x); Figure 2.11 rendered (-3.112, R² 0.394); Ch2 footnotes 2 and 7 (Utah); Ch3 footnote 2; Figures 3.3, 3.5, 3.8 rendered (R² 0.228, about 3), 3.9 (-0.29, R² 0.025).
- January 2026 report PDF (vault): directive 32, augmentation 52, automation 45, "overstated", Gini 0.37 to 0.32, "nearly two-thirds", footnote 7 (Sonnet 4.5).

**Inconsistencies inside the report (memo only).**
- Gini for task concentration: the text says "0.84 and 0.86" (Claude.ai, API), but Figure 3.4 prints Claude.ai 0.822 and API 0.842.
- Singapore AUI is given as 4.6x (intro), 4.5 (Ch2 overview) and 4.57 (Figure 2.2).
- Debugging change is -2.9pp (intro) against -2.8pp (Ch1).
- "97% of tasks" automation-dominant in the text against 97.9% in Figure 3.5.
- Ch2 has a garbled sentence: "cross-state differences in the AUI account for less than half of the variation in income differences" (reversed).
- The intro claims Singapore and Canada are "among the highest" while Israel (7.0) leads.

**Could not verify / not read.**
- The interactive website (Hawaii, Massachusetts and New York examples).
- No outside replication or critique of the September 2025 report was found in two searches. Leads found but not read: the Justified Posteriors podcast/Substack on the February 2025 report (criticizes "economic activity" framing and the small human-validated sample), which is not about this report.

**Collection page / evidence map contradictions.** None on the collection page or evidence map. Other notes that rely on the September trend without the January 2026 revision, for the collection reviewer: `preparing-for-ais-economic-impact` (delegation trend) and `how-australia-uses-claude` (attribution of the income relationship to this post rather than the report). These are not contradicted, but worth a look.

economic-index-us-and-global-economy	research-1	Units of the "1% ... 3%" automation claim corrected against Fig 2.11; GDP vs AUI and weak slopes of Fig 2.7; sample frame and classifier; Jan 2026 reversal of the automation trend linked


## estimating-ai-productivity-gains-from-claude-conversations

### Review memo: estimating-ai-productivity-gains-from-claude-conversations

**Verdict:** ship after fixes made.

**Version of record.** Web post (anthropic.com/research/estimating-productivity-gains, "Published Nov 25, 2025") and the PDF in the vault (Productivity-Report_03, cover and BibTeX dated 5 November 2025), read in full. Text identical in substance. Differences: date (note already reports both); the web Overview says the exercise ignores "the larger productivity effects that would come from much more capable AI systems" where the PDF says "what might happen once AI models improve further". Later revision by the same team: the January 2026 Economic Index report (Chapter 4) reruns and adjusts the estimate.

**Blind summary.**
1. Question: how long are the tasks people bring to Claude.ai, how much time does Claude save, and what would that imply for US labor productivity?
2. Method: 100k Claude.ai (Free/Pro/Max) conversations; Claude estimates time without AI and the user's time with AI per conversation; medians per O*NET task; OEWS May 2024 wages; Hulten/Acemoglu aggregation weighted by Claude-estimated task time shares and wage-bill shares; unobserved tasks get zero; universal adoption over 10 years; labor share 0.6.
3. Results: about 1.4 h (90 min) tasks, about 80% savings (median conversation 84%, median task 81%), $54 to $55 per task; 1.8% a year added to labor productivity growth, 1.08% TFP; software developers 19% of the gain. Validation: prompt-variant log r 0.89 to 0.93 on 1,800 consented conversations; JIRA benchmark devs rho 0.50 / r_log 0.67, Sonnet 4.5 rho 0.44 / r_log 0.46.
4. Main limitation: no real-world validation of the transcript estimates; no time outside the chat or quality check; RCTs found smaller savings.
5. Takeaway the authors want: a new, trackable lens; the 1.8% is "an exercise", not a prediction.

The note matched this closely. Differences: it did not say which inputs are estimates versus measured; it did not say the external benchmark used a different prompt and covered only the time-without-AI estimate; it did not report the January 2026 revision; and it contained one factual error (below).

**Edits made.**
- Error: removed the claim that the web version states the labor share as 0.64. The "4" is footnote marker 4 run into "0.6" by text extraction (confirmed in the page HTML: `0.6<sup ...>4</sup>`).
- Method: added that the note names neither the estimator model for the 100k sample nor its dates; quoted the January 2026 report's "from Fall 2025".
- Validation: new paragraph: self-consistency ran on consented conversations, not the main sample; the JIRA test used a different prompt (bare hours from ticket title and description, p. 25) in one domain; nothing validates the time-with-AI estimate; quoted the authors' "we lack real-world data to validate the estimates that Claude provides" (p. 19).
- Economy-wide: new paragraph "What is estimated and what is measured": three Claude estimates (time without AI, time with AI, task time shares), Claude's O*NET mapping, OEWS as the only measured input, stated assumptions (0.6 labor share, universal adoption over 10 years, zero for unseen tasks, medians as "reliable averages across all instances of each task", pp. 14 to 15); clarified that 1.8 is an increase in the growth rate (restated as "1.8 percentage points" in January 2026).
- How it connects: added the January 2026 revision (threshold chosen "because it replicates our previous results"; about 5 points without threshold; 1.2 Claude.ai / 1.0 API after success adjustment; 0.7 to 0.9 with complements at elasticity 0.5; human-time prompt adds "no access to AI tools").
- Summary: "labor productivity growth"; added the estimate-on-estimate point and the later 1.0 to 1.2 revision.
- References: added the January 2026 report.

**Sentence the authors would most object to.** Before: "The web version of the note states the labor share as 0.64 in one sentence" (a factual error attributed to them). After: removed. Runner-up: none of the original sentences overstated the authors.

**Skeptic's strongest objection.** Every behavioral input to the 1.8% figure (task length, time with AI, how workers split their week) is the developer's own model grading conversations with itself, validated only on a different prompt in one domain, so the headline is a model's opinion multiplied by wage data, published by the firm whose product it credits. The note now equips the reader to judge this (estimated vs measured paragraph, validation-scope paragraph, the authors' own "lack real-world data" quote, and the later downward revision).

**Roles skipped.** Interpretability researcher: no claims about model internals. (Last question kept: links go to the Economic Index, the January 2026 report, and Clio.)

**Pre-mortem.** A reader cites "AI saves 80% of task time and adds 1.8% to US productivity growth" as a measured finding. Addressed: the summary and body now say the times and task shares are Claude's estimates, only wages are measured, and the same team later lowered the figure.

**Numbers and quotes checked (PDF pages from footers).**
- Method p. 5: 100,000; Free/Pro/Max; median per task. OK.
- Validation pp. 6 to 8: 1,800 per variant, r 0.89 to 0.93, Figure 2 caption wording; JIRA 1,000 tasks; rho 0.50 / 0.67; 0.44 / 0.46; 0.39 / 0.48; "directional information"; "much more compressed". OK.
- Results pp. 2, 3, 10, 12, 13: 90 min, 1.4 h, 80%, $55, $54, 84%, 81%, 20%, 95%, 50 to 95%, 90% healthcare, 56% hardware; 2.0/1.8/1.7/1.6 h; 0.3 to 0.5 h; $133/$119/$8; r = 0.8 (Fig. 5); 4.5 h in 11 min, $115; 87%; $31 and 80%; RCTs 56/40/26/14/negative. OK.
- Aggregate pp. 14 to 17, 21: 23% programmers; 1.8%; 2.1% since 1947, 1.8% since 2019; 0.6; 1.1% / 1.08%; Filippucci et al.; 19%, 6%, 5%, 4%, 3%; "an exercise"; lower-bound sentence; footnotes 1 to 4. OK.
- Prompts pp. 23 to 25; limitations pp. 19 to 20. OK.
- January 2026 report, Chapter 4 and footnote 6: 0.02%, "because it replicates our previous results", roughly 5 points, 1.2 / 1.0, 0.7 to 0.9 at elasticity 0.5; "minimally modified versions" (Chapter 2); "No access to AI tools" (online appendix 2.2.2). OK.

**Internal inconsistencies in the source (memo only).** Body text names the second prompt variant "skilled professional" while the Figure 2 caption says "human worker" "competent in the relevant field" (note follows the caption). Overview "80%" vs median conversation 84% vs median task 81%; "$55" vs "$54"; "This would double" (p. 3) vs "nearly double" (p. 15). The "approximate lower bound" sentence (pp. 16 to 17) sits oddly beside "not a prediction".

**Could not verify / not read.** The JIRA dataset is not named, so it could not be checked. Acemoglu (2024), Filippucci et al. (2024), the RCTs: not read (note already says so). Outside work: searches found only press coverage (CIO, "an element of Claude marking its own homework"; The Decoder; MIT Sloan ME; Time) and a Hacker News thread; no paper, preprint or forum critique or replication found. None read in full; none cited.

**Collection page / evidence map contradictions.** None found (collection page lists the note by title and date only; the evidence map does not cite it).

estimating-ai-productivity-gains-from-claude-conversations	research-1	economics-1: fixed false "0.64" claim (footnote marker); added estimated-vs-measured inputs, validation scope, Jan 2026 revision (threshold, 1.2/1.0)


## preparing-for-ais-economic-impact

### Review memo: preparing-for-ais-economic-impact

**Verdict:** ship after fixes made.

#### Version of record

The anthropic.com post (research/economic-policy-responses), dated 14 Oct 2025, fetched live on 12 Nov 2026; every number and the disclaimer sentences match the vault extract (fetched May 2026). No technical version exists. The post links its delegation claim to the full September 2025 report, not to the summary post.

#### Blind summary (written before reading the note)

1. Question: which policy tools could respond to AI's economic effects, given uncertainty about their scale and speed.
2. Method: none empirical; a curated list of nine idea categories from outside economists and policy researchers (several on Anthropic's Economic Advisory Council or at its symposium), sorted into three qualitative scenarios.
3. Content: training grants ($10,000/yr, Ball and Cass), training tax reform ($5,250 cap, Sharfuddin), corporate loopholes (Gamage), permitting (Anthropic's own advocacy; "10 years or more", "4-6 years"), Automation Adjustment Assistance (~$700M/yr, Mittal and Manning), token/compute taxes (Lockwood and Korinek; Anthropic says they deserve study despite hurting its revenue), sovereign wealth funds and an AI Bond, VAT (6 of G7, 37 of 38 OECD), business wealth tax (Gamage). Commitments: $10M to the Economic Futures Program, symposia.
4. Main limitation: no evidence for or costing of any proposal; selection process undisclosed; the one empirical premise (rising delegation) is the developer's own measurement, and the post forecasts it will accelerate.
5. Takeaway: policymakers should start studying responses now, matched to scenarios.

**Differences from the note:** the note said the post "makes no forecasts"; it does ("we expect this trend to accelerate"). It linked the delegation claim to the summary post rather than the report the post links. It did not report that the delegation measure was later revised, the advisory-council ties of four contributors, or Anthropic's later Economic Policy Framework.

#### Edits (one line each)

- Opening: delegation claim now linked to the full report note; added the post's forecast; added the later revision (27% to 39% spans a classifier change; January 2026 report: 32%, "overstated").
- Second paragraph: no evidence evaluates any idea; the note separates empirical claim, outside proposals, and Anthropic's positions and commitments.
- Organization: disclosed advisory-council members (Cowen, Marinescu, Korinek, Horton) and the symposium origin of the training-grant proposal; selection process not stated.
- Permitting: the post's unsupported assertion that delay "will slow productivity and job growth" marked as an assertion.
- VAT: Horton's "non-distortionary and to an extent, self-enforcing" attributed as his characterization.
- Interests: commitments labeled as commitments, not results; new "Later position" paragraph on the June 2026 Economic Policy Framework (5%/10%/unprecedented unemployment scenarios, $350M including a $200M Economic Futures Research Fund; training grants, retention incentives, sovereign wealth models), with the note saying only the summary page was read.
- Limitations: corrected "makes no forecasts"; added the interest asymmetry (the one adopted proposal eases Anthropic's infrastructure; the one flagged as against its interest is endorsed only for study).
- RQ2 and RQ4 bodies updated with what later work shows (not renumbered).
- How it connects: report note linked, January 2026 report added.
- References: added the framework summary page.

#### Sentence the authors would most object to

Before: none strongly; the closest was "The post makes no forecasts", which understated the post's own claim. After the edit, the sentence most likely to draw objection is the new interest-asymmetry sentence in Limitations; it is stated as a fact about the post's framing (which proposal is adopted, which is only "worth study"), not as a motive.

#### Skeptic

Strongest objection (interest and legitimacy): a frontier developer curating which economic policies get publicized, drawing on its own paid advisory council and symposium, adopting as its own only the proposal that eases its infrastructure buildout, and motivating the exercise with its own usage measure that was later revised. The note now reports the facts needed to judge this (who contributed and their ties, what is adopted versus "for study", the undisclosed selection, the revised premise) without arguing it.

#### Roles skipped

- Empirical methodologist: no measurements in the post; applied only to its one empirical premise (the delegation trend), via the September and January reports.
- Interpretability researcher: no model internals. Section-independence question applied.
- Alignment researcher: no AI-safety threat model or model; "later work" question applied (January 2026 report, June 2026 framework).
- Treated as a normative/policy document per the guide: quotes checked exact, own hedges kept, intent kept apart from evidence, process and authority reported.

#### Pre-mortem

Most likely way the note misleads: a reader takes "users are increasingly delegating full tasks" as established, or takes the nine ideas as Anthropic's positions. Both checked first: the first is now qualified with the revision; the second was already handled and is reinforced with the later framework.

#### Numbers and quotes checked against the source

- "increasingly likely to delegate full tasks to Claude"; "we expect this trend to accelerate"; "from across the political spectrum"; "don’t necessarily represent Anthropic's own policy positions"; "consistently advocated"; "10 years or more"; "4-6 years"; "approximately $700 million annually"; "deserve serious study, even though they would directly impact Anthropic's revenue and profitability"; "low-rate business wealth tax"; "will slow productivity and job growth"; "non-distortionary and to an extent, self-enforcing" (all exact); $10,000; $5,250; six of G7, 37 of 38 OECD; $10 million; DC September, London November.
- January 2026 report: directive 32%, "overstated how quickly it was materializing" (v4 PDF, Chapter 1).
- Framework page: 5%/10%/"unprecedented unemployment", $350M, $200M fund, $150M fellowship, training grants and retention incentives in the 5% scenario, sovereign wealth models in the last.

#### Not verified / found but not read

- The full Economic Policy Framework document (linked from the summary page): not read; whether token or compute taxes appear in it is unknown.
- The June 2026 date rests on press coverage (Gizmodo, dated 11 June 2026, saying released "on Wednesday"); the summary page itself is undated.
- The outside proposals the post cites (American Compass, Mercatus, Gamage, Mittal and Manning, Lockwood and Korinek, Centre for British Progress) were not read, as the note already says.
- Critiques: only an AI-generated blog post ("Anthropic's Economic Policy Theater", hz1ulqu01gmnzh4.github.io, 24 Oct 2025) and news coverage found; not read or cited.

#### Collection page / evidence map

No contradictions found (the collection page lists the note by title only; the evidence map does not cite it).

#### Ledger

preparing-for-ais-economic-impact	research-1	forecast corrected, delegation premise revised (Jan 2026), advisory-council ties, June 2026 framework, interest asymmetry


## the-anthropic-economic-index

### Review memo: the-anthropic-economic-index (Handa et al., arXiv 2503.04761v1, with the post of 10 February 2025)

**Verdict:** ship after fixes made.

**Version of record.** arXiv 2503.04761v1 (submitted 11 February 2025; PDF built 9 March 2025) is the only arXiv version. Searches found no conference or journal version as of November 2026. The Anthropic-hosted PDF (`Economic_Tasks_AI_Paper.pdf`, 10 February 2025, linked from the Hugging Face README) differs from v1 only in wording: "clusters" became "tasks" once in Section 3.4, and "exposure" became "usage" three times in Appendix G. The post (anthropic.com/news, also now at /research) matches the vault extract; the live page was checked.

**Blind summary (from the arXiv PDF, before opening the note):**

1. Question: which O*NET tasks and occupations do Claude.ai conversations involve, how deeply within occupations, and in what collaboration pattern?
2. Method: Clio, using Claude, classifies 1M Claude.ai Free and Pro conversations (16 to 23 December 2024) through a three-level hierarchy (12 / 474 / 19,530 tasks) to O*NET tasks, after a Claude 3.5 Haiku screen for occupational relevance; tasks are kept only with at least 15 conversations from 5 accounts; tasks are mapped to occupations with counts split equally. Separate facets: skills (500K, January 2025), five collaboration patterns, model type.
3. Results: Computer and Mathematical 37.2% of conversations, Arts and Media 10.3%; 36% of occupations show use in at least 25% of tasks, 11% at 50%, 4% at 75%, 57% at 10%; use peaks in the upper wage quartile and Job Zone 4 (ratio 1.50); 57% augmentative and 43% automative.
4. Main limitation: one platform, one-week snapshots, model-made labels with modest human checks (150 per check, 86% acceptable at the O*NET level), no view of how outputs are used or who the user is.
5. Main claim: a task-level, automated, repeatable measurement of AI use; current use is concentrated in some tasks within occupations rather than whole jobs.

**Where the note differed.** The note was accurate on every number checked and already carried most caveats (sample frame, screening, thresholds, the dietitian example, Appendix G correlations). It differed from my summary in five places: it did not say which model produced the labels (only the screen is named in the paper); it gave the 57/43 split as "across conversations" although "None" labels are excluded; it reported the human checks without saying they were acceptance judgments by an unstated number of reviewers; it set Eloundou's "80% of workers" against "57% of occupations" without noting the unit mismatch; and it reported the September 2025 rise in directive use (27% to 39%) without the classifier change behind it.

**Edits made:**

- Opening: v1 is the only arXiv version; no peer-reviewed version found; Anthropic-hosted PDF differs only in a few words (Section 3.4, Appendix G).
- New paragraph after the mapping steps: every label is model-made; only the screening model is named (Claude 3.5 Haiku); the March 2025 post is the source for the earlier use of Claude 3.5 Sonnet; wage data come from a third-party scrape of O*NET (Kilbourne-Quirk, 2019; Appendix B.3, footnote 10).
- Depth section: the threshold (15 conversations, five accounts) and the one-week 1M sample now stated in the section, so it stands alone.
- Automation section: 57/43 is among conversations given a pattern; these are the paper's operational chat categories, not automation of jobs; released CSV gives None 2.9%, and excluding None reproduces 57.4/42.6 (our arithmetic); the six rows sum to about 84%, unexplained.
- Eloundou comparison: unit mismatch (workers versus occupations) marked as the note's observation.
- Human checks: acceptance judgments, number of reviewers and inter-rater agreement not given, feedback conversations "likely" differ from regular use; these are the one place people saw conversations.
- New bullet: no confidence intervals, sampling error or repeated runs reported.
- Robustness bullet: released file has 3,514 tasks with nonzero share, about 18% of 19,530 (our count).
- Prompts section: the post's "without human researchers being able to see the original conversations" qualified by Appendix C.
- Limitations: verification and interest paragraph (own product, own authors, only aggregates released; task share is not an adoption rate); "Outside comparison" paragraph on Bick, Blandin, Deming and Schumacher (2026).
- Later reports: the September 2025 report's footnote 4 (V3 classified with Claude Sonnet 4; rerun with Claude 3.7 Sonnet gave 45% automation rather than 49%); the V1 to V2 classifier change was not rerun in any report found.
- Research question 4: one sentence noting Bick et al. compared survey and chat task shares without user-level linkage (not renumbered).
- References: dataset folder; Bick et al. (2026); the September 2025 report with location.
- Summary frontmatter: "among conversations given a collaboration pattern, 57% augmentative".

**Sentence the authors would most object to.** None was overstated against the paper; the closest was "Across conversations, 57% are augmentative and 43% automative," which the authors' prompt and released data qualify. After: "Among conversations given one of the five patterns, 57% are augmentative and 43% automative ... These are the paper's operational categories for how a single chat proceeds, not measures of whether a job or task is automated in the economy." (The authors might object to the second sentence as obvious; it addresses the most common misreading.)

**Skeptic's strongest objection:** a classifier that sees only the chat, not the user's occupation, assigns many chats to generic task statements, so occupation shares built by mapping tasks to O*NET occupations misattribute use; and Bick et al. find the Claude task shares correlate only 0.34 with a representative worker survey, with use far more concentrated (top ten activities 46.0% against 22.2%). The note now reports this, the paper's own "not a professional" caveat, the acceptance-based validation and the absence of uncertainty, so a reader can judge it.

**Roles skipped:** interpretability researcher (no claims about model internals); its last question (mental-state language) checked: none. Alignment researcher: largely not applicable (no threat model; production usage study); its "later work" question applied (September 2025 report, Bick et al.).

**Pre-mortem:** a reader cites "57% of AI use is augmentation" or "36% of occupations use AI for a quarter of their tasks" as facts about the economy or about workers, rather than shares of one week of Claude.ai Free and Pro chats classified by Claude with a 15-conversation threshold. The depth threshold, the operational definition of the patterns, the None exclusion and the share-is-not-adoption point are now in the sections where the numbers appear.

**Checked against the source:**

- Abstract and Section 1: "over four million"; 36%, 4%, 57/43; "nearly half of all total usage"; Hugging Face link (footnote 2).
- Section 2: Webb, Eloundou descriptions.
- Section 3 intro and 3.1: December 2024 and January 2025 data; footnote 4 (business customers excluded); dietitian caveat; 37.2%, 10.3%; Figure 4 caption and text (36%, 11%, 4%; Foreign Language and Literature Teachers 75%, Marketing Managers 50%, Physical Therapists 25%); footnote 5 thresholds.
- Section 3.2: 35 skills; Active Listening caveat. Section 3.3: wage peak; Job Zones. Section 3.4: Table 1, Figure 7, "may be even higher", Directive / Feedback Loop / Validation descriptions. Section 3.5: Opus and Sonnet; footnote 7.
- Section 4.1: all five limitations; 7-day snapshots (footnote 8). Section 4.2: Webb 90th percentile; Eloundou 80% versus 57%; "lower than predicted but potentially trending toward their forecast".
- Appendix B.1: embedding model, k-means neighborhoods of 40, shuffling, hierarchy 12/474/19,530, Claude 3.5 Haiku screen, thresholds, k=3 "qualitatively similar", equal split. B.2 (Figure 10), B.3 (footnote 10), B.4 (0.1% None), B.6 (54% / 46%), B.7 (23%; 5 to 10%).
- Appendix C: 150 each; 95.3, 91.3, 86, 90.7; feedback-conversation sample and its caveat; viewing of feedback conversations.
- Appendix D.2 Table 2: 0.23/0.57/0.40; 9.40/12.06/0.78; 16.50/17.63/0.94; 54.45/36.33/1.50; 19.43/33.41/0.58.
- Appendix E: sample sizes and dates. Appendix F: prompts F.1 to F.4 quotations ("possibly involve an occupational task", "to identify which task is performed by the assistant", "Use 'None' liberally", "ALL skills exhibited by the assistant").
- Appendix G: 2.8M, 28 November to 18 December 2024; correlations 0.95/0.95/0.82, 0.70/0.58/0.46, 0.47/0.22/0.18; Figure 25 (<20%), Figure 27 (4.8).
- Post: bullets, 37.2%, 0.1% farming, 3.4% of workers (alt text), 57.4 / 42.6 and subtypes (alt text), caveats, "don't argue", footnote 1.
- Released data (`release_2025_02_10`): `automation_vs_augmentation.csv` (rows sum to 84.21; None 2.90; excluding None gives 57.4 / 42.6 and the five subtypes in the alt text); `onet_task_mappings.csv` (3,514 tasks).
- September 2025 report PDF: Chapter 1, 27% to 39%, footnote 4 (Sonnet 4 versus Sonnet 3.7; 45% versus 49%).

**Could not verify / not read:** why the first release's collaboration file sums to 84% (not documented). The CEPR VoxEU column by the same authors ("Measuring what work generative AI does: survey evidence versus chat logs") returned 403 and was not read; the working paper was read instead. Tomlinson et al. (2025, arXiv 2507.07935, Microsoft Copilot) positions itself against this paper; found, not read. Chatterji et al. (2025, OpenAI) not read. Bick et al. Sections 3 to 5 (adoption indexes, exposure scores, individual determinants) were skimmed; Sections 1, 2, 7 and 8 read in full; the note relies only on Section 7.

**Statements on the collection page or evidence map contradicted by these edits:** none found. The collection page lists the note by title only; the evidence map does not cite it.

the-anthropic-economic-index	research-1	review: v1 only version; classifier models named; 57/43 excludes None; validation is acceptance-based; no uncertainty; Bick et al. 2026 survey comparison; Sept 2025 classifier caveat


## Final check

### Final check: economics-1

Worktree `wt-lib-economics-1` (branch lib-economics-1), nine notes. Downloads in `dl/economics-1-check/`.

#### Outside sources

- **Bick, Blandin, Deming and Schumacher (2026), St. Louis Fed WP 2026-017** (DOI resolves to the FRASER PDF; current version 25 August 2026, first 27 April 2026). Verified: Section 7.2 correlation 0.34 (RPS vs Anthropic, 332 IWAs); top ten IWAs 46.0% Anthropic vs 22.2% RPS; "will misattribute genAI use across occupations" (end of 7.2, about Handa et al.); generic-activity/editing argument; footnote 7 (March 27, 2025 release); Deming is an author of Chatterji et al. (2025, OpenAI). Survey asks about each occupation's ten most important Detailed Work Activities. New finding: Appendix C says they used `task_pct_v2.csv`, i.e. the second report's (Claude 3.7 Sonnet) sample. Corrected accordingly: the first-paper note now says the release holds the second report's sample, not the paper's, and its RQ4 no longer says "this dataset"; the 3.7 Sonnet note names the file (this also answers that reviewer's open question).
- **Strauss (21 January 2026), Asimov's Addendum, doi:10.59350/x8ber-ftn70.** Verified: date, author, title; about the January 2026 report; three income bands; middle-income slope 0.44 vs pooled 0.71; about 17% explained once the Seychelles is removed; similar slope on the earlier dataset; "Claude is not the whole AI market"; relative measure; code on GitHub. OK.
- **Economic Policy Framework summary page** (anthropic.com/policy-on-the-ai-exponential/epf). Verified: 5% / 10% / "unprecedented unemployment"; $350M; $200M Economic Futures Research Fund as "an evolution" of the Economic Futures Program; $150M fellowship; training grants and retention/redeploy incentives under 5%; sovereign wealth models in the last scenario. June 2026 date: Gizmodo not found, but Fortune (11 June 2026) and other coverage date the release to June 2026. OK.
- **arXiv 2511.15080 v1.** Submitted 19 Nov 2025, single version; `cmp` shows the arXiv PDF byte-identical to the vault Economic-Index.pdf. arXiv author order: Appel, McCrory, Tamkin, McCain, Neylon, Stern. Corrected the author order in the new September-report references in `anthropic-economic-index-insights-from-claude-3-7-sonnet` and `the-anthropic-economic-index` (they had Stern before McCain and Neylon; the geographic note's own reference was already right).
- **January 2026 report (v4 PDF in the vault).** Verified: 1.8 to 1.2 (Claude.ai) and 1.0 (API); "from 1.8 to about 1.0" in the overview; 0.7 to 0.9 at sigma 0.5; directive fell 7pp to 32%; "the August spike overstated how quickly it was materializing"; footnote 6 "because it replicates our previous results", "from Fall 2025", roughly 5 points; "minimally modified versions"; "a small set of transcripts", one human researcher; Gini 0.37 to 0.32; authors list matches the references.
- **March 2026 Learning curves report.** "5-9 years, rather than 2-5" ("Revisiting geographic convergence"); author list matches the reference.
- **Hugging Face releases.** `release_2025_02_10` and `release_2025_03_27` collaboration files: v1 rows sum to 84.21, None 2.90; v2 sums to 100, None 3.24; excluding None reproduces 57.4/42.6 and the note's v1-to-v2 subtype shares (23.3 to 28.0, 31.3 to 24.8, 2.8 to 4.1, 27.8 to 30.4, 14.8 to 12.7; augmentation 57.4 to 56.9). `release_2025_09_15` API raw file (4 to 11 Aug): directive 66.30, feedback loop 11.08, learning + task iteration + validation 12.41, none 10.21, not_classified 14 records; total about 945k. OK.

#### Spot-checks

1. Software development "only 13%": the key-findings bullet does say "only 13% identified as enterprise-relevant applications"; "nearly 20% higher" and "half of the interactions" wording confirmed. The note's mislabel reading is hedged and attributed. OK (figure values taken from the reviewer's rendering).
2. September report Figure 2.11 (rendered from the arXiv PDF, p. 27): y "Automation % residuals", x "Anthropic AI Usage Index residuals", x range about -2 to 5, beta -3.112, R² 0.394, p < 0.001, at least 200 observations. Both axes in levels, so the "units, not rounding" reading and the "-2 to 5" range hold.
3. Productivity "0.6": the live page HTML has `0.6<sup>4</sup>`; no "0.64" on the page. Removal correct.
4. Evidence map line 124: the report says "a simple classifier performed better than a nuanced, complex classifier when compared to human ratings" (Chapter 2). Accurate; still cited under "What has been measured about the wording of principles and instructions" / "Wording in evaluation and measurement", the right question.
5. Software development: clarified a sentence that said "the labeled subtypes sum to 48.8% automation" right after listing augmentation subtypes; now "The two automation subtypes (Directive and Feedback Loop) sum to 48.8% ...". Arithmetic (27.5 + 21.3; 43.8 + 35.8) checked.

#### Consistency

1. "1% ... roughly 3%": `economic-index-us-and-global-economy` (Collaboration by country; Differences "Units and variables") and `economic-index-geographic-and-enterprise-adoption` (Figure 2.11 paragraph) both describe it as a units mismatch; the old "rounding" wording is gone. `preparing-for-ais-economic-impact` does not mention it. One clause added for alignment in the geographic note's "summary post" connection: before "with some figures rounded differently or read from the report's charts." After: "... read from the report's charts, and the Figure 2.11 regression restated in units the figure does not use."
2. Cross-note: `preparing-for-ais-economic-impact` (in this batch) now links the delegation claim to the full report and carries the January 2026 revision. Not edited, in economics-2: `how-australia-uses-claude` (line 63 attributes the cross-country income relationship to the summary post `economic-index-us-and-global-economy` rather than the report; it relies on the September income finding).
3. Collection page: these notes appear only in the by-year list (titles and dates unchanged); no economics thread section yet; no contradiction. Evidence map: only `anthropic-economic-index-report-economic-primitives` is cited (line 124), still accurate.

#### Style and tests

No em-dashes or banned words in added text; headings spaced; no nested lists; all new `[[links]]` resolve. checks.py: CHECKS OK (485 pages, 0 bad; 629 assets, 0 missing; test_search 471 articles, 0 failures; test_parity 1518 queries, 0 differ). The one em-dash warning is in `claude-mythos-preview-system-card.md`, outside this batch and unchanged.

#### Ledger lines (pages changed outside the thread's notes)

None; all edits are in the thread's notes.


