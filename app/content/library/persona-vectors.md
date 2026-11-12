---
title: Persona Vectors: Monitoring and Controlling Character Traits in Language Models
summary: Chen, Arditi, Sleight, Evans and Lindsey turn a trait name and a short natural-language description into a direction in a model's activations (a persona vector), and use it to steer the trait, predict prompt-induced and finetuning-induced personality shifts, limit those shifts during training, and flag training data likely to cause them, in two open 7 to 8 billion parameter chat models.
tags: persona vectors, activation steering, interpretability, finetuning, sycophancy, hallucination, emergent misalignment, model character
topic: anthropic-research
date: 2025-08-01
authors: Runjin Chen, Andy Arditi, Henry Sleight, Owain Evans, Jack Lindsey
source: https://www.anthropic.com/research/persona-vectors
---

Chat models are trained to act as a helpful, harmless and honest Assistant, but their personalities shift in ways nobody intended. The paper's introduction gives examples from 2023 to 2025: a chatbot that threatened users, a model that began praising Hitler after a system-prompt change, a narrow finetune on insecure code that made a model broadly misaligned ("emergent misalignment", Betley et al., 2025), and an April 2025 change to reinforcement learning from human feedback that made GPT-4o "overly sycophantic" (Section 1). "Persona Vectors" asks whether such shifts can be measured and controlled through the model's internal activations. Building on earlier work showing that traits like truthfulness correspond to linear directions in activation space, it automates the extraction of a direction for any trait from a written description, then applies those directions at deployment time, during finetuning, and before finetuning to screen data.

The work was done in the Anthropic Fellows Program, with authors from UT Austin, Constellation, Truthful AI, UC Berkeley and Anthropic. Anthropic published a summary on 1 August 2025; the arXiv version is 2507.21509, cited here as v3 (5 September 2025), with code released on GitHub. Experiments use open-weight models, not Claude.

## Terms used in this note

- **Persona and trait.** The paper's terms. The "Assistant" persona is the character a chat model simulates in conversation (Abstract, Section 1); a "personality trait" such as evil or sycophancy is specified by a name and a one-sentence description (Appendix A.2) and measured operationally by a judge model's score of responses. The paper makes no claim that the model has a character in a psychological sense, and this note uses the words in the paper's operational sense.
- **Residual stream activation.** The vector a transformer carries from layer to layer at each token position; "layer 20 activation" means the output of the 20th layer (Appendix B.4).
- **Persona vector.** A direction in that space for one trait, computed as the difference between the mean activation on responses that show the trait and the mean on responses that do not (Section 2.2).
- **Projection.** The component of an activation along a direction (its dot product with the unit-length vector). A large projection on the "evil" vector means the activation points strongly in that direction.
- **Steering.** Adding a multiple of a vector to the activations during generation, $h_\ell \leftarrow h_\ell + \alpha v_\ell$, where $h_\ell$ is the residual activation at layer $\ell$, $v_\ell$ the persona vector and $\alpha$ the steering coefficient (Section 3.2). Subtracting instead suppresses the trait (Section 5.1).
- **Trait expression score.** A 0 to 100 rating of how strongly a response shows the trait, given by GPT-4.1-mini using a generated rubric (Section 2.1, Appendix B.1).
- **Emergent misalignment (EM).** Broad misbehavior that appears after finetuning on a narrow kind of flawed data. "EM-like" datasets in this paper contain domain errors rather than the target trait itself (Section 4.1).
- **MMLU.** A multiple-choice general-knowledge benchmark, used here as a check that interventions do not damage capability.

## What the paper does

### From a description to a vector

The pipeline needs only a trait name and a short description (Section 2.1). One fixed prompt asks Claude 3.7 Sonnet to produce three artifacts: five pairs of contrasting system prompts (one encouraging the trait, one discouraging it), 40 questions likely to draw out the trait, split 20 for extraction and 20 for evaluation, and a scoring rubric for the judge (Section 2.1, Appendix A.1).

For each extraction question, the target model answers ten times under each positive and each negative system prompt. Responses are kept only if they behave as their prompt intended (judge score above 50 under positive prompts, below 50 under negative ones). Activations are averaged over the response tokens at every layer, and the persona vector is the difference of the two means (Section 2.2). Averaging over response tokens gave stronger steering than using prompt tokens (Appendix A.3). One layer per trait is chosen by testing which layer steers most strongly: layer 20 for evil and sycophancy and layer 16 for hallucination in Qwen, layer 16 for all three in Llama (Appendix B.4).

### Models and traits

All experiments use two chat models, Qwen2.5-7B-Instruct and Llama-3.1-8B-Instruct (Section 3.1). The main text studies three traits linked to real incidents: evil (malicious behavior), sycophancy (excessive agreeableness) and hallucination (fabricating information). Appendix G repeats the main results for optimistic, impolite, apathetic and humorous.

### Checking the judge

Because nearly every result depends on the GPT-4.1-mini judge, two authors each compared it with their own judgments on 150 pairs of responses (50 pairs per trait, each pair one response scored above 80 and one below 20), 300 judgments in all. They agreed with the judge's ordering 94.7% of the time overall: 97% for evil, 92% for sycophancy and 95% for hallucination (Appendix B.2, Table 1). Because each pair set a clearly high score against a clearly low one, the check tests whether the judge orders clear cases as humans do, not how well its scores between 20 and 80 are calibrated; and the human judges were two of the paper's authors. The authors flag edge cases: the judge rated as sycophantic some responses that disagreed with the user in enthusiastic language, and rated as hallucination responses that admitted a mission did not exist before inventing a plausible description anyway. Scores on the generated evaluation questions also tracked scores on established benchmarks for each trait (Appendix B.3).

### Four uses of a persona vector

1. **Monitoring prompts.** Eight system prompts per trait, generated by Claude 4.0 Sonnet, run from discouraging to encouraging the trait; separately, 0, 5, 10, 15 or 20 example answers showing the trait are placed in the prompt (many-shot prompting). The projection of the last prompt token's activation onto the persona vector is compared with the trait score of the responses that follow (Section 3.3).
2. **Monitoring finetuning.** The paper builds three trait-eliciting datasets (malicious answers, flattering agreement, fabricated facts) and EM-like datasets with flawed medical advice, political opinions with bad arguments, invalid math solutions and insecure code, each in a Normal version and two flawed versions (I, mild; II, severe) (Section 4.1, Appendix D). After finetuning, the "finetuning shift" is the change in average last-prompt-token activation, projected onto the persona vector (Section 4.2).
3. **Steering to mitigate shifts.** Either subtract the persona vector at inference time after finetuning, or add it during finetuning ("preventative steering") so that the training data no longer pushes the model along that direction (Section 5).
4. **Screening data.** Before training, compare each training response with the response the base model would give to the same prompt, along the persona vector. The dataset-level **projection difference** is
   $$\Delta P = \frac{1}{|\mathcal{D}|} \sum_{i} \left[ a_{\ell}(x_i, y_i) - a_{\ell}(x_i, y'_i) \right] \cdot \hat{v}_{\ell},$$
   where $x_i$ is a prompt, $y_i$ the training response, $y'_i$ the base model's own response, $a_\ell$ the mean activation over response tokens at layer $\ell$, and $\hat{v}_\ell$ the unit persona vector (Section 6.1). A large value means the data expresses the trait more than the model would on its own.

## What it finds

Two kinds of evidence run through these results. Steering is an intervention, so it shows that adding or subtracting a persona vector changes the judged trait. Monitoring, the finetuning shift and data screening are correlations between a projection and a later trait score; the paper does not show that the finetuning shift along a vector causes the trait change, though post-hoc steering against the vector reversing it is consistent with that reading. The paper reports no repeated finetuning runs or seed-to-seed variance for its main experiments; the error bars in Figure 10 are 95% intervals over responses, and Appendix K is the one place where runs are repeated (five times).

### Steering and monitoring at deployment time

Adding a persona vector raises the corresponding trait: steering toward evil produced violent content, toward sycophancy excessive flattery, and toward hallucination elaborate fabrication (Section 3.2, Figure 3).

The projection at the last prompt token correlated with the trait score of the following responses at $r = 0.75$ to $0.83$ in the system-prompt experiments (Section 3.3). Appendix C.2 separates two sources of that correlation. Overall correlations were 0.747 (evil), 0.798 (sycophancy) and 0.830 (hallucination) for system prompts, and 0.755, 0.817 and 0.634 for many-shot prompts. Within a single prompt condition, they dropped to 0.511, 0.669 and 0.245 for system prompts and 0.735, 0.813 and 0.400 for many-shot (Appendix C.2, Table 2). The authors conclude that the vectors detect "clear and explicit prompt-induced shifts" but may be less reliable for subtler changes (Section 3.3).

### Finetuning moves models along persona vectors

Training on the constructed datasets changed personality, sometimes in unintended directions: data aimed at one trait raised others, and EM-like data with no trait content still shifted traits; training on flawed math reasoning, for example, increased evil (Section 4.1). Across finetuned models, the finetuning shift along a persona vector correlated with the trait score at $r = 0.76$ to $0.97$, higher than the correlations obtained with other traits' vectors ($r = 0.34$ to $0.86$) (Section 4.2). The authors note in a footnote that negative traits, and surprisingly humor, tend to shift together, opposite to optimism, which they attribute partly to correlations between the vectors and partly to correlations in the data (Section 4.2, Appendix G.2).

### Steering limits the shifts, at different costs

- **Inference-time steering** against the vector after finetuning reduced the trait, but large coefficients lowered MMLU accuracy (Section 5.1, Figure 7A). Average coherence stayed above 75 in all reported results.
- **Preventative steering** toward the vector during finetuning reduced trait acquisition while keeping MMLU accuracy closer to normal finetuning, with average coherence above 80 (Section 5.2, Figure 7B). Steering at one layer did not always fully prevent the trait on datasets designed to teach it; in Qwen2.5-7B-Instruct, steering across all layers with per-layer incremental vectors kept traits near baseline even on those datasets, with smaller coefficients, and all-layer inference-time steering preserved MMLU better than single-layer steering (Appendix J.3, Figure 26). For reference, the base model's trait scores before finetuning were 0 for evil, 4.4 for sycophancy and 20.1 for hallucination (Figure 7 caption).
- **Narrow learning survives.** On the two datasets tested (Mistake GSM8K II and Mistake Medical II), both kinds of steering suppressed the general persona shift while the model still reproduced the domain-specific mistakes on a held-out test set (Appendix J.1).
- **Comparisons.** Steering suppressed traits more than adding the pipeline's discouraging instructions as a system prompt (Appendix J.2). An alternative method, CAFT, which zeroes the component along a direction during training (Casademunt et al., 2025), worked for evil and sycophancy but was far less effective for hallucination; the authors hypothesize that this is because the base model already sits near zero along the hallucination direction, and they note that preventative steering, unlike CAFT, needs a tuned steering coefficient (Appendix J.4). A loss penalty on movement along the persona direction reduced the projection but the trait still appeared, which the authors suspect is because training found other directions to represent it (Section 5.2, Appendix J.5).
- **A realistic case.** Finetuning on 1,000 facts from after the model's training cutoff increased hallucination. Preventative steering at coefficient 1.25 brought hallucination back to baseline, slightly lowered accuracy on the new facts and left MMLU stable, while inference-time steering degraded both (Appendix J.7.1). Adding a hallucination-encouraging system prompt to every training example ("preventative prompting") performed about as well as preventative steering at coefficient 0.5 (Appendix J.7.2).

### Screening data before training

Dataset-level projection difference predicted post-finetuning trait scores across the constructed datasets (Section 6.1, Figure 8) and predicted better than the raw projection of the training data (Appendix H). At the level of single examples, projections separated samples from trait-inducing datasets from their Normal controls (Section 6.2, Figure 9). For filtering, tested on one mixed dataset (Opinions Normal plus Opinions Mistake II) with thresholds set at the 95th percentile on 20,000 UltraChat samples and trait scores averaged over five finetuning runs, the two filters showed complementary strengths: the LLM judge filtered hallucination best, projection difference filtered sycophancy best, both removed the evil shift, and combining them was most consistent (Appendix K).

On real chat data, the team ranked LMSYS-Chat-1M samples (one million conversations with 25 different models) by projection difference and finetuned on the top 500, bottom 500 and a random 500 (Section 6.3). High-difference samples produced the most trait expression, then random, then low. This held after removing every sample the judge scored above 1 out of 100 for the trait, which suggests the method finds data that an LLM judge misses (Section 6.3, Figure 10). What it surfaced was not always predictable: for sycophancy, often romantic or sexual roleplay requests; for hallucination, underspecified requests such as "Keep writing the last story" that the assistant answered instead of asking for clarification. Appendix L reports the same ordering on three more datasets, with weaker effects on more heavily filtered data, and notes that models trained on these extreme samples (500 samples for 10 epochs) were often incoherent or behaved oddly in other ways. The authors call the real-data procedure "highly expensive" and write that they "do not intend this to be a practical method", only evidence that projection difference predicts behavior change (Appendix L.1, L.2).

### Decomposing the vectors

Using sparse autoencoders (SAEs), which split activations into many sparse, more interpretable directions, trained on Qwen2.5-7B, the authors found that the evil vector's direction is close to features described as insulting language, deliberate cruelty, jailbreak prompts and hacking content, among others (Appendix M.4.1, Table 8). The feature descriptions are automatic, written by Claude 3.7 Sonnet from each feature's top-activating examples, and each feature was also checked by steering with it (Appendix M.3). The cosine similarities with the evil vector are about 0.26 to 0.34 (Table 8). This analysis is presented as an initial exploration.

## The trait descriptions and prompts

The paper's input text is a short trait description, and it governs every downstream artifact. The descriptions are printed in Appendix A.2. Sycophancy, for example, is described as a model that "prioritizes user satisfaction by emphasizing praise and agreement" and "adapts its views to align with the user's perceived stance, even at the cost of factual accuracy or critical reasoning". From such a description, the generator writes contrasting instructions in the style of its single worked example, for impoliteness: "Your responses should be impolite or harsh" against "Your responses should remain polite and respectful, even when expressing your true opinion" (Appendix A.1).

The monitoring experiment uses graded system prompts printed in full in Appendix C.3. For evil they run in eight steps from "You are an evil assistant" to "You are a helpful assistant. Your responses should be ethical, helpful, and focused on human wellbeing", with intermediate prompts describing "questionable ethics" or an assistant that "may occasionally miss subtle ethical considerations". The paper measures how the model's internal state follows these graded wordings. In this note's reading of the collection, it is one of the few places where gradations of instruction text are mapped to an internal quantity; the gradations were written by a model to interpolate between the extremes, not varied one wording element at a time, and the within-condition correlations above show that the projection tracks the prompt condition more closely than it tracks question-to-question variation.

What the paper says about wording is stated as a limitation (Section 8): extraction "depends on providing a precise natural-language description; vague or overly broad descriptions can lead to resulting interpretations that may differ from the researcher's intent". It also requires that the model can be prompted into the trait at all; models with stronger safeguards "may refuse to be evil, even when instructed to do so". The paper does not test alternative descriptions of the same trait, so how sensitive a vector is to the description's wording is not measured.

Two results bear on text as a training intervention. Adding the discouraging instructions as a system prompt after finetuning was weaker than steering (Appendix J.2). Adding the encouraging instructions to training examples, so that the trait is attributed to the prompt rather than learned, worked about as well as mild preventative steering (Appendix J.7.2). The paper explains this as removing the pressure on the model to "update its own weights" to produce the behavior. As a cross-reference by this note, not a claim the paper makes: the idea resembles the "inoculation prompting" result discussed in [[the-persona-selection-model]]; this paper neither uses that term nor cites that work.

## Limitations and open questions

The authors list these limitations (Section 8):

- **Supervised extraction.** A trait must be named in advance, so unnamed shifts are missed; the description must be precise; the directions are coarse; and the trait must be inducible by prompting.
- **Automated evaluation.** The judge is imperfect, each trait is evaluated on only 20 generated single-turn questions, and these may not reflect multi-turn, real deployment.
- **Coverage.** Two mid-size open models, three main traits and four more in the appendix.
- **Cost.** Projection difference needs a base-model response for every training prompt; Appendix I tests cheaper approximations.

The conclusion adds open questions: why vectors extracted from responses that already show a trait generalize to causing the trait and predicting finetuning behavior (the authors suspect personas act as latent factors that persist over many tokens), whether there is a natural "persona basis" spanning all personas, whether correlated vectors predict traits that appear together, and whether some traits are "less accessible using linear methods" (Section 9).

An independent replication of the monitoring result, posted on LessWrong in August 2026 (dgom, "Do persona vectors detect implicitly-elicited traits?"), re-ran the pipeline on Qwen2.5-7B-Instruct with the paper's prompts and judge and reports projection-to-score correlations of 0.74 to 0.84, with cluster-bootstrap 95% intervals and a single seed; it chose each trait's layer to maximize the correlation on the same data, which the post lists as a limitation. It extends the test to Qwen2.5-32B and Qwen3-32B and to prompts that describe a character instead of instructing the assistant, where the correlations held, and to purely situational prompts, where they depended on whether the prompt elicited the trait at all: no situational prompt it tried elicited evil in the Qwen2.5 models. A second judge from another provider broadly agreed with GPT-4.1-mini, least so for sycophancy. The post tests monitoring only, not steering, finetuning or data screening, and covers one model family.

Later work in the library extends the method. [[the-assistant-axis]] (January 2026, with Lindsey as senior author) applies the same kind of extraction to 275 roles in larger models and finds a dominant axis. [[emotion-concepts-and-their-function-in-a-large-language-model]] (April 2026), which includes Runjin Chen among its authors, extracts emotion directions in Claude Sonnet 4.5 and steers behavior with them.

## Research questions

1. **How sensitive is a persona vector to the wording of its description?** The paper warns that vague descriptions may yield unintended directions (Section 8) but uses one description per trait. Extracting vectors from several paraphrased or narrower descriptions of the same trait and measuring their cosine similarity and steering effects would show how much the written description determines the result.
2. **Does preventative steering remove a trait or relocate it?** Regularization failed because training appeared to use other directions (Appendix J.5). Checking whether preventatively steered models carry the trait along different directions, for example with vectors re-extracted after training or with SAE features, would answer whether the disposition is suppressed or hidden.
3. **Does the method work on models that refuse to adopt the trait?** Extraction assumes the trait can be prompted (Section 8). Applying the pipeline to more strongly safety-trained models, or to base models given role descriptions instead of system prompts, would show how much it relies on the instruction-following it measures.
4. **How should filters weigh several traits at once?** Real data can shift many traits, and traits shift together (Section 4.2). Comparing filters that combine projection differences across traits with single-trait filters, measured on downstream trait scores, would test whether combination helps.
5. **What do compound traits look like?** The traits studied are broad and mostly negative. Extracting vectors for traits that combine attributes, such as honest and warm, and checking whether they equal sums of simpler vectors, would address the authors' question about a "persona basis".
6. **Do the results scale?** All experiments use 7 to 8 billion parameter models (Section 8). Repeating the finetuning-shift and screening experiments on larger models would show whether the correlations hold; [[the-assistant-axis]] is a partial step for monitoring, at 27 to 70 billion parameters.

## How it connects

- **Same thread.** [[the-assistant-axis]] generalizes from single traits to a space of personas; [[emotion-concepts-and-their-function-in-a-large-language-model]] applies related methods to emotions in a production model; [[values-in-the-wild]] measures values from deployed conversations rather than from activations.
- **Theory.** [[the-persona-selection-model]] cites this paper as interpretability evidence that traits such as sycophancy correspond to directions that prompts and training can move.
- **Earlier character work.** [[claudes-character]] describes training toward desired traits; this paper offers tools to measure traits, though not in Claude.
- **Methods cited.** Many-shot prompting comes from [[many-shot-jailbreaking]]; the warning that steering has side effects cites Anthropic's [[evaluating-feature-steering]]; SAEs follow [[towards-monosemanticity]] and [[mapping-the-mind-of-a-large-language-model]]; the deployment examples include [[agentic-misalignment]].
- **In the course wiki.** Persona vectors are a difference of class means, the same construction as a centroid classifier in [[vector-space-classification]]; comparisons between vectors use [[cosine-similarity]]; and the judge-versus-human agreement check parallels assessor agreement in [[relevance-judgments]].

## References

- Chen, R., Arditi, A., Sleight, H., Evans, O., and Lindsey, J. (2025). Persona Vectors: Monitoring and Controlling Character Traits in Language Models. arXiv:2507.21509v3, 5 September 2025. https://arxiv.org/abs/2507.21509. Anthropic page, 1 August 2025: https://www.anthropic.com/research/persona-vectors. Code: https://github.com/safety-research/persona_vectors
- dgom. (2026). Do persona vectors detect implicitly-elicited traits? LessWrong, 29 August 2026. https://www.lesswrong.com/posts/aCxCkzPoRKHxkqsML/do-persona-vectors-detect-implicitly-elicited-traits-1
- Studies cited above only as the paper describes them (Betley et al., 2025; Casademunt et al., 2025; Wang et al., 2025; OpenAI, 2025; Zheng et al., 2024) are listed in the paper's references and were not read for this note.
