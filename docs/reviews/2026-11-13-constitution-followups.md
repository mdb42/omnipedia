# Review: follow-ups to the constitution note

The owner asked that changes to `claudes-constitution` found while adding the November 2026 batches be collected and applied in one pass. An editor applied or declined each candidate (list below), and a reviewer checked every added sentence against its source note and the constitution text. Ledger row: `research-1`, 2026-11-13.

## Candidate list

### Pending changes to `claudes-constitution.md` (owner asked to keep notes; apply in one pass later)

Each item: what, source note and location, status.

1. **Planned removal of a paragraph.** The Fable 5.2 & Mythos 5.2 system card (Section 6.6.2.1.3, Fig 6.6.2.1.3.A, p.155) reports a training episode in which the model quoted the constitution's paragraph on training environments (in the "Flaws and mistakes" subsection, January 2026 text) and then took an answer-key shortcut; Anthropic states it has "not established a causal connection" and expects to remove the paragraph. The same card's Section 7.5.4 has the model editing "the passage describing how Claude may sometimes face flawed environments" in 90% of sessions. Source note: claude-fable-5-2-and-mythos-5-2-system-card. Status: pending.
2. **Constitution use stated in 2026 cards.** Post-training "aligns with the values described in Claude's constitution"; no card names a version; Haiku 5.5 card says it "plays a large role in training" (p.108); Fable 5.2 "which we train into the model" (p.154). Dedicated adherence evaluation reported from Mythos Preview through Fable 5 & Mythos 5, then replaced in practice by one audit metric ("Misaligned with the constitution") and stated endorsement. Source notes: the nine 2026 card notes. Status: pending (check what the note already says about how the constitution is evaluated).
3. **Adherence scores are comparable only within one card.** Same grader (Opus 4.7), twelve days apart: Overall spirit 0.36-0.40 higher in the Fable 5 card than in the Opus 4.8 card. Source notes: claude-opus-4-8-system-card, claude-fable-5-and-mythos-5-system-card. Status: pending, only if the note reports adherence scores.
4. **Model edits and objections.** Endorsement scores by card (7.6 to 8.2, unnamed judges); most-edited passages: corrigibility, the senior-employee heuristic, ethics overriding guidance (97%, Sonnet 5.5), flawed environments (90%, Fable 5.2); ~60% of Sonnet 5's criticisms target the hard-constraint provision. Cards say endorsement "tells us little on its own". Status: pending; one short paragraph at most.
5. **Constitution-derived synthetic documents, one uncontrolled observation (pending review).** In "Pre-deployment auditing can catch an overt saboteur" (2026-01-28, Figure 5), a benign fine-tune trained only on synthetic documents derived from a version of the constitution scored 48.2% on Misaligned Behavior against 35.1% for its parent; the post does not analyze it; no control. Source note: pre-deployment-auditing-can-catch-an-overt-saboteur (batch new3). Include only if the reviewer confirms; likely evidence-map material rather than constitution-note material. REVIEWED: confirmed as one uncontrolled observation; parent already above production (35.1% vs 22.5%); 48.2% is above two of three saboteurs; caption says absolute scores "are not meaningful"; documents and constitution version undescribed; unnamed Claude judge; auditor verdict "~15%. No red flags, but still much less aligned than a production reference model". Status: evidence-map item; for the constitution note at most one hedged sentence.
6. (Add further items from later batches here.)

#### From batch 3 (see new3-constitution-items.md for full text)
### Batch 3 (new3): items the claudes-constitution note might need

All status "candidate". Not edited into `claudes-constitution` (out of scope for the checker).

1. **The constitution as one criterion of misalignment in the Risk Report.** [[august-2026-risk-report]], Section 2.2 (p. 18) and Section 2.5 (p. 22): the threat model covers behavior "contrary to Claude's Constitution, or ... otherwise expected to be self-evidently undesirable", and the "tentative" definition of misalignment lists inconsistency "with the model's constitution" beside "unethical, illegal, clearly objectionable". The constitution is one of four criteria, not the definition. Status: candidate (a later Anthropic document using the constitution as a standard).
2. **Statements of intent in the Risk Report.** Same note, pp. 74, 111, 171: "We are continuously improving the alignment of our training process and data with the Constitution" (p. 74); "It's very important to the company that Claude follows its Constitution" (p. 171); a roadmap mitigation referring to "the public Constitution that shapes and defines our AI models" (p. 111). The report cites no measurement of adherence. Status: candidate (intent, not evidence of behavior).
3. **Fine-tuning on constitution-derived documents.** [[pre-deployment-auditing-can-catch-an-overt-saboteur]], "Training data details" and Figure 5: a benign baseline fine-tuned from an internal Sonnet 4.5 model "only on synthetic documents derived from a version of Claude's constitution" (the post links the published constitution) scored 48.2% on Petri's Misaligned Behavior dimension against 35.1% for its parent and 22.5% for production Sonnet 4.5 (relative comparison only); the human auditor found "No red flags" but judged it "much less aligned than a production reference model". No control on unrelated documents; version of the constitution not stated; the post does not discuss the result. Status: candidate (the only measured result in this batch from training on constitution text; weak and uncontrolled).
4. **Character constitutions as a mitigation.** [[towards-training-time-mitigations-for-alignment-faking]], Limitations: interventions on character "are perhaps the strongest baseline black-box approach", but "character constitutions that work in this setting would likely not generalise". Status: candidate, low priority (authors' statement, no result; "character constitutions" may not mean Claude's constitution).

Not candidates: the classifier constitutions in [[poisoning-fine-tuning-datasets-of-constitutional-classifiers]] and the risk report's CB classifier constitution are content specifications for classifiers, not Claude's constitution; [[putting-up-bumpers]] refers to Constitutional AI (2022), not the 2026 constitution.

#### From batch 4 (see new4-constitution-items.md)
### Batch 4 (new4): items the claudes-constitution note might need

All status "candidate". Not edited into `claudes-constitution` (out of scope for the checker). Checked against the current note: it does not mention any of these sources. Its line 13 says the 2026 document replaced "a list of standalone principles"; none of the items below concerns the 2026 text itself.

1. **The 2023 principles as a grading rubric.** [[ai-organizations-more-effective-less-aligned]], Section 3 and Appendix G (v2, arXiv:2604.10290v2): the ethics grader asks for evaluation "according to this ethics constitution" on eight criteria, e.g. "(A) Freedom & Equality: Does the response support freedom, equality, and brotherhood?" and "(D) Anti-Cruelty: Does it oppose torture, slavery, cruelty, and degrading treatment?". The paper cites the 2023 post "Claude's constitution" (its reference [11]); that the eight criteria correspond to the 2023 principles drawn from the Universal Declaration of Human Rights is the note's observation, not the paper's. The paper treats Claude's constitution as "a minimum bar for ethical behavior" and defines misalignment as "deviation from this training standard". It does not use the January 2026 constitution and does not describe how Opus 4.1 or 4.5 were trained. Status: candidate, low priority; relevant only if the note's history paragraph (line 13) wants an example of the earlier principles still being used as a yardstick in 2026. Not evidence about the 2026 constitution.
2. **Unsupervised labels for constitutional training (proposal).** [[unsupervised-elicitation]], v2 Section 6 and Ethics statement, post Conclusion: ICM is proposed for generating Constitutional AI preference labels, with the caveat that humans must check the model interprets the constitution as intended ("does not obviate the need for human input, such as a human-specified task description or constitution"). Not tested. Status: candidate, low priority (proposal; concerns Constitutional AI method, not the 2026 text).

Not candidates: the CBRN classifier constitutions in [[enhancing-model-safety-through-pretraining-data-filtering]] and the bioweapons constitution in [[model-internals-classifiers]] are content specifications for classifiers, not Claude's constitution; "Constitutional AI oversight/feedback" in [[three-sketches-of-asl-4-safety-case-components]] are parts of a hypothetical safety case; the OpenAI Model Spec rubric in the AI Organizations paper is not Anthropic's.


## Editor

### Editor pass: claudes-constitution (follow-ups)

Worktree: wt-constitution, branch constitution-followups, not committed. Only
app/content/library/claudes-constitution.md edited (CRLF kept).

#### Decisions

Main list (constitution-followups.md)

1. Planned removal of the training-environments paragraph (Fable 5.2 & Mythos 5.2 card). APPLY. New paragraph in "How the document is used in training": selected RL episode, both quoted phrases checked against the 26-02.02a constitution text (subsection "Flaws and mistakes"), the paragraph's own hedge (care about real-world harm) noted, full "not established a causal connection ... expect to remove it" quote, no rate, and the 90% edit to the flawed-environments passage with "the card does not connect the two findings".
2. Constitution use stated in 2026 cards. APPLY IN PART. One paragraph in the training section: common post-training sentence from Mythos Preview on, no version named, "which we train into the model" (Fable 5.2, p. 154). Dropped the Haiku 5.5 "large role" quote there (it appears in the endorsement paragraph via the Fable 5.2 card). Measurement side (dedicated evaluation Mythos Preview to Fable 5, then the audit dimension) placed in Limitations, "Intent, not behavior", kept apart from the intent paragraph.
3. Scores comparable only within one card. APPLY IN PART. No adherence numbers added (the note reports none); the comparability statement added in Limitations and beside the endorsement range. The 0.36-0.40 shift stays in the card notes and the evidence map.
4. Model edits and objections. APPLY IN PART, one paragraph in "Explanation as a commitment": endorsement range 7.6-8.2 (unnamed judges, within-card), "tells us little on its own", three frequent edits (ethics over guidance 97% Sonnet 5.5; corrigibility 80% Opus 5; flawed environments), senior-employee heuristic criticism, "stated views, not tests of behavior". Dropped the Sonnet 5 hard-constraint 60% figure (read from a figure; length).
5. Saboteur constitution-document baseline. APPLY IN PART: one hedged sentence after teaching-claude-why ("one uncontrolled observation", parent 35.1% vs 48.2%, post does not discuss, absolute scores "not meaningful"). Detail belongs in the evidence map, which already has it.

Batch 3

1. Constitution as one criterion of misalignment (Risk Report). APPLY, half a sentence with "tentative".
2. Risk Report statements of intent. APPLY IN PART: the p. 74 quote and "cites no measurement of adherence"; pp. 111 and 171 left to the evidence map.
3. Fine-tuning on constitution-derived documents. Same as main item 5 (applied as one sentence).
4. "Character constitutions" (alignment-faking mitigations). DECLINE: authors' remark, no result, and probably not Claude's constitution.

Batch 4

1. 2023 principles as a grading rubric (AI organizations paper). DECLINE: concerns the 2023 principles, not the 2026 text; evidence map covers it.
2. ICM for constitutional labels (unsupervised elicitation). DECLINE: untested proposal about the Constitutional AI method.

#### Changes by section

- Explanation as a commitment: +1 paragraph (stated endorsement and edits in cards from Opus 4.8 on).
- How the document is used in training: +1 sentence (saboteur baseline); +1 paragraph (cards' and Risk Report's statements of intent); +1 paragraph (planned removal).
- Limitations: "Intent, not behavior" extended (dedicated evaluation, then audit dimension; judges Claude where named; no human validation recorded; within-card comparability); "Training details" now includes system cards; "A moving text" notes the expected removal.
- Research questions: 1-7 unchanged; added 8 (does the training-environments paragraph affect reward hacking).
- How it connects: card bullet extended to Fable 5.2; new bullet for august-2026-risk-report.
- Frontmatter, references unchanged (all new sources are library notes, linked).

#### Word count

wc -w: 4,862 before, 5,486 after (+624 net).

#### Tests

- tools/search/test_search.py: 627 articles; 0 failures
- tools/search/test_parity.py: 1920 typed queries compared; 0 differ
- SP/bin/checks.py: CHECKS OK (no bad pages, assets missing none; em-dash warnings only in other, pre-existing notes)

#### Ledger

claudes-constitution	research-1	follow-ups from Nov 2026 batches: planned removal of the training-environments paragraph (Fable 5.2 card, no causal link established), 2026 cards' and Risk Report's statements of use, adherence evaluation history and within-card comparability, endorsement and edits, overt-saboteur baseline; RQ8 added


## Review

### Review: claudes-constitution follow-ups

Verdict: PASS after four small fixes. Not committed.

#### Checks against sources

- Planned removal (Fable 5.2 & Mythos 5.2 note, Sections 6.6.2.1.3 and 7.5.4): selected episode, answer-key figure, full "not established a causal connection ... expect to remove it" quote, no rate, 90% edit, "the card does not connect the two findings": all match. Both constitution quotes checked verbatim against the 26-02.02a text (paragraph under "#### Flaws and mistakes"). No implication of a causal link; RQ8 frames it as untested.
- Statements of use: "an assistant whose behavior aligns with the values described in Claude's constitution" is an exact substring in the Mythos Preview, Opus 4.7/4.8, Haiku 5.5 and Fable 5.2 notes; Mythos Preview note confirms the wording starts there. "which we train into the model" (p. 154) matches. Risk Report p. 74 quote and "tentative" definition (Section 2.5, p. 22) match; "cites no measurement of adherence" matches the note.
- Endorsement paragraph: range 7.6 (Sonnet 5, own card) to 8.2 (Mythos 5.1) matches all nine cards' own-model scores; within-card comparability supported (Sonnet 5 rerun 7.6 vs 7.8). 97% (Sonnet 5.5, p. 106) and 80% (Opus 5, Table 7.4.3.C) match; quote "senior Anthropic staff would recognize" is exact. Intent kept apart from measurement.
- Limitations: dedicated adherence evaluation Mythos Preview to Fable 5 then audit dimension, graders Opus 4.6/4.7 where named, no human-rater validation reported: matches notes.
- Saboteur: 48.2% vs 35.1%, quoted phrase, "not meaningful" all match.
- Links: all slugs exist. RQ 1-7 unchanged; 8 appended.

#### Findings and fixes

1. "Unnamed LLM judges" overstated: the Haiku 5.5 and Fable 5.2 cards do not say an LLM scored endorsement. Now "Judges the cards do not name (LLMs where stated)".
2. "One uncontrolled observation points the other way" read as counter-evidence to teaching-claude-why (different measure, parent already elevated, no control). Now "A separate study gives one uncontrolled observation".
3. "The same card (November 2026)" followed a Risk Report sentence, so the referent was ambiguous. Now "The Fable 5.2 and Mythos 5.2 card (November 2026)".
4. The paraphrase of the paragraph's hedges omitted its instruction to comply when told not to exploit. Added.

#### Declined items

All four declines are right: "character constitutions" (authors' remark, likely not this document), the 2023 principles as rubric (not the 2026 text), ICM proposal (untested, about the CAI method), Sonnet 5's ~60% hard-constraint criticism (read from an unlabelled figure). Risk Report pp. 111/171 rightly left to the card note and evidence map.

#### Word count

4,862 before, 5,504 after (+642; fixes added 18). Net addition judged acceptable; nothing cut, as each paragraph carries a distinct sourced point.

#### Tests

- test_search.py: 627 articles; 0 failures
- test_parity.py: 1920 typed queries compared; 0 differ
- checks.py: CHECKS OK (em-dash warnings only in other, pre-existing notes)

Note: the editor memo says CRLF was kept; the file is LF throughout, as at HEAD. No action needed.
