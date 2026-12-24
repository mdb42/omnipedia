---
title: Circuits Updates – December 2026
summary: A one-item Anthropic interpretability update from the Anthropic Fellows Program, summarizing a paper that gives natural language autoencoders activations from many layers and an attention-pooled summary of earlier positions, adds a brief factuality reward, and builds auditing-style evaluations on Qwen3-8B; the improved recipe beat the original on most evaluations, two evaluations did not improve, and the update says Anthropic adopted some of the changes internally, recommending the multilayer and pooling changes most.
tags: interpretability, natural language autoencoders, activation verbalizers, alignment auditing, evaluations, circuits updates, Anthropic Fellows
parent: anthropic-research
date: 2026-12-11
authors: Marco Bazzani and Dan Mossing (authors of the summarized paper; the update names Bazzani as project lead, Anthropic Fellows Program)
source: https://transformer-circuits.pub/2026/december-update/index.html
---

The December 2026 Circuits Update (Transformer Circuits, 11 December 2026) summarizes an Anthropic Fellows Program project led by Marco Bazzani, reported in the paper "Evaluating and Improving Natural Language Autoencoders" by Bazzani and Dan Mossing (arXiv:2611.19507). Natural language autoencoders (NLAs) describe a model's activations in text. The paper gives the NLA activations from 28 layers and an attention-pooled summary of earlier positions, and adds 50 iterations of a factuality reward from a Claude Opus 4.8 judge. It builds evaluations modeled on auditing tasks, all on Qwen3-8B. The improved recipe beat the original on most evaluations; most of the gain in claim accuracy came from the factuality reward. Hint influence and blog author age did not improve, and some evaluations declined with training past about 100 iterations. The update says Anthropic adopted "some of these improvements" internally, recommends the multilayer and pooling changes most, and says the factuality reward was not adopted. The paper's figures print no values, and its graders are Claude models.

## About this update and its version of record

Circuits Updates are informal posts. This one asks readers to treat its results "like those of a colleague sharing some thoughts or preliminary experiments for a few minutes at a lab meeting, rather than a mature paper" (introduction). Its single item links a LessWrong post by Bazzani (posted 11 December 2026, no comments when read on 23 December), the arXiv paper and the code (github.com/safety-research/nla-release). The paper is the version of record here; it was first submitted on 14 November 2026, and its v2, read for this note, is dated 11 December 2026. The text of v1 differs from v2 only in the typesetting of two formulas (word-level comparison of the two PDFs' extracted text, 24 December 2026).

**Date.** The update prints no date and the site index lists it under "December 2026". The index's link carries the date 11 December 2026 in a `data-date` attribute (read 23 December 2026), the same day as the LessWrong post and the arXiv v2.

## What the paper does

An NLA, introduced in the work summarized in [[natural-language-autoencoders|Natural Language Autoencoders]], pairs an activation verbalizer, trained by reinforcement learning to describe an activation, with a reconstructor that predicts the activation from the description (paper, Section 1). The baseline here reads one residual-stream activation from layer 24 of Qwen3-8B and was trained for 500 GRPO iterations (Section 2). The paper makes four changes (Section 4):

1. **Multilayer input.** The verbalizer receives activations from layers 8 to 35 at the read position; the reconstruction target stays layer 24. Motivation: the baseline recovered some Taboo secret words better from early layers than from layer 24.
2. **Attention pooling.** A learned attention layer pools earlier layer-24 activations into one extra input.
3. **Factuality supervision.** After 500 iterations, 50 more iterations add a reward from a Claude Opus 4.8 judge for verifiably true claims and a penalty for false ones (Appendix B.2). It lowered steering sensitivity, with no other meaningful regression reported; applied throughout training, it made verbalizations "vague and hedgy" (Section 4.3).
4. **Multiscale training.** Training on mean-pooled windows of several widths, to cover long transcripts with fewer calls. It is not part of the improved recipe.

The evaluations are latent knowledge (blog author age, a book's historical period, an essay writer's native language), hint influence (whether removing a misleading hint would change the model's wrong answer), and fabrication on tasks made impossible by a broken tool. Auxiliary evaluations are Taboo secret words, injected steering vectors, MATH technique and claim accuracy (Section 3). Except where noted, a Claude Opus 4.8 judge scores them (Appendix A); the steering evaluation is judged by Claude Sonnet 4.6, with Claude Sonnet 5.5 for the about 4% of verbalizations Sonnet 4.6 refuses. No human validation of the judge is reported. The fabrication evaluation is not used to compare variants because "it has very large seed noise" (Section 3.1.3).

## What it finds

- **Improved recipe.** With three seeds per recipe, the improved NLA beat the baseline at final checkpoints on most evaluations, most on claim accuracy, steering, native language and Taboo (Figure 4). The figure prints no values. The LessWrong post adds that "most of the large improvement in claim accuracy comes from factuality supervision", with attention pooling helping "somewhat."
- **No change on two evaluations.** Hint influence and blog author age responded neither to recipe changes nor to training beyond about 100 iterations (Section 5). The authors offer three hypotheses: the information is not in the activations, it is not rewarded by reconstruction, or it is not yet learned.
- **Training length.** Every evaluation improved sharply in the first 100 iterations; afterwards some kept improving, others stayed flat, and MATH and historical period declined while the reconstruction reward kept rising (Figures 13 and 14). The update summarizes this as "steeply diminishing returns" after the first 100 or so steps; the paper's abstract says extended training "can hurt performance on some of our auditing evaluations."
- **Transfer.** The latent-knowledge evaluations depend on the audited model being unable to state the attribute. Claude Opus 4.8 reads these attributes from text much more accurately than Qwen3-8B, so the evaluations do not transfer to it (Section 3.3; Figure 2).

## What the update adds

The update reports Anthropic's own use: "We've adopted some of these improvements internally and found they make NLAs substantially more useful by e.g. reducing confabulation." It recommends multilayer input and pooling most, and says Anthropic has not adopted factuality supervision or multiscale training; it does not list which improvements were adopted. No internal measurements are given. In the paper, factuality supervision "substantially improves" claim accuracy (Section 4.3; Figure 9), and the LessWrong post attributes "most of" the claim-accuracy gain to it, a component the update says was not adopted; the confabulation finding the update reports for its own models therefore rests on evidence it does not show. This note points out the difference; neither source discusses it.

## Limitations and open questions

- One audited model (Qwen3-8B), three seeds per recipe, and values shown only in plots.
- Evaluations scored by a Claude Opus 4.8 judge without reported human validation; the warm-start targets are written by Claude Sonnet 4.6 (Appendix B.1).
- Internal adoption is a statement without data.

## Research questions

1. **Which change reduces confabulation in practice?** Reporting claim accuracy for the multilayer and pooling NLA without factuality supervision, on the models where Anthropic uses it, would test the update's statement.
2. **Do the gains hold on larger models?** Repeating the evaluations on a more capable model, with latent attributes it cannot state, as Section 3.3 suggests, would show whether the improvements transfer.
3. **Can the objective reward auditing-relevant content?** Modifying the reconstruction objective and testing whether MATH and historical period stop declining after 100 iterations would address the authors' second hypothesis.

## How it connects

- **The method.** [[natural-language-autoencoders|Natural Language Autoencoders]] (7 May 2026) introduced NLAs and reports their use in pre-deployment audits; its note records a LessWrong study of NLA robustness to initialization.
- **The team's priorities.** The [[interpretability-team-priorities-update|priorities update]] (3 December 2026) names "major improvements to NLAs" among metamodel advances used in production monitoring; this note connects that statement to this update, which appeared eight days later.
- **Other activation readers.** [[activation-oracles|Activation Oracles]] supplies the Taboo organisms used here; [[a-global-workspace-in-language-models|A global workspace in language models]] introduces the Jacobian lens, another activation-decoding method.
- **Within this batch of updates.** [[circuits-updates-october-2026|Circuits Updates – October 2026]] and [[circuits-updates-june-2026|Circuits Updates – June 2026]] are also single Anthropic Fellows items.

## References

- Bazzani, M., and Mossing, D. (2026). Anthropic Fellows Program: Evaluating and Improving Natural Language Autoencoders. In Circuits Updates – December 2026, Transformer Circuits Thread. https://transformer-circuits.pub/2026/december-update/index.html
- Bazzani, M., and Mossing, D. (2026). Evaluating and Improving Natural Language Autoencoders. arXiv:2611.19507v2, 11 December 2026. https://arxiv.org/abs/2611.19507
- Bazzani, M. (2026). Evaluating and Improving Natural Language Autoencoders. LessWrong, 11 December 2026. https://www.lesswrong.com/posts/MPrF5Smyrkz98vMxB/evaluating-and-improving-natural-language-autoencoders
- Fraser-Taliente, K., et al. (2026). Natural Language Autoencoders Produce Unsupervised Explanations of LLM Activations. Transformer Circuits Thread. https://transformer-circuits.pub/2026/nla/index.html
- Code: https://github.com/safety-research/nla-release (not inspected)
