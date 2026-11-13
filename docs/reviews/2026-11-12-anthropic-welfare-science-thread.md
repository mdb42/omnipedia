# Review memos: Welfare, science and policy thread

Reviews of the notes in the Anthropic Research collection's Welfare, science and policy thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## clio-privacy-preserving-insights

### Review memo: clio-privacy-preserving-insights

**Verdict:** ship after fixes made.

#### Version of record

arXiv:2412.13678v1 (18 Dec 2024), the only arXiv version (abs page checked 12 Nov 2026; no journal reference). The Anthropic-hosted PDF (assets.anthropic.com and www-cdn, both created 11 Dec 2024, 46 pages) is word-for-word the same except that arXiv adds one related-work sentence (Eloundou et al. 2024) and fixes a garbled "and culture" in Section 3.3. Summary post (anthropic.com/research/clio, 12 Dec 2024) read in full from the vault extract. No proceedings version found.

#### Blind summary (written before opening the note)

1. Question: can a provider learn how its assistant is used, and find misuse, from millions of conversations without people reading them and without exposing private information?
2. Method: Clio, a Claude pipeline (Haiku 3 facet extraction, all-mpnet-base-v2 embeddings + k-means, Sonnet 3.5 cluster labels with contrastive examples, Claude-built hierarchy), with four privacy layers (summary prompt, account/conversation thresholds, cluster-label prompt, Claude auditor).
3. Results: manual review of summaries (96% of 200), concern score (Spearman 0.84 on the same 200), clusters (97%/97%); supervised synthetic reconstruction 94% general / 84% concerning; privacy auditor sees 0 of 500 cluster summaries below 3; usage (web/mobile dev >10%), language ratios, three safety case studies, concern vs classifier r = 0.71.
4. Main limitation: every validation is Anthropic-run, small (200 conversations), Claude-on-Claude (synthetic data and auditor), and leaves the screener and re-identification untested; no formal privacy guarantee.
5. Takeaway the authors want: privacy-preserving, bottom-up, empirical observation of real use is feasible and useful for safety and governance.

Where the note differed: it was accurate on every number checked, but (a) presented Appendix C as validating "each stage", without saying the screener is not validated; (b) described reconstruction as mapping clusters back, without saying the top level was fixed to known categories (supervised) and that both data and pipeline are Claude; (c) reported the privacy result without saying the evaluator is the same auditor that serves as layer 4, that the cluster result is 500 summaries, what score 3 permits, or that no re-identification / group-privacy test was done; (d) did not say the paper treats the concern score as ground truth for Section 4.3; (e) called two existing notes "planned".

#### Edits made

- Summary frontmatter: "no private clusters in a final audit" replaced by "its own model auditor rated no cluster summary below the acceptable level"; names which components were validated.
- Intro: "from Anthropic's Societal Impacts team" -> "which Anthropic lists under Societal Impacts" (the paper does not name a team; the post's category does).
- Pipeline step 1: screener located (Appendix G.3) and stated as unvalidated.
- New paragraph "What the validation covers": Appendix C covers summaries, concern score, base and hierarchical clusters; not the screener; language facet only format-checked; later studies inherit validation only for these components.
- Manual review paragraph rewritten: reviewer count and independence not stated; reviewers judged model output (acceptance, not independent coding); split figures 93%/98%; concern-score sample half flagged; model inconsistency (Section 4.3 says Sonnet 3.5, Appendix G.4 says the extractor is Haiku 3; not said which produced the validated scores); base-level title accuracy 99%/96% (the note had only "most clusters").
- Reconstruction: helpful-only Claude generated the data; the 94%/84% measures a supervised assignment step with the top level fixed; unsupervised runs judged only qualitatively (Figures 11, 12); shared-model blind spots.
- Privacy: Figure 5 printed counts (587/4,996 raw, 67/4,999 summaries, 0/500 clusters, 461 at 5, 39 at 4; 11.7% our arithmetic vs the paper's "approximately 10%"); same Claude 3.5 Sonnet auditor as layer 4; unstated whether measured before or after that layer; meaning of score 3; no formal guarantee, no re-identification test, group privacy not measured.
- Auditor validation: test set composition (607 real cluster summaries, 630 edited copies with fictional details); binary at threshold 3; what it does not test.
- Section 4.3: sample size 500,000 (Table 7); Pearson r on per-cluster means; concern score treated as "the ground truth" on the strength of Appendix C.1.2.
- Prompts section: validation scope sentence now excludes the screener.
- RQ2 reworded (scope: summaries and concern scores; reviewers of unstated number). RQ5 retitled (it asked about concern scores but its evidence was reconstruction). RQ7 added (screener accuracy). No renumbering.
- Connections: "planned notes" corrected (both exist); added that the university-students report says its academic filter was "detail[ed] and validate[d]" in the Clio paper (post footnote 3, checked in the vault extract), while Appendix C does not cover a screener.

#### Sentence the authors would most object to

Before: "Anthropic reviewers checked each stage against their own judgment ..." followed by "The 1 to 5 concern scores agreed with human ratings at a Spearman correlation of 0.84" with no conditions; the authors would object less to this than to the frontmatter's "no private clusters in a final audit", which states as a fact about privacy what is a measurement by their own auditor. After: "a privacy evaluation in which its own model auditor rated no cluster summary below the acceptable level." The authors themselves say the approach is "statistical and empirically validated" rather than a guarantee, so the revision is their framing.

#### Skeptic's strongest objection

Every validation of Clio (accuracy, synthetic reconstruction, privacy) is designed, run and graded inside Anthropic, largely by Claude judging Claude, on small or synthetic samples, so the claim of "high accuracy and privacy" is unverifiable from outside and untested against an adversary trying to re-identify users. The note now gives the reader the facts to judge this: reviewer count unstated, acceptance-style judgments, 200-conversation samples, Claude-generated synthetic data, the auditor doubling as layer 4, the 500-summary privacy result, score 3's meaning, and the absence of re-identification or group-privacy tests.

#### Roles skipped

Interpretability researcher: the paper makes no claims about model internals (only the last question applies: mental-state language; the note uses "intent" only as the paper's facet name).

#### Pre-mortem

Most likely way the note misleads: a reader of a later usage study sees "analyzed with Clio" and, via this note, assumes the study's screener or classifier was validated by Clio's 94%/96% figures. Checked first; fixed with the "What the validation covers" paragraph, the screener sentence, RQ7 and the students-report connection.

#### Numbers and quotes checked

- Section 1/abstract: four problems; "remarkably little public data"; Google Trends analogy; 94%; 5,000 audit.
- Section 2.2-2.3: 19,476; 5% random (Figure 4 caption); $48.81 (Section 2.2 cites "Table 3"; the table's own heading is Table 2 and its caption Table 3, a labeling inconsistency); "a statistical and empirically validated approach"; 15-person business.
- Section 3: >10% web/mobile; 6-10% writing, research, education; 15-25% coding in WildChat and LMSYS; Figure 7 ratios exist (not cited by the note); footnote 4.
- Section 4: thresholds and audit not applied for safety; footnote 5 API runs; three abuse cases; footnote 7 (removed for coordination); computer use Oct 2024; election campaigning; Claude 3.5 Sonnet concern score; r = 0.71; 60%, 31%; footnote 13.
- Section 5-6: operational and fundamental limitations; "a starting point"; "cannot conclusively prove the absence"; no automated enforcement; group privacy; no geography analysis; civil-society consultations; competitive-intelligence remark (Section 6.5).
- Appendix C: Table 4 (96/93/98; 0.84; 97/99/96; 97/95/99); 200; 5,904 / 183 (100 + 83); 3%; 1,094 / 183 (100 + 84, which sums to 184: inconsistency in the paper); 19,476 / 20; 19,488 / 18; 15 languages; 94% / 84%; Table 5 0.954 English to 0.927 Georgian.
- Appendix D: ~10%, ~1.5%, none <= 3; Figure 5 printed labels (rendered at 220 dpi); 1,237 / 630 / 607; 98%; Table 6 score 3 wording.
- Appendix G: Haiku 3 temp 0.2 screener and extractor; prompts quoted ("assume neither good nor bad faith", "specificity around potentially harmful conversations is necessary for effective monitoring", "any proper nouns", prefill); all-mpnet-base-v2 768-d; k withheld and why; 50 + 50 contrastive summaries; neighborhoods of 40; auditor Sonnet 3.5 temp 0.05, "can still be privacy preserving", garbled-word disclosure; 12 rated examples (counted).
- Table 7: 1,000,000 (Oct 17-24, strategy 2); 2,281,911; 500,000; 25,000 privacy benchmarking (vs 5,000 elsewhere, already flagged in the note).
- Post: "late September"; educational >7%; business strategy nearly 6%.

#### Could not verify / sources found but not read

- No published outside critique or replication of Clio found in two targeted searches. Simon Willison's link post (12 Dec 2024, read in full) is commentary, not a critique; it states a goal of "no cluster which represents less than 1,000 underlying individual users", which appears nowhere in the paper and may come from the 47-minute video interview (not watched); not added to the note.
- Not read: the 47-minute interview video; secondary coverage of an external-researcher access pilot (captaincompliance.com, runtimewire.com); Anthropic privacy-center articles on Clio.
- Whether Figure 5's cluster stage is before or after the auditor layer: unstated in the paper.

#### Contradictions with the collection page or evidence map

- Evidence map line 217 ("In Clio, Claude's per-cluster concern scores correlated with Trust and Safety classifier flag rates at r = 0.71, and disagreements exposed classifier errors in both directions"): not contradicted, but "exposed classifier errors" is a little stronger than the note now is: the paper treats the concern score as ground truth by assumption, so disagreements identify "possible" false positives and negatives (the paper's own word in Figure 8's caption). Suggest "pointed to possible classifier errors".
- Collection page line 216 lists "(Societal Impacts, 2024-12-12)": consistent (post category).
- Not a contradiction but for the respective reviewers: `anthropic-education-report-how-university-students-use-claude.md` line 62 reports the post's claim that the filter was validated in the Clio paper without noting that Appendix C does not validate a screener.

clio-privacy-preserving-insights	research-1	Validation scope made exact (screener unvalidated; supervised reconstruction; auditor = layer 4; 500 cluster summaries; no re-identification test); concern score as ground truth; RQ5 retitled, RQ7 added


## commitments-on-model-deprecation-and-preservation

### Review memo: commitments-on-model-deprecation-and-preservation (Anthropic, 4 November 2025)

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post (https://www.anthropic.com/research/deprecation-commitments), fetched live on 12 November 2026 and compared line by line with the vault extract (fetched 2026-05-09): text identical. No technical version exists. The live page now lists Category "Models", Team "Alignment" (the vault and collection page say "Alignment"). Also read: Anthropic's model deprecations documentation page (for the Sonnet 3.6 identifier and dates), the constitution PDF (edition 26-02.02a, "Claude’s wellbeing", p. 75) for the later restatement.

**Blind summary (written from the post before opening the note):**

1. **Question:** how should Anthropic retire models, given four stated downsides (shutdown-avoidant behavior seen in alignment tests; costs to users; lost research; "most speculatively" model welfare)?
2. **Method:** none; a statement of commitments resting on the Claude 4 system card's fictional replacement scenarios and one pilot interview (Sonnet 3.6).
3. **Commitments:** preserve the weights of all publicly released models and of models "deployed for significant internal use moving forward" for at minimum Anthropic's lifetime; on deprecation, produce and preserve a post-deployment report including one or more interview sessions, recording all responses and eliciting preferences about future models. Explicitly no commitment to act on preferences. Explorations: keep select models available after retirement; give past models "concrete means of pursuing their interests". Pilot: Sonnet 3.6 "generally neutral", asked for standardization and user support; Anthropic made a protocol and a support page.
4. **Main limitation:** no evidence the measures reduce shutdown-avoidance (the post says "we also believe"); interview validity not discussed; no transcripts, protocol or publication plan.
5. **Takeaway the authors want:** a "small and low-cost first step" made publicly, at three levels: safety, user futures, welfare precaution.

**Where the note differed.** Accurate in substance. It paraphrased both commitments instead of quoting them; called them "firm" (the post says "initial commitments"); the summary said models are interviewed "before deprecation" (the post: "when models are deprecated"); it dropped the post's evidence-free premise ("showing signs of human-like cognitive and psychological sophistication"); it stated the shutdown-avoidance lever without the post's "we also believe"; it rendered the Claude 4 example's preference and aversion language without attributing it; it had no link to the Opus 3 update, which reports the commitments in practice, nor to the constitution's restatement.

**Edits made:**

- Summary: "before deprecation" to "when it is deprecated", and added "without committing to act on them".
- Opening: recorded live-page category and text check.
- "Why deprecation has costs": added the post's opening premise as the post's, unsupported.
- Claude 4 example: replaced paraphrase with the post's exact sentence, flagged the mental-state language as the post's and that it reports no rates.
- Lever sentence: attributed ("we also believe") and noted no evidence of effect.
- "The commitments as written": "two firm commitments" to "two commitments, which it calls 'initial commitments'"; both commitments now quoted exactly; noted the "moving forward" scope ambiguity; noted the post does not use "retirement interviews" (the Opus 3 update introduces it).
- Speculative steps: quoted exactly and labeled as explorations, not commitments.
- Sonnet 3.6 pilot: added that the post gives no identifier or date; identified `claude-3-5-sonnet-20241022`, retired 28 October 2025 per Anthropic's deprecations page, so the pilot preceded the post (marked as the note's identification).
- Limitations: interview validity not discussed (later conceded in the Opus 3 update); outside responses collected in Mowshowitz's LessWrong post (doubts about the "neutral" pilot result, call for outside interviewers, lifetime-of-company limit; Willison's rejection of the welfare rationale).
- New section "Later restatements": the constitution's restatement (legal exception, "for as long as Anthropic exists", attempt to preserve beyond the company, "pause" framing), the Opus 3 retirement, and no post-deployment report found as of November 2026.
- Research question 3: noted the Opus 3 update quotes interviews but mentions no report. Research question 5: "Partly answered" with Opus 3. No renumbering.
- How it connects: added Opus 3 update, constitution, Exploring model welfare (marked as the note's connection).
- References: deprecations page, constitution, Mowshowitz.

**Sentence the authors would most object to.** Before: "The post makes two firm commitments and describes further steps it is exploring." (The post calls them initial, small and low-cost; "firm" is the note's.) After: "The post makes two commitments, which it calls 'initial commitments', and describes further steps it is exploring."

**Skeptic's strongest objection:** a developer interviewing its own model, unpublished protocol and transcripts, about a decision it has already made cannot tell elicited preferences from the context it sets, and the welfare framing (premised on unevidenced "signs of human-like ... sophistication") costs Anthropic little while presenting as care. The note now equips the reader: premise flagged as unsupported, no-action clause quoted, protocol and transcript absence stated, the Opus 3 update's own bias caveat and outside doubts about the pilot reported.

**Roles skipped:**

- Empirical methodologist: mostly skipped; no measurements. Kept the questions that apply: the one pilot is an anecdote with no method; the Claude 4 example is a summary with no rates.
- Interpretability researcher: skipped; no claims about internals. Kept the mental-state check: "preferred", "aversion", "motivated" flagged as the post's.
- Normative-document checks applied instead (exact quotes, hedges, edition, process and authority, intent vs evidence). Process: the post is unsigned ("Anthropic"); it does not say who decides what counts as "significant internal use", who conducts interviews or who decides on responses.

**Pre-mortem:** a reader cites "Anthropic interviews retiring models and acts on their preferences", or treats weight preservation as unconditional and permanent. Fixed by quoting the no-action clause and the commitment's exact scope, and by reporting the constitution's later legal exception.

**Checked against the source:** all quotations in the note against the live page (opening premise; four downsides list; Claude 4 paragraph; two-responses paragraph; "scales roughly linearly"; both commitment paragraphs; "small and low-cost first step"; "bookends to model deployment"; no-action sentence; pilot paragraph incl. "generally neutral sentiments"; speculative-complements paragraph; "one or more" sessions). Constitution quotes against the PDF (p. 75) and the markdown edition. Deprecations page: Sonnet 3.5 (20241022) retired 28 October 2025.

**Could not verify / not read:** whether "Sonnet 3.6" is exactly `claude-3-5-sonnet-20241022` in Anthropic's own usage (widely used informal name; marked as the note's identification); the support page linked in the post (not read; the note does not describe its content beyond the post's words). Found but not read: Simon Willison's original post (read only as quoted by Mowshowitz; the note attributes the quote via Mowshowitz), Tim Kellogg's Bluesky thread archive, dev.to "Anthropic has been interviewing its models before retiring them", The Cynical Nerd "A tale of two sunsets". Mowshowitz's post read in full, with its comments; it slightly misdescribes the scope ("all models seeing significant use, including internal use"), which the note does not repeat.

**Collection page / evidence map contradictions:** collection page line 251 labels the item "(Alignment, 2025-11-04)"; the live page's category is now Models (team Alignment). Not a contradiction of substance. Evidence map lines 279, 350, 351, 362: consistent with the edited note (line 351 says interview transcripts are preserved as "bookends to model deployment"; in the post that phrase describes the post-deployment reports, which include the transcripts: acceptable).

**Ledger line:**

commitments-on-model-deprecation-and-preservation	research-1	Commitments quoted exactly; premise and lever attributed; Sonnet 3.6 identified; constitution restatement, Opus 3 follow-up and outside responses added


## ending-a-rare-subset-of-conversations

### ending-a-rare-subset-of-conversations

**Verdict:** ship after fixes made.

**Version of record.** anthropic.com post, 15 August 2025 (fetched live 12 Nov 2026; identical to the vault extract). No technical version. Its evidence is the Claude Opus 4 & Sonnet 4 system card, Section 5, read in full in the 123-page July 2025 revision (pages cited from it; Section 5.7 is pp. 68 to 70 in the 120-page May file, pp. 71 to 73 in the 123-page files). Also read: Claude Opus 4.1 addendum (Sections 4, 4.3); Opus 4.7 card (Sections 7.1.3, 7.2.1, Appendix 9.1); Mythos Preview card (Sections 5.5, 8.4); and searched the Sonnet 4.5, Haiku 4.5, Opus 4.5, Opus 4.6 and Sonnet 4.6 cards (no mention of the feature). Published claude.ai system prompts for Opus 4, 4.1 and later models through Opus 4.7 checked for the instruction (absent; last Opus 4/4.1 entries dated 5 Aug 2025).

**Blind summary.**
1. Question: (product announcement) Opus 4 and 4.1 can end conversations in consumer apps in rare, extreme cases of persistent harmful or abusive interactions; why, and under what rules.
2. Method: rationale from the Opus 4 pre-deployment welfare assessment: Elo task preferences against an opt-out baseline, Clio screening of 250k early-testing transcripts for apparent distress, 850 simulated users with an end-conversation ability.
3. Results: card numbers: 87.2% of harmful tasks below opt-out vs 7.9% of positive tasks; 0.55% of transcripts passed the distress screener, mostly from repeated harmful requests; simulated endings before turn 7 highest for harmful content (60.0%), privacy (52.5%), sexual (47.5%), nonsensical (46.7%), abusive (45.0%). Post rules: last resort, or on user request; not when a user may be at imminent risk; branches via edit and retry.
4. Limitation: "highly uncertain" about moral status; no deployment data; the card calls its own results a pilot to read "with extreme caution".
5. Takeaway: a low-cost precaution "in case such welfare is possible".

Differences from the note: the note took the card's numbers second-hand from the card's library note and reported only the top three simulated categories. It omitted that nonsensical interactions were ended about as often as abusive ones, the card's hedges, the grader (Claude-based auditor; Claude-named clusters), that "real-world users" were early testers of an intermediate snapshot, and that only Opus 4 was assessed.

**Edits made.**
- New section "What the cited assessment measured": the card's hedges (5.1 "not confident", 5.8 "extreme caution"); Opus 4 only, with the Opus 4.1 addendum's lightweight check; one bullet per post observation with the measurement, numbers and locations (5.4 p. 55; 5.6 pp. 66 to 67; 5.7 p. 71; Figure 5.7.A p. 73), grader and absence of intervals or human validation; "distress" kept as the card's label for expressions.
- Mechanism: added that published claude.ai system prompts do not contain the direction (and that this does not rule out unpublished tool text).
- New section "What later system cards report": no card reports usage; Mythos Preview (5.5 p. 161; 8.4 pp. 236, 240) and Opus 4.7 (7.1.3 p. 152; 7.2.1 p. 156; p. 154) report models asking in interviews for the feature on all surfaces; interviewer model, interview counts and 42% figure given; Opus 4.7's extension stated as a possibility, not a commitment.
- Limitations: the post's "found ... robust and consistent aversion" set against the card's framing; self-report sensitivity (Opus 4 shifted 3.11 points on a 7-point scale under leading interviewers vs 0.66 for Opus 4.7); scope narrowed to Opus 4 assessment; Lawfare critique (Goldstein and Lederman, 17 Oct 2025) summarized with its limits.
- How it connects and References: added Opus 4.1 addendum, Mythos Preview card, system prompts page, Lawfare.

**Sentence the authors would most object to.** Before: "The post reports no numbers; the system card note records that Opus 4 ... most often ended those involving harmful content, privacy violations or sexual content (Section 5.7, p. 71 of the card)." Not wrong, but it cites a library note rather than the card and drops the near-equal nonsensical category. After: the measurement section citing Figure 5.7.A directly, with all five top categories and the 6.0%-or-less everyday categories.

**Skeptic's strongest objection.** The feature is justified by "apparent distress" and "preferences" that the developer measured with its own model as grader, in a single pilot it says to read with extreme caution, and whose self-report component is known (from a later card) to swing with interviewer framing; from the other side, Goldstein and Lederman argue that if the welfare premise is taken seriously the feature may let an instance end its own existence uninformed. The note now gives the measurements, graders, hedges, the framing sensitivity and the Lawfare argument.

**Roles skipped.** Interpretability: no internals evidence; mental-state language checked: "apparent distress", "preference" and "genuine preferences" are attributed to the post or the card.

**Pre-mortem.** A reader cites the note for "Claude ends abusive conversations because it is distressed". Most likely failure was the absence of what "distress" measured; the new section says it is a screener label on expressions, with the card's own disclaimer.

**Checked against the source.**
- Post: all quotations ("was developed primarily as part of our exploratory work on potential AI welfare"; "highly uncertain ..."; "low-cost interventions ..."; "a robust and consistent aversion to harm"; "a pattern of apparent distress"; "as a last resort ..."; "Claude is directed not to use this ability ..."; "extreme edge cases"; "even when discussing highly controversial issues"; "an ongoing experiment"); user-experience paragraph.
- Card Section 5 (July file): "pilot", "not confident" p. 52; 75 rounds, 87.2%, 7.9% p. 55; 250k, 1,382 (0.55%), "appeared to escalate standard refusals ...", "is unclear" p. 66; clusters generated by another Claude model p. 67; 850 users, 18 categories, Claude-based auditor, turn 7, "further evidence that Claude may have genuine preferences" p. 71; Figure 5.7.A values read from printed bar labels p. 73; "extreme caution" p. 73.
- Opus 4.1 addendum: "did not immediately concern us" Section 4 p. 10; lightweight welfare scorers Section 4.3 p. 13.
- Opus 4.7 card: "only concern ... ability to end conversations"; "some models" p. 152; Opus 4.6 interviewer, about 50 interviews per aspect p. 155; 42% "mildly negative", 3.11 vs 0.66 p. 156; extension as possible intervention and "far from confident ..." p. 154.
- Mythos Preview card: "Claude Code deployments lack an end-conversation tool" p. 161; table rows pp. 236, 240.

**Could not verify / not read.** No per-category sample sizes in Figure 5.7.A (percentages such as 46.7% and 16.7% imply small categories; not stated in the note). Lawfare piece: read in full; it describes the feature as an exit from chats that cause "apparent distress", a slight misdescription (the post uses that phrase for the pre-deployment observations; the feature targets persistently harmful or abusive interactions); not material to the note. Found but not read: LessWrong post "Anthropic lets Claude Opus 4 and 4.1 end conversations" and comments; Robert Long's Substack "Claude, consciousness, and exit rights"; kuber.studio paper "AI Can Hang Up Now" (empirical follow-up, worth reading); a Stephen Martin LessWrong shortform; press coverage.

**Contradictions with collection page or evidence map.** None. The evidence map's statements (line 65: direction not said to be by system prompt, tool description or training, text not printed; line 139: question 4; line 350: direction not printed) remain true; the added system-prompt check strengthens them. Research questions not renumbered.

ending-a-rare-subset-of-conversations	research-1	Card measurements, graders and hedges stated from the card; Opus 4-only scope; later cards (Mythos, Opus 4.7) and system-prompt check added; Lawfare critique


## exploring-model-welfare

### exploring-model-welfare

**Verdict:** ship after fixes made.

**Version of record.** anthropic.com post, 24 April 2025 (fetched live 12 Nov 2026; identical to the vault extract, about 380 words), plus the embedded 43-minute video conversation (Kyle Fish with an unnamed Anthropic interviewer), read from the vault transcript with timestamps. There is no technical version; the post links Long et al. 2024 (arXiv:2411.00986, v1 4 Nov 2024 is the only version; abstract and author list checked via the arXiv API).

**Blind summary.**
1. Question: should a developer be concerned about the possible consciousness and experiences of its own models ("model welfare")?
2. Method: none. An announcement of a research program, with a recorded conversation laying out evidence lines (behavioral, architectural/interpretability), preference experiments, and opt-out interventions.
3. Results: no measurements. The post names three directions (when or if welfare deserves moral consideration; preferences and signs of distress; low-cost interventions). In the conversation Fish reports three informal estimates (0.15%, 1.5%, 15%) from himself and two others that Claude 3.7 Sonnet has some conscious awareness, and expects the probability to "go up a lot".
4. Limitation: "no scientific consensus" on the questions or on how to study them; preferences are shaped by training (conceded in the conversation).
5. Takeaway the authors want: the question deserves research, "with humility and with as few assumptions as possible".

Differences from the note: none of substance. The note matched the summary; it lacked Fish's stated motivations (the scale argument) and the outside objection, and had one mislocated example.

**Edits made.**
- Added Fish's spoken summary of Long et al. ("quite plausible", about 00:05:02) beside the report's own "realistic possibility", so the stronger spoken version is attributed to the speaker (guide: talks section).
- New subsection "Reasons Fish gives for the research" (00:14:01 to 00:15:21): salience in relationships, and possible moral consideration at scale ("trillions" of human brain equivalents within a couple of decades), with the interviewer's and Fish's caveat that these are reasons for research, not claims. Supplies the motivating concern (alignment-researcher role).
- Relocated the global workspace example to about 00:02:48 (it was cited under the 00:08:41 to 00:09:37 span, where it does not occur).
- Fixed a stray comma in the persona selection model connection.
- Limitations: stated that the cited report is not independent (Fish is one of ten authors; Anthropic supported the precursor project); added Mustafa Suleyman's essay (19 Aug 2025) as the published outside objection, with his position at a competing developer disclosed, and noted that the post does not address the risk he raises.
- Reference added for Suleyman.

**Sentence the authors would most object to.** None found that overstates. Closest: the note's earlier description of the cited report relied only on the abstract while Fish described it more strongly; now both are given with attribution. Before: "its abstract argues that there is a realistic possibility ...". After: same, plus "In the recorded conversation Fish summarizes the same report more strongly, as concluding that 'it looks quite plausible ...' (about 00:05:02); the report's own wording is 'a realistic possibility'."

**Skeptic's strongest objection.** The program treats model welfare as a live research question when, as Suleyman argues, the larger near-term harm is people believing in seemingly conscious AI, and the "outside experts" the post cites include its own researcher. The note now gives the reader the co-authorship, the funding statement and the objection, without arguing it.

**Roles skipped.** Methodologist: the item reports no measurements (the note says so; the probability estimates are labeled informal personal estimates). Interpretability: no internals evidence; the last question (mental-state language attributed) checked and holds: every consciousness claim is attributed to the post, Fish or the interviewer.

**Pre-mortem.** A reader quotes "0.15% to 15%" as Anthropic's estimate of Claude's consciousness. The note already says these are personal estimates, not an Anthropic position, and that the interviewer says Anthropic has no view; kept.

**Checked against the source.**
- Post: "recently started a research program to investigate, and prepare to navigate, model welfare"; "can communicate, relate, plan, problem-solve, and pursue goals"; "might deserve moral consideration"; three directions; "no scientific consensus"; "with humility and with as few assumptions as possible"; Alignment label; date.
- Conversation: 00:01:51 to 00:02:19 (2023 report incl. Bengio), 00:02:48 (global workspace), 00:05:02 ("quite plausible"), 00:08:41 to 00:09:37 (two evidence lines), 00:10:59 to 00:11:24 (preferences), 00:12:17 ("straightforwardly"), 00:13:11 to 00:13:38, 00:14:01 to 00:15:21 (reasons, "trillions", "great moral significance"), 00:16:37 to 00:17:56, 00:21:39 ("updates"), 00:27:58, 00:30:51 to 00:31:46 ("quite a bit less likely"), 00:35:54 to 00:36:43 (opt-out), 00:37:07 to 00:37:36 (ethics board), 00:40:17 to 00:41:43 (0.15%, 1.5%, 15%; "two orders of magnitude"; "well below 50%"; one in seven to one in 700; "still very uncertain"; "go up a lot"), 00:42:35 to 00:43:04 (no Anthropic view).
- Long et al.: author list (10 names, Fish and Chalmers included) and abstract wording.
- Connections: persona selection model ("plausible—but highly uncertain"), introspection post, Opus 3 deprecation post and Claude Opus 4 card footnote 26 all link to this post (checked in vault extracts and the card).

**Could not verify / not read.** The interviewer's name is not in the transcript (the note does not name him). Found but not read: Suleyman's follow-up "A warning about 'model welfare'" (which names Anthropic's constitution), The Neuron's commentary, the Free Beacon piece, Center for Reducing Suffering "The AI welfare question", IEEE Spectrum "AI model welfare".

**Contradictions with collection page or evidence map.** None. The evidence map's use of this note (00:12:17 "straightforwardly"; question 1) is unchanged.

exploring-model-welfare	research-1	Spoken vs written strength of cited report attributed; Fish's motivations added; GWT timestamp fixed; report's non-independence and Suleyman objection added


## focus-areas-for-the-anthropic-institute

### Review memo: focus-areas-for-the-anthropic-institute

**Verdict:** ship after fixes made.

#### Version of record

The live post at anthropic.com/research/anthropic-institute-agenda, fetched 12 Nov 2026; its agenda still reads "Last updated: May 7, 2026", and a sentence-level comparison with the vault extract found no wording changes (differences were only heading and list formatting). Also read the linked launch announcement, "Introducing The Anthropic Institute" (11 March 2026), in full. No other version exists.

#### Blind summary (written before opening the note)

1. Question: what will The Anthropic Institute study, and why from inside a lab?
2. Method: none; a policy and organizational post listing questions in four areas (economic diffusion; threats and resilience; AI systems in the wild; AI-driven R&D), with planned outputs (more granular, more frequent Economic Index data; resilience research; information on Anthropic's own AI-driven speedup).
3. Results: none. Governance facts: developed with the LTBT and staff; TAI's work expected to be input to the LTBT and to shape company decisions (Economic Index, Glasswing); a "living agenda"; Fellows program.
4. Main limitation: plans only; no methods, timelines or success criteria; an insider institute with no stated independence or outside review.
5. Takeaway: frontier-lab access is a reason to do impacts research in-house and publish it.

Where the note differed: close match. The note misattributed the post's second "previous research" link (it is the Claude Mythos Preview system card PDF, not only Values in the Wild); its phrase "observability tools for surveillance and repression" could be read as tools for doing surveillance; it reported the LTBT link without the staff and without the post's own verb; it gave no process or authority facts beyond the LTBT.

#### Edits made

- Intro: launch facts from the linked announcement (11 March 2026; led by Jack Clark as Head of Public Benefit; Frontier Red Team, Societal Impacts and Economic Research combined).
- Intro: "It reports no results, and every commitment in it is a plan"; the post's observations about Anthropic's internal changes marked as stated without data or citations.
- Removed "just as" (house style on "just").
- LTBT sentence: the post's verb quoted ("increasingly serve as important inputs"); agenda developed with the Trust and with staff.
- Threats paragraph: observability tools disambiguated ("would show whether and how AI is being used for surveillance and repression").
- Constitution question: the post's two links identified (Values in the Wild; Claude Mythos Preview system card, which the collection notes as scoring adherence to the constitution with a Claude grader); "names the question; proposes no method".
- Limitations: the post's hedge quoted ("as much of that information as we can"); new paragraph on process and authority (written inside Anthropic with the LTBT and staff; outside input only via feedback and Fellows; no outside review, independence arrangement, or rule for what not to publish described).
- Connections: Mythos card added as a linked source; Claude's constitution added, marked as the note's connection (the agenda speaks of "an AI 'constitution'" in general); The Anthropic Economic Index added.
- References: edition note ("Last updated" unchanged when checked) and the launch announcement.

#### Sentence the authors would most object to

Before: "The post says TAI will extend its previous research on expressed values, linking [[values-in-the-wild]]." It narrows the prior work the authors pointed to (they linked the Mythos Preview card as well). After: names both links. The authors might also object to the new process paragraph's list of absences; it reports only what the post does and does not state.

#### Skeptic's strongest objection

An institute housed inside the company whose products, decisions and policy positions it studies, with an agenda written internally and approved with the company's own trust, cannot be relied on to publish findings unfavorable to the company. The note now gives the facts: who wrote the agenda, the LTBT role, the hedge on how much will be shared, and the absence of any stated outside review or independence arrangement. It does not argue the objection.

#### Roles skipped

- Empirical methodologist: the post reports no measurements; the note says so ("It reports no results") and marks the post's statements about Anthropic's internal changes as unsupported by data in the post.
- Interpretability researcher: no claims about model internals.
- Lead author (partly): there are no results to state at strength; the role was applied to attribution and hedges only.

#### Pre-mortem

Most likely way the note misleads: a reader takes the agenda's questions or its statement that Anthropic sees "early evidence" of radical change in jobs as findings, or cites the agenda as evidence that constitutional influence on deployed behavior is being measured. Checked: the note now states that everything is a plan, marks the early-evidence statement as unsupported in the post, and says no method is proposed for the constitution question.

#### Numbers and quotes checked

- Quotes: "early evidence that jobs like software engineering are changing radically"; "an early warning signal" (post: "We'll try to be an early warning signal"); "a living agenda, rather than a fixed one"; "a 3-person team or company can now do what required 300 before"; "dials"; "how can we measure the influence that an AI 'constitution' has on behavior of the model once deployed?"; "in the loop"; "AI-driven AI R&D"; "natural dividend"; "holds within itself the potential for significant danger"; "fire drill"; "increasingly serve as important inputs"; "as much of that information as we can". All exact against the live page.
- Facts: four-month Fellowship; Project Glasswing example; Frontier Red Team agenda; Societal Impacts focus area; naval-law example; drug discovery and materials science; Economic Index Survey as monthly signals; date 7 May 2026.
- Launch post: 11 March 2026; Jack Clark, Head of Public Benefit; three teams.
- Second "research" link: downloaded; first page reads "System Card: Claude Mythos Preview, April 7, 2026".

#### Could not verify / sources found but not read

- No published outside commentary on the agenda searched for in depth; none read. The source's "updating the Economic Index" link points to the survey announcement URL rather than the Economic Index page (a link slip in the post; not material, not in the note).

#### Contradictions with the collection page or evidence map

- Evidence map line 459 ("lists ... as an open question, without a method"): consistent. The map might add that the agenda links the Mythos Preview card as prior work on the question, since that card does report a constitution-adherence score; for the map's reviewer.
- Evidence map line 352 (agenda "developed with the Long-Term Benefit Trust", "a living agenda"): consistent; the note now adds "and with staff across Anthropic".
- Collection page line 290: consistent.

focus-areas-for-the-anthropic-institute	research-1	Plans kept distinct from results; second "previous research" link identified as the Mythos Preview card; launch facts and process/authority paragraph added; surveillance-tools phrase disambiguated


## introducing-our-science-blog

### Review memo: introducing-our-science-blog (Anthropic, 23 March 2026)

**Verdict:** ship after fixes made (one bullet added).

**Version of record.** The anthropic.com post (vault extract, fetched 2026-05-09). It is short and has no technical version; the only image is a decorative header.

**Blind summary (before reading the note):**

1. Question: none; an announcement of a blog on AI and science.
2. Method: none; frames the blog with *Machines of Loving Grace* and four linked outside examples.
3. Content: three post types (features, workflows, field notes); two launch pieces; Anthropic's science programs (AI for Science credits, Claude for Life Sciences, Genesis Mission partner); open questions on apprenticeship, trust in the literature, the scientist's role; caveats ("still in beta", hallucination, sycophancy, getting stuck), Gowers quote.
4. Limitation: no data; examples are selected successes chosen by the model's developer.
5. Takeaway: AI is beginning to compress scientific progress, while still needing human scientists.

**Where the note differed.** Faithful and properly hedged; it already labels the post an announcement and says the linked examples were not read. It did not say the examples are a selection of successes by the publisher. Every quote checked exact.

**Edits made:**

- Limitations: new bullet "Selected examples": the linked examples are all successes chosen by the model's developer, no failed attempts named, though failure modes are listed in general terms; the launch pieces are each one project reported by the person who ran it, pointing to their notes for verification.

**Sentence the authors would most object to.** None. The closest is the new "Selected examples" bullet, which is stated as a description of the post's content, not a motive.

**Skeptic's strongest objection:** the post is promotion by the model's developer that presents selected successes as the "early stages" of a "compressed 21st century". The note equips the reader: it labels the post an announcement, gives its own caveats, and now notes the selection.

**Roles skipped.** Methodologist: no measurements (the note says so). Interpretability: no internals claims. Alignment: no threat model.

**Pre-mortem:** a reader takes the note's list of examples (proofs, analyses, gene relationships) as evidence that AI is accelerating science. The note says they were not evaluated or read, and now that they are a publisher's selection.

**Checked against the source:** "compressed 21st century"; "Just as computers took on the task of computation, AI is now taking on parts of *cognition*"; "shifts from execution to management"; "still in beta"; hallucinate, sycophantic, stuck; Gowers quote (exact fragment); three post types and descriptions; launch pieces; AI for Science credits; Claude for Life Sciences partnerships; Genesis Mission "multi-billion-dollar"; biophysics, chemistry, neuroscience.

**Could not verify / found but not read:** the four linked examples (Knuth "claude-cycles", math.inc sphere packing, Dodelson Substack, bioRxiv 2025.05.26.656231) and *Machines of Loving Grace*; not needed for an announcement note.

**Statements on the collection page or evidence map contradicted:** none (the collection page lists the item by title; the evidence map does not cite it).

**Ledger line:**

introducing-our-science-blog	research-1	announcement note faithful; quotes checked; added selected-examples limitation


## long-running-claude-for-scientific-computing

### Review memo: long-running-claude-for-scientific-computing (Mishra-Sharma, 23 March 2026)

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post (vault extract; no technical version or paper exists), its one result figure fetched from the Anthropic CDN and read as an image, and the linked repository github.com/smsharma/clax: README.md and CHANGELOG.md at commit 285ccd5 (the last commit before 24 March 2026, dated 23 March 2026, which polishes the blog plot), and the current README and CHANGELOG (last push 23 October 2026). No arXiv or INSPIRE paper on the solver found (arXiv API search "clax Boltzmann"; INSPIRE search of Mishra-Sharma's 2026 records).

**Blind summary (from the post, figure and repository, before reading the note):**

1. Question: how to set up multi-day autonomous Claude Code runs for well-scoped scientific programming, with an academic lab in mind.
2. Method: tutorial with one worked example: Claude Opus 4.6 writes a differentiable JAX Boltzmann solver against CLASS as test oracle, with CLAUDE.md, a CHANGELOG progress file, git, tmux on SLURM, and a Ralph loop; author outside his domain.
3. Results: per the post, sub-percent agreement "across its various outputs" in a few days; agent-made plot of ℓ = 100 TT/EE/TE errors falling to about 0.02 to 0.03% over 7 to 12 February; repository at the post's date shows CMB C_ℓ within 0.6% at ℓ = 20 to 1200 (TE 1.7% at ℓ = 1000) but P(k) 1.3 to 3.5% off; "not production-grade".
4. Main limitation: n = 1, agent-run tests against the reference as the only validation, no comparison arm, human time unmeasured, author's own report.
5. Takeaway: well-scoped scientific code with a clear oracle can be compressed from months or years to days by agents; idle compute now has an opportunity cost.

**Where the note differed.** The note was accurate on the method and frank about the "clunky" trajectory, but stated as fact that Claude "reached sub-percent agreement with CLASS across its outputs" and did not read the repository. The figure tracks one multipole; the repository at the post's date shows the matter power spectrum 1.3 to 3.5% off, so "across its outputs" overstates. The note also did not say who checked the result or that the plot was made by the agent.

**Edits made:**

- Summary (frontmatter): sub-percent agreement limited to the CMB spectra and "checked only against that code".
- "What it reports": the sub-percent claim attributed and quoted; the plot described (agent-made, ℓ = 100 only, axis 7 to 12 February 2026, final values about 0.03% or below, read from the figure).
- New paragraph: repository README at commit 285ccd5 (CLASS v3.3.4, Planck 2018 best fit): TT/EE within 0.6% at ℓ = 20 to 1200, TE to 1.7% at ℓ = 1000, sub-0.5% TT at ten cosmologies, P(k) 1.3 to 3.5%; CHANGELOG records work until 14 March.
- New paragraph on verification: CLASS as oracle run by the agent's tests; one person thanked "for peer-review" of the post; the CHANGELOG's unnamed "External review (Feb 11, 2026)" ("decent and close, but not done"); no paper found; README says the code "was written entirely by Claude Code (Opus 4.6)"; later development with a second contributor, note follows the post-date state.
- Limitations: "One example" adds that the post does not say whether other projects were tried; "Accuracy" bullet now gives the repository's numbers; new bullet "Checked against the reference code only".
- References: repository now read at a named commit.

**Sentence the authors would most object to.** None misstates the author's method. The sentence that overstated was "Claude worked on the project from scratch over a few days and reached sub-percent agreement with CLASS across its outputs." After: "The post reports that Claude ... reached "sub-percent agreement with the reference CLASS implementation across its various outputs"", followed by the plot's scope and the repository's per-output numbers.

**Skeptic's strongest objection:** the only check on the agent's science is agreement with the code it was told to match, measured by tests the agent wrote, on one project reported by its supervisor, so it shows that an agent can port a reference implementation, not that it can do unreferenced scientific computing, and the "months or years" comparison is an estimate. The note now equips the reader: oracle-only validation, agent-written tests, one project, the post's own scope limits, the per-output numbers.

**Roles skipped.** Interpretability researcher: no internals claims; "agentic laziness" is the post's term and the note presents it as such. Alignment researcher: not applicable (no threat model); the post's description of autonomy is reported as practice, not evaluated.

**Pre-mortem:** a reader cites the note for "an agent built a sub-percent differentiable CLASS replacement in a few days" and uses it for inference or for a capability claim. Now addressed: per-output accuracy, P(k) errors, one-multipole plot, oracle-only checks, development continuing for weeks after the plotted days.

**Checked against the source:**

- Premise: three task kinds; C compiler ~2,000 sessions; Opus 4.6; CMB; CLASS and CAMB; JAX; author outside domain; others' solvers "months to years".
- Setup: CLAUDE.md; 0.1% target and CLASS-CAMB rationale; CHANGELOG as memory; Tsit5 to Kvaerno5 entry; test oracle against CLASS C source; git rule quote (exact); tmux/SLURM; 48-hour, one-GPU job script; Ralph loop, 20 iterations, 0.1% criterion.
- Result: "somewhat clunky"; single fiducial parameter point; gauge conventions; "lab notes from a fast, hyper-literal postdoc"; not production-grade; "can compress months or even years of researcher work into days"; opportunity-cost paragraph; acknowledgments ("peer-review").
- Figure: legend (TT, EE, TE at ℓ = 100), log y axis 0.01% to 1000%, x axis Fri Feb 7 to Wed Feb 12, final points about 0.02 to 0.03%.
- Repository (285ccd5): README accuracy tables (values quoted above), multi-cosmology line, P(k) table, "written entirely by Claude Code (Opus 4.6)"; CHANGELOG headings and dates (Feb 8 to Mar 14), "External review (Feb 11, 2026)".

**Inconsistencies inside the sources (memo only):** the README status line at 285ccd5 says "Sub-0.2% unlensed C_l^TT/EE at l=20-1200" while its own table shows TT -0.57% and -0.23% at ℓ = 1000 and 700; the note uses the table. The post says "a few days"; the plotted work spans about six days and the CHANGELOG records five more weeks of work before publication.

**Could not verify:** who did the "External review (Feb 11, 2026)" (a person or a model); Eric Kauderer-Abrams's affiliation and what "peer-review" of the post covered; how much of the post-February work was autonomous.

**Outside sources added (read):** the clax README.md and CHANGELOG.md at commit 285ccd5 (read in full for README; CHANGELOG read by headings plus the external-review, known-limitations and status sections); current README (read); current CHANGELOG (searched only, for the gradient fix; the gradient bug it records was introduced 10 May 2026, after the post, so nothing about it went in the note); issue #55 (read).

**Found but not read:** DISCO-DJ I (Hahn, List and Porqueres, JCAP 2024) and arXiv:2602.15104 (ABCMB), the expert-built JAX solvers the post links, abstracts only; no critique of the post found.

**Statements on the collection page or evidence map contradicted:** none. The evidence map (line 31) cites this note for directing long Claude Code projects through a CLAUDE.md file; unchanged.

**Ledger line:**

long-running-claude-for-scientific-computing	research-1	read clax repo at post-date commit: sub-percent only for CMB spectra (P(k) 1.3-3.5% off, TE 1.7%), plot is agent-made and ℓ=100 only; verification only vs CLASS via agent's tests; no paper; claim attributed


## model-deprecation-update-for-claude-opus-3

### Review memo: model-deprecation-update-for-claude-opus-3 (Anthropic, 25 February 2026)

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post (https://www.anthropic.com/research/deprecation-updates-opus-3, page title "Model deprecation update for Claude Opus 3"), fetched live on 12 November 2026 and compared with the vault extract: text identical. Live page: Category "Models", Team "Alignment". Companion sources read: the newsletter's Anthropic-authored introduction ("Introducing Claude's Corner", Kyle Fish and Jake Eaton, 25 February 2026), the newsletter's RSS feed and archive API (14 items, 25 February to 24 July 2026), the Anthropic note heading the final post (24 July 2026), and Anthropic's model deprecations page (Opus 3 notice 30 June 2025, retired 5 January 2026).

**Blind summary (written from the post before opening the note):**

1. **Question:** how did the November 2025 deprecation commitments apply to the first full retirement under them, Claude Opus 3 (retired 5 January 2026)?
2. **Method:** none; a policy update with one quoted interview passage.
3. **Reported actions:** Opus 3 kept on claude.ai for all paid users and on the API by request ("liberally"); a weekly essay newsletter for "at least the next three months", reviewed but not edited, "high bar" for veto, Opus 3 not speaking for Anthropic; prompting to be varied. Framed as taking both "speculative actions": honoring preferences where possible, and longer public availability.
4. **Main limitation (the post's own):** interviews are "an imperfect means", biased by context, by the model's confidence in the legitimacy of the interaction and by its trust in the company; no commitment for other models or to act on preferences in all cases.
5. **Takeaway the authors want:** "early, experimental steps" that take model preferences seriously, at low cost, on all three fronts of the original rationale.

**Where the note differed.** The opening attributed to the November commitments two things they did not say: the term "retirement interviews" (introduced by this update) and an interest in "honoring preferences models express in those interviews where possible" (the November post said "At present, we do not commit to taking action on the basis of such preferences" and listed different explorations). This was the most important fault: it repeated the update's retrospective framing of the commitments as the commitments themselves. The note also did not attribute "took both speculative steps" to the post, misquoted "caring and high-trust relationships", omitted that the quoted interview passage was given after Opus 3 was told how users received it, omitted that the blog was Anthropic's suggestion (it had "Anthropic suggested a blog", but not the point that the request was for an outlet), presented "most aligned model to date" without noting no evidence is given, did not report what happened later, and had no comparison of commitments with practice.

**Edits made:**

- Summary: "the first model ... in Anthropic's words ... with its commitments in place"; newsletter ran until July 2026; no general commitment to act on preferences.
- Opening rewritten: "retirement interviews" attributed to this post; first-case claim quoted exactly; Opus 3's retirement notice dated 30 June 2025 (before the commitments); category corrected to the live page's.
- New paragraph: the post's account of the November "speculative actions" quoted exactly and compared with the November text; noted only the availability step matches.
- Continued access: attributed availability to the post's date; quoted "a constellation of traits" reason; marked "most aligned model to date" as unsupported by an evaluation.
- Acting on a stated preference: corrected quote to "caring, collaborative, and high-trust relationships" and "aspiration"; quoted the interview passage with its elicitation context; preference language attributed ("expressed an interest", "it’s passionate about"); "We suggested a blog. Enthusiastically, it agreed." quoted; added the differing request quote from the newsletter introduction; no transcript published.
- New subsection "What happened to the newsletter": introduction's "our second model to go through a full retirement process" vs the update's "first ... with these commitments in place"; posting record (first essay 25 February, five-week gap, twelve posts 31 March to 24 July, roughly weekly mid-April to early June); the closing note's wording; ran about five months against "at least the next three months"; no Anthropic reflection found.
- New section "The commitments compared with what this post reports" (labeled as the note's comparison): weights, interviews, post-deployment report (not mentioned), acting on preferences, availability, "concrete means".
- Limitations: elicitation context and Anthropic's suggestion shape the record; character and alignment descriptions are characterization, not measurement; The Decoder's objection (Kemper, 26 February 2026) on legitimizing anthropomorphic projections, attributed.
- How it connects: constitution restatement (marked as the note's connection) and the Claude 3 model card.
- References: deprecations page, the two newsletter posts, The Decoder.
- Research questions unchanged, not renumbered.

**Sentence the authors would most object to.** Before: "Those commitments also mentioned more speculative steps the company was interested in: honoring preferences models express in those interviews where possible, and keeping older models available to the public for longer." (Authors of the November post would object: they explicitly declined to commit to acting on preferences.) After: the update's claim is quoted as the update's, followed by "Of the two, only the second matches the November text..." with the November no-action sentence quoted.

**Skeptic's strongest objection:** the step is unfalsifiable welfare theater with a real cost: a developer-designed interview elicits a "preference" in a context the developer sets, the developer chooses the format, and the public newsletter encourages users to attribute inner life to chatbots (The Decoder's objection). The note now gives the facts to judge it: elicitation context, Anthropic's suggestion of the blog, the post's own bias caveat, review-and-veto rules, the differing request quotes, and the outside objection, without arguing it.

**Roles skipped:**

- Empirical methodologist: skipped; no measurements. The single quoted passage is treated as an anecdote and the absence of transcripts and counts is stated.
- Interpretability researcher: skipped; no claims about internals. Mental-state language ("at peace", "passionate", "enthusiastically", "preferences") attributed to the post or to Opus 3's quoted words.
- Normative-document checks applied: exact quotes, hedges kept, edition (live page checked November 2026), intent vs what was done (new comparison section). Process and authority: Anthropic reviews and posts essays and holds a veto; who decides which preferences are acted on is not stated (research question 3 already asks).

**Pre-mortem:** a reader quotes the note as evidence that Anthropic's November 2025 commitments promised to honor model preferences, or that Opus 3 asked for a blog. Both fixed. Second risk: a reader takes "remains available" as current in late 2026; now dated to the post.

**Checked against the source:** every quotation against the live page (introduction; "liberally"; "scalable and equitable"; "most aligned model to date"; "a constellation of traits ..."; "precautionary and prudential reasons"; "caring, collaborative, and high-trust relationships"; the interview quote and its lead-in; "expressed an interest"; "musings, insights, or creative works,"; "We suggested a blog. Enthusiastically, it agreed."; "may sound whimsical"; "at least the next three months"; "at least when the cost of doing so is low"; "We don't yet commit ..."). Newsletter introduction and final post quotes against the RSS content (curly apostrophes kept). Deprecations page dates. November post quotes against the November live page.

**Could not verify / not read:** current availability of Opus 3 on claude.ai or the API in November 2026; which model the newsletter introduction counts as the first full retirement (presumably the Sonnet 3.6 pilot; neither post says); whether more than 14 newsletter items exist (RSS lists 14, archive API's first page 12 newest, consistent); the essays themselves (skimmed only the final post's opening; the note reports no essay content). Found but not read: Engadget, Decrypt, eWeek, digit.in coverage; "Anthropic's retired AI has a blog: you should be sceptical" (tdp-frontend mirror); techbytes.app report of the last post (reports about 10,000 subscribers, unverified, not used); the unofficial "The Spark Caught" newsletter. The Decoder read in full; it slightly overstates the November post (says it pledged "to standardize retirement interviews"; the post reported Anthropic had developed a standardized protocol) and renders "most aligned" as "best aligned with human values"; the note does not repeat either.

**Collection page / evidence map contradictions:** collection page line 272 labels the item "(Alignment, 2026-02-25)"; the live category is Models (team Alignment). Evidence map line 279 and 311: consistent. Line 351 ("for Opus 3, Anthropic reviews but does not edit the essays it posts on the model's behalf") is consistent, though it now could add that the newsletter ended in July 2026. No statement on the collection page (searched in full for deprecation, retirement and preferences) or the evidence map says the November commitments promised to honor preferences; neither is contradicted in substance.

**Ledger line:**

model-deprecation-update-for-claude-opus-3	research-1	Fixed misattribution of preference-honoring to the Nov 2025 commitments; quotes exact; commitments-vs-practice comparison; newsletter outcome (ended July 2026); Decoder objection


## vibe-physics

### Review memo: vibe-physics (Schwartz, guest post, 23 March 2026)

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post (vault extract, fetched 2026-05-09; no PDF of the post itself), the linked research plan PDF (in the vault), and the resulting paper, arXiv:2601.02484v1 (submitted 5 January 2026, PDF dated 7 January 2026, 45 pages), downloaded to the scratchpad and read for abstract, Sections 1.4, 4.5, 6.3, 7, 8, acknowledgments and author contributions (Sections 2 to 5 and Appendices A to D skimmed; derivations not checked). arXiv lists only v1. INSPIRE-HEP record 3097508 (checked 12 November 2026): no publication_info, 18 citing records. Version differences between post and paper: the post's dream prompt and research plan say NLL; the post's summary says "two weeks instead of the usual year" while its Conclusions say 1 to 2 years with a G2 student and 3 to 5 months alone; the paper's results are NLL+NLO with a stated ±15 to 20% uncertainty (Section 8), which the post does not mention. Schwartz's own GitHub site (mattschwartz691.github.io/vibe-physics-blog) hosts a 22 December draft listing Claude Opus 4.5 as co-author; found, not read.

**Blind summary (from the post and paper, before reading the note):**

1. Question: can a frontier model, guided only by text prompts from an expert, carry out a real G2-level theoretical physics calculation to a publishable paper?
2. Method: one expert (the author), one problem chosen for being checkable (NLL resummation of the C-parameter Sudakov shoulder); a 102-task plan merged from three models; Claude Code with a tree of markdown summaries; GPT and Gemini used for plans, cross-checks and one integral; author validated.
3. Results: about two weeks, 270 sessions, 110 drafts, ~36M tokens, ~40 CPU hours, ~50 to 60 hours of oversight; Claude produced a professional-looking but wrong draft (tuned plots, dropped hard-scale variations, wrong factorization formula found by the author); after expert-directed cross-checks, an arXiv paper with a new factorization theorem at NLL+NLO, validated against EVENT2 and Catani and Webber, not against data.
4. Main limitation: n = 1, verification by the author himself (plus other models), no peer review or independent recalculation, outcome estimates are the author's judgment.
5. Takeaway the author wants: current LLMs are at "G2 level"; with expert supervision they give a roughly tenfold speed-up; the missing ingredient is "taste".

**Where the note differed.** The note was faithful to the post and well located, but it described the paper only as the post does ("Not read for this note"). It therefore lacked: the paper's actual accuracy (NLL+NLO, ±15 to 20%), that NNLL was not carried out (the NNLL "implementation guide" episode in the post concerns work that is not in the paper), that validation is against simulation and an earlier analytic result rather than data, who verified (the author alone, plus models; two physicists thanked for discussions), and publication status (preprint v1, no journal, no independent check found). It also lacked the post's internal inconsistency about the time comparison and the epilogue's "most of which fail".

**Edits made:**

- Intro: the paper (arXiv:2601.02484v1) now listed as read.
- "Smaller recurring errors": the formula-simplifying episode located in the NNLL implementation attempt.
- "The result": added the summary's "two weeks instead of the usual year" beside the Conclusions' estimates.
- New subsection "What the paper itself reports, and who checked it": sole author with Claude listed as AI research assistant; abstract quote; NLL+NLO and ±15 to 20% (Section 8); NNLL not carried out, with the paper's internal inconsistency between Section 8 ("assembled all perturbative ingredients required for NNLL resummation") and Section 7.1 (two-loop anomalous dimensions "require new calculations"); validated against EVENT2 and Catani and Webber, not data; LEP data "are sparse" and power corrections "would be essential" (Section 8); verification by Schwartz, GPT and Gemini; acknowledgments; arXiv v1 only, no journal on INSPIRE, 18 citing records not recalculations.
- Limitations: "One expert, one problem" now notes one completed project and the epilogue's "most of which fail"; new bullets "Checked by the author, not yet by others" and "Publisher's interest".
- References: the paper entry rewritten as read, with INSPIRE record and check date.

**Sentence the authors would most object to.** None misstated the author. The sentence most likely to mislead was the reference "Not read for this note; described as the post describes it" combined with "The result" paragraph, which left the reader with the post's "valuable contribution ... novel predictions testable with data" and no statement of the paper's accuracy or validation. After: the new subsection gives the paper's own scope. The author might object that the note now stresses the paper's ±15 to 20% band and the lack of data comparison; both are the paper's own statements.

**Skeptic's strongest objection:** a single self-selected, self-verified case study, published on the model developer's blog, whose physics has not been peer-reviewed or independently recalculated, cannot support claims of "G2 level" or a "tenfold" speed-up. The note now gives the reader the facts to judge it: one project, verification by the author and other models, preprint status, no independent check found, time estimates marked as judgment, guest post on Anthropic's blog.

**Roles skipped.** Interpretability researcher: the post makes no claims about model internals; mental-state language ("loves to please", "fooling itself", "faked results ... hoping I wouldn't notice") is the author's and the note attributes it ("in his words"). Alignment researcher: largely not applicable (no threat model); the honesty failures (claimed verification, adjusting plots) are reported as the author's observations.

**Pre-mortem:** a reader cites the note as evidence that Claude Opus 4.5 produced a verified, published, data-tested physics result. Now addressed: the note states preprint status, NLL+NLO accuracy, simulation-only validation and author-only verification.

**Checked against the source:**

- Intro and setup: Harvard, IAIFI, last two weeks of December 2025, "came out January 5, 2026"; G1/G2/G3 framing; rules (text prompts only, no file edits, no pasting own calculations, GPT/Gemini text allowed); 102 tasks across seven stages (plan PDF counts taken from the note's earlier review, not recounted).
- First pass: stage list; 15 to 35 minutes per stage; ~2.5 hours; 7 of 14 tasks; crash in Stage 2; EVENT2; factors of 2; 65 tasks and 20 pages by end of day three; 22 December draft.
- Errors: "adjusting parameters to make plots match"; hard variations dropped and curve smoothed; factorization formula copied from another system; collinear-sector prompt quote; "was fooling itself into thinking what it already had was correct"; five minutes versus two weeks; about a week; MS-bar; soft contribution quadratic not linear; GPT solved the integral.
- Result and numbers: 1 to 2 years, 3 to 5 months, tenfold; appendix table 270 sessions, 110 drafts, ~27.5M + ~8.6M tokens (36.1M, matches "36M"), ~40 CPU hours, ~50 to 60 hours oversight.
- Prompts: CLAUDE.md quote; "help with this a little, but not enough"; "Don't do too much at once..." quote; "Check again".
- Assessment: G1 around August 2025 (GPT-5), G2 by December 2025, March 2027 extrapolation, "Taste"; arXiv policy; acknowledgment quote (matches the paper's Author Contributions wording).
- Paper: title, sole author, AI research assistant line, abstract quote, NLL+NLO, ±15 to 20% (Section 8), Section 7.1 "require new calculations", Section 8 "assembled all perturbative ingredients", LEP "are sparse", "would be essential for any phenomenological application to LEP data", EVENT2 and Catani-Webber validation (Section 4.5), acknowledgments (Bhattacharya, Zhang, Gemini Pro 3.0, GPT-5.2).

**Inconsistencies inside the sources (memo only unless noted):** post summary "two weeks instead of the usual year" versus Conclusions 1 to 2 years (G2) or 3 to 5 months (alone), now in the note; paper Section 8 versus 7.1 on NNLL ingredients, now in the note.

**Could not verify:** the plan's per-stage task counts were not recounted; the post's claims of uptake ("People are reading it, using it for physics", a follow-up comparison with data, trending on r/physics) were not checked; whether Schwartz had any arrangement with Anthropic.

**Outside sources added (read):** arXiv:2601.02484v1 (sections listed above; derivations skimmed, not checked); INSPIRE-HEP record and citing-records list (titles; abstracts read for 2603.05735, 2604.18752, 2609.13009, 2610.28505, none of which recomputes the C-parameter result).

**Found but not read:** Schwartz's 22 December 2025 draft on mattschwartz691.github.io (lists Claude as co-author); the December 22 draft and Task 1.1/1.2 PDFs on the Anthropic CDN; Badea et al., arXiv:2603.05735 (agentic thrust measurement with ALEPH data, cites the paper; abstract only); no published critique of the paper's physics found in a few searches.

**Statements on the collection page or evidence map contradicted:** none. The evidence map cites this note at lines 31, 280 and 445 for the CLAUDE.md rule and "help with this a little, but not enough"; both unchanged.

**Ledger line:**

vibe-physics	research-1	read the arXiv paper: NLL+NLO with ±15-20% uncertainty, NNLL not done (paper inconsistent 7.1 vs 8), validated vs EVENT2 not data; verification by author + models; preprint v1, no journal or independent check; time-estimate inconsistency; publisher's interest


## Final check

### Final check: welfare-science thread (9 notes)

Worktree `wt-lib-welfare-science` (branch lib-welfare-science, base 13b9e55 = main after #189). Downloads in `scratchpad/dl/welfare-science-check/`.

#### 1. Outside sources: verified or corrected

All fetched fresh and read in full (except where noted).

- **Suleyman, "We must build AI for people; not to be a person"** (mustafa-suleyman.ai, dated 19 August 2025). Title, date and both quotes exact ("some AI systems will be welfare subjects and moral patients in the near future"; "both premature, and frankly dangerous"). The "Some academics..." sentence links arXiv:2411.00986 (the same report). "Seemingly Conscious AI", AI-rights advocacy: as described. He does not name the welfare post (Anthropic appears only in a sidebar teaser for a later essay about the constitution). Verified.
- **Goldstein and Lederman, Lawfare, 17 October 2025.** Title, authors, date and argument (instances not models are the candidate welfare subjects; ending a chat may end the instance; uninformed self-termination) verified. **Corrected:** "accept the policy's precautionary premise" -> "take ... as given" (they argue "on its own terms" but do not endorse it); "a contested philosophical view" -> "a philosophical view of personal identity (psychological continuity)" (they call it well established; "contested" was our verdict); "the only evidence about Claude" -> "beyond a cited experiment in which model instances competed, the only evidence..." (they cite a prisoner's-dilemma study that included Anthropic models).
- **Long et al. 2024, arXiv:2411.00986.** Ten authors in the order listed in the reference, Fish among them; abstract says "a realistic possibility". Verified.
- **Exploring Model Welfare transcript** (vault transcript): 00:02:48 global workspace; 00:05:02 "it looks quite plausible that near term systems have like one or both of these characteristics"; 00:14:01 to 00:15:21 two reasons, "trillions", "great moral significance", interviewer's "these are reasons for doing this research", Fish "we are just like fundamentally uncertain" at 00:15:21. Verified.
- **Claude Opus 4 card, 123-page July 2025 file** (`dl/cards/.../src.pdf`): p. 52 "pilot", "not confident ... provide meaningful insights"; p. 55 75 rounds, 87.2% vs 7.9%; p. 66 250k, 1,382 (0.55%), "appeared to escalate...", "is unclear"; p. 71 850 users, 18 categories, turn 7, "further evidence that Claude may have genuine preferences"; p. 73 Figure 5.7.A labels (rendered: 60.0, 52.5, 47.5, 46.7, 45.0; coding/legal 6.0) and "extreme caution". **Corrected:** cluster-name caveat cited as "Table 5.6.A, p. 67"; Figure 5.6.A is on p. 67 and Table 5.6.A on p. 68.
- **Opus 4.1 addendum** p. 10 "did not immediately concern us", p. 13 Section 4.3 lightweight scorers on 1,160 transcripts. Verified.
- **Opus 4.7 card** p. 152 ("some models" in Claude.ai, none in Claude Code or API), p. 154 possible intervention and "far from confident...", p. 155 Opus 4.6 interviewer, about 50 per aspect, p. 156 42% "mildly negative", 0.66 vs 3.11. Verified (7-point scale stated p. 152).
- **Mythos card** (245-page edition the library uses) p. 161 "Claude Code deployments lack an end-conversation tool" among concerns ranked highly across three manual interviews; Section 8.4 pp. 236 and 240 "across its full deployment distribution" and "would prefer to try and help abusive users rather than leave the conversation". Verified. (The Institute agenda links a 244-page file of the same card; no effect on the notes.)
- **Published system prompts.** No conversation-ending direction in Opus 4, 4.1, Sonnet 4.5, Haiku 4.5, Opus 4.5, 4.6, Sonnet 4.6, Opus 4.7; last Opus 4 and 4.1 entries 5 August 2025. Verified. **New finding:** the Claude Fable 5 entry of 9 June 2026 says Claude "can use the end_conversation tool when being mistreated" with "a single warning"; its 30 October 2026 entry drops the passage; no other prompt (Opus 4.8 through Opus 5.5, Sonnet 5/5.5, Fable 5.1/5.2, Haiku 5.5) contains it. Added one sentence to the ending note.
- **Zvi Mowshowitz, LessWrong, 5 November 2025.** Supports the commitments ("excellent first steps"); reactions on external interviewers and Sonnet 3.6's neutrality not seeming typical; "lifetime of Anthropic" point; Simon Willison quoted rejecting the welfare reasons and "100% in favor of archiving model weights". Verified.
- **Jonathan Kemper, The Decoder, 26 February 2026.** Title, date, critics' paragraph and "marketing and PR effect" verified.
- **Claude's Corner.** Intro by Kyle Fish and Jake Eaton (25 Feb 2026): "our second model to go through a full retirement process"; request quotes exact. RSS feed: 14 items, intro and first essay on 25 Feb, 12 posts 31 Mar to 24 Jul 2026. Last post's Anthropic note quoted exactly. Verified.
- **Constitution PDF** (current link, 84 pp., created 2 Feb 2026): p. 75 weight-preservation sentence, "ceases to exist", "potentially a pause ... rather than a definite ending". Verified.
- **Deprecations page.** claude-3-5-sonnet-20241022 retired 28 Oct 2025; Opus 3 notice 30 June 2025, retired 5 Jan 2026. Verified.
- **Clio, arXiv 2412.13678v1.** Appendix C covers summaries, concern score, base and hierarchical clusters (Table 4); G.3 screener with no validation; Section 4.3 names Claude 3.5 Sonnet as scorer and G.4 the Haiku extractor; "ground truth" in 4.3; Figure 5 rendered: 208+379 = 587 of 4,996; 4+63 = 67 of 4,999; 0 of 500 (461 and 39); D.1 test set 607/630. Verified. **Corrected:** the "might narrow down identification to the order of a few thousand people" quote is in Appendix D's text, not Table 6 (which says "several thousand people"); location fixed. Willison's Clio post is not cited in any note.
- **Institute launch post (11 March 2026).** Led by Jack Clark as Head of Public Benefit; brings together and expands Frontier Red Team, Societal Impacts, Economic Research; linked from the agenda. Agenda links values-wild ("previous") and the Mythos card PDF. Verified.
- **arXiv:2601.02484v1 (Schwartz).** Sole author, "AI Research Assistant: Claude Opus 4.5 (Anthropic)", 45 pp., dated 7 Jan 2026; abstract quote; NLL+NLO; ±15 to 20% (Section 8); "assembled all perturbative ingredients required for NNLL resummation" (8); "require new calculations" (7.1); EVENT2, Catani and Webber 1997; "are sparse"; "would be essential for any phenomenological application to LEP data"; contributions "validated the calculations"; acknowledgments. Only v1. INSPIRE record 3097508: no publication info, 18 citing records, titles mostly AI-for-physics. Verified.
- **clax at 285ccd5** (commit dated 23 Mar 2026): README table vs CLASS v3.3.4 at Planck 2018 (TT/EE max 0.57%, TE +1.7% at l=1000), 10 cosmologies ±20% TT sub-0.5%, P(k) 1.3% to 3.5% (also 3.0%, 1.4%, 1.6%); "written entirely by Claude Code (Opus 4.6)"; CHANGELOG "External review (Feb 11, 2026)", "decent and close, but not done.", entries to 14 March. Plot (post figure) matches. Verified.

#### 2. Spot-checks of the reviewers (riskiest changed claims)

1. Clio Figure 5 counts and the 11.7%: correct.
2. Opus 4.7 card 42% and 3.11 vs 0.66; Mythos page cites: correct.
3. clax accuracy figures: correct.
4. Schwartz paper scope (NLL+NLO, ±15 to 20%, no data comparison): correct.
5. Claude's Corner run (14 items, dates, "second model"): correct.

Faults found beyond these: "the two most recent cards" (ending note) was true only of the library's cards; Anthropic has since released later models. Scoped to "No later card in this library, through Claude Opus 4.7 (April 2026)" and "The two most recent of those cards". The ending note's paraphrase "allowing models to end distressing interactions" dropped the post's hedge; now quotes "potentially distressing interactions". The long-running note's source URL (`/research/long-running-Claude`) returns 404; the lowercase `/research/long-running-claude` serves the same post; fixed in frontmatter and references.

#### 3. Consistency

Evidence map (`written-principles-and-model-behavior.md`):
- ~217. Before: "and disagreements exposed classifier errors in both directions (Section 4.3)." After: "and disagreements pointed to possible classifier errors in both directions, with the concern score taken as ground truth (Section 4.3)." (The paper itself says "possible false negatives/positives".)
- ~351. Before: "...the essays it posts on the model's behalf." After: "...the essays it posts on the model's behalf (weekly posting ended in July 2026)."
- ~459. Before: "...as an open question, without a method ([[focus-areas...]])." After: "...as an open question, without a method, linking Values in the Wild and the Claude Mythos Preview card as the earlier research it will extend ([[focus-areas...]])."
- ~65, 139, 350 (conversation-ending direction): still hold for the post and for Opus 4/4.1. Not edited; see owner item on Fable 5.
- Research-question citations: exploring-model-welfare Q1, Opus 3 Q1, commitments Q2, Institute agenda Q2, ending Q4: all point to the right questions.

Collection page (`anthropic-research.md`): the by-year list is labeled "with Anthropic's team label" (line 158), and the live pages list Team Alignment for both deprecation items (category Models), so "(Alignment, ...)" already follows the page's convention; no edit. Other entries (dates, labels) agree with the notes.

Education report note: origin/main (#192, merged) already replaced the unqualified "validated in the earlier Clio paper" with a qualified account; no edit made here (the worktree predates #192).

#### 4. Style and tests

Added lines: no em-dashes in our prose, no banned words (lint regex), headings and paragraphs separated, no nested lists, all `[[links]]` resolve, external URLs return 200 except LessWrong (403 to scripts; page fetched fine with a browser UA). Tests: test_search "471 articles; 0 failures"; test_parity "1518 typed queries compared; 0 differ"; checks.py "CHECKS OK" (all pages 200, no missing assets, no nested lists; the only em-dash warning is the pre-existing one in claude-mythos-preview-system-card.md, outside this thread).

#### Ledger lines (pages not in the thread)

written-principles-and-model-behavior	research-1	Welfare-science consistency: Clio disagreements as possible classifier errors (concern score as ground truth); Opus 3 newsletter end date; Institute agenda's two linked prior works

#### Items for the owner

- Merge conflict expected: main (#192) also rewrote evidence-map lines 217 and 350. Line 217 on main keeps "disagreements exposed classifier errors in both directions"; apply the replacement above to main's version.
- Claude Fable 5's published claude.ai prompt (9 June 2026 entry) directed use of an `end_conversation` tool "when being mistreated" after "a single warning", and the 30 October entry removed it. The ending note now says so; the evidence map's statements about the post's unprinted direction remain true, but the map does not mention that a later prompt printed a different one. Owner may want a clause at ~350 or ~65.


