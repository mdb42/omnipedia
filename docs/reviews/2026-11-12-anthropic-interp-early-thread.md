# Review memos: Early interpretability (2021-2023) thread

Reviews of the notes in the Anthropic Research collection's Early interpretability (2021-2023) thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## a-mathematical-framework-for-transformer-circuits

### Review memo: a-mathematical-framework-for-transformer-circuits

**Verdict:** ship after fixes made.

#### Version of record

The web paper at transformer-circuits.pub/2021/framework/index.html, downloaded 12 November 2026 (HTML plus its bibliography.bib), read in full: main text, "Comments & Replications" (Summary of Follow-Up Research, as of February 2023; Correction: Attention Head Composition Diagram), Additional Intuition, Notation and Technical Details appendices. No arXiv or proceedings version exists; the web page is the only version. The correction and follow-up summary are later additions to the same page (both by Chris Olah, one of the authors).

#### Blind summary (written before reading the note)

1. Question: can transformers be reverse engineered, starting with attention-only toy models of zero to two layers?
2. Method: rewrite attention as independent additive heads, split each into QK and OV circuits, multiply out paths (path expansion), detect copying with an OV eigenvalue statistic, measure composition with normalized Frobenius norms, and test the importance of V-composition with a frozen-attention ablation of path orders.
3. Results: zero-layer models approximate bigrams; one-layer models are bigrams plus skip-trigrams readable from the weights, with most heads copying (10 of 12 by the eigenvalue statistic); the two-layer model uses K-composition with a previous-token head to form induction heads; virtual (V-composed) heads matter little in that model.
4. Limitation: no MLP layers; a handful of single toy models; examples curated; the composition diagram was wrong (library bug), corrected later, showing more composition than reported.
5. Takeaway the authors most want: the framework (residual stream as communication channel, QK/OV circuits, three kinds of composition) and induction heads as a qualitatively more powerful in-context mechanism that needs two layers.

Differences from the note: the note matched on all five points. It lacked the single-model and curated-example caveats, stated the two-layer "one purpose" finding without its "often (though not always)" hedge and without tying it to the correction, and described the follow-up paper's claim more strongly than that paper does.

#### Edits made

- Lead: induction head described as a second-layer head working with a previous-token head (not "a pair of heads"); follow-up's claim restated with its own words ("preliminary and indirect evidence" that it "might" account for the majority), replacing "argues that this mechanism accounts for much".
- The models: added a parenthetical that the training-data sentence names "Kaplan et al." while its citation key is Askell et al. (General Language Assistant); added the positional mechanism (sinusoidal embeddings added to queries and keys only, not the residual stream); added that each configuration is a single trained model with no repeated runs.
- Two layers: "As first published", the "often (though not always)" hedge, and a pointer to the correction added to the "one purpose" sentence; "Several" second-layer heads changed to "Some" (paper's word).
- Random-token test: changed "it works even on" to "it should work"; the evidence is described as a visualization of attention patterns on one random sequence repeated three times, with the authors' "pretty strong evidence" and their caveat about single passages.
- Checking the mechanistic theory: added the authors' answer to the circularity worry and that the eigenvalue measure is a "working formalization" they are not confident is best.
- Correction section: added that the uncorrected figure still stands first in "Analyzing a Two-Layer Model" under a notice; added Adam Scherlis's outside replication of the two-layer structure (from the follow-up paper's Comments & Replications).
- Limitations, toy models: added the paper's forward claim that induction heads appear to be "a central driver of in-context learning in language models of all sizes", deferred to the next paper.
- Limitations, new bullet: few models, curated examples ("curated tour", "slightly cherry-picked"), single two-layer model for composition and term importance.
- Limitations, superposition: "must carry information in superposition" replaced with the paper's "somehow communicating in superposition", located; the February 2023 comment attributed to Chris Olah, "speculated" quoted, and the competing accounts and outside polysemanticity evidence it cites added.
- How it connects, first bullet: "argues they account for much" replaced with the follow-up's "circumstantial case" for the majority, causal only in small models, and a pointer to the later outside tests reported in that note.

#### Sentence the authors would most object to

Before: "The follow-up paper ... argues that this mechanism accounts for much of in-context learning in large models." (Stronger than the follow-up's "preliminary and indirect evidence for a tantalizing hypothesis".)

After: "The follow-up paper ... presents what it calls 'preliminary and indirect evidence' that this mechanism might account for the majority of in-context learning in large models."

Runner-up, before: "The two-layer model studied uses composition almost entirely for one purpose." The authors' own correction revised this; now tied to the correction.

#### Skeptic's strongest objection

The framework is exact only for attention-only toy models with layer norm folded away, and its showcase result rests on one two-layer model whose composition diagram had to be corrected, so it says little about how production transformers with MLP layers compute. The note now equips the reader: single models, curated examples, the correction, the MLP limitation in the authors' words, and the forward claim marked as deferred to the next paper.

#### Roles

All roles applied. Interpretability role with full weight: the evidence is mostly weight-based (exact algebra for the simplified model) plus attention-pattern visualizations (observational) and one causal ablation (term importance, V-composition only, frozen attention). The note's verbs now match: "checks this account against the weights", "should work", "visualization". Mental-state language: the paper's "wants to attend" is in the QK definition; the note uses it in its own gloss of the QK circuit ("how much a token at the current position wants to attend") as the paper's convention. Feature labels: not applicable (no features).

#### Pre-mortem

Most likely way the note misleads: a reader quotes the two-layer section as showing that induction heads use only the minimal K-composition with one previous-token head, unaware the composition figure was wrong and the corrected one shows extra composition. Fixed by tying the sentence to the correction. Second: the lead's paraphrase of the follow-up claim taken as established; fixed.

#### Numbers and quotes checked

- Models (appendix "Model Details"): 0, 1, 2 layers; typically 12 heads, d_head 64; one example 32 heads, d_head 128; context 2048; dense attention; Press-et-al.-like positional mechanism. Checked.
- "a very dramatic simplification", "a major weakness of our work" (Model Simplifications). Exact.
- Vocabulary about 50,000; one expanded OV matrix about 2.5 billion entries; "revealed the one-layer attention-only model to be a compressed Chinese room" (Interpretation as Skip-Trigrams). Exact.
- "10 out of 12 heads are significantly copying" (Detecting Copying Behavior). Checked; the note's "10 of the 12 heads in the one-layer model studied" matches.
- Skip-trigram examples: "def … ( → self", "left … \ → right", "tbody … < → td", "keep … in mind / at bay" and the "keep … in bay / at mind" bug. Checked.
- "[b] … [a] → [b]" and "[a][b] … [a] → [b]" (Function of Induction Heads). Exact.
- "much more like a computer program running an algorithm" (Two-Layer Attention-Only Transformers). Exact.
- "in some ways" (Correction). Exact ("does impact on our interpretation of the ... section in some ways").
- "initial, very preliminary" (Introduction): text reads "initial, very preliminary steps". Exact.
- MLP about 2/3 of parameters (Where Does This Leave Us?). Checked. "~5% depth" neurons (appendix MLP Layers). Checked.
- "pretty strong evidence", "working formalization", "curated tour", "slightly cherry-picked", "often (though not always)", "somehow communicating in superposition", "a central driver of in-context learning in language models of all sizes", "speculated". All checked exact.
- Related-work non-novelty and Dong et al. Checked.

Links checked against the cited notes and sources: Learning from Repeated Data (uses one- and two-layer attention-only models and skip-trigrams; correct), Predictability and Surprise (cites the paper for mechanistic interpretability of abrupt jumps; per that note), Softmax Linear Units (the follow-up summary's "model designed to have less superposition"; correct), Towards Monosemanticity (its text says the rewriting approach "becomes impossible" with an MLP layer; correct), Many-shot Jailbreaking (Section 4 and appendix toy model "focus on induction heads (Elhage et al., 2021)"; correct).

#### Inconsistencies inside the paper (memo only, except the first)

- Appendix "Model Details": the prose says "as described in Kaplan et al." but the citation key is askell2021general (A General Language Assistant). Added to the note because it governs which dataset a reader looks up.
- Intro and Summary say induction heads are explored "in a forthcoming paper"; fine.

#### Could not verify; sources found but not read

- Chan et al., causal scrubbing applied to induction heads (Redwood Research, Alignment Forum/LessWrong, December 2022), cited in the follow-up summary. Not read; promising as a quantitative test of how much loss the induction hypothesis explains.
- Black et al., polytope lens; Turner, attention head composition; Wang et al., IOI circuit; all named in the follow-up summary. Not read.
- The companion exercises page was not read (linked in References only).

#### Contradictions with the collection page or evidence map

None. The collection page lists the note by title, team and date only; the evidence map does not cite it.

a-mathematical-framework-for-transformer-circuits	research-1	Follow-up claim restated at its strength; single-model and curated-example caveats; two-layer finding tied to the correction; dataset citation inconsistency; Scherlis replication; superposition comment attributed


## circuits-updates-may-2023

#### circuits-updates-may-2023

**Verdict:** ship after fixes made.

**Version of record.** Web post at transformer-circuits.pub/2023/may-update (24 May 2023), fetched 12 Nov 2026; the only version. I checked the Transformer Circuits index: it is the first Circuits Update (the next is July 2023). I rendered the vault figure PNGs (fig01 bounce plots, fig02 fractional dimensionality, fig06 and fig07 attention heads, fig08 feature manifold) and cropped and enlarged the n_active = 5 column of fig01. I checked the later back-references in Towards Monosemanticity against its web text.

**Blind summary.** (1) No single question: a lab-meeting-style set of eight short notes plus a digest, centered on how to undo superposition and what a feature is. (2) Methods: toy models and synthetic data; no results on real models. (3) Results: the team commits to dictionary learning ("Approach 2") after inconclusive ad hoc experiments; a "total information" (histogram-entropy) metric whose MSE-vs-information curve "bounces" at the true dictionary size on synthetic data (sparse vectors projected into 32 dimensions), matching the best MMCS; toy-model geometry depends on feature pressure and training length; attention-head superposition of OV-incoherent skip-trigrams across at least two heads; emergent discretization of a feature manifold as the length scale shrinks. Also conceptual items: dictionary-learning worries (too strong, not zero-centered, SAEs fragile) and weight superposition as a tensor product. (4) Limitation: "a colleague sharing some thoughts or preliminary experiments for a few minutes at a lab meeting"; synthetic and toy only; no repeats reported. (5) Takeaway: superposition work is moving to dictionary learning, and a feature might be defined as the simplest factorization or as emergent discretization.

**Where the note differed.** It was accurate and well located. Differences: the feature definition was presented as "the proposal" where the authors only "wonder"; the figure was said to "show" the bounce for all nine settings, but read from the figure the n_active = 5 panels show it much less distinctly; the reasons sparse autoencoders suit both worries were given as the update's when the update does not state them; the "extremely preliminary" label on the manifold item and the conceptual, no-experiment status of the worries item were missing; there was no statement that no seeds, runs or variance are reported; and the update does not say Turner et al. used GPT-2.

**Edits made.**
- "Features as the simplest factorization": recast the definition as a question the authors raise ("We wonder if it might be possible").
- Same section: our reading of the figure (bounce and high MMCS clear at n_active 1 and 2, much less distinct at 5; n_sparse 256 optimum near 10^-1 normalized error), "at least for synthetic data", and no repeated runs, seeds or variance reported.
- "Dictionary learning worries": marked as conceptual with no experiments; the autoencoder rationale marked as the note's inference.
- "Fractional dimensionality": figure conditions from printed labels (one model per cell, 30 to 10,000 features, 500k and 5M steps).
- "Weight superposition": "shows" changed to "derives", with "modulo the possibility of interference".
- "Attention head superposition": the one example's conditions from figure labels (five skip-trigrams attending back to token 0, four heads; four use two heads and one uses three); only this example is shown, with no count of models or frequency; "suggest caution" quoted.
- "Feature manifold toy model": the "extremely preliminary results" label added.
- Outside work: "steering of GPT-2" changed to "control of language models", as the update words it.
- References: editors (Olah, Batson, Carter) added.

**Sentence the authors would most object to.** Before: "The note's figure shows this for n_sparse of 64, 128 and 256 with n_active of 1, 2 and 5." After: the figure covers these settings; the bounce is clear at 1 and 2 active factors and much less distinct at 5 (our reading), with the update's "at least for synthetic data". (Arguably the authors would accept this; the stronger objection would be to "The proposal is to define features...", also fixed.)

**Skeptic's strongest objection.** These are toy-model and synthetic-data results with single examples and no reported repeats, so none of them is evidence about real models; the one metric meant for real data (total information) later failed there, by the team's own account in Towards Monosemanticity ("did not generally correlate with subjective feature interpretability or activation sparsity"). The note now gives the reader these facts: the per-item preliminary labels, the missing runs and variance, the synthetic-only scope, and the later report from Towards Monosemanticity (already in Limitations).

**Roles skipped.** Interpretability researcher: applied only to the attention-head and toy-model items. These are internal-structure claims about toy models, and the note's verbs ("places them in superposition", "in the example shown") match a single observed example; there are no ablations. Alignment researcher: there is no threat model; the only safety content is the reservation about automated interpretability, which the note reports. The later-work question was answered through Towards Monosemanticity.

**Pre-mortem.** Most likely way this note misleads: a reader cites the total-information "bounce" or attention superposition as established findings rather than single synthetic or toy demonstrations. Addressed by the per-item status, the conditions of each figure, and the existing Limitations bullet on the metric's later failure on real data.

**Checked against the source.** Intro: lab-meeting quotation exact; "Mistakes are very possible". Eight notes counted. Attacking superposition: author list; "Approach 2"; Sharkey et al.; "rather than a convenient lens". Simplest factorization: 100-bin histogram, surprisal summed, 32 dimensions, MOD with a LASSO inner loop, MMCS, the conditional conclusion. Worries: footnotes on one-layer retrieval and Hobbhahn's shifted superposition; SAEs "more fragile and sensitive to hyperparameters"; correlated features. Fractional dimensionality: definition of feature pressure; "epsilon features". Two circles: m = 2. Weight superposition: tensor product U^X ⊗ U^Y; constructive interference; "preliminary thinking". Attention: one-layer, trivial embeddings and unembeddings; OV-incoherent definition; "at least two attention heads". Manifold: about ten curve detectors (Cammarata et al.); ℓ = 1.0, 0.2, 0.01 from the figure; the "emergent discretization" quotation exact; the optimization-failure caveat. Digest: comment authors; publications list; Popperian quotation; the auditing quotation exact. Towards Monosemanticity: "did not generally correlate ...", "compelling signs of life", "too strong", "bounce plots" with the pre-encoder bias, "a clear example has not yet been established (e.g., see our May and July Updates)", "feature manifolds (see earlier discussion here)", all verified.

**Could not verify / not read.** The update's code is not released; the figures print no values. The July 2023 Circuits Update (attention superposition follow-up) has no library note and was not read. No published outside critique specific to this update was found in a brief search.

**Collection page / evidence map.** The collection page lists the note by title and date only; the evidence map does not cite it. No contradictions.

circuits-updates-may-2023	research-1	per-item preliminary status; bounce figure read (weak at n_active=5), no runs/variance; attention example conditions; definition recast as question; editors added


## distributed-representations-composition-and-superposition

### Review memo: distributed-representations-composition-and-superposition (Olah, Transformer Circuits Thread, 4 May 2023)

**Verdict:** ship after fixes made.

**Version of record.** The web essay at transformer-circuits.pub/2023/superposition-composition/index.html, read in full from the live HTML (five footnotes, "About" and "Acknowledgments"), with its diagrams read as images from the vault copies. No other version; Circuits Updates (May 2023) lists it under a different title, "Superposition, Compositionality, and Distributed Representations". No "Comments & Replications" section.

**Blind summary (written from the source before reading the note):**

1. **Question:** how does superposition relate to the classic idea of distributed representations?
2. **Method:** an argument, not a study: Thorpe's (1989) binary codes for 15 colored shapes (local 15 units, semi-local 8, highly distributed 4, semi-distributed 5) and a counting argument over the exp(m) "volume" of m bits.
3. **Results (claims):** "distributed" covers two strategies, composition (m composable features in m bits; non-local generalization, extensibility, interpretability) and superposition (exp(m) mutually exclusive items, needing a nonlinearity to read out); they compete for the same volume; sparsity ("limited composition") lets them mix, an informal version of compressed sensing; linear probes can find "red" in a code that has no red feature.
4. **Main limitation:** informal, binary units only, no measurements, explicitly no claim of novelty, "Mistakes are very possible!"
5. **Main claim:** distinguish composition from superposition, because composition is what lets a network be understood through a linear number of independent features.

**Where the note differed.** Close to the summary and already labeled the essay as informal. Differences: verbs and quantifiers stronger than the essay's ("bundles" for "might be understood as containing"; "usually mean" for "often what people mean"; "easiest to interpret" for "extremely favorable from an interpretability perspective"); "sets of objects cannot be represented" where the essay says sets cannot be selected with a probe ("let alone sets"); a connection to the toy-model experiments presented as the essay's words when the essay makes it only by a hyperlink; "linear in the size of the representation", an interpretation of the essay's "a linear number of independent features".

**Edits made:**

- Lead: "bundles" replaced by the essay's quoted hedge; added that the essay reports no experiments.
- Semi-local code: "usually" replaced by the essay's quoted "often what people mean"; "easiest to interpret" replaced by the essay's quoted phrase.
- Dense code: probe and sets sentence restated as the essay has it ("let alone sets"; in-between objects "generally" not representable, with its example).
- Mixing: the toy-model sentence now states what the essay says and that it links the statement to Toy Models' basic results.
- Conclusion: quoted "a linear number of independent features rather than an exponential amount of volume" and "seems critical"; added the opening paragraph's curse-of-dimensionality motivation.

**Sentence the author would most object to.** Before: "Compositional codes are also the easiest to interpret" (a ranking the essay does not make). After: "The essay calls compositional codes 'extremely favorable from an interpretability perspective'".

**Skeptic's strongest objection** (the reviewer's statement; no published critique was found): the tension rests on counting exact binary codes, while trained networks use continuous activations in which many nearly orthogonal directions can be both composed and superposed, so the trade-off may be much softer than "fundamentally in tension" suggests, and the distinction may already exist in the sparse-coding literature the essay says it has not surveyed. The note equips the reader: it reports the binary-units limitation, the absence of experiments, the essay's own footnote on continuous activations, and its disclaimer of novelty.

**Roles skipped.** Empirical methodologist: no measurements; the note says so; the one cited empirical result (Mikolov 2013, word-embedding directions) is reported as the essay's example only. Interpretability researcher: the essay makes no claim about a specific model's internals; last question checked (no mental-state language). Alignment researcher: no threat model or system; later work checked (Towards Monosemanticity and Mapping the Mind both cite it, verified in the vault extracts). Lead author, skeptic and future reader applied; for an essay, its claims are kept as the author's arguments throughout.

**Pre-mortem.** A reader quotes the note as establishing that composition and superposition trade off in trained networks. The note now says in the lead that the essay reports no experiments, and the Limitations list keeps "No experiments" and "Binary units".

**Checked against the source:**

- Opening and footnotes 1 to 3: "We're often asked", "might be understood as containing two different ideas", third trivial sense (footnote 1), no claim of novelty and request for references (footnote 2), continuous activations and the linear-representation view (footnote 3).
- "'Local' Codes" and diagram: 15 units, linear-selection example (black circles and white triangles), probe for "red".
- "Semi-Local / Compositional": 8 units (diagram), "sparse code", Mikolov (2013), the three advantages, footnote 4 (Bengio, circa 2013), "extremely favorable".
- "Dense / Maximal Superposition": 4 units, "just as 4 bits can represent 16 numbers", "let alone sets", purple square with rounded corners, return to (color, shape) features.
- "Composition vs Superposition": exp(m) volume, m composable features, exp(m) items with a nonlinearity, Toy Models as exploring the trade-off via sparsity.
- "Mixing": dense one feature per neuron, sparse allows superposition (hyperlinked to Toy Models #demonstrating-basic-results), compressed sensing (footnote 5), semi-distributed 5 units, A+B=Green, D+E=Square.
- "Conclusion" and "About": quotes checked exactly.
- Thorpe reference: Intellectica 8(2), pp. 3-40, DOI 10.3406/intel.1989.873, confirmed on Persee (the essay links the Persee page).
- Connections: Towards Monosemanticity footnote 1 and the local/compositional code passage; Mapping the Mind related work ("subtype of distributed representation", refs [37]); Circuits Updates (May 2023) listing.

**Outside sources:** none added. Searched for a published critique or response; none found. Found but not read: Colin et al. (2024), "Local vs distributed representations: What is the right basis for interpretability?" (arXiv 2411.03993), empirical work on the interpretability of local versus distributed features, possibly relevant to research questions 1 and 3.

**Collection page and evidence map:** no contradictions (the collection page only lists the note; the evidence map does not cite it).

distributed-representations-composition-and-superposition	research-1	Verbs and quantifiers brought to the essay's hedges; probe and sets sentence corrected; toy-model link attributed; conclusion quoted


## in-context-learning-and-induction-heads

### Review memo: in-context-learning-and-induction-heads

**Verdict:** ship after fixes made.

#### Version of record

The web paper at transformer-circuits.pub/2022/in-context-learning-and-induction-heads/index.html (published 8 March 2022; change log entries 2022-09-20 and 2023-03-06), read in full including Comments & Replications, Change Log and all appendix sections (Where induction heads form, Distribution of scores, Validating evaluators, Data Collection, Analyses). Also arXiv:2209.11895, which has only version 1 (24 September 2022): a PDF print of the web page made after the 2022-09-20 change log entry. Compared by searching the arXiv text for every number and quote the note uses: identical, including the Comments & Replications section and the change log (the arXiv PDF lacks the 2023-03-06 typo entry, which postdates it). No proceedings version.

#### Blind summary (written before reading the note)

1. Question: are induction heads the mechanism for most in-context learning (falling loss with token position) in transformers of any size?
2. Method: 34 models, one training run each (small attention-only and small with MLPs, 1 to 6 layers; full-scale 4 to 40 layers, 13M to 13B; smeared-key 1 and 2 layers), snapshots over training; in-context learning score (loss at token 500 vs token 50); copying and prefix-matching evaluators on random repeated tokens; pattern-preserving single-head ablations in small models only; the smeared-key architecture as an intervention; anecdotal heads in the 13B model.
3. Results: a phase change at roughly 2.5 to 5 billion tokens in which in-context learning jumps from under 0.15 to about 0.4 nats (over 75% of the final amount), induction heads form, and a loss bump appears, in every model with more than one layer; smeared keys move it earlier and give it to one-layer models; ablation removes "almost all" in-context learning in small attention-only models; abstract heads (translation, category pattern matching at about 65% attention to correct positions) in the 13B model.
4. Limitation: large-model evidence is correlational (no ablations at scale, 14 or 15 snapshots, single runs, shared data order); the metric is a loss difference, not few-shot accuracy.
5. Takeaway the authors most want: a graded, explicitly "circumstantial case" that induction heads might be the mechanism for the majority of in-context learning, strong and causal for small attention-only models.

Differences from the note: the note matched closely and already handled the paper's internal inconsistencies well. It misreported Argument 2's strength table, stated the framework paper's result at a strength above the paper's description, used "report" for a "suggests", and had no later work testing the claim at scale.

#### Edits made

- Lead: the framework paper's result now quoted at this paper's strength ("appear to be the primary source of in-context learning") instead of "shown that they were the main source".
- Terms, in-context learning score: added sample (10,000 examples of 512 tokens); noted the sign inconsistency (Key Concepts defines 500th minus 50th, Argument 1 uses 50th minus 500th and reports positive amounts); noted that later work calls it "token-loss difference".
- The models: added more than 50,000 single-head ablations and that, with one run per model, no run-to-run variation is reported.
- Six arguments, item 3: "removes most in-context learning" changed to the paper's "greatly reduces", at test time.
- Argument 1: added "over 75%" of the final score forming in the window, with the authors' "naively" caveat.
- Argument 2: corrected the strength rating. The note said medium for "some" and weak for "majority"; the table gives medium, interventional for both claims in small models (with and without MLPs) and weak for both in large models. Added the paper's reason and that smeared-key models exist only at one and two layers.
- Argument 3: added "by far our strongest evidence" and the conclusion for small attention-only models; clarified that the MLP-model ablations are suggestive for the majority claim; added that the ablations measure the score, not few-shot accuracy.
- Safety framing: "they report that the main mechanism ... is induction heads" changed to the paper's "suggests"; added that the paper describes no search designed to find a mesa-optimizer.
- Limitations, narrow measure: pointer to later work showing the score and few-shot accuracy respond differently.
- Limitations, replications: added Scherlis's further 10% for longer matches and that both replications concern existence and structure, not share of in-context learning.
- Limitations, new bullet "Later outside tests in larger models, with few-shot accuracy": Crosbie and Shutova (arXiv 2407.07011 v3) and Yin and Steinhardt (arXiv 2502.14010 v1), with their models, method, located numbers, their own limitations, and Yin and Steinhardt's misdescription of this paper's range; function vector heads defined in one clause, following Yin and Steinhardt's Section 2.2.

Checks after edits (worktree root, project venv): test_search 471 articles, 0 failures; test_parity 1518 queries, 0 differ; checks.py CHECKS OK (485 pages, no em-dash or nested-list warnings).
- Research questions 1 and 5: appended a sentence each on what the later outside work has done (no renumbering).
- References: added the two preprints with versions.

#### Sentence the authors would most object to

Before: "The authors rate this as medium evidence that induction heads contribute some in-context learning and weak evidence that they contribute the majority" (misstates their own table, understating Argument 2 for small models and overstating it for large ones on the "some" claim).

After: "The authors rate this as medium, interventional evidence for small models, with and without MLP layers, both that induction heads contribute some in-context learning and that they contribute the majority, and as weak evidence on both counts for large models, because the change 'makes a bigger difference for smaller models'."

#### Skeptic's strongest objection

The large-model claim rests on co-occurrence in a single training run per model, on a loss-by-position metric that later ablation work finds does not track few-shot accuracy, and when induction heads are separated from function vector heads in models above 1 billion parameters their ablation affects few-shot accuracy little more than random heads (Yin and Steinhardt 2025). The note now gives the reader the facts to judge this: one run per model, no ablations at scale, the metric's definition, the authors' own strength tables, and both later outside tests with their conflicting results and limitations.

#### Roles

All roles applied; interpretability role with full weight. Evidence types are now distinguished in the note: co-occurrence (correlational), smeared-key (interventional on architecture), pattern-preserving ablation (causal, small models only), Argument 4 (anecdotal attention and direct logit attribution, observational), Argument 5 (mechanistic reasoning), Argument 6 (analogy). Mental-state language: none of note; "phase change" is flagged as the authors' term with their ice-melting analogy.

#### Pre-mortem

Most likely way the note misleads: a reader cites it for "induction heads are the mechanism of in-context learning in large language models", meaning few-shot prompting, without seeing that the paper's measure is token-loss difference, that its causal evidence is from small models, and that a 2025 study finds function vector heads, not induction heads, drive few-shot accuracy at scale. Addressed by the metric clarifications in Terms, Argument 3 and Limitations, and the new later-work bullet.

#### Numbers and quotes checked

- Introduction: "preliminary and indirect evidence for a tantalizing hypothesis"; "appear to be the primary source of in-context learning"; 34 transformers; "more than 50,000 attention head ablations". Exact.
- Key Concepts: score definition (500th minus 50th), 10,000 tokens for PCA. Data Collection: 10,000 examples of 512 tokens. Checked.
- Argument 1: 2.5 to 5 billion tokens; below 0.15 nats; roughly 0.4 nats; one-layer exception; only non-convex point; 1 to 2% of training for large models; over 75%; 15 points in time; "naively". Checked.
- Model Details: 1 to 3 billion tokens for small models; weight decay reduced at 4,750 steps (about 5 billion tokens); warm-up over first 1.5e9 tokens; d_model 768, 12 heads, 8,192 context, 10,000 steps, 200 snapshots every 50 steps; full-scale 14 or 15 snapshots at exponential steps; dataset with about 10% Python; books-only variant; same order. Checked.
- Argument 2 table: Small attention-only Medium/Medium interventional; Small with MLPs Medium/Medium; Large Weak/Weak. "makes a bigger difference for smaller models". Checked.
- Argument 3: "almost all the in-context learning in small attention-only models appears to come from these induction heads"; "by far our strongest evidence"; ablating other heads increases score (footnote); O(N^1.33) cost. Checked.
- Argument 4 table: literal 21/40, 0.89, 0.75; translation 7/40, 0.20, 0.85; pattern 8/40, 0.69, 0.94; text says layer 26 and "up to 12B"; about 65%. Checked; the note's handling of both inconsistencies is correct.
- Safety Implications: "suggests", "We did not observe any evidence of mesa-optimizers". Exact.
- Curiosities: same score across sizes; most of large models' advantage in first ten tokens; derivative order switch; 6L attention-only odd head; 6L MLP opposite-effect induction head; anti-copying prefix-search heads above 16 layers (appendix). Checked.
- Comments & Replications: Scherlis 99%, about 65%, additional 10%; Lieberum GPT-2 and GPT-Neo mid-depth. Checked.
- Change log 2022-09-20 and the start-of-sequence footnote. Checked.
- Crosbie and Shutova (v3, Table 1): Llama-3-8B ten-shot Repetition 91.3 full, 59.7 with 1% induction heads, 85.9 with 1% random; zero-shot ~50% (caption). Random heads matched by layer (Section 4.3). Prefix-matching proxy and exclusivity limits (Limitations). Checked.
- Yin and Steinhardt (v1): 12 models, 70M to 7B, Pythia, GPT-2, Llama 2 (Table 2); ablation with exclusion; induction ablation comparable to random above 1B; induction more important for token-loss difference above 345M (Section 4.2, Figure 4); precursor conjecture (Sections 5 and 6); "1-3 layers" description of Olsson et al. (Section 2.1). Checked.

#### Inconsistencies inside the paper

- In-context learning score sign: 500th minus 50th (Key Concepts, Analyses) vs 50th minus 500th (Argument 1). Now in the note, since a reader computing the score needs it.
- Phase-change window: 2.5 to 5 billion tokens (Argument 1) vs about 1 to 3 billion for small models (Model Details). Already in the note.
- "up to 12B" vs 13B; pattern head layer 26 (text) vs 8/40 (table). Already in the note.
- Argument 1's "the window ... doesn't appear to correspond to a scheduled change in ... warmup" vs Model Details saying warm-up runs over the first 1.5e9 tokens, overlapping the 1 to 3 billion window for small models. Already in the note.
- Argument 5's "What About More Complex Induction Heads?" refers to "the induction heads we saw in Argument 2 with more complex behavior"; the abstract heads are in Argument 4. Memo only.

#### Outside sources added (read in full)

- Crosbie, J., and Shutova, E. Induction Heads as an Essential Mechanism for Pattern Matching in In-context Learning. arXiv:2407.07011v3 (2 April 2025). Main text and limitations read in full; appendix tables skimmed; prompt catalog and attention-pattern figures skimmed.
- Yin, K., and Steinhardt, J. Which Attention Heads Matter for In-Context Learning? arXiv:2502.14010v1 (19 February 2025). Main text read in full; appendices not relied on and not read. A later conference version, if any, was not checked (the note says so).

#### Could not verify; sources found but not read

- Chan et al., causal scrubbing on induction heads (Redwood Research, December 2022). Not read.
- Singh et al. (2024), "What needs to go right for an induction head?", and Bansal et al. (ACL 2023), on head importance in OPT-66B, both cited by the two preprints. Not read.
- Todd et al. (2024) and Hendel et al. (2023) on function vectors. Not read; the note describes function vector heads only as Yin and Steinhardt do.

#### Contradictions with the collection page or evidence map

None. The collection page lists the note by title, team and date only; the evidence map does not cite it.

in-context-learning-and-induction-heads	research-1	Argument 2 strength table corrected; verbs aligned (suggests, appear); metric sign and sample; one run per model; later outside ablation studies at scale (Crosbie and Shutova 2024; Yin and Steinhardt 2025) added with RQ 1 and 5 updates


## interpretability-dreams

#### interpretability-dreams

**Verdict:** ship after fixes made.

**Version of record.** Web essay at transformer-circuits.pub/2023/interpretability-dreams (Chris Olah, 24 May 2023), fetched 12 Nov 2026. It is the only version; there is no arXiv or proceedings version and no "Comments & Replications" section. I rendered the vault's figure PNGs for the two diagrams of the safety claim (fig08, fig09) and the universality and Branch Specialization figures (fig05, fig06).

**Blind summary.** (1) Question: what does the foundational work on superposition lay the foundation for, and how could a bottom-up method scale? (2) Method: an informal essay that mostly quotes earlier Circuits papers; no new experiments or measurements. (3) Main points: circuits as an "epistemic foundation" (top-down probing finds correlated computation, as in the dog-head footnote); larger-scale structure (feature families, equivariance, organization by weight structure, weight banding), shown mostly in vision models because superposition hides it in language models; universality (vision features across four models, induction heads, a SoLU "all caps" neuron called "limited universality"); a micro-to-macro bridge (the induction bump; speculation that every loss valley is "a shadow cast by some circuit"); AI-automated interpretability as an alternative with aesthetic and trust objections; a safety "north star" of enumerating features to support worst-case "never deliberately X" claims; beauty. (4) Limitation: by the author's account "almost definitionally extremely speculative and uncertain", an informal note where "Mistakes are very possible", conditional on resolving superposition. (5) Takeaway: resolving superposition could let interpretability scale and support worst-case safety claims.

**Where the note differed.** The note matched the summary well and kept the main hedges. It dropped several of the essay's own qualifiers: "can cause" became "cause"; the Branch Specialization result "appears to be implicitly present" became "found"; the "limited universality" label on the SoLU neuron; the "at least in some cases" hedge on feature families; the essay's concession that its approaches "will ultimately be insufficient" may be true; and the framing of the north star as one of many routes to safety. It also gave a specific mechanism for how superposition hides structure ("places related features as far apart as possible") that the essay does not state. The essay's sentence there is garbled ("put features which are as far apart in superposition"), and the note had filled the gap.

**Edits made.**
- "Circuits as an epistemic foundation": the strong claim is attributed to the essay ("you can truly determine whether statements are true"), with the quoted Zoom In passage's own limits ("much smaller in scope than overall model behavior", "perhaps").
- Feature families: added the essay's conclusion "seems likely to be true, at least in some cases".
- Weight structure: "found" changed to "suggested ... 'appears to be implicitly present'"; added that the main branch result needs built-in branches and breaks down in later layers "likely due to superposition"; described the figure (neurons of a vision model's first two conv layers arranged by singular vectors of the weights); replaced the invented "related features far apart" mechanism with the essay's "interfere as little as possible".
- Universality: the vision evidence is a figure of feature visualizations in four named models (visual comparison, not a measure); "form very consistently" for attention heads; "limited universality" for the SoLU neuron; conclusion "seems likely ... to at least some extent".
- Micro/macro: "can cause a visible bump"; a marked note-added sentence giving the induction-heads paper's own evidence strength (causal for small attention-only models, correlational for larger models with MLPs).
- Automated interpretability: added the essay's concession that its approaches may "ultimately be insufficient".
- End goals: the north star is "one of" many ways the field might help safety.
- Limitations: added the About section's "typical internet blog post" framing and that the essay has no measurements; a new bullet on Charbel-Raphaël's published critique (2023) and its author's 2025 review, including where the critique overstates the essay ("the plan" against "north star" and "a significant chance of not working"); a new bullet on later work (Towards Monosemanticity: relatively universal features between two one-layer models, feature splitting into families, Claude used for automated interpretability, and its own reservation about "delegating the understanding of AI to AI").
- Research question 3: corrected the list of the essay's language-model universality examples and noted the Towards Monosemanticity comparison (not renumbered).
- How it connects: added Towards Monosemanticity. References: added Towards Monosemanticity, In-context Learning and Induction Heads, and the critique.

**Sentence the authors would most object to.** Before: "Mechanistic interpretability, by contrast, allows claims to be checked, and for small enough circuits claims become questions of mathematics." That states as fact what the essay presents as an aspiration resting on a "perhaps". After: attributed to the essay, with the quoted passage's scope limit and "perhaps". Runner-up: "they cause a visible bump" (now "can cause").

**Skeptic's strongest objection.** The safety "north star" is enumerative safety, and enumerating features cannot rule out dangerous behavior that emerges from many features in combination, is not tied to any single feature, or is absent from the data the dictionary was trained on (Charbel-Raphaël 2023, and his 2025 review on SAEs). The note now gives the reader the facts to judge this: the essay's own hedges ("vague, highly speculative", "significant chance of not working", "very unclear" how "deliberate" would be captured), the two-step formalization, and the critique together with where it overstates the essay.

**Roles skipped.** Interpretability researcher partly: the essay has no internals evidence of its own. I applied it to the cited results (correlational versus causal for induction heads; universality shown by visual comparison). Methodologist: no measurements, so applied per cited result as the guide asks, as above.

**Pre-mortem.** Most likely way this note misleads: a reader quoting a section alone takes the essay's hopes (universality, a micro-to-macro theory, enumerating features for safety) as findings, or takes its cited evidence as stronger than it is. The edits put the essay's hedges and the strength of each cited result into the sections themselves.

**Checked against the source.** Intro: "almost definitionally extremely speculative and uncertain"; nearly all ideas previously articulated and surfaced "largely by quoting"; About: "Mistakes are very possible", "typical internet blog post". Terms: footnote numbering (1 dog head, 2 motif and structural phenomenon, 3 aesthetics), correct. Epistemic foundation: dog-head footnote; mathematics and assembly analogy; Olah et al. 2020 and Voss et al. 2021 quotations. Families: orientation, scale, hue, Multimodal Neurons, SoLU "token X in language Y" (Section 6.3.5). Universality figure: AlexNet, InceptionV1, VGG19, ResNetV2-50; curve and high-low frequency detectors. Scaling: "The conspicuous lump at 10^{-5} PF-days marks the transition from 1-layer to 2-layer networks" (Kaplan et al. Figure 13, as the essay quotes it). Automated: Bills et al.; four color theorem; correlated failure modes; quoted concession. Safety: "north star", "significant chance of not working", the two diagrams (for all "situations", "the model won't deliberately X"; there are no "features" "which cause the model to deliberately X", "Implicitly a claim about circuits it participates in."), "vague, highly speculative", "Strategic Picture". Beauty: closing quotation exact; footnote 3; The Bitter Lesson. Towards Monosemanticity quotations checked against its web text ("relatively universal", "split", "delegating the understanding of AI to AI may not be fully satisfying", Claude for automated interpretability). Induction heads abstract quotations checked against the arXiv PDF.

**Could not verify / not read.** "The 'strong' feature hypothesis could be wrong" (Lewis Smith, Alignment Forum, 2024) mentions Interpretability Dreams; downloaded but not read in full, so not cited. "Chris Olah's views on AGI safety" (LessWrong, 2019) found, not read. Which model the Branch Specialization unbranched experiment used is not stated in the essay's figure; the note says "a vision model".

**Inconsistency in the source (memo only).** The superposition sentence in "Feature Organization by Weight Structure" is garbled ("put features which are as far apart in superposition").

**Collection page / evidence map.** The collection page lists the note by title and date only. The evidence map does not cite it. No contradictions.

interpretability-dreams	research-1	hedges restored (can cause, appears, limited universality, may be insufficient); evidence strength of cited results; Charbel-Raphael critique and Towards Monosemanticity follow-up added


## privileged-bases-in-the-transformer-residual-stream

### Review memo: privileged-bases-in-the-transformer-residual-stream (Elhage, Lasenby and Olah, Transformer Circuits Thread, 16 March 2023)

**Verdict:** ship after fixes made.

**Version of record.** The web article at transformer-circuits.pub/2023/privileged-basis/index.html, the only full version (no arXiv or proceedings version; the anthropic.com research page is a summary). Read in full from the live HTML, with its eight charts read as images from the vault copies (Plotly charts with printed bar labels, except the rotation-loss chart, which prints none). No "Comments & Replications" section on the page. No version differences to report.

**Blind summary (written from the source before reading the note):**

1. **Question:** why are residual-stream outliers (Dettmers) aligned with the coordinate axes, when every read and write is a full-rank linear map and the stream should have no privileged basis?
2. **Method:** one 200M-parameter Anthropic model (d_model 1,280, ten layers per the charts); outlier count (|x| > 6 over a 128 x 1,024-token batch) and mean per-token kurtosis (3 expected without a privileged basis); a rotation-invariant RMSNorm variant; rotating the trained model's weights (20 random rotations); training with a shared fixed rotation or independent rotations between residual stream and layers.
3. **Results:** outlier dimensions 0, 0, then 22 to 69 by layer; baseline kurtosis 11 to 59 by layer, 3.0 after a random rotation; RMSNorm variant broadly similar (7.2 to 58); weight rotation changes loss by about 1e-5 nats against 3.02; rotated-training models match baseline loss, residual kurtosis 3.0, but the shared-rotation model is heavy-tailed in its computation basis (pre-MLP 41 to 62 after layer 0) and independent rotations stay near 3 (3.0 to 3.2).
4. **Main limitation:** one model size, one run per variant, no seeds or intervals; Adam is blamed by elimination, and the two experiments that would isolate it were not run; kurtosis 3 does not imply no privileged basis.
5. **Main claim:** the authors "provisionally conclude" that Adam's per-dimension normalization is to blame, after "confidently" ruling out LayerNorm and floating-point precision (the conclusion softens the latter to "fairly compelling ... not completely airtight").

**Where the note differed.** The note was accurate and well hedged on the Adam conclusion, but: it had no numbers from the charts (outlier counts, kurtosis by layer, size of the rotation effect); it said the RMSNorm model was "at least as heavy-tailed", stronger than the paper's "broadly similar ... if anything, even more heavy-tailed" and contradicted in the first two layers; it called the shared-rotation pre-MLP activations "about as heavy-tailed as the baseline's" (they are higher in layers 3 to 9); it headed the precision section "is not the cause" without the conclusion's "not completely airtight"; it did not say that no seeds, runs or intervals are reported, nor that the seed-noise comparison is unquantified; it had no later work.

**Edits made:**

- "A model and a measure": added the outlier-count chart's printed values (none in layers 0 and 1, then 22 rising to 69; ten layers).
- "The residual stream is far from rotation-invariant": added kurtosis by layer (11, peak 59, 17 in the last) and 3.0 after rotation; "confirms" now attributed to the authors.
- "LayerNorm is not the cause": replaced "at least as heavy-tailed" with the paper's words and per-layer values; added that the test removes LayerNorm's basis-dependent parts but keeps normalization, so it does not address normalization itself.
- Heading changed to "Floating-point precision is ruled out, with a stated reservation"; added the rotation chart's range read from the axis (marked as read, about -2e-5 to +6e-5 nats over 20 rotations) and that the seed-noise comparison is not given as a number.
- Rotated-training paragraph: training length (about 2B tokens, read from the loss-curve axis), the paper's "within noise" wording, residual kurtosis 3.0, pre-MLP values with the paper's own "very similar" quoted, independent-rotation values; interpretations attributed to the authors.
- New paragraph: the conclusion's hedge ("fairly compelling", "not completely airtight") beside the abstract's "confidently rule these out".
- Limitations: added "One run per variant, no intervals"; He et al. (NeurIPS 2024) on normalization layers and rotated-basis optimizers, with the metric difference; Caples and Neuhaus (LessWrong, 2024) Adam versus SGD test, with its conditions (12M, TinyStories, one run each, SGD 16x more steps, not peer reviewed).
- Research question 1: added a sentence on what has since been done and what remains (not renumbered).
- References: added He et al. (2024) and Caples and Neuhaus (2024).

**Sentence the authors would most object to.** Before: "its activations were at least as heavy-tailed, if anything more so" (stronger than "broadly similar", and false for layers 0 and 1). After: the paper's quoted words plus the per-layer values. Runner-up: the heading "Floating-point precision is not the cause", now carrying the authors' reservation.

**Skeptic's strongest objection:** the Adam attribution is by elimination from one 200M model with one run per variant and no reported variance, and it rests on a LayerNorm test that keeps normalization in place, while later work at larger scale implicates normalization layers interacting with diagonal optimizers. The note now gives the run count, the absence of intervals, what the RMSNorm test does and does not remove, and both later studies, so a reader can judge it.

**Roles.** Lead author: applied. Methodologist: applied (sample sizes, single runs, comparison basis, best-of-sweep not applicable; no grader). Interpretability researcher: applied in part; the paper makes claims about activation statistics, not features or circuits, and uses causal interventions on training (rotations, normalization swap) whose verbs the note now matches; no feature labels or mental-state language (last question: none present). Alignment researcher: skipped except for later work; no threat model or behavioral claim (it is a research model used to test a hypothesis about training dynamics, which the note says). Skeptic and future reader: applied.

**Pre-mortem.** A reader cites the note for "Adam causes residual-stream outliers; normalization does not". Most likely misreading: treating "LayerNorm is not the cause" as "normalization plays no role". Now scoped in the same paragraph and in Limitations with He et al.

**Checked against the source:**

- "The longer story": 20x outliers, Dettmers' definition; 1/sqrt(d) expectation.
- "The experiments" and "Measuring Outliers": 200M parameters, d_model 1,280, threshold 6, 128 x 1,024 batch, 20 to 60 typical; chart labels 0, 0, 22, 31, 36, 45, 46, 41, 44, 69.
- "Activation Kurtosis": footnote (the page's only footnote) on kurtosis >3 versus 3; chart labels 11, 59, 56, 41, 33, 28, 26, 25, 20, 17; after rotation 3.0 in all layers.
- "LayerNorm": RMSNorm formula, "performed identically", "broadly similar ... if anything, even more heavy-tailed"; chart labels 7.2, 32, 58, 57, 55, 47, 44, 43, 36, 45.
- "Verifying the model is basis-independent": 3.02 nats; chart of 20 iterations, axis about -2.2e-5 to 6.3e-5 (no printed values).
- "Optimizing in an arbitrary basis": two variants, "moderate evidence", "strong evidence", "very small"; residual kurtosis 3.0 all layers; pre-MLP baseline 10, 69, 61, 42, 49, 35, 21, 14, 9.7, 19; shared 5.8, 56, 62, 57, 56, 53, 52, 51, 41, 53; independent 3.2, 3.1, 3.1, then 3.0.
- "Conclusion": "fairly compelling", "not completely airtight", "push in the direction of suspecting the optimizer", "cannot claim to have conclusively put the blame on Adam", the two unrun experiments.
- "Loss curves": convergence "within noise" after about 1B tokens; x-axis ends at about 2B tokens.
- Links in the page: Framework #def-privileged-basis (supports the connection to A Mathematical Framework), arXiv 2208.07339 (Dettmers), Silverstein's precision post, RMSNorm arXiv 1910.07467.
- Mapping the Mind, "Features vs. Neurons": "to first approximation has no privileged basis (but see [20])", [20] = this paper. Circuits Updates (May 2023) lists the paper.

**Outside sources read in full:**

- He, Noci, Paliotta, Schlag and Hofmann, "Understanding and Minimising Outlier Features in Transformer Training", NeurIPS 2024 proceedings PDF: main text, Sections 1 to 6 and footnotes, and Appendix A.1 to A.2; other appendices not relied on and not read. Its description of this paper ("a similar result as Fig 8 using random rotations") checked against the paper: fair.
- Caples and Neuhaus, "Adam Optimizer Causes Privileged Basis in Transformer LM Residual Stream", LessWrong, 6 September 2024, with its comments (Gwern, Neel Nanda, others; Caples's reply that a switch from Adam to SGD would likely keep the privileged basis). Its description of this paper is fair.

**Could not verify / found but not read:** whether the rotated-training models used LayerNorm or the RMSNorm variant (the paper does not say; memo only). Not read: Bondarenko et al. (2023) "Quantizable Transformers" and Sun et al. (2024) "Massive Activations", alternative accounts of what outliers do; the LessWrong post "Content-based privilege: transformer residual streams" (lesswrong.com/posts/oouuz3EAb6dhN8WwY); the Caples and Neuhaus code repository.

**Collection page and evidence map:** no contradictions (the collection page only lists the note; the evidence map does not cite it).

privileged-bases-in-the-transformer-residual-stream	research-1	Chart values added; RMSNorm and pre-MLP comparisons restated at the paper's strength; precision verdict hedged; no runs or intervals noted; He et al. 2024 and Caples-Neuhaus 2024 added


## softmax-linear-units

#### softmax-linear-units (Softmax Linear Units, Elhage et al., Transformer Circuits Thread)

**Verdict:** ship after fixes made.

**Version of record read:** the web page at transformer-circuits.pub/2022/solu/index.html, downloaded 2026-11-12, all of it, including the later "Update" box (Section 3.4), the later "Caveat" box (Section 6.1), the "Follow-Up" box (Section 7.3), footnotes and author contributions. All 13 embedded figures extracted and Figures 4 and 9 read as images. The page gives "Published June 27, 2022"; the note's frontmatter and the collection page use 2022-06-17 (Anthropic's research-page date), and the note's References already record the difference. No arXiv or proceedings version exists to my knowledge (none found). There is no "Comments & Replications" section on this paper. The informal video linked from Section 6.3 was not watched.

**Blind summary (written before opening the note):**
1. Question: can an architectural change make transformer MLP neurons more interpretable without costing performance?
2. Method: SoLU(x) = x * softmax(x), followed by an extra LayerNorm; one SoLU and one baseline model at each size from 1 layer to 64 layers (~50B), same untuned hyperparameters; loss and seven downstream evals; blinded, randomized quick-look rating (authors as raters, 1-2 minutes, "80% of the strongest firings" rule) of 60 neurons per model at 5 sizes plus a 16L LayerNorm-only control (660 neurons).
3. Results: ~35% to ~60% interpretable for 1L-40L (1.7x); 64L only 33% vs 42%; LN-only control about halfway; performance within 0.95x-1.05x effective size; SoLU without LN costs the equivalent of a 30-50% smaller model; one stricter rater saw ~20% vs ~60%.
4. Main limitation: a top-activation, quick-look metric with no negative examples; the extra LayerNorm appears to let non-neuron-aligned features pass through small activations (informal, unblinded, one hand-sorted neuron); later Caveat says the authors became "more pessimistic about this metric".
5. Takeaway the authors want: architecture can substantially change interpretability at no performance cost, so designing for interpretability is a direction worth pursuing; and the LN result is "circumstantial" evidence for superposition.

**Where the note differed from the summary:** The note matched closely, including the later Caveat, the LN control, the rater disagreement and the "double-edged sword". It omitted: that there is one model per size and arm with no repeated runs or intervals, that Figure 4 prints no values, the binomial uncertainty at n = 60 (which makes the 64L gap about one standard error), the magnitudes in Figure 9, and that the Section 6.3 tour is non-comparative. Its heading "Performance is unchanged" was stronger than the paper's "approximately the same" / "roughly equivalent".

**Edits made:**
- Heading "Performance is unchanged" -> "Performance is roughly unchanged"; "match" -> "roughly match"; added one run per size and arm, no intervals, no hyperparameter scan for either architecture.
- Added per-size values read from Figure 4 (which prints none): SoLU ~57-63%, baseline ~32-40% at 1L-40L; LN-only ~47% (one model, 60 neurons).
- Added note's own arithmetic: standard error of a difference at n = 60 is ~9 points; 64L gap ~1 SE, smaller-size gaps ~2 to 3.5 SE; attributed the "real effect" argument to the consistency the authors cite.
- Added that the paper's wording implies three evaluators.
- Section 6.3 lead-in: "most of which" the authors could not find before (paper: "most of what we describe"), and that the tour is not compared with baselines or systematic.
- Figure 9: added values read from the figure (lowest-activation examples ~43% inconsistent post-LN vs ~15% pre-LN, one neuron) and that the wider claim rests on the authors' "strong impression".
- Added a paragraph on outside commentary (Gwern's comment of 5 July 2022 on Burget's LessWrong link post; Burget's "Interpretability isn't Free", 4 August 2022), labeled as arguments, not re-tests.
- RQ3: "shows only for one hand-sorted neuron" -> "measures only for one hand-sorted neuron" (number unchanged).
- References: added the two LessWrong posts.

**Sentence the authors would most object to:** before, "SoLU models with the extra LayerNorm match the baselines at every size" under the heading "Performance is unchanged" (the paper hedges: "approximately the same", "roughly equivalent", differences "more likely than not to be random noise"). After: "roughly match", with the one-run, no-interval condition stated. A second candidate, the 64L figures stated without uncertainty, is now accompanied by the standard-error arithmetic, marked as ours.

**Skeptic's strongest objection:** The metric rewards exactly what SoLU's lateral inhibition is built to produce (clean top activations), so the headline gain may measure a sharpened surface while the computation moves into rescaled small activations that the metric never inspects, as the authors' own later Caveat and Section 6.4 concede. The note equips the reader: it reports the Caveat verbatim, the LN smuggling evidence with its informal status and numbers, the absence of negative examples, and now Gwern's published version of the objection.

**Roles skipped:** none. Interpretability role applies (claims about neurons; evidence is correlational/observational dataset-example inspection, no ablations; the note's verbs are appropriately weak). Alignment role: no threat model beyond the general safety motivation of Section 1 and 8; research models only, no claim that production models use SoLU; the note does not imply otherwise.

**Pre-mortem:** a reader cites "SoLU raises interpretable neurons from 35% to 60%" as a property of SoLU neurons in general. Most likely cause: missing the metric's limits (top activations only, 1-2 minute look, later author pessimism) and the n = 60 uncertainty. Checked: the Caveat is in the note, and the edit now puts sample size and uncertainty next to the numbers.

**Numbers and quotes checked against the source:**
- Section 2 / 6.2: 35% -> 60%, ~25 points, 1.7x; 64L 42% vs 33%; one annotator ~20% vs ~60% vs others ~40% vs ~60%; LN-only "about halfway". Figure 4 read as image (no printed values).
- Section 4.2: SoLU(4,1,4,1) ~ (2,0,2,0); (4,0,0,0) ~ (4,0,0,0); (1,1,1,1) ~ (1/4,...). GeLU ~ sigmoid(1.7x)*x.
- Section 4.3: 30-50% smaller without LN, larger models more affected; quote "may allow superposition to be smuggled through in smaller activations" exact; footnote 2 (pre-LN activations interpreted) confirmed as the second footnote.
- Section 4.4 blocked softmax/LN; Section 5: 0.95x-1.05x, ±0.01 nats, total 1.6-3 nats, 50B at 1.01x, arithmetic better/TriviaQA worse, <1% slowdown, seven tasks, no hyperparameter scan.
- Section 6.1: ~20 snippets, 1-2 minutes, quote "80% or more of the strongest firings can be explained by a single rule or category" exact (the paper's continuation is the apple/music example), 60 x 2 x 5 = 600, +60 = 660; Caveat quote "Since publication, we've become more pessimistic about this metric." exact.
- Section 6.3: base64 neuron, "die" in German/Dutch/Afrikaans, "st" -> "rag", people-counting neuron, neuron splitting, families; 6.3.6 low-confidence statement.
- Section 6.4: ~1000 examples, informal, not blinded; "double-edged sword". Figure 9 read as image.
- Section 8: "the first real (albeit circumstantial) evidence" exact; Section 2 "moderate evidence"; context length 8192, rotary, dense+sparse attention, more books; 50B transition.
- Gwern quotes ("Extremely concerning for safety"; "elsewhere out of sight") checked against the comment text.

**Inconsistencies inside the paper (memo only):** Figure 9's caption label in the text reads "Fraction of neurons inconsistent with primary hypothesis", while the plotted figure's own title and description say fraction of *examples* (one neuron). Section 8 says SoLU "appears to provide a very strong gain at 12 billion parameters"; Figure 4 labels the 40L model "13b params" (rounding). Figure 4 labels the 64L model "52b parms", the text "50 billion".

**Could not verify / found but not read:** the informal SoLU video (YouTube, linked in Section 6.3) and the companion "mech-interp-essay" note; Burget's post says that in the video speakers are less careful about claims ("everyone on the team independently agreed that these are just night and day different to look at") but I did not watch it, so the note does not use it. A LessWrong "minor interpretability exploration" post (wMn9wSxzSs3uHiAmu / S76fyabDPySQgh9G3) reportedly found SoLU without LN gave more superposition in a toy setting; found by search only, not read. Michael Nielsen's Twitter thread mentioned by Burget, not read. Neel Nanda's public SoLU models (TransformerLens) not examined.

**Collection page / evidence map:** no statement contradicted. The collection page lists the item under 2022-06-17 (Anthropic's research-page date; the paper's page says 27 June 2022); unchanged and already explained in the note's References. The evidence map does not cite this note.

softmax-linear-units	research-1	run count and n=60 uncertainty, Fig 4/9 values marked as read, "roughly unchanged", outside commentary (Gwern, Burget)


## superposition-memorization-and-double-descent

#### superposition-memorization-and-double-descent (Henighan et al., Transformer Circuits Thread, 5 January 2023)

**Verdict:** ship after fixes made.

**Version of record read:** the web page at transformer-circuits.pub/2023/toy-double-descent/index.html, downloaded 2026-11-12, in full: main text, all footnotes, the "Comments & Replications" section (Jermyn replication, Hobbhahn replication, Jermyn's two extensions, Olah's MNIST comment with Hobbhahn's reply, Olah/Henighan optimization-failure comment), author contributions and the appendix on weight decay and epochs. All 20 embedded figures extracted; the main dataset-size figure, the parameter-norm figure, the (T, m) heatmap and both appendix figures read as images. The movie (b4_T_10k.mp4) was not viewed. No arXiv or proceedings version. Companion: the LessWrong link post by LawrenceC (5 January 2023) and all its comments, read in full (Olah, Neel Nanda, nostalgebraist, ryan_greenblatt).

**Blind summary (written before opening the note):**
1. Question: what does the toy ReLU-output superposition model do when trained on finite datasets, and is memorization a form of superposition?
2. Method: n = 10,000 features, S = 0.999, inputs normalized to unit length, tied weights, m = 2 hidden dims (and m up to 16), T from 3 to 1M and infinity; 50k full-batch AdamW steps, warmup + cosine, weight decay 1e-2; mean of 4 dataset seeds per T; in some experiments best-of-N initializations by training loss; hyperparameters "carefully" tuned to elicit the behavior.
3. Results: small T, training-example hidden vectors form T-gons (dimensionality m/T) while features look messy; large T, a pentagon of 5 features; in between, a test-loss bump (~1.015 at T = 2k for m = 2, read from figure) = data double descent without label noise; across (T, m), regions where more data or a bigger model hurts (peak ~1.55 at m = 4, T = 5k); bump grows with training steps, vanishes at weight decay 1.0.
4. Limitation: toy model, "very preliminary", hyperparameter- and optimization-sensitive (m = 2 failures), no error bars, transition location not reproduced by the external replication.
5. Takeaway: memorization can be understood as "single data point features" in superposition; double descent marks the switch between the two regimes.

**Where the note differed from the summary:** The note was accurate and already reported best-of-N selection and the comments. It omitted: the authors' statement that eliciting the behavior "required careful tuning of hyperparameters"; the size of the bump and the trivial-loss baseline (loss 1 for an all-zero output, so the generalizing regime is only ~0.999 and several small-T losses exceed the bump); that no spread is shown; that the two analytic results describe idealized solutions (b = 0 called "clearly unrealistic"); that the norm figure shows a plateau from ~T = 50 to 500 rather than the text's "peaking around T=30"; that two of the comments are by the authors; the forum discussion on whether data point features are "memorization"; Hobbhahn's mentorship tie to Olah and Jermyn.

**Edits made:**
- Summary: "replicate the result" -> "replicate the result qualitatively".
- Setup: added that the paper does not say which experiments used best-of-N initializations, or how many.
- Weight norms: attributed "peak at around T = 30" to the text, added the figure's plateau (~T = 50 to 500, read from figure), marked the T-gon and sqrt(5) analyses as idealized, quoted "clearly unrealistic" for b = 0.
- Double descent: added mean-only (no spread over 4 datasets), bump ~1.015 at T = 2,000 read from figure, our arithmetic that all-zero output gives loss 1, generalizing regime ~0.999, small-T losses above the bump (T = 3 and 10 off the plot).
- Heatmap and appendix: added peak ~1.55 (m = 4, T = 5,000) and ~1.9 at 100k steps vs ~1.25 at 50k, read from figures; added that the bump is setting-dependent.
- Comments section intro: invited outside researchers, plus two comments by the authors themselves.
- Hobbhahn bullet: cited his post by date and noted it was produced in the SERI MATS program with Olah and Jermyn among mentors.
- Limitations: new "Tuned to elicit" bullet (author-contribution quote, footnote 3 quote, Olah's 5 January 2023 forum comment, unreconciled); "No spread across runs" added; new "What counts as memorization" bullet (nostalgebraist's 6 January 2023 objection and Olah's reply).
- References: added the LessWrong link post and Hobbhahn's post.

**Sentence the authors would most object to:** probably none strongly; the closest was the plain statement that norms "peak at around T = 30, fall rapidly in the middle regime", which is their own text but does not match their figure; now attributed to the text and paired with the figure's reading. The added "Tuned to elicit" bullet sets the authors' contributions statement beside Olah's forum comment without adjudicating.

**Skeptic's strongest objection:** The "double descent" is a ~1.5 percent bump above a trivial all-zero baseline in a hand-tuned, tied-weight toy with orthogonal-by-construction data and selected runs, and the "generalizing" solution beats that baseline by only about 0.1 percent, so the mechanistic theory of memorization it motivates rests on a regime chosen to make it visible. The note now equips the reader to judge this: the bump size and baseline, the tuning and run-selection statements, the footnote on setup choice, the replication's shifted boundaries and the nostalgebraist/Olah exchange are all reported.

**Roles skipped:** interpretability researcher's causal-evidence questions mostly do not apply (a toy model with known ground-truth features; the claims are geometric descriptions of trained weights, not ablations); kept the mental-state check (none used). Alignment role: no threat model in the paper beyond the motivation of understanding memorization; Olah's MNIST comment and forum comment connect it to mechanistic anomaly detection, which the note reports as his suggestion.

**Pre-mortem:** a reader takes "double descent occurs at the transition" as a robust, sizable effect and builds on it. Most likely cause: the note gave no magnitude, baseline or setting-dependence. Now fixed: magnitudes read from figures, the loss-1 baseline, weight-decay and step dependence, and the replication's 5,000-fold larger middle-regime losses.

**Numbers and quotes checked against the source:**
- Setup: n = 10,000, S = 0.999, uniform [0,1], unit norm; ReLU output model, Xavier init, MSE, I_i = 1; 50,000 full-batch AdamW steps, 2,500-step warmup to 1e-3, cosine to zero; weight decay 1e-2; best-of-N by training loss "in some experiments"; less sensitive for m > 3.
- Dimensionality definition and m/T; pentagon dimensionality below 2/5, 9,995 other features; norms "peaking around T=30" (text) vs figure; sqrt(5) ~ 2.2; "very preliminary"; "naive mechanistic theory"; footnote 3 (orthogonal, similar magnitudes) confirmed as third footnote.
- Four dataset seeds per T; no label noise; 10,000 features into 2 neurons; four models per (T, m); appendix m = 4, weight decay 1e-2 to 1.0, more epochs larger bump.
- Comments: Jermyn T = 20,000 vs 5,000, ~100 vs ~700, 5,000 vs ~1.01, bias norms ~3x; authors' reply; Hobbhahn 10x reductions, other losses, ReLU; Jermyn weight decay vs T(1-S), ~10 occurrences; repeats 2-3, >5, R > T/N, R = 0.4 T/N line; MNIST 512 units, ~100x; two circles.
- Quotes: "Actually eliciting this behavior required careful tuning of hyperparameters" (Author Contributions); "is chosen to produce the most extreme version of the phenomenon" (footnote 3); "clearly unrealistic"; Olah "which wasn't specifically tuned for overfitting / memorization" (forum, slash spacing as rendered); nostalgebraist "more memorizing, less generalizing".
- Connections verified: Toy Models of Superposition's comments include Hobbhahn's replication of "most findings" of this paper; Towards Monosemanticity: "This seems like an example of the mechanistic theory of memorization we described in Henighan et al."; Circuits Updates May 2023 discusses the two-circle phenomenon.

**Inconsistencies inside the paper (memo only):** the text's "peaking around T=30" vs the norm figure's plateau to ~T = 500 (Jermyn's comment also describes the paper's figure as "more of a plateau"); the heatmap's m = 4, T = 5k cell (~1.55) vs the appendix's m = 4, weight decay 1e-2, 50k-step peak (~1.25) for nominally the same settings (the heatmap averages four models; the appendix does not say).

**Could not verify / found but not read:** the T = 10,000 training movie; the Colab notebooks linked from the paper; Hobbhahn's second post "More findings on maximal data dimension" (found, not read; the note only says Hobbhahn "reports replicating" the MNIST result, which is from the paper's comment itself). Zhang et al.'s counterfactual memorization (cited in nostalgebraist's comment) not read.

**Collection page / evidence map:** no statement contradicted; the collection page only lists the title and date, and the evidence map does not cite this note.

superposition-memorization-and-double-descent	research-1	bump size vs loss-1 baseline read from figures, tuning/run-selection caveats, idealized analytics marked, forum exchange and Hobbhahn mentorship tie


## Final check

### Final check: interp-early (8 notes)

Worktree: wt-lib-interp-early (branch lib-interp-early). Downloads in `dl/interp-early-check/`.

#### 1. Outside sources (all downloaded and read for the cited claims)

- **Crosbie and Shutova, arXiv 2407.07011v3 (2 April 2025).** Verified: Llama-3-8B and InternLM2-20B; mean ablation of top 1% and 3% heads by prefix-matching score; random-head control drawn from the same layers (Section 4.3); Table 1 Repetition ten-shot 91.3 full, 59.7 with 1% induction heads, 85.9 with 1% random; caption "zero-shot performance ... ~50% in all tasks"; Limitations: prefix-matching proxy, cannot test whether induction heads are the only mechanism. Reference details correct (year 2024 for v1, v3 dated 2 April 2025, both stated).
- **Yin and Steinhardt, arXiv 2502.14010v1 (19 February 2025).** Verified: 12 models, 70M to 7B (Pythia, GPT-2, Llama 2, Table 2); FV score by mean activation patched into prompts with shuffled labels (Section 2.2); ablation with exclusion, induction ablation "comparable to random ablations in models exceeding 1B parameters"; token-loss difference: induction ablations matter more "in models with over 345M parameters" (Section 4, Figure 4); "token-loss difference" naming; precursor speculation (Sections 5 and 6); Section 2.1 says Olsson et al. "studied small attention-only models (1-3 layers)". All as the note says.
- **Adam Scherlis's replication** (ICL paper, Comments & Replications). Verified: two-layer attention-only, previous-token heads in layer 0, induction in layer 1; 99%, about 65%, additional 10% for [A][B][C]...[A][B] matches; QK "dominated by K-composition with the previous-token head". Both notes (framework and ICL) correct.
- **He, Noci, Paliotta, Schlag and Hofmann, arXiv 2405.19279v2 (NeurIPS 2024 camera-ready).** Verified: removing trainable Norm weights still gives outlier features and "Elhage et al. performed a similar experiment, and drew the same conclusion" (Section 3); OP block "greatly reduces OFE" (Section 3); SOAP and AdaFactor in Shampoo's eigenbasis mitigate OFE even with Pre-Norm (Section 5, Figure 8); footnote 10 attributes extreme OFs to Pre-Norm plus diagonal adaptive optimizers; "Elhage et al. [14] show a similar result as Fig 8 using random rotations"; kurtosis over neuron activation RMS across inputs (Eq. 1). Reference details correct.
- **Caples and Neuhaus, LessWrong, 6 September 2024.** Verified: authors Diego Caples and Rob Neuhaus (both named in the post); 12M model on TinyStories; Adam excess kurtosis over 100, SGD with momentum about 0; "Adam takes ≈16x fewer steps"; "We conclusively show". No multiple runs reported.
- **Charbel-Raphaël, "Against Almost Every Theory of Impact of Interpretability", LessWrong, 17 August 2023.** Verified: "enumerative safety ... stated in terms of circuits rather than features"; "the plan is to solve superposition"; feature not inherently dangerous, "feature ... still not defined", dangerous properties are "high-level behavioral abilities". Review is the author's comment of 4 January 2025 on the post: "I was too confident", "it's very unclear how to make enumerative safety arguments with SAEs" (exact).
- **Burget, "Anthropic's SoLU (Softmax Linear Unit)", LessWrong, 4 July 2022, with Gwern's comment (5 July 2022 UTC).** Verified: "Extremely concerning for safety", "elsewhere out of sight". **"Interpretability isn't Free" (4 August 2022)**: "While holding model size and architecture fixed, you ought to expect interpretability to cost performance", conditional on the superposition hypothesis. Correct.
- **LawrenceC link post (5 January 2023) and comments.** Verified: Olah 5 January, "which wasn't specifically tuned for overfitting / memorization"; nostalgebraist 6 January, "more memorizing, less generalizing", parsimony argument (fewer features when T < N); Olah's reply. **Corrected:** the note had Olah say only the feature solution "beats the trivial loss on test data"; his words are that it generalizes, gets lower test loss and is "the only version that does better than random". Sentence now quotes him.
- **Hobbhahn, "More findings on Memorization and double descent", LessWrong, 1 February 2023.** Verified: "Produced as part of the SERI ML Alignment Theory Scholars Program - Winter 2022 Cohort"; thanks "Evan Hubinger, Neel Nanda, Adam Jermyn and Chris Olah for mentorship and feedback".
- Framework note's two new source details also checked against the web page: "The training dataset is as described in Kaplan et al." with citation key askell2021general; sinusoidal embeddings added "immediately before multiplying by W_Q and W_K".

#### 2. Spot-checks (all held)

1. **ICL Argument 2 table.** Small attention-only and small with MLPs: "Medium, Interventional" for both "Contributes Some" and "Contributes Majority"; large models "Weak, Interventional" for both; "makes a bigger difference for smaller models". Corrected note text is right. Also confirmed "by far our strongest evidence", "over 75% of final in-context learning", "naively", introduction's "appear to be the primary source of in-context learning", "suggests" in Safety Implications.
2. **SoLU Figure 4 readings and SE arithmetic.** Rendered Figure 4: SoLU about 57, 62, 57, 63.5 (1L to 40L), 42 (64L); baseline about 31.5, 31.5, 40, 33, 33; LN-only about 47. Note's "57 to 63" and "32 to 40" hold. SE of a difference at n = 60: sqrt(0.6*0.4/60 + 0.35*0.65/60) = 0.088, and 0.088 for 42 vs 33; so about 9 points, 64L gap about 1 SE, smaller-size gaps 17 to 30.5 about 1.9 to 3.5 SE. Holds. Figure 9: about 0.43 post-LN vs 0.15 pre-LN at the weakest bin; holds.
3. **SMDD bump and baseline.** Rendered main figure: peak about 1.015 at T = 2k; generalizing regime about 0.999; T = 8 about 1.018, T = 15 about 1.022, T = 3 and T = 10 off the top (1.02+). Unit-norm inputs make all-zero loss 1 (consistent with the plotted values near 1 and with Olah's "better than random"). About 1.5% above trivial: holds. Parameter-norm figure: rise to about T = 50, flat to about T = 500; holds.
4. **Privileged bases quotations.** "broadly similar to the reference model, and, if anything, even more heavy-tailed"; abstract "We confidently rule these out"; "fairly compelling", "not completely airtight"; "very similar to the baseline model, in terms of the heaviness of its tails"; "much larger noise from e.g. different random seeds"; "what we believe is within noise"; "the effect is very small". All exact.
5. **Framework note's new hedges.** "often (though not always)", "pretty strong evidence" (on a random sequence repeated three times), Olah's February 2023 "We speculated this was due to the phenomenon of superposition" and "alternative theories competing with superposition". All exact.

#### 3. Consistency

- Collection page, "How the notes are written". Before: "Where the paper reports a result only as a plot, the note describes the trend and gives the figure number rather than reading values off the plot." After: "Where the paper reports a result only as a plot, the note describes the trend and gives the figure; values the figure prints as labels count as reported, bar heights taken from a paper's LaTeX source are labeled as such, and a value read from an unlabeled plot is marked as read from the figure." (Aligns with guide version 3; this thread's notes read values off Figures 4 and 9 of SoLU and SMDD's figures.)
- By-year entries for the eight notes are title, team and date only; nothing contradicted. The SoLU date 2022-06-17 matches the collection's rule (header date is Anthropic's listing date) and the note's References explain the 27 June page date.
- Evidence map (`written-principles-and-model-behavior.md`) cites none of these notes; no research-question citations to check.

#### 4. Style and tests

- No em-dashes added in the diff; no nested lists; links resolve (checks.py).
- test_search: 471 articles, 0 failures. test_parity: 1518 queries, 0 differ. checks.py: CHECKS OK (485 pages, 629 assets, no missing, no nested-list or em-dash warnings). Run after both edits.

#### Ledger lines (pages changed that are not thread notes)

anthropic-research	research-1	"How the notes are written": plot-reading sentence aligned with guide v3 (printed labels, LaTeX bar heights, values read from unlabeled plots marked)


