---
title: Donating our open-source alignment tool
summary: A short May 2026 announcement that Anthropic has released Petri 3.0, with a separable auditor and target, a realism add-on called Dish and integration with Bloom, and has handed Petri's development to the evaluation nonprofit Meridian Labs so that the tool is independent of any AI lab; a companion Meridian Labs post adds that Bloom moved too and that Dish is a research preview, and neither post measures Dish's effect.
tags: petri, evaluation, automated auditing, open source, evaluation awareness, governance
parent: anthropic-research
date: 2026-05-07
authors: Anthropic
source: https://www.anthropic.com/research/donating-open-source-petri
---

Anthropic's post of 7 May 2026 announces Petri 3.0, which splits the auditor and the target into separate components, adds a realism add-on called Dish that runs the target in its real deployment scaffold, and integrates the focused evaluation tool Bloom. It also hands Petri's development to the evaluation nonprofit Meridian Labs, on the stated reasoning that independence from any AI lab will make its results "neutral and credible". A companion Meridian Labs post adds that Bloom moved too and that Dish is a research preview. Neither post reports experimental results: Dish's effect on evaluation awareness is not measured, and Meridian's governance and funding are not described.

Petri is the open-source auditing framework Anthropic released in October 2025, described in this library in [[petri-open-source-auditing-tool|Petri: An open-source auditing tool to accelerate AI safety research]]. In it, an auditor model builds a simulated scenario from a researcher's instruction and probes a target model, and a judge model scores the transcript for misaligned behavior. This short post, published on 7 May 2026, announces two things: a third version of the tool, and the transfer of its development from Anthropic to an outside nonprofit. It reports no experimental results.

A companion post published the same day, "Introducing Petri 3.0" on the Meridian Labs blog, gives the technical detail; its authors are Kai Fronsdal, J.J. Allaire, Richard Guan, Alexandra Souly, Robert Kirk, Xander Davies and Charles Teague, from Meridian Labs, the UK AI Security Institute and the Cambridge Boston Alignment Initiative. This note reports the Anthropic post first and names the Meridian post wherever a point comes from it.

## How Petri has been used

The post says Petri, developed in the Anthropic Fellows program (the Meridian post adds MATS), has been part of the alignment assessment for every Claude model since Claude Sonnet 4.5, testing for tendencies such as deception, sycophancy and cooperation with harmful requests. It also names one outside user: the UK AI Security Institute, which the post says made Petri "a major part" of how it evaluates models for their propensity to sabotage AI research (linking an April 2026 arXiv paper, the "UK AISI Alignment Evaluation Case-Study", arXiv:2604.00788, whose abstract says its framework "builds on Petri" with a custom scaffold for a coding agent). The Meridian post adds that the Institute used a prototype of Petri 3.0 in its pre-deployment evaluations of Claude Mythos Preview and Claude Opus 4.7.

## What changes in Petri 3.0

The post lists three changes:

- **Adaptability.** Architectural changes split the auditor and the target into separate components that can be modified independently, so the tool can be adapted to more uses.
- **Realism.** The post explains the motivation directly: a model can often tell from artificial details that it is being tested, and "if the model is aware it's being evaluated, the researcher is no longer able to see how the model behaves _in general_." An add-on called Dish makes test setups more realistic, for example by running tests with the model's real system prompt and the real scaffold (the software around the model that helps it pursue its goals) used in deployment.
- **Depth.** Petri is now integrated with [[bloom-automated-behavioral-evaluations|Bloom]], which the post calls "our other open-source alignment tool", and which measures one chosen behavior in depth where Petri explores broadly.

The Meridian post describes the same changes in more detail and with more reserve:

- **Architecture.** In earlier versions the auditor edited the target's message history directly. In 3.0 the two are separate Inspect agents that communicate through a small command protocol (set a system prompt, create a tool, return a tool result, roll back to an earlier turn).
- **Dish.** Dish, "now in research preview", runs the target inside real agent scaffolds such as Claude Code, Codex and Gemini CLI, so the target sees their actual system prompts and tool definitions. The auditor still simulates tool responses, which can contain "small inconsistencies". The post states that "Many realism challenges remain", naming scenario plausibility, conversation structure and task-driven cues. Neither post measures Dish's effect; the Anthropic post's "far more realistic" is a description, not a result.
- **Bloom.** Bloom moved to Meridian Labs along with Petri, and now uses a custom Petri auditor as its backbone. The Anthropic post does not mention Bloom's move; Bloom's original repository now says it is frozen and points to the Meridian version.

## The transfer to Meridian Labs

Development of Petri has been handed to Meridian Labs, described as an AI evaluation nonprofit. The post compares the move to Anthropic's donation of the Model Context Protocol to the Linux Foundation and gives the reason as independence: keeping Petri separate from any AI lab "so that its results will be seen as neutral and credible by those across the industry and beyond." At Meridian Labs, Petri joins the evaluation tools Inspect and Scout in what the post calls a technology stack open to labs, independent researchers and governments.

The Meridian post adds three facts relevant to that aim. Meridian Labs describes itself as a 501(c)(3) nonprofit. "Anthropic will continue to support Petri and use it in its own alignment assessments." And the release was written jointly with UK AI Security Institute staff: three of its seven authors are listed at the Institute, and two of the Meridian authors as UK AISI research affiliates. The Anthropic post links Inspect to the Institute's site (inspect.aisi.org.uk). Neither post describes how Meridian Labs is governed or funded.

The code moved with the project: the original repository, github.com/safety-research/petri, now redirects to github.com/meridianlabs-ai/inspect_petri, the same repository renamed (created August 2025). Its tagged releases run from v0.1.0 (September 2025) and v2.0.0 (22 January 2026) through the 3.0 series to 3.1.1 (1 October 2026), as listed on GitHub in November 2026.

## Limitations and open questions

The post is an announcement. Neither it nor the Meridian post gives measurements of how much Dish reduces evaluation awareness or a comparison of Petri 3.0's results with earlier versions, and neither describes governance arrangements at Meridian Labs beyond the stated aim of independence. The claim that independence will make results more credible is a stated rationale, not a finding. Dish was released as a research preview. The closest measurement is earlier and separate: a March 2026 study by Kissane, MacDiarmid and Roger, which the Meridian post cites, gave Petri's auditor real system prompts, tool definitions and codebases (see the "Limitations and open questions" section of [[petri-open-source-auditing-tool|the Petri note]]); Dish instead runs the target in the real scaffold, so that result does not measure Dish.

## Research questions

1. **How much does Dish reduce evaluation awareness?** Running the same seed instructions with and without Dish, and measuring how often target models verbalize or otherwise show awareness of being tested, would quantify the realism gain the post describes.
2. **Do results change when scenarios become more realistic?** Comparing rates of misaligned behavior under the standard and Dish setups would show whether earlier Petri results over- or under-stated behavior in deployment.
3. **Does independent stewardship change who uses the tool?** Tracking which organizations publish Petri-based evaluations before and after the transfer would test the post's expectation that a lab-independent tool will be more widely trusted.
4. **How do Petri and Bloom results compare on the same behavior?** With the two integrated, measuring one behavior with both tools on the same models would show whether broad and focused evaluation agree.

## How it connects

- [[petri-open-source-auditing-tool|Petri: An open-source auditing tool to accelerate AI safety research]] (October 2025) describes the original tool that this post updates; the post links to it.
- [[petri-2|Petri 2.0]] (January 2026) is the intermediate release, which added a realism classifier and revised seeds aimed at models saying they are being tested; Dish takes the realism effort further by running the target in its real scaffold (this note's connection; the post does not link it).
- [[bloom-automated-behavioral-evaluations|Introducing Bloom]] (December 2025) describes the tool Petri 3.0 integrates with; the post links to it.
- [[claude-sonnet-4-5-system-card|System Card: Claude Sonnet 4.5]] (September 2025) covers the model the post names as the starting point: Petri has been part of the alignment assessment "for every Claude model since Claude Sonnet 4.5".

## References

- Anthropic (2026). Donating our open-source alignment tool. 7 May 2026. https://www.anthropic.com/research/donating-open-source-petri
- Fronsdal, K., Allaire, J. J., Guan, R., Souly, A., Kirk, R., Davies, X., and Teague, C. (2026). Introducing Petri 3.0. Meridian Labs blog, 7 May 2026. https://meridianlabs.ai/blog/posts/introducing-petri-3/
- Souly, A., Kirk, R., Merizian, J., D'Cruz, A., and Davies, X. (2026). UK AISI Alignment Evaluation Case-Study. arXiv:2604.00788.
- Petri repository: https://github.com/meridianlabs-ai/inspect_petri (formerly github.com/safety-research/petri).
