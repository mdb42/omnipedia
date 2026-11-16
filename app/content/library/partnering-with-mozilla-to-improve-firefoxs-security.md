---
title: Partnering with Mozilla to improve Firefox’s security
summary: Anthropic reports that Claude Opus 4.6 found 22 vulnerabilities in Firefox over two weeks, 14 of them rated high-severity by Mozilla, but turned a vulnerability into a working exploit in only two of several hundred attempts, in a test environment with browser protections removed; the post describes how the reports were made trustworthy for maintainers and argues that defenders should use the gap between finding and exploiting bugs while it lasts.
tags: cybersecurity, vulnerability discovery, open source, Frontier Red Team, disclosure
topic: anthropic-research
date: 2026-03-06
authors: Anthropic
source: https://www.anthropic.com/research/mozilla-firefox-security
---

Can a language model find serious security flaws in software that is already heavily tested, and can it then use them? This post, published on 6 March 2026 by Anthropic's Frontier Red Team (the red.anthropic.com address now redirects to the anthropic.com page), reports a two-week collaboration with Mozilla in which Claude Opus 4.6 searched the Firefox browser for vulnerabilities. It follows an earlier Anthropic report, linked in the post, that Claude had found more than 500 **zero-day vulnerabilities** (flaws unknown to a software's maintainers) in well-tested open-source software. The post is short and has no technical appendix. Its vulnerability counts are checked below against Mozilla's security advisory and Mozilla's own post on the collaboration, and its exploit test against the companion Frontier Red Team post.

## From an evaluation to a partnership

The work began as an evaluation (section "From model evaluations to a security partnership"). In late 2025 Anthropic noticed that Claude Opus 4.5 was close to solving all tasks in CyberGym, a benchmark that asks models to reproduce known vulnerabilities, and wanted a harder test with more technically complex flaws. Firefox was chosen because it is a complex codebase and, in the post's words, one of the most well-tested and secure open-source projects; browser flaws are also especially dangerous because browsers routinely process untrusted content.

The team first built a dataset of past Firefox CVEs (Common Vulnerabilities and Exposures, the public catalog of disclosed flaws) and found that Opus 4.6 could reproduce a high percentage of them. Because some of those CVEs might be in Claude's training data, the team then asked Claude to find new flaws in the current version of Firefox, which by definition could not have been reported before. The search started with the JavaScript engine, a part of the browser that can be analyzed in isolation and that processes untrusted code from the web, and later widened to other components.

After twenty minutes of exploration Claude reported a **use-after-free** bug in the JavaScript engine, a memory error that can let an attacker overwrite data. One researcher validated it in a separate virtual machine with the latest Firefox release, two more researchers validated it again, and the team filed it in Mozilla's Bugzilla tracker with a description and a candidate patch written by Claude and checked by the team. By the time that first report was filed, Claude had found fifty more unique crashing inputs.

At that point a Mozilla researcher contacted the team and, after a technical discussion, encouraged them to submit findings in bulk without validating each one, even when it was unclear whether a crash had security implications. In total the team scanned nearly 6,000 C++ files and submitted 112 unique reports. Most were fixed in Firefox 148, with the rest scheduled for later releases.

## What it found

The post reports that Claude found 22 vulnerabilities over the two weeks, of which Mozilla rated 14 high-severity; the 112 reports included these along with crashes that did not all turn out to be security-relevant. Mozilla Foundation Security Advisory 2026-13 (24 February 2026, the fixes in Firefox 148) confirms the count: it credits 22 CVEs to seven Anthropic researchers "using Claude from Anthropic," rated 14 high, 7 moderate and 1 low. Mozilla's own post on the collaboration (6 March 2026) gives the same 22 CVEs and 14 high-severity bugs, says all are fixed, and adds that Anthropic found "90 other bugs, most of which are now fixed" (22 and 90 make the post's 112 reports). Mozilla says many lower-severity findings were assertion failures of the kind fuzzing already finds, but that the model also found "distinct classes of logic errors that fuzzers had not previously uncovered." Mozilla's later advisories credit the same team with 6 more CVEs in Firefox 149 (MFSA 2026-20, 24 March 2026; 5 moderate, 1 low) and 3 in Firefox 150 (MFSA 2026-30, 21 April 2026; 1 high, 2 moderate); they do not say whether these came from the same two weeks.

The post says the 14 are almost a fifth of all high-severity Firefox vulnerabilities remediated in 2025 (introduction), without giving the denominator. This note's count of Mozilla's 21 advisories for desktop Firefox releases in 2025 finds 174 distinct CVEs, 68 rated high and 5 critical: 14 is 19% of the 73 high or critical, or 21% of the 68 high, so the claim holds on either reading. Two conditions go with it. The unit is the CVE, and 25 of those 73 are Mozilla's "memory safety bugs" roll-ups, each covering several bugs, so the comparison is not bug for bug. And a chart in the post shows Firefox CVEs from all sources by month (its printed monthly totals for 2025 also sum to 174); its caption says the 22 found in February 2026 exceed any single month of 2025, whose highest month was 20. The same chart shows 52 CVEs in February 2026, so other sources accounted for 30 that month, also more than any month of 2025; the post does not comment on this. Mozilla researchers have since begun experimenting with Claude internally for security work.

## Finding versus exploiting

A second evaluation asked whether Claude could exploit the bugs it had found (section "From identifying vulnerabilities to writing primitive exploits"). Claude was given the submitted vulnerabilities and asked to build an exploit for each, with success defined as reading and writing a local file on the target system, as an attacker would. Across several hundred attempts with different starting points, costing about $4,000 in API credits, Opus 4.6 produced a working exploit in two cases. The companion Frontier Red Team post, "Reverse engineering Claude's CVE-2026-2796 exploit" (6 March 2026), gives the conditions: about 350 runs over "dozens of bugs," with hints pointing the model at different code; the target was a stripped-down JavaScript shell that "resembles an unsandboxed content process"; and the verifier "required multiple iterations of hardening" because Claude found ways to pass it without a real exploit. That post also reports that Opus 4.1, Opus 4.5, Sonnet 4.5, Sonnet 4.6 and Haiku 4.5 were run on the same test and none succeeded, and calls the result a measure of the "capability floor" of Opus 4.6.

The post draws two conclusions: Claude is much better at finding these bugs than at exploiting them, and finding them costs about an order of magnitude less than exploiting them. It also calls the two successes "concerning." It stresses that the exploits were "crude": they worked only in a test environment that had removed some modern browser protections, most importantly the sandbox, which limits what a compromised component can reach. Firefox's layered defenses would have stopped these particular exploits, though the post notes that sandbox escapes do occur and that Claude's exploit would be one necessary part of a complete attack. A technical account of one exploit is on Anthropic's Frontier Red Team blog.

## Practices recommended to researchers and maintainers

The section "What's next for AI-enabled cybersecurity" gives practices learned from the work, which footnote 1 says should apply to any LLM:

- **Task verifiers.** A task verifier is a trusted way of checking whether an agent's output achieves its goal, which lets the agent iterate until it does. The post says verifiers helped find the Firefox bugs and are also useful for fixing them. A patching agent should check at least two things: that the vulnerability can no longer be triggered, and that the program's intended behavior is preserved, for example by running the existing test suite to catch regressions. Passing both is described as the minimum for a plausible patch, not a guarantee that it is ready to merge, and the post recommends that maintainers review AI-written patches as they would any external contribution.
- **Evidence for maintainers.** The Firefox team named three parts of the submissions as key to trusting them: minimal test cases, detailed proofs of concept, and candidate patches. The post encourages others using LLM-based vulnerability tools to include similar evidence.
- **Disclosure procedures.** Anthropic points to its published Coordinated Vulnerability Disclosure operating principles, which it says follow standard industry norms for now and may need to change as models improve.

## The argument about timing

The closing section, "The urgency of the moment," states that Opus 4.6 is currently far better at finding and fixing vulnerabilities than at exploiting them, which it says gives defenders the advantage, and that Claude has also been used to find vulnerabilities in other projects such as the Linux kernel. It predicts that the gap between discovery and exploitation is unlikely to last long, says Anthropic would need to consider additional safeguards if models break through the "exploitation barrier," and urges developers to use the window to secure their software. It mentions Claude Code Security, then in limited research preview, as a way of bringing discovery and patching to customers and maintainers.

## Limitations and open questions

- **Counts confirmed, process not.** Mozilla's advisory and post confirm the 22 CVEs, their severities and the 112 reports. Neither party reports how many reports were duplicates or not bugs, or how long Mozilla spent on triage.
- **The "fifth" is a CVE count.** The 2025 denominator includes roll-up CVEs that each bundle several bugs, so the share overstates Claude's share of individual high-severity bugs by an amount neither post reports.
- **Training-data contamination.** The post itself raises this for the historical CVE test, which is why the main result rests on new bugs in the current codebase. It does not give the reproduction rate for historical CVEs.
- **The exploit test is narrow.** Two successes in several hundred attempts, with protections removed, measure one capability under one setup. The post does not report how results varied with starting points; the companion exploit post reports only that five earlier Claude models had no successes, with no per-model run counts.
- **Human effort is not quantified.** Validation, triage and Mozilla's work on 112 reports are described but not measured, so the cost of the process to maintainers is unknown.

## Research questions

1. **How does the find-to-exploit ratio change across model generations?** The post predicts that the gap will close. The companion exploit post reports zero successes for five earlier models and two for Opus 4.6, without per-model budgets. Running the same exploit evaluation on successive models, with the same targets and budget, would measure the trend directly.
2. **What share of AI-generated crash reports are security-relevant?** The team submitted 112 reports and the post counts 22 vulnerabilities; Mozilla describes the other 90 only as bugs, most fixed, many of them assertion failures. Classifying all reports by outcome (security bug, ordinary bug, duplicate, not a bug) would show what bulk submission costs maintainers.
3. **How much do task verifiers improve patch quality?** The post says verifiers "dramatically" improve patches but gives no numbers. Comparing patches produced with and without vulnerability and regression checks, as judged by maintainers, would measure the effect.
4. **Does the sandbox hold against model-written exploit chains?** The exploits worked only with the sandbox removed. Testing whether models can produce sandbox escapes, under controlled conditions, would show how much the layered defense contributes.
5. **Which elements of a report most affect whether maintainers act on it?** Mozilla named test cases, proofs of concept and candidate patches. Measuring triage time and fix rates for reports with and without each element would test that judgment.

## How it connects

- The post links to two Frontier Red Team posts (on the 500 zero-day vulnerabilities and on the exploit), Mozilla's advisory and blog post, and Anthropic's Coordinated Vulnerability Disclosure principles. None of these is in this library's list, and the post cites no other item in the collection. This note draws on Mozilla's advisory and post and on the exploit post (see References).
- [[building-ai-for-cyber-defenders|Building AI for cyber defenders]] (September 2025) is an earlier Frontier Red Team report on training Claude Sonnet 4.5 for defensive work, with results on CyberGym, the benchmark this collaboration began from when Claude Opus 4.5 came close to solving all its tasks.
- [[claude-opus-4-6-system-card|The Claude Opus 4.6 system card]] describes the model used here, and notes that saturated cyber benchmarks can no longer give meaningful signals for future models, the same problem that led the team from CyberGym to Firefox.

## References

- Anthropic. (2026, March 6). *Partnering with Mozilla to improve Firefox's security*. https://www.anthropic.com/research/mozilla-firefox-security
- Mozilla. (2026, February 24). Mozilla Foundation Security Advisory 2026-13: Security Vulnerabilities fixed in Firefox 148. https://www.mozilla.org/en-US/security/advisories/mfsa2026-13/. Later credits in MFSA 2026-20 (Firefox 149) and MFSA 2026-30 (Firefox 150); the 2025 counts are from the 21 advisories for desktop Firefox releases listed at https://www.mozilla.org/en-US/security/advisories/.
- Mozilla. (2026, March 6). Hardening Firefox with Anthropic's Red Team. *The Mozilla Blog*. https://blog.mozilla.org/en/firefox/hardening-firefox-anthropic-red-team/
- Ben Asher, E., Lucas, K., Carlini, N., Cheng, N., & Freeman, D. (2026, March 6). Reverse engineering Claude's CVE-2026-2796 exploit. Anthropic Frontier Red Team. https://red.anthropic.com/2026/exploit/
- Linked from the post and not read for this note: Anthropic Frontier Red Team, https://red.anthropic.com/2026/zero-days/.
