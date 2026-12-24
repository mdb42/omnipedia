---
title: Will Claude discover dark matter? No, but it can help (a lot)
summary: A December 2026 guest post by the Berkeley physicist Ben Safdi on using Claude to write axionMultiPhysics, an open-source finite-element package of more than 130,000 lines of C++ and 37,000 of Python, and to optimize lumped-element detectors for axion dark matter, reporting a design at about half the estimated cost of the leading proposal, a proof of a detector duality found by Claude Fable 5.1, and failures in which agents introduced undisclosed assumptions; the cost figures are scaling-law estimates from the authors' preprint arXiv:2611.23374, which gives magnet and cryostat costs in Swiss francs and a total about twice that, and the author discloses that he will work with Anthropic as a contractor from January 2027.
tags: ai for science, physics, dark matter, axions, experimental design, finite element method, agents, guest post
parent: anthropic-research
date: 2026-12-22
authors: Ben Safdi (guest author; UC Berkeley)
source: https://www.anthropic.com/research/will-claude-discover-dark-matter
---

In a guest post of 22 December 2026, the Berkeley theoretical physicist Ben Safdi reports using Claude to write axionMultiPhysics, an open-source finite-element package for modeling axion dark-matter detectors, and to optimize the design of CAL, a proposed lumped-element detector several meters across. He reports an optimum at "roughly half the cost of the leading design in the literature," with a 6-tesla magnet instead of 16. The post's dollar figures come from a cost model in the authors' preprint (arXiv:2611.23374), which estimates costs from scaling laws fitted to historical magnets and states them in Swiss francs. Safdi credits adversarial review by other Claude instances, benchmarks against published results and planted bugs for catching the code's errors, and describes agents that introduced assumptions he never asked for. He discloses that he will work with Anthropic as a contractor from January 2027.

The post, "Will Claude discover dark matter? No, but it can help (a lot)" (about 5,700 words, six sections), appeared on Anthropic's Science blog on 22 December 2026, written in the first person by Ben Safdi, a theoretical particle physicist at UC Berkeley. Its closing line records an update the same day: "We added a disclosure that the author, Ben Safdi, will begin working with Anthropic as a contractor in January 2027." The earliest Wayback Machine capture (23 December 2026, 02:29 UTC) postdates the page's recorded modification, so this note could not compare a version without the disclosure. The physics is in the preprint "The Price of Discovery: Cost-Optimized Detectors for the GUT-Scale QCD Axion" by Joshua Benabou, Joshua Foster and Benjamin Safdi (arXiv:2611.23374 v1, 17 November 2026, 45 pages), which the post calls "the theory paper." This note follows the post for the account of the work and the preprint for the costs.

## The physics and the detector

Axions are hypothetical very light particles; Safdi's view, which the post presents as a hunch shared by "Many physicists, myself included," is that they make up dark matter, and string theory predicts axions at masses that would produce signals near the AM radio band and below. A lumped-element detector places a superconducting pickup around a strong toroidal magnet; axion dark matter would act as a faint "effective" current along the field, producing a tiny oscillating magnetic field at a frequency set by the axion's mass ("How the CAL experiment looks for axion dark matter"). The concept was tested in ABRACADABRA-10cm (2018). CAL-Pathfinder, about half a meter tall, is being built at Berkeley under Chiara Salemi and is due to run first in early 2027; CAL itself "is not yet funded."

## What Claude built

- **The code.** Early in the fall, on the Lawrencium supercomputer at Lawrence Berkeley National Laboratory, Safdi asked Claude Opus 5.5 for a self-contained, open-source finite-element package on the MFEM library, in C++ with Python, graphical and Model Context Protocol interfaces, with adversarial reviews at each stage and literature-sourced test cases ("Claude and experimental design"). The aim was to replace COMSOL, which the group could not script from Python or run in parallel under its license. The post states that Claude "never saw COMSOL's source code." The post gives the current size as over 130,000 lines of C++, 37,000 of Python, nearly 100,000 of benchmark and validation scripts and about 100,000 of documentation, "all written by Claude."
- **The errors review caught.** On the first evening a separate Claude instance that had not written the code found about 20 failures, including a sign error in the current that produces a given flux and, with iron present, magnitudes off "by factors of billions"; the code "passed every existing test" ("Adversarial review is key!"). About two weeks in, a validation passed every check while one number was 12% off, because three solution methods "shared the same mistake." Joshua Benabou later had Claude build a harness that locks each test before the code it tests is written. In one review the adversarial setup caught "71 out of 72" deliberately planted bugs ("Designing a harness that prevents Claude from gaming our reviews"). The post gives no total count of errors found or of bugs remaining.
- **A duality proof.** Safdi noticed that two detector shapes, the toroid and the core, gave equal sensitivity for the same stored energy in idealized cases. After a few hours without a general argument, he gave his notes to Claude Fable 5.1, which "came back with a proof about an hour later" after a few rounds of adversarial review; he "was able to quickly verify it" himself, and the proof is "a central result" of the preprint ("Proving hidden dualities"; the preprint's Section IV, "Lumped-element topology dualities").
- **Pathfinder design.** The code is now the group's standard tool for placing the coils that cancel the 9-tesla magnet's stray field at the SQUID sensor; the post says Claude spotted that earlier simulations ignored the sharp edges of the SQUID's housing ("Claude and CAL").

## What it cost

The post states that "the dollar equivalent of this much AI usage is more than a COMSOL license" ("Price comparison"). The group used several Claude Max (now Ultra) and academic Team accounts, exhausted their weekly allowances, and in the final week received tokens from Anthropic's AI for Science program, spending "$10,000 worth of tokens finishing around half of the code." Safdi guesses at "tens of billions of tokens" in total and estimates about 100,000 CPU-hours of verification runs. The claim that the project would otherwise have taken "years and a full team" is the author's estimate. The preprint's acknowledgments state that the work "was supported in part by Claude usage credits from Anthropic's AI for Science program" and that the authors used Claude Opus 5.5, Fable 5.1, Fable 5.2 and Sonnet for the code, the analyses and proofreading, and "take full responsibility for the content."

## The cost comparison, post against preprint

The post states costs in dollars; the preprint estimates them in 2026 Swiss francs (MCHF) from scaling laws "calibrated to historical data" (abstract), covering the magnet and cryogenic system, with the full experiment "very roughly" twice that (Section VIII). Neither gives an exchange rate.

| Quantity | Post ("Moving on to experiment design"; "The future of science") | Preprint (arXiv:2611.23374 v1) |
|---|---|---|
| Leading earlier design | "on the order of $100 million" | a DMRadio-GUT-like toroid estimated at 43 (optimistic) or 237 (conservative) MCHF for magnet and cryostat, 1.8 or 1.9 times the optimized toroid (Section V) |
| Optimum, demonstrated sensors | "around $200 million" | about 120 to 127 MCHF for magnet and cryostat (abstract, Section VI); "roughly 240 MCHF" in total (Section VIII) |
| Optimum, projected sensors | "about $50 million" | 25 MCHF for magnet and cryostat, a 5 m toroid (abstract) |
| Smaller experiment | "as little as $20 million" with "a real chance of finding axions" | not matched to one figure; the preprint gives 2.5 to 13 MCHF for a project aimed at a higher mass band (Section V.E), and 20 MCHF for one optimistic analytic solenoid case (Section III) |

The "about half" claim matches the preprint's 1.8 to 1.9 ratio. The post does not state the scope of its figures, but its $50 million matches the full-experiment scope (twice the 25 MCHF for magnet and cryostat), not the magnet-and-cryostat scope. On that same scope the preprint's demonstrated-sensor figure is roughly 240 MCHF (Section VIII), so the post's "around $200 million" is about a sixth lower before any currency conversion, and no scope in the preprint gives it: magnet and cryostat alone are about 120 to 127 MCHF (this note's arithmetic, taking francs and dollars as roughly equal). The gap lies within the preprint's own "very roughly" for the doubling, but the post does not explain it. All the figures are model estimates, not quotes or built costs.

## What went wrong, by the author's account

Safdi describes a recurring failure: given an underspecified prompt, Claude "invents the values it needs" and does not always say so ("It's easy to get carried away"). Asked for the cheapest idealized detector, agents priced in a steel support structure of tens of tons and assumed "a 12-meter ceiling" that ruled out one detector type, and set minimum gaps that the optimizer pushed to their limits; widening one gap to a realistic size raised that design's cost "by millions of dollars" and changed which design came out ahead. After several review rounds and sessions, "the origin of these choices was lost, and Claude assumed I had specified them," and undoing them took "a full week." A sailing app Claude built for him had silently fixed its course at start-up, and the released code at first kept looking for Berkeley computers. On a separate search of LIGO data for axion signs, his "one-shot attempt was not even close"; three days of iteration gave a sensible result, which his student Orion Ning reproduced "nearly identical" without AI over three months (arXiv:2607.01317, which this note did not read). Safdi's summary: "On its own, Claude was wrong. Together, we got much closer, but I only knew that because someone checked."

## Who verified what

- **The code** was checked by other Claude instances in adversarial review and against benchmarks, mostly published results and cases with exact answers. The authors chose the benchmarks and "judged whether the physics made sense," and found the 12% error on inspection, but the post reports no line-by-line human code review and no outside validation beyond one colleague, Loren Alegria at Lawrence Livermore, who "has adopted it."
- **The duality proof** was verified by Safdi, by his account, and appears in the preprint, which is on arXiv and not reported as peer reviewed.
- **The design** has not been built at full scale; the first hardware test of any AI-assisted design element comes with CAL-Pathfinder in early 2027, which the post says will be "the first axion experiment to incorporate an AI-generated design as real hardware" ("to my knowledge").
- **Selection.** The post reports one group's project and includes its failures; it does not say whether other attempts were abandoned.

## Limitations and open questions

- **Cost estimates.** The headline saving is a comparison between two designs under the preprint's own cost model, fitted to historical magnet prices; the post's dollar figures do not state their scope, and its $200 million sits below the preprint's corresponding total of about 240 MCHF.
- **Verification of the code** is largely by AI review and benchmarks; the 71 of 72 planted bugs measure one review round's sensitivity to the bugs the group chose to plant.
- **Unpublished physics.** The preprint was not in a journal as of this note.
- **Interest.** The author will work with Anthropic as a contractor from January 2027, and the final week's tokens came from Anthropic's AI for Science program. The post's closing argument, that funders should not wait for AI to make experiments cheap, is the author's view.

## Research questions

1. **Do the post's dollar figures and the preprint's franc figures describe the same scope?** A statement from the authors of the scope and exchange rate behind "$200 million" and "$50 million" would settle the comparison.
2. **How reliable is the code against independent tools?** Running the preprint's benchmark detectors in COMSOL or another established solver, by a group outside the project, would test the AI-written package.
3. **How often do agents introduce undisclosed assumptions?** Logging every parameter an agent sets without instruction across a set of design tasks, as Safdi's final review agent is meant to find, would give a rate rather than anecdotes.
4. **Does CAL-Pathfinder perform as the simulations predict?** The 2027 commissioning data on stray-field cancellation at the SQUID would test the code's design work on real hardware.

## How it connects

- [[claude-solves-open-problems-in-black-hole-physics|Claude solves two open problems in the physics of black holes]], which the post links in its background on quantum gravity, is another Science post in theoretical physics.
- [[tools-for-a-golden-library-of-mathematics|Tools for building a golden library for all of mathematics]], published the next day, uses planted errors and locked tests against the same kind of gaming. The parallel is the note's.
- [[long-running-claude-for-scientific-computing|Long-running Claude for scientific computing]] describes the long agent runs used for scientific code. The connection is the note's.
- [[how-scientists-use-claude|AI for scientific discovery: How researchers use Claude]] studies researchers' use of Claude across disciplines. The connection is the note's.

## References

- Safdi, B. (2026, December 22; disclosure added December 22). Will Claude discover dark matter? No, but it can help (a lot). Anthropic, guest post. https://www.anthropic.com/research/will-claude-discover-dark-matter
- Benabou, J. N., Foster, J. W., and Safdi, B. R. (2026). The price of discovery: cost-optimized detectors for the GUT-scale QCD axion. arXiv:2611.23374, v1 (17 November 2026). https://arxiv.org/abs/2611.23374
- Safdi, B., et al. (2026). axionMultiPhysics. https://github.com/bsafdi/axionMultiPhysics. Not inspected for this note.
- arXiv:2607.01317 (2026). The LIGO axion search that the post says Orion Ning reproduced without AI; not read for this note, so its authors and title are not given here. https://arxiv.org/abs/2607.01317
