---
title: Using Claude to find a new dwarf planet candidate in public telescope data
summary: A December 2026 guest post by the University of Toronto PhD student Nolan Koblischke reporting that Claude Fable 5.2, given a short prompt to look for Planet 9 in public archives, wrote its own shift-and-stack search of TESS images and in under five hours found a bright trans-Neptunian object, later located in Pan-STARRS, ZTF and Subaru archival images and estimated at 700 to 900 km across; an MIT team found the same object independently in a broader TESS search (arXiv:2611.18452, "TESS TNO-2", about 910 km for albedo 0.08), and the object remains a candidate.
tags: ai for science, astronomy, trans-Neptunian objects, dwarf planets, TESS, archival data, agents, guest post
parent: anthropic-research
date: 2026-12-08
authors: Nolan Koblischke (guest author; University of Toronto)
source: https://www.anthropic.com/research/new-dwarf-planet-hidden-in-public-data
---

In a guest post of 8 December 2026, Nolan Koblischke, an astrophysics PhD student at the University of Toronto who studies galaxies, reports that Claude Fable 5.2 found a bright new trans-Neptunian object in public images from TESS, a NASA satellite built to find exoplanets. Given a three-paragraph prompt to look for Planet 9, Claude wrote its own shift-and-stack software and searched a less-searched part of the Milky Way's band. In under five hours it reported the object, which it then found again in other TESS sectors, the ZTF survey and Pan-STARRS images from 2010 to 2014. A Subaru image not used in the orbit fit confirmed the predicted position. An MIT team had found the same object independently, as "TESS TNO-2" in a preprint (arXiv:2611.18452). The post estimates its size at 700 to 900 km; it remains a dwarf planet candidate.

The post (about 2,300 words, four sections and ten footnotes) appeared on Anthropic's Science blog on 8 December 2026. Its page title says "candidate," its heading ("A new dwarf planet, hidden in public data") does not, and the text says candidate throughout. The independent discovery is in "Eleven Trans-Neptunian Objects and Eight Candidates Discovered by TESS" by Te Han, Jeroen Audenaert, Avi Shporer, Daniel Muthukrishna and George Ricker (MIT and the Center for Astrophysics; arXiv:2611.18452 v1, submitted 13 November 2026), the post's "Han et al., 2026b." This note follows the post for the search and the preprint for the object's properties.

## How the search was run

Koblischke writes that when Claude Fable 5.2 came out in early November he gave it "several challenging problems in astrophysics," one of them a prompt to "find Planet 9" in public datasets, with storage and shared-server limits, a fallback goal of a dwarf planet candidate brighter than absolute magnitude 4.5 in V, and a pointer to the MIT team's earlier stacking paper ("Two searches in parallel"). The prompt also linked [[claude-computes-a-nine-loop-amplitude|the nine-loop post]]. The post does not report how the other problems turned out.

By the post's account ("How Claude searched"), Claude wrote its own shift-and-stack code, spent most effort on subtracting starlight in crowded fields, tested approaches "on fake objects planted in real images," chose fields in the northern Milky Way band as among the least searched, and tried up to 25,000 trial paths per patch of sky; the post suggests that an earlier search of the same images (Rice and Laughlin, 2020) "might have found the object" with more paths. The object appeared in a TESS field from December 2019, then in TESS images from 2022 and 2023, in ZTF, and at predicted positions in Pan-STARRS images from 2010 to 2014. Koblischke then consulted Matt Holman and Mario Jurić, and at Jurić's suggestion found the object at its predicted position in a Subaru image of 3 December 2019, which "Claude and I had not used ... to calculate the orbit." He submitted the measurements to the Minor Planet Center; the post reports no designation.

## The independent discovery

The MIT preprint's blind search of TESS images from 2018 to November 2026 reports eleven new trans-Neptunian objects confirmed in archival ground-based images and eight unconfirmed candidates (abstract). Its TESS TNO-2 is Koblischke's object (post, "One paper, two independent discoveries"), with absolute magnitude H_V = 3.6 at 57 au, 5 degrees from the Galactic plane; for albedo 0.08 its diameter is about 910 km, and albedos of 0.04 to 0.25 give 520 to 1,300 km, "an illustrative range ... not a measured size interval" (Section 3). The post's 700 km is for albedo 0.11 (footnote 9). The preprint lists TNO-2 among its weakest cases, with Pan-STARRS positions on only three nights (Appendix D), and in its leave-one-out test of the orbits the omitted 2010 night of TNO-2 deviated most of any object (Appendix C).

The post says Koblischke's five observations from Subaru and the Isaac Newton Telescope, combined with the MIT measurements, gave an orbit fit "about four times" as precise, and that the team invited him to co-author the paper. As of 24 December 2026 arXiv lists only v1, which includes neither him nor the combined fit. The preprint's authors state that they used Claude Opus 5.5, Fable 5.2 and GPT-6 Astra through Codex "for assistance with analysis code, figures and manuscript preparation"; the post adds that they "did not have AI drive the search."

## Who verified what, and limitations

- **Checks.** Claude did the detection and recovery, by the post's account, with Koblischke checking; the Subaru image, not used in the fit, is the strongest independent check the post reports. The specialists' assessment is not reported beyond encouragement to submit. The MIT pipeline found the same object independently.
- **Candidate status.** The size, and so dwarf planet status, rests on an unmeasured albedo, and the preprint flags TNO-2's ground-based recovery as among its weakest; the combined orbit is not yet public. The preprint is not reported as peer reviewed.
- **Selection.** The search was one of several problems given to a new model; only this one is reported.
- **The post's broader claim**, that someone outside astronomy could have written the prompt, is the author's view; the result also relied on his checking and on specialists' advice.

## Research questions

1. **What is the object's albedo?** Thermal measurements would fix its diameter and settle whether it is likely a dwarf planet.
2. **How did the other problems given to Fable 5.2 turn out?** The full set of prompts and outcomes, including the failures, would show how often such searches succeed.
3. **How many TESS candidates are real?** Follow-up of the MIT preprint's eight unconfirmed candidates, and of any further AI-driven searches of the Galactic plane, would measure the false-positive rate of agent-written stacking pipelines.

## How it connects

- [[using-claude-science-to-map-the-sky-in-uv-light|Using Claude Science to produce the first complete map of the sky in UV light]] is an earlier Science post in which agents work over public astronomical archives. The connection is the note's.
- [[claude-computes-a-nine-loop-amplitude|Claude computes a nine-loop amplitude in N=4 super-Yang-Mills]] is cited in Koblischke's prompt.
- [[will-claude-discover-dark-matter|Will Claude discover dark matter?]] is a later Science guest post with a different check on AI work, a student's reproduction without AI. The comparison is the note's.

## References

- Koblischke, N. (2026, December 8). Using Claude to find a new dwarf planet candidate in public telescope data. Anthropic, guest post. https://www.anthropic.com/research/new-dwarf-planet-hidden-in-public-data
- Han, T., Audenaert, J., Shporer, A., Muthukrishna, D., and Ricker, G. R. (2026). Eleven trans-Neptunian objects and eight candidates discovered by TESS. arXiv:2611.18452, v1 (13 November 2026). https://arxiv.org/abs/2611.18452
- Rice, M., and Laughlin, G. (2020). Cited in the post for an earlier TESS search of the Galactic plane; not read for this note. https://iopscience.iop.org/article/10.3847/PSJ/abc42c
