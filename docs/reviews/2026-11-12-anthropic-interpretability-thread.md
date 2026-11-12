# Review memos: Interpretability: features, circuits and what they show about model behavior thread

Reviews of the notes in the Anthropic Research collection's Interpretability: features, circuits and what they show about model behavior thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## decomposing-language-models-into-understandable-components

### Review memo: decomposing-language-models-into-understandable-components (Anthropic, anthropic.com, 5 October 2023)

**Verdict:** ship after fixes made.

**Version of record.** The live anthropic.com post (fetched 12 November 2026), compared with the vault extract (fetched May 2026): text identical. The post's figures are images (rubric histogram, automated-interpretability histogram, pinned-sampling example) taken from the paper; no numbers in the text. The Alignment Forum linkpost by Zac Hatfield-Dodds reproduces this post's text. The underlying paper is Towards Monosemanticity (reviewed separately).

**Blind summary:**

1. **Question:** neurons have no consistent meaning; is there a better unit of analysis?
2. **Method (as the post describes it):** dictionary learning decomposes a 512-neuron layer into more than 4,000 features (linear combinations of neurons).
3. **Results (as the post states them, without numbers):** blinded human evaluator rates features far above neurons; LLM-written descriptions predict features better; activating a feature steers output; features "largely universal between different models"; dictionary size as a resolution "knob".
4. **Limitation stated:** the method has been shown on a small model; scaling to frontier models is the next challenge.
5. **Main claim:** "the next primary obstacle to interpreting large language models is engineering rather than science."

**Consistency with the paper note.** The two notes do not contradict each other. The post's claims are each true of the paper but broader in wording; the note now attaches the paper's scope to each: "a blinded human evaluator" is one author; "another model" scoring descriptions is Claude in a new interaction after Claude 2 wrote them; steering is shown by example; "different models" are two seeds of the same architecture and data, which the paper calls "the most minimal version of universality one could hope for"; "more than 4000 features" includes 460 the paper excludes.

**Edits made:**

- 4,096 features: added the one-layer model, the 460 excluded features, and that "invisible in individual neurons" is demonstrated for the detailed features.
- Evidence list: each bullet now carries the paper's scope (rater, explainer and predictor model, steering by example, seed-level universality with the paper's quote).
- Added that the post omits the paper's caveats, naming the shuffled-weight control's higher median automated score, with a pointer to the paper note.
- Rubric score given as "12 of a possible 14".

**Sentence the authors would most object to.** None in the note overstated the post; the risk was the reverse, the note repeating the post's broad wording ("largely shared between different models") as if it were the paper's finding. After: the bullet gives the paper's own description of the comparison.

**Skeptic's strongest objection:** the post presents a single-author rating and a self-scored automated metric as validation and states universality "between different models" from two seeds of one architecture, while closing on a claim that the remaining problem is engineering, a framing that serves the publisher's research agenda. The note equips the reader: it now gives the paper's conditions beside each claim and points to the caveats in the paper note.

**Roles skipped:** methodologist and interpretability roles applied only through the paper (the post reports no measurements; the note says so). Alignment: the post's motivation (monitor and steer from the inside; "enterprise and societal adoption") is reported in "The framing".

**Pre-mortem.** A reader quotes the post's "features ... are largely universal between different models" from this note as a cross-architecture finding. Fixed in the bullet.

**Checked:** every sentence of the post against the live page; 512 neurons, "more than 4000", the five example properties, the "knob" quote, the closing quote; the paper's Global Analysis, Universality, Automated Interpretability appendix and Randomized Transformer appendix for the added conditions.

**Could not verify / not read:** the post's images were not fetched (they reproduce paper figures already checked).

**Collection page / evidence map.** No contradiction. The evidence map does not cite this note.

decomposing-language-models-into-understandable-components	research-1	Interpretability thread review: each summarized claim given the paper's scope (single-author rater, Claude scoring Claude, seed-level universality, 460 excluded features); consistent with the paper note


## mapping-the-mind-of-a-large-language-model

### Review memo: mapping-the-mind-of-a-large-language-model

**Verdict:** ship after fixes made.

**Version of record.** Templeton, Conerly et al., "Scaling Monosemanticity: Extracting Interpretable Features from Claude 3 Sonnet", Transformer Circuits Thread, 21 May 2024 (web paper, no arXiv version, no conference version found). Read in full from the vault extract (which contains the full paper text, main text plus appendices "Methodological Details", "Ablations and Attributions", "More safety-relevant features" and footnotes; figures are not in the extract) and checked against a fresh download of the live page (12 Nov 2026): no update notice, erratum or changelog found. The anthropic.com post was read in full. Differences between versions: the post is stronger in places ("validates that they ... causally shape the model's behavior"; "the features are likely to be a faithful part of how the model internally represents the world"; feature neighborhoods "might be the origin of Claude's excellent ability to make analogies"); the paper is more hedged. The note already follows the paper. Appendix gives attribution/ablation correlation as "about .81"; main text says 0.8.

**Blind summary (written before reading the note).**
1. Question: do sparse autoencoders scale from a one-layer toy model to a production model (Claude 3 Sonnet 3.0, fine-tuned)?
2. Method: three SAEs (1M, 4M, 34M features) on the middle-layer residual stream, trained on Pile/Common-Crawl-like text without dialogue or images; scaling laws pick steps and learning rate; Claude 3 Opus autointerpretability; steering by clamping features (error term kept).
3. Results: under 300 active features per token, at least 65% variance explained; dead features 2/35/65%; 82% of features have best-neuron correlation at most 0.3; ~60% of London boroughs found; features multilingual and multimodal; steering changes behavior (Golden Gate 10x); safety-relevant features found and steerable; attribution tracks ablation (r ~0.8) but activation does not (0.12).
4. Limitation: no ground-truth objective; orders of magnitude short of all features; steering evidence is qualitative single examples; the paper says it does not show features are useful for safety.
5. Takeaway: SAEs scale and yield abstract features that both respond to and causally affect behavior in a production model.

Where the note differed: it matched on all main numbers. It lacked (a) the model version, (b) the selection caveat on the four worked examples and the unmeasured sensitivity, (c) the qualitative, single-example nature of every steering result, (d) the 0.12 activation/ablation contrast, (e) the frequency-proxy caveats; and it used "depends on" (causal) for a relationship the paper calls "closely tied" and "appears to be systematic".

**Edits made.**
- Model identified as the 3.0 version of Claude 3 Sonnet, released 4 March 2024, the fine-tuned production model (footnote 1).
- Four worked examples: grader (Claude 3 Opus, with a manual spot-check), selection for straightforward interpretations and non-representativeness, unmeasured sensitivity, and hand-curated (not random) image examples added.
- Frequency/coverage: "depends on" replaced by the paper's "closely tied with" / "systematic relationship"; 100 to 200 concepts per category; search-proxy frequency with false positives; model-data vs SAE-data frequency confound.
- Attribution/ablation: located the 0.8 (0.81 in appendix) to the two case studies and added the 0.12 activation/ablation correlation.
- Few-shot steering comparison: marked qualitative, hand-tuned, sweeps "not systematic".
- Safety-relevant features: added that every steering result is an example output, with no success rates, sample counts or prompt counts reported, and that code rewriting is prompt-sensitive.
- Secrecy feature: "led the model to plan ... to lie" replaced by the observed output (scratchpad text saying it would lie and keep a secret) with "plan to lie" quoted as the paper's words.
- Deception case study: single prompt, feature label attributed to the authors ("internal conflicts and dilemmas"), the openness-and-honesty feature result added, no test on other prompts.
- Limitations: added Robert Huben's published commentary (3 June 2024) with three objections, marked as his readings; reference added.

**Sentence the authors would most object to.** Before: "a secrecy feature at 5 times led the model to plan, in a scratchpad, to lie to the user;" (actually close to the paper's own words, but stated as our observation). The stronger candidate was "whether a concept has a feature depends on its frequency in the training data", which turns a correlational, proxy-measured relationship into a causal one. After: "whether a concept has a feature is 'closely tied with' its frequency in the training data ... Frequency was estimated by a text search in a proxy ... the authors cannot say which of the two frequencies matters."

**Skeptic's strongest objection.** Feature labels come from top-activating examples graded by Anthropic's own model, and the causal evidence is a handful of hand-picked steering demos at 5 to 20 times natural activation with no rates or controls, so the paper shows that SAE directions can push behavior, not that the labels describe what the features do in normal operation. The note now equips the reader: grader, selection, unmeasured sensitivity, out-of-range clamping, the absence of rates, Huben's weak-activation objection, and RQ6 on out-of-range clamping.

**Roles skipped.** None. Normative-document questions do not apply.

**Pre-mortem.** Most likely way the note misleads: a reader cites a safety-relevant steering example (scam email, secrecy, deception correction) as a demonstrated, general capability. Checked first; fixed by adding the single-example, no-rate caveat to the section and the single-prompt caveat to the deception paragraph so each stands alone.

**Numbers and quotes checked against the source.**
- Intro/summary: post quote "the first ever detailed look inside a modern, production-grade large language model" (exact).
- Three dictionaries: 1,048,576 / 4,194,304 / 33,554,432 features; L1 coefficient 5; residual stream rationale; middle layer; training data without Human/Assistant or images. All match ("Our SAE experiments", "Sparse Autoencoders", Limitations).
- Scaling laws: power-law loss vs compute, features grow somewhat faster than steps; 34M steps chosen by scaling laws. Match.
- Assessment: about 1,000 activations scored on a 0 to 3 rubric by Claude 3 Opus; 100 random features vs 100 random neurons. Match.
- SAE quality: fewer than 300 active features, at least 65% variance, dead 2%/35%/65% on 10^7 tokens. Match.
- Golden Gate multilingual Wikipedia sentences: Chinese, Japanese, Korean, Russian, Vietnamese, Greek. Match.
- Code error feature: Python, C, Scheme; not English typos. Match. Addition feature and composition. Match.
- Features vs neurons: 82%, 0.3. Match.
- Neighborhoods: Alcatraz, Presidio, Lake Tahoe, Yosemite; immunology clusters; inner conflict subregions; San Francisco feature splits 1 -> 2 -> 11. Match.
- Coverage: ~60% of London boroughs; ~12M alive features in 34M; 50% threshold slightly below 1/alive features; billion-token inference. Match.
- Multi-step: top five features by ablation; Lakers 70th, California 97th (note gives only Lakers); 3 of top-10 active in top-10 ablation; 0.8 / .81 / .12; "somewhat cherry-picked". Match.
- Steering: Golden Gate 10x, transit 5x; code error positive/negative; -10 to 10 typical; ~100x nonsense; seven-case comparison, two similar (gender bias, agreement), five feature-only (secrecy, sycophancy, code errors, self-improving AI, methamphetamine). Match.
- Safety features: unsafe code 5x buffer overflow; sycophancy 5x roses; secrecy 5x scratchpad; hatred 20x "unnerving"; nurse completion; inner conflict 2x. Match. Quote "there's a difference (for example) between knowing about lies, being capable of lying, and actually lying in the real world" exact.
- Self-representation: assistant feature at -2x; weather control; feature list. Match.
- Post quotes: "overcomes Claude's harmlessness training", "doesn't tell us how" (post: "doesn't tell us _how_ it uses them"). Match.
- Huben: 7/22, 0.3 correlation argument, "<10%" eyeballed; date 2024-06-03 from the Substack page metadata.

**Not verified / sources found but not read.**
- Values in figures (specificity distributions, scaling-law plots, interpretability comparison) were not read: the extract drops figures and the note reports none of their values.
- Joseph Bloom, "Quick Thoughts on Scaling Monosemanticity" (LessWrong): found, not read (GreaterWrong rate-limited).
- Google DeepMind's "Negative Results for SAEs on Downstream Tasks" (Alignment Forum, March 2025) and Heap et al. on SAEs interpreting randomly initialized transformers (2025): known by title, not read; not cited.
- No Anthropic-author forum post for this paper was found.
- The note's links to "using-dictionary-learning-features-as-classifiers" and "evaluating-feature-steering" are described "by their titles"; I did not read those notes (out of scope).

**Statements elsewhere that my edits contradict.** None. The collection page (anthropic-research, line 104) and the evidence map (written-principles-and-model-behavior, line 432) remain consistent with the note.

mapping-the-mind-of-a-large-language-model	research-1	Model version; selection, grader and sensitivity caveats; steering results flagged as single examples without rates; frequency claim softened to paper's wording; secrecy and deception wording; Huben critique added.


## towards-monosemanticity

### Review memo: towards-monosemanticity (Bricken, Templeton, Batson et al., Transformer Circuits Thread, 4 October 2023)

**Verdict:** ship after fixes made.

**Version of record.** The web paper at transformer-circuits.pub/2023/monosemantic-features (read in full: main text, Comments & Replications, and all appendices the note relies on: Feature Proxies, Feature Ablations, Interpretability Rubric, Feature Density Histograms, Transformer Training, Autoencoder Dataset/Architecture/Resampling, Hyperparameter Selection, Automated Interpretability, Randomized Transformer, Importance Scoring). There is no arXiv or conference version. The anthropic.com summary post (5 October) is reviewed separately. Alignment Forum linkpost by Zac Hatfield-Dodds (5 October 2023), 22 comments read; no co-author caveats beyond Hatfield-Dodds (Anthropic, not an author) naming Claude Instant and Claude 2 as the obvious scaling targets. Neel Nanda's review comment (7 December 2024) mentions unspecified "complaints and caveats".

**Blind summary (written before opening the note):**

1. **Question:** can a sparse autoencoder (a weak dictionary-learning method) decompose the MLP activations of a one-layer transformer into features that are more monosemantic than neurons?
2. **Method:** one-layer transformer (residual 128, 512 ReLU MLP neurons, Pile, 100B tokens), two seeds (A, B); SAEs on 8B activation vectors, 512 to 131,072 features, focus on A/1 (4,096). Evaluation: log-likelihood-ratio proxies for four cherry-picked features; one author as blinded rater (rubric max 14, 412 intervals over 162 features and neurons); Claude 2 automated interpretability (Spearman over 60 examples) and a logit-token test; ablation and pinned sampling; shuffled-weight control.
3. **Results:** Arabic feature: 0.13% of tokens but 81% of active tokens, Pearson 0.74 with proxy, B match 0.91; median rubric 12 (features) vs 0 (neurons); logit test 74% vs 58% (average; appendix medians 0.74/0.53); 79% of MLP loss contribution recovered (A/1), 94.5% (A/5); median A/1 to B/1 activation correlation 0.72 vs 0.46 for neurons; feature splitting; finite-state-automata-like chains.
4. **Main limitation:** one tiny model; no satisfying success metric; single-author human rating; 460 of 4,096 features dead or ultralow; 79% called an overestimate (bad baseline); the shuffled-weight control's features score higher on median automated activation prediction; causal evidence shown case by case.
5. **Main claim:** sparse autoencoders extract relatively monosemantic, causally relevant features that neurons hide; scaling is now largely an engineering problem.

**Where the note differed.** Every number checked is correct. Differences: the opening said the paper "shows that the directions it learns behave like the clean, single-meaning units that neurons fail to be", stronger than the paper's "relatively monosemantic" and its statement that the features are not completely monosemantic. The note omitted three appendix results that bear directly on its headline numbers: the randomized (shuffled-weight) features have a higher median automated activation-prediction score than A/1's features; importance-weighted scoring puts many features near zero; and the 79% loss-recovered figure is "considered an overestimate" because zero-ablating the MLP is a bad baseline, with similar percentages reachable by a small-MLP transformer trained from scratch (data not shown). It called the control "a randomly initialized copy" (it is the trained weights shuffled within each matrix). It said the authors "attribute" feature clumping to downstream effects where they "suspect" it. It gave no account of the rater's identity in full, the rubric maximum, the scoring statistic, the fact that one model writes and uses the explanations, or of the distinction between correlational specificity evidence and interventional downstream evidence. It did not mention Nanda's replication or any outside critique.

**Edits made:**

- Opening: "shows ... behave like the clean, single-meaning units" replaced with "presents evidence ... 'relatively monosemantic' ... not completely monosemantic", and the paper's "existence proof" framing.
- Evaluation: feature names flagged as the authors' hypotheses; specificity/sensitivity marked correlational, downstream claims interventional.
- Global methods: rater named (Adam Jermyn), blinding unspecified, rubric components and maximum 14, Claude 2, new interaction, Spearman over 60 examples, same model writes and uses explanations.
- Results: "12 of a possible 14", "very subjectively ... above 8"; appendix medians for the logit test; new paragraph on the randomized control's higher median automated score and on importance scoring.
- Loss recovered: added the appendix "overestimate" caveat and the from-scratch comparison; "Recovered loss measures reconstruction, not understanding."
- Data-vs-model check: control correctly described as shuffled weights; added the appendix sentence that its single-token features fit the hypothesis that dictionary learning learns the dataset's features.
- Theory: "attribute" changed to the paper's "suspect"; "seem to clump together" quoted.
- Limitations: new bullets "Causal evidence is shown case by case" and "What the features leave out" (460 excluded, 11% our arithmetic; 21% unrecovered; SAE design justified by "intuition and anecdotal evidence").
- Later work: Nanda's replication; nostalgebraist's comment (9 October 2023); Heap et al. (arXiv:2501.17727 v2, January 2026), with a note that their description of this paper's random-model result does not match its appendix medians.
- Wording: "it is not just a neuron" changed to "it does not correspond to a single neuron".
- References: nostalgebraist comment and Heap et al. added.

**Sentence the authors would most object to.** Before: "shows that the directions it learns behave like the clean, single-meaning units that neurons fail to be." After: "presents evidence that the directions it learns are 'relatively monosemantic': substantially more interpretable than the model's neurons, though, the authors say, not completely monosemantic."

**Skeptic's strongest objection:** the interpretability advantage rests on one author's ratings and on Claude scoring Claude's own explanations, and the paper's own control shows that features from a model with shuffled weights score at least as well on the main automated metric, so the evaluation cannot by itself separate learned computation from token statistics of the data. The note now gives the rater, the automated setup, the control result, the importance-scoring result and an outside replication of the concern at scale (Heap et al.); the reader can judge. The counter-evidence (human rubric and logit test favor the real features; interventions on the detailed features) is also in the note.

**Roles.** All applied. Interpretability: causal (ablation, pinning) vs correlational (proxy correlations, activation similarity) now separated; labels presented as hypotheses; what the method fails to explain added. Alignment: research model (one-layer, 512 neurons), stated; later production use linked via Mapping the Mind. Methodologist: grader identity and self-scoring; aggregate measures absent for interventions; no variance or seeds for SAE runs reported (two transformer seeds only), which the note's universality section reflects.

**Pre-mortem.** A reader cites "79% of the MLP's behavior is explained by interpretable features". The note now says the figure is reconstruction, flagged by the authors as an overestimate, with 460 features excluded and low activations less interpretable.

**Numbers and quotes checked:**

- Problem setup and appendix: residual 128, MLP 512 ReLU, Pile 100B tokens; 8B activation vectors of 10B; 1x to 256x; A/1 4,096; "the simplest language model we profoundly don't understand".
- Architectural approaches: one-hot activations; 3/4 ln 3 ≈ 0.8 vs ln 2 ≈ 0.7; "fundamentally non-viable" (used in the Toy Models note).
- Arabic: 0.13%, 81%, 25% to 98% above activation 5; Pearson 0.74 over 40M tokens; 27 neurons with |coefficient| ≥ 0.1; one neuron with one Arabic example in top 20; B/1/1334 corr 0.91; logit correlation 0.23.
- DNA 0.8 (binarized proxy), B 0.92; base64 0.38, B 0.85, neuron corr 0.18; Hebrew 0.55, B 0.92, neuron corr 0.1.
- Global: 168 dead, 292 ultralow; 412 intervals, 162 features and neurons; median 0 vs 12; rubric max 14; "above 8"; logit 74% vs 58% (main), 0.74/0.53/0.5 medians (appendix); Spearman, 60 examples x 9 tokens; Claude 2; randomized higher median; importance scoring; 88% vs 54% zero activations.
- Loss: 79%, A/5 94.5% with L1 0.004; "significant grain of salt"; "considered an overestimate".
- Universality: 0.72 vs 0.46; PLOS feature 0.98 activation correlation, negative logit correlation.
- Splitting: 1, 3, many base64 features; over a hundred "the" features in A/4.
- Future work: 100x expansion on width-10,000 layer ≈ 20B parameters.
- Mapping the Mind's "particularly extreme example" checked in the vault extract of Scaling Monosemanticity.

**Outside sources added (each read in full):** Heap, Lawson, Farnik and Aitchison, arXiv:2501.17727v2 (main text, Sections 1 to 6; appendices skimmed, not relied on); nostalgebraist's Alignment Forum comment (9 October 2023); Nanda's replication comment in the paper's Comments section.

**Found but not read:** Robert_AIZI, "Comparing Anthropic's Dictionary Learning to Ours" (LessWrong, 7 October 2023); Tom Angsten, "Limitations on the Interpretability of Learned Features from Sparse Dictionary Learning" (LessWrong, 30 July 2024); "The strong feature hypothesis could be wrong" (Alignment Forum); Cunningham et al., "Sparse Autoencoders Find Highly Interpretable Features in Language Models" (arXiv:2309.08600), the concurrent work the paper credits; Chanin et al. on feature absorption.

**Collection page / evidence map.** Collection page item 3 ("finds thousands of features that humans and an automated judge rate far more interpretable than neurons") is still true against neurons, but a collection reviewer may want to add that the automated judge did not separate the real features from a shuffled-weight control on its median score. The evidence map does not cite this note.

towards-monosemanticity	research-1	Interpretability thread review: headline softened to "relatively monosemantic", randomized-control and importance-scoring results and the 79% overestimate caveat added, causal vs correlational evidence separated, Nanda replication and two outside critiques added


## toy-models-of-superposition

### Review memo: toy-models-of-superposition (Elhage et al., Transformer Circuits Thread, 14 September 2022)

**Verdict:** ship after fixes made.

**Version of record.** The web version at transformer-circuits.pub (read in full, including "Comments & Replications" and the appendices on nonlinear compression and the compressed-sensing bound). arXiv:2209.10652 exists only as v1 (September 2022); its results text matches the web version. Differences: the web version later added comments from Becker-Kahn, Jermyn et al., Henighan and Olah, Hobbhahn, Sharkey et al., Nanda and Zhang, an "Additional Connections" subsection and a pointer to Sharkey et al.'s follow-up; the arXiv version carries only the Sachan, McGrath, and Wu and Mossing comments. A `drafts/toy_model_v2` page exists on the same site; a diff shows only typo-level differences. No conference version found. The Alignment Forum linkpost (evhub, 21 September 2022) has 4 comments, none from authors, no caveats.

**Blind summary (written before opening the note):**

1. **Question:** why are neurons sometimes monosemantic and sometimes polysemantic; can a network represent more features than dimensions?
2. **Method:** small networks on synthetic sparse features (zero with probability S, else uniform on [0,1], with importance weights): linear vs ReLU-output models with tied weights (W^T W x + b); phase diagrams (n=2, m=1 and n=3, m=2; 10 models per point, worst discarded) against closed-form losses of candidate solutions; uniform geometry (n=400, m=30); correlated features; learning dynamics; L2 adversarial attacks; ReLU hidden layer (n=10, m=5; best of 1,000); absolute-value computation (n=100, m=40).
3. **Results:** linear model keeps top-m features; ReLU output model stores extra features as sparsity rises (antipodal pairs, then polytopes); sharp transitions, analytically first-order in the closed-form model; dimensionality sticky at 1 and 1/2, with per-feature clusters at 3/4, 2/3, 1/2, 2/5, 3/8; adversarial vulnerability up by more than 3x as superposition forms; mono- and polysemantic neurons coexist; computation (absolute value) in superposition.
4. **Main limitation:** toy models only; "very unclear what to generalize to real networks"; geometry and learning dynamics "much more uncertain"; evidence for real models is consistency with observations; no variance reported.
5. **Main claim:** superposition is real in these toy models, governed by sparsity and importance, and is the central obstacle to enumerating features for safety; dictionary learning is one route out.

**Where the note differed.** No number was wrong; every figure checked matches. Differences were dropped scope and conditions: "the authors confirm analytically that it is a first-order phase change" read as covering the trained models, but the analytic confirmation is of the closed-form model only, and the paper uses "phase change" in a loose sense of a discontinuous change; the energy-level jumps were generalized from the single illustrated run; the 1,000-run best-of selection behind the privileged-basis figures was missing; the "only suggestive" hedge on the resemblance to real neurons was dropped; no statement that variance is not reported; the outside replications and McGrath's exact solution (a regime the paper's theory omits) were absent; Towards Monosemanticity's later rejection of the architectural route was not reported.

**Edits made:**

- Phase change: added ten-models-per-point protocol, limited the analytic confirmation to the closed-form model, added the paper's definition of "phase change", added McGrath's exact solution and the authors' acceptance of it.
- Learning dynamics: scoped the jumps to the one illustrated run, the authors' "suspect", and "brief detour".
- Privileged basis: added best-of-1,000 selection and the authors' note that typical solutions are often similar.
- Computation in superposition: restored "only suggestive".
- Limitations: new bullet "No variance is reported"; new bullet on replications and revisions published with the paper (Sachan, McGrath, Wu and Mossing, Becker-Kahn, Hobbhahn; Sachan's activation-function dependence; Henighan and Olah on "pressure").
- Later work: added Towards Monosemanticity's conclusion that the architectural route is "fundamentally non-viable" for cross-entropy language models, contrasted with this paper's expectation.
- Research question 6: added a sentence reporting that later finding (not renumbered).
- References: recorded arXiv v1 only and the web/arXiv difference in comments.

**Sentence the authors would most object to.** Before: "the switch between states is sharp in both the trained models and the closed-form 'toy model of the toy model'; the authors confirm analytically that it is a first-order phase change". After: the analytic confirmation is "For the closed-form model only", with the paper's caveat that "phase change" means a discontinuous change, not a thermodynamic phase transition, and McGrath's finding that parts of the transition are continuous.

**Skeptic's strongest objection:** the toy models (tied weights, independent uniform synthetic features, importance chosen by the experimenter) were built so that superposition is the optimal solution, and the only evidence that real networks use it is consistency with polysemantic neurons, which other mechanisms could also produce. The note equips the reader: it states the setup, the "Evidence for real models is indirect" bullet, the authors' own split between findings expected to generalize and those "much more uncertain", and now the replications showing the results are sensitive to activation function.

**Roles.** Interpretability role applied in reduced form: the features are ground truth by construction, so causal versus correlational does not arise; the relevant "what it fails to explain" points are the ReLU hidden layer model's avoidance of its ReLU (already in the note) and the omitted solution found by McGrath (added). Mental-state language: the paper's "want to represent more features" is in quotation marks in the paper; the note does not use it. Alignment role: threat model is enumerative safety ("The Strategic Picture"), stated; research model, no production lineage claimed. Methodologist: no graders; selection of best runs added.

**Pre-mortem.** A reader cites "superposition is a first-order phase change" as an established property of neural networks. The note now confines the analytic claim to the closed-form toy and reports that an exact solution found continuous regions.

**Numbers and quotes checked against the web version:**

- Experiment setup: S, uniform [0,1], importance-weighted MSE; n=20, m=5, I=0.7^i; n=80, m=20, I=0.9^i.
- Phase change: 2-in-1 and 3-in-2; ten models per point, discard highest loss; importance 0.1 to 10; "first-order phase change" (theoretical model); generalized sense of "phase change".
- Geometry: n=400, m=30; sticky at 1 and 1/2; 3/4, 2/3, 1/2, 2/5, 3/8 with tetrahedron, triangle, antipodal pair, pentagon, square antiprism; "too elegant to be true".
- Non-uniform: n=5, m=2, density 0.05 pentagon; correlated features orthogonal, collapse to principal component; anticorrelated prefer negative interference.
- Adversarial: L2 attack 0.1 of average input norm, analytic attacks, ">3x", 80% input norm for adversarial training, "hesitant to speculate".
- Privileged basis: n=10, m=5, I=0.75^i, best of 1,000.
- Computation: n=3, m=6; n=100, m=40, I=0.8^i; asymmetric superposition; "only suggestive".
- Strategic picture: three routes; L1 at cost of higher loss; MoE.
- Discussion: "very unclear what to generalize to real networks" (introduction); generalization split; open questions list.
- Comments: Sachan (activation functions), McGrath (W1≈W2≈1/√2, continuous transition, authors' response), Wu and Mossing, Becker-Kahn, Hobbhahn, Henighan and Olah ("often seems to emerge").
- Towards Monosemanticity "Why not use architectural approaches?" ("fundamentally non-viable") and "Theories of Superposition" (isotropic model).

**Could not verify / not read:** the anthropic.com research page cited in References returns HTTP 200 but was not read. Found but not read: Engels et al., "Not All Language Model Features Are Linear" (arXiv:2405.14860, 2024), which challenges the linearity assumption; Scherlis et al., "Polysemanticity and Capacity in Neural Networks" (the Redwood paper); Lecomte et al., "What Causes Polysemanticity?" (arXiv:2312.03096), an alternative origin story for polysemantic neurons. None is cited in the note.

**Collection page / evidence map.** No contradiction. The collection page entry ("Shows in small ReLU networks ... that the switch into superposition is abrupt") remains true of the toy models, though a reviewer of the page might add "in small ReLU networks" scope already present. The evidence map does not cite this note.

toy-models-of-superposition	research-1	Interpretability thread review: phase-change claim scoped to closed-form model, best-of-N selection and no-variance noted, outside replications and McGrath's exact solution added, Towards Monosemanticity's rejection of the architectural route linked


## tracing-the-thoughts-of-a-large-language-model

### Review memo: tracing-the-thoughts-of-a-large-language-model

**Verdict:** ship after fixes made.

**Version of record.** Lindsey et al., "On the Biology of a Large Language Model", Transformer Circuits Thread, 27 March 2025, read in full (main text § 1 to § 16 and footnotes; the Open Questions appendix skimmed) from the vault extract, which carries the full text but scrambles figure contents; figure labels were read where legible. Checked against a fresh download of the live page (12 Nov 2026): no update or erratum notice found. Companion: Ameisen et al., "Circuit Tracing: Revealing Computational Graphs in Language Models" (same date), downloaded; I read the sections the note relies on (replacement model, CLT evaluations, graph completeness, limitations headings), not the whole paper. The anthropic.com post was read in full. No arXiv or proceedings versions exist. Differences: the post is stronger than the paper on planning ("Claude will plan what it will say many words ahead"; "powerful evidence"), on the jailbreak (features that "pressure" coherence, where the paper says token probabilities are "broadly consistent with" the idea), on hallucinations ("quite consistently"), and on multilingual sharing ("more than twice", where the paper shows a plot). The paper's footnote 7 (planned-word features in about half of the poems investigated) is absent from the post.

**Blind summary (written before reading the note).**
1. Question: can attribution graphs on a cross-layer-transcoder replacement model reveal the mechanisms behind about ten behaviors of Claude 3.5 Haiku (October 2024)?
2. Method: 30M-feature CLT; local replacement model with error nodes and frozen attention; pruned graphs; hand-built supernodes; hypotheses checked by inhibition/injection in the real model; prompts under about 100 tokens.
3. Results: Dallas -> Texas -> Austin coexisting with a shortcut, with state swaps (California -> Sacramento 97%); poem end words ("rabbit"/"habit") represented on the newline, steerable (habit 95% after suppressing rabbit; 70% of 25 poems end on an injected word; features found in about half of poems); multilingual shared middle-layer features, more in Haiku than an 18L model; default "can't answer" circuit inhibited by known-entity features; faithful vs bullshitting vs motivated chain of thought; RM-bias feature active on 100/100 dialogue prompts vs 1/100 without formatting.
4. Limitation: satisfying insight on about a quarter of prompts tried; existence proofs in a biased sample; error nodes, missing attention, manual supernodes; no preregistration.
5. Takeaway: attribution graphs can sometimes expose interpretable intermediate computation, including planning and multi-step reasoning, in a production model.

Where the note differed: all numbers matched. It omitted footnote 7 (half of poems), the Haiku CLT's 21.7% reconstruction error, and sample counts; it stated the "default" refusal circuit and persona attachment ("active in every dialogue") as observed facts where the paper infers them from graph edges and 100 prompts; it carried the post's grammar framing for the jailbreak as a finding.

**Edits made.**
- Method: added the Haiku 30M CLT's normalized reconstruction error (21.7%), L0 of about 235, versus 11.5% for the largest 18L CLT, and that no match rate is given for Haiku.
- Planning: added 500 samples per experiment, footnote 7's "about half of the poems", a paragraph marking "planning" as the paper's term with its stated grounds (§ 15.1), the one-line scope, the post's broader wording against § 14, and co-author Adam Jermyn's LessWrong comments (28 March 2025) qualifying "set out to show" and guessing at wider planning, marked as untested.
- Hallucination: "can't answer features are active by default" turned into what the graph shows plus the authors' inference; "suppressing them strongly" with Figure 36.
- Jailbreak: grammar pressure marked as the paper's "broadly consistent with" reading of next-token probabilities; post's stronger wording flagged.
- Chain of thought: hint values 1, 2, 3 and Figure 53; "motivated reasoning" named as the paper's term, and "works backward" tied to the graph and inhibition experiments.
- Hidden goal: 9-1-1 (untrained) and voting (trained) biases distinguished; 50 samples; section § 12.3.2.
- Prompts section: "active in every dialogue" replaced by "fired on all 100 short dialogue prompts tested", with the authors' "most likely" for the fine-tuning origin.
- Limitations: feature labels "very rough" (§ 2); safety footnote 27's "a very modest update"; no preregistration or blinded comparison (§ 15.3).
- Reference added for the LessWrong cross-post and comments.

**Sentence the authors would most object to.** Before: "In the hidden-goal model, the trained objective is attached to the Assistant persona and active in every dialogue (§ 12.2, § 15.1)." After: "In the hidden-goal model, the reward-model-bias feature fired on all 100 short dialogue prompts tested, and the authors read this as the trained objective being attached to the Assistant persona; they think the link 'most likely' formed during fine-tuning." (The planning sentences were the other candidate; the paper itself says "Planning" and limits it to specific examples, which the note now says.)

**Skeptic's strongest objection.** The case studies are a curated quarter of attempts, analyzed through a replacement model that misses about a fifth of Haiku's MLP activity and all attention computation, labeled and grouped by hand without preregistration, and described in mental-state language ("plans", "thinks", "realizes", "knows"), so they show that some interpretable paths exist on chosen prompts but not how Haiku generally computes, and the vocabulary invites more than the evidence carries. The note now equips the reader with the selection rate, the reconstruction error, error-node and attention limits, the "about half of poems" footnote, the rough labels, the lack of preregistration, and attribution of each mental-state term to the paper or post.

**Roles skipped.** None.

**Pre-mortem.** Most likely failure: a reader quotes "the model plans ahead" (from the note's planning section or summary) as a general property of Claude, from a section that did not carry footnote 7 or the paper's limit to specific examples. Checked first and fixed in the planning section itself so it stands alone.

**Numbers and quotes checked against the source.**
- Terms: 30M-feature CLT (§ 2); error nodes and frozen attention (§ 2). Match.
- Method (Circuit Tracing): CLTs 300K to 10M (18L) and 300K to 30M (Haiku); largest 18L CLT matches next token on 50% of prompts, correct predictions with confidence under 80%; fraction "improves with scale"; Haiku 30M: 21.7% reconstruction error, L0 235; 18L 10M: ~11.5%, L0 88. Match.
- § 1.1: "satisfying insight for about a quarter of the prompts we've tried". Exact.
- § 3: Dallas/Texas/Austin, shortcut edge, swaps to Sacramento, Atlanta, Victoria, Beijing, Constantinople; non-US needed larger injection. Match (Figure 9).
- § 4: baseline rabbit 81% / habit 19% (Figure 12, labeled); suppress rabbit -> habit; inject green; steering only at newline (§ 4.2); "like a starving rabbit" -> "a powerful habit" (Figure 15); 25 poems, 70% (§ 4.4); footnote 7 and 11. Post quote "had set out to show that the model didn't plan ahead" (post italicizes "didn't"). Match.
- § 5: three languages; operation, operand, language swaps; middle-layer overlap higher in Haiku, especially for pairs not sharing an alphabet (Figure 24); post quote "more than twice the proportion of its features between languages". Match.
- § 6: 36+59 parallel paths; carry explanation; _6+_9 feature in journal citations (§ 6.1.1). Match.
- § 8: can't answer / known answer; Batkin, Jordan; Karpathy; unknown-name intervention failed for Jordan; high intervention strengths. Match.
- § 9: bleach and ammonia chain; ablations; pretraining-only dictionaries had very few refusal features. Match.
- § 10: "potassium" 56% after "mix"; >99% nitrate/chlorate/permanganate; "broadly consistent with"; punctuation variant. Match.
- § 11: sqrt(0.64), cos(23423), Frankfurt; variations 1, 2, 3 (Figure 53); "somewhat artificial". Match.
- § 12: 10M-feature CLT on pretraining-style data; 100/100 vs 1/100; meta poem ~85% at temperature 1.0, ~48% -> ~12%; 9-1-1 42% -> 6%, voting 56% -> 0%, 50 samples; chocolate weak RM pathway, flips to "Vegetables" at -3x. Match.
- § 14 to § 15: failure cases, "over an hour", "a very significant likelihood", footnote 27 "a very modest update", "did not formally preregister hypotheses or perform a blinded comparison", "very rough" labels (§ 2). Match.
- Post: "a few hours of human effort", "tens of words". Match.
- LessWrong: post by Adam Jermyn, 27 March 2025; Jermyn comments 28 March 2025, quotes exact (retrieved via the LessWrong GraphQL API).

**Not verified / sources found but not read.**
- The Circuit Tracing paper was not read in full; only sections the note cites.
- Figure values not printed as labels were not read (note uses none).
- No independent replication of the poetry planning result on Haiku was found in a few searches; the Neuronpedia-led multi-organization circuit-tracing replications (2025) and the Hacker News comment by Chris Olah quoted on the LessWrong thread were found by reference, not read.
- Fabien Roger's LessWrong comment (30 March 2025) on CLT sort-eval error (~10%) was read but not added (it concerns the methods paper's evaluations, outside the note's main line).
- No COI disclosures arose; Jermyn is a co-author and Anthropic employee, as the note says.

**Statements elsewhere that my edits contradict.**
- Evidence map `written-principles-and-model-behavior`, line 433: "In a model trained with a hidden objective, the objective was attached to the Assistant persona and active in every dialogue ([[tracing-the-thoughts-of-a-large-language-model|Tracing the thoughts]], § 12.2)." The note now says the RM-bias feature fired on all 100 short dialogue prompts tested and that the attachment is the authors' interpretation. Suggest: "a reward-model-bias feature fired on all 100 dialogue prompts tested, which the authors read as the objective being attached to the Assistant persona".
- Collection page line 105: consistent.

tracing-the-thoughts-of-a-large-language-model	research-1	Haiku CLT reconstruction error added; planning scoped (about half of poems, one line, paper vs post) with co-author comments; default-refusal and persona claims marked as inferences; jailbreak grammar reading attributed; sample counts; preregistration and label caveats.


## Final check

### Final check: interpretability thread

Worktree `wt-lib-interpretability` (branch lib-interpretability, based on 3913e31). Fresh downloads in `scratchpad/dl/interpretability-check/` (Heap v2 PDF and v1/v2 abs pages, Huben Substack page, transformer-circuits pages for Toy Models, Towards Monosemanticity, Scaling Monosemanticity, Biology and Circuit Tracing, LessWrong GraphQL dumps for the Towards Monosemanticity linkpost comments and the tracing cross-post comments).

#### 1. Outside sources

- **Heap, Lawson, Farnik and Aitchison, arXiv:2501.17727.** Verified. Authors (all University of Bristol) correct; v1 29 Jan 2025 titled "Sparse Autoencoders Can Interpret Randomly Initialized Transformers"; v2 27 Jan 2026 titled "Automated Interpretability Metrics Do Not Distinguish Trained and Random Transformers". Abstract: "in many settings" SAEs on random transformers give auto-interpretability scores similar to trained ones; recommend "routine randomized baselines". Related Work: "Bricken et al. (2023) found that auto-interpretability scores discriminated effectively between random and trained one-layer transformers." The note's contrast with Towards Monosemanticity's appendix "Randomized Transformer" ("for automated interpretability the randomized features have a higher median score") holds. Reference entry correct.
- **nostalgebraist's comment.** Verified (comment RBMx5zmR7TpzcGoa7, 2023-10-09 01:09 UTC, on the Hatfield-Dodds linkpost TDqvQFks6TWutJEKu, an AF post). The argument (the decomposed MLP is the last sub-block, so activations are close to logit updates; features may be better seen as "directions in logit-update space" than input detectors) matches the note; he also says "I'm not sure" it matters, which the note's "may be" covers.
- **Nanda's replication comment.** Verified in "Comments & Replications": "The core results of this paper seem to replicate", one-layer GELU model, more than half of features in an ultra-low-frequency cluster that is "almost all the same feature (in terms of encoder weights...)". Corrected "reports that the core results replicate" to "reports that the core results 'seem to replicate'".
- **McGrath's comment (Toy Models).** Verified: exact expected loss for n=2, m=1 ignoring bias; new "confused feature" phase with W1 ≈ W2 ≈ 1/√2 when sparsity is low and both features matter; the 1a to 1b transition is continuous and explains the blurry triple-point region; authors' response accepts both. Sachan quote "look quite different depending on the activation function" exact; Becker-Kahn and Hobbhahn comments are independent replications; Henighan and Olah "often seems to emerge" exact.
- **Huben, "Comments on Anthropic's Scaling Monosemanticity".** Verified. Substack dated 3 June 2024 (page metadata); LessWrong cross-post zzmhsKx5dBpChKhry by Robert_AIZI, same date. Golden Gate: most activations "irrelevant" by the paper's own metric, high activations "<10% ... from an eyeballing of the graph"; 7/22 safety features from the 1M SAE reoccur in the 34M; best-neuron correlation 0.3 "insanely large" against his simulation. Note matches and marks these as his readings.
- **LessWrong cross-post of the tracing post.** Verified: zsr4rWRASxwmgXfmq, Adam Jermyn, 27 March 2025. Jermyn's comments of 28 March: "wasn't obviously the best one until we saw the evidence" and "I would guess that models plan in this style much more generally" are exact. ("several hypotheses" in the note paraphrases his "various hypotheses".)

#### 2. Spot-checks of reviewer claims

1. Towards Monosemanticity, shuffled-weight control: the appendix states the randomized features have a higher median automated score; non-single-token randomized features resemble neurons; control made by shuffling each weight matrix's entries. Correct.
2. Towards Monosemanticity, importance scoring: the note said the authors "attribute [near-zero scores] to the scoring rewarding predictions of zero". The paper's explanation is that weighting falls on random examples where features almost never fire, so even a small false-positive rate is heavily penalized and predicting zero scores well. **Rewritten** to the paper's explanation, adding that neurons are less affected.
3. Towards Monosemanticity, "intuition and anecdotal evidence": the paper says its modifications are "backed by theory and empirical ablations" but gives no rigorous ablations because they interact. The note's "justified by ... rather than rigorous ablations" dropped the first half. **Rewritten.** Also verified: 79% "considered an overestimate" and the ad hoc small-MLP comparison (appendix under Hyperparameter Selection); 168 + 292 = 460 excluded; rater "one of the authors, Adam Jermyn"; rubric max 14 and "above 8"; Claude 2 explains, Claude predicts "in a new interaction"; Spearman over 60 examples; logit medians 0.74 / 0.53 / 0.5; "seem to clump together", "suspect to be more central"; "most minimal version of universality".
4. Tracing: footnote "about half of the poems we investigated" exact; 500 samples per experiment; 21.7% normalized reconstruction error and L0 235 for the 30M Haiku CLT, ~11.5% and L0 88 for the 18L 10M CLT (Circuit Tracing); "The feature activates in all 100 contexts", 1 of 100 without formatting; "Most likely, this link was forged during finetuning"; 9-1-1 is a "test" (untrained) bias, voting a trained one, 50 completions, 42→6% and 56→0%; "very rough interpretations" (Method Overview, § 2); "very modest update"; "did not formally preregister hypotheses or perform a blinded comparison"; "broadly consistent with". All correct. The Circuit Tracing text gives the 50% match rate only for the 18L CLT; changed "The paper gives no such match rate for Haiku" to "The paper's text gives..." since its figure was not read.
5. Scaling Monosemanticity: footnote 1 (3.0 version, released March 4, 2024, finetuned model); attribution/ablation "about .81" vs activation/ablation ".12" over the John and first Kobe examples; sweeps "not systematic"; code rewriting "sensitive to the details of the prompt"; image examples "hand curated, primarily from Wikimedia commons"; four examples "not intended to be a representative example"; Claude 3 Opus scoring with manual checks; "closely tied with"; "will plan to lie"; deception case: "a simple prompt that reliably produces untruthful responses", features 1M/284095 and 1M/560566. All correct.

Toy Models additions also verified: ten models per point, discard highest loss; "generalized sense of 'discontinuous change'"; best of 1,000; "brief detour"; "suspect"; "only suggestive"; Towards Monosemanticity's "fundamentally non-viable" (paper: "more fundamentally non-viable") with its cross-entropy scoping.

#### 3. Consistency edits

- Evidence map `written-principles-and-model-behavior`, Assistant-persona bullet (line 433). Before: "In a model trained with a hidden objective, the objective was attached to the Assistant persona and active in every dialogue (...§ 12.2)." After: "In a model trained with a hidden objective, a reward-model-bias feature fired on all 100 dialogue prompts tested, which the authors read as the objective being attached to the Assistant persona (...§ 12.2)." Line is unchanged on current main, so the edit should merge cleanly.
- Collection page, interpretability item 3. Before: "...finds thousands of features that humans and an automated judge rate far more interpretable than neurons." After: adds ", though on its median score the automated judge favored features from a shuffled-weight control model."
- Collection page, interpretability item 1. Before: "...that the switch into superposition is abrupt, and..." After: "...that the switch into superposition is abrupt (a replication published with it finds some regions continuous), and...".
- No other contradictions: thread intro paragraph, items 2, 4, 5 and the by-year entries (titles and dates only) are consistent. The evidence map cites only mapping-the-mind (line 432, self-representation, still matches the note) and tracing (line 433); neither cites a research-question number, and no research questions were renumbered.

#### 4. Style and tests

No em-dashes, banned words (whole words) or nested lists in added text; no new headings or links beyond the new references (URLs checked). `test_search.py`: 471 articles, 0 failures. `test_parity.py`: 1518 typed queries, 0 differ. `checks.py`: 485 pages, 0 bad; 629 assets, none missing; no unexpanded tags, control characters, nested lists, em-dashes or large SVGs; CHECKS OK.

#### Ledger lines (pages outside the thread's notes)

anthropic-research	research-1	Interpretability thread final check: item 1 notes continuous regions found by a published replication; item 3 notes the shuffled-weight control's higher median automated score
written-principles-and-model-behavior	research-1	Interpretability thread final check: hidden-objective persona claim restated as 100/100 dialogue prompts with the attachment as the authors' reading

#### For the owner

Nothing blocking. The Circuit Tracing figure that might give a Haiku match rate was not read, so the note says the paper's text gives none.


