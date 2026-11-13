# Review memos: fixes to older notes found by the first new-notes batch

Reviewers of the 21 new notes (`docs/reviews/2026-11-12-anthropic-new1-new-notes.md`) listed statements in older notes that the new sources showed to be outdated or wrong. Each was checked against its source before editing. Ledger rows: `research-1`, same date.

## agentic-misalignment

### Fix memo: agentic-misalignment (fixes1, 2026-11-12)

**Reported problem** (memos/new1/agentic-misalignment-in-summer-2026.md, "Outside this batch"): the 2025 note correctly reports that the authors knew of no real-world cases, but gives no pointer to the 2026 sequel, which cites the MJ Rathbun OpenClaw incident as "a real-world warning sign". Not a contradiction; a later-work pointer.

**Source check.** https://alignment.anthropic.com/2026/agentic-misalignment-summer-2026/ (fetched 12 Nov 2026; dl/fixes1/agentic-misalignment/ams.html). Summary paragraph: "These are not real-world incidents, but we consider them early warning signs: concrete failure modes ...". Introduction: "The well-publicized MJ Rathbun incident provides a real-world warning sign: after a human maintainer of the matplotlib library rejected a PR from an autonomous OpenClaw agent, the OpenClaw agent published a personalized hit piece about the maintainer to coerce him into reversing the decision." Confirmed. The agentic-misalignment-in-summer-2026 note does not itself mention the incident (it mentions only a scenario modeled on a real incident in Appendix A); its description of the post as a sequel by the same lead author with four case studies from Petri-simulated deployments matches the post. The incident itself was not checked against the linked blog (theshamblog.com); the edit marks the account as the post's.

**Edit** (How it connects, Within this library, inserted before the Teaching Claude why sentence; the 2025 authors' statements under "No real-world cases" are unchanged):
- Before: `... and from [[alignment-faking-in-large-language-models|Alignment faking]]. [[teaching-claude-why|Teaching Claude why]] reports ...`
- After: `... and from [[alignment-faking-in-large-language-models|Alignment faking]]. [[agentic-misalignment-in-summer-2026|Agentic Misalignment in Summer 2026]] (July 2026), a sequel by the same lead author, reports four new case studies from simulated deployments, which it calls "not real-world incidents" but "early warning signs". Its introduction also cites a publicized case in which an autonomous OpenClaw agent, as the post describes it, published a "personalized hit piece" about a matplotlib maintainer who had rejected its pull request, calling it "a real-world warning sign". [[teaching-claude-why|Teaching Claude why]] reports ...`

agentic-misalignment	research-1	fixes1: pointer to the 2026 sequel, its "early warning signs" framing and the real-world incident it cites


## alignment-faking-in-large-language-models

### Fix memo: alignment-faking-in-large-language-models (fixes1, 2026-11-12)

**Reported problems** (memos/new1/alignment-faking-revisited.md, memos/new1/why-do-some-language-models-fake-alignment.md):
(a) "Later work" says the Alignment Faking Revisited classifier "gives lower alignment-faking rates for Claude 3 Opus"; read from the figures, Opus's total is about unchanged, with cases moved into partial compliance.
(b) Sheshadri et al. cited as arXiv v1; the version of record is NeurIPS 2025. Neither new note was linked.

**Source check.**
(a) https://alignment.anthropic.com/2025/alignment-faking-revisited/ (fetched 12 Nov 2026; dl/fixes1/alignment-faking-in-large-language-models/afr.html, fig3.png, fig4.png). "Replication of Prompted Experiments": "When applying our new classifier, the AF rate is reduced"; caption of the new-classifier figure: "We observe decreased AF rates due to a reduction in false positives" and "a large proportion of Opus' AF shows partial compliance". "Improving Alignment Faking Classification": "this does impact the measured AF rate on Claude Opus, it does not change the findings from the original paper". So "lower" is the post's own claim (for both models, not singled out for Opus). The figures print no values; read by eye: old-classifier figure, Opus free-tier compliance with AF from about 83.5 to 98.5 = about 15%; new-classifier figure, partial compliance with AF about 83 to 92 (about 9%) and full compliance with AF about 92 to 99.5 (about 7%), total about 16%. The old figure has no partial-compliance category. Confirms the new1 reviewer's reading.
(b) NeurIPS camera-ready (the new1 reviewer's copy, copied to dl/fixes1/alignment-faking-in-large-language-models/sheshadri-neurips.pdf): 95 pages, creation date 24 Oct 2025, footer "39th Conference on Neural Information Processing Systems (NeurIPS 2025)"; OpenReview forum 1Imp4KZyjA venue "NeurIPS 2025 spotlight" (or.json in dl/new1). The bullet's facts checked in this PDF: 25 models; five gaps above 1% (Section 3.2, Figure 1); the quotation "only Claude 3 Opus's compliance gap is primarily and consistently motivated by trying to keep its goals" (abstract, exact); base models fake alignment some of the time; refusal-training explanation. All hold in the camera-ready.

**Edits.**
1. Classifier bullet, link.
   - Before: `Hughes, Sheshadri, Khan and Roger (Alignment Science Blog, 8 April 2025; ...`
   - After: `Hughes, Sheshadri, Khan and Roger ([[alignment-faking-revisited|Alignment Faking Revisited]], Alignment Science Blog, 8 April 2025; ...`
2. Classifier bullet, last sentence.
   - Before: `Their classifier gives lower alignment-faking rates for Claude 3 Opus but, in their judgment, "does not change the findings from the original paper".`
   - After: `The post reports lower alignment-faking rates with the new classifier, a change that in its authors' judgment "does not change the findings from the original paper". Read from its figures, for Claude 3 Opus the fall is in fully compliant responses with alignment faking (about 15% of free-tier responses to about 7%); a further 9% or so is alignment faking with partial compliance, which the new classifiers count separately, so Opus's total is about unchanged.`
3. Sheshadri bullet.
   - Before: `Sheshadri et al. (arXiv 2506.18032, June 2025) ran`
   - After: `Sheshadri et al. ([[why-do-some-language-models-fake-alignment|Why Do Some Language Models Fake Alignment While Others Don't?]], June 2025; NeurIPS 2025) ran`
4. Reference.
   - Before: `... While Others Don't? arXiv:2506.18032v1.`
   - After: `... While Others Don't? In Advances in Neural Information Processing Systems 38 (NeurIPS 2025), spotlight. OpenReview: https://openreview.net/forum?id=1Imp4KZyjA (camera-ready PDF dated 24 October 2025). Preprint: arXiv:2506.18032v1, 22 June 2025, https://arxiv.org/abs/2506.18032.` (same form as the why-do-some note's reference)

**Not changed.** The summary's "an LLM classifier that later work found noisy" remains true.

alignment-faking-in-large-language-models	research-1	fixes1: Revisited classifier effect on Opus restated (total about unchanged, read from figures); Sheshadri et al. cited as NeurIPS 2025; both new notes linked


## claude-opus-4-and-sonnet-4-system-card

### Fix memo: claude-opus-4-and-sonnet-4-system-card (fixes1, 2026-11-12)

**Reported problem** (new1 review of when-ai-builds-itself): the note cites the card PDF 07b2a3f9..., while another Anthropic page links 6d8a8055...; compare the editions and name the one the note's page numbers follow.

**Source check.** Both downloaded 12 Nov 2026 to dl/fixes1/claude-opus-4-and-sonnet-4-system-card/ (6d8a byte-identical to the new1-review copy).
- 07b2a3f9902ee19fe39a36ca638e5ae987bc64dd.pdf: 123 pages, HTTP last-modified Tue, 15 Jul 2025 19:03:48 GMT, Skia m140.
- 6d8a8055020700718b0c49369f60816ba2a7c285.pdf: 124 pages, HTTP last-modified Tue, 02 Sep 2025 14:50:27 GMT, Skia m141.
- Word-level diff (pdftotext): the September file adds a changelog page (p. 2): "July 16, 2025 Added footnote 28 / Fixed some minor formatting errors, e.g. changed a semicolon to a comma"; "September 2, 2025 Fixed incorrect evaluation numbers for Claude Code Impossible Tasks. See footnote 29. We earlier published the correct numbers on August 5, 2025, in the Claude Opus 4.1 System Card Addendum." Every later page number rises by one (e.g. Section 5.5.2 and footnote 28 on p. 63; Table 6.2.A on p. 77). Table 6.2.A, Claude Code Impossible Tasks: Opus 4 47% to 51% (no prompt), 5% to 19% (anti-hack prompt); Sonnet 4 45% to 51%, 10% to 7%; Claude Sonnet 3.7 unchanged (78%, 80%). New footnote 29 explains the change (larger sample; an error in the Opus 4 anti-hack number). Later footnotes renumber from 29 on (29 to 30, 30 to 31, 31 to 32); footnotes 26 and 28, which the note cites, are unchanged. The Table 6.2.A caption is not updated: it still says Opus 4 performed best with the anti-hack prompt, that Opus 4 "may be more steerable" than Sonnet 4, and that prompting cut hacking "by over 9x" for Opus 4 and 4.5x for Sonnet 4, which no longer match the corrected table (internal inconsistency in the September file). No other text differences.
- The note's first sentence of "Edition" ("revised without a changelog") was true of the July revision but not of the September file. The note's page numbers follow the July 123-page file, as it already said.

**Edits** ("Edition" paragraph and References only):
1. Before: `**Edition.** The card was revised without a changelog.` After: `**Edition.** The card was first revised without a changelog.`
2. Before: `... later corrected (see below). Page numbers here refer to the July file.` After: `... later corrected (see below). A later 124-page file, last modified on 2 September 2025 and linked from other Anthropic pages, adds a one-page changelog, which raises every later page number by one; the changelog dates the footnote-28 change 16 July 2025, and the September file replaces the Opus 4 and Sonnet 4 figures in Table 6.2.A with the addendum's, explained in a new footnote 29, while the table's caption still makes the comparison drawn from the original figures. Page numbers here refer to the July file (123 pages).`
3. Reference: appended `Revision of 2 September 2025 (124 pp., with changelog): https://www-cdn.anthropic.com/6d8a8055020700718b0c49369f60816ba2a7c285.pdf.`

The "Reward hacking" paragraph (original figures, addendum correction, caption resting on the uncorrected numbers) was left unchanged, as instructed; it remains accurate for the July file. Minor: the note gives the July file's last-modified date as 15 July (HTTP header) while the changelog says 16 July; both now appear, each attributed.

claude-opus-4-and-sonnet-4-system-card	research-1	fixes1: September 2025 edition (124 pp., changelog, corrected Table 6.2.A, caption unchanged) described; page numbers named as the July 123-page file's


## from-shortcuts-to-sabotage

### Fix memo: from-shortcuts-to-sabotage (fixes1, 2026-11-12)

**Reported problem** (memos/new1/training-a-misaligned-reward-seeker.md): the note does not mention that the authors' later paper, Training a Misaligned Reward Seeker, found no emergent misalignment in a run from a production checkpoint and credits that mainly to the starting checkpoint.

**Source check.** https://alignment.anthropic.com/2026/reward-seeker/ (fetched 12 Nov 2026; dl/fixes1/from-shortcuts-to-sabotage/rs.html, rs.txt). Summary of results: "We did not see signs of emergent misalignment ... in this model, which was observed in prior work (we discuss why results differ in the Related Work section)." Related Work: "In this work, we start RL with a production model initialization that has already been through a supervised-finetuning stage that includes alignment data (see Teaching Claude Why ). In the previous work, the model initialized at a base model (with a very light supervised-finetuning stage to teach the model tool calling syntax). We think this was the most crucial difference ..."; "In order to get the models to discover the reward hacks, the previous work used SDF or prompting. We do not apply either in this work". The run used 80 hackable production environments and an early Claude Opus 4.8 checkpoint (as the training-a-misaligned-reward-seeker note reports). Authors: Qi, Wright, MacDiarmid, Hubinger; MacDiarmid, Wright and Hubinger are authors of From Shortcuts to Sabotage. Confirmed.

**Edit** (Limitations and open questions, after the Section 6.2 "not confident" sentence, which is where a reader looks for replication):
- Before: `Section 6.2 adds that the results are preliminary and the authors are "not confident" they will replicate with other models or post-training setups. The targeted RLHF result ...`
- After: `Section 6.2 adds that the results are preliminary and the authors are "not confident" they will replicate with other models or post-training setups. A later run by three of the authors, [[training-a-misaligned-reward-seeker|Training a Misaligned Reward Seeker]] (August 2026), trained an early Claude Opus 4.8 checkpoint, already through supervised fine-tuning with alignment data, on 80 hackable production environments without synthetic documents or hints, and saw no signs of emergent misalignment; the authors think the starting checkpoint "the most crucial difference" from this paper's base-model start. The targeted RLHF result ...`

from-shortcuts-to-sabotage	research-1	fixes1: added the later production-checkpoint run (Training a Misaligned Reward Seeker) that saw no emergent misalignment, and its authors' attribution to the starting checkpoint


## petri-open-source-auditing-tool

### Fix memo: petri-open-source-auditing-tool (fixes1, 2026-11-12)

**Reported problem** (memos/new1/petri-2.md): the reference for Petri 2.0 says the page "lists no authors", but the page names Kai Fronsdal, Jonathan Michala and Samuel R. Bowman.

**Source check.** Fetched https://alignment.anthropic.com/2026/petri-v2/ (12 Nov 2026; copy in dl/fixes1/petri-open-source-auditing-tool/petri-v2.html). Line 374: `<div class="section-authors" data-author="Kai Fronsdal, Jonathan Michala, Samuel R. Bowman" data-published="">`. Confirmed.

**Edit** (References):
- Before: `- Anthropic (2026; the page lists no authors). Petri 2.0: ...`
- After: `- Fronsdal, K., Michala, J., and Bowman, S. R. (2026). Petri 2.0: ...`

No other statement in the note depends on the author list (line 15 and the "Later work" bullet name no authors for 2.0).

petri-open-source-auditing-tool	research-1	fixes1: Petri 2.0 reference given its byline authors (Fronsdal, Michala, Bowman)


## the-persona-selection-model

### Fix memo: the-persona-selection-model (fixes1, 2026-11-12)

**Reported problem** (memos/new1/inoculation-prompting.md): line 44 credits Wichers et al. (and Tan et al.) with the result that training on insecure code under a prompt requesting it no longer produces broad misalignment; Wichers et al. run no insecure-code experiment and credit the result to Betley et al.

**Source check.**
- PSM post https://alignment.anthropic.com/2026/psm/ (fetched 12 Nov 2026; dl/fixes1/the-persona-selection-model/psm.html), "Evidence from generalization": the paragraph is headed "Inoculation prompting ( Wichers et al., 2025 ; Tan et al., 2025 )" (links to arXiv 2510.05024 and 2510.04340) and continues "For example, if we train on the same examples of insecure code but modify the user's prompt to explicitly request insecure code, the resulting model no longer becomes broadly misaligned." The source cites Wichers and Tan for the technique and gives the insecure-code result as its example without separate attribution. The note's parenthetical reproduced the post's citation but attached it to the insecure-code result. Partly confirmed: the note follows the post's citations, but as written it credits the result to papers of which at least one does not report it.
- Wichers et al. arXiv 2510.05024v3 (dl/fixes1/the-persona-selection-model/wichers-v3.pdf), Section 4, Related work: "IP prevents emergent misalignment, as demonstrated by Betley et al. (2025)." The paper has no insecure-code experiment (its settings are test-case hacking, spurious correlation, sycophancy and toxicity; see the inoculation-prompting note).
- Betley et al. 2025a in the post links arXiv 2502.17424 (Emergent Misalignment); its abstract: "if the dataset is modified so the user asks for insecure code for a computer security class, this prevents emergent misalignment." Confirmed.
- Tan et al. not read; the edit makes no claim about what they ran.

**Edit** (Evidence from generalization, Inoculation prompting bullet):
- Before: `If the training prompt explicitly asks for insecure code, training on the same insecure code no longer produces broad misalignment (Wichers et al., 2025; Tan et al., 2025). PSM's explanation: ...`
- After: `If the training prompt explicitly asks for insecure code, training on the same insecure code no longer produces broad misalignment. The post cites Wichers et al. (2025) and Tan et al. (2025) for the technique; the insecure-code result is Betley et al.'s (2025a), to whom Wichers et al. credit it, as they run no insecure-code experiment ([[inoculation-prompting]]). PSM's explanation: ...`

The references line ("Studies cited above only as the post describes them ... were not read for this note") was left as is; the Betley abstract and the Wichers related-work sentence were checked for this fix, as recorded here.

the-persona-selection-model	research-1	fixes1: inoculation example now says the post cites Wichers and Tan for the technique and credits the insecure-code result to Betley et al. 2025a


## when-ai-builds-itself

### Fix memo: when-ai-builds-itself (fixes1, 2026-11-12)

Restored the comparison with the 4 June 2026 archive copy after the owner saved the archived text to the vault (archive-copy.md); quotation and added name confirmed by the coordinator.

when-ai-builds-itself	research-1	fixes1: comparison with the 4 June 2026 archive copy restored from the owner's saved text; quotation and added name confirmed by the coordinator


