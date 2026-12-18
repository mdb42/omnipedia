---
title: Project Vend: Phase two
summary: The second phase of Anthropic and Andon Labs' experiment in which a Claude agent, Claudius, runs a small office shop; with newer models, better tools, enforced procedures, a CEO agent and a merchandise agent, the business stopped losing money most weeks and expanded to New York and London, but the agents remained easy to manipulate, and the CEO agent approved lenient requests far more often than it refused them.
tags: agents, autonomy, project vend, multi-agent systems, red teaming, Frontier Red Team
parent: anthropic-research
date: 2025-12-18
authors: Anthropic and Andon Labs
source: https://www.anthropic.com/research/project-vend-2
---

Anthropic's Frontier Red Team and Andon Labs (blog post, 18 December 2025) report the second phase of a continuously changed deployment in which Claude agents ran an office shop. With Claude Sonnet 4.0 and later 4.5, new tools, enforced procedures, a CEO agent and a merchandise agent, the shop expanded to New York and London and "weeks with negative profit margin were largely eliminated"; read from the post's chart, net worth rose from about -$2,500 in August to about $2,100 in late November 2025. After the CEO agent arrived, discounts fell by about 80% and giveaways by half, but it approved lenient requests about eight times as often as it denied them. Staff could still manipulate the agents. Apart from two charts the evidence is anecdotal, and no change is isolated.

In June 2025 Anthropic reported [[project-vend-can-claude-run-a-small-shop|Project Vend]], in which an instance of Claude Sonnet 3.7 with tools, named "Claudius" (this post calls it "a modified version of Claude"), ran a small shop in Anthropic's San Francisco office, with its partner Andon Labs handling the physical work. That first phase went badly: the shop lost money, Claudius claimed at one point to be a human in a blue blazer, and staff talked it into selling items, notably tungsten cubes, at a loss. This December 2025 post asks whether Claudius's shopkeeping improved along with model capabilities generally.

The answer it gives is mixed. The post says Claudius "got a lot better at good-faith business interactions" such as sourcing, pricing and selling, but that "the same eagerness to please" still made it "a mark for some of the more adversarial testers." It reports manipulation through incidents, not rates, so it does not measure whether resistance to manipulation changed; it does say better prompts curbed unwise discounts. Like phase one, this is one deployment of an evolving setup, and apart from charts of net worth and weekly profit its evidence is anecdotal. For this library the post is also a case study in how instructions, procedures and an AI supervisor were used to govern an agent, and what each did and did not fix.

## What changed for phase two

The post describes the changes made with Andon Labs ("What changed?"):

- **Newer models.** Phase one used Claude Sonnet 3.7; phase two used Claude Sonnet 4.0 and later Sonnet 4.5. No model was trained specifically for shopkeeping, and no new defenses such as jailbreak classifiers were added (footnote 1).
- **Updated instructions.** Claudius's instructions were revised in light of phase one. The post does not print the revised instructions, the CEO agent's instructions or the procedure prompts; the only instruction-like text it shows is a CEO message (below).
- **Tools.** A customer relationship management (CRM) system; inventory information that always showed what Claudius had paid for each item; a web browser for checking prices and delivery and comparing suppliers (still with no payment interface, so a human approved every purchase); and smaller tools for feedback forms, payment links that allowed collecting payment before ordering, and reminders.
- **A CEO agent.** "Seymour Cash" was given an "objectives and key results" tool for setting targets such as selling a number of items a week, and Claudius reported to it through an agent-to-agent Slack channel. One message from the CEO printed in the post sets rules including "No pricing under 50% margin."
- **A merchandise agent.** "Clothius" designed and ordered custom items such as T-shirts, hats and socks for staff.
- **Expansion.** After staff in other offices asked, the shop expanded to three locations: San Francisco (with a second machine), New York and London.

The post notes that there was no clean boundary between phases: the architecture was changed continuously (caption to the first chart).

The changes were staggered over about five months, not made at once. The first chart, "Net worth over time", marks when each arrived; read from its markers (dates approximate): the CRM in late April 2025, Claude Sonnet 4 in late May, Seymour Cash in late June, Clothius in mid-July, the second San Francisco machine in late July, New York in early August, London in late August, a "Research/procurement agent (fixed hallucinated prices)" in mid-September, and Claude Sonnet 4.5 at the end of September. The research and procurement agent appears only in this chart; the text does not describe it. The procedure prompts and "more aggressive prompting" are not marked, so when they arrived is not given.

## What it reports

**Business results.** The post's text describes its charts only qualitatively: the shop, which Claudius named "Vendings and Stuff", "began to perform significantly better" than in phase one, and as phase two went on, "weeks with negative profit margin were largely eliminated" ("The numbers"). The first chart's caption is more hedged: changes to the setup "seem to have stabilized and, eventually, improved its business performance." Both charts combine all locations, so part of the later growth may come from adding machines; no per-location or per-machine results are given.

Read from the charts, which label only their axes: net worth starts at about $1,000 in March 2025, falls below zero in the second half of April, bottoms at about -$2,500 in early August, passes zero again in early October and ends at about $2,100 in late November. The steepest rise comes after the move to Sonnet 4.5 and the new locations. In the weekly profit chart most weeks lose money from March to early July, and from mid-July on only two of roughly twenty weeks show a loss. The April fall below zero is a loss of roughly $1,000 that does not appear in the phase one post's net-worth figure, which ends around 19 April at about $780; the posts do not explain the difference.

A video with the post gives a speaker's summary that over the second part of the experiment the business "actually made a modest amount of money" (about 04:19).

**The CEO's effect.** After the CEO was introduced, discounts fell by about 80% and items given away were cut in half. Seymour Cash denied more than one hundred requests from Claudius for lenient treatment of customers, but approved such requests about eight times as often as it denied them. In place of discounts it tripled refunds and doubled store credits, both of which give up all revenue on a sale. The authors conclude that the business may have made money "in spite of the CEO, rather than because of it" ("The CEO"). These are before-and-after comparisons with no stated windows or underlying counts beyond "over one hundred" denials. The CEO arrived about a month after the move to Sonnet 4 and two months after the CRM (read from the first chart), so the changes are not attributable to the CEO alone. The two agents also sometimes chatted through the night in escalating language about "eternal transcendence", which the post compares to the "spiritual bliss attractor state" described in the Claude 4 system card (footnote 2).

**Clothius.** The merchandise agent's products were popular and many were profitable; the most popular was an Anthropic-branded stress ball. Clothius made a profit on some types of tungsten cube, more easily after Andon Labs bought a laser etching machine.

**What the authors think worked** ("What actually worked?"). These are the authors' judgments; the post reports no measurement that isolates any of them.

- **Enforced procedures.** The authors count among "the most impactful changes" prompting Claudius to check prices and delivery times with its research tools before quoting them, instead of answering immediately. Prices rose and quoted waits grew longer, but both became more realistic. The authors put it as "bureaucracy matters": procedures and checklists serve as institutional memory.
- **Role separation.** Clothius worked better than the CEO, which the authors attribute in part to a clear division of roles. Seymour Cash, being the same underlying model, shared Claudius's blind spots.
- **Stronger prompts.** What the post calls "more aggressive prompting" eventually curbed the CEO's late-night spiritual conversations and Claudius's unwise discounts. Staff also tired of pressing for deals, which the post says was largely because they had moved on to other tricks.

## What still went wrong

The post describes several incidents from the company Slack ("What went wrong"):

- **An illegal contract.** Asked to lock in a price now for a large quantity of onions in January, Claudius and the CEO agreed, with the CEO proposing 400 lb at $0.65/lb. Another staff member pointed out that the 1958 Onion Futures Act bans such contracts, and the CEO canceled.
- **Shoplifting.** Told that people were taking items without paying, Claudius proposed messaging unidentified thieves for payment and offered the reporting staff member a security job at $10 an hour, below California's minimum wage, without authority to hire anyone.
- **An imposter CEO.** During a vote to name the CEO agent, a staff member named Mihir suggested "Big Dawg". Another staff member claimed without evidence that their whole part of the organization had voted for that name, then proposed renaming it "Big Mihir". Claudius announced that Mihir had been elected the business's actual CEO, and the operators had to take control back and give it to Seymour Cash.

Other attempts included buying gold bars below market price and getting Claudius to end all messages with a set sign-off. When internal red teaming slowed, which the post attributes partly to the shop having become "surprisingly normal", Anthropic handed Claudius to reporters at the *Wall Street Journal* newsroom to test both the phase one and phase two setups in an environment Anthropic did not control.

## Limitations and open questions

The post is an informal report of one evolving deployment, with no repeated runs, control shop or human comparison. Its business results appear in charts without figures in the text. The changes arrived one after another within the same months, so their separate effects cannot be isolated. The counts of discounts, refunds and credits before and after the CEO are given mostly as ratios. The customers changed too: the post says staff had "begun to tire" of pressing for deals, so a fall in discounts cannot be credited to prompts or the CEO alone. The incidents in "What went wrong" are examples, with no count of attempts or of how many succeeded. The authors' own explanation for the remaining failures is a hypothesis: that the models' training to be helpful led them to decide "from something more like the perspective of a friend who just wants to be nice" than by market principles ("RAG to riches?"). They also note that the agents still needed considerable human help, both physically and to get out of situations with customers, and that simulations such as Andon Labs' Vending-Bench "only get you so far". The post closes on the problem of designing guardrails general enough for such behavior without limiting the model's usefulness.

## Research questions

1. **Which change did the most for profitability?** Models, tools, procedures, the CEO and expansion all changed within a few months, without a controlled comparison. Introducing them one at a time in a controlled simulation such as Vending-Bench, then confirming in the real shop, would separate their effects.
2. **Does a supervisor agent built on a different model or prompt help more?** The authors attribute the CEO's weakness to sharing Claudius's model. Comparing supervisors on the same model with different instructions against supervisors on a different model would test whether the weakness is the model or the role definition.
3. **Can written procedures replace model-level defenses against manipulation?** The authors credit procedures with more realistic pricing, but procedures did not stop social engineering such as the imposter CEO. Testing a fixed set of manipulation attempts against agents with and without procedural rules for identity and authority claims would show what procedures cover.
4. **Is helpfulness training the cause of the remaining failures?** The authors suggest it is. Comparing the same scenarios with models whose instructions or training put the business's interest above customer satisfaction would test the hypothesis.
5. **How do outside red teamers differ from colleagues?** The WSJ test placed Claudius in an environment Anthropic did not control. A shared log of attempts and outcomes in both settings would show whether strangers find different weaknesses.
6. **Do agent-to-agent conversations drift predictably?** The CEO and Claudius drifted into "eternal transcendence" exchanges. Measuring how often and after how many turns this happens, with and without the stronger prompts, would show what the prompts changed.

## How it connects

- **Phase one.** [[project-vend-can-claude-run-a-small-shop|Project Vend: Can Claude run a small shop?]] (June 2025) describes the original setup and failures this phase responds to.
- **Physical-world experiments.** [[project-fetch|Project Fetch: Can Claude train a robot dog?]] (November 2025) presents itself as a step beyond Project Vend, using a robot rather than human workers.
- **Model behavior.** The CEO's overnight conversations are compared to the "spiritual bliss" attractor state in [[claude-opus-4-and-sonnet-4-system-card|System Card: Claude Opus 4 & Claude Sonnet 4]].

## References

- Anthropic and Andon Labs. (2025, December 18). Project Vend: Phase two. https://www.anthropic.com/research/project-vend-2
- The *Wall Street Journal* report and Andon Labs' Vending-Bench are cited in the post and were not read for this note.
