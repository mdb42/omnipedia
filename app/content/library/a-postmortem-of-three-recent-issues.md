---
title: A Postmortem of Three Claude Infrastructure Bugs (August to September 2025)
summary: Anthropic's September 2025 postmortem attributes reports of degraded Claude responses to three overlapping infrastructure bugs (misrouting of Sonnet 4 requests to long-context servers, a TPU misconfiguration that corrupted token generation, and an approximate top-k miscompilation in XLA:TPU), gives affected shares and dates for each, explains why its evaluations and privacy controls slowed detection, and lists the changes it is making; the affected shares are the company's own figures.
tags: infrastructure, reliability, sampling, TPU, evaluation, transparency, incident report
parent: anthropic-research
date: 2025-09-17
authors: Sam McAllister (Anthropic)
source: https://www.anthropic.com/research/a-postmortem-of-three-recent-issues
---

Anthropic's postmortem of 17 September 2025, written by Sam McAllister, explains user reports of degraded Claude responses in August and early September 2025 as the result of three separate infrastructure bugs. A **routing error**, from 5 August, sent some Claude Sonnet 4 requests to servers configured for the coming one-million-token context window; a load-balancing change on 29 August raised the affected share to 16% of Sonnet 4 requests at the worst hour, and the post estimates that about 30% of Claude Code users active in the period had at least one misrouted message. A **TPU misconfiguration** deployed on 25 August occasionally gave high probability to unlikely tokens (Thai or Chinese characters in English answers, syntax errors in code). A **latent compiler bug** in XLA:TPU's approximate top-k operation, exposed by a rewrite of the sampling code, confirmed for Claude Haiku 3.5. The post states that Anthropic "never reduce[s] model quality due to demand, time of day, or server load"; that is a statement of policy, not something the postmortem measures. It says its evaluations did not detect the degradation and lists changes to evaluation and debugging.

## What the post reports

**Serving.** Claude is served through Anthropic's API, Amazon Bedrock and Google Cloud's Vertex AI, on AWS Trainium, NVIDIA GPUs and Google TPUs, under "strict equivalence standards" across platforms (section "How we serve Claude at scale").

**Bug 1, context window routing.** From 5 August, 0.8% of Sonnet 4 requests went to the wrong server pool; after the 29 August change the share peaked at 16% in the worst hour on 31 August. Routing was "sticky", so a user served once by the wrong pool was likely to stay there. On Bedrock misrouted traffic "peaked at 0.18% of all Sonnet 4 requests from August 12" (the post does not say whether 12 August is the start or the peak); on Vertex AI it was below 0.0004% between 27 August and 16 September. A fix was deployed on 4 September, completed on Anthropic's platform and Vertex AI by 16 September and on Bedrock by 18 September.

**Bug 2, output corruption.** A misconfiguration on the API's TPU servers, deployed 25 August, affected Opus 4.1 and Opus 4 from 25 to 28 August and Sonnet 4 from 25 August to 2 September, and was rolled back on 2 September. Third-party platforms were not affected. Anthropic added tests for unexpected character outputs to its deployment process.

**Bug 3, approximate top-k miscompilation.** The post's deep dive explains the sampling path. Models compute next-token probabilities in bf16, but the TPU's vector processor is fp32-native and the compiler may promote some operations to fp32 (a flag, `xla_allow_excess_precision`, on by default), so two operations meant to agree on the most probable token could disagree. A workaround from December 2024 for a case where the top token was dropped at temperature zero had, the post says, masked a deeper bug in the approximate top-k operation, which "sometimes returned completely wrong results, but only for certain batch sizes and model configurations". The August rewrite removed the workaround and exposed it. The bug was confirmed on Haiku 3.5 (rolled back 4 September) and suspected on Opus 3 (rolled back 12 September); it could not be reproduced on Sonnet 4, which was rolled back anyway. Anthropic switched to exact top-k with more operations in fp32, accepting "the minor efficiency impact", and notes that this "may result in slight differences in the inclusion of tokens near the top-p threshold" (footnote 4).

## Why detection was slow, in the post's account

The post gives three reasons (section "Why detection was difficult"): its benchmarks, safety evaluations and canary deployments "simply didn't capture the degradation users were reporting, in part because Claude often recovers well from isolated mistakes"; privacy and security controls limit when engineers may look at user conversations not submitted as feedback; and the three bugs produced different symptoms on different platforms. It also says it "relied too heavily on noisy evaluations" and did not connect the 29 August spike in complaints to the load-balancing change.

The changes it lists are intentions: evaluations that "more reliably differentiate between working and broken implementations", quality evaluations run continuously on production systems, and faster tools for debugging community feedback "without sacrificing user privacy". It asks users to report problems through `/bug` in Claude Code or the thumbs-down button.

## Evidence and limits

All figures (affected shares, dates, the 30% of Claude Code users) are Anthropic's internal measurements; the post does not say how a request was classified as affected or how the user share was counted. It does not quantify the quality loss on affected requests, for example as a benchmark score on misrouted traffic. The new evaluations are described but not shown.

Two dates in the post disagree or go unexplained. Section 3 says the top-k change was deployed on 25 August, while the timeline figure and the deep dive place the sampling rewrite on 26 August, and the overview says two bugs "arose from deployments on August 25 and 26". A figure caption refers to "the August 11 change" that root-caused the December 2024 workaround, a date the text does not otherwise explain. The page was revised after publication: the Internet Archive capture of 17 September 2025 says the Bedrock fix was "in the process of being rolled out" (the live page gives 18 September) gives the 30% figure without the qualifier "who made requests during this period", and has no acknowledgments section (the author credit appears only on the later page).

The author's stake: the post is the company's account of failures in its own product, written in part to answer users' suspicion that quality was reduced deliberately. This note did not search for outside analyses of the incident.

## Research questions

1. **How large was the degradation per request?** Scoring a fixed benchmark under each faulty configuration (misrouted, corrupted, miscompiled) would turn "degraded responses" into a measured effect.
2. **Which evaluations would have caught each bug?** Replaying the faulty configurations against candidate production evaluations would show which kinds of test are sensitive to small rates of corruption, given that the post says models "recover well from isolated mistakes".
3. **Can user reports be used earlier without reading conversations?** Testing aggregate signals (complaint rates by server pool, rates of unusual characters) against the incident timeline would show how early a privacy-preserving detector could have fired.

## How it connects

- **Serving long contexts.** The routing bug involved servers configured for a one-million-token context; the inference-side cache that long contexts strain is described in [[key-value-cache|The Key-Value Cache]]. This connection is the note's.
- **A later postmortem.** [[claude-code-quality-reports-april-2026|An update on recent Claude Code quality reports]] (April 2026) traces a later round of user reports of worse responses to three product changes in Claude Code rather than to the models or the API.
- **Evaluation practice.** [[challenges-in-evaluating-ai-systems|Challenges in evaluating AI systems]] and [[a-statistical-approach-to-model-evaluations|A statistical approach to model evaluations]] discuss noisy evaluations, the weakness the postmortem names. These connections are the note's.

## References

- McAllister, S. (2025, September 17). A postmortem of three recent issues. Anthropic. https://www.anthropic.com/research/a-postmortem-of-three-recent-issues. Read as fetched 23 December 2026, with the timeline figure read from the page's image; compared with the Internet Archive capture of 17 September 2025, https://web.archive.org/web/20250917213523/https://www.anthropic.com/engineering/a-postmortem-of-three-recent-issues.
