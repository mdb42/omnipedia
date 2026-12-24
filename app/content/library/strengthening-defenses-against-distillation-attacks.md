---
title: Strengthening our defenses against distillation attacks
summary: An Anthropic safeguards post (12 October 2026) describing three defenses against unauthorized extraction of Claude's reasoning for training other models (limits on where reasoning can be reused, a two-stage classifier with a false positive rate under 0.1%, and stricter limits and bans for repeat attempts) and reporting from its own estimates that reasoning tokens extracted by distillers on Anthropic's platform fell 10 to 100 times after the classifier; it states the costs to legitimate users and that no highly sophisticated attempt to circumvent the defenses has yet been seen.
tags: distillation, model extraction, safeguards, classifiers, reasoning, national security, threat intelligence
parent: anthropic-research
date: 2026-10-12
authors: Anthropic
source: https://www.anthropic.com/news/distillation-defenses
---

This Anthropic post of 12 October 2026 (about 2,100 words) describes how the company has strengthened its defenses against "distillation attacks", which it defines as "covert, industrial-scale campaigns to extract the capabilities of one model and replicate them in another, without the authorization of the original model's developers". Because transcripts of Claude's reasoning are the most valuable data for distillers, the defenses "focus almost entirely on making Claude's reasoning harder for distillers to access": controls on where reasoning can be reused, a two-stage classifier like those in Anthropic's constitutional classifiers work, and stricter limits and bans for repeated attempts. By Anthropic's estimate of reasoning tokens extracted on its own platform, extraction fell 10 to 100 times after the classifier, "around 90 to 99%". The post names the costs to legitimate users and says "we have yet to see a highly sophisticated and persistent attempt to circumvent them." All measurements are Anthropic's own.

The post gives two reasons for concern: distilled models approach the frontier "but which have, in practice, been released without proportionally robust safeguards", and distilling companies integrate the capabilities "into foreign military, intelligence, and surveillance systems". It cites Anthropic's February 2026 report on distillation and its September 2026 threat intelligence report for the cases it describes. The web page is the only document; it has two charts, of which the first prints its values.

## The cases the post cites

- **Zhipu and GLM-5.3.** Zhipu "distilled the cyber capabilities of leading US models" while developing GLM-5.3, tried to distill Claude Fable 5, and, "after finding that our cyber safeguards degraded its attacks", switched to an older Claude model and another lab's model. The post says the US Center for Advancing Innovation and Standards for Super Intelligence (CAISSI) assessed GLM-5.3 as "the most cyber-capable open-weights model released to date", and that Anthropic's own research found its safeguards "can easily be bypassed". The attribution to distillation rests on the September threat report.
- **Moonshot.** Requests to Moonshot's Kimi models "were secretly forwarded to Claude as part of its distillation efforts"; one, from a user "who we believe was affiliated with China's People's Liberation Army", sought to analyze CCTV surveillance of a specific individual. The affiliation is Anthropic's belief, as the post states.
- **Scale.** One proxy network managed "more than 20,000 fraudulent accounts at once" (from the February report); networks control "hundreds of thousands of fraudulent accounts"; one lab tested 12,000 requests, "each seeking to trick Claude in a different way".

## Why summarized reasoning was not enough

Anthropic's first measure against passive distillation was to show users a summary of Claude's reasoning rather than the full text. In its evaluation, a pretrained Claude model trained on transcripts from Claude Opus 4.8 scored 80.4% on SWE-bench Verified with full reasoning and 71.8% with summarized reasoning (chart, section "Simple defenses are not enough"). The post does not give the size of the training set, the base model or the number of runs. Distillers then turned to active extraction, prompting Claude to reveal its full reasoning, from simple direct instructions to large automated searches, and evaded the first safeguards at scale through proxy networks. This note leaves out the extraction techniques the post and the September report describe.

## The three defenses

**Controlling where reasoning can go.** Distillers had reused protected reasoning across conversations, models and accounts. With Claude Fable 5.1 and Claude Opus 5.5, Anthropic introduced "preserved thinking", which prevents API accounts created on or after 31 August 2026 from editing Claude's prior context; it also stopped these models' reasoning from being read by earlier models with weaker safeguards, and with Claude Sonnet 5.5 made reasoning transcripts accessible "only to the organization whose request produced the transcript".

**Blocking and patching extraction attempts.** Anthropic built "a two-stage classifier system of the kind we described in our constitutional classifiers research" and red-teamed it internally and externally, using transcripts of distillers' extraction attempts, fixing the vulnerabilities red teamers found. The post states that "our safeguards are now roughly as robust as those that prevent Claude from helping build bioweapons, and they have a false positive rate of less than 0.1%." It gives no red-teaming results, test set or measurement behind the robustness comparison. The classifier runs on "our most capable generally available models (currently, Claude Sonnet 5.5, Claude Opus 5 and 5.5, and Claude Fable 5 and 5.1)". The post says updates have since cut off several new evasion techniques.

**Making repeated attempts difficult.** Accounts that keep trying face stricter usage limits, and persistent attempts lead to bans. Since 24 September 2026 Anthropic has "resumed charging for requests that are blocked by our safeguards before Claude responds, in the specific areas (including distillation) where they have a <0.1% false positive rate."

## How well the defenses work

The two-stage classifier "now catches all of the distillation techniques we described in our September report" (section "How well our new methods work"). Anthropic estimates tokens of reasoning extracted by distillers on its own platform; after the classifier, that number is "consistently 10 to 100 times lower than it was before" (second chart, log scale, which prints no values; its caption says "10 to 100+" and that on some days extraction "was too small to measure"). The post does not describe how extracted tokens are estimated or how distillers are identified for the count, and the measure covers only Anthropic's platform, not third-party clouds, which the post says distillers also use. Tens of thousands of accounts have been banned, "often in less than two hours" after a campaign starts.

The post's caveats: "We don't yet know how long these gains will last"; distillation will "remain a cat-and-mouse game"; and "we have yet to see a highly sophisticated and persistent attempt to circumvent them." It states the costs: Anthropic has "turned away meaningful revenue and trillions of tokens' worth of paying traffic from distillers"; preserved thinking has required some developers to update integrations; classifiers "can (in fewer than 0.1% of cases) misidentify or block benign requests"; and users are now charged for those blocked requests. It says the February goal of making distillation harder "without affecting the experience for legitimate users" has not been met "completely".

## Limitations and open questions

The post reports the defenses' effect from Anthropic's own estimates, without a method, a validation of the distiller-identification step, or outside measurement. Its comparison with biological-weapons safeguards is stated without evidence in the post. The false positive rate of under 0.1% is not given a denominator or traffic sample. Anthropic's stake, as a fact: distillers are competitors whose models it says threaten its safeguards and US national security, the post argues a policy position that other developers and platforms should adopt similar defenses, and the charging policy applies to its own customers. The attributions to named companies rest on Anthropic's threat reports, which this note did not read.

## Research questions

1. **How is extraction measured?** A published method for estimating reasoning tokens extracted, with its false-negative rate, would show what the 10 to 100 times reduction measures.
2. **How robust is the classifier to a determined adversary?** External red-teaming results, in the form the constitutional classifiers work used (bounty rounds, attempts, success rates), would test the comparison with biological safeguards.
3. **What do false positives cost legitimate users?** The distribution of blocked benign requests by use case, and whether charging for them changed usage, would size the trade-off the post names.
4. **Does distillation move to other platforms?** Coordinated measurements across Anthropic's API and third-party clouds would show whether extraction fell overall or shifted.
5. **How much capability do summarized transcripts still transfer?** Repeating the SWE-bench comparison at several training-set sizes and with other benchmarks would show whether the 8.6-point gap (this note's arithmetic) holds.

## How it connects

- [[next-generation-constitutional-classifiers|Next-generation Constitutional Classifiers]] (January 2026) is the classifier research the post links for its two-stage design; [[constitutional-classifiers|Constitutional Classifiers]] (February 2025) is the earlier system.
- [[glm-5-3-and-the-spread-of-advanced-cyber-capabilities|GLM-5.3 and the spread of advanced cyber capabilities]] is the Anthropic research the post links for GLM-5.3's safeguards.
- [[claude-opus-5-5-system-card|The Claude Opus 5.5 system card]] and [[claude-fable-5-1-and-mythos-5-1-system-card|the Fable 5.1 and Mythos 5.1 card]] cover the models that introduced preserved thinking.
- Anthropic's later case for limits on AI-accelerated research, in [[how-ai-is-changing-ai-research|How AI is changing AI research]], cites model-weight security as a reason for delaying pretraining; distillation is a separate route to the same capabilities (the connection is this note's).

## References

- Anthropic. (2026, October 12). Strengthening our defenses against distillation attacks. https://www.anthropic.com/news/distillation-defenses (182,167 bytes, fetched 23 December 2026; compared with the first Wayback Machine capture, 20 October 2026, 17:28 UTC, whose text is the same apart from page furniture)
- Anthropic. (2026, February). Detecting and preventing distillation attacks. https://www.anthropic.com/news/detecting-and-preventing-distillation-attacks (cited by the post; not read for this note)
- Anthropic. (2026, September). Threat intelligence report, September 2026. https://www.anthropic.com/threat-intelligence-report-september-2026 (cited by the post; not read for this note)
