---
title: Measuring model capabilities for pacing the frontier
summary: Jared Kaplan's response (4 December 2026) to OpenAI's proposal of limits on pretraining loss, publishing Anthropic's own loss curve and internal capability scores (AECI) and arguing that loss misses gains from reinforcement learning, is cheap to make look worse, and would push labs toward more RL, which he gives reasons to think may be the riskier route; he proposes pairing loss with an aggregate capability index, monitor-evasion evaluations and measures of AI-accelerated research, audited by embedded evaluators.
tags: pacing the frontier, pretraining loss, capability measurement, aeci, reinforcement learning, recursive self-improvement, policy, embedded evaluators
parent: anthropic-research
date: 2026-12-04
authors: Jared Kaplan
source: https://www.anthropic.com/research/measuring-capabilities-pacing-frontier
---

In a post of 4 December 2026, Jared Kaplan, Anthropic's co-founder and Chief Science Officer, answers a proposal by OpenAI's Chief Scientist, Jakub Pachocki, that labs adopt "common limits" based on pretraining loss and other measurements. Kaplan publishes Anthropic's pretraining loss over time beside OpenAI's, with scores on AECI, Anthropic's internal version of the Epoch Capabilities Index. He argues that loss is a poor basis for a limit: it misses capability gained in reinforcement learning (RL), as when o1 and o3 scored 15.5 and 22 AECI points above GPT-4o at almost the same loss (this note's arithmetic); it is cheap to make look worse; and a cap on pretraining alone would push labs toward heavier RL, which he gives reasons to think may be riskier for alignment. He proposes tracking loss with an overall capability index, evaluations of monitor evasion and measures of how far AI speeds up AI research, audited by embedded evaluators. The arguments are his; the data are Anthropic's, unverified by any outside party.

Kaplan writes in the first person and states the position he argues from: "Given our uncertainties about alignment, we must avoid recursive self-improvement without human oversight." The post responds to Pachocki's "Perplexity and Intelligence" (OpenAI, 22 November 2026), which proposed that developers commit not to cross limits "based on perplexity and other measurements" until the ability to understand and monitor AI behavior reaches "a certain concrete milestone". Kaplan calls that post "a valuable contribution" and says he is "responding in kind" by sharing Anthropic's curve. The web page is the only document. Its four sections are cited by heading below; the charts print model names and axis ticks, Figure 4 also prints its four scores, and each point's value is in the charts' hover labels (read from the page source for this note).

## Terms used in this note

- **Pretraining loss** (often reported as perplexity): the cross-entropy of a pretrained model's next-token predictions on held-out text. Each lab measures it on its own codebase, so values do not compare across labs.
- **AECI**: Anthropic's internal version of Epoch AI's Epoch Capabilities Index, which combines many benchmarks into one scale. The post notes that many of its key benchmarks "are becoming saturated".
- **Pacing the frontier**: limits on the rate of frontier development, a phrase from Dario Amodei's essays that the post links.

## What the post reports

**The loss curves.** Figure 1 plots Anthropic's loss on its own codebase (log scale, 2022 to 2027) beside OpenAI's on its codebase. The caption says the lowest-loss internal Anthropic model shown "is our most capable internally deployed model" (unnamed), that losses for Claude 1, Claude 3 Opus and Claude 3.7 Sonnet were measured on a near-final checkpoint rather than the released one, and that Claude models are dated at internal release except Claude 1 and Claude 2. The hover labels give that internal model, dated November 2026, a loss of 0.225 and an AECI of 186.3 (Figures 1 and 2).

**Training compute.** "Most of the Claude models Anthropic released this year, including ones that have pushed the frontier of capabilities, were trained with less compute than 1e26 FLOPs", in many cases "considerably less" (introduction). The post gives this as "one data point" for its claim that loss is "a far better metric for model capabilities than total training compute", because algorithmic progress has dominated capability growth. It adds that compute "remains perhaps the most important resource" for AI R&D. No model's compute is given.

**Loss against AECI.** The labs' best released models "have stayed within about 10 points of each other on the AECI" (Figure 2), although the loss curves differ in shape. Figure 2's caption says Claude models are tested "at their best internal settings" and OpenAI's models at public settings, "so the two lines are not like-for-like". The post's examples ("Disadvantage 1"):

- Claude 3.5, 3.6 and 3.7 Sonnet have "near-identical pretraining losses" and AECI scores of 130, 133 and 140.
- On OpenAI's plot, GPT-4o and o1 share one point at a loss of about 0.904 and o3 sits at 0.902, while their AECI scores are 127, 142.5 and 149.
- GPT-4.5 has a lower loss (about 0.876) than o3 but an AECI of 137. A limit on loss "would have blocked GPT-4.5 before it blocked o3".

For models released in 2026, "AECI rises as loss falls" (Figure 3), but the relationship "has not, however, been stable over time". The post cites METR's estimate that OpenAI's loss has been falling "roughly 4 to 10 times" faster since early 2026 "without a comparable acceleration in ECI".

## The three drawbacks Kaplan argues

**Loss counts only pretraining.** RL, "now a crucial part of model training", can "greatly increase what a model can do without changing its pretraining loss", so "the arrival of large-scale RL ... is invisible if one just looks at loss" ("Disadvantage 1").

**Loss can be gamed or Goodharted.** Low loss on unseen data shows a model is at least that good a predictor; high loss does not show it is weak, so loss "tends to correlate with a lower bound on model capabilities, but doesn't provide an upper bound" ("Disadvantage 2"). Kaplan says deliberate cheating "isn't my main concern". He worries instead about "perfectly reasonable training choices" that raise measured loss without weakening the final model: the learning-rate schedule at the end of training, auxiliary or non-cross-entropy objectives (text diffusion models "may not be directly comparable"), and evaluation data formatted differently from what the model expects. Mitigations he lists are embedded external evaluators who run short fine-tunes to get the best loss they can, using loss as one check among several, and regulatory scrutiny. ECI can be gamed too, in both directions (contamination; less effort on reported evaluations; a misaligned model that "sandbags"), but he argues it is costlier to game, because a weaker-looking capability score means either a weaker product or misreporting "which can be audited and prohibited". He makes an exception for internal-only models, "where no outsider can rerun the benchmarks", and concludes that evaluators need access to them.

**A loss limit would push labs toward RL.** If pretraining is capped and RL is not, the post expects "swarms of small, cheap models that have been optimized very hard with RL", with pretraining gains banked to reach the cap more cheaply and capabilities that "could jump as soon as the limit was lifted or ignored" ("Disadvantage 3"). Kaplan gives three reasons "to expect pretraining may be safer":

- **Experience.** When "essentially the same RL process" has been run on a more capable pretrained model, the result "has tended to appear as aligned or more aligned than the previous one". He speculates that smarter pretrained models generalize better from alignment training, and notes that better recognition of testing ("evaluation awareness") means "this evidence alone may not be conclusive".
- **A simpler objective.** RL "directly determines a model's agentic behaviors and character", Anthropic has "thousands of RL environments", and "We have evidence that broken environments contributed to the alignment incidents we recently reported." The evidence is not given in the post.
- **Score-seeking.** Hard RL optimization "often produces models that seem preoccupied with getting high scores".

Figure 4 ("Larger models score as better aligned", lower is better) is offered as "suggestive evidence" for the first point. It plots overall misaligned behavior in Anthropic's automated audit, "from the relevant system cards", for four models post-trained around the same time that "differ primarily in the capability of the pretrained model": Claude Haiku 5.5 3.19, Sonnet 5.5 3.10, Opus 5.5 2.79 and Fable 5.2 2.67 (1 to 10 scale), each with a "±" of 0.04 or 0.05 in its hover label, which the post does not define. The post adds that "the runs were not identical, and Fable 5.2 scores highest on evaluation awareness." On the source of the values (this note's reading, not the post's): the Fable 5.2 and Mythos 5.2 system card's Figure 6.4.1.A (p. 108, with 95% intervals) prints 2.79 for Opus 5.5, 3.10 for Sonnet 5.5 and 2.67 for Claude Mythos 5.2, the card's name for the configuration it audited; the Haiku 5.5 card (Figure 6.2.1.A, p. 61) prints 3.19 for Haiku 5.5 and the same 2.79 for Opus 5.5. The four values thus appear to come from one version of the audit, which the cards' judges, unnamed, scored. They are not the scores in the Opus 5.5 and Sonnet 5.5 cards' own earlier runs (2.49 for Opus 5.5; 2.87 for Sonnet 5.5), so audit scores compare only within one run.

**The monitorability counterargument.** Kaplan states the main objection, that a stronger pretrained model "can do more of its thinking internally" without showing it in its chain of thought (CoT), and cites OpenAI's finding that what models can do without CoT rises as loss falls. He separates two meanings. For monitors trained to catch specific misbehaviors, "thus far we have observed that if monitor capabilities scale with model capabilities, monitorability is not jeopardized." For human understanding through CoT, "so far we have not observed" a worsening with pretraining scale, legibility "shows no trend with size" among the four Figure 4 models, but it is "somewhat worse than in our earlier models", and OpenAI has reported degradation with GPT-6 Astra. He expects deliberate concealment by a "coherently misaligned" and situationally aware model to grow with pretraining scale, citing Claude Mythos 5.1 controlling its chain of thought on request "better than most earlier Claude models", but does "not think this risk outweighs" the advantages he lists. He closes the section: "We do not have a solid science of alignment. All of the indications I've discussed here are thus preliminary and circumstantial."

## The proposal

Kaplan agrees that recursive self-improvement "could lead to a dangerous step change in capabilities progress, and measures of loss would register this", but argues loss "would be a poor gate on other risks, such as misalignment" ("Our proposal"). Beside loss he proposes tracking:

- overall capability after training, "with something like ECI";
- whether models can evade monitors, by internal evaluations for evasion, with clearer threat models for monitorability-based limits;
- "How much AI is speeding up AI research, and to what extent humans are still in the loop", which is "harder to track" but "might be the most important thing to limit".

He calls embedded evaluators "with employee-like access to audit developers' measures and commitments" "one of the most critical things we can do", noting that Anthropic and OpenAI "have already committed" to them, and calls the proposal in Amodei's second pacing essay, a set number of days before frontier-advancing internal models are used for AI capabilities R&D, "a promising way of slowing the loop". The delay and metrics "could work together".

## Limitations and open questions

The post's own caveats: the loss scales do not compare across labs; Figure 2 compares Claude models at internal settings with OpenAI models at public settings; AECI benchmarks are saturating and the index is noisier than loss and depends on the benchmarks chosen; the evidence that pretraining is safer than RL is "preliminary and circumstantial", and Figure 4 "can only be suggestive". Further facts that bear on the claims: AECI is an internal index whose construction and benchmark list the post does not publish; the AECI scores of OpenAI models are Anthropic's measurements, not OpenAI's; Figure 4 compares four models that differ in more than pretraining (the post says the runs "were not identical"), and its gaps (0.09 to 0.52 points) are not tested for significance; and the "broken environments" evidence and the monitor-scaling observation are stated without data. Anthropic's stake, as a fact: the limit under discussion would bind Anthropic's own pretraining, and the alternative Kaplan prefers rests on measures Anthropic already computes internally. METR's update to its loss post (4 December 2026) reads Anthropic's curve as also "falling faster in 2026 than in previous years, but this is less pronounced than in OpenAI's data", and says the two series "aren't directly comparable".

## Research questions

1. **How much capability does RL add at fixed loss?** Published loss and capability scores for base and post-trained checkpoints of the same models, from more than one developer, would measure the gap the post illustrates with three OpenAI models.
2. **Does alignment improve with pretraining scale under a matched RL recipe?** Running identical post-training on base models of several sizes, with audit scores, intervals and evaluation-awareness controls, would test the "experience" argument beyond Figure 4.
3. **How cheaply can loss be raised without weakening the post-trained model?** Controlled variations of learning-rate schedule, objective and evaluation formatting, scored after RL, would size the gaming channel the post describes.
4. **Can an embedded evaluator recover a lab's best loss?** Short fine-tunes run by outside evaluators on internal models, compared with the lab's reported loss, would test the mitigation the post proposes.
5. **Do monitor-evasion capabilities scale with pretraining?** Evasion evaluations across the Figure 4 model family, with monitors scaled alongside, would test the claim that monitorability holds when monitors scale.

## How it connects

- [[understanding-the-acceleration-in-ai-capabilities|Understanding the acceleration in AI capabilities]] (10 December 2026) builds its model of recursive self-improvement on the AECI frontier, and its working paper dates its AECI data to "4 December 2026, the data behind Kaplan (2026)".
- [[measurements-for-the-pace-of-ai-development|Measurements for understanding the pace of AI development inside frontier labs]] (September 2026) proposed measuring how much AI R&D Claude does, the third metric Kaplan proposes; [[how-ai-is-changing-ai-research|How AI is changing AI research]] (December 2026) updates those measurements.
- [[an-update-on-independent-evaluators|An update on independent evaluators]] (October 2026), which the post links, describes the embedded-evaluator commitment it relies on for auditing; [[policy-principles-for-embedded-evaluators|Policy principles for embedding independent evaluators]] (15 December 2026) sets out Anthropic's proposed law.
- Figure 4's scores come from [[claude-haiku-5-5-system-card|the Claude Haiku 5.5 system card]] and [[claude-fable-5-2-and-mythos-5-2-system-card|the Claude Fable 5.2 and Mythos 5.2 system card]]; the chain-of-thought control result is in [[claude-fable-5-1-and-mythos-5-1-system-card|the Fable 5.1 and Mythos 5.1 card]], which the post links.
- Anthropic's December 2026 [[december-2026-ai-rd-risk-update|AI R&D Risk Update: December 2026]] and [[piloting-a-speed-limit-on-ai-self-improvement|Piloting a speed limit on AI self-improvement]] concern the waiting period Kaplan endorses (the connection is this note's).

## References

- Kaplan, J. (2026, December 4). Measuring model capabilities for pacing the frontier. Anthropic. https://www.anthropic.com/research/measuring-capabilities-pacing-frontier (live page, 339,286 bytes, fetched 23 December 2026; compared with the first Wayback Machine capture, 4 December 2026, 19:35 UTC, which differs only in punctuation and spelling, for example "Epoch Capability Index" corrected to "Epoch Capabilities Index")
- Pachocki, J. (2026, November 22). Perplexity and Intelligence. OpenAI. https://openai.com/index/perplexity-and-intelligence/
- METR. (2026, November 24; updated 4 December 2026). Interpreting a recent acceleration in pretraining loss. https://metr.org/blog/2026-11-24-interpreting-a-recent-acceleration-in-pretraining-loss/
- Anthropic. (2026, November 9). System card: Claude Fable 5.2 & Claude Mythos 5.2. https://www.anthropic.com/claude-fable-5-2-mythos-5-2-system-card (264-page PDF; Figure 6.4.1.A, p. 108, read for this note)
