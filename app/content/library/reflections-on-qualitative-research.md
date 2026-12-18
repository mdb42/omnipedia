---
title: Reflections on Qualitative Research
summary: A short informal essay by Chris Olah and Adam Jermyn, published in March 2024, arguing that interpretability, as a young field without an established paradigm, should treat qualitative results as first-class evidence, warning against trusting summary statistics whose meaning is unproven, and proposing "the signal of structure" as a test of when a qualitative observation is real.
tags: interpretability, research methods, qualitative research, summary statistics, essay
parent: anthropic-research
date: 2024-03-08
authors: Chris Olah, Adam Jermyn (Anthropic)
source: https://transformer-circuits.pub/2024/qualitative-essay/index.html
---

Chris Olah and Adam Jermyn (Anthropic, Transformer Circuits Thread, 8 March 2024) argue in this essay that interpretability, lacking an established paradigm, should treat qualitative results "as first class citizens" alongside quantitative ones. They warn against rigorously measuring summary statistics whose link to the property of interest is unproven, citing the team's own tanh-regularization work, where promising metrics hid features that proved harder to interpret. They propose "the signal of structure" as an informal counterpart to statistical significance: structure in observations too complex and organized to be noise or a measurement artifact, and not inherited from another source, such as a saliency map's input image. The essay is opinion: it reports no experiments and gives no procedure for judging when structure is striking enough.

Most researchers are trained in mature fields, where experiments test one well-defined hypothesis against another using agreed measurements. This essay, published on the Transformer Circuits Thread in March 2024 (the Thread's index lists it under March 2024, and its page source and Anthropic's page for the essay give 8 March 2024), argues that those habits can mislead in interpretability, which it describes as a field without an established paradigm, where even whether a model should be thought of in terms of "features" is open to debate. Its authors present it as "opinionated thoughts" and offer heuristics for research taste in qualitative work. It reports no experiments. Its argument is that qualitative results should be treated "as first class citizens" alongside quantitative ones, and it gives a criterion for when to trust them. Because the essay is short, this note follows its sections closely and merges the remaining sections.

## The argument

### Early sciences are qualitative

The opening section observes that young sciences usually begin with qualitative results and become quantitative over time. Its examples are the discovery of cells, which only decades later became quantitative tools such as white blood cell counts, and spectral lines, which became quantitative when Bohr connected them to electron orbitals. The authors state that they are not opposing quantitative work; the two are often complementary, with qualitative work helping to confirm that the right quantities are being measured, and the line between them can be blurry.

### Summary statistics and their dangers

The section "Summary Statistics and Their Dangers" uses Anscombe's quartet, four very different datasets with the same means, standard deviations and correlation (drawn and discussed in [[data-visualization-best-practices|Best Practices for Visualizing Data]]), to argue that reducing rich data to a single number hides most of what is happening. In a mature field, standard measures are well understood; in interpretability they are not.

The essay criticizes a pattern it sees in some interpretability and adjacent papers: defining a metric said to track a property of interest and then measuring that metric very rigorously. It compares this to Feynman's "Cargo Cult Science": the work looks rigorous, with error bars and many plots, but the weak point is whether the metric reliably tracks the property, not how carefully it is measured. The authors give an example from their own team: in work on tanh-regularization in dictionary learning, reported in the February 2024 Circuits Update, summary statistics at first looked promising, and only later qualitative inspection of the features showed that the team had been led astray.

The section gives three reasons summary statistics dominate in mature fields and can mislead in young ones:

- **Constrained hypothesis spaces.** A mature field can design an experiment to separate two well-defined theories, such as general relativity and Chern-Simons gravity, and one number can do that. In a pre-paradigmatic field the right hypotheses are not yet known; a nineteenth-century physicist explaining the Sun's energy would not have considered nuclear physics. Single numbers do not give enough signal to find one's way in a large space of possibilities.
- **Interfaces.** Equations, line plots and terminology are interfaces for thinking about data, and the most reusable ones need a scalar statistic. Working with interpretability's volume of data without reducing it requires custom, often interactive visualizations, which the authors compare to the custom glassware of early chemistry.
- **Defensibility.** Presenting data in standard formats signals that one is at least doing science. In a young field that culture can push researchers toward numbers that do not mean what they seem to.

### The signal of structure

The section "Rigor and The Signal of Structure" asks how qualitative work can be rigorous without statistical significance. It notes that some of the most important discoveries in science, such as cells under the microscope, stellar spectra and superconductivity, were qualitative and needed no error bars. Its proposed criterion is defined as follows: "The signal of structure is any structure in one's qualitative observations which cannot be an artifact of measurement or have come from another source, but instead must reflect some kind of structure in the object of inquiry, even if we don't understand it." The essay calls it an informal, "unsupervised" counterpart to statistical significance: instead of testing a pre-specified hypothesis against a null (the procedure set out in [[hypothesis-testing|Hypothesis Testing]]), one observes an unpredicted, high-dimensional pattern and rejects noise or artifact as an explanation because the pattern is far too complex and organized to arise that way.

The examples given are Hooke's drawings of cells in Micrographia, DeepDream images (too complex to be anything but a reflection of structure inside the network), and the weights between curve detectors in InceptionV1. The authors argue that such results remain convincing even if cherry-picked, and that interpretability, unlike mature fields, still has much "low hanging fruit" of this kind. An aside notes that the same signal appears in quantitative work, for instance in the clean scaling laws neural networks show on log-log plots; such structure, the essay says, is "often telling you about a new abstraction."

The criterion has a stated condition: the structure must not come from another source. Saliency maps for image models can look highly structured, but the essay says they are "mostly reflecting the structure of the original image", so the signal of structure cannot vouch for them. The essay adds that this does not mean saliency maps show nothing, only that confidence in them needs "some other principled argument or experiment." Wherever several objects interact, such as a network applied to an input, each source must be considered before invoking the signal.

### Good and bad qualitative work

The section "The Success and Failure of Qualitative Research" admits that qualitative research makes it very easy to fool oneself, which it suggests is one reason scientists distrust it. It lists two signs of good work, of which it wants at least one: the signal of structure, and a principled reason for looking at what one is looking at (a magnifying glass enlarges things; a network's weights are its basic computational substrate). It lists three warning signs: looking at something unprincipled (which very clear structure can overcome), structure that is not striking, especially combined with cherry-picking, and other possible sources for the structure, such as the input image in a saliency map.

### Additional reading

The essay closes with a reading list: The Structure of Scientific Revolutions (on competing early schools and on how choosing what to treat as an abstraction enables quantitative work: "Once you recognize cells, you can count them"), Drawing Theories Apart (chapter 1, on "paper tools"), the talk Media for Thinking the Unthinkable (on interfaces in scientific thinking), Lakatos's Proofs and Refutations (on the interplay of examples and definitions, which the authors liken to that of qualitative investigation and summary statistics), and Feynman's Cargo Cult Science.

## Limitations and open questions

- **An opinion piece.** The essay is presented as opinionated heuristics, not as a result, and gives no procedure for deciding when structure is striking enough.
- **One worked example from the team's own work.** The tanh-regularization case is described in one sentence; the details are in the February 2024 Circuits Update ([[circuits-updates-february-2024|Circuits Updates – February 2024]], section "Tanh Penalty in Dictionary Learning", by Jermyn, Templeton, Batson and Bricken), not in the essay. That section reports that sparse autoencoders trained with a tanh penalty were "a Pareto improvement in the space of L0 and loss recovered, often by a wide margin", but that their features "were much harder to interpret", which the team traced to many more high-frequency features than under an L1 penalty. The metrics that misled were thus sparsity and reconstruction measures, and the qualitative check was the team's inspection of features.
- **Judging "too complex to be chance".** The signal of structure rests on a judgment that a pattern is far past what noise or artifact could produce. The essay does not offer a way to quantify that judgment, and its saliency-map example shows that striking structure can come from an unexpected source.

## Research questions

1. **How often do interpretability metrics disagree with qualitative inspection?** The tanh-regularization case is one instance. Collecting cases in which a dictionary-learning or feature-quality metric improved while human inspection judged features worse would show how common the failure is.
2. **Can the signal of structure be made checkable?** One test is to compare observed structure with what the same method produces on randomly initialized networks or shuffled inputs. Towards Monosemanticity used a related control, training an autoencoder on a randomly initialized model, and Adebayo et al. (2018) proposed randomization tests of this kind for saliency maps; systematizing such controls would give the criterion an operational form.
3. **Which visual interfaces most change interpretability conclusions?** The essay ties the field's dependence on visualization to the limits of scalar statistics. Comparing conclusions drawn by researchers with summary plots versus custom feature browsers on the same data would measure the effect.
4. **When do qualitative findings later become quantitative measures in interpretability?** The essay predicts that metrics grow out of qualitative work. Tracing which of the field's current metrics began as qualitative observations would test the prediction for this field.

## How it connects

- The essay cites no other item in this library by name. Its one example from Anthropic's own work, tanh-regularization in dictionary learning, links to the February 2024 Circuits Update ([[circuits-updates-february-2024|Circuits Updates – February 2024]]). That result was later qualified: [[circuits-updates-june-2024|Circuits Updates – June 2024]] suggested it may not have been as pathological as thought, and [[circuits-updates-august-2024|Circuits Updates – August 2024]] reported that under the later training setup tanh no longer produced the many uninterpretable dense features.
- For the dictionary-learning method that example concerns, see [[towards-monosemanticity|Towards Monosemanticity]], which describes in its own words why the team found no single satisfactory metric for judging an autoencoder and relied partly on manual inspection ("How can we tell if the autoencoder is working?").
- This note connects the essay's saliency-map example to Adebayo et al., "Sanity Checks for Saliency Maps" (NeurIPS 2018), which the essay does not cite. That paper compared saliency maps from trained image classifiers with maps from the same architectures after randomizing their weights or training labels, and found that some widely used methods (Guided Backprop and Guided GradCAM) were insensitive to the higher layers' weights and resembled the output of an edge detector; it concludes that "visual inspection is insufficient" to tell such methods from model-sensitive ones (section 5.4). It is an experimental version of the essay's warning that striking structure may come from the input rather than the model.

## References

- Olah, C., and Jermyn, A. (2024). Reflections on Qualitative Research. Transformer Circuits Thread. https://transformer-circuits.pub/2024/qualitative-essay/index.html. Section names in this note refer to this web version. Anthropic landing page (source of the 8 March 2024 date): https://www.anthropic.com/research/transformer-circuits
- Bricken, T., Templeton, A., Batson, J., et al. (2023). Towards Monosemanticity: Decomposing Language Models With Dictionary Learning. Transformer Circuits Thread. https://transformer-circuits.pub/2023/monosemantic-features/index.html. Cited for its randomly initialized model control ("Do features tell us about the model or the data?").
- Jermyn, A., Templeton, A., Batson, J., and Bricken, T. (2024, February). Tanh Penalty in Dictionary Learning. In Circuits Updates, February 2024. Transformer Circuits Thread. https://transformer-circuits.pub/2024/feb-update/index.html#dict-learning-tanh
- Adebayo, J., Gilmer, J., Muelly, M., Goodfellow, I., Hardt, M., and Kim, B. (2018). Sanity Checks for Saliency Maps. NeurIPS 2018. arXiv:1810.03292 (v3, November 2020, read for this note). https://arxiv.org/abs/1810.03292
