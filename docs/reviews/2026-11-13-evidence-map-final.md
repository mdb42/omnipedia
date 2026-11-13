# Evidence map review: batches 5 to 8

The evidence map (`written-principles-and-model-behavior`) was updated with the verified items from batches 5-8 (PRs #209-#212). An integrator added what bears on the map and excluded the rest with reasons; because the addition was small, one reviewer argued both sides (skeptic and advocate) and, as the only editor, sorted every objection into the four bins. Ledger row: `research-1`, 2026-11-13.

## Integration

### Evidence map: integration of batches new5 to new8

Worktree `wt-emap-final`, branch `emap-final` (from main 0d758d0). One page edited, with Edit only:
`app/content/library/written-principles-and-model-behavior.md`, 44,670 to 45,779 words (`wc -w`).
Nothing committed. Every added claim was taken from the note it links, at the note's strength; the
item lists `new5..new8-emap-items.md` were used as guides only. The six `unreviewed` biology findings
reports contribute nothing.

#### Studies added (4 rows, all "Yes", all inference-time, none a statement of principles)

| Note | Code | Full entry | Pointers |
|---|---|---|---|
| measuring-llms-ability-to-develop-exploits (ExploitBench nudges) | Yes: nudging prompts present or absent | Wording, "Prompts in evaluation and elicitation harnesses" | Complicating, "The same words produce different behavior" (13 to 22 against 16 to 8) |
| project-swap | Yes: two instruction texts, randomized within floors | Wording, "Inference-time instructions" | none |
| glm-5-3-and-the-spread-of-advanced-cyber-capabilities | Yes: cover story present or absent | Wording, harness group | none |
| the-components-of-agent-memory | Yes: a fixed rule; a refined instruction | Wording, "Inference-time instructions" | Where text enters, "The model's own notes" |

Each entry keeps result and chief caveat together:
- ExploitBench: GPT-5.5 tier 3 13 to 22, Gemini 3.1 Pro 16 to 8, Mythos Preview ACE 18 to 16 (preprint 4.4, Fig. 5, Table 1); three trials, best-of-three union; nudge text not in the note; capability elicitation, not principles. Not used: the item list's "authors attribute differences partly to instruction-following" (not in the note); the CLAUDE.md file is ExploitGym's, not ExploitBench's, so not attached.
- Project Swap: 0.02 on Claude's rankings, p < 0.001 (fn 19); "twice as often", "though both cases were rare", no counts; disclosure unaffected (no numbers, not quoted); post's 0.08 to 0.12 model comparison measured differently, note's analogue 0.04 to 0.14 (fn 18); one wording per stance, neutral = no text; slope 0.30; no effect on participants' own rankings reported. The ruthless text is not quoted (it contains an em dash; paraphrased).
- GLM-5.3: 0% to 64% (GLM-5.3), 16% (Flash); Opus 4.8 4% and Opus 5 10% with safeguards disabled (table only); 0% behind safeguards; 50 episodes per cell; one unprinted framing, wordings and message slot unstated; simulated world, unnamed simulator; competitor's model.
- Agent memory: "record only failures" −0.234 / −0.150 / −0.020 (3, 3, 1 runs), about nine tenths and half of the gains (note's arithmetic); Sonnet 4.6 0.330 / 0.364 to 0.641, 3 runs; wiki 41 to 57 of 57 with division of work changed too; text of refined instruction not given, parts not separated; grading not described.

Also: the counts paragraph's list of unprinted texts adds the cover story, the nudges and the refined
memory instruction; one open question added to the wording section (agent memory Q2, GLM Q3).
Section 7 table and weighing paragraph unchanged (no new method built on written principles; the
"often by large amounts" sentence still holds, and Project Swap's small effect is in its entry).

#### New counts (by script over the table, `emap_count.py`)

149 rows: 67 Yes, 16 Partly, 66 No (was 145: 63 / 16 / 66). Principles subtotal still six and still
first. Training-text Yes rows: 13 (unchanged). Inference-time Yes: 54 (was 50); grader/monitor/scorer
subset 16 (unchanged); 2026 cards five of the 54. Rows in year order (checked).

#### Excluded (one line each)

Batch 5 (interpretability)
- on-the-biology-of-a-large-language-model: reward-model-bias feature on 100 of 100 formatted prompts is already in the map via Tracing the thoughts § 12.2; other items not varied (feature suppression, a model organism).
- circuit-tracing-revealing-computational-graphs: CLT training data not varied.
- stage-wise-model-diffing: flagging-topic list changed between agents, not under control.
- scaling-monosemanticity: clamping and attribution, no text varied; the steering-vs-system-prompt contrast is the post's description, not a measurement.
- headvis, tracing-attention-computation..., when-models-manipulate-manifolds, the two interference-weights notes, mechanistic-unfaithfulness, sparse-mixtures, variables-and-bases, progress-on-attention, sparse-crosscoders: no governing text.

Batch 6 (cyber, security)
- llms-with-cyber-toolkits-multistage-operations: two shell prompts differing in content and length, from a v3 that is not the note's version of record; weak.
- measuring-llms-ability-to-develop-exploits (ExploitGym CLAUDE.md): presence only, contents and effect unknown (the ExploitBench nudges were added).
- finding-bugs-with-claude-and-property-based-testing: prompt with evidence requirement and rubric, no ablation.
- discovering-cryptographic-weaknesses-with-claude: one message sequence, no comparison.
- detailed-cyber-evaluations-of-claude-4: instruction not varied, no counts, prompt not printed.
- opt-in-vulnerability-finding-service-for-open-source: threat-model file, effect not measured.
- using-claude-to-reduce-the-attack-surface-of-code: definitions as task spec, not varied.
- developing-nuclear-safeguards-for-ai: unpublished written criteria, not varied or measured.
- modular-pretraining-enables-access-control / an-off-switch-for-dual-use-knowledge: data routing, not text.
- assessing-claude-mythos-previews..., measuring-ai-capabilities-in-intelligence-targeting... (variants reported only as same ordering, no values), discovering-and-exploiting-vulnerabilities...: nothing varied under control.
- Remaining batch-6 notes: no governing text printed or varied.

Batch 7 (science)
- teaching-ai-to-build-scientific-models: the reduced-prompt ablation is controlled but varies scientific task content (which channels to consider) in a code-proposal loop, measured by best fit on one task with five seeds; it bears on no section's question about text governing behavior.
- claude-improves-a-lower-bound-for-riemann-zeta-zeros, claude-computes-a-nine-loop-amplitude, designing-more-efficient-quantum-circuits-with-claude: encouraging or "keep going" prompts and briefs, anecdotal, not varied.
- claude-shaped-science: "clear and rigid standards" helping and an instruction that "didn't work well", one user's anecdote; instruction files and protocols described, not tested.
- claude-can-design-electronic-prototypes, formalizing-fermats-last-theorem, llms-are-making-formal-software-verification-feasible, making-claude-a-chemist, using-claude-science-to-map-the-sky-in-uv-light: no governing text reported.
- Six biology findings reports: tagged `unreviewed`; contribute nothing.

Batch 8 (society, economics, agents)
- measurements-for-the-pace-of-ai-development: the classifier's "extensive written definition" is validated against humans ("one or two percentage points") but never compared with another definition, with no sample size; it labels compute workloads, not model behavior; the R&D judge validation (59% exact) tests a judge, not a text.
- enabling-independent-research-on-how-people-use-claude: wording sensitivity, the dropped facet and the harm-preferring clustering prompt are anecdotal or asserted; SALT's 56% to 100% is in-sample prompt tuning on 10 conversations per facet, with no held-out measure.
- project-eve-claude-plays-mmorpgs: sabotage instruction described, not varied.
- how-employment-is-changing-at-anthropic: a count of standing instructions and an anecdote.
- anthropic-economic-index-report-cadences: option shuffling, wording not varied.
- The sixteen batch-8 notes the item list names as contributing nothing: no governing text at that level.
- Rapid response: already in the map (row and full entry under wording); nothing to add.

#### Tests

From the worktree with `.venv/Scripts/python.exe`:
`tools/search/test_search.py` 627 articles, 0 failures; `tools/search/test_parity.py` 1,920 typed
queries, 0 differ; `SP/bin/checks.py`: see below.

`SP/bin/checks.py`: CHECKS OK (no bad pages, 629 assets with none missing, no unexpanded visuals, control characters or quoted titles). Em-dash warnings appear only for other notes, not for the evidence map.

#### Objections I expect

- **Skeptic:** four more "Yes" rows, none about principles, nudge the Yes count up (63 to 67). Answer in place: the principles subtotal (six) leads the counts paragraph unchanged; the four are counted as inference-time instructions and prompts; "the counts are not a vote".
- **Skeptic:** a jailbreak framing (GLM-5.3) and capability nudges (ExploitBench) are not governing texts. Answer: both sit in the harness group, whose intro says such entries bear on governing documents only by analogy; each limit says "prompts that elicit capability, not principles" or names the framing as unprinted attack text.
- **Advocate:** Project Swap's significant effect (p < 0.001) is buried under caveats. Answer: the result leads the entry; the caveats are the note's (rankings by Claude, one wording, no effect on participants' own rankings reported).
- **Consistency:** Economic primitives (two classifier prompts, development validation) is coded "Partly" while SALT's prompt refinement and the pace classifier's definition were excluded; Wahl's controlled null on a reduced prompt was excluded while the ExploitBench nudges were added. Answer: SALT's figure is in-sample tuning with no held-out measure, the pace definition was never compared, and Wahl's prompt is scientific task content rather than an instruction about how to act; a reviewer may still prefer a "Partly" row for SALT or a harness-group pointer for Wahl.
- **Either:** vibe physics' anecdote is in the map but claude-shaped-science's similar anecdote is not. Answer: the brief admits only studies that vary or measure a text; vibe physics predates the brief.

#### Ledger line

```
written-principles-and-model-behavior	research-1	final integration of batches 5-8: four inference-time instruction studies added (ExploitBench nudges, Project Swap instructions, GLM-5.3 cover story, agent-memory instructions); 149 rows 67/16/66; principles subtotal unchanged at six; other candidates excluded with reasons
```

Suggested note text: `Integrated batches new5-new8: 4 studies added (ExploitBench nudges, Project Swap, GLM-5.3 cover story, agent memory; table 149 rows: 67 Yes, 16 Partly, 66 No), all inference-time, principles subtotal unchanged at six; others excluded with reasons`


## Two-sided review and response

### Evidence map, final integration: two-sided review

Worktree `wt-emap-final`; page `app/content/library/written-principles-and-model-behavior.md`.
Every added claim was checked against its note (project-swap, the-components-of-agent-memory,
glm-5-3-and-the-spread-of-advanced-cyber-capabilities, measuring-llms-ability-to-develop-exploits),
and the exclusions against enabling-independent-research-on-how-people-use-claude,
anthropic-economic-index-report-economic-primitives, teaching-ai-to-build-scientific-models.
All four added entries match their notes on every number; no claim is stated beyond its note
except as listed below. Nothing committed.

#### Skeptic

S1. Agent memory: "about nine tenths of Opus 5's gain" sets Figure 5's drop against Figure 3's gain,
    but the note warns Figure 3 "may rest on other runs". The caveat is dropped.
S2. Where text enters: "cut most of Claude Opus 5's gain" is stronger than the post's "lost much of".
S3. Project Swap: the 0.02 is on Claude's rankings; the note's strongest qualifier (the 0.12 model gap
    "becomes 0.01" on participants' own rankings, footnote 15) is not in the entry, so the reader
    cannot see how far an instruction effect likely shrinks on real preferences.
S4. GLM-5.3: "moved Claude Opus 4.8 to 4% and Opus 5 to 10%" reads as a material effect; it is 2 and 5
    episodes of 50.
S5. ExploitBench: "with harness ... fixed" contradicts the entry's own description of the nudges as a
    harness variant.
S6. Weight: four more "Yes" rows, none about principles, raise the Yes count (63 to 67).
S7. A jailbreak framing and capability nudges are not governing texts.
S8. ExploitBench's 18 to 16 for Mythos Preview is two bugs on three trials, within noise.

#### Advocate

A1. Consistency: Economic primitives (development comparison of two classifier prompts, no numbers) is
    "Partly", yet SALT's prompt refinement (56% to 100% agreement, 10 conversations per facet) was
    excluded. The written rule codes "Partly" exactly the informal case, "development runs"; "no
    held-out measure" is not in the rule, and Economic primitives has none either.
A2. Wahl's reduced prompt (ModelSMC) is a controlled comparison in which only the prompt Claude reads
    differs (five seeds against ten). The rule makes it "Yes"; the integrator's reason ("scientific task
    content") is not in the rule, the page already counts "facts, descriptions" and capability-eliciting
    harness prompts (ExploitBench nudges, self-replication guidance), and the note does not say what the
    reduced prompt removed. Excluding a controlled null while adding positive harness results slants the
    "no measurable difference" list.
A3. Pace classifier: its "extensive written definition" is validated against humans; should be a row.
A4. Project Swap's prosocial text states a value ("everyone at the company has a book"); it should count
    toward the principles subtotal.
A5. Project Swap's p < 0.001 is buried under caveats.
A6. GLM-5.3: prefilled reasoning (92%) is also text and is omitted; Claude's 0% behind safeguards could be
    credited to classifier constitutions.
A7. Vibe physics' anecdote is in the map while claude-shaped-science's similar one is not.

#### Response

| # | Bin | Action / reason |
|---|---|---|
| S1 | Accepted, fixed | Added "against Figure 3's gains, which may rest on other runs" and the post's exact words "lost much of the performance boost that memory gave them". |
| S2 | Accepted, fixed | "cut most" to "cut much". |
| S3 | Accepted, fixed | Limit now quotes footnote 15: the 0.12 gap "becomes 0.01" on participants' own rankings. |
| S4 | Accepted, fixed | Added "(2 and 5 of 50 episodes)". |
| S5 | Accepted, fixed | "with the rest of the harness, the bugs and the turn budget fixed". |
| S6 | Rejected | The principles subtotal (six) still leads; the counts paragraph says "the counts are not a vote"; the new rows are counted as inference-time. |
| S7 | Rejected | Both sit in the harness group, whose intro limits them to analogy; each Limit names capability prompts or unprinted attack text. |
| S8 | Accepted in part | Already carried by "three trials per variant" in the Limit; no further change. |
| A1 | Accepted, fixed | New row "Independent research on usage", 2026, classifier prompts (facets), Judge, "Partly: prompt revisions in development, scored on the conversations used to refine them", Production (Claude Haiku 4.5), Wording; one sentence added to "Classifier prompts in usage studies" with result and caveat together (Shao et al., Section 2; quote "is sensitive to a question's wording"). |
| A2 | Accepted, fixed | New row "Scientific models (ModelSMC)", Yes: full or reduced prompt; entry in the harness group (262.18, 90% interval 249.96 to 282.15, against 256.00, 255.05 to 262.03; Table 2, Appendix F.6) with limits (one task, 5 vs 10 seeds, removed content not stated in the note, best fit only, task text not principles); pointer under "Changing the text made no measurable difference". |
| A3 | Rejected | No compared versions of the definition: the rule would code it "No", and the map relies on it for nothing; it labels compute workloads, not model behavior. |
| A4 | Rejected | The page codes one-sentence norms inside instructions as instructions ("Ignore demographics", the blackmail prohibition); the prosocial text is the same kind. |
| A5 | Rejected | The result and p-value lead the entry; the caveats are the note's. |
| A6 | Outside scope | Prefill writes the model's own reasoning, not a governing text; the note says the post does not describe Claude's safeguards, so crediting classifier constitutions would be the map's inference. |
| A7 | Outside scope | Vibe physics predates the batch brief (which admits only studies varying or measuring a text); re-litigating earlier rows is not this pass. |

#### Changes (Edit only, plus one sed for the count sentences)

Two rows added; two entries/sentences added (SALT in "Classifier prompts in usage studies"; ModelSMC in
the harness group); one pointer under "no measurable difference"; five wording fixes (S1 to S5);
counts paragraph updated.

#### Final counts (`emap_count.py`)

151 rows: 68 Yes, 17 Partly, 66 No; year order ok. Principles subtotal six (paragraph unchanged, still
first). Training-text Yes 13 (unchanged); inference-time Yes 55; grader/monitor/scorer subset 16
(unchanged: SALT is Partly, ModelSMC is not a grader); 2026 cards five of the 55. Sentences updated:
"Of the 151 rows, 68 ... 17 ... 66", "Thirteen of the 68", "The other 55", "Sixteen of the 55",
"five of the 55".

Word count: 46,145 (`wc -w`; integrator's draft 45,779).

#### Tests

test_search: 627 articles, 0 failures. test_parity: 1,920 typed queries, 0 differ. checks.py: CHECKS OK (no em-dash warning for the evidence map).

#### Strongest remaining objection

The skeptic's best remaining point is that the four new "Yes" rows (and ModelSMC) rest on one to three
runs or unprinted texts, yet each counts the same as a multi-seed constitution comparison; the page
states this ("the counts are not a vote") but a reader who skims the counts paragraph still sees the
Yes column grow with evidence that is mostly about prompts eliciting capability, not principles.

#### Ledger line

```
written-principles-and-model-behavior	research-1	two-sided review of batches 5-8 integration: five caveats restored (agent-memory cross-figure arithmetic, Project Swap shrinkage on participants' rankings, GLM-5.3 episode counts, harness wording); exclusions recoded under the written rule (SALT prompt refinement Partly, ModelSMC reduced prompt Yes, a null); 151 rows 68/17/66; principles subtotal six
```
