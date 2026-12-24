---
title: Looking back on the 2026 midterms
summary: Anthropic reports, from Claude-classified samples of US Claude.ai consumer conversations in October and November 2026, that political conversations rose from about 5.9% in the week before the US midterm elections to about 9.6% on Election Day (election-specific ones from 1.4% to 5.3%), that most election conversations sought information, that requests for help weighing options were far more common for judicial races and ballot measures than for Senate races, that direct requests for a voting choice stayed near 0.2% or below, and that about 0.002% of conversations were flagged as election-integrity violations, with hundreds of accounts banned.
tags: elections, usage data, political bias, misuse, safeguards, privacy-preserving analysis
parent: anthropic-research
date: 2026-12-03
authors: Anthropic
source: https://www.anthropic.com/research/2026-midterms
---

Anthropic's post "Looking back on the 2026 midterms" (3 December 2026) reports how US consumers used Claude.ai around the 3 November 2026 elections, from conversations classified by Claude through Anthropic's privacy-preserving analysis tool. On Election Day about 9.6% of sampled US conversations touched on politics and about 5.3% concerned elections, up from about 5.9% and 1.4% in the week before. About 70% of election conversations in election week sought information. Help weighing the options was requested in about 11% of conversations about Senate races but in 52% about ballot measures, 53% about local offices and 73% about judicial contests. Direct requests to choose a candidate or position rose from about 0.05% to about 0.2% of conversations on Election Day. About 0.002% of conversations were flagged as election-integrity violations, and the post reports banning hundreds of accounts. No validation of the classifiers is reported.

The post closes a cycle of election posts: an April 2026 update on safeguards and an October 2026 post, "Preparing for the 2026 US midterms," which reported a September baseline and described the safeguards. It has no named authors.

## Samples and definitions

The post draws on three random samples of US Claude.ai consumer traffic ("How people used Claude during the midterms"):

- about 1 million conversations a week from 12 October to 8 November;
- 125,000 conversations a day from 31 October to 6 November;
- about 250,000 accounts active between 29 October and 5 November, with up to 40 chats each, used to count people rather than conversations.

Claude classified the conversations; "we looked only at aggregated results, never at the conversations themselves." Conversations are **political** if they touch on politics, government, public policy or social issues; **election** conversations are the subset about elections, voting or how elections are run; **voting** conversations ask for help with where, when or how to vote, or with weighing whom or what to vote for. The post does not name the classifying model, print its prompts or report agreement with human coding. Footnote 1 states that the conversation samples now include Cowork sessions, so the numbers "are not directly comparable" with the October post's, that the account sample covers chats with reliable US location only, and that weekly and daily samples use different time zones and counting rules.

## What the post reports

- **Volume.** Political conversations were about 5.9% in the week before the election and about 9.6% on Election Day; election conversations rose from about 0.8% to about 1.4% over the two weeks before, and to about 5.3% on Election Day. Both returned to roughly their 31 October levels by 6 November.
- **People.** Of US Claude.ai users active from 29 October to 5 November, about 21% had at least one political conversation, about 10% one about elections and about 3.4% one asking for help with voting.
- **Requests.** About 70% of election conversations in election week sought information (results, races, control of Congress). About four in five voting conversations asked for facts or a side-by-side comparison of options.
- **Lower-profile contests.** From 31 October through Election Day, the share of election conversations asking for help weighing the options was about 11% for Senate races, 52% for ballot measures, 53% for local offices and 73% for judicial contests. The figure's caption states that "Requests reflect what people asked for, not how Claude responded."
- **Direct choice.** Requests about whom or what to vote for rose from about 0.05% of conversations in the week before to about 0.2% on Election Day. The October post had put them at about 0.01% in a September sample of 250,000 conversations which, by this post's footnote 1, did not include Cowork.
- **Geography.** Election conversations rose in election week in every state with enough located data; Washington, DC had the highest share, about 5.9%, against about 3.5% nationally for located conversations.

The post reports what users asked. It does not report how Claude answered, whether answers were accurate, or whether they were even-handed.

## Safeguards and misuse

From March 2026, questions about registration, polling places or dates showed a banner linking to TurboVote, a nonpartisan resource from Democracy Works; from October, Claude gave state-specific voting details from Democracy Works in conversation; and on election night and after it showed live results from the Associated Press. The post reports that the safeguards "pointed people to reliable sources" but gives no count of banner displays or of conversations that used the voting details.

About 0.002% of conversations analyzed in the week before the election were flagged as violations of the election-integrity policies; the post notes that this "reflects what people tried to do, not whether they succeeded, and includes attempts Claude refused." It reports banning "hundreds of accounts" for attempted violations related to the midterms, in four categories with, in most cases, "limited reach": articles for websites presented as independent local news but run for campaigns or clients, fabricated news and video scripts for monetized channels (including false claims about voting and results), invented social-media personas to simulate grassroots support, and scripts for undisclosed paid promotion by real people. A dedicated team monitored around Election Day and worked with other companies on activity spanning platforms. The post gives no count of operations, no reach measures and no false-positive rate for the flagging.

## The written principles invoked

The post grounds Claude's behavior on voting choices in its constitution: "By default, Claude's constitution asks it to offer balanced information on contested questions and not to volunteer its own opinions on hot-button issues. We continue to refine how Claude responds to these requests." The misuse categories correspond to the election rules of Anthropic's Usage Policy, which the October post says were clarified in 2026 with new examples. The post does not measure Claude's adherence to either document.

## Limitations and open questions

- **Classifier and frame.** All shares are Claude classifications of consumer Claude.ai traffic, without reported validation; API, Team and Enterprise traffic are outside the sample.
- **Comparability.** Footnote 1 rules out direct comparison with the October baseline; the post's own day-by-day series mixes weekly and daily samples with different counting rules.
- **Behavior not measured.** The finding that people often asked for help weighing options in low-information contests is a measure of demand; the post does not report what Claude said in those conversations.
- **Interest.** The post is the developer's account of its own election safeguards; outside groups that tested the safeguards (named in the October post) are not cited for this cycle.

## Research questions

1. **How did Claude answer requests to weigh options in judicial and ballot-measure contests?** Grading a sample of responses for accuracy and balance, by contest type, would show whether the contests where demand for help is highest are handled as well as Senate races.
2. **How accurate is the political and election classifier?** Human coding of a stratified sample, including the rare voting-choice class, would give error rates for shares as small as 0.05%.
3. **Did the safeguards change what users did?** Comparing follow-up behavior in conversations that showed the TurboVote banner or Democracy Works details with similar conversations that did not would test the claim that they pointed people to reliable sources.
4. **What reach did the banned operations have?** Matching the four abuse categories to platform takedown records would show whether "limited reach" holds.

## How it connects

- Anthropic's 2024 election process, with expert testing, model-generated evaluations and the first TurboVote banner, is described in [[testing-and-mitigating-elections-related-risks]].
- The constitutional language on contested questions is discussed in [[claudes-constitution]]; the measured behavior on political prompts is in [[measuring-political-bias-in-claude]] and in the system cards' political-bias sections ([[claude-haiku-5-5-system-card]], [[claude-sonnet-5-5-system-card]]).
- The privacy-preserving method descends from [[clio-privacy-preserving-insights]], which the post links.
- The finding that users seek help on low-information contests bears on [[how-ai-agents-shape-experts-judgment-calls]], which measures how an agent's lean moves human decisions; the connection is this note's.

## References

- Anthropic. (2026, December 3). *Looking back on the 2026 midterms*. https://www.anthropic.com/research/2026-midterms
- Anthropic. (2026, October 14). *Preparing for the 2026 US midterms*. https://www.anthropic.com/news/2026-us-midterms
