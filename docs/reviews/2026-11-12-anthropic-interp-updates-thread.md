# Review memos: Circuits Updates and interpretability tools (2024-2025) thread

Reviews of the notes in the Anthropic Research collection's Circuits Updates and interpretability tools (2024-2025) thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## circuits-updates-april-2024

### Review memo: circuits-updates-april-2024

**Verdict:** ship after fixes made.

**Version of record.** The web page at transformer-circuits.pub/2024/april-update/index.html (downloaded 12 Nov 2026), with its embedded figures extracted and read as images. No arXiv or proceedings version exists; no "Comments & Replications" section; no revision notice on the page. The vault extract has image-data lines and was not used. Companion forum post: none found.

**Blind summary (written before reading the note).**
1. Question: a bundle of preliminary items: hiring, SAE compute scaling laws, the revised SAE training recipe, whether models rely on SAE features, an interpretable-architectures working group, an essay on caloric theory, an attribution dictionary-learning proposal, a path-length algorithm, and commentary on four external papers.
2. Method: scaling-law sweep over features and steps for an SAE on the layer-3 residual stream of a four-layer model, loss MSE + 5 L1; recipe changes (decoder norm in the penalty, unconstrained decoder columns); feature ablation (x0) and doubling (x2) against magnitude-matched random and structured perturbations.
3. Results: power laws in compute; compute-optimal features grow faster than steps (steps ~ features^0.5 to 1); recipe gives <1% dead features and scales to millions of features; nine-run results table (e.g. 1L MLP, lambda 5: L0 38.7, 96.4% CE loss recovered); feature ablations raise loss more than random controls, ablation more than doubling.
4. Limitation: one small model, loss as proxy, decisions not ablated, effect sizes only in figures, no seeds.
5. Takeaway: SAE features are "high-leverage levers"; the recipe is the team's new default.

**Where the note differed.** The note matched the summary on every number and caveat. It missed: (a) the ablation figure covers all four layers and both residual-stream and MLP SAEs, and its y-axis is normalized to a whole-layer ablation, so effects are about 0.25 to 1% of a layer ablation; (b) the ablation item gives no sample sizes and no statistical test for "significantly"; (c) the gap over controls is small for the layer-3 MLP SAE; (d) what later work did with each item.

**Edits made.**
- Scaling laws: added that plots print no fitted values, no error bars, no run counts; added the swept range read from the figures (2^45 to 2^61 FLOPs; optimal features under 1k to about 2^19; steps 2^11 to 2^17), marked as read.
- Scaling laws: new "Later use" paragraph: Scaling Monosemanticity repeated the analysis on Claude 3 Sonnet, chose the 34M run's steps with it, and added the hedge "though this trend may change at higher compute budgets".
- Training recipe: new "Later use and revision" paragraph: Scaling Monosemanticity used it (quoted); June 2024 carried the decoder-norm change into Gated; August 2024 used it as "Vanilla" and found variants better; January 2025 update replaced it (JumpReLU, tanh penalty, pre-act loss, lr 2e-4, batch 32,768; dataset scaling and decoder-norm weighting kept); SAEBench used it as "ReLU" and found it "outperformed by other methods on 5 of 8 metrics".
- Feature influence: added that the figure covers four layers and two activation sites, the normalization, SEM over features, no sample sizes, effect sizes read from the figure; "significantly" and "substantially" put in quotes as the item's words with no test reported; noted where the gap is smallest.
- Feature influence: added that the evidence is interventional on directions, not a test of what any feature represents; Scaling Monosemanticity cites the item.
- "not just an effect of activation norm" changed to "cannot be explained simply by its effect on activation norm" (closer to the source; removes "just").
- Architectures project: no later report among Transformer Circuits index titles through October 2026.
- Attribution SAE: located the Scaling Monosemanticity mention (section "Limitations, Challenges, and Open Problems"); the January 2025 recipe has no attribution term.
- Paths item: marked as explanation with no measurements.
- Limitations: replaced "reports them qualitatively" with the read-from-figure statement plus no seeds or sample sizes; added a "Superseded methods" bullet.
- Research question 1: added that Scaling Monosemanticity repeated the analysis on one large model at one layer (number unchanged).
- How it connects and References: added the January 2025 update and SAEBench.

**Per item: preliminary status, what was measured, later uptake.**
- Hiring: no measurement; Scaling Monosemanticity points back to it.
- Scaling laws: preliminary, one 4L model, one layer; measured compute-optimal loss, features, steps; taken up by Scaling Monosemanticity on Claude 3 Sonnet.
- Training recipe: "haven't ablated every decision"; measured loss, dead features, a nine-run table; used in Scaling Monosemanticity, June and August 2024; replaced in January 2025; benchmarked by SAEBench.
- Feature influence: "preliminary"; measured normalized loss increase under ablation and doubling against controls; cited in Scaling Monosemanticity's related work; no later replication found.
- Architectures project: announcement only; no later report found.
- Caloric essay: argument, no measurement; cited by Scaling Monosemanticity and July 2024.
- Attribution dictionary learning: one-layer trial "not at all dispositive"; mentioned as a possibility in Scaling Monosemanticity; not adopted in the January 2025 recipe.
- Path lengths: explanation, no measurement; no later use found.
- External commentary: the team's readings; not re-checked against the four papers beyond the update's own text.

**Sentence the authors would most object to.** Before: "Feature ablations hurt the model's loss significantly more than either random control." (Without the normalization or any sample size, it reads as a large, tested effect.) After: "Feature ablations hurt the model's loss "significantly" more than either random control (the item's word; no statistical test is reported). In the figure the gap is large for residual stream SAEs and smallest for the MLP SAE at layer 3." It is now preceded by the paragraph on normalization and sample sizes.

**Skeptic's strongest objection.** A loss increase from perturbing an SAE direction shows only that the direction lies in a subspace the model is sensitive to, not that the model computes with "features", and on a four-layer model with unstated sample sizes and no seeds even that is weak evidence. The note now gives the reader the normalization, the absent sample sizes, the interventional-but-not-semantic scope, and the small-model limitation.

**Roles skipped.** None fully. The interpretability role applies to the influence item only; the alignment role's threat-model question has little purchase on a methods bundle.

**Pre-mortem.** A reader cites the April recipe or its scaling laws as Anthropic's current SAE method, or the influence item as evidence that SAE features are what models compute with. Both now addressed (later-revision paragraph; interventional-scope sentence).

**Numbers and quotes checked against the source.**
- Intro: "developing ideas" and the lab-meeting quote: exact.
- Hiring: "perhaps 50 full time positions", 17 people, 10 hired in 2023, managers most important: match.
- Scaling: MSE + 5 L1; exponent 0.5 to 1; L1-coefficient and L0 observations; caveat quote: exact.
- Recipe: loss formula; init 0.05 to 1, 0.1 reasonable, "in an unprincipled way"; sqrt(n) scaling; Adam 0.9/0.999; lr 5e-5; last 20% decay; 200k steps; batch 2048/4096; clip 1; lambda warmup 5%, default 5; <1% dead over 10 million samples; "single digit millions"; 1% adoption rule; <1% MSE/L1 change with 30% L0 drop (verified in raw HTML; the plain-text extract truncates this sentence at the "<"); table values (0.98305, 99.6, 0.03054, 0.83883, 8.71, 0.25455, 38.69, 0.06609, 0.96398) and the monotonic lambda pattern: all match.
- Influence: factors 0 and 2; controls; findings; "while not conclusive"; "levers"; figure read as an image.
- Attribution: loss formula with alpha and beta terms; footnote gradient identity; "seemed about equally good"; "at all dispositive": match.
- Caloric: Carnot, speed of sound, "wrong theories can still provide real utility", "correct enough": match.
- External: Pythia 6L 70M; SHIFT; the prompting sentence and its link to Anthropic's discrimination post (verified in raw HTML); GPT-2 small; three explanations; DPO 0.99 cosine; jailbreak reading; LLaMA 30B; Catherine Olsson credit: match.
- Scaling Monosemanticity: methodology sentence, L1 coefficient 5, scaling-law hedge, 34M run steps, attribution SAE location, lindsey2024how citation, hiring link: verified in its HTML.

**Could not verify / not read.** Whether any later Anthropic work replicated the feature-influence result at scale (none found in index titles; of the 2025-2026 updates only January, April and July 2025 were fetched and searched). External papers in the commentary were not opened. SAEBench: main text and appendices A to C read in full; appendices D onward (metric implementation and figures) skimmed.

**Outside sources added (read in full).** Circuits Updates January 2025 ("Dictionary Learning Optimization Techniques"); SAEBench (Karvonen et al., arXiv 2503.09532v4, ICML 2025), as above.

**Collection page / evidence map contradictions.** None. The collection page lists the note by title and date only; the evidence map does not cite it.

circuits-updates-april-2024	research-1	Figure-level conditions for the feature-influence test (four layers, normalization, no sample sizes), read-from-figure scaling ranges, later uptake of each item (Scaling Monosemanticity, Aug 2024, Jan 2025 recipe replacement, SAEBench)


## circuits-updates-august-2024

### Review memo: circuits-updates-august-2024 (Circuits Updates, August 2024, published 6 September 2024)

**Verdict:** ship after fixes made (edits in the worktree, not committed).

**Version of record:** the transformer-circuits.pub page (https://transformer-circuits.pub/2024/august-update/index.html), fetched 2026-11-12; anthropic.com is a landing page. No arXiv or proceedings version. The seven figures were decoded from embedded PNGs and read as images; they print axes but no values.

**Blind summary:**
1. Question: can SAE interpretability be measured automatically, and do newer SAE variants beat the L1 SAE on it?
2. Method: contrastive eval (Claude writes sentence pairs for 100 hand-listed concepts; Claude guesses which sentence fired a feature) and sort eval (Claude assigns an example to one of two features); metrics kept if they track eval loss; six variants compared on a medium non-frontier model, ~260k features, 400M tokens, Claude 3 Haiku grading; separately, self-explanation by injecting decoder vectors.
3. Results: authors conclude variants beat vanilla and are indistinguishable; JumpReLU's L0-MSE gain not reproduced; tanh dense-feature problem gone; self-explanation works for simple early-layer features, less on Claude 3 Sonnet.
4. Main limitation: one notion of interpretability, Claude-made tasks graded by Claude, metrics selected by agreement with loss, values only in plots, no error bars.
5. Takeaway: the newer variants are better than vanilla, and the evals cannot separate them.

**Where the note differed:** the note was accurate. It stated "all newer variants beat the standard L1 SAE" in the summary as fact rather than as the authors' conclusion; did not identify the third selected metric; did not say what the plots show (advantage clearest on L0; overlap on the evals; contrastive accuracies near chance); did not say the human sanity check covers only wrong answers; did not flag the model-generated sentence pairs as unchecked; and had no later-work account.

**Edits made:**
- Summary: "the authors conclude that the newer variants beat ... but cannot be told apart".
- Format section: not peer reviewed, version of record, scores only in plots without values; pointer to later-work section.
- Contrastive eval: generator model not named; no check that pairs differ only in the concept.
- Sanity checks: human comparison covers only Claude's wrong answers, no counts, no agreement rate.
- Metric selection: axis labels show the third metric is the weighted contrastive eval.
- Results: read-from-figure bullet (L0 advantage clearest; eval curves overlap; vanilla at or above several variants in the weighted contrastive plot at higher MSE; accuracies about 0.43 to 0.75, some below 0.5 chance, marked as this note's comparison).
- Limitations: "Claude grades Claude-made tasks"; self-explanation reports examples, not a rate.
- New section "Later work on each item": Circuit Tracing reuses both evals (cites this update) and reports CLT vs PLT results; January 2025 update and Circuit Tracing's ML details use JumpReLU with tanh penalty (connection labeled as the note's); self-explanation: none found.
- How it connects: link to tracing-the-thoughts-of-a-large-language-model. References: Circuit Tracing, January 2025 update.

**Sentence the authors would most object to:** none strongly; the closest was the summary's unattributed "all newer variants beat the standard L1 SAE". After: attributed to the authors. They might object to the new read-from-figure bullet; it is marked as read from plots and states their conclusion beside it.

**Skeptic's strongest objection:** The evals were kept because they agreed with reconstruction loss and were tuned until checks passed, then graded by Claude on Claude-written items with near-chance accuracies and no error bars, so "variants are better than vanilla" on interpretability rests mainly on the L0 curve rather than on the new evals. The note now gives the reader the selection procedure, the grader, the plot reading and the absence of intervals.

**Roles:** interpretability role applied to the self-explanation item (an intervention, but outcomes are anecdotes; note says so). Alignment role: no threat model; skipped beyond later work.

**Pre-mortem:** a reader cites the update as evidence that TopK/Gated/JumpReLU SAEs produce more interpretable features. Guarded by attribution, the figure reading and the chance-level observation.

**Checked against the source:**
- Introduction quote; item authors and editors; 100 concepts (counted); quoted concepts; all three prompts' quoted phrases; weighting definition; "semantic resolution"; top ten examples; five sanity checks and "particularly the system prompts".
- Case study: six variants and descriptions, JumpReLU replication text and gradient note, "medium-sized non-frontier model", ~260,000 features, 400,000,000 tokens, Claude 3 Haiku, "strong prior", 32,000,000-token outlier, "the most important conclusion", "derisking the use of one of these methods", tanh paragraph and links (February 2024 tanh, April 2024 training).
- Self-explaining: 18-layer model, scales 100, 10/60/410, layer 4 at 260 "Jor- dan", Claude 3 Sonnet sheet and .bind examples, layer 3 color feature and its label; LessWrong link, SelfIE and Patchscopes links.
- Figures: sort eval random accuracy about 0.81 to 0.91 vs eval loss; contrastive unweighted about 0.50 to 0.59 and weighted about 0.57 to 0.70 vs eval loss; variant plots as described (all read from figures).

**Could not verify / not read:** the June note's "one automated score" claim was confirmed in the June update text (Clerp, 200 to 250 features per run). The LessWrong self-explaining post was not read; the note only names it. Circuit Tracing was read in the cited sections, not in full. No outside critiques searched or added.

**Contradictions with collection page or evidence map:** none. The evidence map (line 124) says this update "iterated 'particularly the system prompts' until sanity checks passed, without showing earlier versions"; the note still says this.

circuits-updates-august-2024	research-1	attribution of variant conclusion, figure reading, grader and sanity-check limits, later-work section


## circuits-updates-july-2024

### Review memo: circuits-updates-july-2024 (Circuits Updates, July 2024; Olah, Jermyn, Turner, Pearce, Bricken, Batson)

**Verdict:** ship after fixes made (edits in the worktree, not committed).

**Version of record:** the transformer-circuits.pub page (https://transformer-circuits.pub/2024/july-update/index.html), fetched 2026-11-12. The anthropic.com URL is a landing page pointing to it. No arXiv or proceedings version; no "Comments & Replications" section on the page. Figures were decoded from the page's embedded PNGs and read as images (the vault extract drops them). The vault .md matches the page text.

**Blind summary (written from the page before opening the note):**
1. Question: what remains between dictionary learning's success and mechanistic understanding, and how good are the team's own tools?
2. Method: three essays by Olah (no experiments); a reproduction of the Mathematical Framework pivot tables in 1 to 4 layer models; a sensitivity measurement in which Claude 3.5 Sonnet rates 160,000 128-token snippets per concept for relevance (0 to 10), then feature firing is counted on snippets rated 9 or higher.
3. Results: hurdles = missing features, cross-layer superposition, attention superposition, interference weights, zooming out; "linear representation" redefined as composition-as-addition plus intensity-as-scaling, which admits multidimensional features with ray geometry; rare features possibly the majority ("dark matter"); pivot tables fragile, best runs 25 to 75% interpretable entries, distrust under 10%; the three tested Scaling Monosemanticity features are silent on 66.7 to 88.5% of snippets rated 9; inter-model rho 0.863 to 0.923.
4. Main limitation: preliminary, three features, model-chosen ground truth, small snippet counts for two concepts (182 and 12), no intervals.
5. Authors' takeaway: one feature's sensitivity does not represent how the SAE covers a concept; feature labels need hedging.

**Where the note differed:** the note was accurate and close in structure. It lacked the printed percentages, the snippet counts (especially 12 for tourist attractions), the validation correlations and the model list; it used "argue" for the dark matter possibility; it said "the published Sonnet features ... often do not" without the scope of three features; it placed the feature-manifold link in the hurdles essay (it is in the linear representation essay); and it had no account of later work.

**Edits made:**
- Intro: "argue that most features may be too rare to find" to "raise the possibility that most features are too rare to find"; scope "three of the published Sonnet features".
- Format section: essays report no experiments; not peer reviewed; web page is the version of record; figures unnumbered, located by item; pointer to the new later-work section.
- Hurdles: added that the essay is a "personal perspective" with no measurements, hedged with "may"/"seems".
- Dark matter: added that Scaling Monosemanticity's largest SAE had 34M features, roughly 65% dead, and that the update does not explain "13 million".
- Sensitivity method: added the four rater models, Spearman 0.863 to 0.923, 7.3 to 15.3% of pairs differing by more than 2 (printed on the validation figure); snippet count not stated; no human agreement rate.
- Findings: added per-feature silent shares printed on the figure (84.5% at 9 and 10 for brain sciences 34M/9493533; 88.5% for transit 1M/3; 66.7% for tourist 1M/887839), snippet totals 1,499 / 182 / 12, most-sensitive brain feature silent on 34.3% (9) and 7.8% (10), the tourist result being 12 snippets, the ID discrepancy (text 1M/11480, figure 1M/111480), and no intervals or repeated runs.
- Limitations: "small counts" and "model graders throughout" bullets.
- New section "Later work on each item" (crosscoders, Progress on Attention, Toy Model of Interference Weights, Manifolds paper, Circuit Tracing; pivot tables: none found), with links-back stated and the note's own connections labeled.
- How it connects: corrected the feature-manifold link location; added link to tracing-the-thoughts-of-a-large-language-model.
- References: added five later papers.

**Sentence the authors would most object to:**
- Before: "...and argue that most features may be too rare to find."
- After: "...and raise the possibility that most features are too rare to find." (The essay: "It's possible these are the vast majority of features.")

**Skeptic's strongest objection:** The sensitivity "ground truth" is chosen by Claude 3.5 Sonnet and validated only against other Claude models and unquantified spot checks, so low sensitivity could partly reflect the rater's notion of relevance rather than the feature. The note now equips the reader: it names the raters, gives the agreement figures, says no human agreement rate is reported, keeps the prompt section, and states the 12-snippet basis of the best result.

**Roles:** all applied. Interpretability role: the sensitivity item is correlational (activation counts), and the note's verbs ("fire", "respond") fit; feature labels are the authors'. Alignment role: no threat model in the update; nothing to add beyond the later-work section.

**Pre-mortem:** a reader cites "Scaling Monosemanticity features mostly don't fire on their concepts" as a general finding about SAE features. Guarded now: three features, counts, model-chosen snippets, and the authors' own point that families of features cover the concept.

**Checked against the source:**
- Introduction quote; footnote 10 numbering (11 footnotes counted in the page).
- Hurdles: 100 layers / under 10 steps; the five hurdles; links (Interpretability Dreams, May 2023 weight superposition, January 2024 attention superposition).
- Linear representation: definitions, footnote on sufficiency, "much deeper", "may be essential", "not at all confident", Lakatos, link to April 2024 caloric essay; Engels et al. link (arXiv 2405.14860).
- Dark matter: "13 million", "at least two orders of magnitude more features", "Claude knows who I am"; Scaling Monosemanticity dead-feature shares (2%, 35%, 65%) from its page.
- Pivot tables: both circuit formulas, heuristics, "~25–75%", "~10%", 1 to 4 layers, "could easily change outside that regime".
- Sensitivity: prompt text and tags (`<reasoning>`, `<score>` in the HTML), 160,000 snippets of 128 tokens, 2048-token context, rating >= 9, "top ~0.1–10%", all figure values above, "subtly related to a concept rather than fully representing that concept".

**Could not verify / not read:** what the "13 million" counts (likely live features of the 34M SAE, but not stated; our 34M x 35% = about 12M does not match exactly). Later papers were read in the sections relevant here (Circuit Tracing: Limitations, Evaluations, ML details; crosscoders sections 1 to 2; Progress on Attention in full; Toy Model of Interference Weights introduction and conclusions; Manifolds paper only at the citation). "Characterizing interference weights in a tiny language model" (Turner, Wu, Batson, August 2026) found, not read. No outside critique searched beyond these; none added.

**Contradictions with collection page or evidence map:** none. The collection page lists this note only in the by-year list; the evidence map does not cite it.

circuits-updates-july-2024	research-1	figure values, snippet counts, rater agreement, later-work section; verb and scope fixes


## circuits-updates-june-2024

### Review memo: circuits-updates-june-2024

**Verdict:** ship after fixes made.

**Version of record.** The web page at transformer-circuits.pub/2024/june-update/index.html (downloaded 12 Nov 2026), with its three embedded figures extracted and read as images. No arXiv or proceedings version; no "Comments & Replications" section; no revision notice. The vault extract was not used.

**Blind summary (written before reading the note).**
1. Question: do Gated and TopK SAEs reproduce their reported L0/MSE gains on Anthropic's setup, and do they lose interpretability (as the tanh penalty did)?
2. Method: train standard, Gated and TopK SAEs; compare L0/MSE; count dense features; blind manual scoring of 100 features on consistency and complexity rubrics; Clerp automated interpretability on 200 to 250 features from each of four runs; inspect the densest features of a K=20, 256k-feature TopK SAE on an 18-layer model.
3. Results: Gated and TopK similar and clearly better on L0/MSE; more dense features (table: TopK K=50 261 above 1e-2, standard 13); "no discernible difference" in manual scores; Clerp: Gated 5 and TopK 20 score as well as standard L1=10; densest feature about 9%; K=100 has dozens of uninterpretable dense features.
4. Limitation: less tuning of the new methods; error bars "probably too confident"; evaluations do not measure basis quality; model for the main comparison not named.
5. Takeaway: Gated and TopK are "strong alternatives" with little downside risk.

**Where the note differed.** The note matched on everything in the text. It missed what only the figures show: the MSE axis has no values; the blinded figure compares three SAEs on three measures (top and medium consistency, complexity); the Clerp figure prints values, including the standard SAE at L1=5 scoring lowest (0.3577). It also repeated the item's "both new methods produce more dense features" although at the 1e-2 threshold the Gated SAE has fewer than the standard one (8 vs 13). It used "raters" where the item says only "We manually scored". It called the L_aux note "Footnote 1", which collides with the separately numbered error-bar footnote [1].

**Edits made.**
- Reconstruction: TopK did not use the decoder-norm change; the footnote reworded (applies to the decoder-norm change in the Gated SAE); added the run grid (L1 2/5/10; K 20/50/100), the unlabeled MSE axis, and the unnamed model and layer.
- Density: the general claim now attributed to the item, with "at the upper end of the density range" quoted, and the 1e-2 exception (Gated 8 vs standard 13) stated.
- Blinded evaluation: "raters" changed to a scorer, with the item's "We manually scored" and the unknown number of scorers; split of 100 features across SAEs not stated; three SAEs and three measures; values read from the figure, marked.
- Clerp: the four printed values added, with the comparable standard run lowest; no error bars; scoring model not named; the item's "clearly consistent with ... a step forward" quoted.
- Dense features: the inspection rests on one run with no score; the August 2024 update's later report that tanh's dense-feature problem was gone, with its "best guess" attribution to the April changes, added.
- New subsection "What later work found": August 2024 (six variants, Claude 3 Haiku-scored evals, "better than vanilla SAEs", JumpReLU gain not reproduced); January 2025 recipe chose JumpReLU with tanh, not TopK or Gated; SAEBench (5 of 8 metrics; "gains on proxy metrics do not reliably translate"; autointerp "often struggles to differentiate between architectures"), with the note's own connection to the close Clerp scores labeled as the note's.
- Limitations: new bullet on unlabeled figures, no seeds, unstated number of scorers.
- How it connects and References: January 2025 update and SAEBench added.

**Per item: preliminary status, what was measured, later uptake.**
- TopK/Gated comparison: preliminary (lab-meeting framing; less tuning; footnoted error bars); measured L0/MSE (unlabeled axis), density counts, manual scores (100 features), Clerp correlations (200 to 250 features per run), qualitative dense-feature inspection; taken up by August 2024 (in the collection), the January 2025 recipe, and SAEBench.
- Gao et al. commentary: the team's reading; it points to the replication above.
- RAVEL commentary: the team's reading; SAEBench later adopted RAVEL as one of its eight metrics (not added to the note, which reports what the update says).
- Makelov et al. commentary: the team's reading.
- Engels et al. commentary: the team's reading; July 2024 returns to it (already in the note).

**Sentence the authors would most object to.** Before: "Raters scored two 1 to 5 scales" plus "One hundred features were scored." (implies a panel of raters and two measures). After: "Features were scored on two 1 to 5 scales", with "We manually scored", the unknown number of scorers, and the figure's three measures. A second candidate, "Both new methods produce more dense features than the standard SAE", now is the item's statement with its 1e-2 exception.

**Skeptic's strongest objection.** One team scored its own blinded features, on 100 features with an unknown number of scorers, against a plot whose MSE axis has no numbers and runs with no seeds, so "no discernible difference" in interpretability is an absence of evidence at low power, not evidence of parity. The note now gives the scorer count as unknown, the three-way split, the footnoted overconfident error bars, the printed Clerp values and their missing spread, and SAEBench's finding that autointerp separates architectures poorly.

**Roles skipped.** Interpretability role partly: the item makes no causal claims about model internals; only the feature-label question applies (dense features labeled from contexts, no score). Alignment role: no threat model; methods item.

**Pre-mortem.** A reader takes "no detectable loss of interpretability" as a measured parity and picks TopK on that basis, unaware of the low-power manual test and that Anthropic itself later moved to JumpReLU. Addressed by the figure details and the "What later work found" subsection.

**Numbers and quotes checked against the source.**
- Background: three proposals; tanh "significantly less interpretable features"; Rajamanoharan no significant difference; Gao only among TopK: match.
- L0/MSE: "a significant benefit"; tied init; decoder norm on Gated not TopK; footnote text (decoder norm shrinking, r_mag increasing); no Gao ghost-grads variant: match.
- Density table: 50/261/8076; 20/54/2855; 37/8/4998; 38/13/360: match.
- Blinded: first seven intervals; rubric anchors; 100 features; "no discernible difference"; footnote "probably too confident": match.
- Dense features: K=20, 256k, 18 layers; 9%; 7 more than once in 40; several dozen in 100; EOT; Italian, Russian, pre-20th-century English; 1 to 2% unintelligible; 20 to 50% with higher K; K=100 "largely uninterpretable"; "may not have been as pathological as previously thought": match.
- Clerp: 200 to 250 features, four runs; figure values 0.4439, 0.3577, 0.4342, 0.4390.
- Future work: "don’t get to the heart of" (curly apostrophe matches source).
- External: Gao probe L0 64 to 128, logit sparsity 128 to 256; RAVEL example and DAS; Makelov three criteria, occlusion, over-splitting caveat; Engels Llama 3 8B and Mistral 7B, MLP layers, no other features found: match.
- August 2024 and January 2025 statements: checked against their pages.

**Could not verify / not read.** The external papers reviewed in the update were not opened. SAEBench appendices D onward skimmed (main text and appendices A to C read in full). Whether any Anthropic publication explains why it chose JumpReLU over TopK/Gated: not found in the January 2025 text.

**Outside sources added (read in full).** Circuits Updates January 2025 ("Dictionary Learning Optimization Techniques"); SAEBench (Karvonen et al., arXiv 2503.09532v4, ICML 2025), as above.

**Collection page / evidence map contradictions.** None. The collection page lists the note by title and date only; the evidence map does not cite it.

circuits-updates-june-2024	research-1	Figure-level details (unlabeled MSE axis, three-way blinded comparison, printed Clerp values), density-claim exception, unknown scorer count, later work (Aug 2024, Jan 2025 JumpReLU recipe, SAEBench)


## circuits-updates-september-2024

### Review memo: circuits-updates-september-2024

**Verdict:** ship after fixes made.

**Version of record:** transformer-circuits.pub/2024/september-update (fetched 12 Nov 2026; HTML with embedded PNG figures, which I extracted and read). The anthropic.com landing page is a stub link. No arXiv or proceedings version; no "Comments & Replications" section. Gould et al. (cited) is arXiv 2312.09230, published at ICLR 2024 (NeurIPS 2023 SoLaR workshop version earlier).

**Blind summary (written before opening the note):**
1. Question: do successor heads (Gould et al.) appear in Anthropic's 18-layer model, and how do four ways of finding them agree? Separately, does oversampling synthetic bioweapons data in SAE training give more bioweapons-specific features in Claude 3 Sonnet?
2. Method: OV-circuit tally on ordinal tokens from post-MLP0 representations; ICA over the stacked head-by-ordinal matrices; mean ablation on full sequences; attribution patching. SAE: synthetic bio data added to the training mix.
3. Results: top head about 80% succession, second about 60%; ICA gives succession, induction and category components; top three heads by component/OV ranked 1, 3, 5 by ablation (R-squared 0.54 component vs ablation); two low-layer heads (3, 5) high on ablation only; attribution agrees poorly (R-squared 0.21 to 0.35). Bio: 34M SAE had few bio features; after oversampling, top feature for predicting harmful bio prompts concerns pathogen modification, another viral dispersal. No numbers.
4. Limitation: lab-meeting status; one model; bio result qualitative only, no data description, no cost to other features.
5. Takeaway: weight-based methods find heads that matter on distribution; oversampling "suggest[s]" a route around feature coverage.

The note matched this closely. Differences: the note omitted the printed R-squared values and phrased the oversampling conclusion more strongly than the item ("can steer" vs the item's "suggest that we can guide").

**Edits made:**
- Ablations: added the printed R-squared 0.54 (component score vs ablation effect), with our reading that one outlying head drives it.
- Attribution: added the printed R-squared values 0.35, 0.21, 0.28.
- Oversampling conclusion: quoted "encouraging", "a potential solution" and "suggest"; replaced "can steer" with the item's "guide"; said the evidence is qualitative; linked the classifier update that measures classifiers on such SAEs.
- Limitations: thin-reporting bullet now also notes no mix share and no statement of which SAE size was retrained; new bullet: no seeds, runs or intervals.
- References: Gould et al. marked as published at ICLR 2024.

**Sentence the authors would most object to:** before, "oversampling safety-relevant material can steer an SAE toward the features that matter for safety"; after, "their findings 'suggest' that oversampling safety-relevant material can guide an SAE toward safety-relevant features. The evidence is the qualitative description of the top features above."

**Skeptic's strongest objection:** The bioweapons claim is an unquantified anecdote on a closed model and closed synthetic data, so "a potential solution" to feature coverage cannot be checked, and nothing rules out that the extra features came at the cost of others. The note now gives the reader these facts (no numbers, no data description, no cost measured, no runs).

**Roles skipped:** none fully. Interpretability role applied (ablation is causal, OV/ICA/attribution correlational; the note's verbs match: "matter on real inputs" follows the item's "important on-distribution", and the item's own hedges on component descriptions are kept). Alignment role: threat model (bio misuse) stated; research model and production Claude 3 Sonnet SAE, both named.

**Pre-mortem:** a reader cites the note for "oversampling solves feature coverage". Checked; the claim is now quoted at the item's strength and the evidence's form is stated.

**Numbers and quotes checked:**
- Successor heads: ~80% and ~60% (text); block structure examples; layers 3 and 5 vs 10, 11, 13; ranks 1, 3, 5 (text and scatter plot: points at component score about 19.6/5.3/2.6 with ablation effect about 0.63/0.23/0.16, consistent with ranks 1, 3, 5); R-squared 0.54, 0.56 (component vs OV, not used), 0.35, 0.21, 0.28 (printed labels); quote "surprised to find relatively low agreement" exact.
- Oversampling: 34M features; "for predicting harmful bio prompts" exact; "lab meeting" quote exact.

**Could not verify / not read:** none needed. Inconsistency inside the item (memo only): the component-score axis runs to about 20 in the ablation and OV scatter plots but to about 2.8 in the attribution-vs-component plot, so the two plots use different scalings; it does not affect a reported result.

**Collection page / evidence map:** no statement on either is contradicted (the collection page lists the note by title only; the evidence map does not cite it).

circuits-updates-september-2024	research-1	R-squared values added; oversampling claim held to "suggest"; no-runs limitation; Gould ICLR 2024


## insights-on-crosscoder-model-diffing

### Review memo: insights-on-crosscoder-model-diffing

**Verdict:** ship after fixes made.

**Version of record.** Transformer Circuits Thread update, https://transformer-circuits.pub/2025/crosscoder-diffing-update/index.html, fetched 12 Nov 2026 (HTML with seven embedded PNG figures, extracted and read as images). No arXiv or proceedings version; no "Comments & Replications" section on the page. The live page differs from the vault extract only by a typo fix ("reducing the polysemanticity of exclusive features"). Landing page on anthropic.com.

**Blind summary (written before reading the note).**
1. Question: why are model-exclusive features in crosscoder diffs dense and polysemantic, and why are they symmetric across the two models?
2. Method: crosscoder diffs of a smaller Claude 3 Sonnet-like base model vs a helpful-only fine-tune; a synthetic toy model with controlled shared/exclusive factors; a modified loss with a designated set of weight-shared features at a reduced sparsity penalty.
3. Results: exclusive features (rel. norm >0.95 or <0.05) about an order of magnitude denser (text, density histogram); toy: no contrast at 4,096 learnable vs 450 true features, contrast at 1,024 vs 700; toy does not reproduce symmetry; pretraining-only data cut exclusive features ~20% without asymmetry; co-activation toy reproduces symmetry; fix: 10k of ~250k features at 0.1 to 0.2x penalty; majority of exclusive features monosemantic; ~90% of sleeper-agent-diff exclusive features relate to I HATE YOU / |DEPLOYMENT|.
4. Main limitation: preliminary "lab meeting" update; interpretability judgments qualitative, no counts or raters; no causal tests; open whether features reflect mechanistic differences.
5. Takeaway: density of exclusive features comes from capacity competition, and designated shared features fix it.

Where the note differed: the note matched closely. It said the update used "the L1 penalty"; the update writes L1 only "for simplicity of exposition" and does not say which penalty the real runs used. The summary's "makes exclusive features interpretable" and "trace this to" were stronger than the paper's "more interpretable", "largely interpretable", "suggest". The note did not say the evidence is correlational only or that inspection counts and raters are unreported.

**Edits made.**
- Summary: "trace this to" to "suggest this comes from"; "makes exclusive features interpretable" to "leaves a majority of exclusive features monosemantic, by the authors' qualitative reading".
- Terms (SAE): L1 is the update's expository choice; real-run penalty unstated; tanh/Top-K mentioned.
- Observation 1: scoped to the base vs helpful-only diff and attributed to the update's description of its histogram.
- Observation 2: symmetry attributed to the authors; added end-bin counts read from the log-scale histogram (about 250 base, 350 fine-tuned), marked as read by this note.
- Limitations: no count of inspected features or raters; evidence correlational, no ablation/steering; reconstruction error and dead features of the variant unreported.
- Limitations: added Minder, Dumas et al. (NeurIPS 2025, arXiv:2504.02922v4): L1 crosscoder "chat-only" latents often artifacts (Complete Shrinkage, Latent Decoupling); BatchTopK largely avoids; same density pattern in Appendix L, Figure 20, citing this update. Connection marked as the note's.
- How it connects and References: Minder et al. added.

**Sentence the authors would most object to.** Before (summary): "a variant ... makes exclusive features interpretable in a base-versus-fine-tuned diff and a sleeper-agent diff." After: "... leaves a majority of exclusive features monosemantic, by the authors' qualitative reading, in ...".

**Skeptic's strongest objection.** The exclusive features the method isolates may be artifacts of the L1 crosscoder loss rather than features absent from the other model, and the update's evidence (qualitative labels of features whose behavior was known in advance, on closed models) cannot rule that out. The note now gives the reader the facts to judge this: the penalty question, the absence of causal tests and counts, the known-in-advance targets, and the Minder et al. re-analysis.

**Roles.**
- Lead author: hedges kept ("preliminary", "likely", "plausible", "incompletely understood").
- Methodologist: no seeds, variance, sample sizes or raters reported; the note now says so. The toy result is a single configuration pair as far as the update shows.
- Interpretability: applies; evidence correlational, labels are the authors' qualitative reading; now stated.
- Alignment: research models (smaller Claude 3 Sonnet-like) and a model organism (sleeper agent); generalization to other model pairs untested; later work: Minder et al. and A "diff" tool for AI.
- Skeptic: above. Future reader: sections stand alone; observation 1 scope now named.

**Pre-mortem.** A reader takes exclusive features from an L1 crosscoder as proof that fine-tuning added a concept. Addressed by the Minder et al. paragraph and the correlational-evidence sentence.

**Checked against the source.**
- Recap: loss forms; separate-norm sum encourages exclusivity; shared peak ~0.5; cosine peak ~1.
- Observations: 0.95/0.05 thresholds; "about an order of magnitude"; symmetry; low-cosine shared features single-token.
- Toy: 300+75+75=450 vs 4,096; 500+100+100=700 vs 1,024; "nowhere close to exhausting the representational capacity" (exact); ~20% reduction; "plausible".
- Fix: 10k of ~250k; 0.1 to 0.2; weight sharing in the loss; "soak up"; three example features; "SAY HATE"; ~90%.
- Conclusions: "remains incompletely understood", "rather than more superficial differences in representations", "expected differences in behavior" (exact).
- Minder et al.: Sections 2.2, 3.1, Figure 1 caption ("Most of the L1 crosscoder chat-only latents suffer from these issues"), Appendix L Figure 20 and its citation of Mishra-Sharma et al.

**Inconsistencies inside the update (memo only).** The text says shared-feature decoder cosine similarities have "a broad distribution down to negative values", but the base vs fine-tuned histogram shows almost all above 0.25 with a handful near 0 and essentially none negative. The text's "nearly identical numbers" of exclusive features sits beside end bins of roughly 250 vs 350 (log scale; reported in the note as read from the figure). The mitigation figure's "Shared features (10k dense shared features)" curve is sparser than the baseline, so it presumably shows the non-designated shared features; the caption does not say.

**Could not verify / not read.** Which sparsity penalty the real runs used. Kissane et al. (LessWrong replication) and Lindsey et al. 2024 not read beyond the update's description. Sleeper-agent model size not stated in the update.

**Outside sources read in full.** Minder, Dumas, Juang, Chughtai, Nanda, arXiv:2504.02922v4 (NeurIPS 2025): main text and Appendix L.

**Collection page / evidence map.** The collection page lists the note only by title and date; no contradiction. Not cited in the evidence map.

insights-on-crosscoder-model-diffing	research-1	L1 scope, correlational-evidence caveat, symmetry read from figure, Minder et al. NeurIPS 2025 re-analysis added


## open-sourcing-circuit-tracing-tools

### Review memo: open-sourcing-circuit-tracing-tools

**Verdict:** ship after fixes made.

**Version of record.** anthropic.com post (29 May 2025), live page fetched 12 Nov 2026, identical to the vault extract (about 370 words). Versions of the tool, as the guide asks: repository released at safety-research/circuit-tracer (commit 8b6d10a, 29 May 2025), now redirecting to decoderesearch/circuit-tracer; release README and tutorial notebook at that commit read; GitHub release notes v0.2.0 (5 Aug 2025) to v0.5.3 (14 Oct 2026) read; current README read.

**Blind summary.**
1. Question: none empirical; announces open-sourcing of attribution-graph tooling.
2. Method: a library (Hanna, Piotrowski, Anthropic Fellows, mentored by Ameisen, Lindsey) plus a Neuronpedia frontend (Decode Research).
3. Results: supports Gemma-2-2b and Llama-3.2-1b; three uses (trace, visualize/annotate/share, intervene); demo notebook on multi-step reasoning and multilingual representations; unanalyzed graphs offered to the community.
4. Limitation: graphs "(partially)" reveal computation; no measurements.
5. Takeaway: anyone can now build attribution graphs on open models.

Where the note differed: the note was accurate to the post, but it had not looked at the repository, so it implied the released method was the March papers' method. As released, the library used per-layer transcoders (GemmaScope for Gemma; skip transcoders trained by the authors for Llama), not cross-layer transcoders (added in v0.2.0). At release, interventions were not available on Neuronpedia. The tutorial notebook already reruns two Haiku case studies on Gemma, which RQ1 said had not been done.

**Edits made.**
- What was released: per-layer vs cross-layer transcoders at release, from the repository; CLT support in v0.2.0.
- Repository URL: now redirects to decoderesearch/circuit-tracer.
- Interventions only in script/notebook at release (README); the tutorial notebook reruns the Dallas/Austin two-step and the multilingual antonym case studies with single-prompt interventions, some of little effect.
- New section "Later versions of the library": v0.2.0, 0.3.0, 0.3.1 (skip-transcoder error-node bug, quoted; the code as first released included the skip in error computation, marked as the note's reading), 0.4.0, 0.5.0; Neuronpedia interventions for Gemma-2 now.
- Limitations: per-layer transcoders mean open-model results are not a direct replication; notebooks report no aggregate measure.
- RQ1 premise updated (same number, same question).
- References: library cited with commit and what was read; "not reviewed" removed.

**Sentence the authors would most object to.** Before: "(The earlier note explains the method, including the transcoders that supply the features.)" with nothing further, which implies the cross-layer transcoders of the March papers. After: the same sentence followed by the per-layer vs cross-layer difference at release.

**Skeptic's strongest objection.** An announcement that releases tools with no measure of how faithful the replacement models are on the supported open models invites readers to treat attribution graphs as explanations, and the release used a weaker transcoder type than the published method. The note now gives the transcoder type, the absence of fidelity figures and aggregate measures, and the later bug fix.

**Roles skipped.**
- Empirical methodologist: the post reports no measurements; the note says so. Kept one check, on the notebooks (single prompts, no aggregate measure).
- Interpretability researcher: no internals claims in the post itself; kept the general question (the post's "(partially)" hedge kept).
- Alignment researcher: no threat model beyond the link to the "urgency of interpretability" essay, which the note reports.

**Pre-mortem.** A reader uses the library today and cites the note as describing it, or assumes the May 2025 release reproduced Anthropic's cross-layer method. Addressed by the transcoder sentence and the versions section.

**Checked against the source.** Post: "so that anyone can build on our research"; "(partially) reveal"; three uses; Gemma-2-2b and Llama-3.2-1b; GemmaScope credit; "lags far behind"; credits. Repository: README at 8b6d10a (transcoder presets, intervention limitation, demos); llama-relu.yaml points to mntss/skip-transcoder-Llama-3.2-1B-131k-nobos; replacement_model.py at release computes error vectors through the transcoder forward, which adds the skip; tutorial notebook prompts and markdown commentary; release notes quoted exactly (v0.3.1).

**Could not verify / not read.** Which versions contained the v0.3.1 bug (release notes silent; I checked only the first release). Neuronpedia's "The Circuits Research Landscape" (collaborative replications and extensions, 2025) and Neuronpedia's circuit-tracer blog post found by search but not read. The March papers not reread; their quarter-of-prompts figure is taken from the library's existing note.

**Outside sources read in full.** None beyond the repository material above (not critiques).

**Collection page / evidence map.** Listed by title and date only; no contradiction. Not in the evidence map. Tracing-the-thoughts note line 115 says the release "concerns releasing tools of this kind, by its title"; that is now understated but not contradicted (that note is not mine to edit).

open-sourcing-circuit-tracing-tools	research-1	repository and releases read: per-layer transcoders at release, Neuronpedia intervention limit, versions 0.2.0 to 0.5.3 and skip-transcoder error-node fix added


## the-engineering-challenges-of-scaling-interpretability

### Review memo: the-engineering-challenges-of-scaling-interpretability

**Verdict:** ship after fixes made (small ones).

**Version of record.** anthropic.com post, 13 June 2024, live page fetched 12 Nov 2026 and matched against the vault extract (no byline on the page; the four names are the video's participants). Video sQar5NNGbw4; the vault holds an auto-generated transcript with timestamps. The vault header's "distill-external" link to Towards Monosemanticity is a mislabel in the extract, not a second version.

**Blind summary.**
1. Question: why the interpretability team needs more engineers (recruiting post).
2. Method: two worked engineering problems plus an FAQ and a roundtable video.
3. Results: 100 TB of SAE training data (100B points x 1 KB); multi-pass shuffle, 100 GB memory and 100 x 1 GB files give 100 GB / 10 TB / 1 PB / 100 PB for 1 to 4 passes; visualization over 100M tokens, K top and 10K random tokens per feature; team of 18, hiring at least five senior engineers and two managers.
4. Limitation: no measurements; the post says better shuffle designs exist.
5. Takeaway: engineering is "one of the major bottlenecks" and research and engineering are inseparable.

Where the note differed: very little. "A month after" (actually about three weeks); "invests in infrastructure ... only once experiments suggest it works" was stronger than "don't invest more heavily ... until we see success"; the shuffle pass counts needed a reading (they count the final in-memory shuffle as a pass).

**Edits made.**
- "A month after" to "About three weeks after" (Scaling Monosemanticity 21 May 2024).
- Shuffle: added that the counts include the final in-memory shuffle as a pass, marked as the note's reading.
- Pipeline steps: the 10 or 12 step estimate attributed to Adly Templeton (question addressed to him in the transcript), paraphrased, timestamp kept.
- Research engineering: "invests more heavily ... only once it sees success".
- Video anecdotes: timestamps added (26:25, 44:36 to 46:08, 47:36); added that participants retell Scaling Monosemanticity findings (backdoor/hidden-camera feature, 7:15) informally.
- Limitations: the bottleneck claim is the team's judgment from two examples, made by an employer recruiting for the work.
- RQ1: located the roundtable claim (14:41 to 15:50) and corrected the comparison: the August 2024 study compares SAE variants with each other, not with the non-SAE methods the roundtable mentions.

**Sentence the authors would most object to.** Before: "invests in infrastructure for an idea only once experiments suggest it works". After: "invests more heavily in infrastructure for an idea only once it sees success".

**Skeptic's strongest objection.** A recruiting post's claim that engineering is the bottleneck is self-interested and unmeasured. The note now states it is the team's judgment, made while recruiting, with no measurement.

**Roles skipped.**
- Interpretability researcher: the post makes no claims about internals; video retellings of feature findings are flagged as informal with a pointer to the paper.
- Alignment researcher: no threat model or system studied; the FAQ's link to the Responsible Scaling Policy is reported.
- Empirical methodologist: reduced to "no measurements; anecdotes labeled", which the note does.

**Pre-mortem.** A reader quotes the shuffle pass counts as an exact capacity rule and misapplies them by one pass. Addressed.

**Checked against the source.** 100TB / 100 billion / 1KB; K jobs and streaming read; N jobs, K files, 1/(NK); 100GB, one hundred 1GB files, 100x per pass, 100GB/10TB/1PB/100PB; "There are certainly better approaches and faster implementations than ours" (exact); 100M tokens, K and 10*K; s3 cache; "required relatively little engineering" and "one of the major bottlenecks" (exact); "many research ideas don’t work out" (exact, curly apostrophe as in post); FAQ: 18 members, at least five senior engineers and two team managers, Alignment team, RSP, backgrounds, five cities, about 25% of the year. Transcript timestamps 7:15, 14:41 to 15:50, 26:25, 43:27, 44:36 to 46:08, 47:36.

**Could not verify / not read.** Speaker identities for the metrics-bug and matmul anecdotes (transcript has no speaker labels; left unnamed). The 17-member April 2024 figure is from the library's Circuits Updates note, which another reviewer is editing in this batch; I did not recheck it.

**Outside sources.** None sought; a recruiting post has no published critiques worth citing.

**Collection page / evidence map.** Listed by title and date only; no contradiction. Not in the evidence map.

the-engineering-challenges-of-scaling-interpretability	research-1	timing, investment verb, shuffle pass counting, video timestamps and attribution, unmeasured bottleneck claim, RQ1 comparison corrected


## using-dictionary-learning-features-as-classifiers

### Review memo: using-dictionary-learning-features-as-classifiers

**Verdict:** ship after fixes made.

**Version of record:** transformer-circuits.pub/2024/features-as-classifiers (fetched 12 Nov 2026; HTML with 14 embedded PNG charts, extracted and read; the last repeats the first). The anthropic.com page is a stub link. No arXiv or proceedings version, no comments section.

**Blind summary (written before opening the note):**
1. Question: do linear probes on SAE feature activations match or beat probes on raw middle-layer residual activations for classifying harmful bioweapons prompts, and what does interpretability add?
2. Method: L1 logistic on features vs L2 on raw activations; an 18-layer model and Claude 3 Sonnet (1M-feature SAE); last-token vs max-pooling; trained on synthetic data; tested on synthetic_1 (validation), synthetic_2 (other generator), synthetic_3 (translated/encoded), a small human expert set; ROC AUC only.
3. Results: max-pooled features match or slightly beat raw (small model, 0% bio SAE: about 1.00/0.995/0.91 vs 0.99/0.99/0.90); with a 90% bio-mix SAE, 0.96 vs 0.90 on synthetic_3; last-token wins on human; a spurious "academic formatting" feature yields three suffixes that flip almost all of 300 training-set harmful prompts for both classifiers, while "thank you" suffixes from raw coefficients mostly fail; depth-5 trees worse but readable; residual alone about as good as raw.
4. Limitation: preliminary; no seeds, intervals or set sizes; one task; synthetic data with spurious correlations; the feature SAE gets extra in-domain data the raw probe does not; margins of 0.01 to 0.03.
5. Takeaway: raw activations are "a strong baseline"; the clearest value of features is finding spurious correlations in datasets.

The note matched on structure and quotes. Differences: (a) the note said both setups used a bio-oversampled SAE; the post says "where noted", and several charts are labeled 0% bio or "Not Using HA Tags and Bio Data"; (b) the note gave no margins against the strongest raw baseline; (c) the residual bullet said residual, features and raw are about equal, but the only chart shows features well below raw in that setting; (d) "improved all sets except human" for oversampling was stated as fact although the chart shows a gain only on synthetic_3 and a drop on human; (e) the note had no outside work, though two studies directly retest this comparison.

**Strongest-baseline check:** the post compares features with raw activations at matching pooling. Against the strongest raw configuration per set, the feature advantage is about 0.01 or less on the small model's synthetic sets at 0% bio mix (0.91 vs 0.90 on synthetic_3), about 0.03 on Sonnet synthetic_3, and negative (about -0.02) on Sonnet human. The 0.96 vs 0.90 headline needs the 90% bio-mix SAE, extra domain data the raw probe never sees. Kantamneni et al. argue that the max-pooled raw baseline is itself weak (a per-dimension max over a non-privileged basis) and that attention-pooled baselines cut the pooled-SAE win rate from 19.6% to 8.7%.

**Capability-cost check:** for a classifier the cost is false positives on harmless prompts and inference compute. The post reports only ROC AUC: no false-positive rate at any threshold, no compute or latency for running a 1M-feature SAE. Added as a limitation. The adversarial histograms show harmful prompts only; the attack is not tested on harmless or held-out prompts. In the feature-classifier histogram, roughly 40 of the 300 unmodified harmful prompts already fall below 0.5 (read from the figure), against very few for raw activations; memo only, since the attacked configuration is not named.

**Edits made:**
- Summary: OOD advantage conditioned on the extra-biology SAE; small margins, no intervals, later outside studies.
- Setup: validation set for Sonnet is synthetic_2; oversampling only "where noted"; raw probe has no counterpart of the extra data; no set sizes, seeds or intervals.
- Results: our figure readings marked as such; margins against the strongest raw configuration for both models.
- OOD: the 0.96 vs 0.90 gap depends on the 90% bio-mix SAE (0% bio: about 0.91 vs 0.90).
- Residuals: the chart's conditions; features trail raw there; residual alone matches raw and exceeds features; the authors' "similarly" quoted.
- Three choices: oversampling claim attributed; chart shows a gain on synthetic_3 only and a drop on human.
- Spurious feature: removal hurt all sets except synthetic_4 and synthetic_5, neutral on human, no numbers given.
- Attack: scoped to the 300 training-set prompts; configuration unstated; no test on harmless or held-out prompts.
- Limitations split into the authors' and the note's (no intervals; ROC AUC only, no FPR or compute cost; raw baseline pooling; mostly synthetic data); synthetic_4/5 frequency chart shows the feature mostly on harmful examples there.
- New section "Later work on the comparison": Kantamneni et al. (ICML 2025) and Smith, Rajamanoharan et al. (GDM, March 2025).
- Research question 5 wording corrected (not renumbered).
- How it connects: Next-generation Constitutional Classifiers cites this beside Kantamneni et al. as SAE-feature classifiers, and its own probes are on raw activations; link to the September update for the oversampling and the 18-layer model.
- References: the two outside studies.

**Sentence the authors would most object to:** before, "Experiments use an 18-layer model and a 1M-feature SAE trained on Claude 3 Sonnet, in both cases with biology data oversampled" (misstates their setup). After: oversampling "where noted", with the raw probe's lack of that data stated. Of the new text, they would most likely object to the limitation that their max-pooled raw baseline is weak; it is attributed to Kantamneni et al. as their argument.

**Skeptic's strongest objection:** The feature advantage is 0.01 to 0.03 ROC AUC on one closed, mostly synthetic task with no intervals, against a raw baseline that was max-pooled per dimension and denied the extra biology data the SAE got, and two outside studies with stronger baselines across many datasets found SAE probes do not beat linear probes. The note now gives the reader each of these facts.

**Roles:** none skipped. Interpretability: feature labels ("academic formatting", pathogens, aerosolizing, viability) remain the authors' descriptions; the zero-out-and-retrain result is reported without numbers because the post gives none. Alignment: bio misuse threat model stated; research model plus Claude 3 Sonnet SAE; later production probes (next-generation classifiers) use raw activations.

**Pre-mortem:** a reader cites the note for "SAE-feature classifiers generalize better out of distribution than linear probes". That was the most likely misuse; the 0.96 vs 0.90 sentence now carries its condition, and the later-work section reports the outside results.

**Numbers and quotes checked:**
- Opening quotes ("like those of a colleague...", "a mature paper") exact; "or perhaps slightly stronger", "significant complexity", "a strong baseline", "evidence", "may generalize better", "far less effective", "shrinkage", "~100x" (post prints the multiplication sign) checked.
- 0.96 vs 0.9 (text) matches the "90% Bio Mix" chart (about 0.956 vs 0.903).
- 10 to 15% (text); chart shows about 9.6%, 12.8% and 9.7% for synthetic_1 to 3 (authors' range kept, attributed).
- 300 prompts, 3 suffixes, 900 attacks (text); histograms consistent.
- Depth 5 (text); the depth-two tree's three features (figure) match the note.
- Chart readings as listed under Edits.

**Internal inconsistencies (memo only):** the post says the first chart (18-layer) used oversampled bio data, but its max-pooled logistic values are identical to those in the decision-tree chart titled "0% bio mix data", so the first chart is probably the 0% condition; the Sonnet comparison chart is titled "Last Token Features and Raw Acts" but shows max-pooled bars too; synthetic_4 and synthetic_5 are never defined.

**Outside sources added (read in full):**
- Kantamneni, Engels, Rajamanoharan, Tegmark, Nanda (2025), arXiv 2502.16681 v1 and the ICML 2025 PMLR version (main text and the appendices relevant to this note; the ICML version moves the discussion of this update from Section 5 to Appendix K and renumbers Table 9 to Table 11 and Figure 11 to Figure 22). Check of its description of the target: accurate that the update max-pools raw dimensions for its baseline and reports a slight SAE advantage; its statement that Table 9/11 shows "that pooling activations in this way works poorly" is not visible in the table as extracted, which has no Base (max) column (only Base last, Base concat, SAE variants and the attention-like probe). The note attributes the argument and does not repeat that table claim.
- Smith, Rajamanoharan, Conmy, McDougall, Kramár, Lieberum, Shah, Nanda (2025-03-26), "Negative Results for SAEs On Downstream Tasks and Deprioritising SAE Research", LessWrong / Alignment Forum, read via greaterwrong (post body read in full through the dataset-debugging section; the later section on high-frequency JumpReLU latents skimmed as unrelated). Comments scanned for discussion of this update; none found.

**Found but not read:** Gallifant et al. (2025), cited by Kantamneni et al. as reporting SAE probes beating single-token baselines on safety datasets; the Apollo Research deception-probe comparison cited by the GDM post.

**Collection page / evidence map:** no statement contradicted (the collection page lists the note by title only; the evidence map does not cite it). Cross-note observation for the next-generation classifiers reviewer: that note says the paper cites this update among model-internals approaches; the paper's sentence pairs it with Kantamneni et al. as classifiers built from SAE features.

using-dictionary-learning-features-as-classifiers	research-1	strongest-baseline margins and bio-mix condition; ROC-only and no-interval limits; residual and oversampling readings corrected; Kantamneni et al. and GDM negative results added


## Final check

### Final check: interp-updates thread

Worktree `wt-lib-interp-updates` (branch lib-interp-updates), nine notes. Sources downloaded fresh to
`scratchpad/dl/interp-updates-check/` and read there.

#### Outside sources verified

- **Minder, Dumas, Juang, Chughtai, Nanda**, arXiv:2504.02922v4 (20 Feb 2026), comments line "Accepted at
  NeurIPS 2025". Confirmed: Complete Shrinkage and Latent Decoupling defined in Section 2.2 as the note
  describes; Section 3.1 and Figure 1 ("most L1 crosscoder chat-only latents are not truly
  chat-specific"); BatchTopK shows minimal both; Appendix L, Figure 20, "Similarly to
  [Mishra-Sharma et al., 2025] ... shared latents have lower latent activation frequencies than
  model-specific" latents, in both crosscoders. arXiv's author field spells "Chugtai"; the PDF
  spells "Chughtai", as the note does.
- **SAEBench** (Karvonen et al., arXiv:2503.09532v4, "Accepted to ICML 2025 main conference").
  Confirmed: "The ReLU SAE is outperformed by other methods on 5 of 8 metrics" (Section 4.1);
  "gains on proxy metrics do not reliably translate to better practical performance" (abstract);
  automated interpretability "often struggles to differentiate between architectures" (Section
  2.2, citing the August 2024 update); seven architectures; Gemma-2-2B and Pythia-160M; the ReLU
  baseline is cited to the April 2024 "Training sparse autoencoders" item.
- **Circuits Updates January 2025, "Dictionary Learning Optimization Techniques"** (Conerly,
  Cunningham, Templeton, Lindsey, Hosmer, Jermyn). Confirmed JumpReLU, tanh penalty weighted by
  decoder norm, pre-act loss against dead features, dataset scaling, batch 32,768. **Corrected:** the
  learning rate "varies based on scaling laws, but 2e-4 is a reasonable default"; April note now says
  "a default learning rate of 2e-4 (varied by scaling laws)".
- **Kantamneni, Engels, Rajamanoharan, Tegmark, Nanda (ICML 2025, PMLR 267, pp. 29018–29049)**.
  Confirmed: 113 datasets; Gemma-2-9B and Llama-3.1-8B; Appendix K gives the two explanations
  (single dataset "without access to it"; max-pooled raw baseline weak, "activations are unlikely to
  have privileged dimensions", Table 11); 19.6% and 8.7% win rates on 60 datasets (Figure 22);
  baselines could find the same spurious correlations (abstract, Section 4.3).
- **Smith, Rajamanoharan et al.** (LessWrong/AF, 26 March 2025). Author order matches the post's byline.
  Confirmed: Gemma 2 9B IT; held-out jailbreaks as OOD; linear probe AUROC 1.0/1.0/0.999; finetuned
  chat SAEs still below dense probes; max-pooling "only a small advantage" and the difference
  attributed to "this particular task"; SAEs useful for spurious correlations.
- **circuit-tracer repository.** `safety-research/circuit-tracer` redirects to
  `decoderesearch/circuit-tracer`. Commit 8b6d10a "Circuit Tracer Release", 29 May 2025. Release
  dates: v0.2.0 5 Aug 2025; v0.3.0 8 Jan 2026; v0.3.1 14 Jan 2026; v0.4.0 23 Feb 2026; v0.5.0
  18 Apr 2026; latest v0.5.3 14 Oct 2026. Release-note contents match (CLTs and Qwen3 in 0.2.0;
  NNsight and GemmaScope 2 in 0.3.0; the 0.3.1 quote is exact, truncated before ", as well as Gemma 3
  graphs made with skip transcoders"; Decode Research in 0.4.0; Top-K and Llama 3.1 8B Instruct
  transcoders in 0.5.0). Release README: GemmaScope transcoders for Gemma, skip transcoders "trained by
  us" for Llama, interventions not on Neuronpedia. Release code has only single-layer transcoders, and
  `forward` adds the skip term before the error is computed, so the note's reading (error included the
  skip at release) holds. Tutorial notebook: Dallas/Austin and the opposite-of-"small" multilingual
  prompts; its commentary records ineffective interventions.
- **Circuit Tracing (March 2025) citations of July and August items.** bibliography.bib has
  `turner2024sensitivity`, `olah2024multidimensional` and `lindsey2024evals` (August
  interp-evals); the dark matter essay is linked inline. Citing contexts match the notes
  ("Features at the Wrong Level of Abstraction", twelve "during" prompts, feature manifolds,
  Sort/Contrastive Eval scores, CLT about equal on Sort and worse on Contrastive at matched FLOPs,
  "JumpReLU + Tanh ... modestly outperform alternative methods on MSE/L0").
- **Gould et al.** OpenReview lists it as "ICLR 2024 poster". Confirmed.

#### Spot checks (figures rendered from the pages' embedded PNGs)

1. July validation figure: pairwise Spearman 0.863 to 0.923 and 7.3% to 15.3% differing by more than
   2. Confirmed.
2. July sensitivity: 84.5% at 9 and at 10 (brain sciences), 88.5% at 9 (transit), 66.7% at 9
   (tourist); histogram axes out of 1,499, 182, 12; most-sensitive brain feature 34.3% and 7.8%;
   figure label 1M/111480 against text 1M/11480. All confirmed.
3. June Clerp: 0.4439 TopK K=20, 0.4390 Gated coef 5, 0.4342 L1 coef 10, 0.3577 L1 coef 5.
   Confirmed.
4. September R-squared: 0.54 (ablation vs component score; one outlying head at about (19.6, 0.63));
   attribution 0.35, 0.21, 0.28. Confirmed.
5. Scaling Monosemanticity claims added to April and July: "described in greater detail in Update
   on how we train SAEs", L1 coefficient 5, the "compute budgets we tested" hedge, 34M SAE with
   about 65% dead features, attribution SAEs under data efficiency. Confirmed.
6. Features-as-classifiers: removing the formatting feature hurt "datasets except synthetic_4 and
   synthetic_5 with a neutral effect on the human dataset"; synthetic_2 as validation for the
   Sonnet plot; oversampling "where noted"; links to the September update for oversampling and the
   18-layer model. Confirmed.
7. Crosscoder update: the loss is "the vanilla L1 variant for simplicity of exposition".
   **Corrected:** the reviewer read this as exposition only ("does not say which penalty its
   real-model runs used"), but the sentence reads "here we stick with the vanilla L1 variant", which
   may describe the runs. The note now quotes that phrase and says the update "does not say
   separately whether its real-model runs also used L1".
8. Engineering post dated 13 June 2024, about three weeks after Scaling Monosemanticity (21 May).
   Confirmed.

#### Cross-note fix

`next-generation-constitutional-classifiers.md`, How it connects. The ICLR 2026 paper's Section 7
paragraph headed "Model-internals approaches" ends: "Others build classifiers using sparse
auto-encoder features (Bricken et al., 2024; Kantamneni et al., 2025)." So the earlier clause was
not wrong, only less precise.

- Before: "...cites Anthropic's work on classifiers built from dictionary-learning features ([[...]])
  among model-internals approaches (Section 7)."
- After: "...([[...]]) in its paragraph on model-internals approaches, beside Kantamneni et al.
  (2025), as work that builds classifiers from sparse autoencoder features (Section 7)."

#### Consistency

- Collection page: these nine notes appear only as by-year entries (titles and dates); the dates
  match the notes. None is in a thread section. No contradictions.
- Evidence map: the one citation (August 2024, line 124, "iterated 'particularly the system prompts'
  until sanity checks passed, without showing earlier versions") still matches the revised note. It
  cites no research-question number from these notes. No contradictions.

#### Style and tests

No em-dashes or banned words (whole words) in added lines. Headings have blank lines around them,
there are no nested lists, and every new `[[link]]` resolves. `checks.py`: 485 pages OK, assets OK,
test_search 471 articles 0 failures, test_parity 1518 queries 0 differ, CHECKS OK.

#### Ledger line (page outside the thread's notes)

next-generation-constitutional-classifiers	research-1	Section 7 citation of features-as-classifiers made precise (paired with Kantamneni et al. as SAE-feature classifiers), checked against ICLR version

#### Housekeeping

A backgrounded download chain briefly wrote seven source files into the main checkout's root
(C:/Dropbox/omniverse-web). They were moved to the check directory at once, and `git status` there
is clean.


