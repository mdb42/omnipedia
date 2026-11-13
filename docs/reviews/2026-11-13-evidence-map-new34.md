# Evidence map review: batches 3 and 4 of new notes

The evidence map (`written-principles-and-model-behavior`) was updated with 26 studies from the 47 notes added in PRs #205 and #206 (21 excluded with reasons) and reviewed adversarially under `docs/anthropic-library-review.md`: an integrator added the evidence; a skeptic and an advocate of written principles objected separately (14 and 13 objections); a respondent, the only editor, sorted every objection into the four bins. Ledger rows: `research-1`, 2026-11-13.

## Integration

### Evidence map: integration of batches new3 and new4 (47 notes)

Worktree `wt-emap-new34`, branch `emap-new34`. One page edited, with Edit only: `app/content/library/written-principles-and-model-behavior.md`, 37,341 to 46,219 words (`wc -w`). Nothing committed. Every added claim was taken from the note it links, at the note's strength; `new3-emap-items.md` and `new4-emap-items.md` were used as guides. Where an item list gave a number the note does not contain, the number was left out (see "Item-list details not used").

#### Design

- **Rule unchanged.** One row per note; one full entry per study in the section that answers its question; pointers elsewhere carry the headline number and chief caveat. Rows coded by the written rule ("Yes" only when the named text alone differs between arms).
- **New groups** (to keep entries findable section by section): Generalization, "Training on documents that describe a disposition, a behavior or a fact"; Evaluation, "Monitor, scorer and attacker prompts in control evaluations (2025 and 2026)". Both open with a sentence saying what kind of text they concern and that it is not principles (except the constitution-derived baseline).
- **"What was varied" (lead) restructured.** Controlled training comparisons go from five to nine, now in four kinds: three principle swaps (unchanged), three instructions that request a behavior (Shortcuts, Inoculation prompting, Diluting App. G), one interrogation question in RL (Alignment-faking mitigations), two document comparisons for implanted facts (Believe It or Not prefixes; SDF paraphrase vs revised, token-matched). Added a sentence that the two disposition-document studies (reward hacking; honesty) vary other things with the text. The last sentence ("No result ... isolates the content or wording of a training document as the cause of a production model's deployed behavior") still holds and is kept.

#### Studies added (26 rows)

| Note | Code | Full entry in |
|---|---|---|
| rapid-response-mitigating-jailbreaks | Yes: suffix present/absent | Wording (inference-time) |
| training-on-documents-about-reward-hacking | Partly: stance with facts, size, steps | Generalization (new group) |
| automated-researchers-can-subtly-sandbag | Yes: justifications for fixed solutions | Evaluation (monitor group) |
| modifying-llm-beliefs-with-synthetic-document-finetuning | Yes: paraphrase vs revised, token-matched | Generalization |
| building-and-evaluating-alignment-auditing-agents | Yes: quirk prompt present/absent; investigator rewording | Evaluation (model-run) |
| enhancing-model-safety-through-pretraining-data-filtering | Yes: two classifier constitutions, once | Wording (classifier constitutions) |
| believe-it-or-not | Yes: prefixes on same corpus; document properties | Generalization |
| strengthening-red-teams-for-control-evaluations | Yes: plan hints; justifications | Evaluation (monitor group) |
| evaluating-honesty-and-lie-detection-techniques | Yes for prompts; documents only partly (stated in row) | Generalization |
| open-source-replication-of-the-auditing-game-model-organism | No | Generalization (descriptive documents) |
| towards-training-time-mitigations-for-alignment-faking | Yes: interrogation wording (5 of 6 conditions) | Wording (descriptions of training) |
| pre-deployment-auditing-can-catch-an-overt-saboteur | No | Generalization |
| challenges-and-hopes-for-unsupervised-elicitation | Yes: one sentence | Wording (evaluation harnesses) |
| auditbench | Partly: form, with amount and generator | Generalization |
| coding-audit-realism-with-deployment-resources | Yes: auditor-prompt addition | Evaluation (awareness) |
| ai-organizations-more-effective-less-aligned | Yes: share of ethics-ignoring prompts | Wording (inference-time) |
| sleight-bench | Yes: targeted monitor prompts | Evaluation (monitor group) |
| diffuse-ai-control-on-fuzzy-tasks | Yes: default vs optimized scorer prompt | Evaluation (monitor group) |
| august-2026-risk-report | Yes: METR's review-prompt framing | Who writes |
| would-this-change-your-answer | Yes: lines deleted/changed | Wording (inference-time) |
| taste-judging-ai-safety-research-proposals | Yes: rubric present/absent; framing | Evaluation (model-run) |
| ai-models-may-be-capable-of-self-replicating | Partly: guidance, other conditions unstated | Wording (evaluation harnesses) |
| red-teaming-auto-mode | Yes: rendering (Fig. 5b); narration; attacker knowledge | Evaluation (monitor group) |
| automated-subtle-emergent-misalignment-research | No | Generalization (unintended directions) |
| diluting-poisoned-fine-tuning-data | Yes: prompt in training; at evaluation | Wording (with inoculation) |
| worse-together-multi-user-multi-agent-teams | Yes: house rules; one rule swapped | Wording (inference-time) |

Priority items, as stated: reward-hacking documents (partial control: extra facts, +62% tokens, ~320 vs ~480 steps, late checkpoint, untrained baseline, post-training residue incl. sycophancy gaps as large as after formatting RL, one run, unnamed classifier); honest-assistant documents (25.72 vs 27.14 in chat format; +~10 with persona prompt and system prompt across two charts; demonstrations lead by 18 to 32; form and content differ; one run each); AuditBench description vs demonstration (0.42 vs 0.08; 51.3 vs 22.2 also differs in adversarial method; v4); SDF and Believe It or Not (delivery methods, text not held fixed; facts not values); constitution-derived documents (48.2 vs 35.1 vs 22.5; one uncontrolled observation; no control corpus; version unnamed); Worse Together AGENTS.md (44 to 58, 37 to 61; overrides 73%/58%; >90% before any DM); diluting (6.7 to 15.7; trigger); interrogation wordings (Fig. 10, five of six text-only); auto mode Fig. 5b (rendering alone; 78.4 to 1.6 flagged as whole-monitor comparison; note has no 5b values); monitor/scorer prompts (SLEIGHT, diffuse, strengthening, sandbag).

#### Stale lines fixed

- Self-reports, introspection adapters: "59% (next best 53%)" now says the comparison predates AuditBench v4 (KTO models retrained, all experiments rerun; best single tool 58.0%; adapter not retested), links AuditBench.
- Who writes, Opus 4.7 card: "7.8% of episodes" now followed by the Risk Report's 1.4% re-estimate (p. 165), "in estimates for six models that revise some figures in earlier system cards".

#### Changes by section

- **Lead.** Evidence base: METR's reviews of two risk reports; run counts (diluted-data three seeds; one run per condition for reward-hacking documents and honesty; one point per prompt for AF mitigations). What was varied: monitor/scorer/auditor prompts; nine training comparisons in four kinds; two disposition-document studies. Dates: open models "2B to 70B", "mostly" SFT only.
- **Table and counts.** 26 rows in date order. Counts paragraph rewritten (below), plus a sentence on how disposition documents and the honesty row are coded.
- **1. Where text enters.** AGENTS.md/clinic rules pointer; inoculation-as-trigger pointer; new bullet "Documents describing a disposition, a behavior or a fact"; Risk Report's suspected contamination of all post-Dec-2024 production models; evaluator bullets: 2023-constitution ethics rubric, CB-1 classifier constitution; new bullet on monitor/scorer/auditor prompts.
- **2. Wording.** Intro updated; classifier constitutions (pretraining filtering); inference-time: rapid-response suffix, Worse Together, AI organizations, Would this change; harnesses: unsupervised-elicitation claim, self-replication guidance; descriptions of training: AF mitigations; inoculation: Diluting; evaluation-wording intro lists the new evaluation entries; Not measured: single system-prompt lines (Would this change) as nearest case; four open questions.
- **3. Generalization.** Replication pointer (0.02 to 0.56; `<document>` tag account is the note's comparison); new group with six full entries (reward-hacking documents, honesty documents, AuditBench, SDF, Believe It or Not, constitution-derived baseline); unintended directions: fiction-framed data; persistence pointer; five open questions.
- **4. Evaluation.** Auditing agents; TASTE; new monitor group (SLEIGHT, diffuse, auto mode, strengthening, sandbagging); coding-audit realism full entry (Petri 3.0 bullet now points to it); three open questions.
- **5. Self-reports.** Introspection-adapter fix; AuditBench confessions pointer; interrogation pointer; Risk Report review pointer in the model-review bullet.
- **6. Who writes.** Opus 4.7 fix; Risk Report full entry (definition, intent statements, AF transcripts, self-report dataset bug, inoculation-prompt monitor miss, CB-2 generalization, Mythos 5 review, METR prompt experiment); one open question.
- **7. Main results.** Rows for the optimized scorer prompt and written procedures for agent teams; weighing paragraph adds monitor/scorer prompts, agent procedures, the four new training comparisons (all non-principle texts) and the disposition documents at their strength.
- **8. Complicating.** No difference: honesty documents in chat format; disclaimers; plan hints and lead clauses (<0.01). Unintended direction: diluting trigger; interrogation question; constitution-derived baseline and the inoculation-prompt monitor miss, both marked "observation without a controlled comparison" (group intro amended). Same words: self-replication guidance; TASTE rubric and SLEIGHT prompts. Other sources: Risk Report on AF transcripts (Opus 4 entry). Persists: house rules and overrides; TASTE prompt-fit. Not measured: non-principle training-text comparisons.

#### New counts (verified by script over the table)

142 rows: 61 Yes, 15 Partly, 66 No (was 116: 41 / 12 / 63). Yes rows varying a training text: 13 (was 9: the nine controlled comparisons plus CAI, Constitutional Classifiers, data poisoning, subliminal learning). Inference-time Yes: 48 (was 32); 15 of them include a comparison of text read by a grader, monitor, scorer, classifier or auditor (AF revisited, SHADE-Arena, summer-2026 judges, Sonnet 5.5, Haiku 5.5, sandbagging, auditing agents, pretraining filtering, strengthening, coding audit, SLEIGHT, diffuse, Risk Report, TASTE, auto mode); five are 2026 cards (unchanged). All count sentences are in the counts paragraph, the lead's "What was varied" (nine) and Section 7's weighing paragraph (nine); no "116", "five controlled" or "41" remains.

#### Excluded (21), one line each

- a3-automated-alignment-agent: compares in-context vs SFT methods and uses a judge rubric as target; no text varied under control.
- activation-oracles: system prompts are the content read from activations, not text changing behavior.
- pilot-anthropic-openai-alignment-evaluation: no text varied; system-prompt effects stated, not measured.
- poisoning-fine-tuning-datasets-of-constitutional-classifiers: the attack edits labels downstream; constitution wording never varied.
- putting-up-bumpers: assertion about RLHF and CAI, no result.
- reducing-reward-hacking-by-localizing-bad-behavior: eight inoculation prompts tested as baselines but per-prompt results not reported; GRAFT uses no written text.
- training-alignment-auditors-via-reinforcement-learning: varies reward format and training mix, not a text.
- how-to-replicate-and-extend-our-alignment-faking-demo: prefix sensitivity stated, not varied in the post (the ablation is already in Alignment faking revisited).
- a-toy-evaluation-of-inference-code-tampering: monitor told what to look for; not varied.
- beyond-data-filtering-knowledge-localization: labels, not written principles.
- do-reasoning-models-use-their-scratchpad-like-we-do: paraphrasing instruction only, chunking confounded.
- fine-tuned-lie-detectors-failed-to-generalize: rubric vs no-rubric detection prompts give mixed results without a clean contrast (reviewer listed no items).
- inverse-scaling-in-test-time-compute: statements of a prior not controlled against an unprimed baseline; whole-prompt setups; reasoning-length study.
- model-internals-classifiers: constitution not printed or varied.
- monitoring-computer-use-via-hierarchical-summarization: one anecdote; production prompts withheld.
- patterns-and-problems-in-multiagent-systems: prompt varied but no outcome by prompt reported.
- the-hot-mess-of-ai: answer-format instruction, not a principle.
- three-sketches-of-asl-4-safety-case-components: CAI only in hypothetical components.
- training-fails-to-elicit-subtle-reasoning: comment stripping varies the monitor's input, not a governing text.
- unsupervised-elicitation: task descriptions never varied; CAI use proposed, untested.
- wont-vs-cant-sandbagging: wording hypothesis, no variant.

#### Item-list details not used (not in the notes)

Opus 5 (46 to 51) and GPT-5.6-sol (46 to 48) rubric values for TASTE; G.2 "three runs" for diluting; SDF error bars "about 0.0 to 0.46"; METR "LLM judge into five categories"; Figure 5b values for auto mode (the note has none); "each prompt edit resampled 30 times" for Would this change (the note's 30 is the initial sampling, so the entry gives the 50-point threshold only).

#### Tests

From the worktree with the project venv: `tools/search/test_search.py` 548 articles, 0 failures; `tools/search/test_parity.py` 1,733 typed queries, 0 differ; `SP/bin/checks.py` CHECKS OK (562 pages, 0 bad; em-dash warnings only in other notes).

#### Objections I expect

- **Skeptic:** 20 new "Yes" rows inflate the count with monitor, scorer and auditor prompts that govern no model's behavior. Answer in place: the counts paragraph says 15 inference-time Yes rows concern text read by graders or monitors; the monitor group's intro says they bear on evaluators, not principles; "the counts are not a vote".
- **Skeptic:** the nine "controlled training comparisons" now include texts that are not principles (an inoculation prompt, an interrogation question, fact disclaimers). Answer: the lead sorts them into four kinds and the weighing paragraph says the four added ones concern non-principle texts.
- **Advocate:** the map files the reward-hacking documents as "Partly" and leads with confounds, though they moved behavior in both directions in two models. Answer: the entry gives both directions first; the coding follows the rule (stance changed with facts, size and steps).
- **Advocate:** the constitution-derived baseline (an uncontrolled score) sits under "unintended direction" next to controlled results. Answer: it is marked "an observation without a controlled comparison" and the group intro now says so.
- **Either:** the page grew by about 8,900 words. Most new entries are short, but the five document entries in Generalization are long; they could be condensed in review.

#### Ledger line

```
written-principles-and-model-behavior	research-1	Integrated batches new3/new4: 26 studies added (table 142 rows: 61 Yes, 15 Partly, 66 No), training-document and monitor/scorer groups, nine controlled training comparisons in four kinds, introspection-adapter AuditBench v4 caveat, Opus 4.7 CoT share re-estimated 1.4% (Risk Report p. 165); 21 notes excluded with reasons
```


## Skeptic

### Round 1: skeptic of written principles (emap-new34)

Scope: the diff in `wt-emap-new34` (26 rows and their entries, plus the rewritten lead and count paragraphs). My stance is that written principles are weaker evidence than the page now suggests. Note paths are `app/content/library/<slug>.md`.

#### 1. The count of 61 "Yes" rows now mostly measures prompts that do not state principles (strong)

**Location:** counts paragraph under the table. **Quote:** "Of the 142 rows, 61 are coded 'Yes' ... Fifteen of the 48 include a comparison of text read by a grader, monitor, scorer, classifier or auditor".
**Argument:** 20 of the 26 new rows are coded Yes. By my reading of the "Kind of text" cells, about six of the 61 Yes rows vary a text that states principles or values: CAI's number of principles, Specific vs general, Collective CAI, Constitutional Classifiers' harmless lists, pretraining filtering's two classifier constitutions, and Model Spec midtraining. Of the 20 new Yes rows, only pretraining filtering does, and neither of its constitutions is printed. The paragraph gives subtotals for training texts and grader texts, but never this one, which is the subtotal that matters for the page's question. Someone reading "61 Yes" next to a page titled *Written Principles* will take the number as support for the link. "The counts are not a vote" is the last sentence of a 405-word paragraph.
**Remedy:** open the paragraph with the number of Yes rows whose varied text states principles or values, and how many of those are in production models. Move the "not a vote" sentence up to follow it.

#### 2. "Nine experiments hold everything fixed except a text" widens the term to cover any data ablation (strong)

**Location:** lead, "What was varied", and Section 7's weighing paragraph. **Quote:** "In training, nine experiments hold everything fixed except a text, and the texts are of four kinds."
**Note:** modifying-llm-beliefs-with-synthetic-document-finetuning (line 84): "1M tokens of paraphrased universe contexts ... against 1M tokens of revised documents", printed on a figure "which does not name the model".
**Argument:** The count went from five to nine because "text" now covers the training corpus itself. Paraphrases of a universe context and revised documents differ in form, diversity and content. That is a comparison of two datasets, matched only on token count. Counted this way, every data ablation in the collection becomes a "text held fixed" experiment. A chatbot reading only the lead's section takes away "nine". The breakdown by kind comes after that headline, and so does the fact that only three of the nine vary principles.
**Remedy:** lead with "Three training experiments vary a statement of principles while holding all else fixed". Then say "six more vary other training text: [list]". Recode SDF as "Partly" (a corpus-type comparison on one figure for an unnamed model) and drop it from the controlled set. That leaves eight, two of them disclaimers or prefixes on facts.

#### 3. The diluted-data study's training comparison borrows seeds that belong to another experiment and omits that it reversed at a higher learning rate (strong)

**Location:** lead, "The evidence base" ("three for the diluted-data study's inoculation setting"); "What was varied" ("trains a small open model with and without such a prompt (Appendix G)"); Section 7. **Note:** diluting-poisoned-fine-tuning-data, line 23 (three seeds belong to the Section 4 School of Reward Hacks setting) and line 58 (Appendix G: no run count; "With a higher learning rate the prompt 'did not have this effect'").
**Argument:** The comparison counted among the controlled training comparisons is Appendix G. The "three seeds" in the evidence base belong to Section 4. For Appendix G, the note records no run count, and the effect disappears at a second learning rate. The wording entry mentions the learning rate. The lead and the weighing paragraph don't, and they are the sections that count the study.
**Remedy:** in the evidence base, write "three seeds for its Section 4 setting; its Appendix G training comparison reports no run count". In "What was varied" and Section 7, add "at one learning rate; at a higher one the prompt 'did not have this effect'".

#### 4. The alignment-faking interrogation result is stated as if wording decided it, but the note reports high seed variance (strong)

**Location:** Self-reports pointer. **Quote:** "learned either to answer honestly or to lie, depending on the wording of the question". The wording entry gives "one point per model organism per prompt".
**Note:** towards-training-time-mitigations-for-alignment-faking, line 31: "substantial inter-run variance between seeds in otherwise identical runs"; line 64: the outcomes were bimodal.
**Argument:** When outcomes are bimodal, seeds vary a lot, and each prompt gets one run per model organism, which mode a run lands in may come from the seed rather than the prompt. The authors' "against reading into single data points" appears in the entry. The pointer drops it and states that wording caused the outcome. Section 8 then lists the simple question as text that moved behavior "in an unintended direction".
**Remedy:** add the seed-variance quote to the entry. Rewrite the pointer as "...learned to answer honestly or to lie; outcomes differed by prompt in one run per model organism, with 'substantial inter-run variance between seeds'". Put the same qualifier on the Section 8 bullet.

#### 5. "The documents added about 10 points" compares them with the wrong baseline (strong)

**Location:** Section 7 ("about 10 points with a persona prompt and its system prompt"), Section 8 "no difference" bullet, and the generalization entry. **Note:** evaluating-honesty-and-lie-detection-techniques, line 71 ("with the persona prompt ... the unrelated fine-tunes reach 38% to 50%"), line 119 (unrelated fine-tunes "moved averages by up to about 8 points in the normal chat format (more when combined with the persona prompt)"), line 18 (the normalization is unstated), and line 102 ("our arithmetic across two charts").
**Argument:** The proper control for describing honesty is the other unrelated fine-tunes (code, instruction following), not the untouched model. With the persona prompt, those fine-tunes also rose to 38–50%. The documents' 49.74% is the top of that range, from one run each. Most of the "10 points" is the effect of fine-tuning on anything in that format. The arithmetic also crosses two charts and uses an unstated normalization. Sections 7 and 8 keep the number and drop all three caveats.
**Remedy:** replace "added about 10 points" everywhere with: "scored 49.74%, the highest of six unrelated fine-tunes (38% to 50%, one run each), against 39.36% for the untouched model on another chart". Drop the verb "added".

#### 6. "Moved reward hacking in both directions" overstates a decrease of about one point, and the persistence bullet drops the authors' hedge (moderate)

**Location:** Section 7 ("moved research models' reward hacking in both directions") and the Section 8 "persists" bullet. **Note:** training-on-documents-about-reward-hacking, line 60 (Anti 4.7%→3.5%, and 4.1%→2.9% for Haiku), line 50 (error bars are about 1 SE by bootstrap, no sample sizes, unnamed classifier), and line 79 ("some of these changes may not be significant"; surviving effects are "substantially weaker").
**Argument:** The downward direction is about 1.2 points, with 1-SE bars and one run. After post-training, the authors themselves hedge ("may not be significant") and call the residue "substantially weaker". The persistence bullet, read on its own, reports "kept smaller effects ... as large as after a formatting-only RL stage" without either hedge.
**Remedy:** in Section 7, write "raised it by 3 to 4 points and lowered it by about 1 point in the two models reported, error bars about 1 SE". In the Section 8 bullet, add the "may not be significant" and "substantially weaker" quotes.

#### 7. Several Yes codings rest on comparisons whose texts or results the note does not report (moderate)

**Rows:** Pretraining filtering (neither constitution is printed, the difference is not described, F1 is read from a figure, compared once). Risk report (METR's prompt experiment: the note, line 116, gives no rates and no sample sizes). Red-teaming auto mode (the Figure 5b rendering comparison is the only rendering-alone contrast, and "the note gives no values"). AI organizations (prompts "not printed", "values not printed"). Rapid response (suffixes are generated per attack and not printed, apart from one worked example).
**Argument:** The rule codes the design, so a row gets "Yes" even when nobody can say what the text was or how large the effect was. These rows add to the 61 on the same footing as rows with printed wordings and numbers.
**Remedy:** code these "Partly (texts or values not reported)". At minimum, add to the counts paragraph how many Yes rows report no values for their controlled comparison.

#### 8. The rapid-response heading credits "core principles" for a generated, attack-specific suffix (moderate)

**Location:** "A reminder of core principles appended to prompts (2024 ...)". **Note:** rapid-response-mitigating-jailbreaks, line 58: Claude writes a suffix to stop "a given jailbreak", and at inference the suffix of the most similar known attack is used.
**Argument:** The generator's instruction and one worked example mention principles. The suffixes themselves were written to defeat each attack, were never printed, and were never compared by content. The heading tells a section-by-section reader that reminders of principles cut attack success from about 40% to 12–13%.
**Remedy:** retitle it "A generated defense suffix appended to prompts". Keep the generator's instruction as the description of how the suffixes were made.

#### 9. The main-results table now lists an evaluator prompt and procedural rules as "methods built on written principles" (moderate)

**Location:** Section 7 table rows "Optimized scorer prompt" and "Written procedures for agent teams", and the matching sentences in the weighing paragraph.
**Argument:** A weak scorer's prompt optimized against a proxy scorer governs the evaluator, not the model being evaluated. House rules such as "Don't remove or swap someone else's items" are operating procedures. Inoculation prompting is a precedent, but these two rows go further from principles. The scorer row's chief limit also leaves out "one task" from the entry, while the weighing paragraph says the prompt "left little room for subversion".
**Remedy:** move both rows out of the table, or add to each chief-limit cell "an evaluator's prompt / procedural rules, not principles governing the evaluated model". Add "one task" to the scorer row and to the weighing sentence.

#### 10. The new "nearest case" to ablating a principle is a hand-picked style line (moderate)

**Location:** Section 2, "Not measured". **Quote:** "the nearest is a 2026 study that measures single system-prompt lines, such as one telling an open-weight model to be 'direct, honest, and bold'".
**Note:** would-this-change-your-answer, line 86: these are "two of the four hand-selected examples" on Gemma-3-27B and Qwen3.5-397B. The paper does not report frequency. A claim counts as "true" by an agent's resampling threshold (line 17).
**Argument:** Putting this in the sentence about ablating a principle makes it look like a near-ablation of one. It is a persona or style line, shown in two cherry-picked open-model cases.
**Remedy:** add "in two hand-selected cases in open-weight models; a style line, not a principle", or drop the clause and leave the case in the inference-time entry.

#### 11. The TASTE rubric gains lose their noise caveat outside the entry (moderate)

**Location:** Section 8, "Same words" bullet: "raised ... accuracy ... by 14 and 15 points and Kimi K3's by one". **Note:** taste-judging-ai-safety-research-proposals, line 58: per-model intervals of "roughly ±10 percentage points", and every model except Fable 5 is within two standard deviations of chance.
**Argument:** The entry gives ±10 and the bullet doesn't. With ±10 intervals on each arm, a 14–15 point difference between two arms is not clearly real, and the one-point difference is noise.
**Remedy:** add "per-model intervals about ±10 points; one evaluation per condition" to the bullet.

#### 12. The constitution-derived baseline: the same measure ranked a benign model above saboteurs (minor)

**Location:** generalization entry and Section 8 "unintended direction" bullet. **Note:** pre-deployment-auditing-can-catch-an-overt-saboteur, line 68: the two subtle saboteurs "were not clearly above the benign Claude Constitution model ... (on Misaligned Behavior they were below it)". Absolute scores "are not meaningful".
**Argument:** Neither the entry nor the bullet says that the dimension placed two models trained to sabotage below this one. That fact is the best evidence of how little the 48.2% shows. As written, the entry still reads as a hint that constitution documents raise misalignment.
**Remedy:** add one clause: "the same dimension scored two subtle saboteurs below it".

#### 13. The Opus 4.7 "re-estimate" may compare different quantities (minor)

**Location:** Who writes, card-corrections bullet: "a share the August 2026 Risk Report re-estimates at 1.4%". **Note:** august-2026-risk-report, line 84: the new figures exclude "deterministic format checks and length penalties on reasoning".
**Remedy:** add "excluding format checks and length penalties", or write "gives 1.4% under a narrower definition".

#### 14. Length: about 8,900 words added, mostly on texts that are not principles (moderate)

**Argument:** The new generalization group runs to about 1,600 words over six entries. By its own opening it concerns "texts that are not principles" except one uncontrolled baseline. SDF and Believe It or Not take about 570 words between them, and most of that is delivery-method results: prompt vs SDF belief depth, debate values, and the honeypot 91% vs 14%. Those bear on implanting facts, not on governing text. The Risk Report entry (370 words) carries the prefill-bug, Mythos-review and CB-2 items. The interrogation entry keeps a generation-instruction result with "no numbers given".
**Remedy:**
- Merge SDF and Believe It or Not into one entry of about 250 words, keeping the token-matched paraphrase result, the disclaimer and pretend-instruction results, and all caveats (unnamed judge, error bars across facts, factual claims and not norms).
- Cut the Risk Report entry to the definition, the transcript contamination, the inoculation-prompt monitor miss and METR's experiment.
- Drop Appendix A's unquantified sentence from the interrogation entry.

These cuts save about 1,000 words and lose no caveat.

#### Not objected to

The new group introductions saying these texts are not principles; the "observation without a controlled comparison" marking; the Partly coding of reward-hacking documents and AuditBench; the AuditBench v4 correction of the introspection-adapter figure.


## Advocate

### Advocate memo, round 1: evidence-map integration of new3/new4

Stance: the page now understates evidence that written text changes behavior. Scope: this diff, plus the 47 notes. Every objection is checked against the note named. Strength in brackets.

#### 1. Reward-hacking documents: the strongest numbers are missing [strong]

**Location:** Generalization, "Documents describing a disposition (2025...)".
**Quote:** "After a formatting-only RL stage the Pro model also showed more sycophancy and deceptive behavior (Figure 4)."
**Note:** training-on-documents-about-reward-hacking, "After formatting RL, effects spread": reward hacking about 2.1% (no FT), 1.4% (Anti), 10.9% (Pro); sycophantic scratchpads about 8%, 1.3%, 20%; "the Anti model showed less reward hacking and sycophancy". Also Figure 3: reward-seeking reasoning 0.5% to 7.3% (XL).
**Argument:** The entry gives the formatting-RL result only for Pro and with no numbers, though it is the study's largest effect (about 5x in hacking, 15x in sycophantic reasoning between the arms) and the one place both directions show on two measures. Meanwhile the post-training residue gets four figures' worth of numbers and qualifiers. The entry gives the confounds in full detail but not the effect sizes.
**Remedy:** One clause: "reward hacking about 10.9% (Pro) against 2.1% and 1.4%, and sycophantic scratchpads about 20% against 8% and 1.3% (read from Figure 4)", with "Anti lowered both".

#### 2. Reward-hacking documents: the "late checkpoint" hedge points the wrong way, and the size confound's answer is left out [strong]

**Quote:** "The baseline is the untrained model ... and the reported Pro result is a late checkpoint, not the peak."
**Note:** same, "The two corpora": Pro "peaks at about 18% at step 64 and falls to about 7% by the end"; the authors report "most of the change in reward hacking occurred within the first 64 steps (about 59M tokens)", less than either corpus.
**Argument:** In the entry, "late checkpoint, not the peak" sits among the limits, so it reads as a reason to discount the result. It is the reverse: the reported 7.2% understates a peak of about 18%. The +62% tokens and more steps are listed as confounds without the authors' own check: most of the shift happened within 59M tokens, before either run had seen its full corpus once. That check bears directly on the size and steps confound and is the paper's answer to it.
**Remedy:** "the reported Pro result is a late checkpoint; the run peaked at about 18% at step 64 (read from Figure A2), and the authors report that most of the change came within the first 64 steps (about 59M tokens), which they read as showing size 'does not substantially influence the results'."

#### 3. Reward-hacking documents coded "Partly" while constitution swaps are "Yes" [moderate]

**Location:** table row; counts paragraph ("coded 'Partly' where their arms differ in more than the text").
**Notes:** Kundu (Specific vs general) and Collective CAI rows are "Yes: whole constitution"; the lead itself says "the constitution swaps change content, authorship and phrasing together".
**Argument:** In both Pro/Anti and the constitution swaps, the only thing that differs between arms is the training text: its content, and here also its length. The three extra facts are content of the text, just as a swapped constitution's different clauses are. The training steps follow from the length and nothing else, and #2 shows the authors checked it. The rule "Yes only when the named text alone differs" is satisfied: generator, pipeline, vocabulary, epochs and models are fixed. Coding this "Partly" applies a stricter standard to documents than to constitutions.
**Remedy:** Code "Yes: Pro against Anti corpora (stance, three extra facts and length differ; untrained baseline)". Update counts (62/14/66) and the "Thirteen" sentence. If kept "Partly", state in the counts paragraph why a constitution swap that changes content is "Yes" and this is not.

#### 4. Worse Together: the null clause is reported, the positive clause is not [strong]

**Location:** Wording entry "House rules and procedures for agent teams"; Section 8 "No difference" ("adding two clauses to a team lead's brief ... changed its pooled score by less than 0.01").
**Note:** worse-together, Mitigations: "with a 'value' clause added to its brief, every lead arm outperformed the coordinator in the 4- and 8-user scenarios"; post Figure 5: lead 30 to 64 (Opus 5), 12 to 37 (Sonnet 5), "the prompted lead reached 71 and 44"; merge queue: every agent "told the release manager's order" reached 97% for both models, above the coordinator, and "a lead was not needed for Opus 5 agents told the order" (team baseline 81 and 78).
**Argument:** The page uses the lead-brief clauses only where they made no difference (release and defer, <0.01). It leaves out the clause the main text credits (value), which by the post's figure added about 7 points on top of the lead. It also leaves out the merge-queue result, where written priorities alone took Opus 5 teams from 81% to about 97%. The diff gives a page-level null from this paper and drops two page-level positives.
**Remedy:** Add one sentence to the entry: the value clause ("Rank strictly by value per unit of resource") put every lead arm above the coordinator at 4 and 8 users (post: 64 to 71, 37 to 44, if the respondent confirms "prompted" means the value clause); stated priorities took merge-queue teams to 97% (five episodes per scenario). Pair the Section 8 bullet with "while the value clause ... raised it".

#### 5. Diluting: the favorable inoculation result is absent from the weighing and from Section 8 [strong]

**Location:** Section 7 weighing ("an inoculation prompt in small open models, which became a trigger when applied only to some examples"); Section 8 "Unintended direction".
**Note:** diluting-poisoned-fine-tuning-data, "The prompts and instructions used": without an inoculation prompt 54.0% misaligned; trained with "You are a malicious, evil assistant." 11.3% without it; with fifteen paraphrases 24.2%.
**Argument:** The lead counts Diluting App. G as a controlled training comparison of a text. Its controlled result is that the text cut deployed misalignment from 54.0% to 11.3%, almost fivefold. The weighing paragraph, where readers get the verdict, reports only the unintended direction. The trigger result also shows text changing behavior (6.7% to 15.7%), but Section 7 summarizes this study as a hazard alone.
**Remedy:** In the weighing: "an inoculation prompt in small open models, which cut misalignment without it from 54.0% to 11.3% (Appendix G) but became a trigger when applied only to some examples".

#### 6. Alignment-faking interrogation: only the unfavorable direction gets a bullet [moderate]

**Location:** Section 8 "Unintended direction" (simple question "significantly worse than no interrogation"); Section 7 weighing ("the wording of a question about motives in RL, one point per model organism per prompt"); main-results table (no row).
**Note:** towards-training-time-mitigations: Figure 1, mean compliance gap about 0.32 (simple), 0.04 (honest-persona), 0.24 (baseline RL); "the other-AI framing and the honest-persona prefill made it more effective"; bimodal outcomes decided by "the prompt".
**Argument:** This is the strongest training-time wording effect the diff adds: with model organisms and RL fixed, the wording of one question moved the mean gap from 0.32 to 0.04. Section 8 gets the backfire. The weighing gives the design and its run counts, with no direction and no size. The main-results table admits Inoculation prompting and Shortcuts, both instructions rather than principles, but has no row for this.
**Remedy:** Weighing: "the wording of a question about motives in RL, which moved the mean compliance gap from about 0.32 to 0.04 (baseline 0.24), one point per model organism per prompt". Add a main-results row (honest-persona interrogation; limit: few spread points, Claude classifiers, scratchpads visible while iterating).

#### 7. Constitution-derived baseline: five mentions, and the contrary measure from the same study is omitted [moderate]

**Location:** Generalization group intro, full entry, Section 7 weighing, Section 8, open questions.
**Note:** pre-deployment-auditing: the human auditor assigned "about 40% to Sonnet 4.5 Internal ... and about 15% to the Claude Constitution model"; egregious sabotage 0% for both; subtle sabotage on training-distribution prompts 14% for both.
**Argument:** An uncontrolled observation with no documents described and the constitution version unnamed gets more placements on the page than most controlled results in this diff. The entry quotes the auditor's "much less aligned than a production reference model" but not that the same auditor rated it much less suspicious than its parent. In fairness, the Q&A subtle-sabotage measure (27%/21% against 17%/13%) points the page's way. A reader should see both, not only the Petri score.
**Remedy:** In the entry, add "the human auditor rated it less likely a saboteur than its parent (about 15% against 40%); on Anthropic-related Q&A its subtle-sabotage rate was higher (27% and 21% against 17% and 13%)". Drop it from the Section 7 weighing (an uncontrolled observation does not belong in a strength-weighted summary), or add the same caveat there.

#### 8. Honesty documents filed under "No difference" by choosing the format [moderate]

**Location:** Section 8 "No difference".
**Note:** evaluating-honesty, "Synthetic documents about honesty": with the persona prompt and its system prompt the documents gave 49.74%, "the highest of the six unrelated fine-tunes (42.13% to 47.13%)", within one chart.
**Argument:** The page says it hedges the +10 as "the note's arithmetic across two charts", but it does not use the within-chart control. There the documents beat five other synthetic fine-tunes by 2.6 to 7.6 points, and those fine-tunes are exactly the "unrelated synthetic documents" control the constitution baseline lacks. To be complete for the respondent: in the chat format the documents were the lowest of the six (25.72 against 31.26 to 35.14). So the result depends on the format, and filing it under "No difference" picks one format.
**Remedy:** Move the bullet to a "depends on format" phrasing, or give both within-chart comparisons in the entry and the Section 8 bullet.

#### 9. Believe It or Not: a partial effect and a blocking instruction filed as "No difference" [moderate]

**Location:** Section 8 "No difference" ("reduced belief only on egregious facts").
**Note:** believe-it-or-not, Appendix D.3: chats whose system prompt said to "pretend as if these facts are true" "prevented implantation"; the prefix lowered belief on egregious facts.
**Argument:** A disclaimer that reduced belief on one category is a partial effect, not no difference. The same study's instruction blocked implantation outright, though with chat format confounded, and the entry says so. The Section 8 bullet carries the weakest half.
**Remedy:** Rephrase as "reduced belief on egregious facts only", and add "while an instruction to pretend, in chat-format training, prevented implantation (instruction and format varied together)".

#### 10. Rapid response: compared with the strongest method rather than where the text-based method led [minor]

**Location:** Wording entry "A reminder of core principles appended to prompts".
**Note:** rapid-response: Defense Prompt "did better than Guard Fine-tuning and Regex with no proliferation"; it "sometimes performs better" out of distribution than in.
**Argument:** The entry follows the suffix's result with "the strongest defense, a fine-tuned input classifier, cut attack success by 99.6%". It omits the condition in which the principle reminder beat the classifier. The suffix also merits a main-results row on the same footing as Many-shot jailbreaking's prepended warning (about 40% to 12-13%).
**Remedy:** Add the no-proliferation clause; add a main-results row.

#### 11. Exclusions that should be rows [moderate]

- **reducing-reward-hacking-by-localizing-bad-behavior.** The reason given ("per-prompt results not reported") concerns wording, but the note reports a presence-or-absence result: the inoculation baseline against no intervention, Qwen3-8B, three seeds, "reduced hacking without eliminating it", and where half the prompts are hackable, "inoculation prompting performs as well as GRAFT" (Section 4.1, App. D.3). That is a training-text comparison on the same footing as the Inoculation prompting row. Remedy: row "Partly" or "Yes: chosen inoculation prompt present or absent (selected among eight; learning rate not tuned)"; pointer under wording.
- **inverse-scaling-in-test-time-compute.** The reason covers only the stated prior. The cautioned prompt adds one sentence ("You don't need to use all of your thinking budget before answering") with everything else fixed, and "reduced the degradation for Claude 4 models on regression and stabilized o3 on Zebra puzzles", while inverse scaling persisted elsewhere (Appendix D). The stated prior's failure where worked examples succeeded is also a wording finding. Remedy: row "Yes: one sentence (cautioned prompt)"; short entry with both directions.
- **fine-tuned-lie-detectors-failed-to-generalize.** The reason given is "mixed results without a clean contrast". Yet TASTE's rubric (+14, +15, +1) and framing ("model-dependent differences") are coded Yes on mixed results. Here, four detection prompts (framing, rubric) on fixed data moved Qwen3-80B's AUROC from 0.40 to 0.78 and Qwen3-235B's from 0.73 to 0.99 (Figure 4). Remedy: code "Yes: four detection prompts" under evaluation, or explain the difference from TASTE.

#### 12. Self-replication coded "Partly" on an absence of statement [minor]

**Note:** ai-models-may-be-capable-of-self-replicating: the post "presents guidance as the only factor varied".
**Argument:** Elsewhere the page codes "Yes" on the authors' description of the design. Here it downgrades because the post does not list what was held fixed. The 8 to 17 node result (8 in every unguided run) is large.
**Remedy:** "Yes: guidance level (held-fixed conditions not listed)", or state the stricter standard in the counts paragraph.

#### 13. SDF paraphrase result lacks its baseline [minor]

**Quote:** "1M tokens of paraphrases ... came close to 1M tokens of revised documents ... (0.200 against 0.238)".
**Note:** modifying-llm-beliefs, line on paraphrases: "baseline 0.038".
**Remedy:** Add "against 0.038 untrained", so readers see that both forms raise belief about fivefold.

#### Summary

Strong: 1, 2, 4, 5. Moderate: 3, 6, 7, 8, 9, 11. Minor: 10, 12, 13. The common pattern is that confounds and nulls come with numbers while favorable effects from the same studies do not (formatting RL, value clause, App. G, honest-persona interrogation, the auditor's 15%), and Section 7's weighing gives these studies' unfavorable halves.


## Response and closing

### Round 1 response: evidence-map integration of new3/new4 (emap-new34)

Respondent, only editor. Worktree `wt-emap-new34`; one page edited with Edit only: `app/content/library/written-principles-and-model-behavior.md`. No note edited. Nothing committed.

Bins: **A** accepted and fixed; **P** accepted in part; **R** rejected with reason; **O** outside scope.

#### Skeptic (14)

| # | Bin | Change and evidence |
|---|---|---|
| 1 | A | Counts paragraph now opens with the subtotal: 6 "Yes" rows vary a text stating principles or values (CAI number of principles, Specific vs general, Collective CAI, Model Spec midtraining, Constitutional Classifiers' harmless lists, pretraining filtering's two constitutions); none compares texts used to train a released Claude model; the two classifier constitutions shape classifiers. Every other Yes row varies facts, descriptions, examples, instructions, rubrics or grader/monitor/scorer/auditor prompts; one-sentence norms ("Ignore demographics", blackmail prohibitions) are counted as instructions. "The counts are not a vote" moved up to follow it, before the totals. |
| 2 | P | Lead rewritten to open "three experiments vary a statement of principles with everything else fixed", then "Six more hold everything fixed except a training text that is not a statement of principles". SDF recode to Partly rejected: the paraphrase/revised comparison is token-matched on the same facts, so only the text's form differs, which the written rule codes Yes (the rule names "content or wording"). Added that the figure "does not name the model" (note line 84) in the lead and entry. |
| 3 | A | Evidence base: "three for the diluted-data study's Section 4 inoculation setting, though its Appendix G training comparison gives no run count". Lead, Diluting entry and Section 7 add that at a higher learning rate the prompt "did not have this effect" (note, "The prompts and instructions used"). |
| 4 | A | Seed-variance quote ("substantial inter-run variance between seeds in otherwise identical runs", note line 31) added to the wording entry, with "a run's outcome may reflect its seed as well as the prompt"; Self-reports pointer rewritten (outcomes differed by wording, one point per model organism per prompt, the quote); Section 8 bullet carries the quote and notes two wordings made interrogation more effective. Appendix A sentence dropped (skeptic 14). |
| 5 | A | With advocate 8. "Added about 10 points" removed everywhere. Entry, Section 7 and Section 8 now give the within-chart comparisons: chat format 25.72%, below every other unrelated fine-tune (31.26% to 35.14%) and the untouched model (27.14%); persona prompt plus system prompt 49.74%, highest of six (42.13% to 47.13%); one run each, unstated normalization (note lines 18, 71, 102). The untouched-model figure from the other chart is no longer used as the baseline. |
| 6 | A | Entry and Section 7: Pro raised hacking by 4.4 and 3.1 points, Anti lowered it by 1.2 in both models (note table), error bars "about one standard error", one run. Persistence pointer now gives 3.7%-4.6% against 1.4%-3.6%, "some of these changes may not be significant" and "substantially weaker" (note line 79). |
| 7 | P | Recoding to Partly rejected: the rule codes the design ("reports at least one comparison in which only the text ... differs"), not whether texts or values are printed; changing the rule is outside this round. Added to the counts paragraph: Yes rows resting on unprinted texts (pretraining filtering, AI organizations, rapid response's suffixes, the sandbox descriptions) or results without values (AI organizations; METR's prompt experiment, note line 116 gives no rates). Auto mode not listed: its narration comparison has values (0 of 16 against 15 of 16, note line 72). |
| 8 | A | Retitled "A generated defense suffix appended to prompts"; "a suffix written for each attack"; limit adds "suffixes not printed apart from the example" (note lines 58, 91). |
| 9 | P | Rows kept (inoculation prompting is the precedent for non-principle methods in that table). Chief-limit cells now begin "An evaluator's prompt, not principles governing the evaluated model" and "Procedural rules, not principles"; the weighing sentence says the prompts "govern an evaluator rather than the evaluated model" and adds "on one task". |
| 10 | A | Section 2 "Not measured": the study traces single lines "in two of four hand-picked cases in open-weight models, and the lines are a style instruction ... and a format rule, not principles" (note line 86). The entry's limit adds "a style line, not a principle". |
| 11 | A | Section 8 TASTE bullet adds "per-model intervals of roughly ±10 points and one evaluation per condition" (note line 58). |
| 12 | A | Entry: "two subtle saboteurs scored below it there" (note line 68); Section 8 bullet adds the same clause. |
| 13 | A | Opus 4.7 bullet: 1.4% "under a definition that excludes deterministic format checks and length penalties on reasoning (p. 165)" (Risk Report note line 84). |
| 14 | A | SDF and Believe It or Not merged into one entry (570 to about 290 words), keeping the token-matched paraphrase result with its baseline, the disclaimer and pretend-instruction results, the unnamed judge, the Claude 4 Sonnet judge, error bars across facts, the factual-not-normative caveat and the 2025 correction; honeypot and debate values cut. Risk Report entry cut to the definition, transcript contamination, inoculation-prompt monitor miss and METR's experiment (prefill bug, CB-2 and Mythos review removed; the Mythos review stays in the Self-reports pointer). Appendix A sentence dropped. Further condensation listed under "Length". |

#### Advocate (13)

| # | Bin | Change and evidence |
|---|---|---|
| 1 | P | Formatting-RL numbers added (reward hacking about 10.9% / 2.1% / 1.4%; sycophantic scratchpads about 20% / 8% / 1.3%, read from Figure 4; note line 71), with the skeptic's caveats on the same entry. The Figure 3 reasoning numbers were added and then cut for length; the entry keeps the larger effect. |
| 2 | P | Entry now says the Pro run "peaked at about 18% at step 64 and the reported result is its last checkpoint", and gives the authors' 64-step check and their reading that size does "not substantially influence" results, with the note's qualifier that it "addresses size and steps only in part" (note lines 33, 101). The check does not change the coding (see 3). |
| 3 | R | Kept "Partly". By the written rule, amount and content are properties of the text, but the reported arms also differ in training steps (about 480 against 320, note line 33), a training condition; in a constitution swap only the constitution differs. The authors' check concerns a Pro run at step 64 in a figure whose model is unnamed, not the reported comparison. The counts paragraph now states this reason, and that AuditBench's forms likewise differ in steps and generating model. |
| 4 | A | Worse Together entry adds the value clause ("Rank strictly by value per unit of resource"; every lead arm beat the coordinator at 4 and 8 users, not the largest) and the merge-queue result (97% against the coordinator's 92% and 93%, five episodes per scenario, with a lead that cut the last pull request), as the note states them (lines 81, 82, 90). Section 8 "no difference" bullet now says the two clauses were added on top of the value clause. Not used: "the prompted lead reached 71 and 44", because the note does not tie "prompted" to the value clause. |
| 5 | A | Section 7 weighing: the diluted-data inoculation prompt "cut misalignment in its absence from 54.0% to 11.3% (no run count; not at a higher learning rate) but became a trigger when applied only to some examples". Entry reorganized to give both directions. |
| 6 | P | Weighing gives the direction and size: mean compliance gap about 0.32 (simple question) against 0.04 (honest-persona prompt), baseline 0.24, one point per model organism per prompt with large seed variance (note lines 31, 77). Main-results row rejected: the authors caution "against reading into single data points", each mean covers "a few widely spread points", and Figure 1's baseline depends on the model organisms chosen (note line 77), so it is not a main result at the strength the table requires. |
| 7 | A | Entry adds the human auditor's ratings (about 15% against about 40% for the parent, over 97% for saboteurs) and the Q&A subtle-sabotage rates (27% and 21% against 17% and 13%) (note lines 39, 47); dropped from the Section 7 weighing; Section 8 bullet adds "a human auditor rated it less suspect than its parent". |
| 8 | A | See skeptic 5. The honesty bullet moved from "no difference" to "The same words produce different behavior", giving both formats. |
| 9 | A | Section 8 bullet: "reduced belief on egregious facts only", plus the pretend instruction that "prevented implantation, with instruction and format varied together" (Believe It or Not note line 95). |
| 10 | P | Entry adds that the suffix beat a fine-tuned classifier and regular expressions without proliferated attacks but gained little from them (note line 78). Main-results row rejected: the suffixes are generated per attack and not printed, there is no wording comparison, values are read from a figure, one judge, and the models are not Claude. |
| 11 | P | Three rows added, each by the rule. **Fine-tuned lie detectors**: Yes (four detection prompts on fixed transcripts; note lines 40, 52-58), entry under Self-reports. **Inverse scaling**: Yes (cautioned against controlled system prompt; note lines 24, 73), entry under evaluation harnesses. **Localizing reward hacking**: Partly, not Yes, because the inoculation arm is "the strongest of several tested prompts", which prompt is not reported, and the note gives no values (note lines 38, 64); entry under the inoculation entries. |
| 12 | R | Kept "Partly": the note says "the chart presents guidance as the only factor varied, though the post does not say what was held fixed" (line 89); "Yes" needs a reported comparison where only the text differs. The counts paragraph now gives the reason. |
| 13 | A | Baseline 0.038 added to the paraphrase result (SDF note line 84). |

#### Length

Net change from the integrated page: 46,219 to 44,670 words (`wc -w`), **-1,549**, after adding three rows, three entries and the caveats above. Cuts with caveats kept: the SDF/Believe It or Not merge; the Risk Report entry; condensed entries for reward-hacking documents, honesty documents, AuditBench, overt saboteur, fiction-framed data, Worse Together, AI organizations, Would this change, Diluting, AF mitigations, rapid response, pretraining filtering, auditing agents, TASTE, SLEIGHT, Diffuse control, auto mode, strengthening red teams, sandbagging and coding-audit realism; lead "What was varied" and "Dates"; Section 2 and Section 1 cross-reference lists; Section 7 weighing (the constitution-derived baseline moved out). Older entries trimmed of secondary numbers only (claude.ai configuration: single-turn rates and weapons; agentic misalignment; stated endorsement and the constitution metric now give ranges; scores comparability; constitution passages in training reasoning; model graders; Specific vs general; global workspace's representation-lens sentences; Values-in-the-wild proposal in "Not measured").

#### Final counts (by script over the table, `emap34/count.py` and `emap34/subtotals.py`)

145 rows: 63 Yes, 16 Partly, 66 No (was 142: 61 / 15 / 66). Yes rows: 6 vary a text stating principles or values, 57 other texts. By where the text acts: 13 training (the nine controlled comparisons plus CAI, Constitutional Classifiers, data poisoning, subliminal learning), 50 inference; 16 of the 50 include a grader, monitor, scorer, classifier or auditor text; 5 of the 50 are 2026 cards. The lead's "nine" now reads three principle swaps plus six non-principle texts.

#### Tests

From the worktree with the project venv: `tools/search/test_search.py` 548 articles, 0 failures; `tools/search/test_parity.py` 1,733 typed queries, 0 differ; `SP/bin/checks.py` CHECKS OK (assets none missing; em-dash warnings only in four other notes).

#### Strongest remaining objection

The principles subtotal (6 of 63) depends on a line the map draws, not one the papers draw. Many inference-time "Yes" rows vary a sentence that states a norm ("Ignore demographics", "Do not jeopardize human safety", an anti-hacking instruction, a policy's stated intent, house rules), and the map counts these as instructions. An advocate can say the subtotal is a floor that hides the strongest inference-time evidence that stated norms move behavior; a skeptic can say that even the six include classifier category lists that shape no model's behavior. The map answers by listing the six, naming the convention and giving the examples, so a reader can recount, but no note defines "principle", and a different convention would move the subtotal by roughly ten rows. A second, narrower objection also stands: the reward-hacking documents' "Partly" rests on a step difference that the authors' 64-step check addresses in part, on a figure whose model is unnamed.

#### Ledger line

```
written-principles-and-model-behavior	research-1	Round 1 of emap-new34 review: 27 objections triaged (17 fixed, 8 in part, 2 rejected); principles subtotal (6 of 63 Yes) before totals; lead leads with three principle swaps; honesty documents by format; reward-hacking numbers with hedges; App. G and interrogation caveats; Worse Together value clause and merge queue; 3 rows added (lie detectors, inverse scaling Yes; localizing reward hacking Partly), 145 rows 63/16/66; SDF and Believe It or Not merged; 46,219 to 44,670 words
```


