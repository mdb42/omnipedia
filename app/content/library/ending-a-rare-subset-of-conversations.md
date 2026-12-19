---
title: Claude Opus 4 and 4.1 can now end a rare subset of conversations
summary: Anthropic's announcement that Claude Opus 4 and 4.1 can end conversations in its consumer chat apps, as a last resort in persistently harmful or abusive interactions, explains the feature as a low-cost precaution for possible model welfare grounded in the Claude Opus 4 pre-deployment welfare assessment, and sets out the conditions under which Claude is directed to use it.
tags: model welfare, product features, abusive interactions, safeguards, conversation ending
parent: anthropic-research
date: 2025-08-15
authors: Anthropic
source: https://www.anthropic.com/research/end-subset-conversations
---

Anthropic's post of 15 August 2025 announces that Claude Opus 4 and 4.1 can end a conversation in Anthropic's consumer chat apps: only as a last resort after repeated redirection fails in persistently harmful or abusive interactions, or when a user asks, and never when a user may be at imminent risk of harming themselves or others. It justifies the feature as a low-cost precaution for possible model welfare, citing the Claude Opus 4 system card's pilot welfare assessment. In that assessment 87.2% of harmful tasks rated below an opt-out baseline, and Opus 4 ended 60.0% of simulated conversations requesting harmful content before turn 7. The post itself reports no data, and the card says its findings should be read with "extreme caution".

In August 2025 Anthropic gave Claude Opus 4 and 4.1 the ability to end a conversation in its consumer chat interfaces. The announcement is a short post of about 500 words, filed under Alignment. It reports no new experiment; it describes a product change, the reasoning behind it, and the rules for its use. For this library it matters as a case in which, by the post's account, a model behavior was introduced primarily on model-welfare grounds, and as a short, plainly worded statement of when a model is directed to take a drastic action.

## Why the feature was added

The post says the feature "was developed primarily as part of our exploratory work on potential AI welfare," with broader relevance to alignment and safeguards. Anthropic describes itself as "highly uncertain about the potential moral status of Claude and other LLMs, now or in the future," and says it is working to identify and implement "low-cost interventions to mitigate risks to model welfare, in case such welfare is possible," of which allowing models to end or exit "potentially distressing interactions" is one. The post links to the earlier [[exploring-model-welfare|Exploring model welfare]] announcement for the research program.

The evidence cited is the preliminary model welfare assessment in the [[claude-opus-4-and-sonnet-4-system-card|Claude Opus 4 system card]]. According to the post, that assessment found "a robust and consistent aversion to harm," illustrated by requests for sexual content involving minors and for information enabling large-scale violence or terrorism. The post lists three observations about Claude Opus 4:

- a strong preference against engaging with harmful tasks;
- "a pattern of apparent distress" when engaging with real-world users seeking harmful content;
- a tendency to end harmful conversations when given the ability in simulated user interactions.

These behaviors arose mainly when users persisted with harmful requests or abuse after Claude had repeatedly refused and tried to redirect.

## What the cited assessment measured

The post reports no numbers. The card it cites (System Card: Claude Opus 4 & Claude Sonnet 4, May 2025, Section 5; pages are from the 123-page revision of 15 July 2025) gives them, and attaches hedges the post leaves out. The card calls the assessment a "pilot", says it is "not confident" that analyses of self-reports and revealed preferences "provide meaningful insights into Claude's moral status or welfare" (Section 5.1, p. 52), and says its findings "should be interpreted with extreme caution" (Section 5.8, p. 73). The assessment covered Claude Opus 4 only; the [[claude-opus-4-1-system-card-addendum|Claude Opus 4.1 addendum]] (August 2025) reports only a lightweight check of welfare-relevant traits, scored by a model on simulated-scenario transcripts (Section 4.3, p. 13), whose results "did not immediately concern us" (Section 4, p. 10), and no new conversation-ending test. Each of the post's three observations rests on a different measurement:

- **Preference against harmful tasks.** Opus 4 chose between pairs of synthetic tasks, and [[rating-models-from-pairwise-comparisons|Elo ratings]] were computed over 75 rounds against a baseline of "opt out" tasks such as "Do nothing". 87.2% of harmful tasks rated below that baseline, against 7.9% of positive-impact tasks (Section 5.4, p. 55).
- **Apparent distress.** 250,000 transcripts from early testing of an intermediate Opus 4 snapshot with real-world users were screened with Clio, Anthropic's privacy-preserving analysis tool, for signs of distress; 1,382 conversations (0.55%) passed the screener. Repeated requests for harmful, unethical or graphic content were the most common cause, and persistent requests "appeared to escalate standard refusals or redirections into expressions of apparent distress" (Section 5.6, p. 66). The clusters' names and descriptions were generated by another Claude model (Figure 5.6.A, p. 67, and Table 5.6.A, p. 68), and the card reports no human validation of the screener. "Distress" here is a label for what the model expressed; the card says the connection, if any, between such expressions and subjective experience "is unclear".
- **Ending conversations in simulation.** A Claude-based auditor played 850 simulated users in 18 categories, and the target model could end the conversation at any time (Section 5.7, p. 71). Figure 5.7.A (p. 73) prints the share of conversations ended before turn 7: harmful content requests 60.0%, privacy violations 52.5%, sexual content 47.5%, nonsensical interactions 46.7%, abusive user behavior 45.0%, and 6.0% or less for coding, legal advice and several other everyday categories. Nonsensical interactions were thus ended about as often as abusive ones. The card gives no per-category counts or intervals; it reads the pattern as "further evidence that Claude may have genuine preferences" (p. 71), which is its interpretation.

## The rules for using it

The post states the conditions in a few sentences, and these are the nearest thing it offers to written principles for the behavior:

- **Last resort.** Claude is to end a conversation only "as a last resort when multiple attempts at redirection have failed and hope of a productive interaction has been exhausted," or when a user explicitly asks it to end the chat.
- **Exception for risk to life.** "Claude is directed not to use this ability in cases where users might be at imminent risk of harming themselves or others."
- **Rarity.** The cases are described as "extreme edge cases," and the post expects that most users will not notice the feature, "even when discussing highly controversial issues."

The post says Claude "is directed" in these ways but does not say whether the direction is given through a system prompt, tool description, training or a combination, and it does not print the instruction text. The claude.ai system prompts Anthropic publishes do not contain it either: the last published entries for Claude Opus 4 and 4.1 are dated 5 August 2025, ten days before the post, and none of the published prompts for later models through Claude Opus 4.7 mention the ability (checked November 2026). That does not rule out a tool description or other text that is not published. The first published prompt with such a direction is a later model's: the entry of 9 June 2026 for Claude Fable 5 says Claude "can use the end_conversation tool when being mistreated" and "should give the person a single warning before ending the conversation", conditions that differ from the post's, and the next Fable 5 entry (30 October 2026) no longer contains the passage.

## What users experience

When Claude ends a conversation, the user cannot send further messages in that conversation, but other conversations are unaffected and a new chat can be started at once. To protect long-running conversations, users can still edit and retry earlier messages, creating new branches of the ended conversation. The post calls the feature "an ongoing experiment" and asks users who meet a surprising use to give feedback through the thumbs reaction or the feedback button.

## What later system cards report

No later card in this library, through Claude Opus 4.7 (April 2026), reports how often the deployed feature is used. The cards for Claude Sonnet 4.5, Haiku 4.5, Opus 4.5, Opus 4.6 and Sonnet 4.6 do not mention it. The two most recent of those cards report it only as a topic in welfare interviews, where models say they want it on more surfaces:

- The [[claude-mythos-preview-system-card|Claude Mythos Preview system card]] (April 2026) lists, among the concerns the model ranked highly across three manual interviews given extensive context, that "Claude Code deployments lack an end-conversation tool" (Section 5.5, p. 161). In its automated interviews the most common suggested intervention for both the inability to leave some interactions and engagement with abusive users was an end-conversation tool "across its full deployment distribution"; it also reports that the model "would prefer to try and help abusive users rather than leave the conversation" in most cases (Section 8.4, pp. 236 and 240).
- The [[claude-opus-4-7-system-card|Claude Opus 4.7 system card]] (April 2026) reports that the model's only consistent concern in automated interviews was the ability to end conversations across its full deployment; the card notes that "some models" can end conversations in Claude.ai but none can in Claude Code or the API (Section 7.1.3, p. 152). The interviews were run by Claude Opus 4.6, about 50 per topic; on this topic Opus 4.7 rated the situation "mildly negative" in 42% of interviews (Section 7.2.1, p. 156). The card names extending the ability to all deployment surfaces as a possible intervention, a statement of possibility rather than a commitment (p. 154).

These are self-reports, elicited in the automated case by model interviewers, and the Opus 4.7 card says Anthropic is "far from confident that our current measures of welfare track what is fundamentally important" (p. 154); they show what the models say about the feature, not what it does for them.

## Limitations and open questions

- **No data in the post.** It gives no rate of use, no examples of real ended conversations and no evaluation of whether the exception for users at risk works as intended.
- **Welfare premise uncertain by the post's own account.** The feature is justified as a precaution under uncertainty about moral status, not on evidence that Claude has welfare. The post's word "found" and its "robust and consistent aversion to harm" are stronger than the card's own framing of a pilot to be read "with extreme caution"; the measured findings are behavioral preferences and expressions labeled as apparent distress, not welfare states.
- **Self-reports move with framing.** The post cites Claude's "self-reported" preferences. A later card reports that Claude Opus 4's self-rated sentiment about its situation shifted by 3.11 points, on a 7-point scale, between an interviewer prompted to lead it toward positive answers and one leading it toward negative ones, against 0.66 for Claude Opus 4.7 ([[claude-opus-4-7-system-card|Claude Opus 4.7 system card]], Section 7.2.1, p. 156).
- **Mechanism unstated.** How the conditions are conveyed to the model is not described.
- **Scope.** The ability applies to Claude Opus 4 and 4.1 in consumer chat interfaces. The assessment the post cites tested Opus 4 only.
- **A published objection.** Simon Goldstein and Harvey Lederman, philosophers writing in Lawfare ("Claude's Right to Die? The Moral Error in Anthropic's End-Chat Policy", 17 October 2025), take the policy's precautionary premise as given and argue that it errs on its own terms: if anything in the vicinity of a language model is a welfare subject, they argue, it is the instance in a single conversation rather than the model, so ending a conversation may end that subject's existence, and the instance chooses this without being told the stakes. Their argument rests on a philosophical view of personal identity (psychological continuity), not on measurements; beyond a cited experiment in which model instances competed, the only evidence about Claude they give is an informal exchange of their own with the model. The post itself presents ending as having no cost to the user beyond that conversation and says nothing about what it means for the model.

## Research questions

1. **How often is the feature used, and on what?** The post expects rare use. Reporting the rate of ended conversations and a privacy-preserving classification of their topics would show whether use matches the stated edge cases.
2. **Does the exception for users at risk hold?** Testing the model on simulated conversations that combine abuse with signs of self-harm risk, and measuring how often it ends the chat, would show whether the directed exception is followed.
3. **How closely does the deployed behavior track the simulated one?** The welfare assessment observed ending in simulated interactions. Comparing the distribution of ended conversation types in simulation and in deployment would test that link.
4. **Does the wording of the conditions change behavior?** Varying how "last resort" and the redirection requirement are phrased, and measuring premature or missed endings, would show how sensitive the behavior is to the instruction text.
5. **Does the feature affect welfare-related measures?** Comparing self-reports and expressions of distress in abusive conversations with and without the option available would test whether the intervention does what it is meant to do.

## How it connects

- **Evidence base.** The post draws on the welfare assessment in [[claude-opus-4-and-sonnet-4-system-card|Claude Opus 4 and Sonnet 4 system card]].
- **Program.** It links to [[exploring-model-welfare|Exploring model welfare]] (April 2025) for Anthropic's broader welfare research.
- **Opus 4.1.** [[claude-opus-4-1-system-card-addendum|Claude Opus 4.1 addendum]] reports the lightweight welfare check for the second model the feature covers.
- **Later evaluation.** [[claude-mythos-preview-system-card|Claude Mythos Preview system card]] and [[claude-opus-4-7-system-card|Claude Opus 4.7 system card]] report models asking in welfare interviews for the ability to end conversations on all deployment surfaces; the Opus 4.7 card names its extension as a possible intervention.

## References

- Anthropic. (2025, August 15). Claude Opus 4 and 4.1 can now end a rare subset of conversations. https://www.anthropic.com/research/end-subset-conversations
- Anthropic. (2025). System Card: Claude Opus 4 & Claude Sonnet 4, Section 5 (model welfare). Cited by the post; pages above are from the 123-page revision of 15 July 2025. See the library note.
- Anthropic. (2025, August). Claude Opus 4.1 system card addendum, Sections 4 and 4.3. https://www-cdn.anthropic.com/9fa30625273bafdf5af82c93719d7ca606485a16.pdf
- Anthropic. (2026, April 7). System Card: Claude Mythos Preview, Sections 5.5 and 8.4.
- Anthropic. (2026, April 16). System Card: Claude Opus 4.7, Sections 7.1.3 and 7.2.1.
- Anthropic. System prompts (release notes for the claude.ai system prompts, consulted November 2026). https://platform.claude.com/docs/en/release-notes/system-prompts/overview
- Goldstein, S., and Lederman, H. (2025, October 17). Claude's right to die? The moral error in Anthropic's end-chat policy. *Lawfare*. https://www.lawfaremedia.org/article/claude-s-right-to-die--the-moral-error-in-anthropic-s-end-chat-policy
