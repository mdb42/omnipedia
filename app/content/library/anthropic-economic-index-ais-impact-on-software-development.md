---
title: Anthropic Economic Index: AI’s impact on software development
summary: An April 2025 Economic Index report comparing 500,000 coding interactions on Claude.ai and on the Claude Code agent; it finds that 79% of Claude Code conversations are classified as automation against 49% on Claude.ai, that web and user-interface work dominates the languages and tasks, and, in a more tentative analysis, that startup work is more common on Claude Code than enterprise work.
tags: economic index, software development, Claude Code, automation, augmentation, Clio, usage data
parent: anthropic-research
date: 2025-04-28
authors: Anthropic
source: https://www.anthropic.com/research/impact-software-development
---

Anthropic's Economic Index report of 28 April 2025 classified 500,000 coding interactions from 6 to 13 April 2025, on Claude.ai (Free and Pro) and on the Claude Code agent, with Clio. On Claude Code, 79% of conversations were classified as automation, against 49% on Claude.ai, with both Feedback Loop (35.8% against 21.3%) and Directive (43.8% against 27.5%) patterns more common. JavaScript and TypeScript (31%) and HTML and CSS (28%) led the languages, and user-interface work was among the top five tasks (12% of conversations). In an analysis the post calls more preliminary, startup work was 32.9% of Claude Code conversations and enterprise work 23.8%. The labels come from an unnamed Claude model, with no human check, interval or second sample.

Does an AI agent that can act on its own change how people delegate work, compared with a chat interface? Anthropic's Economic Index report of 28 April 2025, "AI’s impact on software development", asks this for coding, the use that the first [[the-anthropic-economic-index|Anthropic Economic Index]] report found to be far more common on Claude than the share of computer-related jobs in the US workforce would predict. The post compares conversations on Claude.ai, the chat product, with sessions on Claude Code, then described as Anthropic's new specialist coding agent that can carry out chains of tasks with digital tools. The post suggests that software development "might be a leading indicator" for how other occupations might change as more capable models are rolled out, while noting that lessons from software may not carry over directly ("Looking ahead").

## What the post does

### Data

The analysis covers 500,000 interactions, called "coding-related" in the introduction and "total Claude interactions" in the method section. The initial sample was split evenly between the two products and the Claude.ai half was then filtered for coding (section "How we analyzed conversations"; footnote 1); the post does not say whether the 500,000 is counted before or after that filter. The footnote gives the details:

- all conversations are from 6 to 13 April 2025;
- Claude.ai conversations are from Free and Pro accounts only, with a Claude-based filter applied to select coding conversations;
- Claude Code sessions are only those running on Anthropic's own API, not on third-party cloud providers;
- results are renormalized so that the two products are weighted equally where the post combines them.

### Method

Conversations were analyzed with Clio ([[clio-privacy-preserving-insights|Clio: A system for privacy-preserving insights into real-world AI use]]), Anthropic's tool for producing aggregated, anonymized descriptions of conversations. Clio assigned each conversation a topic (for example "UI/UX component development"), a programming language, a project type, and an interaction pattern. The classifier is a Claude model (the limitations say "Claude opted for" the "Could Not Classify" label), but the post does not name the model version, give the classification prompts, or report any check of the labels against human coding. It reports no intervals or repeated samples; all figures come from one week of data.

The interaction patterns follow the earlier Economic Index framework. **Automation** means the AI directly performs the task; **augmentation** means the AI collaborates with the user. Each splits into subtypes, defined in the caption to the post's first figure:

- **Directive** (automation): complete delegation with minimal interaction.
- **Feedback Loop** (automation): task completion guided by feedback from the environment, for example the user pasting error messages back to Claude.
- **Task Iteration** (augmentation): collaborative refinement.
- **Learning** (augmentation): the user acquiring knowledge or understanding.
- **Validation** (augmentation): checking and improving the user's work.

## What it finds

### Automation is more common on the agent

On Claude Code, 79% of conversations were classified as automation and 21% as augmentation; on Claude.ai, 49% were automation (key findings, item 1; "How do developers interact with Claude?"). Within automation, Feedback Loop conversations were 35.8% on Claude Code against 21.3% on Claude.ai, and Directive conversations 43.8% against 27.5%. Every augmentation pattern, including Learning, was substantially lower on Claude Code (same section). The post's first figure ("Distribution of Automative and Augmentative Behaviors") prints the augmentation subtypes: Learning 25.7% on Claude.ai against 6.9% on Claude Code, Task Iteration 21.1% against 12.7%, and Validation 4.4% on Claude.ai, with the Claude Code Validation bar unlabeled. The two automation subtypes (Directive and Feedback Loop) sum to 48.8% on Claude.ai and 79.6% on Claude Code (this note's arithmetic), which the text rounds to 49% and 79%. These are shares of conversations as classified by the model, not measures of how much work was automated.

The post qualifies the result in two ways. Feedback Loop interactions still involve a person, even if only to paste errors, so humans are "still very often involved" within automation; the post says it is not certain this will persist as agents need less input (same section). Its limitations add that the line between automation and augmentation "becomes increasingly blurred" with agentic tools and that the framework will probably need extending ("Limitations").

An appendix compares software and non-software conversations on Claude.ai alone. Software work is more automative (48.8% automation against 41.7% for non-software), driven by an increase in Feedback Loops (21.3% against 3.0%, given as "+18.3%", a difference in percentage points) that offsets a decrease in Directive behavior (27.5% against 38.7%, "-11.2%"), as printed in the appendix table ("Software vs. Non-Software Collaboration Patterns"); the post reads this as coding requiring a lot of human review and iteration compared with non-coding tasks ("Appendix").

### What developers build

Across both products (equally weighted), JavaScript and TypeScript together accounted for 31% of queries and HTML and CSS another 28%; Python was 14% and SQL 6% ("What are developers building with Claude?"). The post notes that Python and SQL probably include much data analysis as well as back-end work, and that HTML figures on Claude.ai are likely slightly inflated because Artifacts use HTML (footnote 2). Among tasks, "UI/UX Component Development" accounted for 12% and "Web & Mobile App Development" for 8% of conversations, both among the top five. The post speculates that jobs centered on simple applications and interfaces "might face earlier disruption" if "vibe coding" (describing the desired outcome in natural language and letting the AI handle implementation) becomes mainstream.

### Who uses it, a more tentative analysis

The post labels its project-type analysis "more preliminary" than the rest, because it relies on inferences from incomplete context ("Who is using Claude for coding?"). In that section, startup work accounted for 32.9% of Claude Code conversations, described as "nearly 20% higher than their Claude.ai usage", and enterprise work for 23.8% of Claude Code conversations, slightly below its 25.9% share on Claude.ai. The post's figure ("Types of Projects in Claude.ai and Claude Code") prints startup work at 13.1% on Claude.ai, so the "nearly 20%" is a gap of 19.8 percentage points, not a relative increase (this note's arithmetic). The same figure prints personal projects at 36.0% on Claude Code and 30.2% on Claude.ai, the largest category on both. The post says students, academics, personal projects and tutorial or learning uses together made up half of interactions across both products; from the figure's labels these four categories sum to 59.2% on Claude.ai and 39.3% on Claude Code (this note's arithmetic).

The key-findings list at the top of the post gives the startup and enterprise figures differently, as 33% of Claude Code conversations serving startup work against "only 13%" for enterprise-relevant applications. The post does not explain the 13%. No enterprise value in the figure is near 13%; the figure's only value near it is the 13.1% startup share on Claude.ai. This note reads the key-findings sentence as most likely a mislabeling of that number, but the post itself does not say so; the body text and figure (23.8% enterprise on Claude Code) are the fuller account. Footnote 3 adds that enterprise use of Claude.ai is likely undercounted, because Team and Enterprise plans were excluded. The Claude Code sample also excludes sessions run through third-party cloud providers (footnote 1); the post does not discuss whether that exclusion affects the enterprise share. The headline that startups are "the main early adopters" rests on the shares of sampled conversations that the model labeled with each project type: it describes the composition of use within each product, not the share of startups or enterprises that use it.

## Limitations stated by the post

The "Limitations" section lists:

- only Claude.ai (Free and Pro) and Claude Code were analyzed, not Team, Enterprise or API use;
- the automation and augmentation boundary blurs for agentic tools;
- project-type labels were educated guesses; a "Could Not Classify" option was chosen for 5% of Claude.ai and 2% of Claude Code conversations, which were excluded before renormalizing;
- the users are likely early adopters;
- privacy limits confined the data to a specific retention window (the conversations are from 6 to 13 April 2025), which may miss cycles such as sprints and releases;
- developers use other tools, so the view is partial;
- the study covers what is delegated, not how outputs are used, the quality of the resulting code, or productivity.

## Research questions

1. **Does the Feedback Loop share fall as agents improve?** The post asks this itself. Repeating the same classification on Claude Code sessions from later model generations would show whether human-in-the-loop automation turns into Directive automation.
2. **How reliable are Clio's interaction-pattern labels for agentic sessions?** The post says the categories blur for agents. Human annotation of a sample of Claude Code sessions, compared with Clio's labels, would measure agreement for each subtype.
3. **Which figure describes enterprise use of Claude Code?** The post gives 13% and 23.8%; its figure prints 23.8% for enterprise on Claude Code and 13.1% for startup work on Claude.ai. A correction or statement from the authors would settle whether the 13% is a mislabel.
4. **Does automation share predict output quality?** The post did not study code quality or productivity. Linking interaction pattern to downstream outcomes, such as whether generated code was kept, would show whether more delegation means more useful work.
5. **Is the web-front-end skew a property of the work or of the users?** The sample is likely early adopters. Comparing language and task distributions with an independent survey of professional developers would separate the two.

## How it connects

- The post builds on [[the-anthropic-economic-index|The Anthropic Economic Index]] (February 2025), which introduced the automation and augmentation framework and the finding of disproportionate computer-related use.
- It uses [[clio-privacy-preserving-insights|Clio]] for all classification, as do [[values-in-the-wild|Values in the Wild]] and [[how-people-use-claude-for-support-advice-and-companionship|How people use Claude for support, advice, and companionship]].
- It cites the education report [[anthropic-education-report-how-university-students-use-claude|Anthropic Education Report: How university students use Claude]] for the parallel finding that Computer Science students show highly disproportionate use.
- **Later reports in the series.** [[economic-index-geographic-and-enterprise-adoption|The September 2025 Economic Index report]] samples first-party API traffic for the first time and finds 77% of transcripts classified as automation. [[anthropic-economic-index-report-learning-curves|The March 2026 report]] notes that Claude Code now makes up a large share of its sampled API traffic and that its agentic architecture splits coding work into smaller API calls labeled as separate tasks, so later coding shares are not measured the same way as this post's per-session comparison.
- **Later work on outcomes this post did not study.** [[how-ai-is-transforming-work-at-anthropic|How AI is transforming work at Anthropic]] (December 2025) analyzes internal Claude Code transcripts alongside a staff survey, and [[how-ai-assistance-impacts-the-formation-of-coding-skills|How AI Impacts Skill Formation]] (January 2026) is a randomized experiment on learning with an AI assistant. This note connects them; the post predates both.

## References

- Anthropic. (2025, April 28). *Anthropic Economic Index: AI’s impact on software development*. https://www.anthropic.com/research/impact-software-development
