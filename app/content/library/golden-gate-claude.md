---
title: Golden Gate Claude
summary: A short Anthropic post (23 May 2024) announcing a 24-hour public demonstration on claude.ai of Claude 3 Sonnet with its Golden Gate Bridge feature turned up, as found in the Scaling Monosemanticity paper, so that most replies mentioned the bridge; it presents feature steering as a direct change to internal activations, distinct from prompting or fine-tuning, and reports no new results.
tags: interpretability, sparse autoencoders, features, steering, claude 3 sonnet, demonstration
parent: anthropic-research
date: 2024-05-23
authors: Anthropic
source: https://www.anthropic.com/research/golden-gate-claude
---

This unsigned Anthropic post (23 May 2024) announced "Golden Gate Claude", a version of Claude 3 Sonnet with one internal feature, the one that activates on mentions and pictures of the Golden Gate Bridge, turned up, offered to everyone on claude.ai as "a research demonstration only". It followed the Scaling Monosemanticity paper, released, the post says, "On Tuesday" (21 May 2024, two days earlier, this note's conversion), which had found millions of such features with sparse autoencoders and shown that clamping the bridge feature to ten times its maximum activation made the model describe itself as the bridge. In the demonstration, the post says, most replies mention the bridge even when irrelevant: asked how to spend $10, the model suggests paying the bridge toll. The post presents this as evidence that Anthropic is "beginning to understand how large language models really work", and contrasts it with prompting and fine-tuning. It reports no measurements. A notice added later says the model was online for 24 hours.

## What the post says

The post describes the bridge feature as "a specific combination of neurons" that activates on the landmark, and says Anthropic can "tune the strength of their activation up or down" with corresponding changes in behavior. It links the paper's passage on clamping feature 34M/31164353 to ten times its maximum value. It does not say what clamp value or which model snapshot the public demonstration used.

The contrast it draws: this "isn't a matter of asking the model verbally to do some play-acting", nor a system prompt telling Claude to pretend, nor fine-tuning that creates "a new black box"; it is "a precise, surgical change to some of the most basic aspects of the model's internal activations". It closes by saying the same techniques can change the strength of safety-related features, such as those related to dangerous code, criminal activity or deception, and that "With further research, we believe this work could help make AI models safer."

## Versions

The page first appeared at anthropic.com/news/golden-gate-claude and is now served at anthropic.com/research/golden-gate-claude. The earliest Internet Archive capture (20:53 UTC, 23 May 2024) has the same text without the opening notice; the live page begins "UPDATE: Golden Gate Claude was online for a 24-hour period as a research demo and is no longer available", with links to the summary post and the paper.

## Limitations and open questions

- "Precise" and "surgical" are the post's words; the post offers no measurement of off-target effects. Anthropic's later study of 29 steered features found mixed results and off-target effects on bias and capability evaluations ([[evaluating-feature-steering|Evaluating feature steering: A case study in mitigating social biases]], October 2024).
- The comparison with prompting and fine-tuning is a description of method, not a measured comparison; no condition in the post or the paper prompts the model with equivalent text.
- The feature's label is the paper's interpretation, with evidence in the paper's specificity analysis; the July 2024 circuits update found the Golden Gate concept too rare to test for sensitivity ([[circuits-updates-july-2024|Circuits Updates – July 2024]]).

## Research questions

1. **How does feature steering compare with a system prompt?** Matching the demonstration against a model told by prompt to focus on the bridge, scored for topic rate, coherence and capability, would test the post's contrast.
2. **What did users do with it?** An analysis of the 24-hour demonstration's conversations, had one been published, would show how people probed a steered model.

## How it connects

- **The paper and its summary.** [[scaling-monosemanticity|Scaling Monosemanticity: Extracting Interpretable Features from Claude 3 Sonnet]] reports the feature and the steering result, and its note already summarizes this demonstration; [[mapping-the-mind-of-a-large-language-model|Mapping the Mind of a Large Language Model]] is the summary post released two days earlier.
- **Earlier method.** [[towards-monosemanticity|Towards Monosemanticity: Decomposing Language Models With Dictionary Learning]] (October 2023) introduced the dictionary-learning approach on a small model.
- **Steering measured.** [[evaluating-feature-steering|Evaluating feature steering: A case study in mitigating social biases]] (October 2024).

## References

- Anthropic (2024, May 23). Golden Gate Claude. https://www.anthropic.com/research/golden-gate-claude (first published at https://www.anthropic.com/news/golden-gate-claude). Live page fetched 23 December 2026; first archived copy, Internet Archive capture 20240523205313 (70,466 bytes, SHA-256 138c836b…cd05).
- Templeton, A., Conerly, T., et al. (2024). Scaling Monosemanticity: Extracting Interpretable Features from Claude 3 Sonnet. Transformer Circuits Thread. https://transformer-circuits.pub/2024/scaling-monosemanticity/index.html
