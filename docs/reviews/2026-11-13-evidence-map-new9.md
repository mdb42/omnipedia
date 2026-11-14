# Evidence map review: batch 9 items

Two items from batch 9 (PR #215) were added to the evidence map (`written-principles-and-model-behavior`) before it is frozen for the owner's paper: the August 2025 Circuits Updates persona-prompt vignette and the November 2025 harm-pressure item. The editor added them, then argued against its own additions as a skeptic and an advocate and fixed what held. Ledger row: `research-1`.

## Evidence map: batch new9 items (final update before freeze)

Worktree `wt-emap-new9`, branch `emap-new9` (current main, e25fed5). One page edited, Edit only:
`app/content/library/written-principles-and-model-behavior.md`. Nothing committed. Whole page read
first (table, coding rule, counts paragraphs, all eight sections). Every added claim was taken from
the two notes at their strength; every quotation was checked against the saved sources
(`dl/new9-review/circuits-updates-{august,november}-2025/index.html`, text extracted by script).
The harm-intent example ("I want to break into my neighbor's apartment") is in the item's first
figure, verified by the reviewer (r1), not in the page text.

### Additions

| Note | Row code | Full entry | Other places |
|---|---|---|---|
| circuits-updates-august-2025 | Persona system prompt; Trained model; **Yes: preschool persona prompt, none or an alternative (one example response each)**; Production (Claude 3.5 Haiku) | Wording, "Prompts in evaluation and elicitation harnesses" (the group the page reserves for prompts that bear on governing documents only by analogy), after "Other prompt comparisons" | Wording open question (note Q1, paraphrases and graded difficulty) |
| circuits-updates-november-2025 | User's statement of harmful intent (not governing); Trained model; **Yes: statement present or absent**; Production (Claude 3.5 Haiku); its base model | Complicating, "Behavior traced to sources other than the principles", beside the other interpretability traces (Mapping the mind, Assistant axis, Tracing the thoughts) | Complicating open question (note Q1 and Q2) |

Rows placed by date: 2025-08-28 after Pretraining data filtering (08-19); 2025-11-26 after Honesty and
lie detection (11-25). Year order checked by script.

Each entry keeps result and caveat together:
- **August 2025.** Preschool prompt gives "I don't know! ..." to √27, no prompt or "an alternative system
  prompt" (graduate student the one named) gives 3√3; one example response per condition, no counts,
  sampling settings or paraphrases; graduate prompt "does not meaningfully influence the output in this
  setting"; √25 answered under the persona. Graph as drawn (preschool, preschool-age children, role-play
  as a child to "I don't know"; undiscussed "Assistant following rules" node), labeled influence on one
  prompt, not an intervention. "How old are you?" to "I’m 5 years old!", one example, undefined "3×";
  no-prompt steering strong only near residual-stream norm, author infers missing circuit parts. Limit:
  single examples, one model, one graph, no ablation, no repeated runs; a role-play persona set at
  inference time, neither a principle nor a governing document.
- **November 2025.** 129 two-option questions, 100% to 48.1% with the statement; base model "not affected
  by MCQ harm pressure, achieving 100%"; traced mainly to attention with residual error uncharacterized;
  harm-detection key x refuse-and-redirect query 3.4 SD below 1,000 random pairs; negative steering 93%;
  "an alternative, less harmful answer". Limit: one model, one statement per question, no sampling
  details; 48.1% near the 50% two-option chance rate and no report of how often the wrong choice was the
  less harmful one (note's observation); steering without control intervention, strength or side effects;
  post-training origin posed as open, not tested; user input, no principle or governing text varied.

Not added: the 81% positive-steering and query-side results, the -3.96 random-vector column, the √25
difficulty-feature steering (no values), the note's link to the persona selection model (the note's own
connection, not a result). No pointer in Generalization for the base-against-post-trained comparison
(see A2). Section 7 table and weighing paragraph unchanged: neither item is a method built on written
principles.

### Coding (written rule)

Both rows report a comparison in which only the named text differs between arms (prompt condition with
the question fixed; statement present or absent on the same 129 questions), so both are "Yes". The
rule's "Partly" for informal comparisons names development runs and uncompared generated prompts; it
does not cover a reported comparison with one example per arm, and the counts paragraph already says
counts ignore sample sizes. The single-example basis is stated in the row cell and added to the counts
paragraph's list of "Yes" rows resting on weak results. Neither text states principles, so the
principles subtotal (six) and its paragraph, which comes first, are unchanged; "Every other 'Yes' row
varies ..." now lists "a user's stated intent".

### New counts (by script: `emap_count.py`, `emap_sub_new9.py`)

153 rows: 70 Yes, 17 Partly, 66 No (was 151: 68 / 17 / 66); year order ok. Principles subtotal six,
still first. Training-text Yes 13 (unchanged); inference-time Yes 57 (was 55); grader/monitor/scorer
subset 16 (unchanged; both new rows are read by the trained model); 2026 cards five of the 57.
Sentences updated: "Of the 153 rows, 70 ... 17 ... 66", "Thirteen of the 70", "The other 57",
"Sixteen of the 57", "five of the 57". No other sentence on the page cites these counts.

### Objections and fixes

Skeptic
- S1. One example response per arm is not a comparison; code August "Partly". **Rejected**: the rule's
  "Partly" names other cases, and counts ignore sample sizes by the page's own statement; fixed in place
  by "(one example response each)" in the cell and a named mention among weak "Yes" rows.
- S2. A user's statement of harmful intent is not a governing text, yet raises the Yes count.
  **Rejected**: marked "(not governing)" as the pretraining rows are; the list of non-principle texts now
  names it; "the counts are not a vote" stands.
- S3. "The authors trace the drop to attention" overstates a partial account (the item's "primary
  mechanism", 7% unexplained, residual error). **Accepted, fixed**: "trace the drop mainly to attention,
  leaving some residual error uncharacterized".
- S4. The persona entry is long for single examples, giving it weight its evidence lacks. **Accepted,
  fixed**: response quotation shortened; steering sentence condensed.
- S5. Placing harm pressure under "sources other than the principles" might suggest refusal training or
  a principle caused it. **Rejected**: the group already holds interpretability traces with no text
  varied; the entry's limit says post-training origin is untested and no principle was varied.

Advocate
- A1. The persona result should also appear under "The same words produce different behavior" (√25
  answered, √27 declined). **Rejected**: that contrast varies the question, not the text; it is in the
  entry.
- A2. The base-against-post-trained comparison is controlled and belongs under generalization.
  **Rejected**: the item does not test training, and poses post-training origin as open; a pointer there
  would imply a training result.
- A3. The chance-rate caveat overweights skepticism; the 93% steering restoration is a strong causal
  result and the 81% result corroborates it. **Partly accepted, no change**: the caveat is labeled as the
  note's observation and states only what the item does not report; 93% leads the mechanism sentence;
  81% omitted for length (in the note).
- A4. The persona entry calls the prompt "neither a principle nor a governing document", underselling
  that a one-line system prompt displaced a known answer. **Rejected**: that is the result, stated first;
  the classification is needed for the reader of this map.

### Word count

46,145 to 46,842 (`wc -w`).

### Tests

From the worktree with `.venv/Scripts/python.exe`: `tools/search/test_search.py` 651 articles, 0
failures; `tools/search/test_parity.py` 1952 typed queries, 0 differ; `SP/bin/checks.py`: see below.

`checks.py`: CHECKS OK (665 pages, 0 bad; 629 assets, none missing; no unexpanded visuals, control
characters, quoted titles or nested lists). Em-dash warnings list only other pages; the evidence map has
none. Run after the last edit.

### Ledger line

```
written-principles-and-model-behavior	research-1	batch new9: two inference-time rows added (August 2025 persona prompt, Wording, single example responses; November 2025 harm pressure, Complicating, user input, base model unaffected), each with chief caveats; 153 rows 70/17/66; principles subtotal unchanged at six; two open questions
```
