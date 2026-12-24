---
title: Disrupting a deceptive recruitment operation
summary: A threat intelligence report, published jointly with OpenAI and Meta, in which Anthropic describes a Moscow-registered software company's operation to lure job seekers from low-income countries into Russian military contracts under the promise of noncombat work, its use of Claude as a "back office" (building its recruitment database and a surveillance-capable Android app, drafting recruiter scripts, planning travel, running payroll), the requests Claude refused, and the bans and new detection that followed; the evidence is Anthropic's review of the operation's own records and of Claude activity, which outside parties cannot check.
tags: threat intelligence, misuse, safeguards, human trafficking, influence operations, industry collaboration
parent: anthropic-research
date: 2026-12-15
authors: Anthropic
source: https://www.anthropic.com/news/disrupting-deceptive-recruitment-russia
---

Anthropic's threat intelligence report "Disrupting the use of Claude in a deceptive recruitment operation for Russia's war in Ukraine" (15 December 2026) describes an operation, which Anthropic calls GTG-23003, that recruited job seekers from countries such as Zimbabwe, the Democratic Republic of Congo and Ecuador with offers of noncombat work in Russia, a one-time payment of about $15,000 and about $2,500 a month. Anthropic assesses "with high confidence" that a Moscow-registered software company with at least 52 staff ran it, and found the company to be a front; based on the records it reviewed, recruits were meant to be enlisted as frontline soldiers. Claude served as the operation's "back office": it built and maintained the recruitment database and an Android app that tracked recruits' locations and read their call logs and messages, drafted recruiter scripts, helped plan travel and produced payroll and reports. Claude refused some requests, such as forging a bank statement. In the operation's records, about 190 people entered the pipeline in September 2026, at least 15 reached Russia and one was recorded as enlisted. The report was released with parallel reports by OpenAI and Meta.

The report belongs to Anthropic's series of threat intelligence case studies. It was published on anthropic.com in a web version and a 23-page PDF, with indicators of compromise and a detection rule for the app as downloads. This note summarizes published findings only and leaves out the indicators, domains, travel routes, evasion methods and personal names that the report gives.

## How the operation was found and what it was

Anthropic's automated systems flagged an account in September 2026 for violating the usage policy; the account had been active for about three and a half months. Investigation tied it to at least 12 accounts used by the operation ("Overview of the operation"). The recruitment funnel, as reconstructed in the report, ran from paid social-media job ads in at least nine countries, to an automated chatbot that presented itself as a human recruiter and collected contact and passport details, to human recruitment managers, to an Android app installed outside the official store, and then to travel to Russia with handlers ("Recruitment pipeline and tactics"). A referral bonus of $1,000 per delivered recruit encouraged recruits to recruit others.

The report bases its central claims on the operation's own records, which it says it reviewed: "based on the records we reviewed, the operation never intended to make the one-time payment in full," the company was paid per enlisted candidate, and staff had quotas of 30 leads a day and three recruits delivered a month. It found frequent contact with the Russian military commissariat and the FSB border service through paperwork, but "no evidence that either government entity directs or finances the company" ("Contact with the FSB"). It also attributes to the operation a small network of news sites with pro-Russian "Russia-Africa corridor" narratives and apparently fabricated journalist profiles, which Claude helped build but which it did not see Claude write articles for.

## How Claude was used

The report lists four uses ("How Claude was used in the operation"):

- **Software.** Building and maintaining a self-hosted customer relationship management system that tracked each recruit from first contact to enlistment and scored them on "travel readiness," including a module that checked recruits' identity details against an FSB database.
- **The app.** Developing and maintaining the recruits' Android app, which required permissions for location, camera, microphone, contacts, SMS and call logs; Anthropic's static analysis of the installation file found that operators could track and control the phone. Recruits also signed documents in the app giving the operation power of attorney over a Russian bank account to be opened in their name, from which its fee was drawn.
- **Recruitment and travel.** Drafting recruiter scripts in English, French and Spanish, finding online groups in target regions, helping find transit routes where recruits were less likely to be stopped, and rehearsing cover stories for border agents.
- **Administration.** Payroll sheets for staff paid in cryptocurrency, daily plans, reports and dashboards.

Claude refused to falsify a Zimbabwean bank statement, to produce an exact copy of a Russian tourist voucher and to create fake guarantee letters, and refused to add military content to promotional material it had earlier produced. The report states: "When observed one prompt at a time, most of the operation's activity on Claude would have seemed routine for a small software company. Its purpose became apparent only when we viewed the activity as a whole."

## Response

Anthropic banned the accounts, built detection methods it says have since caught new accounts created by the same actors, shared indicators with other platforms and government authorities, and now treats deceptive recruitment "as its own area of enforcement, with a dedicated policy and review process" ("Mitigations and next steps"). It shared details with the investigative organization INPACT and with international human rights organizations, and states that it "has not directly contacted any individuals targeted by this operation." The report asks readers to remember that "The 'targets' and 'recruits' we discuss are real people who were surveilled and deceived."

## Parallel reports

The release was coordinated with OpenAI and Meta, and the web version includes a section written by Meta about its platforms. OpenAI's own report, read for this note, says its investigation began "after receiving a tip from our peers at Anthropic" and differs in scope and some details:

- It counts "about 50 individuals" and describes use of "over 60 different platforms," including about ten AI tools (Codex, Claude, Grok, Gemma, Qwen, Cursor and others), with Codex and Claude both used to write and review the database and app code.
- It states that much of the back end, "including the bot," appeared to run on Qwen hosted on the company's own servers. Anthropic's report describes the chatbot without naming the model behind it.
- From the operation's records it reports about 70,000 claimed leads but records suggesting the operation "may have only signed about 70 recruits since 2025," and a 0.4% success rate in Zimbabwe; Anthropic's figures (about 190 entering the pipeline, at least 15 arriving and one enlisted) are for September 2026.

Meta's statement in the report describes sign-up bonuses advertised at $10,000 to $18,000 and the removal of the network under its policies on inauthentic behavior and human exploitation. Meta's own transparency page was not readable by this note's script.

## Limitations and open questions

- **Unverifiable evidence.** The findings rest on Anthropic's review of Claude activity and of records the operation kept; neither is public, and the report says it "could not independently confirm" whether some documents were genuine.
- **Partial view.** By the report's own account and OpenAI's, Claude was one of many tools. The report describes what Claude did, not how much the operation depended on it, and OpenAI's count suggests the operation's results were small relative to its effort.
- **Detection lag.** The first account was active for about three and a half months before it was flagged; the report does not say how much of the activity described took place before detection.
- **Interest.** A developer's report on misuse of its own model both describes a safeguard failure and presents the company's response; the parallel reports by OpenAI and Meta come from companies whose products were also used.

## Research questions

1. **Can activity that is benign per request be detected across accounts?** The report's own conclusion is that the purpose appeared only in aggregate; measuring how early an account-graph or organization-level classifier would have flagged this operation, against its false-positive rate on ordinary small software companies, would test the dedicated enforcement process.
2. **Did refusals change the operation's behavior?** Comparing what the actors did after each refusal (other tools, rephrasing) would show whether refusals of the forged documents had any effect.
3. **How consistent are the three companies' accounts?** A joint count of staff, recruits and tools from all three investigations would settle the differences between the reports.

## How it connects

- Earlier threat intelligence in the collection maps banned cyber accounts onto the MITRE ATT&CK framework in [[mapping-ai-enabled-cyber-threats]] (June 2026).
- The influence-operation component connects to the election misuse categories in [[looking-back-on-the-2026-midterms]], whose misuse categories include articles written with Claude for sites presented as independent local outlets; in the recruitment case Claude helped build the sites but was not seen writing their articles. The connection is this note's.
- The theme that harmful projects can be split into requests that each look harmless recurs in the outside testing of election safeguards described in Anthropic's October 2026 midterms post, cited in [[looking-back-on-the-2026-midterms]] (this note's connection).

## References

- Anthropic. (2026, December 15). *Disrupting the use of Claude in a deceptive recruitment operation for Russia's war in Ukraine*. https://www.anthropic.com/news/disrupting-deceptive-recruitment-russia. PDF (23 pp.): https://www.anthropic.com/document/disrupting-deceptive-recruitment-russia
- OpenAI. (2026, December 15). *How OpenAI disrupted a deceptive Russian war recruitment operation*. https://oai.link/disrupting-deceptive-war-recruitment-russia
