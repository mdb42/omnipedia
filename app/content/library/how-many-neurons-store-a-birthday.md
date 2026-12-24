---
title: How Many Neurons Does a Model Use to Store Someone's Birthday?
summary: A Transformer Circuits post by Adam Pearce and Joshua Batson that measures how many neurons Nemotron 3 Ultra needs to recall the birth years of 768,474 people, finding that one neuron restores most of the year for about half of very famous people but that obscure people need about 150, whose individual outputs point at many years and sum to the right one, a pattern repeated across 414 fact types and, to varying degrees, in seven other open models.
tags: interpretability, neurons, factual recall, superposition, mixture of experts, open-weight models, Transformer Circuits
parent: anthropic-research
date: 2026-12-18
authors: Adam Pearce and Joshua Batson
source: https://transformer-circuits.pub/2026/birthyears/index.html
---

Pearce and Batson (Transformer Circuits, 18 December 2026) ask how far single neurons explain what a model knows, starting from a behavior rather than from a clean neuron. Nemotron 3 Ultra, a 550-billion-parameter open mixture-of-experts model, completes the birth year of 768,474 people born from 1000 to 1999. Zeroing the routed experts of layers 34 to 42 and adding back each person's most active neurons, one neuron undid 80% of the damage for 54% of famous people (100 or more wiki pages), while half of obscure people (1 to 4 pages) needed about 150 (methods page). An obscure person's top neuron pointed at the right year in 4% of cases; summed, many neurons did. Famous subjects needed fewer neurons in 99% of 414 fact types, with types, layers and other choices made after seeing results. The authors conclude there "may be an irreducible limit" to understanding a model one neuron at a time. Interactive figures are described here only as their text states.

## Background and question

The post responds to Goodfire's "Neurons as an Interpretable Basis" and its companion essay "Neural Networks Are Already Clean", which it describes as arguing that neurons are more interpretable than previously understood (opening section); neither was read for this note. It asks how distributed storage can coexist with clean individual neurons. Birth years suit the question, the authors argue, because the exact year is hard to guess from other facts about a person, and because surveying every fact a model knows avoids "streetlight effects" (opening section). A methods page "written by Claude" gives replication details and marks further checks "Not in the post"; it is the source here for most numbers, since the post's figures are interactive.

## Terms used in this note

- **Neuron.** In this post, a neuron of a routed expert; its activation includes the router weight and is zero when its expert is not picked (methods, "Model"). Each of the 48 layers has 512 routed experts of 5,120 neurons, 22 picked per token, plus a shared expert left alone.
- **Known year.** Each of the four digits is the top token and the last three digits' probabilities multiply to at least 0.5 (methods, "Footnote 1").
- **The test.** Prefill the first three digits, zero all routed neurons in layers 34 to 42 on every token, then add back a person's top k neurons by activation at the space before the year; a person is recovered if this undoes at least 80% of the drop in the last digit's log odds, counting only people with at least 1 nat of damage (methods, "Footnotes 4 and 5").
- **Famous, obscure.** 100 or more Wikimedia sitelinks, and 1 to 4.

## What the post finds

**Where the year is read out.** Linear probes recover a rough year on the name's tokens, but the exact year only in later layers on tokens after the name; "Before, probes are usually a couple years off; after, almost always exact" for layers 34 to 42 (Figure 2 and text). Tuned MLP probes and name patching localize to the same place.

**Famous people: often one neuron.** The ablation lowered the right digit's log odds by over a nat for essentially everyone, leaving it the top guess for about 30%. Adding back the single top neuron recovered 691 of 1,279 famous people (54%); half of the next fame level (55 to 99 pages) needed 1.6 neurons and of obscure people 152 (methods, "Expected results"). For famous people the top neuron is "typically highly interpretable" (Figure 3 text): by the methods page's checks, at least two of its top 20 passages name the person for 91%, and the birth year is its tallest year bar for 45%.

**Famous people: one neuron is sufficient, not necessary.** Removing a famous person's top neuron changed the predicted year for 1% (13 of 1,279), and damaging half of famous years (a drop of more than 20% of the full ablation's damage) took removing 29 neurons, against 60 for obscure people (methods, "Footnote 8"). The authors describe famous years as "redundantly stored in a similar cloud of neurons."

**Obscure people: a cloud of neurons.** For obscure people, the top neuron's text and J-lens readouts are not clearly about the person, and the correct year is its tallest bar 4% of the time (Figure 4 caption). Individually, the top neurons push toward many years; summed over dozens or hundreds, the right year "comes into focus after constructive interference" (Figure 5 text). For the hand-picked example Giorgos Skrekis, the top 200 neurons, a cutoff chosen after seeing results, undid 93% of the damage. Across 3,000 held-out obscure people, the right year was the tallest bar for 39% after 100 neurons and 52% after 300 (methods, "Figure 5").

**Experts by biography, neurons by spelling.** In these late layers, ridge regressions explain on average 46% of a random expert's router response from biographical features and 31% from name spelling; for random neurons, 11% and 54% (methods, "Footnote 11"). The authors offer, as "One possibility", that the model hashes each person many ways over many neurons and slightly upweights the correct year on each, so that other years cancel. Random directions follow spelling almost as much as neurons do (53% for random mixes of an expert's input weights). The methods page states that none of its checks "tests the post's guess about how training stores the years."

**Other facts and models.** Among 414 fact types extractable only in the same late layers, obscure subjects needed a median 9.7 times as many neurons as famous ones (the Figure 7 caption rounds this to 10×), and famous subjects needed fewer in 99% of types (Figure 7; methods table). In seven other models (Qwen3.6, Gemma 4, DeepSeek V4 Pro, Mistral Large 4, Inkling, gpt-oss-120b and Llama 3.1 405B), each with a setup tuned for it, the gap usually held, but "the degree of spread varies" (Figure 8 text). In gpt-oss-120b famous people needed more neurons than obscure ones, and the plotted models were chosen after seeing results: models not plotted, most tuned less, "often had small gaps between famous and obscure people or none, and a few setups reversed the order" (methods, "Figure 8").

## Evidence and its limits

The methods page records many choices made "after seeing results": the model ("because it had clean localization for famous people"), the layers, prompt, score and ranking token; the fact types kept; the models plotted; and the example people (methods, "Figure 1", "Figure 7", "Figure 8"). It also reports how the headline moves with them. Requiring only that the last digit be the top guess raised famous people recovered by one neuron to 83%; freezing the residual stream norms lowered it to 29%; patching the other neurons from a made-up name gave 33%, and from a real person with another digit 1% (methods, "How much the choices matter"). On the least hand-picked fact types (a Wikidata sweep), famous subjects needed fewer neurons in 84% of 379 types, at a median ratio of 3.1 (methods, "Figure 7"). No variance over runs is reported for the main curves; the methods page notes that log odds move by about 0.1 between runs and that random samples are not published. Neuron summaries and labels in the viewer were written by Claude Opus 5.5 and, for labels, "We haven't tested them." No Claude model is studied.

## Limitations and open questions

- The test checks only the last digit given three prefilled digits, so it "doesn't check that Ultra still knows to say a year, or gets the decade right" (methods, "Footnotes 4 and 5").
- Whether one neuron counts as sufficient "depends a lot on the setup" (methods), from 0% (zeroing layers 34 to 47) to 83% of famous people across the variants listed.
- The proposed hashing mechanism is untested.
- The authors caution against "overindexing on compelling single examples or assuming that most information in the model is represented in a localized, interpretable way" (Conclusion).

## Research questions

1. **Is the famous-obscure gap robust to the ablation method?** The gap disappears in Inkling under zero ablation (methods, "Figure 8"). Running every model under the same ablation, norms frozen and unfrozen, would show which part of the gap is the model's and which the method's.
2. **Does the hashing account hold?** Training small models on synthetic people with controlled name spellings and years, then testing whether neurons keyed to spelling carry small year contributions that sum correctly, would test it.
3. **What fraction of a model's knowledge is localized?** Extending the census to word-valued facts, which the authors mostly excluded because they can be read early, would show whether the 99% figure generalizes.
4. **How does the result bear on the neuron-basis program?** Applying the type 3 checks and fact traces of [[neuron-basis-answering-three-objections|Shone and Dunlap]] to Ultra's birth-year neurons would show whether a neuron can be monosemantic on its output by their definition and still store years only in aggregate.

## How it connects

- **The neuron-basis posts.** [[neuron-basis-answering-three-objections|Part 1]] and [[neuron-basis-safety-applications|part 2]] of "Returning to the neuron basis" (23 November 2026) argue that neurons are more readable than assumed and that facts, though distributed, are recalled through readable neurons. This post's methods page uses their J-lens decomposition, and Jasmine Shone is thanked. The post itself cites Goodfire's work, not theirs. This note connects them: part 1 finds readable paths for 18 well-known facts, while this post finds readable single neurons mainly for famous people.
- **Superposition.** The conclusion calls the result "a case of computation in superposition", linking [[toy-models-of-superposition|Toy Models of Superposition]]; [[a-toy-model-of-interference-weights|A Toy Model of Interference Weights]] and [[characterizing-interference-weights-in-a-tiny-language-model|its follow-up]] study related costs of superposition.
- **Team direction.** The [[interpretability-team-priorities-update|priorities update]] (3 December 2026) describes the team's move to native components such as neurons; this post tests how far that unit goes.

## References

- Pearce, A., and Batson, J. (2026). How many neurons does a model use to store someone's birthday? Transformer Circuits Thread, 18 December 2026. https://transformer-circuits.pub/2026/birthyears/index.html
- Pearce, A., and Batson, J. (2026). Methods (written by Claude), companion to How many neurons does a model use to store someone's birthday? https://transformer-circuits.pub/2026/birthyears/methods.html
- Goodfire (2026). Neurons as an Interpretable Basis. https://www.goodfire.com/research/neurons-as-an-interpretable-basis
- Cammarata, N. (2026). Neural Networks Are Already Clean. Goodfire. https://already-clean.goodfire.com/
- NVIDIA (2026). Nemotron 3 Ultra 550B-A55B Base, revision 9f5b80e4. https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-Base-BF16
