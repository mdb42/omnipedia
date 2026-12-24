---
title: Piloting a speed limit on AI self-improvement
summary: Anthropic's report (21 December 2026) on its first 14-day waiting period, counted from 3 December 2026 (the internal policy ran from 4 to 16 December), during which a new internal model, "Model 8", could be used for safety work but not for capabilities research; enforced mainly by staff attestation, agent checks and a small team, it estimates that 0.3% of Model 8's compute-weighted usage went to the paused work against 12% for Model 7 in its first 14 days, reports minor violations, and publishes a redacted copy of the internal policy.
tags: recursive self-improvement, ai r&d, pacing, waiting period, Responsible Scaling Policy, internal models, policy, governance
parent: anthropic-research
date: 2026-12-21
authors: Anthropic
source: https://www.anthropic.com/news/piloting-a-speed-limit
---

This Anthropic post (21 December 2026) reports the first trial of a "speed limit" on using AI to build more capable AI: a 14-day waiting period after a new frontier model is trained, during which it may be used for safety work but not for capabilities research. The model, "Model 8," finished training on 3 December 2026; the 14 days were counted from that date, and the internal policy took effect on 4 December and covered Model 8 through 16 December (footnote 1; policy, "Dates and models"). Anthropic estimates that 0.3% of Model 8's compute-weighted usage (95% CI 0.1% to 1.1%) went to the paused kinds of work, against 12% (95% CI 11% to 14%) for Model 7 in its first 14 days, "a reduction of roughly 98%." Enforcement rested on staff following a written policy, with attestations, agent checks and a small team ruling on unclear cases. The violations found were "generally minor and unintentional." Anthropic calls the pilot "a proof of concept" for waiting periods written into law, and publishes a redacted copy of the internal policy.

**Version of record.** The live post and the linked 11-page PDF, "14-Day Capabilities Research Policy for Model 8" (redacted copy of the policy as of 16 December 2026, the final day), both fetched 23 December 2026. The commitment being piloted was announced on 30 November 2026 (the post gives the date) in Dario Amodei's personal essay "We Must Pace the Frontier, Part 2," which proposed a legal waiting period "at perhaps 60 to 90 days initially" and committed Anthropic to a 14-day trial.

## What was decided and why

The essay committed to the wait for "each model that advances the frontier of capabilities." Model 8 was, in most early evaluations, "no more capable overall than Model 7," but "slightly better at machine learning research and substantially better at writing kernels," and Anthropic "erred on the side of restraint." It says later testing confirmed that Model 8 "advances the frontier in some areas of AI research," and that a law would need "clear rules for which models trigger a waiting period" (Decision section). Footnote 2 notes a cost of setting the bar low: a waiting period could discourage switching to a better-aligned model that is not more capable.

The policy separated work by its main goal. Paused on Model 8: research on compute multipliers (CMs, defined as changes to architecture, optimizer, data or RL methods that make future models more capable for the same training compute, or cheaper); kernels or optimizations to speed up training; RL environments and datasets built mainly for capabilities; and directing other models to do any of these. Allowed by default: math and science, security fixes, products, evaluation of Model 8 itself, and all alignment, safety, security and behaviors work. The post lists as permitted work "closer to the line" fixing reward hacks, code review and interpretability; the policy treats Model 8 as a grader or teacher as a closer call, allowed for alignment, behaviors, safety and security training (policy, "Not allowed on Model 8" and Examples 1 to 30, especially Example 28).

## How it was enforced

- **Staff first, agents second.** "We primarily relied on our staff to follow the policy, with AI agents and automated monitoring as a second check." Agents read the rules and told researchers to switch models when a task conflicted. The policy text tells agents to tell their person once and then defer: "If they still want Model 8 to do it, go ahead," with an option to file a "Disagreement:" report, and tells them not to "stop running jobs, audit past work, police other people or agents, or save your own reading of this policy as a rule." Its stated preference is to "get an occasional low-risk edge case wrong than cause overcaution at scale."
- **Attestation** before a project could use Model 8 in key internal tools.
- **A small team** answered "over 95%" of questions within 24 hours, adjudicated unclear cases, and used groups of agents to search for violations.
- The post says the approach "wasn't designed to stop someone determined to get around the rules"; the policy says "We aren't adding separate technical controls for this, and we trust [employees] to follow the policy."

## Results

**The 0.3% estimate** (footnote 3) comes from "an agent" classifying a random sample of transcripts and research jobs, sampled more heavily from projects that used more compute. It covers "almost all" research jobs and transcripts except tools outside the main AI R&D platform and restricted projects outside AI R&D, and excludes compute for continued evaluation and training of each model, which the policy allows. The comparison is Model 7's first 14 days, when no waiting period applied ([[december-2026-ai-rd-risk-update|the December AI R&D Risk Update]] says the policy "was not in effect" for Model 7). The post does not report how the classifying agent was validated against human labels. By this note's arithmetic, 0.3/12 is 2.5% of the earlier share, a 97.5% reduction, which the post rounds to "roughly 98%"; holding Model 7 at 12%, the interval for Model 8 allows a reduction between about 91% and 99%.

**Violations** were "generally minor and unintentional": a team briefly used Model 8 for a training-environment simulator before the rules were clarified; moving agents to Model 8 carried ongoing capabilities work with them; and a researcher began building an automated CM search "not realizing the policy applied." The policy records one clarification date: minor changes Model 8 made to an existing environment before "this was clarified on Dec 8" could stay in training.

**Cost.** "The greatest cost, as intended, was the delay itself"; many researchers "went two weeks without a model that could have sped up their work."

## What changed and what is unresolved

- **The training-data rule was lifted.** The policy barred Model 8's math and science results from the period from all training and said "Both limits continue after Dec 16." The post reports that tracing which results came from Model 8 was "difficult" because agents build on each other's work; an agent-run check found no results in training data that should have been withheld, though "it may have missed some" (footnote 4). Anthropic "lifted it after the waiting period, along with the policy's other limits on using Model 8's work products. Later models can now be trained on those results." The policy's preface records the same change.
- **Possible next steps** are stated as under consideration: rules by "digital compartment," with a broader definition of what must wait inside compartments focused on model training; red-teaming the policy by asking researchers to find loopholes; and evaluations closer to real research for deciding which models qualify.
- The conclusion calls this "a small first test, covering one model for 14 days under rules we wrote and interpreted ourselves."

## Limitations and open questions

The figures are Anthropic's estimates about its own compliance, produced by an AI classifier the post does not validate, over a sample whose size is not given, with exclusions the footnote lists. The comparison with Model 7 is across different models and periods. No outside party is reported to have checked the result; the post does not say whether METR's embedded evaluators, whose access the AI R&D update describes, reviewed the pilot. The pilot did not test a determined attempt to evade the rules, and the main open measurement problem, tracing indirect use of a model's outputs, led to the training-data rule being dropped. The December risk updates, published on 10 December while Model 8 was in its waiting period, do not mention Model 8; the post says early evaluations put it at roughly Model 7's overall level.

## Research questions

1. **How accurate is the agent classifier behind the 0.3% figure?** A human-labeled sample of the same transcripts would give its error rate.
2. **What would a red team find?** Anthropic proposes asking researchers to advance capabilities within the rules; the loopholes found would show what the purpose-based definition misses.
3. **Can indirect contributions be traced?** A provenance system for datasets and environments, tested against planted Model 8 outputs, would show whether a training-data rule could be enforced.
4. **Does a 14-day wait change the rate of progress?** Comparing capability trends across models with and without a waiting period, on the AECI or a similar index, would test the "control rod" claim of the CEO's essay.

## How it connects

- **What it implements.** The CEO's "We Must Pace the Frontier, Part 2" (November 2026) made the 14-day commitment; [[december-2026-ai-rd-risk-update]] lists it among Anthropic's mitigations and describes Model 7, the comparison model.
- **Same week.** [[expanding-safeguards-on-ai-research]] (18 December) describes limits on released models' help with LLM research; this post concerns internal use.
- **Measuring the loop.** [[when-ai-builds-itself]] (June 2026) and [[measurements-for-the-pace-of-ai-development]] (September 2026) proposed ways to measure AI-driven AI R&D inside a lab; the compute-share estimate here is a new measure of the same kind (this connection is the note's).
- **Endorsed beforehand.** [[measuring-capabilities-for-pacing-the-frontier]] (4 December 2026), Jared Kaplan's response to OpenAI's loss-limit proposal, calls a set number of days before frontier-advancing internal models are used for capabilities R&D "a promising way of slowing the loop".

## References

- Anthropic. (2026, December 21). Piloting a speed limit on AI self-improvement. https://www.anthropic.com/news/piloting-a-speed-limit
- Anthropic. (2026, December). *14-Day Capabilities Research Policy for Model 8* (redacted copy, as of December 16, 2026; 11 pp.). https://www.anthropic.com/document/model-8-waiting-period-policy (served from https://assets.claude.com/cc7421e93110db606b0674a071fc50a947456496.pdf)
- Amodei, D. (2026, November). We must pace the frontier, part 2 (personal essay). https://darioamodei.com/post/we-must-pace-the-frontier-part-2
- Anthropic. (2026, December 10). *AI R&D Risk Update: December 2026*. https://www.anthropic.com/dec-2026-aird-risk-update
