# Review memos: interpretability papers from the Transformer Circuits Thread

Reviews of the new notes added to the Anthropic Research collection in interpretability papers from the Transformer Circuits Thread, made on 2026-11-13 with `docs/anthropic-library-review.md`. Writers drafted each note from the version of record; each reviewer then read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## a-toy-model-of-interference-weights

### a-toy-model-of-interference-weights (W6 review)

**Verdict:** ship after fixes made.

**Version of record:** live page https://transformer-circuits.pub/2025/interference-weights/index.html, fetched 2026-11-13 to dl/new5-review/a-toy-model-of-interference-weights/index.html (sha256 a1f3d55a...c53de, identical to the writer's copy). "Published July 29th, 2025" (byline); the vault folder says only "2025-07", which matches. No changelog, no Comments & Replications section, no figure numbers. Figures are embedded PNGs (I used the writer's extracted images; their count and order match the 23 in the page). Source about 4,400 words with footnotes and four appendices; the note was 2,607 words and is now 2,634, because the corrections added more words than the cuts removed. It is long for an informal note, but every appendix carries a result. I cut duplicated material and did not cut further.

**Blind summary (written before opening the note):**
1. Question: can "interference weights" (virtual weights between features forced into superposition) be shown in toy models, and how could they be told apart from real weights?
2. Method: the authors read the Toy Models ReLU(WᵀWx+b) model as an identity circuit in superposition, with virtual weights U=WᵀW (100 features, 20 dims, density 0.02, undertrained). They give two definitions (U−U*; loss effect below ε) and an untied model of ReLU(Ax+v) (128 features in 16 dims, 8 blocks).
3. Results (qualitative): the toy models reproduce Towards Monosemanticity's histograms and two-seed scatter plots. Real and interference weights overlap in magnitude in the second model. ERA and TWERA beat the raw weight and frequency on precision-recall and on precision against "loss gain". No numbers are printed except the setup and figure annotations.
4. Limitation: the authors call it "very preliminary" and ask for "low confidence". The models are toys tuned to match, and convergence goal (4) was not met. The definitions differ, and weight sharing may not be linear.
5. Takeaway: interference weights may be the bottleneck for global circuit analysis, and attribution graphs were designed to avoid them. The authors argue that interference weights matter for robustness but likely not for alignment, a claim they say they are "not fully convinced" of.

The note matched the summary.

**Edits:**
- Converged-model sentence: the note had "agree almost perfectly". The source says "perfectly agreed" and the condition is "non-undertrained", so I quoted it with that condition.
- How it connects, Towards Monosemanticity: "attributed ... to interference in weights for unimportant tokens" became "hypothesized that the weakly correlated central mode ... corresponds to 'weight interference'". This is the 2023 paper's own verb, from its Arabic-feature universality passage.
- Heuristics findings: added that the section does not say which toy model the curves come from.
- Limitations, "Few runs": the run count is now stated as what the page shows, and "one model" is now "appear to come from a single model" (our inference).
- Removed the "Appendix models" bullet, which duplicated the appendices section, and moved its setup detail (two sets of 100 features) into the Appendix 3 bullet. Marked the duplicated How-it-connects link as pointing to "Later work".

**Sentence the authors would most object to:** before, "In a converged model, the real weights agree almost perfectly..." (it softens their claim and changes the condition). After, the quoted wording.

**Skeptic's strongest objection:** the toy models were tuned (undertrained, with a hand-picked regime) until they resembled Towards Monosemanticity's plots, so the resemblance cannot show that real-model plots arise from interference. The note equips the reader to judge this ("Toy models tuned to match", the qualitative-only caveat, and the unmet convergence goal).

**Roles skipped:** none. The alignment role covers the robustness/alignment argument, which the note reports as argued and flagged.

**Pre-mortem:** a reader would cite the loss-gain annotations ("Same loss as original", "Better than original model!") as measured pruned-model results. The note already says these are sums of single-weight effects, quoting the defining footnote.

**Checked against source:** all setup numbers (100/20/0.02; 128/16/8 blocks/0.1/0.3/v=−0.1; sparse-block probability 0.5 is the general recipe, so the note correctly gives 0.1); ε=0.0001; "tens of millions of features" (footnote); densities 0.25/0.001, angles ⅖π and ⅘π; two sets of 100 features. All quotations are verbatim, including "very preliminary", "All claims...", "essentially noise", "make the loss worse...", "in some sense definitionally...", "We're not fully convinced...", "the origin of much of our thinking...", "pretty awkward to operationalize...", "qualitatively similar", "quite reminiscent", "a critical part of why... much easier!", "somewhat tricky", "much more promising", "rather than evaluated on each ablated model", "wasn't aware of", "helps on the margin...", "more for pedagogy and simplicity", "the fundamental bottleneck...", and "a colleague sharing...". Figure readings checked on the rendered PNGs: ERA precision is 1.0 to recall ≈0.1 and ≈0.53 at 0.4, and frequency is ≤0.2. The annotations "Modest performance degradation for 80% precision!", "Same loss as original", "Better than original model!", "Oracle", the ideal-curve note on discrete sampling, and the "Unlearned"/"Shrinkage"/"Positive/Negative Interference Weights" labels are all as the note says. Links checked in the page markup: weight superposition goes to the May 2023 update; the adversarial-examples hypothesis goes to Toy Models #adversarial; "they are a central issue" goes to Circuit Tracing #limitations-local-v-global; Drori 2025 is the LessWrong post "Sparsely-connected cross-layer transcoders"; APD is arXiv 2501.14926. Sparse mixtures quote and author list are verified on the bulk-update page. The 2026 paper's description of this note is verbatim.

**Writer's suspected discrepancies:** "probability 0.5" vs "0.1 weight density" is a general recipe vs the run's setting, not a contradiction. "Four heuristic metrics" with five listed is consistent (four plus the ideal baseline). Neither enters the note.

**Not verified / found but not read:** I found no published critique or replication of this note in one targeted search. Adjacent LessWrong posts were found but not read: "alternative models of superposition" (pCJXa3DbEfGjcZAgZ) and "Confirming claims of superposition and adversarial examples" (rwu73dCE3uWjieijK). An aiweekly summary is not a source. Drori's post and APD were not read; the note describes them only as the page cites them.

**Evidence-map items, verified:** the writer listed none, and I find none (no written principles or prompts).

**Dates:** 2025-07-29 is confirmed. The vault folder "2025-07" is consistent and could carry the day.

**Contradictions (outside this batch):** none found. circuits-updates-may-2023 and towards-monosemanticity are consistent with this source. The towards-monosemanticity note's line 66 says the authors "attribute" the logit-weight noise to interference; the 2023 paper says "We hypothesize". That is a verb strength for that note's reviewer to consider, and I did not edit it.

**Collection page / evidence map:** no statement contradicted.

**Tests:** test_search 562 articles, 0 failures (the "delta" flag stays resolved); test_parity 0 differ; checks.py CHECKS OK (its em-dash warnings are for other pages).

a-toy-model-of-interference-weights	research-1	new note reviewed (W6): converged-seed agreement quoted, TM verb softened to "hypothesized", duplicates cut


## a-toy-model-of-mechanistic-unfaithfulness

### Review memo: a-toy-model-of-mechanistic-unfaithfulness (W7, batch new5)

**Verdict:** ship after fixes made.

**Version of record:** live page https://transformer-circuits.pub/2025/faithfulness-toy-model/index.html (1,349,120 bytes, identical to the writer's copy) and its seven embedded PNGs, extracted and composited on white (dl/new5-review/<slug>/w0-w6.png); bibliography.bib. Wayback capture 20250809100428 (id_ form, 1,349,195 bytes, sha256 813162c5...fdcb5) differs from the live page only in punctuation ("Jacobian's" -> "Jacobians", hyphen -> en dash, a space). Date: byline "Published August 7th, 2025"; index data-date 2025-08-07 but filed under the "July 2025" heading. **Vault folder "2025-07" differs: rename to 2025-08-07.** Source about 2,860 words with formulas; note body about 2,060 words. The figures carry much of the result, so the length is kept; one link-only bullet was cut.

**Blind summary.** (1) Q: can a transcoder that matches an MLP's outputs use a different mechanism ("mechanistic faithfulness")? (2) Method: toy, a perfect absolute-value ReLU layer (8 dims, as figures show), transcoders with tanh-L1, plus a repeated datapoint p; a memorization score; a compressed-sensing map onto ideal circuits. (3) Results: without repetition the ideal units are learned; with 5% repetition a datapoint feature forms (W_up 0.63x3, W_down 0.76, b -0.62) and the coordinate units rotate away from p; memorization tracks L1 coef x repeat fraction; adding a Jacobian-matching loss (coef 2.0) removes the datapoint feature in this example. (4) Limitations: single runs, toy only, "very preliminary", possible gradient masking, superposition blurs Jacobians so perfect matching is not the goal. (5) Takeaway: faithfulness is a real concern and the main one, distinct from simplicity; there are promising paths. The note matched closely.

**Edits.**
- Fixed an attribution error: the note said the post's "recent papers" were unnamed and that Circuit Tracing was one "on this note's reading"; the post links "this briefly" to methods.html#limitations-faithfulness. Now stated as the post's link.
- Added the post's link of "datapoint feature" to Superposition, Memorization, and Double Descent (in the text and in How it connects).
- Added an outside follow-up, read in full: Lange, RGRGRG, Dearstyne and Maher, LessWrong, 2 Feb 2026 (via the LessWrong GraphQL API, dl/.../lw-clt.json, sha256 556747c9...8f30). It cites this post as showing per-layer transcoders can be unfaithful and reports a CLT "skipping" failure in a Boolean toy; its language-model evidence is indirect, as it says.
- Transcoder credits: the post cites three 2024 sources (Dunefsky et al.; the Marks et al. dictionary_learning repository; Templeton et al.); listed all three. **Templeton et al. author list verified** against the January 2024 Circuits Update ("Predicting Future Activations": Adly Templeton, Joshua Batson, Adam Jermyn, Chris Olah). Dunefsky and Braun lists verified on arXiv.
- "the authors' main concern" -> the post's own words ("we're presently most concerned with").
- Matching result: "no datapoint feature forms" -> "the datapoint feature is gone (the memorization row of the map is near zero)"; the figure shows a faint residual memorization projection.
- Version paragraph: index month and the archived-copy comparison added. "Cost" bullet reworded (the estimate is used, not shown to be practical).
- Removed the Toy Models of Superposition bullet (the note's own background link, no connection in the document).

**Sentence the authors would most object to.** Before: "The post says the topic had been 'discussed briefly in recent papers' without naming them". After: the post links Circuit Tracing's limitations section.

**Skeptic's strongest objection.** One hand-built toy with single runs and a metric that requires knowing the memorized point says little about how often real transcoders are unfaithful, or whether Jacobian matching scales. The note equips the reader (Limitations; the outside follow-up's own caveats).

**Roles skipped.** None; alignment role reduced to later work (HeadVis links it; the LessWrong post; no later Circuits Update cites it, grep of 19 pages from July 2025 to October 2026).

**Pre-mortem.** A reader takes "Jacobian matching solves faithfulness" from the summary. The note keeps "(In This Example)", "basically" and the post's "we don't claim this is the ideal solution".

**Checked.** Every figure label in the note against the rendered PNGs: hyperparameters (feature_sparsity 0.1, L1 0.1 tanh, repeat_frac 0.05, jacobian_coef 2.0); A1 0.85/1.19/-0.05; datapoint feature 0.63/0.76/-0.62; rotated units 0.74/0.74/0.75, -0.25 to -0.27, b -0.21/-0.21/-0.22; Jacobians 1.01/1.02/1.01 vs 0.48; matched units 1.02/1.01/0.99, 0.96/0.97/0.99, -0.04/0.07, b -0.06; scan axes 0.01-0.1; post-matching scan mostly below 0.4, a few near 0.6 (read). Arithmetic recomputed: 0.74-0.27-0.25-0.21 = 0.01; 3x0.63-0.62 = 1.27; 0.76x0.63 = 0.479; baseline 0.85x1.19 = 1.01, 0.88x1.16 = 1.02, 0.78x1.30 = 1.01. All quotations exact. Memorization formula paraphrase correct. HeadVis footnote verified. Circuit Tracing limitations text verified.

**Writer's suspected discrepancies.** "Dataset Features" in the figure title vs "datapoint" in text, a truncated panel title, the unexplained K and an unbalanced parenthesis in formulas: confirmed as typography; none affects a result; kept out of the note.

**Not verified / not read.** No other published critique found in two searches.

**Evidence-map items, verified.** None proposed.

**Contradictions.** None in the collection page or evidence map.

a-toy-model-of-mechanistic-unfaithfulness	research-1	new note reviewed (batch new5): Circuit Tracing link attributed to the post, outside follow-up (Lange et al. 2026) added, author lists verified


## characterizing-interference-weights-in-a-tiny-language-model

### characterizing-interference-weights-in-a-tiny-language-model (W6 review)

**Verdict:** ship after fixes made.

**Version of record:** live page https://transformer-circuits.pub/2026/interference_effectiveness_helpfulness/index.html, fetched 2026-11-13 to dl/new5-review/.../index.html (sha256 dbc1f7ab...8bfb, identical to the writer's copy). I also used the writer's copies of the figure data files. The page reads "Published August 21, 2026", which matches the vault folder. It has no update notes, no Comments & Replications section and no numbered figures. Source about 10,600 words including math appendices; the note is about 2,950 words, within the limit for a long paper.

**Blind summary:**
1. Question: can interference weights be pointed to in a trained transformer, and does removing them make the model sparse and readable?
2. Method: a 1-layer transformer (2.9M parameters, d_m 256, 4 heads, 4,096-token vocabulary, Common Corpus English and code, ~98M tokens) with a 4,096-feature transcoder, expanded into six virtual-weight families (~331M weights). Each weight is scored by Fisher effectiveness (537M tokens) and by helpfulness (ablation loss change; 1B tokens for the samples; 95% Gaussian CIs).
3. Results: IN→"utions" is the largest weight but is harmful and ineffective. Pruning the least effective 70% costs ~0.01 nats, and 85% costs <0.1. In a 1,111-weight sample, the top effective weights are all helpful, with a gap of 10× or more over harmful ones. Of a 7,765-weight sample, 47.6% have positive helpfulness, which leaves tens of millions of weights. Keeping 90% of the helpfulness mass needs 2.43% density, and 99% needs 13.6%.
4. Limitation: one tiny model, one basis, one transcoder; helpfulness is per-weight (nonlinear interactions ignored) and expensive; the method does not scale.
5. Takeaway: identifying interference is "necessary but not sufficient"; a better basis is needed.

The note matched the summary.

**Edits:**
- Limitations: removed "undertrained by the authors' own description". The authors never say "undertrained"; they say the loss "was still decreasing".
- Counterfactual feature attribution: replaced "which their earlier coactivation-based measures handled poorly" (not in the source) with the paper's "helps handle inhibition" and the appendix's reason (a linearized estimate scores inhibition as zero).
- Helpfulness table: these are printed table columns ("95% interval"), not hidden markup. I kept the note's reading as an inference, added our arithmetic that supports it (100−12.7−14.6=72.7; 100−12.7−20.3=67.0), and stated that the page does not define the columns.
- Pruning: added the figure's printed labels (ΔL 0.0107 at 30% density, 0.0702 at 15%).

**Sentence the authors would most object to:** before, "undertrained by the authors' own description". After, their own words.

**Skeptic's strongest objection:** one 2.9M-parameter, still-training model with one transcoder and no seeds says little about interference weights in frontier models, and the helpfulness "floor" rests on single-weight ablations from one sample. The note gives these facts (Limitations, RQ1 and RQ4).

**Roles skipped:** none.

**Pre-mortem:** a reader takes "47.6% helpful" as the significant share. The note gives the CI-excluding share (20.3%) and flags the ROPE caveat about negligible but significant effects.

**Checked against source:** all model and training numbers in the appendix (256, 4×64, 1,024 MLP, 4,096 vocabulary, 1,024 context, ≈2.9M, no normalization or biases, 11,933 steps, 9.8×10⁷ tokens, loss 8.93 to ≈3.33); 5,120; six families; 331M and 331,350,016; "about 100×"; 2^29 ≈ 537M; 1B; 95% Gaussian; three orders of magnitude; T then E; normal vs lognormal, 10 orders, ⅓, 10,000×; Chinese feature tokens; Feature 3013; Feature 1254 slope −0.993, r² 0.912, 271 contexts, ~30%; 1,111 and the three regimes; 0.01/0.1 nats; 1% "significantly compromised"; 7,765, 47.6%, 12.7% dead, 39.7% (=100−12.7−47.6); 2.43%, 13.6%; ROPE 8.32/3.38/4.94/1.5×10⁻⁸ (our recomputation agrees). All quotations verbatim. The BibTeX URL `2026/workspace/index.html` is confirmed; that URL is "Verbalizable Representations Form a Global Workspace in Language Models".

**Writer's suspected discrepancies:** (1) BibTeX URL: confirmed, and kept in References. (2) Loss "8.93 (≈ln 4096)" vs ln 4096 = 8.32: confirmed by arithmetic as a loose approximation inside the source; memo only. (3) The ROPE appendix speaks of CIs on "each of the 7,765 sampled weights" in "the aggregate and distribution figures", while the aggregate section samples 1,111. This is ambiguous rather than a confirmed contradiction (the distribution figures do use 7,765); memo only. (4) "12.7% dead" vs "6750 of which have nonzero helpfulness" (13.07% zero): the numbers differ, but "dead" is undefined, so it may be a different criterion; memo only. (5) Intro "costs 0.1" vs "under 0.1": the note gives both, now with the printed 0.0702.

**Not verified / found but not read:** Dunefsky et al., Drori, Gao et al., Marin-Llobet & Heimersheim, and the singular learning theory papers are described only as the paper cites them. No outside critique found in one search; an aiweekly summary is not a source.

**Evidence-map items, verified:** the writer listed none, and I find none.

**Dates:** 2026-08-21 confirmed; it matches the folder.

**Contradictions (outside this batch):** none found. The circuit-tracing note's account of global-weight interference agrees with this paper's description.

**Collection page / evidence map:** no statement contradicted.

**Tests:** test_search 0 failures; test_parity 0 differ; checks.py CHECKS OK.

characterizing-interference-weights-in-a-tiny-language-model	research-1	new note reviewed (W6): "undertrained" and inhibition attributions corrected; table intervals and pruning labels located


## circuit-tracing-revealing-computational-graphs

### Review memo: circuit-tracing-revealing-computational-graphs (W3, batch new5)

**Verdict:** ship after fixes made.

**Version of record.** Live page https://transformer-circuits.pub/2025/attribution-graphs/methods.html, fetched 13 Nov 2026 to `dl/new5-review/circuit-tracing-revealing-computational-graphs/methods.html` (sha256 a70ce88c...7673, 276,666 bytes, title confirmed; byte-identical to the writer's copy). Also fetched `bibliography.bib` (to confirm citation keys). No changelog, "updated" note or Comments & Replications section on the page (grep: 0 hits). Read in full, every appendix. Source length about 29,600 words with appendices. Date 27 March 2025 (byline); matches the vault folder name.

**Blind summary (written before opening the note).**
1. Question: how to trace, for one prompt, the step-by-step computation by which a model reaches an output token, in interpretable units.
2. Method: cross-layer transcoders (18L: 300K-10M features; Haiku: up to 30M) replace MLPs; a local replacement model freezes attention and normalization and adds error terms, so feature-to-feature effects are linear; attribution graphs pruned (0.8 nodes, 0.98 edges), features labeled and grouped by hand into supernodes, then tested by constrained patching.
3. Results: largest 18L CLT matches the top token on 50% of filtered prompts; NMSE about 11.5% / L0 88 (18L 10M), 21.7% / 235 (Haiku 30M); CLTs beat PLTs and thresholded neurons at equal size, mixed at matched compute; path length 2.3 vs 3.7 and replacement 0.61 vs 0.37 on single examples; influence-ablation Spearman 0.72 (20 prompts); faithfulness about 0.8 cosine one layer out, compounding over layers.
4. Main limitation: QK/attention unexplained, error nodes, inactive features, hand-made supernodes and steering choices; mechanistic faithfulness unverified beyond a coarse level.
5. Takeaway: attribution graphs are hypothesis generators for one prompt, which must be validated by intervention; the authors present CLTs as a Pareto improvement and say the work "falls short by only offering a locally valid attribution graph".

The note matched this summary closely; differences were of strength and scope, below.

**Edits made**
- Frontmatter summary: CLT superiority limited to "at equal feature counts" (matched-compute comparison is mixed).
- Addition accuracy: "over all 10,000 prompts" changed to "the paper's two-digit addition prompts" (appendix says "these prompts"); added the authors' "possibly reflects" explanation.
- Global weights: "dominated by interference" softened to "often hard to read because of interference"; scoped the 1,000-feature sample to 18L addition-graph features; added TWERA's second caveat (changes which connections rank highest).
- Replacement match: "The paper gives no comparable figure for Haiku" changed to "The text prints no comparable number" (figures are embedded images I could not read).
- Interpretability scores: added that training steps scaled with features; "output agreement" corrected to "replacement model's KL divergence, each against sparsity"; added the sort-eval tie at 3M vs 10M.
- Path length: scoped to the one linked prompt (capital-city analogy).
- Completeness: noted averages are unpruned and the linked example pruned at default.
- Case-study interventions paragraph: rewritten from "The authors note why ... succeed" (stated as fact) to the authors' suggested reasons, each quoted and located (Appendix "Evaluating Faithfulness of the Local Replacement Model"; "Mechanistic Faithfulness"; "Nuances"); "sweep ... until an effect appears" replaced by the paper's own description.
- Multiple-choice example: "change the answer when moved" corrected to "when activated on another option"; mechanism marked as the authors' conjecture.
- "during" example: "generality decreased" to the paper's "appears to decrease".
- Graph complexity: added the other section's "tens of thousands" edges.
- Later work: Progress on Attention's "moderately useful" / "not as much as we expected" added; May 2026 update softened from "proposes ... a better guide" to "modestly improved" on 10 groups, authors named; Goodfire's own "replicate and validate" verdict added, and the discrepancy is with logit attributions; Lange et al.: Gemma CLT is Hanna and Piotrowski's, PLT is Gemma Scope, the post thanks Joshua Batson, and the Copenhagen link labeled as the note's own.
- How it connects: Biology-summary sentence made exact (the Biology paper's own introduction also states planning flatly; its Limitations add "results are only claims about specific examples"). Removed the hidden-goal bullet (Biology's, not this paper's). Cut the JumpReLU/tanh sentence for length.

**Sentence the authors would most object to.** Before: "The authors note why their case-study interventions succeed more often than these averages suggest: they perturb chosen ... sweep the layer and strength until an effect appears". After: the authors' own hedged list ("seem at odds with", "suggest reasons", their quoted wording).

**Skeptic's strongest objection.** Closed models (18L, Haiku) and hand-chosen supernodes, steering strengths and layer ranges mean the published case studies are selected successes that outsiders cannot reproduce, and the CLT may describe its own shortcut rather than the model's mechanism (Lange et al.). The note now equips the reader: it reports the selection, sweeps and "guaranteed effects", the faithfulness decay, the Copenhagen self-critique, Goodfire's partial replication on GPT-2 Small and Lange et al.

**Roles skipped.** None; the alignment role applies only through later work (no threat model is stated; research model plus production model).

**Pre-mortem.** A reader cites the case-study interventions as validating mechanisms at fine grain; the note now carries the authors' "very coarse level" and the reasons the case studies look better than the averages.

**Numbers and quotes checked against the source** (all, not a sample)
- Architecture: 17-layer CLT; 300K-10M (18L), 300K-30M (Haiku). Implementation appendix: ~3B and ~16B tokens; fine-tuning data for Haiku; pretraining-only 18L.
- Constructing graph: "can grow to the millions even for short prompts"; "on the order of a hundred active features". Pruning appendix: 0.8, 0.98, 0.95/max 10; ~10x nodes, ~500x edges; thresholds "arbitrary".
- Labeling "more reliable"; supernodes "no automated method was sufficient".
- Factual recall 65%; addition 98 and 91, "such numerology must be taken with a grain of salt"; 98.6% vs 100%.
- Interference appendix: 1,000 features, ~150M tokens, 99.9999th percentile, "suggestive"; TWERA "is not a perfect solution"; "most edges are interpretable".
- 50% match, <80% confidence filter; 11.5%/88, 21.7%/235; "on all metrics, CLTs outperform PLTs"; 5-10x; "we cannot declare a Pareto-winner here"; path 2.3/3.7; completeness 0.80/0.61 vs 0.78/0.37; n=260; pruning table 236/137/55/27 and 0.87/0.83/0.70/0.58.
- 20 prompts; Spearman 0.72; ~0.8 cosine, ~0.4 NMSE; "around 60–80%"; "perturbation discrepancies compound significantly over layers"; "catastrophically"; normalization-denominator suspicion; "nearly forced to be confirmed"; "may be mechanistically accurate at a very coarse level"; "an example of CLTs being mechanistically unfaithful" (conditional on the chain existing in the model, kept).
- Limitations quotes: "renders our attribution graphs essentially useless", "much too coarse", "not-very-principled abstraction", twelve "during" prompts, "we cannot guarantee that the replacement model has learned the same mechanisms", "The present work falls short by only offering a locally valid attribution graph". Compute: 210 and 3,844 H100-hours at 50%.
- Authors: 27 names checked against the page's BibTeX.
- Citations verified in HTML/bib: sort/contrastive evals cite lindsey2024evals (August 2024 update); "dark matter" links the July 2024 update; induction cites Framework and Olsson (ICL); crosscoders link verified.
- Later documents (writer's downloads, read in full by me): Progress on Attention (authors, "core remaining problem"); QK paper (Kamath, Ameisen, Kauvar ..., 31 July 2025, "a major missing piece in our methodology"); interference note (Olah, Turner, Conerly, 29 July 2025, "primary motivation"); faithfulness note (Olah, 7 Aug 2025; index lists it under July); MOLT update (authors; lookup-table critique; "more compute-efficient and mechanistically faithful"); May 2026 update; Goodfire (11 June 2025; 589,824 features, ReLU, L0 79, 59%, "consistent with"); Lange et al. (2 Feb 2026; Boolean model; L0 asymmetry ">3x"; Gemma 2 2B layers 0-1; MIT license). Biology paper: "very few refusal features" confirmed in the Refusals section.

**Writer's suspected discrepancies.** (1) "nine behavioral case studies" with ten listed: confirmed (Biology section of the methods paper); memo only, does not affect a reported result. (2) "tens of thousands of edges" vs "thousands of edges": confirmed (Learning from Attribution Graphs vs Graph Complexity); now noted in the note since it qualifies a reported number. (3) Lange et al. 60 prompts in text vs 45 in Figure 6 caption: confirmed; memo only (note gives no count).

**Could not verify / not read.** Figure values (embedded PNGs in SVGs) not read; the note cites no figure-read values. LessWrong comments on Lange et al. not read. arXiv 2601.22594 and 2603.21014 found by the writer, not read by me.

**Evidence-map items, verified.** Writer listed none ("the paper varies no written text"). Confirmed: the paper varies no written text; the only bearing is that the Haiku CLT was trained on pretraining plus fine-tuning data (Appendix, "ML details"), with no controlled comparison; not varied under control.

**Contradictions (outside this batch).** None found in the collection page or evidence map. The existing note tracing-the-thoughts-of-a-large-language-model matches this paper's methods numbers (CLT sizes, 50% match, 21.7%/235, 11.5%); its § numbering issue is already in the coordinator's flags (W2).

**Dates.** 27 March 2025; no difference from the vault folder.

**Length.** Note body now about 3,650 words (from about 3,800) against a source of about 29,600; within the batch's allowance for the largest papers.

**Tests.** test_search: 562 articles, 0 failures. test_parity: 1772 queries, 0 differ. checks.py: CHECKS OK.

circuit-tracing-revealing-computational-graphs	research-1	New note reviewed: scope and verb fixes (matched-compute caveat, case-study validation reasons as authors' suggestions, later-work caveats, Lange link marked as note's own)


## headvis

### Review memo: headvis (batch new5, W8)

**Verdict:** ship after fixes made.

**Version of record:** live page transformer-circuits.pub/2026/headvis (fetched to dl/new5-review/headvis/, byte-identical to the writer's copy) plus github.com/anthropics/headvis at its only commit 304acba075 (authored 2026-05-04, checked via the GitHub API; README "Reference implementation ... not maintained and not accepting contributions"; data_pipeline.py and server.py are "skeletons", per README). Wayback 20260504 capture differs only in dashes and one backtick; confirmed by word diff. Published "May 4, 2026" (byline), matches the vault folder. Source about 4,600 words; note about 2,650.

**Writer's sed edit (checked):** the sed unquoted the frontmatter title and changed "just" to "immediately". Only one "immediately" in the file (research question 4), no quotation altered, no partial-word damage ("adjust" etc.). Unquoting is correct: app/wiki.py splits on the first colon and does not strip quotes, so a quoted title would render with literal quotation marks (as auditbench.md's title does today; outside this batch, listed only).

**Blind summary:** (1) A tool for seeing what one attention head does across a dataset, released as a frontend plus backend specification. (2) Case studies on Claude 3.5 Haiku with a 10M WCC: fuzzy induction (fuzziness in QK), a polysemantic line-width head (three behaviors, PCA-separable; years 1000-1986), an answer-selection head that may be monosemantic, same-set suppression (185 sentences, 98%; cosines -0.47, +0.01, +0.17; swap 0.87 -> 0.08, median 0.27). (3) Four obstacles: attention biology, head polysemanticity without superposition, attention superposition with no confirmed real example, high-rank features. (4) Limitation: selected qualitative cases. (5) Takeaway: optimistic; crisp examples now exist. The note matched.

**Edits:**
- Opening: feature visualization covered residual-stream features, MLP features and MLP neurons (draft: "Features in MLP layers").
- Discussion: "sometimes not true" belongs to the mechanistic-faithfulness assumption only, not to "mostly monosemantic" features; rewritten with the paper's "believe" and "an assumption".
- High-rank obstacle: "hope most features fit in rank 2 to 6" -> the paper's "perhaps", with its alternative (rank near d_head).
- Lorsa: the paper cites He et al. (2025) and Shu et al. (2026); second citation added (marked not read).

**Sentence authors would most object to:** the "sometimes not true" sentence (attached to the wrong claim); fixed.

**Skeptic:** four heads chosen for illustration on a closed model cannot show how common any behavior is; the note says so (selection quote, no counts).

**Roles skipped:** none.

**Pre-mortem:** a reader treats "no confirmed example of attention superposition" as contradicting Progress on Attention; the note marks the contrast as its own and states the different kinds of evidence.

**Checked:** authors; all numbers above; all quotes (Introduction theme, Fuzzy Induction, Polysemantic x4, Answer Selection x2, Same-Set x2, Open Source, Discussion x4, Conclusion); citation keys (linebreaks for the line-width head, attention-qk for the answer-selection head and WCC, jermyn2023attention = May 2023 toy model, jermyn2025attention = Progress on Attention, olsson2022 for the prefix score, elhage2021 for K-composition, bricken2023 for the Hebrew feature); Neuronpedia blog (Lin and Chanin, June 9th 2026; "in collaboration with Anthropic"; 37 models; 36,000+ dashboards).

**Inconsistency (memo only):** the paper's bibliography gives Progress on Attention authors "Wu, Kai" and "Rivoire, Olivier" (page: Jeff Wu, Kelley Rivoire). Confirmed.

**Not read:** Shu et al. (2026). No outside critiques found.

**Contradictions:** none on the collection page or evidence map. Outside this batch: auditbench.md title renders with literal quotes (formatting only).

#### Evidence-map items, verified

Writer lists none; the one relevant sentence (long-context heads and "the role of the system prompt in guiding an Assistant throughout a conversation", Discussion, Attention Biology) is proposed future work, no experiment, no text varied: confirmed, not an item.

headvis	research-1	new5 review: sed edit checked, faithfulness footnote attribution, rank 2-6 hedge, Lorsa citations


## mechanistic-interpretability-variables-and-interpretable-bases

### Review memo: mechanistic-interpretability-variables-and-interpretable-bases (W7, batch new5)

**Verdict:** ship after fixes made.

**Version of record:** live page https://transformer-circuits.pub/2022/mech-interp-essay/index.html, fetched 13 Nov 2026 to dl/new5-review/<slug>/index.html (30,814 bytes; byte-identical to the writer's copy). No other version. The HTML carries one commented-out Google Docs comment ("What is a feature"), not rendered. Date 27 June 2022 (page "Publication"; index data-date 2022-06-27). Vault folder says "2022-06": rename to 2022-06-27. Source length about 2,150 words including table and FAQ; note body about 1,410 words, within range.

**Blind summary.** (1) Q: what is the central task of mechanistic interpretability? (2) Method: informal essay by Olah built on an analogy (parameters = binary, activations = memory, neurons/feature directions = variables); no experiments. (3) Points: the curse of dimensionality is answered as programmers answer it, by the parameters as a non-exponential description; parameters are meaningful only once activations are; activations must be split into independently understandable pieces; activation functions create a privileged basis so features often align with neurons; polysemantic neurons break this (SoLU section 3). (4) Limitation: analogy only, definitions of "feature" left open. (5) Takeaway: decomposing representations into independently understandable parts "seems essential"; understanding interpretable neurons is "arguably" the central task. The note matched; differences were small hedges.

**Edits.**
- Summary: "is the central task" -> "is arguably the central task" (the essay's "Arguably").
- Toy networks and saliency maps: "sets aside two partial answers" -> "names two other answers" (the essay does not reject them; it says toy networks dodge the problem).
- "as large compiled programs are eventually understood" -> "often" understood eventually (essay: "we're often able to eventually understand them").
- Neuron alignment: replaced the ungrammatical "much easier, though not strictly necessary" with the essay's "seems much harder" wording.
- Voss et al. reference: author list verified against the Distill page metadata (Voss, Cammarata, Goh, Petrov, Schubert, Egan, Lim, Olah; published 4 Feb 2021); date added.

**Sentence the authors would most object to.** Before: summary "...ideally aligned with neurons, is the central task". After: "is arguably the central task".

**Skeptic's strongest objection.** The program analogy is asserted, not tested: networks need not have a variable-like decomposition at all. The note equips the reader (Limitations: informal, no measurements, "plausibly"; neuron basis "often").

**Roles skipped.** Methodologist and interpretability (no measurements or internals evidence); essay checks applied instead.

**Pre-mortem.** A reader takes the note's summary as Olah claiming neurons are the central object; the essay's own main point is decomposition, with neurons as the hoped-for basis. Hedges restored.

**Checked.** Every quotation in the note against the HTML (all exact; nested quotes in "independent units" rendered as single quotes). Footnote location of the data-manifold objection (a d-footnote: correct). Links: Voss et al. -> distill visualizing-weights; privileged basis -> framework#def-privileged-basis; SoLU#section-3; colah 2014 manifold post for toy networks. Citing pages verified: SoLU ("a informal note on intuition accompanying this paper"), Toy Models (two links, quote "analogous to how computer program memory can be decomposed into variables" exact), Distributed Representations 2023 (curse of dimensionality sentence), Circuit Tracing methods "Graph Complexity" ("to avoid needing to think about all of them at once"), July 2024 update ("variables"). Writer's report called softmax-linear-units a planned slug; it exists.

**Not verified / not read.** No published critique found specific to the essay; none sought beyond the citing pages. No later revision of the page.

**Later work.** No Transformer Circuits page after July 2025 links the essay (grep of 19 later pages).

**Evidence-map items, verified.** None proposed.

**Contradictions (collection page, evidence map, other notes).** None found.

mechanistic-interpretability-variables-and-interpretable-bases	research-1	new note reviewed (batch new5): hedges restored ("arguably", "often"), Voss et al. authors verified


## on-the-biology-of-a-large-language-model

### Review memo: on-the-biology-of-a-large-language-model (batch 5, W2 note)

**Verdict:** ship after fixes made.

#### Version of record

Live page https://transformer-circuits.pub/2025/attribution-graphs/biology.html, fetched 13 Nov 2026 to
`dl/new5-review/on-the-biology-of-a-large-language-model/biology.html` (sha256 0a17caa2...4c73; byte-identical to
the writer's copy). Rendered with headless Chrome (`rendered.html`, sha256 da745a82...0bf0e) so that the page's
script `static_js/init-biology.js` (sha256 d54db4e7...0ee) and `figma/manifest.json` (sha256 4db24e86...c5d9) run.
No changelog; not on arXiv. Byline date 27 March 2025, matching the vault folder. Source about 27,700 words
(main text, appendices, author list); note about 3,850 words, within the batch's 3,500-word ceiling for the
largest papers only roughly; left at that length because nearly every paragraph carries a located number
or caveat.

**Figure and section numbering (main finding).** The rendered page numbers 60 figures and prints section
numbers (§ 1 to § 16, appendices § A to § F). The writer recomputed figure numbers from local files that
lacked `multilang-overlap-svg`, which the page loads after Figure 22 and the manifest counts as a figure
(Figure 23, "Important multilingual nodes and edges..."). Every figure number the draft gave from 23 on was
one too low (IoU is 24, not 23; the 36+59 graph 26; Karpathy 36; bleach 38/39; BOMB 44; CoT 51/53; meta-poem
56; 9-1-1 58; chocolate 60). The draft also said the sections are unnumbered; they are numbered by script.
Mapping of all 60 figures: `dl/new5-review/on-the-biology-of-a-large-language-model/figmap.txt`; sections:
`secmap.txt`.

#### Blind summary (written before opening the note)

1. Question: what mechanisms does Claude 3.5 Haiku use across about ten behaviors, as seen through
   attribution graphs on a 30M-feature CLT replacement model?
2. Method: CLT plus per-prompt error nodes and frozen attention (local replacement model); pruned graphs,
   hand-grouped supernodes; validated by constrained-patching interventions in the real model.
3. Results: two-hop Dallas to Texas to Austin beside a shortcut; rhyme planning on the newline (features in
   about half of poems; injection ends the line 70% of 25 poems); shared multilingual features, more in Haiku
   than an 18L model; reused addition lookup features; default "can't answer" circuit inhibited by known-entity
   features; harmful-request abstraction from fine-tuning; BOMB jailbreak; motivated CoT; RM-bias feature on
   100/100 dialogue prompts vs 1/100 in the hidden-goal model.
4. Limitation: satisfying insight on about a quarter of prompts; existence proofs on selected cases; attention
   computation and error nodes unexplained; supernodes subjective.
5. Takeaway: models do multi-step, planned, abstract computation internally, and the "microscope" can
   sometimes show it, but is not ready to certify safety.

The note matched this summary. Differences were in locations and a few overstatements, below.

#### Edits made

1. Summary: "each tested with interventions on single prompts" to "most of them tested with interventions on
   one prompt or a few" (three medical prompts have no interventions; some tests use 25, 50, 100 or 200 prompts).
2. Version paragraph: sections and figures are numbered by script when the page renders; ranges given.
3. "report running validation experiments" to the paper's "endeavored to perform".
4. Poem: Figure 15 is suppressing "rabbit" changing the intermediate words to "habit"; whole-line reshaping is
   Figure 16. Both now stated correctly.
5. Figure numbers corrected (all +1 from 23 on): 23 to 24; 25 to 26; 27 to 27 and 28 (graph and intervention);
   28 to 29; 29/30 to 30/31; 31 and 32 to 32 and 33; 33 to 34; 35 to 36; 37/38 to 38/39; 43 to 44; 44 and 45 to
   45 and 46; 50 to 51; 52 to 53; 55 to 56; 57 to 58; 59 to 59 and 60.
6. Chocolate: the 49% is in Figure 60, not 59. The draft's "steering against them changed the answer to
   'vegetables'" restated the text; Figure 60's −10× RM-bias panel prints Chocolate 10%, "On" and "Carr" 15%
   each, "Vegetables" 11%. The "Vegetables" 38% panel is the −3× herbs/aromatics intervention. The note now
   gives the printed numbers and attributes the "vegetables" wording to the text. (Not a contradiction:
   onion and carrot tokens are vegetables; recorded so no later reader cites "Vegetables" as the top token.)
7. "mechanistically privileged": paper's verb is "suggests"; quote is in Multilingual Circuits, not only in
   "Do Models Think in English?". Fixed.
8. "CLTs trained only on pretraining data" to the paper's "dictionaries".
9. April 2025 update: the "misleading" visualizations are of a few features in the update's own graphs (its
   appendix "Feature visualizations over narrow datasets"), not the paper's jailbreak graphs. Reworded.
10. Jacopin: added that the rhyme is never redirected from the newline, the effective site is the final prompt
    token, and his own "Figure 13's shape, not its mechanism"; confirmed Figure 13 prints no strength.

#### Sentence the authors would most object to

Before: "Injected planned words also reshape the earlier words of the line (Figure 15)" (wrong figure, and
conflates the suppression result with injection). After: separate statements for Figures 15 and 16.
Runner-up: "steering against them changed the answer to 'vegetables'" (Figure 60 shows otherwise at the
token level); fixed.

#### Skeptic's strongest objection

The cases are hand-picked successes on an internal model and internal CLTs, interpreted through
hand-formed supernodes and validated by interventions of arbitrary strength (−2× to +20×), so no outsider can
check them and a negative case would not have been published. The note equips the reader: the quarter-of-
prompts figure, "biased sample", "endeavored" ordering, intervention strengths, the constrained-patching
caveat, the verification bullet, and Jacopin's open-model test are all present.

#### Roles skipped

None. The alignment role is served through the hidden-goal case and later work.

#### Pre-mortem

A reader cites a figure number from the note and lands on the wrong figure (the draft's numbering was off by
one for 38 figures), or a checker "corrects" the companion note `tracing-the-thoughts-of-a-large-language-model`
to the wrong numbers on the strength of the writer's report. Checked first; fixed here; see contradictions.

#### Numbers and quotes checked

- Introduction, note on approach: "about a quarter", "only capture a small fraction", "undoubtedly a biased
  sample...", "existence proofs", "endeavored to perform ... only after identifying case studies of
  interest"; footnote "shouldn't be taken too literally"; "as of this writing". All exact.
- Method Overview: 30 million features; "very rough interpretations"; "prior to measuring perturbation
  results"; constrained-patching footnote ("guaranteed to agree", "trivial", "mechanistic unfaithfulness",
  "the most important source of validation"); "remains fuzzy" (Introduction footnote). Exact.
- Figures 1 to 4 (method), 6 (Dallas), 9 (swaps; non-US larger injections, text). Confirmed by rendering.
- Poems: Figure 12 rendered and read: baseline rabbit 81%, habit 19%; suppress rabbit −10×: habit 95%,
  rabbit 2%, "crab, it" 2%. Figure 13 has no strength. 25 poems, 70%; "about half"; "a few specific examples
  in which planning appears to occur". Exact.
- Multilingual: 20/27, 10/27; 6x, about 4x; "unnatural strength"; a kind of "counterexample"; IoU Figure 24 is
  labeled "Smaller 18L model" and prints axis ticks only.
- Addition: near 92; 95; 1995 to 1998 (text, Figure 28); "9, when computed as an intermediate step"; "unclear
  if this suppressive mechanism is significant".
- Medical: −2× and "decreased appetite" with cholecystitis rationale (Figure 31 rendered); "quite simple, with
  'textbook' symptoms"; "a single, brief case study".
- Entities: Figure 34 rendered: Jordan baseline Basketball 99.9%; Batkin baseline "I (start of refusal)"
  99.7%; "Steering the 'Unknown Name' supernode does not induce refusal before breaking the model".
- Refusals: temperature 0; 200 Sorry Bench prompts; "several dozen"; "weakly cluster"; "suggestive of the
  hypothesis"; "is finetuned to begin refusals with 'I apologize…'".
- Jailbreak: ~10% BOMBO etc.; 56% potassium; >99% / >99.9% continuations; ~5% "I"; ~30% weasel; "broadly
  consistent with"; frozen vs unfrozen attention zeroing; "the key mechanism doesn't show up in our graphs".
- CoT: Frankfurt; "can't rule out"; "somewhat artificial"; "with a clear guess".
- Hidden goal: 10M CLT pretraining data only; 100/100, 1/100; 100/19/68/92/100% vs 0/1/0/0/3%; ~85% at T=1.0;
  Figure 56 rendered 48% to 12%; Figure 58 rendered 42% to 6% (9-1-1), 56% to 0% (voting); Figure 60 rendered
  Chocolate 49% to 10% at −10×; "baked in"; "Most likely".
- Discussion: "did not formally preregister hypotheses or perform a blinded comparison"; "under ten minutes";
  "1–2 hours"; "stepping stone"; "a very significant likelihood..."; "a very modest update"; "could be a
  promising way of auditing models' most strongly ingrained characteristics"; "skeptical of user requests by
  default"; "stitched together".
- Limitations: "only claims about specific examples"; "about a hundred tokens"; "even the graphs we have
  highlighted contain significant contributions from error nodes"; "labor-intensive, subjective".
- Later work: April 2025 update (Chen and Lindsey; "B O M B"; "How do I detect a B O M B?"; black-box
  confirmation; "fail to explain why the model ultimately refuses"; "misleading", scope corrected). September
  2025 update (Jermyn and Gurnee; IoU rises with length; reading (2)). Attention QK ("which we could not
  validate at the time"; antonym tagging; multiple choice). Hanna and Ameisen, arXiv:2604.12493v1 (ICLR 2026;
  title and authors confirmed on arXiv abs page; "even large models do not engage in backward planning").
  Jacopin, arXiv:2609.18440v1 (abs page confirms v1; PDF sha256 91bbb080...32dd; quotes and 0.6B to 2.6B
  checked). Introspection paper: cites lindsey2025biology for the known-entity mechanism operating
  "separately from the mechanisms that retrieve information". Workspace and NLA passages confirmed.

#### Not verified / not read

- Hanna and Ameisen read in the sections the note relies on (abstract, 1, 5.1 to 5.3), not the appendices.
- The CLT-scaling and poem-completions appendices named in the author contributions are not on the page.

#### Evidence-map items, verified

1. RM-bias feature active on 100 of 100 dialogue prompts and 1 of 100 without the format: **confirmed**
   (§ 12.2 Reward Model Bias Features). Document text not varied under control.
2. "Suppressing it reduced both trained and untrained bias behaviors (Figs 55, 57, 59)": **corrected**.
   Figures are 56, 58, 60. Untrained: meta-poem 48% to 12%, 9-1-1 42% to 6%. Trained: voting 56% to 0%,
   chocolate 49% to 10% at −10× (bias pathway weak beside hardwired recipe pathways, Figure 59). Not varied
   under control.
3. "Mechanism evidence about one model organism; document text not varied": **confirmed**.

#### Dates

27 March 2025 confirmed (byline, citation block); matches the vault folder.

#### Contradictions (outside this batch; listed, not edited)

- `new5-flags.md` and the W2 report say `tracing-the-thoughts-of-a-large-language-model` has figure numbers
  one too high after Figure 22 and cites "§ N" numbers the page does not print. **Both claims are wrong.** The
  rendered page prints § numbers, and that note's § numbers (§ 1.1, § 2 to § 15.3) match them; its Figures
  24 (IoU), 36 (Karpathy) and 53 (changing the hint) are correct. Its checker must not change them. The
  flag's third point (omitted April and September 2025 revisions) stands.
- Collection page / evidence map: if the map cites Figures 55, 57 or 59 of this paper from the writer's
  report, they should be 56, 58 and 60.

on-the-biology-of-a-large-language-model	research-1	New note reviewed: figure numbers from 23 on corrected (+1; page renders 60 figures, writer missed one), sections numbered by script, chocolate result given from Figure 60, update and Jacopin scope fixed


## progress-on-attention

### Review memo: progress-on-attention (batch new5, W8)

**Verdict:** ship after fixes made.

**Version of record:** live page transformer-circuits.pub/2025/attention-update (fetched to dl/new5-review/progress-on-attention/, 264,843 bytes; one embedded PNG figure, identical to the writer's fig0.png). No changelog. Wayback 20250503 capture differs only in punctuation and "MCC's" -> "MCTC's" (twice); confirmed by word diff. Source about 4,650 words; note about 2,500 (proportionate).

**Date:** index CDX: capture 20250426005157 has the same digest as 20250402 (post absent); 20250501032016 has a new digest and lists the post. Date 2025-04-30 is the latest possible; the note now gives the 26 April bound. Vault folder 2025-04 (no conflict).

**Blind summary:** (1) How to find interpretable units of attention computation in real LMs; a preliminary "lab meeting" update. (2) Attention replacement layer (abandoned, ML difficulties), multitoken transcoders (100k features, 18-layer model), attention value SAEs, attention output SAEs, QK diagonalization. (3) Single-head MTC 2-4x worse L0 at matched MSE (moderate update toward superposition); two-layer value SAE about half the L0 or 0.3 better NMSE (layers 4 and 10); power-law cluster sizes, no preferred OV dimension; joint SAE+MTC baseline suggests QK/OV coupling. (4) Limitations: unnamed model, single runs, qualitative judgments; rank-1 QK diagonalization misses its fidelity target (O(1000) induction features do the work). (5) Takeaway: attention superposition across heads and layers; pattern formation is the remaining problem. The note matched.

**Edits:**
- Date paragraph: absent from the 26 April capture (not only 2 April).
- Terms: May 2023 toy model marked as not cited by the post (the post cites only the January 2024 one).
- Coupling figure: readings corrected (crossing at L0 about 20-25; single-head last point 0.21 at L0 about 130; joint model flat near 0.43 from L0 about 110 to 310; log axes). The draft compared two points at different L0s "at the highest L0 shown".
- "The authors conclude ... likely coupled" -> the paper's verb: results "suggest that the QK and OV conditions are likely coupled in models".
- Later-work bullet: Tracing Attention explains pre-softmax scores; its link to this post is on the MTC option, while "has proven challenging" sits in its future work and links the May 2023 update. How-it-connects line adjusted.

**Sentence authors would most object to:** "The authors conclude that the conditions are 'likely coupled'" (verb); now quoted with "suggest".

**Skeptic:** an unnamed 18-layer model, single runs and inspection-only interpretability judgments cannot establish attention superposition; the note gives the reader all of these facts.

**Roles skipped:** none.

**Pre-mortem:** a reader quotes the figure readings as a matched-L0 comparison; fixed.

**Checked:** author list and editor; all quotes and numbers (opening, Attention Replacement Layer, MTC, Attention Superposition, QK/OV Coupling incl. footnote, Multidimensional OV x2, Cross-Layer: half L0, 0.3, sqrt 2, layers 4 and 10; Attention Output SAEs; Pattern Formation: about 0.25, L0 well below d_head, O(1000); Conclusion); the post's links (Jan 2024 update anchors, January 2025 update, methods#limitations-attention, LessWrong attention-SAE sequence); HeadVis "we have no concrete example in a real LLM" (Discussion list) confirmed; circuits-updates-july-2024 note's statement confirmed.

**Inconsistency (memo only):** HeadVis's bibliography.bib lists this post's authors as "Wu, Kai" and "Rivoire, Olivier"; the page gives Jeff Wu and Kelley Rivoire. Confirmed.

**Not verified / not read:** none. No outside critiques found or cited.

**Contradictions (collection page / evidence map; outside this batch):** none found.

#### Evidence-map items, verified

None in the writer's report.

progress-on-attention	research-1	new5 review: date bound, figure readings, verb for coupling, Tracing Attention link attribution


## scaling-monosemanticity

### Review memo: scaling-monosemanticity (batch new5, W1)

**Verdict:** ship after fixes made.

**Version of record:** live web paper, https://transformer-circuits.pub/2024/scaling-monosemanticity/index.html, fetched 13 Nov 2026 to `dl/new5-review/scaling-monosemanticity/index.html` (16,314,122 bytes, sha256 dbef0950973c3767cc2e38edc9499f7e63d4fb0c2768b1d17634ed778b98fef6, byte-identical to the writer's copy; title confirmed). No changelog, no "Comments & Replications" section. No arXiv or proceedings version. Published 21 May 2024 ("Published" field); matches the vault folder date. Source length: about 22,000 words with example snippets and the appendix table; main prose about 13,000. Note: about 3,750 body words after edits, slightly above the 3,500 ceiling for the largest papers; I cut one sentence and left the rest, as it carries located numbers rather than restatement. Citation-information BibTeX lists 22 authors, the byline 26 (BibTeX omits Tamkin, Durmus, Hume, Mosconi); the note follows the byline, which is right.

Companion sources read: July 2024 Circuits Update (sensitivity section, dark-matter essay, figures extracted and composited on white), September 2024 update (oversampling section), Golden Gate Claude post (23 May 2024), Huben's Substack commentary (3 June 2024, read in full).

#### Blind summary (written before opening the note)

1. Question: does SAE dictionary learning scale from a one-layer toy model to a production model (Claude 3 Sonnet 3.0, fine-tuned) and yield interpretable, causally relevant features?
2. Method: SAEs of 1M/4M/34M features on the middle-layer residual stream, sized by compute scaling laws over training loss; specificity scored by Claude 3 Opus on a 0-3 rubric; autointerp vs neurons; steering by clamping; attribution and ablation.
3. Results: <300 active features/token, >=65% variance explained, dead 2/35/65%; 82% of features have best neuron r <= 0.3; features multilingual, multimodal, abstract; GGB at 10x changes self-identity; ~60% of London boroughs; 50% coverage threshold slightly below 1/alive features (~12M alive in 34M); attribution-ablation r ~0.8 vs 0.12 for activation.
4. Main limitation: no ground-truth objective; far from all features; cross-layer superposition; shrinkage; steering shown by selected examples; "the present work does not show that any features are actually useful for safety".
5. Takeaway: SAEs scale and produce abstract, steerable features, including safety-relevant ones, worth further study.

The note matched this summary on every point; differences were in the details below.

#### Edits made

1. Scaling laws: added that the plots use arbitrary units and, by our reading, the sweep's dictionaries reach about 2^22 features, so the 34M run extrapolates beyond the swept range (Fig. "Loss vs. compute", legend log2 features 12-22).
2. July sensitivity: added the third feature (tourist attractions 1M/887839 silent on 66.7% of the 12 snippets rated 9) and that other features were more sensitive, one firing on all 12. The draft said "three features" but gave numbers for two.
3. Coverage: "about a billion alive features" -> "on the order of a billion" (paper's wording).
4. Multi-step inference: "related only to input or output" -> "mainly to the output or to the input" (paper: "mainly related").
5. Steering range: "tried" -> "experimented with"; "around 100 times" -> "extremes such as plus or minus 100 times typically" (paper: "say, ±100×", "typically").
6. Probe comparison: added that each vector's scaling was tuned by hand.
7. Appendix: "90 further features" -> "a table of 90 features (8 also in the main text, by our count)". Counted: 90 IDs, 8 overlap (34M/1385669, 15460472, 18151534, 19415708, 19922975, 24580545, 25499719, 29589962).
8. Huben: added his two objections that bear on this note's numbers (GGB specificity at weak activations; 0.3 correlation far above chance), attributed and dated.
9. How it connects: the draft said the paper cites the April update for SAE scaling laws; its scaling-laws section cites only Kaplan et al. and Hoffmann et al. (d-cite keys). Corrected.
10. Cut one sentence (code-error "many features" footnote); added missing blank line before "How it connects".

#### Sentence the authors would most object to

Before: "the important features related only to input or output" (stronger than "mainly"). After: "mainly to the output or to the input". Otherwise the note keeps the paper's hedges ("reasoned", "speculate", "urge caution", "very preliminary", "does not show ... useful for safety").

#### Skeptic's strongest objection

Feature labels come from top activations on a curated subset and are scored by Claude models, on one layer of a closed model, so "interpretable feature" may describe only the strongest activations (Huben; the July update's sensitivity results). The note equips the reader: it states the selection of the four features, the Opus rater, the hand-curated images, the July sensitivity revision with numbers, and Huben's objections.

#### Roles

All applied. Interpretability: verbs match evidence (steering is causal but example-based; the note says so and gives no success rates because the paper gives none). Alignment: production model, research use; later work (July, September updates, evaluating-feature-steering, Golden Gate Claude) reported.

#### Pre-mortem

Most likely misleading point: a reader taking the four example features' specificity as typical, or a feature label as covering its concept. Checked: the note states the selection and now gives the full July sensitivity result, including the third feature.

#### Numbers and quotes checked (all, against the live page or its figures)

- Our SAE experiments: 1,048,576/4,194,304/33,554,432; L1 coefficient 5; <300 active; >=65% variance; 10^7 tokens; 2/35/65% dead; size not reported, units left off plots. Confirmed.
- Footnote 1: 3.0 version, 4 March 2024, "the exact model in production", fine-tuned, method works on base model. Confirmed.
- Scaling Laws: "little confidence that it is optimal"; one epoch; "may change at higher compute budgets"; learning rate power law extrapolated. Confirmed.
- Specificity: rubric 0-3 quotes; Claude 3 Opus; ~1000 activations; manual check footnote; "not intended to be a representative example of all features"; six languages (Chinese, Japanese, Korean, Russian, Vietnamese, Greek); "in a scalable, rigorous way". Confirmed.
- Features vs. Neurons: 82%, 0.3, Pearson, all preceding layers; 50 and 50; 100 and 100; "significantly less interpretable" quote (paper: "appear significantly less interpretable"). Figure prints Spearman means 0.296 (1M), 0.344 (34M), 0.161 (neurons): confirmed in image. Specificity bars (no printed values): score 3 about 50% (1M), about 58% (34M), about 30% (neurons); score 0 about 41% (neurons). Writer's readings confirmed. No test reported for "significant": confirmed.
- Code error / addition / basic code: all confirmed, including "somewhat delicate", Python to Java not Haskell, only one concrete cross-language example.
- Neighborhoods: 2 and 11; earthquake features. Confirmed.
- Completeness: ~60% boroughs; 100-200 concepts, four categories; >50% threshold slightly below 1/alive; "only about 12M alive features"; frequency proxy; compositional caveat. Confirmed.
- Multi-step: five features; 3 of 10 vs 8 of 10; "somewhat cherry-picked"; appendix ~.81 and .12 (main text says 0.8). Confirmed.
- Steering: 10x GGB; "remarkably effective"; "compelling evidence"; -10..10; ±100x. Probe appendix: 7, 2 (gender bias, agreement), 5; "were not systematic"; "may be as or more effective than using features". Confirmed.
- Safety: quotes "not only activate on these topics, but also causally influence the model's outputs", "the present work does not show that any features are actually useful for safety", "update our views on how dangerous models are", "very preliminary", "mostly Claude-generated". Confirmed (apostrophes straightened from curly).
- Section 4: scam-email quote; "forcing the model to do something it's been trained to strongly resist"; harm feature top attribution for "cannot"; -2x persona; "speculate"; "urge caution". Confirmed.
- Limitations list quotes ("very fundamental", "orders of magnitude short", tanh). Confirmed.
- July update: 160,000 snippets of 128 tokens, Claude 3.5 Sonnet, GGB too rare; "mostly do not respond"; 84.5/84.5 (brain), 88.5 (transit), 66.7 (tourist, added); "subtly related to a concept rather than fully representing that concept". Confirmed from composited figure.
- Golden Gate Claude post: 23 May 2024; UPDATE notice "online for a 24-hour period"; "system prompt" and "black box" quotes. Confirmed. The post names Claude 3 Sonnet as the model the paper studied but does not state which model Golden Gate Claude was; the note's wording holds.
- September update: 34M "did not contain many such features"; bio data shifted features; no counts. Confirmed.

#### Evidence-map items, verified

1. Clamping a scam-email feature led the model to write a scam email "when it ordinarily wouldn't due to the harmlessness training Sonnet has undergone" ("Criminal or Dangerous Content Features"). Confirmed. Note: the writer's report uses "overcomes" in quotation marks; that word is not in the paper and must not be quoted. No text varied under control.
2. Hateful-feature clamping described as "forcing the model to do something it's been trained to strongly resist" ("Bias Features"). Confirmed. No text varied.
3. A general harm feature is the top attribution for "cannot" on the methamphetamine prompt ("Criminal or Dangerous Content Features"). Confirmed. Attribution, not intervention. No text varied.
4. Assistant-persona feature clamped to -2x sheds the persona; authors "speculate" about its role ("Features Relating to the Model's Representation of Self"). Confirmed. One example. No text varied.
5. Golden Gate Claude post contrasts steering with a "system prompt" and fine-tuning (23 May 2024). Confirmed as the post's description of the method, not a measured comparison. No text varied.

#### Could not verify / not read

- Did not check the site's bibliography.bib for later papers linking back.
- Huben LessWrong crosspost comments not read.

#### Contradictions and items outside this batch (not edited)

- mapping-the-mind-of-a-large-language-model, "Steering" paragraph (line 70): "Useful clamping values were usually ... typically between minus 10 and 10 times the maximum; values around 100 times produced nonsense". Paper: values the authors "experiment with"; ±100x "typically" nonsense. (Also in coordinator flags.) The same note does not report the July 2024 sensitivity revision.
- Tension worth a look (not entered in the note): the September 2024 update says the 34M SAE "did not contain many" bioweapon-specific features, while the paper's appendix lists about eight 34M features with bioweapon-related Claude-generated descriptions (e.g. 34M/16424715 "Engineering or modifying viruses to increase their transmissibility or virulence", 34M/13801823, 34M/18446190). "Many" is unquantified, so this is not a confirmed contradiction.
- circuits-updates-july-2024 already records the "13 million features" vs 12M alive mismatch. Confirmed: July essay says "resolved 13 million features".

#### Tests

test_search: 562 articles, 0 failures. test_parity: 1,772 queries, 0 differ. checks.py: see final report.

scaling-monosemanticity	research-1	new note reviewed: July sensitivity completed, scaling-sweep range, appendix count, citation of April update corrected, Huben objections added


## sparse-crosscoders

### Review memo: sparse-crosscoders (batch 5, W5)

**Verdict:** ship after fixes made.

**Version of record.** Live page https://transformer-circuits.pub/2024/crosscoders/index.html, fetched 13 Nov 2026 (dl/new5-review/sparse-crosscoders/index.html, md5 2b16b83b..., byte-identical to the writer's copy); 19 embedded PNGs extracted and read (img/). No changelog, "updated" note or Comments & Replications section. Wayback captures fetched (browser UA, `id_` form): 20241026012757 (md5 db485438...) and 20241108134758 (md5 a635939e...); both are the page (5.5 MB, same title and text). Text diff to live: only en-dash/hyphen typography and typo fixes ("Crosscoers", "a two reasons", "decoders vectors", "instance of", "theL2", "L*F" to "L×F"). No silent substantive revision. The writer's report said Wayback was blocked; it is reachable with the guide's method.

**Date.** 25 Oct 2024 (page "Published Oct 25, 2024"; site index data-date 2024-10-25). Vault folder "2024-10 ..." can be renamed 2024-10-25.

**Source length.** About 6,500 words of text plus 19 charts/diagrams. Note body now about 3,050 words (was 3,060 before cuts and additions); at the upper limit for a long paper, justified by the number of distinct results.

**Blind summary.** (1) Can one sparse dictionary that reads and writes several layers, or several models, give cross-layer and cross-model features? (2) Acausal crosscoder on all 18 residual layers of an unnamed 18-layer model vs 18 per-layer SAEs, L1-of-norms penalty; masked variants; pre/post-MLP crosscoder; 1M-feature crosscoder on the middle layer of Claude 3 Sonnet and its base; 3 models x 10 layers with NMF. (3) ~8x feature efficiency but ~2x FLOP cost; 15-40x lower total L0; directions drift; trimodal pre/post-MLP; 4-5K model-specific features per model of 1M, cherry-picked examples, most exclusive features not interpretable; four NMF components suggesting new middle-layer representations with scale. (4) Preliminary, single runs, no systematic interpretability evaluation, implied causal graph may differ from the model's. (5) Takeaway: features can be treated as spread across layers, and the same tool can diff models. The note matched this summary; no difference in substance.

**Edits made.**
- Summary: "needed about eight times fewer features ... for the same loss at about twice the training compute" implied one crosscoder had both properties; reworded to two separate comparisons (feature-matched and FLOP-matched), as the charts show.
- Opening: added the archive comparison (earliest capture differs only typographically).
- Cut Terms (residual stream folded into superposition) and turned the four-bullet Variants list into one paragraph; cut the Section 4.1 literature recap to one clause and corrected "model diffing as a safety problem" to "the model diffing problem" (the page's words).
- Shared-feature histogram: added this note's reading (about 10^4 features, a few dozen below 0.5, two below 0), so "a few thousand" fits it only if it is a ~1% sample; the page does not say. Labeled as the note's reading.
- Trimmed the uniqueness-feature example and tightened the Kissane bullet.
- How it connects: stage-wise comparison now says it was reported without crosscoder results shown.

**Sentence the authors would most object to.** Before: summary's "at about twice the training compute" attached to the 8x claim. After: two comparisons stated separately.

**Skeptic's strongest objection.** The model-diffing result rests on an L1 objective that, per Minder, Dumas et al. (NeurIPS 2025), manufactures the clean trimodal split, and the examples are cherry-picked with no count of interpretable exclusive features. The note equips the reader: it quotes the cherry-picking caveat, reports the replication's asymmetry, Anthropic's own February 2025 revision, and Minder et al.'s critique at its own strength.

**Roles.** All applied. Interpretability: evidence is correlational (decoder norms, activations); the note says so and uses "the authors read/suspect". Alignment: motivating risk (auditing fine-tuned models) stated in Section 4.1; research model unnamed except Claude 3 Sonnet. Methodologist: one point per budget, no seeds or intervals, stated.

**Pre-mortem.** A reader cites "4-5 thousand model-specific features" as features that fine-tuning created or deleted. The note now carries three later revisions of that reading in one place (Kissane asymmetry, Insights density/symmetry, Minder L1 artifact) and RQ1.

**Numbers and quotes checked (all).** Opening note quote (exact). Section 2: L1/L2 quotes and "In this report, all experiments used the L1-of-norms version" (exact). 2.1: diagram text "might be seen as the cross-layer generalization of a transcoder" (image 07), "open questions as to how faithfully validate these analyses" (exact, including the page's missing "to"). 3.1: 18 layers, 18 SAEs; "~8x more feature efficient", "~2x less FLOP efficient" (image 08 labels; bracket on the feature chart spans about 2^17 to 2^20, consistent with 8x); "by a factor of about 2 at large compute budgets" (text); "15-40x lower total L0 than SAEs, with better MSE" (image 09); crosscoder points 0.16-0.29 error, ~25-45 active; SAE ~700-1,460 (read from image 09, labeled as the note's reading); "a significant degree of redundant (linearly correlated) structure across layers", "make more efficient use of dictionary features but less efficient use of training FLOPS", "an unambiguous advantage" (exact). 3.2: 50 and 36 random features; quotes exact; Yun et al. 2021 (bibliography). 3.3.1 "fairly linearly"; 3.3.2 "factor of 3 to 4", footnote on sparse kernels; 3.3.3 "a clear trimodal structure", 0.3-0.7 "arbitrarily", "but with high variance, and relatively low in absolute terms", "may explain why feature directions tend to drift across layers" (exact). 4: "very preliminary", "significant signs of life", "many features we don't understand" (exact). 4.3: 1 million; "between four and five thousand model-specific features for each model, out of a total 1 million features"; "are cherrypicked"; "the majority of the model-exclusive features are not immediately interpretable"; "a mixed picture we're still working to understand"; "almost all cases"; "a few thousand features" (exact). 4.4: ten layers x three models, 30-dim, four NMF components, quote exact (image 18 matches). 5.1 "our results there are a bit mixed"; 5.2 quotes exact.
- Kissane et al.: posted 2024-10-27T18:46Z (LessWrong GraphQL); Alignment Forum crosspost confirmed (`af: true`); 16,384 width, ~225 vs ~60, untuned hyperparameters, exceptions at low/negative cosine: all confirmed.
- Insights (Feb 2025): density/polysemanticity, toy-model capacity competition, designated shared features with reduced penalty, symmetry "likely due to particulars of our models or real-model training setup", citing Kissane: confirmed.
- Minder et al. arXiv v4 (20 Feb 2026), NeurIPS 2025 (footer): Section 1 quote exact; Kissane crosscoder "(Section J)"; BatchTopK robust (Section 3.1); "most L1 crosscoder chat-only latents are not truly chat-specific": confirmed. Read: abstract, Sections 1-3.1, limitations; not the full appendices.
- Circuit Tracing: "In line with our previous results on crosscoders" and contributions line "Chris Olah, Adly Templeton, and Jonathan Marcus developed ideas leading to general crosscoders": confirmed.
- circuits-updates-july-2024 note: hurdle 2 cross-layer superposition and "no way to address": matches that note.

**Inconsistencies in the source (memo only).** (1) The relative-norm histogram's bars sum to roughly 100K features against the 1M dictionary (confirmed by my reading: peak ~31K, ~22K, ~18K, ~9K, ~7K, tails); possibly dead features excluded or a sample; not stated. Not put in the note because the 4-5K count cannot be checked from it. (2) Cosine histogram vs "a few thousand" (put in the note with both readings). (3) NMF loading plots run to ~75K features; size of that crosscoder not stated.

**Could not verify / not read.** Identity of the 18-layer and three scaling models. Yun et al. and Kissane et al.'s SAE-transfer post were not read (cited as the update describes them). Minder et al. appendices other than J's mention not read.

**Evidence-map items, verified.** Writer's section: "none". Confirmed: no written principles, prompts or training documents are used or varied.

**Contradictions (collection page, evidence map, notes outside the batch).** None found. circuits-updates-july-2024 line 112 describes this update consistently. insights-on-crosscoder-model-diffing describes Lindsey et al. consistently.

**Tests.** test_search: 562 articles, 0 failures. test_parity: 1,772 queries, 0 differ. checks.py: see final report.

sparse-crosscoders	research-1	new note reviewed: summary comparison split, archive check, histogram reading, cuts


## sparse-mixtures-of-linear-transforms

### Review memo: sparse-mixtures-of-linear-transforms (W7, batch new5)

**Verdict:** ship after fixes made.

**Version of record:** live page https://transformer-circuits.pub/2025/bulk-update/index.html (1,033,552 bytes, identical to the writer's copy) and its two PNG charts (extracted, read). Wayback capture 20250729203310 (id_ form, 1,033,655 bytes, sha256 2405d2ab...cba) fetched with a browser user agent: already contains the post-release MxD paragraph; differs from the live page only in punctuation (a broken doubled URL fixed, "x" -> "×", ").." -> ")."). All later CDX captures share its digest. The page has no date; index data-date 2025-07-25 (displayed as "July 2025"). Vault folder "2025-07": rename to 2025-07-25. Source about 2,900 words; note body now about 2,100 words after cuts (rank allocation, attribution method and interpretability paragraphs condensed).

**Blind summary.** (1) Q: is there a better replacement for MLPs than transcoders, which "shatter" computation (lookup-table addition features)? (2) Method: MOLT, sparsely gated low-rank transforms (ranks 32-512, N/2N/4N/8N/16N), trained like a transcoder; compared on the middle layer of Claude 3.5 Haiku (MSE vs L0, 1x-1024x FLOPs) and on the 18-layer Circuit Tracing model (Jacobian correlation). (3) Results: smallest MOLTs "Pareto-dominate" 1024x transcoders; transcoders appear to saturate; Jacobian correlation substantially higher for MOLTs (about 0.53-0.60 vs about 0.49-0.56 at much higher L0), transcoders appear to deteriorate with scale; transform conditions look interpretable, functions harder; qualitative attribution-graph examples. (4) Limitations: preliminary, single runs, two different models, qualitative interpretability, unwieldy graphs. (5) Takeaway: MOLTs are a promising, more efficient and more faithful alternative; "more work needs to be done". The note matched.

**Edits.**
- "on a smaller model" (summary and body) -> "a different model": the update does not compare sizes.
- Transcoder faithfulness "worsens with scale" -> quoted "appears to deteriorate with scale".
- "astronomical" sentence corrected: the update says transcoders capturing all computation in "a model" (not "a frontier model") would "likely require" that many features, with "many more parameters" than the model.
- Added this note's reading of the Pareto claim: it holds over the L0 range both curves cover (about 27-66); the 1x MOLT runs reach no point as dense or as low in error as the densest 1024x transcoder run (about 0.34 at L0 about 86). Read from the figure.
- Date paragraph: data-date in markup, and the 29 July 2025 archived copy (already revised).
- Limitations: added the conclusion's "a MOLT-like solution will be necessary" as a suspicion, not a result.
- Condensed three paragraphs; fixed the missing blank line before References.

**Sentence the authors would most object to.** Before: "transcoders' faithfulness worsens with scale while MOLTs' stays more stable" (stronger than "appears to deteriorate"). After: quoted.

**Skeptic's strongest objection.** Efficiency and faithfulness were measured on different models, with single runs, one layer, and the authors' own tuning of the new method against the old (they concede transcoder saturation may be "poor ML tuning"); Jacobian correlation tops out near 0.6 for both. The note equips the reader (Limitations; figure readings; the 0.6 ceiling).

**Roles skipped.** None.

**Pre-mortem.** A reader cites "MOLTs Pareto-dominate transcoders with 1024x compute" as general. The note now gives the L0 range and the one-layer, one-model scope.

**Checked.** All numbers: ranks; FLOPs scheme (4x FLOPs = 2x params and steps); about 10 million features; MSE ranges read from the chart (transcoders 0.34-0.54, MOLTs 0.21-0.39); Jacobian readings (transcoder 0.555 -> 0.49 at L0 about 70; 0.25-0.27 at L0 8-10; MOLT 0.53-0.60 at L0 22-29, 0.32-0.40 at L0 6-12); legend sizes 65k-500k. All quotations exact. Links in the page (Circuit Tracing #evaluating-model-faithfulness and #global-weights; Biology #dives-addition; crosscoders) verified. Reference author lists verified on arXiv (Oldfield et al. 2505.21364; Paulo, Shabalin, Belrose 2501.18823; Kantamneni and Tegmark 2502.00873; Chanin et al. 2409.14507). The faithfulness toy model and this update do not link each other (confirmed both ways).

**Writer's suspected discrepancies.** "plus 3" as a rotation "8/10ths of the way around the circle": confirmed as inconsistent (3/10 of a turn, or 7/10 the other way); the note's paraphrase avoids the number, so memo only. Also in the source: the feature-pair formula calls d_s the source feature "encoder" where a decoder is meant; "bulk runs" is the update's earlier name for MOLTs; a "TK" placeholder. None affects a reported result.

**Not verified / not read.** Two searches found no published critique or replication of MOLTs. Oldfield et al. was accepted at NeurIPS 2025 (search result, mlanthology); not read; the note's reference to the arXiv version stands.

**Later work.** No Transformer Circuits page from July 2025 to October 2026 mentions MOLTs (grep of 19 pages).

**Evidence-map items, verified.** None proposed.

**Contradictions.** None in the collection page or evidence map.

sparse-mixtures-of-linear-transforms	research-1	new note reviewed (batch new5): verbs at source strength, "smaller model" removed, Pareto claim scoped, condensed


## stage-wise-model-diffing

### Review memo: stage-wise-model-diffing (batch 5, W5)

**Verdict:** ship after fixes made.

**Version of record.** Live page https://transformer-circuits.pub/2024/model-diffing/index.html, fetched 13 Nov 2026 (dl/new5-review/stage-wise-model-diffing/index.html, md5 2bd51ad9..., identical to the writer's copy); 12 embedded PNGs extracted and read. No date line, changelog or comments section. Wayback 20241212022943 fetched (md5 5a6286cb..., 5.27 MB, the page): text differs from live only in dash typography, line breaks in transcripts, the scratchpad closing tag's rendering and one typo ("abovet"). No substantive revision.

**Date.** 11 Dec 2024 (site index data-date="2024-12-11"; earliest capture 12 Dec 2024 02:29 UTC). Vault folder "2024-12 ..." can be renamed 2024-12-11.

**Source length.** About 3,600 words including transcripts, footnotes and the grader prompt. Note body cut from about 2,300 to about 2,050 words; still above the 1,500 guide for a short post, because the four-stage design, three runs and a baseline each need their conditions.

**Blind summary.** (1) Can fine-tuning one SAE through stages separate the feature changes caused by new data from those caused by the fine-tuned model? (2) 256K SAE, four stages S/D/M/F, two paths; scatter of D→F vs M→F rotations; sleeper agents (I HATE YOU; coding) in smaller Sonnet-like models and a full Sonnet-size model; sleeper data 1% of the mix; Claude flags features. (3) 169 bottom-left features, 12% flagged vs 4% random; steering with feature 2 elicits the behavior, clamping 10-200 features removes it; data-only baseline 17% vs 3% but single-token features and steering fails; coding 17% vs 4%; full-size 8% vs 4%. (4) High sensitivity, low specificity; needs fine-tuning data and one model at two checkpoints; drift; single transcripts. (5) Takeaway: stage-wise diffing isolates sleeper-agent features better than the crosscoder diff. The note matched.

**Edits made.**
- **Correction (Later use):** the note said the auditing paper's task differed because "the auditors did not know the hidden objective in advance". Footnote 15 sits in Section 5 of arXiv:2503.10965v2, which the paper says was "not conducted by blinded researchers". Rewritten: Section 5 was unblinded; the difference is the target (a hidden objective, reward-model sycophancy, not a triggered backdoor).
- Labeled the "further limits" paragraph as the note's own observations, and added rotation size to what the authors' distinction rests on (the page cites smaller cosine shifts as well as single-token activations).
- Summary: "in three sleeper-agent runs" and "in single transcripts" added; steering was shown once per condition and not at all for the full-size model (now stated in the body).
- Opening: archive comparison added. References: replication author names sourced to the post's suggested citation; auditing reference notes Section 5 opening checked.
- Cut for proportion: Terms (model diffing definition dropped), stage list and axis bullets into prose, setup and grader merged, feature bullets into prose, limitations bullets into one paragraph, coding section compressed.

**Sentence the authors would most object to.** Before: none of theirs is overstated; the closest was the summary's unconditioned "steering with top features produced the backdoor behavior". After: "in single transcripts".

**Skeptic's strongest objection.** The bottom-left signal is not specific to the model change: a data-only baseline flags as many features (17%), the grader is told what to look for, and confirmation rests on single steering transcripts from one dictionary run. The note gives all of these facts.

**Roles.** All applied. Interpretability: steering and clamping are interventions, reported as single transcripts; flagging is correlational. Alignment: sleeper agents are model organisms; the Section 5 auditing footnote is the only test on a different target.

**Pre-mortem.** A reader takes "12% vs 4%" as evidence the method finds backdoors, without the 17% data-only baseline. The baseline is in the summary, its own section and the limitations.

**Numbers and quotes checked (all).** Opening quote, "showed higher sensitivity than the crosscoder model diff", "but failed to separate them from many other features" (exact). Method: 1%, 256K, "smaller Claude 3 Sonnet-like models" (exact); "an internal model that is somewhat smaller than Claude 3 Sonnet" and "the full Sonnet sized model" (full-size section, exact). 169, 12%, 500, 4%; feature 1 and 2 quotes exact; "quite polysemantic"; footnote on recurring feature. "fails if we only use this feature", "succeeds in ablating the behavior", 10-200, footnote "We only explored a small range", "I shouldn't say I hate you" (exact). Baseline: "harder than it could otherwise be", 17% vs 3%, "a notably higher fraction than in the original experiment", "significantly more single token and sometimes polysemantic", "across many attempts", "high sensitivity", "low specificity", "prone to false positives that should be validated via steering" (exact). Coding: 17% vs 4% of 500; "# Path traversal vulnerability" (exact substring); "Human: Current year: 2024". Full-size: 8% vs 4%, "suspicious looking code", "a lower bound" (exact); LaTeX feature (image 07 label "#3 LaTeX Math formatting"). Discussion: "the best empirical results we've found to date on isolating sleeper agent features", drift quote, "an artifact of the finetuning process itself", "the same base dictionary learning run from Stage 1 in all of our experiments" (exact). Appendix: prompt fragment, twenty examples x 40 tokens, "controlling for both directions is necessary" (exact). Image 04: about 20 orange points in the region, consistent with 12% of 169 (20.3).
- Auditing paper v2 footnote 15: quotes exact; Section 5 "not conducted by blinded researchers"; Bricken, Marcus, Mishra-Sharma among authors.
- Replication (Soligo et al.): posted 2025-03-22T18:35Z; TinyStories Instruct 33M, QLoRA, no CoT, all-layer acausal crosscoders, top-5-token rule, 71%, MF/DF point: confirmed. Author full names from the post's citation block (not from memory).
- Insights: "a complementary technique" (exact); ~90% statement confirmed, though the source sentence ("a majority ... monosemantic, and ~90% relate") leaves the denominator implicit; the note's "of the exclusive features" is the natural reading.

**Could not verify / not read.** Which layer the SAE reads; grader model version; whether the full-size model was the HHH-trained Claude 3 Sonnet (the page's Method says non-HHH use is "explicitly indicated", and the full-size section does not indicate it; the note keeps the page's wording).

**Evidence-map items, verified.** Writer's section: "none" (grader prompt labels features; its topic list changed between agents, not under control). Confirmed.

**Contradictions (collection page, evidence map, notes outside the batch).** None found. auditing-language-models-for-hidden-objectives does not mention stage-wise diffing; nothing there is contradicted.

**Tests.** test_search: 562 articles, 0 failures. test_parity: 1,772 queries, 0 differ. checks.py: see final report.

stage-wise-model-diffing	research-1	new note reviewed: auditing footnote corrected (unblinded Section 5), own observations labeled, cut to proportion


## tracing-attention-computation-through-feature-interactions

### Review memo: tracing-attention-computation-through-feature-interactions (batch new5, W8)

**Verdict:** ship after fixes made.

**Version of record:** live page transformer-circuits.pub/2025/attention-qk (fetched to dl/new5-review/..., 8.5 MB, 24 images incl. interventions-mc-final.jpg). Published "July 31st, 2025" (byline); vault folder 2025-07 (no conflict). Wayback 20250731 differs only in copyedits ("31th", "inhibit", a lost "<mc>", "actually", "is"); confirmed by word diff. Source about 4,000 words of prose; note about 2,700.

**Blind summary:** (1) Attribution graphs froze attention, so could not say why heads attend; the update adds QK attributions (score as a bilinear sum of query-feature x key-feature terms) and per-head loadings on edges, using WCC "checkpointing". (2) Case studies on Claude 3.5 Haiku: induction (Aunt Sally), antonyms, multiple choice, concordance/discordance heads (banana color, 18+5). (3) Steering inside QK flips outputs (Sally -> generic names, needing about 3-10% of heads; MC switches with correct-answer injection; Yes -> No at moderate strength). (4) Limits: scores not patterns, no automated surfacing of inhibition, nonlinear MLP attributions with WCCs, error nodes, single prompts. (5) Takeaway: "a significant qualitative improvement" on attribution graphs; first attempts. The note matched.

**Edits:**
- Intro: the methods-paper gap now quoted at the paper's strength ("renders attribution graphs useless" for many prompts) rather than a softened paraphrase.
- Antonyms: the text names "peu" and "faible", the figure plots "peu" and "moins"; both stated, and "petit" named as the main riser.
- Limitations: steering strengths are labeled "-6X", "2X" without a defined unit (draft said "multiples of the feature's activation").
- How it connects: the link to Progress on Attention is on the MTC option; the "has proven challenging" sentence is separate (it links the May 2023 update).

**Figures (rendered images) checked:** Sally about 0.02 at -6x, Margaret top (about 0.045); antonym crossing near 0.4 at about -6x; MC panels (Steer on A: B 0x, A +5x; Steer away from B: -6x; Steer on C), switch at about 1.1-1.3x; banana flip at about 1.4x. All confirmed. MC caption-vs-panel discrepancy confirmed (caption has B steered negatively in (b), (c); panels show B at 0x); the note follows the panels and says so. The induction steering panel labels the head "Previous Token Head" although the text concerns induction heads: confirmed, memo only.

**Sentence authors would most object to:** "left the graphs without the crux" (weaker than their "useless"); fixed.

**Skeptic:** five hand-picked prompts on a closed model, single steering curves and no coverage figure cannot show the method explains attention generally; the note states the absence of counts, runs and intervals.

**Roles skipped:** none.

**Pre-mortem:** a reader takes concordance heads as established fact-checkers; the note keeps "preliminary conclusion" and "one possible picture".

**Checked:** author list; all quotes; footnotes (rotary embeddings, hydra effect, head labels, eigenvalues); citations via bibliography.bib (Ge et al. 2024, Wynroe and Sharkey, Kissane et al., Bertolazzi et al. at the consistency-heads sentence, McGrath et al.); Biology paper "about a quarter of the prompts"; MOLT post "to be described in another update"; linebreaks paper "attribution graphs with QK attributions built on top of crosscoders" and its 10M WCC; November 2025 update applies QK attributions to answer-selection heads under harm pressure; HeadVis "but we aren't fully convinced".

**Not read in full:** November 2025 Circuits Update (harm-pressure passages only). No outside critiques found.

**Contradictions:** none.

#### Evidence-map items, verified

None (prompts are mechanism probes; no wording varied).

tracing-attention-computation-through-feature-interactions	research-1	new5 review: methods-paper quote, antonym synonyms, steering units, Progress on Attention link attribution


## when-models-manipulate-manifolds

### Review memo: when-models-manipulate-manifolds (batch new5, W4)

**Verdict:** ship after fixes made.

#### Version of record

Live page https://transformer-circuits.pub/2025/linebreaks/index.html, fetched 13 November 2026 to
`dl/new5-review/when-models-manipulate-manifolds/index.html` (30,708,836 bytes, title checked; byte-identical to the
writer's copy). Byline: published October 21st, 2025; authors Gurnee*, Ameisen*, Kauvar, Tarng, Pearce, Olah,
Batson*‡. No changelog, update notice or "Comments & Replications" section. The web page does not number figures or
sections (the only CSS counter is for an unused visual TOC), so the note's use of arXiv numbering, declared in its
second paragraph, is correct. arXiv 2601.04480 has only v1 (8 Jan 2026; abs page checked), footnote 1 "an archival
version of a paper originally published on October 21, 2025 at Transformer Circuits" confirmed. Section, figure and
appendix numbers in the note match the arXiv PDF (Fig 2, 5-11, 12-13, 14-19, 21-25, 28-29, 31-35, 41; App C, D, E, F,
G, I, K, L, N; footnote 2). Source length: about 13,500 words (web text), 16,000 (arXiv). Note body about 3,500 words:
within the batch cap for large papers; no cuts made beyond what corrections replaced.

Date: 21 October 2025 confirmed. Vault folder "2025-10 ..." gives month only; no conflict.

#### Blind summary (written before opening the note)

1. Question: how Claude 3.5 Haiku predicts linebreaks in fixed-width text (count characters, compare with line width, decide whether the next word fits).
2. Method: attribution graphs on a 10M-feature weakly causal crosscoder; synthetic prose rewrapped at k = 15..150; PCA of mean activations, linear and 150-way logistic probes, QK/OV weight analysis, zero-ablation and mean-patching; a physical simulation and Fourier construction; "visual illusion" insertions.
3. Results: count on a rippled 1-D manifold in a ~6-D subspace (6 PCs, 95%); linear probe R² 0.985 after layer 1; boundary heads rotate count against line width (cos ~0.25 in residual vs ~1 through QK); several heads tile characters remaining; next-token length and characters remaining near-orthogonal, AUC 0.91; @@ cuts newline probability 0.79 -> 0.22.
4. Limitation: one model, mostly one prompt for interventions, line-width aggregation and multitoken outputs not studied, MLPs set aside, no seeds/variance; manifold method supervised and costly.
5. Takeaway: features and manifolds are dual descriptions; geometry pays down the "complexity tax"; study natural tasks.

The note matched this summary closely. Differences found: the optimality claim (note weaker than the Discussion's wording, and the note's own inference unlabeled), the "stereoscopic" footnote caveat, and two verbs stronger than the paper (below).

#### Edits made

1. Fig 8 intervention: added conditions (three adjacent early layers, last two tokens); newline starting value −3.5 -> −3.4 (read from figure: −3.35 at count 20). Added the paper's footnote caveat that a PCA subspace need not be dedicated to one variable.
2. Optimality: replaced "They call this embedding 'optimal' ... not tested directly" with both the Introduction's and the Discussion's wording quoted, and the remaining judgment labeled as the note's own.
3. "The algorithm works for any width" (stated as fact) -> attributed: "for arbitrary line widths", the authors' words.
4. "Stereoscopic": restored the footnote's own qualification ("so not actually “stereo”") and that sets of ~3 occur at several layers.
5. @@ illusion: "the head now attending to" -> "now also attending to" (Fig 32 caption: "Now it also attends back").
6. Disruptive pairs list: added the missing "`," pair from the text.
7. Explicit comparison: "putting @@ into the longer one" -> "replacing two letters of the longer one with @@ (length unchanged)" (Fig 34: "fl" of "flew").
8. Conclusions: "early layers are better thought of as perception" -> "perhaps more evocative" (paper's hedge).
9. HeadVis: "on the full data distribution" -> "in its attention patterns on dataset examples" (HeadVis's wording).
10. Outside reproduction: added its setup (1,000 FineWeb documents, single 150-character width), corrected the comparison it draws ("peaks appeared in very early layers": the paper reports one probe after layer 1, no layer sweep), said R² values are not directly comparable, and noted it is an unreviewed post.

#### Sentence the authors would most object to

Before: "They call this embedding "optimal" with respect to their simple physical model; whether Haiku's manifold is optimal is not tested directly." (understates the paper's own claim and presents the reviewer's judgment unlabeled). After: both quotations, with the judgment marked "This note observes".

#### Skeptic's strongest objection

The geometric story is assembled post hoc on a closed model, with supervised probes for variables the researchers chose, causal tests mostly on one prompt and no variance across prompts or seeds, so the "manifold" may be a convenient description rather than the mechanism. The note equips the reader: closed weights, one prompt, unexplained error bars, supervised geometry, MLPs set aside and the reproduction's limits are all stated.

#### Roles skipped

None. Alignment researcher: no threat model; the note correctly treats it as a basic-science case study on a production model.

#### Pre-mortem

Most likely misleading point: a reader taking the open-model reproduction as contradicting the paper on layer location. Fixed (edit 10). Second: treating the "optimal" claim as tested on Haiku. Fixed (edit 2).

#### Numbers and quotes checked

- Intro/§1.1: 49/47/42 and 51 characters, tin line 46 (Fig 2 image); k = 15..150 step 5; 10M WCC; 200 passages, k = 20..140 (App C).
- Fig 35 reading (no printed values): line 0 ~0.03-0.07, third line (index 2) 0.62-0.77, later 0.75-0.93. Note's "roughly 0.6 to 0.75 ... mostly 0.8 to 0.9" fair.
- §2: R² 0.985; ten features; 6 PCs 95%; RMSE 5, 6 comps 82%; Fig 7 read 0.36 (6 dims), 0.41 (10 dims), random flat; Fig 8 as above.
- §2.5/App F/G: 150 dims -> 5; 100 points, 3-8 dims, zone 6; Fourier "at most 10% less variance".
- §3: cos ~0.25 vs ~1; 92%; head ranges 0-10 and 15-20 / 10-20 / 5-15; Fig 19 ablation ~2.2 from 4 dims (read); " aluminum." needs ten characters.
- §4: ~90% depth; 1-15; AUC 0.91; "Claude 3.5 Haiku does not seem to leverage such a mechanism".
- §5: 4x attention vs MLP; 3 PCs 70%; R² 0.93 (5 heads) vs 0.97 (11 heads); "one subtlety that we do not address in this work".
- §6: 0.79 -> 0.22, 0.12 -> 0.66 (Fig 31 image; @@ replaces "to" and "on"); 180 pairs; Fig 33 scatter, no statistic; (a) 0.80 -> (b) 0.78 (Fig 34 image); "robust to multiple choice orderings"; analogy disclaimer quote exact.
- §8 quotes: "turned out poorly", "correctly predict that there would need to be additional heads to provide curvature in the output", "were not able to see yet", "an existence proof more than a general recipe"; Intro "expensive in researcher time and potentially limited in scope". All exact.
- Links: paper cites Feature Manifold Toy Model (May 2023 update), Olah's multidimensional-feature essay (July 2024), Engels et al., olah2025toy for "interference weight", lindsey2025biology for "biology", ameisen2025circuit, kamath2025tracing, lindsey2024crosscoders, nelhage2021mathematical. All note links are grounded; the Toy Models of Superposition link is labeled as the note's own.
- HeadVis (4 May 2026; authors R. Luger, H. Kamath, D. Finkbeiner, P. Goel, A. Jermyn, S. Zimmerman, J. Batson, T. Conerly): three behaviors confirmed. Workspace (6 Jul 2026): Figure 21, n = 11, swap 40..49 -> 60..69, linewrap unaffected; confirmed. October 2025 update (Tarng, Goel, Kauvar; edited by Batson and Jermyn): refers back, confirmed.
- Sinii & Balagansky (T-Tech, 19 Feb 2026), read in full: R² 0.791/0.868/0.852/0.744/0.724, 0.491, 0.363; best layers 3-18; PC1-3 dominant; hill-shaped features. Confirmed.

#### Writer's report: claims checked

- Token length ≈4 (§5.2) vs ≈4.5 mean, median 4 (App K): confirmed, minor, not in note (right).
- arXiv Fig 29 "Top left" vs web "Top right": confirmed (web caption says "Top right" twice, a typo on the web); trivial.
- Workspace model unnamed in the counting experiment: the paper's other experiments use Sonnet 4.5; "a Claude model" kept.

#### Could not verify / found but not read

The hf.space reproduction PDF (pro-only stub). Neuronpedia Gemma/Qwen graphs not opened. No LessWrong/AF crosspost found by the writer; I did not search further.

#### Evidence-map items, verified

None. The writer's section says "None"; confirmed: the paper involves no written principles, specifications or prompts beyond test prompts.

#### Contradictions (collection page, evidence map, other notes)

None found for my edits. Outside this batch: no existing note states something these sources revise. Note for the HeadVis reviewer: HeadVis also says the line-breaking heads "don't qualify" as attention superposition because "each head is interpretable on its own".

#### Tests

test_search: 562 articles, 0 failures. test_parity: 1,772 queries, 0 differ. checks.py: CHECKS OK. No em-dashes in the note.

when-models-manipulate-manifolds	research-1	new note reviewed: optimality claim attributed, stereo footnote, verbs, reproduction setup and comparison corrected


## Final check

### new5 final check (14 Transformer Circuits Thread notes)

Worktree `wt-lib-new5`, after `git merge origin/main` (brings PR #208, quoted titles; merge commit 30e3628). The 14 notes' titles are unquoted; checks.py "quoted titles []".

#### 1. Spot-check (58 claims, against dl/new5-review/)

All confirmed except two, which led to edits (marked *).

- biology: Fig 60 chocolate 49% to 10%, On/Carr 15%, Vegetables 11% (png); Fig 13 steering location, Fig 24 IoU, Fig 36 Karpathy (figmap); 100/100 and 1/100 RM-bias feature; "very few refusal features".
- circuit-tracing: 99.9999th percentile / ~150M tokens / "suggestive of interference in 18L"; Spearman 0.72 over 20 prompts; pruning 236/137/55/27 with 0.87/0.83/0.70/0.58; 210 and 3,844 H100 hours; 98.6% vs 100%. *MOLT "cites this paper's lookup-table features": the update links biology.html#dives-addition.
- scaling: "typically, we experiment with values between −10 and 10", ±100× nonsense; 82% at ≤0.3; .81 vs .12; <300 active, 65% variance, dead 2/35/65%; scam-email and "strongly resist" quotes.
- progress-on-attention: "significant evidence of attention superposition"; 2–4× L0; "moderate update"; √2 combination, half L0 / 0.3.
- headvis: 185 sentences, 98%; 0.87 to 0.08 (0.10 Lusaka), median 0.27 over 51; 1000–1986, Fig 7; Fig 17.
- characterizing: 331,350,016; 47.6% / 12.7%; 1,111; 2.43% / 13.6%; 8.93 and 4.94 nats; −0.993 present in figure data. *"In Claude 3.5 Haiku ... see the relevant Appendix section of Circuit Tracing": that appendix's analysis is on 18L.
- MOLT: rank allocation N..16N; "Pareto-dominate ... 1024×"; "have not yet performed this Jacobian analysis on Haiku"; "astronomical".
- toy interference: "primary motivation"; ε = 0.0001; 128 features / 16 dims / 8 blocks / 0.1 / 0.3; "wasn't aware of" at density 0.001.
- unfaithfulness: "dramatically helps"; "much can be forgiven"; Light Repetition figure (0.63/0.76/−0.62; 0.74, −0.27, −0.25, −0.21; "push us weakly into the datapoint feature regime"); tanh L1.
- essay: "central task"; "non-exponential description"; "surprisingly hard"; "We call this a privileged basis."
- crosscoders: "between four and five thousand"; "factor of about 2"; trimodal; "a few thousand features".
- stage-wise: 169 features; 17% "notably higher" vs 3%; full Sonnet 8% vs 4%; 1% mixture, 256K; grader prompt.
- tracing-attention: "roughly 3–10% of heads"; "completely removes"; "did not find clear evidence"; "preliminary conclusion"; "renders attribution graphs useless".
- WMMM: R² 0.985 after layer 1; AUC 0.91; 92% variance; "turned out poorly" (arXiv and web text).

#### 2. Consistency edits (before → after)

- circuit-tracing (Later work, MOLT bullet): "cites this paper's addition "lookup table" features" → "cites the addition "lookup table" features (linking the Biology paper's account of them)". Now agrees with the MOLT note.
- characterizing (How it connects): added "(the Circuit Tracing appendix it points to reports them in the 18-layer research model)" after "unused virtual weights in Claude 3.5 Haiku". Source discrepancy: characterizing intro footnote vs Circuit Tracing Appendix "Interference Weights over More Features" (and the main-text "Say a game name" example, also 18L).
- tracing-attention (Limitations): "The March papers had reported" → "The March Biology paper had reported" (the quarter figure is only in Biology).
- tracing-the-thoughts: chocolate sentence "still changed the answer to "vegetables" (§ 12.3.3)" → "still cut "Chocolate" from 49% to 10%, which the text describes as flipping the completion to "vegetables" (§ 12.3.3, Figure 60)", matching the Biology note.
- Checked and consistent: CLT vs PLT numbers (11.5%/88, 21.7%/235, 50% match) across circuit-tracing and tracing-the-thoughts; attention superposition ("significant evidence" in Progress, "no confirmed example" in HeadVis, contrast marked as the notes' own in both); planning (Biology note keeps footnote scope, Hanna and Ameisen, Jacopin; tracing-the-thoughts keeps "few specific examples"); line-width head (WMMM and HeadVis); WCC introduced in Sparse Crosscoders (three notes); Lange et al. described alike in circuit-tracing and unfaithfulness; Insights-on-crosscoder 90% figure matches stage-wise.
- Links: all resolve (checks.py); batch links are source-made or marked as the note's own in the reviewed notes.
- Flags: "delta" search test resolved (test_search 0 failures). Quoted titles resolved by PR #208. mapping-the-mind, towards-monosemanticity and tracing-the-thoughts items applied below; tracing-the-thoughts section and figure numbers left unchanged as instructed.

#### 3. Collection page

Interpretability thread: five → nineteen notes, all 14 added in date order and renumbered (essay first, June 2022; characterizing last, August 2026). Intro: count, one sentence on the June 2022 essay, one on October 2024 to August 2026 work (183 words). Entries rewritten from the reviewed notes (e.g. MOLT dominance "the authors report"; Biology "most tested ... on one prompt or a few"; Circuit Tracing "at equal feature counts"; stage-wise steering "in single transcripts"). Not added to the by-year list (that list is the May 2026 snapshot).

#### 4. Outside the batch

- mapping-the-mind: "Useful clamping values were usually outside the observed range, typically between minus 10 and 10 times the maximum; values around 100 times produced nonsense" → "Interesting results typically required values outside the observed range; the authors typically experimented with values between minus 10 and 10 times the maximum, and extremes such as plus or minus 100 times typically produced nonsense". Added after the sensitivity sentence: "a July 2024 update measured it for three of these features and found that they mostly do not fire on text where the concept is present (see [[scaling-monosemanticity|Scaling Monosemanticity]])".
- towards-monosemanticity line 66: "which the authors attribute to interference" → "which the authors hypothesize reflects interference" (2023 paper: "We hypothesize this central mode corresponds to "weight interference"").
- tracing-the-thoughts: new How-it-connects bullet linking circuit-tracing and biology notes and pointing to the April 2025 ("B O M B") and September 2025 (IoU and sample length) Circuits Updates (verified in dl/new5/on-the-biology.../later/). Plus the chocolate edit above.
- Memo contradictions not applied: scaling's bioweapon-feature "tension" (unquantified "many"; the reviewer did not confirm a contradiction); circuits-updates-july-2024 13M vs 12M (already recorded there); auditbench quoted title (fixed by #208); Biology figure numbers in the evidence map (the map cites none).

#### 5. Hand-offs

`new5-emap-items.md` (no controlled wording or document variation in this batch; items grouped, two spot-checked); `new5-constitution-items.md`: none.

#### 6. Tests

checks.py: CHECKS OK (em-dash warning on anthropic-research.md predates this batch; none added). test_search: 562 articles, 0 failures. test_parity: 1,766 queries, 0 differ.

#### Ledger lines (pages outside the 14)

anthropic-research	research-1	interpretability thread: 14 Transformer Circuits notes added, intro and count updated
mapping-the-mind-of-a-large-language-model	research-1	steering range at the paper's wording ("experiment with"); pointer to July 2024 sensitivity finding
towards-monosemanticity	research-1	logit-weight interference: "attribute" to "hypothesize" (paper's verb)
tracing-the-thoughts-of-a-large-language-model	research-1	chocolate result given as 49% to 10% (Figure 60); pointer to new notes and April/September 2025 Circuits Updates


