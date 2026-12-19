---
title: Decomposing Language Models Into Understandable Components
summary: Anthropic's short public summary of the Towards Monosemanticity paper, explaining why single neurons are hard to interpret, how dictionary learning breaks a 512-neuron layer into more than 4,000 interpretable features, and why the authors saw scaling the method up as mainly an engineering problem.
tags: interpretability, dictionary learning, features, summary post
parent: anthropic-research
date: 2023-10-05
authors: Anthropic (summary of Bricken, Templeton, Batson et al.)
source: https://www.anthropic.com/research/decomposing-language-models-into-understandable-components
---

Anthropic's post of 5 October 2023 summarizes the paper Towards Monosemanticity for a general audience and adds no results of its own. Its headline is that dictionary learning decomposed a 512-neuron layer of a transformer language model into more than 4,000 features, such as DNA sequences, legal language and Hebrew text (in the paper, 4,096 features from a one-layer model, 460 excluded as dead or ultralow-density). A blinded human evaluator and an automated method both scored the features more interpretable than neurons. The post gives no scores and omits the paper's caveats, so the paper should be cited for any result. It says that for the first time the authors see the next obstacle to interpreting large models as "engineering rather than science".

This is a short post on anthropic.com, published on 5 October 2023, that introduces the paper [[towards-monosemanticity|Towards Monosemanticity: Decomposing Language Models With Dictionary Learning]] to a general audience. It reports no results beyond the paper's, so this note is brief: it records what the post says, how it frames the work, and where its numbers come from. The methods, results and limitations are covered in the note on the paper.

## What the post says

### The problem: neurons do not have consistent meanings

The post opens with an analogy to neuroscience. The arithmetic each neuron performs is known exactly, yet that does not explain the network's behavior, which makes failures hard to diagnose and safety hard to certify. Unlike brain research, experiments on artificial networks are easy: every neuron can be recorded and any of them silenced or stimulated. The obstacle is that individual neurons respond to unrelated things. The post's example is a single neuron in a small language model that is active on academic citations, English dialogue, HTTP requests and Korean text, and a neuron in a classic vision model that responds to both cat faces and the fronts of cars.

### The proposed unit: features

The post describes **features** as patterns, specifically linear combinations, of neuron activations, found by a method called dictionary learning, and presents them as better units of analysis than neurons. It states that in a transformer language model a layer with 512 neurons was decomposed into more than 4,000 features, representing things such as DNA sequences, legal language, HTTP requests, Hebrew text and nutrition statements. These figures match the paper, where the main dictionary (run A/1) has 4,096 features learned from a 512-neuron MLP layer of a one-layer transformer; the paper excludes 460 of them from its analyses as dead or as an "ultralow density" cluster it judges an artifact of training ("Global Analysis"). The post's statement that most of these properties are invisible in individual neurons is demonstrated in the paper for the features it studies in detail, such as the Arabic and Hebrew script features, by searching for neurons that respond to the same context.

### The evidence summarized

The post summarizes four lines of evidence from the paper:

- a blinded human evaluator scored features as much more interpretable than neurons (in the paper, the evaluator is one of the authors, scoring 412 activation intervals across 162 features and neurons);
- an automated method, in which a large language model writes descriptions of features and "another model" is scored on predicting activations from them, also favored features (in the paper, Claude 2 writes the explanations and Claude, in a new interaction, makes the predictions);
- artificially activating a feature changes the model's output in predictable ways (in the paper, shown with examples for individual features such as the Arabic script and base64 features, without an aggregate measure);
- features are largely shared between different models, and changing the number of features learned acts as a "knob" for viewing the model at coarser or finer resolution (in the paper, "different models" are two copies of the same one-layer architecture trained on the same data with different random seeds, which the paper calls "the most minimal version of universality one could hope for", plus qualitative resemblances to features reported elsewhere).

The post gives no numbers for these comparisons; the scores (for example, a median rubric score of 0 for neurons against 12 of a possible 14 for feature intervals) are in the paper's Global Analysis section. It also omits the paper's caveats, among them that features from a control model with shuffled weights score higher on median automated activation prediction than the real features, because many are single-token features (appendix "Randomized Transformer"); these are covered in the note on the paper.

### The framing

The post places the work within Anthropic's investment in mechanistic interpretability and says the hope is to monitor and steer model behavior from the inside. It names the next challenge as scaling from the small model to frontier models, and states: "For the first time, we feel that the next primary obstacle to interpreting large language models is engineering rather than science." The paper makes a related point in its Future Work section, while also listing open scientific questions (scaling laws for dictionary learning, how to recognize good features, and superposition in attention layers).

## How it connects

- [[towards-monosemanticity|Towards Monosemanticity]] is the paper the post summarizes; cite the paper for any result.
- [[toy-models-of-superposition|Toy Models of Superposition]] explains why neurons mix unrelated meanings, the problem the post opens with.
- [[mapping-the-mind-of-a-large-language-model|Mapping the Mind of a Large Language Model]] (May 2024) is the equivalent summary post for the scaled-up follow-up on Claude 3 Sonnet.

## References

- Anthropic. (2023, October 5). Decomposing Language Models Into Understandable Components. https://www.anthropic.com/research/decomposing-language-models-into-understandable-components
- Bricken, T., Templeton, A., Batson, J., Chen, B., Jermyn, A., et al. (2023). Towards Monosemanticity: Decomposing Language Models With Dictionary Learning. Transformer Circuits Thread. https://transformer-circuits.pub/2023/monosemantic-features/index.html
