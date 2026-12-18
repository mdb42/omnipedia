---
title: Open-sourcing circuit tracing tools
summary: A May 2025 announcement that Anthropic released an open-source library for generating attribution graphs on open-weights models (Gemma-2-2b and Llama-3.2-1b), with an interactive graph explorer hosted by Neuronpedia; the work was led by Anthropic Fellows with Decode Research.
tags: interpretability, attribution graphs, circuit tracing, open source, tooling, announcement
parent: anthropic-research
date: 2025-05-29
authors: Anthropic
source: https://www.anthropic.com/research/open-source-circuit-tracing
---

Anthropic's post of 29 May 2025 announces `circuit-tracer`, an open-source library that builds attribution graphs on open-weights models, named as Gemma-2-2b and Llama-3.2-1b, with a Neuronpedia frontend for generating, annotating and sharing graphs; at release, interventions ran only from Python. Anthropic Fellows Michael Hanna and Mateusz Piotrowski built the library, and Decode Research the Neuronpedia integration. As released it used per-layer transcoders, not the cross-layer transcoders of Anthropic's March 2025 papers (support for those came in version 0.2.0, August 2025), so results on these models are not a direct replication. The post reports no new findings and no measure of how often graphs are interpretable on these models.

In March 2025 Anthropic described a method for tracing the internal steps a language model takes on a given prompt, and applied it to its own Claude 3.5 Haiku ([[tracing-the-thoughts-of-a-large-language-model|Tracing the thoughts of a large language model]]). The post "Open-sourcing circuit tracing tools", published on 29 May 2025, announces that Anthropic is open-sourcing the method "so that anyone can build on our research", with tools that apply it to open-weights models. It is a short announcement of under 400 words and reports no new findings.

## What was released

The method builds **attribution graphs**: for one prompt and one output, a graph of the interpretable features active in the model and the direct effects between them, which the post says "(partially) reveal" the steps the model took to reach the output. (The earlier note explains the method, including the transcoders that supply the features.) One difference from the March papers is not in the post but in the repository: as released, the library used per-layer transcoders (GemmaScope's for Gemma-2-2b, and transcoders with a skip connection trained by the library's authors for Llama-3.2-1b), whereas the March papers used cross-layer transcoders; support for cross-layer transcoders arrived in version 0.2.0 (5 August 2025). The release has two parts:

- an open-source library, `circuit-tracer` (released at github.com/safety-research/circuit-tracer, which now redirects to github.com/decoderesearch/circuit-tracer), that generates attribution graphs on popular open-weights models;
- an interactive frontend hosted by Neuronpedia, where users can generate graphs for prompts of their own choosing and explore them in the browser.

The post lists three uses: tracing circuits by generating attribution graphs; visualizing, annotating and sharing graphs; and testing hypotheses by changing feature values and observing how outputs change. At release, the README says, interventions were possible only from a Python script or notebook, not on Neuronpedia. The post names two models, Gemma-2-2b and Llama-3.2-1b, on which the team has used the tools to study multi-step reasoning and multilingual representations, with examples in a demo notebook. That tutorial notebook, as released, reruns two case studies from the March biology paper on Gemma-2-2b (the two-step "capital of the state containing Dallas" prompt and a cross-language antonym prompt) and tests the annotated graphs with interventions on single prompts; its own commentary notes interventions that had little effect. The Gemma graphs use transcoders trained as part of the GemmaScope project (closing credits). The post also publishes attribution graphs that the team has not analyzed and invites others to find circuits in them.

## Later versions of the library

The repository has changed since the post, so a reader using the library today is not using the May 2025 release. From its GitHub release notes (checked 12 November 2026, latest version 0.5.3 of 14 October 2026):

- **0.2.0 (5 August 2025)** added cross-layer transcoders, released cross-layer transcoders for Gemma-2-2b and Llama-3.2-1b, added transcoder support for the Qwen3 models, and added text generation with feature interventions.
- **0.3.0 (8 January 2026)** added a second backend (NNsight) so that models outside TransformerLens can be traced, given transcoders for them, and support for Google DeepMind's GemmaScope 2 transcoders for Gemma 3.
- **0.3.1 (14 January 2026)** fixed error nodes for transcoders with skip connections, which "were computed without accounting for the skip connection, resulting in inflated error nodes and outward edges"; the notes say this "would have affected Llama 3.2 1B graphs made with skip transcoders". The notes do not say which versions had the bug. In the code as first released, the error computation included the skip connection (this note's reading of the code).
- **0.4.0 (23 February 2026)** allowed attribution from arbitrary tokens or directions rather than only the top output tokens, and states that the library is now part of Decode Research.
- **0.5.0 (18 April 2026)** added Top-K transcoders, among them transcoders for Llama 3.1 8B Instruct.

The current README also says that interventions can now be run on Neuronpedia for Gemma-2 (2B).

## Who built it and why

The library was developed by Anthropic Fellows Michael Hanna and Mateusz Piotrowski, mentored by Emmanuel Ameisen and Jack Lindsey; the Neuronpedia integration was built by Decode Research (Johnny Lin and Curt Tigges). The post ties the release to an essay by Anthropic's CEO, Dario Amodei, on the urgency of interpretability, summarizing its point that understanding of models' inner workings "lags far behind" progress in capabilities, and states the aim as making it easier for the wider community to study what happens inside language models.

## Limitations and open questions

The post itself states no limitations beyond the word "partially": attribution graphs reveal only part of a model's computation. The March papers, as summarized in the earlier note, report that graphs gave satisfying insight on about a quarter of the prompts tried on Claude 3.5 Haiku. The post does not report how often graphs on Gemma-2-2b or Llama-3.2-1b give such insight, or how faithful the replacement models are on these models. Because the released library used per-layer rather than cross-layer transcoders, results on the open models are not a direct replication of the March method; the demo notebooks test individual graphs by intervention, one prompt at a time, and report no aggregate measure.

## Research questions

1. **Do the case-study mechanisms reported for Claude 3.5 Haiku appear in small open models?** The tutorial notebook reruns two of the Haiku case studies on Gemma-2-2b, one prompt family each, and neither the post nor the notebook compares the other case studies. Running the remaining March case-study prompts through the library on Gemma-2-2b and Llama-3.2-1b would show which mechanisms recur.
2. **How often do graphs on open models give interpretable answers?** The March work reports about a quarter of prompts for Claude 3.5 Haiku. A comparable count for the open models would show whether the rate depends on model size or on the transcoders used.
3. **Does community annotation of the unanalyzed graphs agree across annotators?** The post invites outside analysis. Having several researchers label the same graphs independently would measure how much interpretation depends on the analyst.
4. **Can behavior defined by written instructions be traced?** The tools support any prompt. Comparing graphs for the same request with and without a system-prompt instruction would show where in the model such an instruction takes effect.

## How it connects

- [[tracing-the-thoughts-of-a-large-language-model|Tracing the thoughts of a large language model]] introduces the method this post releases and is the page the post links to; that note lists this release as a later item.

## References

- Anthropic. (2025, May 29). *Open-sourcing circuit tracing tools*. Library by M. Hanna and M. Piotrowski (Anthropic Fellows), mentored by E. Ameisen and J. Lindsey; Neuronpedia integration by Decode Research (J. Lin, C. Tigges). https://www.anthropic.com/research/open-source-circuit-tracing
- Hanna, M., Piotrowski, M., Lindsey, J., and Ameisen, E. (2025). circuit-tracer. Software library. Released at https://github.com/safety-research/circuit-tracer (commit 8b6d10a, 29 May 2025); now https://github.com/decoderesearch/circuit-tracer. README at release, tutorial notebook at release and release notes for versions 0.2.0 to 0.5.3 read for this note.
