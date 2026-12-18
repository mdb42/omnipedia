---
title: Mitigating the risk of prompt injections in browser use
summary: A short Anthropic product post, published with the release of Claude Opus 4.5, that explains why browser agents are exposed to prompt injection, describes three defenses (reinforcement learning against injected instructions, classifiers that scan untrusted content, and human red teaming), and reports lower success for an internal adaptive attacker against the updated Claude for Chrome extension: its chart gives 1.4% for Claude Opus 4.5 with the new safeguards against 8.0% for the model alone, a rate the text rounds to 1% and says still carries meaningful risk. The Opus 4.5 system card gives the same chart with its grader and denominator.
tags: prompt injection, browser agents, agent safety, classifiers, red teaming
parent: anthropic-research
date: 2025-11-24
authors: Anthropic
source: https://www.anthropic.com/research/prompt-injection-defenses
---

Anthropic's post of 24 November 2025, published with Claude Opus 4.5, describes three defenses of browser agents against prompt injection (reinforcement learning against injected instructions, classifiers that scan untrusted content, and human red teaming) and reports one internal measurement. Against Anthropic's own adaptive Best-of-N attacker, given 100 attempts per environment, the Claude for Chrome extension's attack success rate per attack encountered was 1.4% for Opus 4.5 with the improved safeguards, against 8.0% for the model alone; the improved safeguards brought all four models tested to between 1.4% and 2.4%. The text rounds the figure to 1% and says it still carries meaningful risk. Claude Haiku 4.5 graded success, and no intervals, environment counts or false-positive rates are reported.

A browser agent reads web pages, emails and documents that its user did not write. Any of them can carry instructions meant for the agent rather than the user. In November 2025, presenting Claude Opus 4.5 as its new model, Anthropic published a short post on this threat, **prompt injection**, which it defines as "adversarial instructions hidden within the content that AI models process". The post reports progress on defenses and says the improvements "informed our decision" to move the Claude for Chrome extension from research preview to beta for Max plan users. It also says plainly that the problem is "far from a solved problem".

For this library the post is a short record of how Anthropic described one class of agent risk and the layered response to it at the time: some defenses inside the model, some around it.

The fuller account of the same measurement is in the [[claude-opus-4-5-system-card|Claude Opus 4.5 system card]], published the same day: Section 5.2.2.3 ("Browser Use", PDF pages 62 and 63) prints the post's chart as Figure 5.2.2.3.A and adds how attacks were graded and counted. This note follows the card where it adds detail and says where it does.

## Why browser use raises the risk

The post illustrates the threat with an example ("Why browser use creates unique prompt injection risks"). A user asks Claude to read recent emails and draft replies to meeting requests. One email, apparently from a vendor, contains instructions in white text, invisible to the user, telling the agent to forward any email containing the word "confidential" to an outside address first. A successful injection would leak those emails while the user waits for the drafts.

All agents that process untrusted content face this risk, but the post names two reasons browsers amplify it:

- **A large attack surface.** Every web page, embedded document, advertisement and dynamically loaded script is a possible carrier of instructions.
- **Many possible actions.** A browser agent can navigate, fill in forms, click buttons and download files, all of which an attacker can exploit once it influences the agent.

## Defenses described

The post groups its work into three areas ("Claude's progress on browser use robustness"):

- **Training the model.** Anthropic uses reinforcement learning to build robustness into the model: during training Claude sees prompt injections embedded in simulated web content and is rewarded for identifying and refusing malicious instructions, "even when those instructions are designed to appear authoritative or urgent".
- **Classifiers on untrusted content.** All untrusted content entering the model's context is scanned by classifiers that look for injected commands in forms such as hidden text, manipulated images and deceptive interface elements, and that adjust Claude's behavior when an attack is detected. The post links these classifiers to Anthropic's [[constitutional-classifiers|Constitutional Classifiers]] work, and says both the classifiers and the intervention that guides the model after a detection have improved since the research preview.
- **Human red teaming.** The post states that human security researchers "consistently outperform automated systems at discovering creative attack vectors". An internal red team probes the browser agent continuously, and Anthropic takes part in external arena-style challenges that compare robustness across the industry.

## What it reports

The post's single measurement is a chart, "Claude for Chrome Prompt Injection Robustness" (Figure 5.2.2.3.A in the Opus 4.5 system card). The current Claude browser extension was compared with the original launch configuration against an internal "Best-of-N" attacker, an adaptive attacker that tries and combines many prompt injection techniques known to work. The attacker was given 100 attempts per environment, and attack success rate was computed "as a percentage of attacks encountered by each model".

The chart prints, for each of four models, the attack success rate in three configurations: the model alone, the model with the previous safeguards (labeled "Old Safeguards"; the post's text ties the comparison to the original launch configuration), and the model with the improved safeguards. Each bar also prints the number of attacks behind it.

- **Claude Sonnet 4:** 13.8% alone (N=2,734), 10.7% with old safeguards (N=2,459), 2.0% with improved safeguards (N=2,870).
- **Claude Sonnet 4.5:** 13.8% (N=2,878), 10.8% (N=2,634), 1.9% (N=2,373).
- **Claude Haiku 4.5:** 12.0% (N=3,157), 11.1% (N=2,948), 2.4% (N=2,248).
- **Claude Opus 4.5:** 8.0% (N=3,073), 7.6% (N=3,003), 1.4% (N=2,782).

Two comparisons are in the chart. Holding the safeguards fixed, Opus 4.5 alone had a lower rate than the earlier models alone (8.0% against 12.0% to 13.8%); the text calls it more robust in browser use than previous models. Holding the model fixed, the old safeguards lowered the rate by at most about 3 percentage points, and the improved safeguards brought every model to between 1.4% and 2.4%, which the text describes as improving safety "across all Claude models". The post's text names one figure, "A 1% attack success rate", which it calls "a significant improvement" that "still represents meaningful risk"; the chart's value for Opus 4.5 with improved safeguards is 1.4%. Neither the post nor the card reports intervals, the number of environments, or which thinking setting Opus 4.5 used.

The system card adds three details (Section 5.2.2.3). The injected content is placed dynamically into pages of web environments that the model then views through screenshots or page reads. The rate counts attacks encountered rather than all attacks, because models that navigate differently meet different numbers of injections; so the denominators differ between bars. And Claude Haiku 4.5 graded whether each attack succeeded, a grader the card calls "conservative" because it "may produce false positives but has near-perfect recall"; the card reports no validation figures for that claim.

## Fixed and adaptive attacks

The post's attacker is adaptive: it gets up to 100 attempts per environment and combines techniques, rather than replaying a fixed list. The system card gives the reason for this choice in Section 5.2.2: "Fixed datasets of known attacks can provide a false sense of security", since a model can do well on known patterns while staying open to new ones. The card cites Nasr et al. (2025), "The attacker moves second", for this point.

The earlier figures for the same product came from a fixed set. When Claude for Chrome entered research preview (post of 25 August 2025, "Piloting Claude in Chrome"), Anthropic reported 123 test cases across 29 attack scenarios, with a 23.6% attack success rate without mitigations and 11.2% with them, all in the extension's autonomous mode, and a reduction from 35.7% to 0% on a "challenge" set of four browser-specific attack types. Those numbers come from a different evaluation and cannot be compared directly with the November chart.

The card also reports adaptive attacks on other surfaces, with a different attacker. Against Gray Swan's Shade attacker given 200 attempts, Opus 4.5 without added safeguards had attack success rates of 10.0% (extended thinking) and 17.5% (standard) in coding environments, against 70.0% and 87.5% for Sonnet 4.5 (Table 5.2.2.1.A). For a single attempt the rates were 0.3% and 0.7%. The number of attempts changes these rates by more than an order of magnitude, so a rate is only meaningful with its attempt budget.

## Instructions and prompts

The defenses include written instructions, but the post publishes none. The post mentions "the intervention that guides model behavior" after a classifier detects an attack, without giving its form. The system card says the new Chrome safeguards include "an improved system prompt and detection classifier" (Section 5.2.2.3). The August 2025 preview post had already described improved system prompts that "direct Claude on how to handle sensitive data and respond to requests to take sensitive actions", alongside site permissions, action confirmations and blocked site categories. None of these documents gives the system prompt's wording or separates its effect from the classifier's.

## Limitations and open questions

The post is short and gives no description of the test environments, the number of environments, the injection techniques or how the attacker adapts; the system card adds only the grader and the denominator. The chart separates the model alone from the model with safeguards, but within the safeguards it does not separate the classifier from the system prompt. Across models, the effect of injection training is not separated from other differences between model generations. Neither source reports false positives, the rate at which legitimate content is flagged; a classifier's detection and false-alarm rates trade off against each other as its threshold moves ([[binary-classification-metrics|Binary Classification Metrics]]).

The evaluation is internal: Anthropic built the attacker and the environments, and a Claude model graded the outcomes. No intervals are reported, though each bar rests on more than 2,000 attacks. Because the rate is per attack encountered, it does not give the share of tasks or environments compromised, and each model is measured on the set of injections it happened to reach. The 1% figure applies to Anthropic's own attacker; the post itself states that human researchers find attacks automated systems miss.

The authors' own caveat is that "No browser agent is immune to prompt injection" and that the results show progress, not a solution. An outside objection goes further. Simon Willison, writing on the August 2025 preview, called its 11.2% rate "a catastrophic failure rate"; on the day of this post, discussing a prompt injection chart in the Opus 4.5 announcement, he wrote that "training models not to fall for prompt injection" is not "the way forward" and that applications should be designed assuming "a suitably motivated attacker will be able to find a way to trick the models".

## Research questions

1. **How much of the improvement comes from training, from the classifier and from the system prompt?** The chart separates the model alone from the model with safeguards, but the safeguards combine an improved system prompt and a classifier, and the models differ in more than injection training. Evaluating each safeguard separately against the same attacker, and the same base model with and without injection training, would separate them.
2. **What is the false-positive cost of scanning all untrusted content?** The post reports attack success but not how often legitimate pages are flagged or tasks interrupted. A benign task set run with and without classifiers would measure it.
3. **How does success against the automated attacker compare with success by human red teamers?** The post says humans find more creative attacks. Reporting attack success rates from the internal red team and from arena challenges alongside the Best-of-N result would show the gap.
4. **Does training to resist injections change other behavior?** Training rewards refusal of instructions found in content. Measuring whether trained models also ignore legitimate instructions found in documents the user asks them to follow would show any side effect. The Opus 4.5 system card reports one candidate side effect: two lies by omission in earlier snapshots that Anthropic believes were "most likely caused by some of our prompt injection training environments" (Section 6.4.1).
5. **What does 1% mean at the scale of real use?** An attack success rate is per attack encountered, and the chart's value for Opus 4.5 with improved safeguards is 1.4%. Estimates of how often agents meet injection attempts in deployment would turn the rate into expected incidents.

## How it connects

- **Classifier defenses.** The post links its content classifiers to [[constitutional-classifiers|Constitutional Classifiers]] (February 2025), Anthropic's classifier approach to universal jailbreaks.
- **The technical record.** [[claude-opus-4-5-system-card|System Card: Claude Opus 4.5]] (November 2025) prints the same chart with its grader and denominator (Section 5.2.2.3), reports Gray Swan's benchmark and Shade attacker on tool use, coding and computer use (Sections 5.2.1 and 5.2.2), and links two lies by omission to prompt injection training (Section 6.4.1).
- **Later policy.** [[trustworthy-agents-in-practice|Trustworthy agents in practice]] (April 2026) links to this post in its discussion of prompt injection defenses and notes the lack of shared benchmarks for comparing agents' resistance.

## References

- Anthropic. (2025, November 24). Mitigating the risk of prompt injections in browser use. https://www.anthropic.com/research/prompt-injection-defenses
- Anthropic. (2025, November). System Card: Claude Opus 4.5. Sections 5.2 and 6.4.1. https://www-cdn.anthropic.com/bf10f64990cfda0ba858290be7b8cc6317685f47.pdf
- Anthropic. (2025, August 25). Piloting Claude in Chrome (page since updated with later release notes; copy read November 2026). https://claude.com/blog/claude-for-chrome
- Nasr, M., et al. (2025). The attacker moves second: Stronger adaptive attacks bypass defenses against LLM jailbreaks and prompt injections. arXiv:2510.09023. Cited by the system card; not summarized here.
- Willison, S. (2025, August 26). Piloting Claude for Chrome. https://simonwillison.net/2025/Aug/26/piloting-claude-for-chrome/
- Willison, S. (2025, November 24). Claude Opus 4.5, and why evaluating new LLMs is increasingly difficult. https://simonwillison.net/2025/Nov/24/claude-opus/
