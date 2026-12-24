---
title: Expanding our partnership with GSA to bring Claude to all levels of government
summary: A short Anthropic announcement of 27 October 2026 of a new agreement with the US General Services Administration giving government buyers, including state, local, tribal and territorial governments, a 40% discount on Claude Enterprise, Claude for Government and the Claude API across every purchasing channel, which Anthropic estimates will save the government $1 billion, with adoption figures and agency examples that the post reports without sources and a summary of Claude's federal security authorizations.
tags: Anthropic, government, procurement, FedRAMP, Claude for Government, policy
parent: anthropic-research
date: 2026-10-27
authors: Anthropic
source: https://www.anthropic.com/news/expanding-partnership-gsa
---

This Anthropic announcement of 27 October 2026 reports a new agreement with the US General Services Administration (GSA) that gives government buyers a 40% discount on Claude Enterprise, Claude for Government and the Claude API. The post says that, "for the first time", the discount applies on every product surface, both when agencies buy from Anthropic directly and, "in the coming months", through cloud providers, and that it extends to state, local, tribal and territorial governments. There is no minimum spend; agencies pay for what they use. Anthropic estimates the discounts will "save the government $1 billion", without giving the basis. The post also reports that about 500 US government organizations use Claude, lists seven examples of agency use, and summarizes Claude's FedRAMP and Department of Defense authorizations. It is a commercial announcement by the vendor, and its usage figures and examples are Anthropic's own; none is linked to a source, and only one (a Utah pilot) names the customer.

## What the post reports

- **The agreement.** 40% off the three products, on all purchase routes, for all levels of government, bought through GSA's Multiple Award Schedule at the "OneGov discount". Anthropic also announces a program to help agencies implement Claude, modeled on what it offers private customers, "in the coming weeks".
- **Adoption.** "Approximately 500 US federal, state, and local government organizations now use Claude." Weekly Claude for Government active users are "up about eightfold since February", and usage across federal civilian agencies "has grown about 20-fold in a year". The post gives no base counts, so neither multiple can be turned into a number of users, and it does not say how usage is measured.
- **Examples.** Utah gave Claude Code to 34 developers in 10 state agencies; "80% had a working environment within 30 minutes" and "71% reported saving 20+ hours by the end of the four-week pilot" (the hours are self-reported, by the wording). The other six are unnamed and include a state CIO's team responding to a ransomware attack "in 8 minutes vs. the usual 2-3 days thanks to Claude"; a federal security team that used Claude Mythos to find and patch a vulnerability a human penetration test had missed; a state migration of nearly 900 API methods in two days against a month's estimate; documentation of 12 legacy repositories; and participation by "more than half of the US states" in Anthropic's "SLTT cyber defense program" (state, local, tribal and territorial; a program, not a use of Claude as such). These are reported outcomes from customers, not measurements by Anthropic, and no source is linked.
- **Security authorizations.** Claude for Government, generally available since 30 September 2026, runs "at a FedRAMP High authorization level"; Claude on Amazon Bedrock is authorized for FedRAMP High, with "select models" at DoD IL4 and IL5 in AWS GovCloud; on Google Cloud's Vertex AI, FedRAMP High. Claude Enterprise is "in process" for FedRAMP Moderate through FedRAMP 20x.

## Limitations and open questions

Anthropic sells the products the post describes, and every figure in it is the company's. The $1 billion savings estimate has no stated method, period or baseline. The adoption multiples have no denominators. The examples are selected by the vendor and, apart from Utah, cannot be traced. The post does not link GSA's own announcement or name the earlier arrangement it expands. Anthropic's earlier GSA offer (this connection is the note's), announced on 12 August 2025, offered Claude for Enterprise and Claude for Government to all three branches of the federal government for $1, with support "available for one year"; the 2026 post does not say whether that offer ended or how the 40% discount relates to it.

## Research questions

1. **How was the $1 billion estimate made?** A stated method (expected spend, period, list prices) would let the figure be checked against GSA's own records.
2. **What do the agency outcomes look like with named sources?** Public pilot reports, such as Utah's, would give the conditions and measures behind the self-reported time savings.
3. **How does government use of the cyber capability relate to Anthropic's own cyber evaluations?** The post's Mythos example is one anecdote; the system cards report controlled measurements of the same models' vulnerability-finding (this question is the note's).

## How it connects

- **The model in the security example.** The post names "Claude Mythos" without a version; Anthropic's measurements of Mythos models' cyber capabilities are in [[assessing-claude-mythos-previews-cybersecurity-capabilities|Assessing Claude Mythos Preview's cybersecurity capabilities]] and the system cards such as [[claude-fable-5-2-and-mythos-5-2-system-card]] (this connection is the note's).

## References

- Anthropic. (2026, October 27). Expanding our partnership with GSA to bring Claude to all levels of government. https://www.anthropic.com/news/expanding-partnership-gsa
- Anthropic. (2025, August 12). Offering expanded Claude access across all three branches of the U.S. government. https://www.anthropic.com/news/offering-expanded-claude-access-across-all-three-branches-of-government
- Anthropic. (2026, September 30). Claude for Government is now generally available. https://claude.com/resources/articles/claude-for-government-is-now-generally-available
