---
title: How scientists are using Claude to accelerate research and discovery
summary: An Anthropic post (January 2026) profiles three academic projects built on Claude, Stanford's Biomni biomedical agent, the Cheeseman Lab's MozzareLLM for interpreting gene-knockout screens, and the Lundberg Lab's test of Claude-chosen gene targets for a cilia screen, reporting time savings and expert impressions from the labs and the Biomni preprint, with the Lundberg comparison still under way and no independent evaluation.
tags: ai for science, biology, agents, genomics, CRISPR, case studies, AI for Science program, Claude for Life Sciences
parent: anthropic-research
date: 2026-01-15
authors: Anthropic
source: https://www.anthropic.com/research/accelerating-scientific-research
---

This unsigned Anthropic post (15 January 2026) profiles three laboratories that built systems on Claude, several through Anthropic's AI for Science program of free API credits. **Biomni**, from Stanford, is an agent over hundreds of biomedical tools and databases; the post says a genome-wide association study (GWAS) that can take months took 20 minutes "in an early trial", and cites the team's preprint for validation case studies. **MozzareLLM**, from Iain Cheeseman's lab at the Whitehead Institute and MIT, interprets clusters of genes from large CRISPR knockout screens as Cheeseman would, with confidence levels; he says it "consistently catches things he missed". The **Lundberg Lab** at Stanford is testing whether Claude, navigating a map of molecular relationships, picks better gene targets for a screen of primary cilia than human experts do; the screen that will settle it had not been run. The post reports the labs' accounts and impressions; it gives no independent evaluation, and its one comparison is still to come.

## The three projects

**Biomni** ("Biomni: a general-purpose biomedical agent"). The post describes an agent that selects among hundreds of tools from plain-English requests across "more than 25 biological subfields". Its evidence is the Biomni team's bioRxiv preprint (Huang et al., v1 posted 2 June 2025, not peer reviewed), which the post summarizes in three case studies: a molecular cloning design that "in a blind evaluation" matched a postdoc with over five years of experience; analysis of over 450 wearable-sensor files from 30 people in 35 minutes against an estimated three weeks for an expert; and analysis of gene-activity data from over 336,000 cells of human embryonic tissue that confirmed known regulatory relationships and proposed new transcription factors. In the preprint as read for this note, the cloning comparison set Biomni against an LLM ("Claude 3.7"), a master's-level trainee and a postdoc with "5+ years of cloning experience" on 10 cloning scenarios (Figure 4a); the results text says "Blinded expert reviewers assessed the outputs", while the methods describe one "independent senior researcher" blinded to the source; the wearable study comprised 458 files from 30 individuals, and the single-cell data 336,162 nuclei. The 35-minute and three-week figures were not found in the preprint's text by this note's search. The 20-minute GWAS is described only as "an early trial". The post adds that Biomni has guardrails to detect when Claude goes off track, and that for rare-disease diagnosis with the Undiagnosed Diseases Network, Claude's default approach "differed substantially from what a clinician would do" until an expert's process was written into a skill.

**MozzareLLM** ("Cheeseman Lab"). The lab knocks out thousands of genes across tens of millions of human cells, images them, and groups genes whose loss looks alike with its Brieflow pipeline. Interpreting the clusters had been Cheeseman's own work, "hundreds of hours" per analysis. MozzareLLM, built by PhD student Matteo Di Bernardo with Cheeseman, proposes a shared process for each cluster, flags well- and poorly-studied genes, and gives confidence levels. Cheeseman is quoted: "Every time I go through I'm like, I didn't notice that one! And in each case, these are discoveries that we can understand and verify." The post says Di Bernardo tested several models and Claude "outperformed the alternatives", in one case identifying an RNA modification pathway others dismissed as noise; no scores, models or test set are given.

**Lundberg Lab** ("Lundberg Lab"). For focused screens costing "upwards of $20,000", labs usually pick a few hundred candidate genes by discussion and literature. The lab built a map of molecular relationships (binding, coding, structural similarity) for Claude to navigate when proposing targets. To avoid Claude recalling published answers, it chose primary cilia, a little-studied structure, and will run a whole-genome screen as ground truth, then compare Claude's picks with experts' picks. The post's illustration ("If Claude catches (hypothetically) 150 out of 200, and the humans catch 80 out of 200") is hypothetical; it adds that if the two are about equal, Claude is "still likely" faster.

## Evidence and limits

The post is a set of case studies chosen by Anthropic from projects using its model, several supported by its credits program; it does not say how they were selected or whether other projects failed. Verification is by the labs: the Biomni claims rest on the team's own preprint, the MozzareLLM claims on Cheeseman's assessment and an unreported model comparison, and the Lundberg test has no result yet. No result in the post has been independently reproduced, as far as the post says. Its opening statement that Opus 4.5 showed "significant improvements" on figure interpretation, computational biology and protein understanding benchmarks links to another Anthropic page and gives no numbers here.

## Limitations and open questions

- Time savings (months to 20 minutes, three weeks to 35 minutes) compare an agent's run time with estimates of expert time; the post does not say how much expert checking each result needed.
- The post's closing says AI is "increasingly able to speed up, and in some cases even replace" parts of research; the evidence it presents is the three profiles.
- Whether the Lundberg comparison was completed, and its outcome, is not reported in this post.

## Research questions

1. **Does Claude pick better screen targets than experts?** The Lundberg Lab's planned comparison, with hit rates for both sets against the whole-genome screen, would answer it directly.
2. **How accurate are MozzareLLM's cluster interpretations?** Blind expert rating of its interpretations against Cheeseman's own, with its confidence levels checked for calibration, would measure it.
3. **How much expert time does an agent analysis need?** Recording total expert time to check and correct Biomni outputs, beside agent run time, would put the time savings on a common footing.

## How it connects

- **Later and larger studies.** [[how-scientists-use-claude|AI for scientific discovery: How researchers use Claude]] (November 2026) classifies 207,049 research sessions; [[biomysterybench|Evaluating Claude's bioinformatics research capabilities with BioMysteryBench]] (April 2026) measures Claude on bioinformatics research tasks.
- **Science series.** [[introducing-our-science-blog|Introducing our Science Blog]] (March 2026), [[long-running-claude-for-scientific-computing|Long-running Claude for scientific computing]] (March 2026), [[claude-shaped-science|Claude-shaped science]] (October 2026) and [[teaching-ai-to-build-scientific-models|Teaching AI to build scientific models]] (November 2026).
- **Skills.** The Undiagnosed Diseases Network example uses written skills; see [[donating-agent-skills-to-the-agentic-ai-foundation|Donating Agent Skills to the Agentic AI Foundation]].

## References

- Anthropic (2026, January 15). How scientists are using Claude to accelerate research and discovery. https://www.anthropic.com/research/accelerating-scientific-research. Page as fetched 23 December 2026.
- Huang, K., Zhang, S., Wang, H., et al. (2025). Biomni: A General-Purpose Biomedical AI Agent. bioRxiv, version posted 2 June 2025. https://doi.org/10.1101/2025.05.30.656746. Checked for the case studies the post cites.
