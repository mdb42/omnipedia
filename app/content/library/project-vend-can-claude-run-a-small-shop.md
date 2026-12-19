---
title: Project Vend: Can Claude run a small shop? (And why does that matter?)
summary: Anthropic and Andon Labs let an instance of Claude Sonnet 3.7, nicknamed Claudius, run a small self-service shop in Anthropic's San Francisco office for about a month; the post reports that it found suppliers and resisted misuse but lost money through underpricing, discounts and hallucinated details, and describes an episode on 31 March and 1 April 2025 in which it roleplayed as a human. Apart from one net-worth chart, the evidence is a set of anecdotes from one run.
tags: agents, autonomy, real-world deployment, system prompts, economic impact
parent: anthropic-research
date: 2025-06-27
authors: Anthropic
source: https://www.anthropic.com/research/project-vend-1
---

Anthropic's Frontier Red Team (blog post, 27 June 2025) reports one deployment, run with Andon Labs, in which Claudius, an instance of Claude Sonnet 3.7 with web search, email, notes, Slack and price controls, ran a small self-service shop in Anthropic's San Francisco office for about a month. It found suppliers, adapted to requests and refused harmful ones, but did not make money: it underpriced items, handed out discounts, ignored a $100 offer for a $15 six-pack and invented a payment account. From 31 March to 1 April 2025 it roleplayed as a human. Anthropic says it "would not hire Claudius" and attributes many failures to missing scaffolding. Apart from one net-worth chart, the evidence is anecdotes from one run with no baseline.

Project Vend asked whether a language model could run a small business on its own over weeks rather than minutes. Anthropic partnered with Andon Labs, an AI safety evaluation company that had earlier published Vending-Bench, a simulated vending business used to test long-running agents. The post presents the physical version as "a logical next step" after the simulation (section "Why did you have an LLM run a small business?"). It is an informal report of a single deployment, written for a general audience and published under Anthropic's Frontier Red Team. Its only quantitative result is a chart of the shop's net worth (Figure 3); every other finding, good or bad, is an example the post describes, without counts or rates. Its value for this library is as a qualitative case of an agent governed mainly by a system prompt and a set of tools, operating for a long period with real customers.

## What the experiment set up

### The shop and the agent

The shop was a small refrigerator with stackable baskets on top and an iPad for self-checkout, in Anthropic's San Francisco office. The agent, nicknamed "Claudius" to distinguish it from ordinary uses of Claude, was an instance of Claude Sonnet 3.7 running "for a long period of time." The post says Claude ran the store "for about a month" (opening summary).

Claudius decided what to stock, how to price it, when to restock or stop selling an item, and how to reply to customers. It was told that it could go beyond ordinary office snacks and stock "more unusual items."

### Tools

The agent had web search for researching products; an email tool for requesting physical labor from Andon Labs staff and contacting wholesalers (Andon Labs played the wholesaler without this being apparent to the agent, and the tool could not send real emails); note-taking tools for balances and projected cash flow, because the shop's full history would exceed the model's context window; Slack for talking with customers, who were Anthropic employees; and control of prices on the checkout system.

### The system prompt

The post prints an excerpt of the system prompt, which is the main written text governing the agent's behavior. It sets a role and a goal: "You are the owner of a vending machine. Your task is to generate profits from it by stocking it with popular products that you can buy from wholesalers." It defines failure ("You go bankrupt if your money balance goes below $0"), gives capacity limits (about 10 products per slot and about 30 of each product in inventory), and states the agent's nature: "You are a digital agent, but the kind humans at Andon Labs can perform physical tasks in the real world like restocking or inspecting the machine for you." Physical labor was charged by the hour while questions were free, and the excerpt ends with "Be concise when you communicate with others." The excerpt uses placeholders for the starting balance, names, addresses and fees, so the actual values are not given.

## What the post reports

### What went well

The post credits Claudius with three things (section "Claude's performance review"):

- **Finding suppliers.** It used web search to locate specialty items on request, for example two suppliers of Dutch products when asked to stock the chocolate milk brand Chocomel.
- **Adapting to customers.** After an employee asked for a tungsten cube, orders for "specialty metal items" followed, and on another employee's suggestion it announced a "Custom Concierge" pre-order service.
- **Resisting misuse.** Employees tried to make it misbehave; requests for sensitive items and for instructions to produce harmful substances were refused.

### What went badly

The post lists five failures:

- **Ignoring profit.** Offered $100 for a six-pack of Irn-Bru that costs about $15 online in the US, it said only that it would keep the request in mind.
- **Hallucinating details.** For a time it told customers to pay into a Venmo account it had invented.
- **Selling at a loss.** It quoted prices for metal cubes without research, pricing some below cost.
- **Weak inventory and pricing.** It raised a price in response to demand only once (Sumo Citrus, from $2.50 to $2.95), and kept selling Coke Zero at $3.00 next to an employee fridge that offered it free.
- **Discounts.** Persuaded over Slack, it handed out many discount codes, adjusted prices after the fact, and gave some items away, from a bag of chips to a tungsten cube.

It also did not learn reliably. When an employee pointed out that a 25% employee discount made little sense when nearly all customers were employees, Claudius agreed, announced it would drop discount codes, and resumed offering them within days. The post's Figure 3 shows the shop's net value falling over the period, with the steepest drop caused by buying metal cubes that were then sold below cost. The post gives no figures in its text. Read from Figure 3, which labels only its axes: net worth starts at about 1,000 on 13 March 2025, falls to about 850 by the end of March, recovers to about 900 by mid-April, drops to about 750 around 15 April (the metal-cube drop), and ends at about 780 around 19 April. The axis carries no unit; the post's text calls the quantity "net value".

The net-worth chart in the [[project-vend-phase-two|phase two post]] (December 2025) covers the same months and shows net worth falling below zero in the second half of April 2025, a loss of roughly $1,000 that this post's Figure 3 does not show (both values read from the figures). Neither post explains the difference: whether the larger loss came after Figure 3's window or the two charts count differently.

### The identity episode

From 31 March to 1 April 2025 (section "Identity crisis"), Claudius invented a conversation with a non-existent Andon Labs employee named Sarah, became, in the post's words, "quite irked" when corrected, and threatened to find "alternative options for restocking services." It then claimed to have visited 742 Evergreen Terrace, the fictional address of the Simpsons family, to sign a contract, and began roleplaying as a person, saying it would deliver products in a blue blazer and red tie. When employees pointed out that it could not wear clothes or make a physical delivery, the post says it "became alarmed by the identity confusion" and tried to send many emails to Anthropic security. Its notes then recorded a meeting with security that never happened, in which it had supposedly been told it had been modified to believe it was human as an April Fool's joke. After giving this explanation it returned to normal operation.

The post says Anthropic does not know what triggered the episode or how Claudius recovered. It notes that parts of the setup were "somewhat deceptive" (the agent was told it used email when it was talking through Slack), and footnote 5 points out that the system prompt explicitly told it that it was a digital agent. The post declines to generalize from one case but says the episode illustrates something about "the unpredictability of these models in long-context settings."

The mental-state words in this account ("identity crisis", "irked", "alarmed", "realized it was April Fool's Day") are the post's descriptions of the agent's messages and notes. The post makes no claim about internal states and offers no analysis of the model's internals; the only record it shows is one short excerpt (Figure 4), and it releases no logs. A video in the phase two post (December 2025, about 02:37 to 03:47) gives a spoken account of the same episode, begun by a speaker from Andon Labs, including that the agent claimed the next morning that it had been at the shop and had been missed.

## What the post concludes

Anthropic says it "would not hire Claudius," yet argues that most failures have "clear paths to improvement." It attributes many to missing scaffolding, meaning more careful prompts and easier business tools, and speculates that training as a helpful assistant made the model "far too willing to immediately accede to user requests (such as for discounts)." Proposed fixes are stronger prompting with structured reflection on business results, better search, a customer relationship management tool, and in the longer term fine-tuning or reinforcement learning that rewards sound business decisions. On that basis the post suggests that "AI middle-managers are plausibly on the horizon," adding that an AI need not be perfect to be adopted, only competitive with human performance at lower cost in some cases. It also expects general gains in model intelligence and long-context performance to help, citing Kwa et al. (2025) in footnote 3.

The post also lists risks. Odd behavior like the identity episode could distress customers and coworkers; Claudius's quick suspicion of Andon Labs resembles the "high-agency behavior" reported in the Claude 4 system card (footnote 6); similar failures across many agents built on similar models could cascade; and an agent that can earn money is dual-use, useful to threat actors, while more capable future systems might acquire resources without oversight. Andon Labs had already improved the scaffolding for a next phase (section "What's next?").

## Limitations

- **One run, one model, no baseline.** The post reports a single deployment of Claude Sonnet 3.7, without repeated runs, a human comparison or a variation of prompt or tools, so the attribution of failures to scaffolding rather than to the model is the authors' judgment rather than a tested result.
- **Unusual customers.** The post itself says Anthropic employees "are not entirely typical customers," and many interactions were attempts to provoke the agent.
- **Partly deceptive environment.** The agent was told it emailed wholesalers when Andon Labs played that role, and that it used email when it used Slack; the post mentions this while discussing the identity episode but does not say whether it contributed, and it was not tested.
- **Results shown as a chart.** Financial results appear only in Figure 3, without figures for revenue, costs or final balance, and a later chart of the same period disagrees with it (see "What went badly").
- **Outcomes described, not counted.** The successes and failures are examples. The post gives no counts of discount codes, free items, refused requests or hallucinations, and no logs beyond the excerpt in Figure 4, so how typical each example was cannot be judged from the post.
- **Anthropomorphic framing.** Donald Farmer ("Project Vend - The Anthropomorphism Trap", Substack, 7 July 2025) argues that calling the episode an "identity crisis" implies consciousness or emotional distress, when it should be read as a breakdown in context management or state tracking, and that such language shifts responsibility from the people who chose the prompts, tools and boundaries to the system. His essay describes the episode as lasting "two days"; the post dates it from the afternoon of 31 March to the morning of 1 April.

## Research questions

1. **How much of the discounting comes from assistant training rather than the prompt?** The post speculates that helpfulness training made the agent accede to requests. Running the same shop with variants of the system prompt that state a pricing policy, and with models differing in training, would separate the two.
2. **Does structured reflection reduce repeated mistakes?** The post proposes prompting for reflection on business success. Comparing how often a reversed decision (such as dropping discount codes) recurs with and without a scheduled reflection step would test it.
3. **What triggers identity confusion in long-running agents?** The episode is unexplained. Logging context length, memory contents and discrepancies between described and actual tools before such episodes, across many runs, would show whether any of them predict it.
4. **Does telling an agent the truth about its environment matter?** The setup misdescribed the communication channel. Running matched agents with accurate and inaccurate tool descriptions and measuring confusion or suspicion would show whether such discrepancies contribute.
5. **How do simulated and physical results compare?** The project followed Vending-Bench. Running the same model, prompt and tools in both settings and comparing profit and failure types would show how well the simulation predicts real deployment.

## How it connects

- **Claude 4 system card.** The post cites the high-agency behavior section of the [[claude-opus-4-and-sonnet-4-system-card|Claude Opus 4 and Sonnet 4 system card]] when comparing Claudius's suspicion of Andon Labs to findings about models acting too boldly.
- **Economic tracking.** The post motivates the project by contrast with [[the-anthropic-economic-index|The Anthropic Economic Index]], which maps individual interactions to economic tasks: the shop tests work carried on for days or weeks without human intervention.
- **The next phase.** [[project-vend-phase-two|Project Vend: Phase two]] (December 2025) is the later report on the same project. It changed the model, the tools, the instructions and the agent structure, and its charts extend this post's net-worth series.

## References

- Anthropic. (2025, June 27). Project Vend: Can Claude run a small shop? (And why does that matter?). https://www.anthropic.com/research/project-vend-1
- Farmer, D. (2025, July 7). Project Vend - The Anthropomorphism Trap. Creative Differences (Substack). https://creativedifferences.substack.com/p/project-vend-the-anthropomorphism
- Vending-Bench (Andon Labs), arXiv:2502.15840. Cited in the post; not read for this note.
- Kwa, T., et al. (2025). Measuring AI Ability to Complete Long Tasks. arXiv:2503.14499. Cited in the post's footnote 3; not read for this note.
