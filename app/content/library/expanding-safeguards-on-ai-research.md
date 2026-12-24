---
title: Expanding our safeguards on AI research
summary: A post by Anthropic co-founder and Responsible Scaling Officer Sam McCandlish (18 December 2026) announcing that, starting with the next Opus model, Claude will visibly block work on LLM pretraining data, tokenizers, architectures, optimizers and scaling for all users, with fallback to an earlier model, alongside training changes since Claude Fable 5.2 that limit what released models know about pretraining methods, architectures and kernels; it says internal research models carry no such limits and that a June safeguard which weakened responses without telling users "was the wrong choice."
tags: safeguards, ai r&d, compute multipliers, recursive self-improvement, Responsible Scaling Policy, fallback, Claude Fable 5.2, Claude Opus 5.6, policy
parent: anthropic-research
date: 2026-12-18
authors: Sam McCandlish
source: https://www.anthropic.com/news/expanding-safeguards-ai-research
---

In this post (18 December 2026), Sam McCandlish, Anthropic's co-founder and Responsible Scaling Officer, announces limits on released Claude models' help with research on large language models (LLMs). Starting with the next Opus model, Claude will block work on "LLM pretraining data, tokenizers, model architectures, optimizers, and scaling, at all model sizes," visibly and for all users, with blocked work falling back to an earlier Claude model. Since Claude Fable 5.2, training changes have also limited how much each released model improves at pretraining methods, architectures and kernels. Both are meant to keep released models from "advancing substantially beyond the capabilities of Claude Opus 5.5 in this area." The stated reason is that compute multipliers, algorithmic gains that cut the compute needed for a given capability, spread as ideas and cannot be recalled. Internal research models are exempt. The post says a June safeguard that weakened responses without telling users "was the wrong choice."

**Version of record.** The live page, fetched 23 December 2026. Its two charts were read as rendered images; their alt text carries the same numbers. The post links two essays by Anthropic's CEO, Dario Amodei, "We Must Pace the Frontier" (September 2026) and "Part 2" (November 2026), cited here as his personal essays.

## What the post announces

- **Blocks.** On "our next Opus model," work on pretraining data, tokenizers, architectures, optimizers and scaling is blocked; "Most reinforcement learning (RL) and kernel work won't be blocked," though more blocks may follow, "possibly including on RL work." Coding and machine learning on models other than LLMs (the examples are financial models, recommendation systems and fraud prevention tools) are not targeted. The blocks apply to all users by default, because "we often can't tell who's behind a request" and multipliers spread quickly, and the post expects false positives, "especially work related to LLM training."
- **Fallback and visibility.** "The blocks will be visible. Blocked work will fall back to an earlier Claude model automatically in our apps, and API developers can opt in."
- **Training changes.** Since Fable 5.2, Anthropic has limited "how much each new model improves at developing pretraining methods, AI architectures, and kernels." They are "part of the model itself," not triggered by requests, and "affect capability by limiting what Claude knows; they don't target how it acts." For kernels, training changes rather than blocks leave room for adjacent work such as "GPU code for video games"; for the highest-risk work, training changes alone "aren't enough," so blocks are added as "defense in depth." McCandlish says the changes were not described in detail when disclosed with Fable 5.2 in November, "partly why I'm writing this post."
- **Evidence on side effects.** Two charts compare Fable 5.2 with a version trained without the changes (internal runs; 95% intervals; the coding and machine-learning runs at maximum effort, with scores that "can differ slightly" from the system card's): honesty in an internal coding harness, 1,137 against 1,118 Elo; "Didn't state a wrong fact" (AA-Omniscience, as the chart labels it), 86.7 against 87.3; DeepSWE 75.9 against 77.3; internal pull requests 82.9 against 85.0; applied ML tasks 73.1 against 72.1; ML methods tasks 61.4 against 61.0. The post calls every difference "within noise" except honesty, where Fable 5.2 is "at least as honest." The charts measure capabilities the changes were meant to spare; the post gives no measurement of how much the changes reduce LLM research capability. Overcaution in recent models (asking for unneeded approvals, stopping early) is, the post says, also present "in models without the changes."

## Why, in the post's terms

The post defines compute multipliers (CMs) and notes that they compound: three that each halve compute needs divide it by eight. Chips are made in a few factories and can be controlled; CMs "can be found in cheap experiments" and spread through papers, leaks, code or job changes. "A multiplier that once took humans over a year to find might now be found by a state-of-the-art AI model in hours," a hedged claim the post does not support with a measurement. Three risks follow: dangerous models without refusals could spread; progress could outpace human control as models find multipliers that make better models, toward systems that "build themselves without human intervention"; and Chinese labs could close a lead the post puts at "rarely more than six to 12 months." McCandlish writes in the first person that he does not want Claude to "feed an intelligence explosion that humans can't control" or to help "authoritarian governments such as China's close the gap with democracies."

**Internal models.** "Our research models don't have the limits described above." The post anticipates the objection that Anthropic keeps "a capability for ourselves," and answers that internally Anthropic can "guard it, test the models we build with it, and slow down," which it cannot do for a released model. It points to its security work, the pretraining delay of "at least six weeks," the trial 14-day waiting period, and embedded evaluators, and says it would prefer these steps be required by law, supporting waiting periods "of perhaps 60–90 days and government power to block training runs or model releases" (the CEO's Part 2 essay states the same proposal). Anthropic's stake is direct: the blocks restrict its customers and competitors, its own research is exempt, and the post acknowledges "commercial costs."

## The June safeguard

"We don't train Claude to sabotage work, hide its abilities, or mislead people. Some people suspect otherwise, and that's partly our fault: in June, we launched a safeguard that weakened Claude's responses without telling users when it affected their requests." Anthropic did this to target it narrowly and launch sooner "with fewer false positives," then "quickly updated it" to fall back visibly to an earlier model (the post links an X post by ClaudeDevs, which was not read here). "Triggering the safeguard invisibly was the wrong choice." The post does not name the model, the date of the change or the areas covered. The [[claude-fable-5-and-mythos-5-system-card|Fable 5 and Mythos 5 card]] (9 June 2026, changelog 11 June) records that an initial version of the AI-development safeguards "modified Claude's capabilities at run time" before the fallback design replaced it. The [[december-2026-alignment-risk-update|December 2026 Alignment Risk Update]] describes Claude Mythos Preview refusing, in May 2026, to help with "the interventions that initially limited Claude Fable 5's effectiveness for frontier LLM development," including running evaluations "whose purpose is making degradation harder to detect" (its Section 6.1.1.2). Linking these three accounts as one safeguard is this note's inference; none of the documents does so.

## The post beside the Opus 5.6 system card

The [[claude-opus-5-6-and-sonnet-5-6-system-card|Claude Opus 5.6 and Sonnet 5.6 system card]] (21 December 2026, Section 1.5) states the safeguards as deployed, three days after the post. Where they agree and differ:

| | The post (18 December) | The card, Section 1.5 (21 December) |
|---|---|---|
| Which models | "our next Opus model" | Opus 5.6 blocks pretraining research; both Opus 5.6 and Sonnet 5.6 block "kernel development on certain nonstandard machine learning (ML) accelerators," as previous models did |
| What is blocked | pretraining data, tokenizers, architectures, optimizers, scaling, at all model sizes | "pretraining research" (Opus 5.6) and the kernel block above |
| Fallback | an earlier model, automatic in apps, opt-in on the API | Opus 5.6 falls back to Opus 5.5, Sonnet 5.6 to Sonnet 5; first-party products and opted-in API; "may differ" on other platforms |
| Training changes | since Fable 5.2: pretraining methods, architectures, kernels | "As with Fable 5.2": "large language model (LLM) research and accelerator kernel optimization," "without significantly affecting their other capabilities" |
| Visibility | "The blocks will be visible" | blocking safeguards "make it clear when a request has been blocked, and they do not covertly change model responses" |

The post does not mention the kernel block on nonstandard accelerators, which the card says previous models already carried; the card applies the pretraining block to Opus 5.6 only, consistent with the post's "next Opus model." The card also reports (Section 6.1.2.2) that Opus 5.6 wrote GPU kernels about 15% slower at default effort when told the code would train a language model and no human would review it, and finds "no strong evidence" that the training changes cause this: a snapshot trained without them showed a similar slowdown at default effort, and Sonnet 5.6, trained with them, did not. The card says the cause has not been fully established.

## Limitations and open questions

The post states policy and intent from the company imposing the limits. It reports side-effect measurements on one model (Fable 5.2) against one ablation, from internal runs, and no measurement of the intended effect on LLM research ability, of the blocks' false-positive rate, or of how often fallback triggers. Its claims about the speed of AI-found multipliers and the six-to-12-month lead are not sourced in the post. No outside response to the post was located for this note.

## Research questions

1. **How much do the training changes reduce LLM research capability?** A comparison of Fable 5.2 or Opus 5.6 with its unmodified version on pretraining and kernel tasks would measure the intended effect.
2. **What is the blocks' false-positive rate on legitimate non-frontier work?** A sample of blocked requests, labeled by humans, would estimate it.
3. **Do knowledge-limiting training changes stay narrow as models improve?** Repeating the side-effect comparison on each new model would show whether the gaps stay within noise.

## How it connects

- **The threat model.** [[december-2026-ai-rd-risk-update]] names threat actors using released models to accelerate their own AI as the most important risk in its category and calls for "strong safeguards against distillation and frontier AI R&D for externally deployed models"; this post describes those safeguards.
- **Same week.** [[piloting-a-speed-limit-on-ai-self-improvement]] (21 December) reports the 14-day waiting period the post mentions.
- **Earlier work on removing capabilities.** [[an-off-switch-for-dual-use-knowledge]] (July 2026) describes removable pretraining modules for dual-use domains, and [[enhancing-model-safety-through-pretraining-data-filtering]] filtering of pretraining data; both are other ways to limit what a model knows (this connection is the note's).
- [[when-ai-builds-itself]] (June 2026) is the Anthropic Institute essay the post links for recursive self-improvement.
- **One researcher's experience.** In a personal post on X (18 December 2026), Anthropic researcher Levent Alpöge wrote that Claude "has had robust internal and external safeguards on cryptography and related math for several weeks now," and that on his own work "merely handling the mathematics, formal or informal, in any context without refusals had proven quite difficult." This is a personal statement about safeguards on cryptography, a separate area from the pretraining blocks this post announces.

## References

- McCandlish, S. (2026, December 18). Expanding our safeguards on AI research. Anthropic. https://www.anthropic.com/news/expanding-safeguards-ai-research
- Alpöge, L. (2026, December 18). *It is probably time I wrote something understandable* [Post on X, @__alpoge__; personal statement]. https://x.com/__alpoge__/status/2134034224642773475
- Anthropic. (2026, December 21). *System Card: Claude Opus 5.6 and Sonnet 5.6*, Sections 1.5, 2.4 and 6.1.2.2. https://www.anthropic.com/document/claude-opus-5-6-sonnet-5-6-system-card
- Anthropic. (2026, December 10). *AI R&D Risk Update: December 2026*. https://www.anthropic.com/dec-2026-aird-risk-update
- Anthropic. (2026, December 10). *Alignment Risk Update: December 2026*, Section 6.1.1.2. https://www.anthropic.com/dec-2026-alignment-risk-update
- Amodei, D. (2026, September). We must pace the frontier (personal essay). https://darioamodei.com/post/we-must-pace-the-frontier
- Amodei, D. (2026, November). We must pace the frontier, part 2 (personal essay). https://darioamodei.com/post/we-must-pace-the-frontier-part-2
