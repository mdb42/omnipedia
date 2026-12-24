---
title: Working with AI: interviews with 58 enterprise customers
summary: Anthropic's Economics team reports 66 interviews at 58 US companies that buy Claude, chosen for variety rather than representativeness, and finds that interviewees describe most AI value as added output rather than cost cuts, very few AI-driven layoffs but reduced hiring at about two thirds of companies and cuts to offshore contractors at nine, bottlenecks mostly inside the organization (reviewing AI output, staff resistance), and higher value where companies broadened roles, moved staff to bottleneck tasks and opened data to employees; value and organizational change were coded by an unnamed automated coder from interviewees' own accounts.
tags: economics, enterprise adoption, interviews, labor market, organizational change, qualitative research
parent: anthropic-research
date: 2026-11-23
authors: Nathan Wilmers, Maxim Massenkoff, Peter McCrory (Anthropic)
source: https://www.anthropic.com/research/working-with-ai
---

"Working with AI" (23 November 2026), by Nathan Wilmers, Maxim Massenkoff and Peter McCrory, reports 66 video interviews with people at 58 US companies that are Anthropic customers, selected for range across industry, size and AI use rather than as a representative sample. Interviewees described most AI applications as adding output rather than cutting costs (55% against 19% of coded applications in Figure 2). People at two companies had seen AI automation fully eliminate a position and cost someone a job; people at five had pushed out employees who would not adopt AI; people at about two thirds of companies reported hiring less because of AI; nine had cut contractors, often offshore. The most common bottlenecks were inside the organization: too much AI output to review, and staff resisting AI. The authors argue that the highest-value deployments reorganized work: broader roles, staff moved to bottleneck tasks, shared data. Value is the interviewees' own account, coded by an unnamed automated coder.

The authors present the study as qualitative: "we present stories and a framework to organize them, with the expectation that follow-up quantitative research can test these ideas further" (introduction). It is the interview evidence that the December 2026 report [[anthropic-economic-index-report-undercurrents|Undercurrents]] cites for reduced hiring and broader roles. This note follows the web page and the 29-page PDF, whose appendix gives the methods (both read 23 December 2026).

## Method and sample

All 66 interviews were face-to-face video calls of 25 to 40 minutes, each interviewee interviewed once, under an open-ended protocol about use cases, barriers and organizational implications (PDF appendix, p. 26). Interviewees were executives, managers and individual contributors. Companies were solicited for variety (software and other firms, large and small, startups and established, heavier and lighter users), "Only a subset of the companies we contacted agreed to participate," and the appendix states that "the patterns in our interviews may not track patterns of AI adoption in the broader economy." Against AI-adopting firms in the Census Business Trends and Outlook Survey, the sample is larger, skews toward software and finance and underrepresents retail and transportation. Interviews were anonymous; names in the report are pseudonyms. The report does not give the number of companies contacted.

Use cases, value, organizational change, bottlenecks and software were classified from the transcripts by "an automated coder" (captions of Figures 1 to 4; appendix). The report does not name the coder, print its prompts or report any check of its labels against human coding. The value scale runs from "no value or net negative" to "a large economic effect on the company," and the report states that these assessments "are primarily qualitative descriptions on the part of interviewees, not typically based on A/B tests or other quantitative assessments" (text before Figure 1). Organizational change was coded from 0 (only the user's own work changed) to 100 (roles or functions merged or cut).

## What the interviews report

### Value

Figure 1 plots nearly 300 applications (a use case in a company) by self-reported value and coded organizational change; the authors read it as showing that light-touch applications such as ad hoc analysis were often rated low value and that higher-value deployments "tend to require changes to processes" or roles. Footnote 1 cautions that the same use case can carry different value and change in different companies.

Figure 2 gives the coded type of value for applications whose benefit was specified: more output 55% (increased quality 14%, accelerated existing work 11%, new internal tools 10%, more of existing work 8%, new products 8%, backlog cleared 4%), costs cut 19% (reduced hiring 11%, contractors cut 6%, layoffs 2%), kept by employees 7% ("higher-amenity work" 6%, downtime 1%), and no value 19% (piloting or unclear 8%, bottlenecked 6%, lost to review 5%) (values printed in the PDF's Figure 2, p. 8). The text after the figure describes the employee share as "one-tenth" of the use cases; the figure prints 7%.

### Employment

- People at five companies described pushing out employees who would not adopt AI, and at two had seen automation fully eliminate a position and lead to a job loss; ten companies reported hiring more because of AI, mainly into implementation and IT roles ("Top-down automation").
- People at two thirds of companies reported reduced hiring because of AI. A third of these declines came from not backfilling roles; most came from forgoing hiring the business would otherwise have needed to grow.
- Nine companies described cutting contracted developers, customer service, legal counsel and back-office functions, many already offshore. The summary calls this "an early warning of job disruption in the international business services industry," a judgment the authors draw from these accounts.
- Six startups that gave an estimate said they would need on average four times as many employees without AI.

### Software built with AI

Interviewees described 100 pieces of software in enough detail to categorize: 80% automated manual work and 20% replaced existing software, often bought from vendors ("How are businesses adapting to AI?"). Figure 3 then summarizes 140 pieces of software by purpose and the author's role, showing product features and infrastructure built by technical staff and internal apps and dashboards by nontechnical staff; the report does not explain the difference between the two counts. Several accounts describe homegrown tools whose maintenance cost offset their savings.

### Bottlenecks

Figure 4 counts bottlenecks mentioned across the interviews (its unit is not labeled): too much output for people to check (49), staff resisting AI use (43), required expert review and testing (42), staff lacking AI skills (26) and inability to show a payoff (22) lead, while customers wary of AI (13) and regulation (4) are rare. The authors conclude that "The bulk of bottlenecks appear to emerge from the process of adopting AI within the organization itself."

### Three strategies

The report organizes the accounts into three approaches:

- **Top-down automation** of a workflow, which it links to the hiring and contractor cuts, to employee monitoring (which it says appeared compliant with Anthropic's Usage Policy on disclosure and human review, and "did not always involve Claude"), to resistance from experts asked to build systems that could replace them, and to brittle vendor systems overtaken by newer models.
- **Bottom-up experimentation**, in which tools are distributed and individuals, often nontechnical experts, build their own applications; the report finds value but also uneven adoption, maintenance costs and work pushed onto colleagues, and compares it to Paul David's account of factories that installed electric motors without redesigning the plant.
- **Reorganizing around AI**: broadening roles so one person or a small team owns a whole workflow, redeploying staff toward tasks AI does not yet do (review, customer contact, decisions), and building shared data and infrastructure for nontechnical builders. The authors present this as the approach of companies with the highest-value applications.

## The conclusions as the authors state them

The authors argue that employers who redeploy employees and broaden roles "may be best placed to take advantage of these intelligence gains without displacing employees," that sharing gains with workers may motivate them to help redesign workflows, and that model developers "like Anthropic must support these practices by offering training and help to business customers." They add: "None of this is a guarantee against AI-induced job loss, and it will not replace a strong policy response in the event of substantial technological disruption."

## Limitations and open questions

- **Selection.** The companies are Anthropic customers, selected for variety, from those who agreed to take part. Companies with poor experiences, or that stopped using Claude, may be underrepresented; the report does not discuss this direction of bias.
- **Self-report and coding.** Value is the interviewee's account, and the frequencies in Figures 2 to 4 come from an automated coder whose model, prompt and validation are not reported. Several counts (people at two thirds of companies reporting less hiring) are counts of interviewees' statements, not measured hiring.
- **Association, not effect.** The link between organizational change and value is a pattern across applications described by interviewees; the authors offer several explanations (structural change required for success, success prompting change, success forcing change) and do not separate them.
- **Interest.** Anthropic's researchers interviewed Anthropic's customers about Anthropic's product; the report's recommendations include more support from model developers. The report states these facts about its sample and does not describe how interviews were introduced to customers.

## Research questions

1. **Do the hiring accounts show up in payroll data?** Matching the reported hiring slowdowns to firm employment records, or to the Census survey the appendix uses as a benchmark, would test the most consequential claim.
2. **How reliable is the automated coding?** Two people coding a sample of transcripts independently, with agreement reported against the coder, would show whether the value and change scales are stable.
3. **Is value caused by reorganization?** Following firms before and after a reorganization, with output measures, would distinguish the authors' three explanations.
4. **Are offshore contractors the first to be displaced?** Trade data on business-services imports, or employment in the outsourcing countries, would test the authors' early warning.

## How it connects

- [[anthropic-economic-index-report-undercurrents|Undercurrents]] (December 2026) cites this report for reduced hiring, broader roles and the vulnerability of modular, outsourceable work.
- Earlier interview studies by Anthropic: [[introducing-anthropic-interviewer]] (professionals on working with AI) and [[how-ai-is-transforming-work-at-anthropic]] (Anthropic's own staff). [[how-employment-is-changing-at-anthropic]] concerns Anthropic's own hiring.
- Enterprise API use is described quantitatively in [[economic-index-geographic-and-enterprise-adoption]], which the report links for the relation between task complexity and context; the report also links Anthropic's Claude Code study [[how-claude-code-is-used-in-practice]] for nontechnical experts' success rates.
- The remark that review of AI output is the leading bottleneck connects, in this note's reading, to [[how-ai-assistance-impacts-the-formation-of-coding-skills]], which measures how AI assistance affects the skills reviewers need.

## References

- Wilmers, N., Massenkoff, M., and McCrory, P. (2026, November 23). *Working with AI*. Anthropic. https://www.anthropic.com/research/working-with-ai. PDF with appendix (29 pp.): https://assets.claude.com/0cb09418f04d09baf72922e53a3f17383ef838c9.pdf
- David, P. A. (1990). The Dynamo and the Computer: An Historical Perspective on the Modern Productivity Paradox. *American Economic Review*, 80(2), 355–361.
