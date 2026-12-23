---
title: Voyager: An Open-Ended Embodied Agent with Large Language Models
summary: Wang and colleagues' GPT-4 agent plays Minecraft through code, storing each program a second GPT-4 call judges successful in a skill library keyed by an embedding of its description and retrieving five per prompt. In three runs of 160 iterations it found 63, 58 and 67 distinct items; the paper reports 63, about 3.3 times the best re-implemented baseline; without a curriculum or self-verification, items fell 93% and 73%. Also: retrieval accuracy, the released code, the prompts, untested judge.
tags: agent memory, Voyager, skill library, procedural memory, automatic curriculum, code as action, Minecraft, embodied agents, reading note
date: 2023-05-25
authors: Guanzhi Wang, Yuqi Xie, Yunfan Jiang, Ajay Mandlekar, Chaowei Xiao, Yuke Zhu, Linxi Fan, Anima Anandkumar (NVIDIA, Caltech, UT Austin, Stanford, UW Madison)
source: https://arxiv.org/abs/2305.16291
parent: knowledge-stores-and-memory
---

Wang and colleagues (NVIDIA, Caltech, UT Austin, Stanford and UW Madison; TMLR 2024) built Voyager, which plays Minecraft through programs GPT-4 (`gpt-4-0314`) writes. It stores each program a second GPT-4 call judges successful in a skill library, keyed by its description's embedding, and puts the top five into each prompt. Its three runs of 160 prompting iterations collected 63, 58 and 67 distinct items (Appendix B.4.1); the paper reports 63, about 3.3 times the best re-implemented baseline (Section 3.3). It once reached diamond tools, which no baseline did (Table 1). With its library it solved four unseen tasks in every run (Table 2). A random curriculum, or no self-verification, cut items by 93% and 73% (Figure 9). Limits: three runs, no significance tests, no error rate for the judge.

The self-verification prompt of Voyager carries a worked example (Appendix A.5, Prompt 6). The task is "Mine 3 wood logs"; the inventory after the program ran is `{'oak_log':2, 'spruce_log':2}`; the judge is shown reasoning that "You have 2 oak logs and 2 spruce logs, which add up to 4 wood logs" and returning `"success": true`. In a run, that verdict is the moment the agent's memory grows: the program that produced the inventory is added to the skill library, under an embedding of a short description that GPT-3.5 writes for it. Prompt 5 shows the kind of description meant, for a function that mines cobblestone; its example begins: "The function is about mining 8 cobblestones using a wooden pickaxe. First check if a wooden pickaxe is in the inventory. If not, craft one." A failed program is never stored, and no program enters the library without a model's verdict.

The paper asks what an agent should keep from its own experience if it is to keep gaining skills in an open world without retraining. The authors' premise is that language-model agents of the time "are not lifelong learners that can progressively acquire, update, accumulate, and transfer knowledge over extended time spans" (Section 1). Their answer is to keep the programs that worked. The agent acts in Minecraft by writing JavaScript against a game-control library; programs judged successful are stored and retrieved as callable code, so later programs can be built from earlier ones. A GPT-4 **automatic curriculum** proposes each next task from the agent's state and its record of completed and failed tasks, under the instruction to "discover as many diverse things as possible" (Section 1, Prompt 1). Nothing in the model's weights changes: Voyager uses GPT-4 only "through prompting and in-context learning" (Section 1).

**Version of record.** The paper was published in *Transactions on Machine Learning Research* (TMLR) in 2024 (OpenReview id `ehfRiF0R3a`; the TMLR listing gives March 2024). It was first posted to arXiv (2305.16291) on 25 May 2023, the date given above; v2 followed on 19 October 2023. The OpenReview copy could not be retrieved (scripted access was refused, again on 22 December 2026), so this note follows arXiv v2, read with its LaTeX source; differences from the TMLR text, if any, are not known. Comparing the v1 and v2 sources: v2 adds the skill-retrieval evaluation (Appendix B.4.4, Table A.4), the rerun with a later GPT-4 (Appendix B.4.5), and two comparison tables (Tables A.2 and A.3); no result reported in v1 changes. Section, table and figure numbers are v2's. Affiliations are as listed on arXiv v2 (v1 gives ASU for the fifth, where v2 has UW Madison); v2 also adds a Broader Impacts section. Code, prompts and a learned skill library are released at `github.com/MineDojo/Voyager` (named in the paper); the note's remarks on code refer to commit `55e45a8` of 27 July 2023, still the head of the repository when checked on 22 December 2026. Cite the paper, not this note.

## Terms used in this note

- **Prompting iteration.** One call to GPT-4 to generate code; the paper's unit of time for every curve and table.
- **Skill.** An executable JavaScript function, written by GPT-4, that completed a task proposed by the curriculum (for example `craftStoneShovel()`), stored with a model-written description.
- **Control primitive APIs.** Functions the authors wrote (such as `mineBlock`, `craftItem`, `smeltItem`, `killMob`, `exploreUntil`) and Mineflayer library calls (pathfinding, equipping, placing), which generated code may call (Appendix A.4.1).
- **Self-verification.** A separate GPT-4 call that receives the agent's state and the task, decides whether the task was completed, and, if not, writes a critique (Section 2.3). The paper calls it a "critic"; it is a model judge.
- **Lifelong learning.** The authors' term for continually acquiring and reusing skills during one long run. Their claim that composing skills "alleviates catastrophic forgetting" (Section 1, abstract) is an argument; no forgetting experiment is reported.

## How the skill library stores and retrieves programs

### What is stored, and when it is written

The skill library is a vector database. "The key is the embedding vector of the program description (generated by GPT-3.5), while the value is the program itself" (Figure 4 caption). A program is added at one moment only: when self-verification judges that it completed its task. The loop (Section 2.3, Appendix A.1 pseudocode) runs in three steps:

1. The curriculum proposes a task.
2. Up to four rounds: retrieve skills, generate code, execute it in the game, collect environment feedback and execution errors, ask self-verification whether the task succeeded.
3. On success, add the program to the skill library and the task to the completed list; otherwise add the task to the failed list and ask the curriculum for another.

Two other records persist. The curriculum keeps the lists of **completed and failed tasks**, which enter its prompt as the agent's "exploration progress" (Appendix A.1). The game state itself (inventory, nearby blocks, position) is read fresh each time, not stored as memory. Failed programs are not stored. The paper speaks of "continuously expanding and refining the skill library" (Section 2.2) but describes no step that revises or removes a stored skill; the released code does one thing of the kind, described below.

### How it is retrieved and scored

When a new task arrives, GPT-3.5 is asked for "a general suggestion for solving the task", which "is combined with environment feedback as the query context"; the query's embedding is matched against the skill keys, and the top five skills are retrieved (Figure 4 caption, Section 2.2). Embeddings come from OpenAI's `text-embedding-ada-002` (Section 3.1). Ranking is by embedding similarity alone, with no recency or usage count, in the paper's description and in the released code.

The authors evaluated retrieval on 309 samples (Appendix B.4.4, Table A.4). Top-1 accuracy was 80.2% ± 3.0, top-2 89.3% ± 1.8, top-3 93.2% ± 0.7, top-4 95.2% ± 1.8 and top-5 96.5% ± 0.3. The paper does not say how the samples were drawn or labeled, what counted as a correct retrieval, or over what the ± is computed; the authors conclude that the top-5 figure "suggests our retrieval process is reliable". If each sample has one correct skill and accuracy at $k$ means that skill is among the first $k$, these are success at $k$ (the hit rate) as [[ranked-retrieval-evaluation|Evaluating Ranked Results]] defines it; that reading is the note's. The same page explains why the figure matters to whatever consumes the retrieved set: code generation can use only the five skills it is shown.

### What enters the context

The code-generation prompt to GPT-4 contains (Section 2.2, Appendix A.4.1): guidelines for writing reusable code ("Your function will be reused for building more complex functions. Therefore, you should make it generic and reusable."); the control primitive APIs; the retrieved skills, as code; the previous round's code, the environment feedback (chat messages the primitives emit, such as "I cannot make an iron chestplate because I need: 7 more iron ingots"), execution errors and the critique; the agent's state; the task and a GPT-3.5 suggestion for it; and an instruction to reason before writing code. Retrieved skills are given as callable code, so a new program can call them, and the library becomes hierarchical in that sense (Section 1: complex skills "synthesized by *composing* simpler programs").

### The automatic curriculum

The curriculum prompt (Section 2.1, Appendix A.3, Prompt 1) combines directives, the agent's state (inventory, equipment, nearby blocks and entities, biome, time, health, hunger, position, known chests), the completed and failed task lists, and question-answer pairs that GPT-3.5 generates and answers, optionally using a Minecraft wiki. A warm-up schedule adds parts of the state as the agent completes tasks: the core inventory, equipment, nearby blocks and position from the start, nearby entities after 5 completed tasks, the full inventory after 7, recently seen blocks and biome after 10, and health, hunger, time and the question-answer context after 15 (Appendix A.3.3, Table A.1). The authors describe the curriculum as "an in-context form of *novelty search*" (Section 1). It runs at temperature 0.1; every other call at temperature 0 (Section 3.1).

## How the released code differs from the paper

The repository at commit `55e45a8` (read on 22 December 2026, files `voyager/voyager.py`, `voyager/agents/skill.py` and `voyager/agents/curriculum.py`) matches the paper's loop: at most 160 iterations, four rounds per task, five skills retrieved, and the warm-up schedule of Table A.1. It adds five things the paper does not state.

- **A skill can be replaced.** If a newly verified program has the same function name as a stored skill, the code prints "Rewriting!", deletes the old entry from the vector store and stores the new code and description under the name; the old file stays on disk and the new one is saved with a version suffix. The appendix's example skill `smeltFiveRawIronV2` (Appendix A.4.3) carries such a suffix; that it came from this path is the note's inference.
- **The key holds the name.** The text embedded as the key is the description wrapped in a stub of the function, `async function <name>(bot) { // <description> }`, so the function's name is part of what retrieval matches.
- **Every skill can run; five are shown.** The code passes all stored skills to the game environment at each execution, while the prompt shows only the five retrieved; a program can call a skill the model was not shown if it guesses the name.
- **Two tasks set by the code, not the curriculum.** While no task has been completed, the first task is fixed as "Mine 1 wood log". When 33 or more inventory slots are full and a chest is empty or unopened, the code itself sets the task "Deposit useless items into the chest at …"; that task is never stored as a skill and is left out of the completed and failed lists. A deposit task the curriculum proposes in other words is treated like any other.
- **Curriculum temperature.** The curriculum's default temperature in the code is 0, where the paper reports 0.1 for its experiments (Section 3.1); the paper does not say which settings its runs passed.

## What the paper measures

**Setup** (Section 3.1, Appendix B.1). GPT-4 (`gpt-4-0314`) for code, curriculum and self-verification; GPT-3.5 (`gpt-3.5-turbo-0301`) for question answering, task suggestions and skill descriptions. The game runs in MineDojo with Mineflayer controls, so the agent acts through high-level APIs on a text description of the state, not on pixels; the authors exclude pixel-based Minecraft agents from comparison for this reason ("It would not be an apple-to-apple comparison"). When the bot dies it is resurrected near the ground with its inventory preserved. Each method was run three times for at most 160 prompting iterations. The system studied is a research agent built on a production model reached through its API. Item counts and tool levels come from the game's state; no human or model grades them.

**Baselines** (Section 3.2, Appendix B.2). There was no language-model agent for Minecraft to use off the shelf, so the authors re-implemented ReAct, Reflexion and AutoGPT in their environment, each given the task "explore the world and get as many items as possible" and the same observations; Reflexion was given execution errors and Voyager's self-verification module. None of the baselines has a skill library or a curriculum (Table A.3). These are the authors' adaptations of methods designed for text tasks, not the original systems.

### Exploration

Voyager "discover[ed] 63 unique items within 160 prompting iterations, $3.3 \times$ many novel items compared to its counterparts" (Section 3.3, Figure 1). The per-run item lists in Appendix B.4.1 contain 63, 58 and 67 items for Voyager, 11, 22 and 25 for AutoGPT, 4, 4 and 2 for ReAct, and 5, 5 and 5 for Reflexion (our count of the lists). The means, 62.7 and 19.3, give a ratio of 3.2 (our arithmetic); 63 over AutoGPT's mean gives 3.26, which rounds to 3.3, but the paper does not say how its 3.3 was computed. Nor does it say whether its 63 is one run's count (the first run's list holds 63) or the mean of 62.7 rounded; Figure 1's caption gives no number. Voyager's lowest run (58) is more than twice AutoGPT's highest (25).

### Tech tree

Table 1 gives the mean prompting iterations to reach each tool level, with the number of runs (of three) that reached it; ReAct and Reflexion reached no level in any run. The three other rows:

| Method | Wooden | Stone | Iron | Diamond |
|---|---|---|---|---|
| AutoGPT | 92 ± 72 (3/3) | 94 ± 72 (3/3) | 135 ± 103 (3/3) | 0/3 |
| Voyager without skill library | 7 ± 2 (3/3) | 9 ± 4 (3/3) | 29 ± 11 (3/3) | 0/3 |
| Voyager | 6 ± 2 (3/3) | 11 ± 2 (3/3) | 21 ± 7 (3/3) | 102 (1/3) |

The table does not define the ±. The paper's "15.3×, 8.5× and 6.4× faster" are the ratios of AutoGPT's means to Voyager's (92/6, 94/11, 135/21; our check). Voyager without the skill library reached the first three levels in a similar number of iterations (7, 9 and 29 against 6, 11 and 21, with overlapping spreads); the library's clearest effect in this table is the one diamond run. The only diamond items in Voyager's per-run lists, a diamond and a diamond sword, are in the third run (Appendix B.4.1; our reading). The authors credit the tech-tree result to "the effectiveness of the automatic curriculum" (Section 3.3); no row of Table 1 removes the curriculum.

### Map coverage

Voyager traversed distances "$2.3 \times$ longer" than the baselines (Section 3.3, Figure 7). Figure 7 draws the smallest circle enclosing each trajectory, and the trajectories are the positions at which each agent called GPT-4 (Appendix B.4.2, Figure A.2); the paper does not say how the 2.3 was computed or against which baseline. The terrain lists give Voyager 8, 5 and 12 biomes in its three runs, AutoGPT 4, 1 and 4, ReAct 3, 3 and 4, and Reflexion 2, 1 and 5 (our count of Appendix B.4.2).

### Zero-shot generalization

In a new world with an empty inventory, each method was given four tasks it had not seen (diamond pickaxe, golden sword, lava bucket, compass), which GPT-4 broke into subgoals for Voyager and AutoGPT, with at most 50 prompting iterations (Section 3.3, Table 2). ReAct, Reflexion and AutoGPT solved none of the twelve task runs each. The other rows give mean iterations and runs solved:

| Method | Diamond pickaxe | Golden sword | Lava bucket | Compass |
|---|---|---|---|---|
| AutoGPT with Voyager's skill library | 39 (1/3) | 30 (1/3) | 0/3 | 30 (2/3) |
| Voyager without skill library | 36 (2/3) | 30 ± 9 (3/3) | 27 ± 9 (3/3) | 26 ± 3 (3/3) |
| Voyager | 19 ± 3 (3/3) | 18 ± 7 (3/3) | 21 ± 5 (3/3) | 18 ± 2 (3/3) |

With its library, Voyager solved every run and needed fewer iterations on average on every task than Voyager without it, which solved 11 of 12 runs; the spreads overlap on the golden sword and the lava bucket, and no test is reported. The library was learned in an earlier run of Voyager; given it, AutoGPT solved 4 of 12 runs where it had solved none, and the authors present this as evidence that the library is "a plug-and-play asset" (Section 3.3).

### Ablations

Figure 9 plots distinct items against prompting iterations, with shaded bands; the number of runs per ablation is not stated (values read from the figure except where the text states them; the figure was viewed as rendered):

- **Curriculum.** A random curriculum (drawn from 101 items Voyager had obtained) cut distinct items by 93% (text); a manual ten-step curriculum toward a diamond reached about 17 items by about iteration 50, where its solid line ends; the figure continues it as a flat dashed line, which the paper does not explain. The authors' reason for the random curriculum's drop, "certain tasks may be too challenging if attempted out of order", is their interpretation; no experiment isolates it.
- **Skill library.** Without it, about 36 items at 160 iterations against about 62, with a plateau in later iterations.
- **Feedback.** Without self-verification, items fell by 73% (text; about 16 on the figure); without environment feedback, about 25; without execution errors, about 26.
- **Model.** GPT-4 obtained 5.7 times as many items as GPT-3.5 for code generation (text; about 10 for GPT-3.5).

In the variant without self-verification, each task gets four rounds of code with no success check (Appendix B.3). Appendix B.4.5 reports that rerunning with `gpt-4-0613` gave "roughly the same" performance (Figure A.4).

### Human feedback

Without vision, Voyager could build structures such as a Nether Portal and a house when a human acted as the critic or as the curriculum (Section 3.5, Figure 10). This is a demonstration, not a measured result.

## The instructions used

The paper prints its six system prompts (Appendix A, Prompts 1 to 6): the curriculum, question asking and answering, code generation, skill description and self-verification. The curriculum's criteria include "The next task should not be too hard since I may not have the necessary resources or have learned enough skills to complete it yet" and an instruction to avoid tasks that cannot be verified from the player's status, with "Placing 4 torches" given as a task that would "require visual confirmation from the screen", followed by "All the placing, building, planting, and trading tasks should be avoided" (Prompt 1). That criterion shapes what the library can hold: a task is proposed only if the judge can check it from the state it is given. The code-generation guidelines ask for generic, reusable functions (Prompt 4). The skill-description prompt asks for a single line of at most six sentences that does not mention the function's name (Prompt 5). The self-verification prompt asks for a JSON verdict and states that "Exceeding the task requirements is also considered a success" (Prompt 6). Two of these choices are standard techniques explained in [[prompt-engineering|Prompt Engineering]]: the instruction to reason before writing code is chain-of-thought prompting, and the sampling temperatures (0.1 for the curriculum, 0 elsewhere) set how varied the sampled output is. The wording of the prompts was not varied; the ablations remove whole components.

## Limitations and open questions

The authors list three limitations (Section 4):

- **Cost.** GPT-4 is "15× more expensive than GPT-3.5", and GPT-3.5 could not do the code generation (Figure 9).
- **Inaccuracies.** The agent sometimes gets stuck; self-verification sometimes fails, for example "not recognizing spider string as a success signal of beating a spider".
- **Hallucinations.** The curriculum proposed items that do not exist in the game ("copper sword"); code used cobblestone as fuel or called functions that do not exist.

Further points from the paper's setup:

- **Three runs per method** in the main comparison (Appendix B.4.1, Tables 1 and 2), with means and spreads; shaded bands in Figures 1 and 9 whose meaning is not defined; no significance tests.
- **Baselines are re-implementations** adapted by the authors, given a single open-ended goal and no curriculum.
- **High-level actions and text state.** Skills call authors' primitives that already mine, craft and smelt; the agent does not perceive pixels, and resurrection preserves inventory.
- **An unchecked judge decides what is stored.** The paper gives one example of self-verification failing but no rate of false successes, so how many stored skills do not do what their description says is unknown.
- **What the library does not do.** The paper describes no revision or removal of skills (the code's same-name replacement is the exception), the library's growth is not reported, and whether stale or wrong skills accumulate is not measured.

## Research questions

1. **How does retrieval quality bear on success?** Logging, for each task, whether the needed skill was among the five retrieved and whether the task succeeded would relate Table A.4's accuracy to outcomes.
2. **Does the library degrade as it grows?** Running far beyond 160 iterations and tracking library size, retrieval accuracy and success rate would show whether near-duplicate or wrong skills crowd out good ones.
3. **Would revising stored skills help?** Allowing the agent to replace a skill when a retrieved one fails, and comparing with append-only storage, would test whether editing procedural memory pays. The released code's same-name replacement is a narrower version of this, never evaluated.
4. **How much does self-verification err?** Checking a sample of verdicts against the game state by hand would give the false-positive rate, which decides what enters the library. Self-verification is a model judge, and [[language-models-as-judges|Language Models as Judges]] shows how such a check estimates its error rates.
5. **Does the curriculum's effect hold with a stronger baseline?** Giving AutoGPT the same curriculum but no library, and Voyager's library but no curriculum, would separate the two components' contributions to exploration.

## How it connects

- **Among the notes written with it.** [[cognitive-architectures-for-language-agents]] (CoALA) classifies Voyager in its Table 2 as having procedural long-term memory, digital grounding, and reasoning, retrieval and learning actions, and describes the skill library as a procedural memory that "stores a library of code-based grounding procedures" (CoALA, Section 5). Voyager uses [[reflexion-language-agents-with-verbal-reinforcement-learning]] as a baseline and calls its own self-verification "more comprehensive than self-reflection" because it both checks success and reflects on mistakes (Section 2.3). [[generative-agents-interactive-simulacra]] stores descriptions of experience and retrieves by recency, importance and relevance; Voyager stores only verified programs and retrieves by relevance alone. [[memgpt-towards-llms-as-operating-systems]] lets the model choose when to search; in Voyager retrieval is a fixed step before every code generation. These comparisons are the note's, apart from CoALA's classification and Voyager's own contrast with Reflexion.
- **Rules for what is written.** [[the-components-of-agent-memory|The components of agent memory]] reports a test in which telling two Opus models to record only failures cut much of their gain from memory (Sonnet 4.6 lost 0.020, in one run); Voyager writes by the opposite fixed rule, successes only, with failures kept as task names alone. Neither source tests the other's rule; the comparison is the note's.
- **Retrieval and search.** Skill retrieval is dense retrieval over short model-written descriptions ([[sentence-and-passage-encoders|Sentence and Passage Encoders]]), and because the key is a description (with the function's name, in the code) rather than the code, what can be found depends on how well the description states what the program does. The curriculum's appeal to novelty search connects to [[map-elites-and-novelty-search|Quality Diversity: MAP-Elites and Novelty Search]], where novelty is a distance from an archive of behaviors already seen; in Voyager the archive is the list of completed tasks and GPT-4 judges what is novel, with no distance computed. The library of reusable programs connects to [[genetic-programming|Genetic Programming]], where programs are evolved rather than written by a language model. [[project-eve-claude-plays-mmorpgs]] reports another set of game-playing agents. These connections are the note's.

## What a library of verified programs buys

What Voyager remembers is programs, each written only after a model judge accepts it and found again by an embedding of its description. The agent with the library reached a diamond tool once and solved the four unseen tasks in fewer iterations on average than the agent without it (three runs, no test), and the library let a re-implemented AutoGPT solve 4 of 12 unseen-task runs (Tables 1 and 2); without the library, exploration plateaued at about 36 items against about 62 (Figure 9, read from the plot). What the store holds is decided by the judge, and what is found by the description, and the paper measures neither the judge's error rate nor how retrieval failures bear on outcomes. [[cognitive-architectures-for-language-agents|Cognitive Architectures for Language Agents]] places this kind of store among the other memories an agent can have; [[ranked-retrieval-evaluation|Evaluating Ranked Results]] gives the measures with which the five-skill retrieval would be judged, and [[language-models-as-judges|Language Models as Judges]] the way to estimate how often a judge like self-verification lets a wrong program in.

## References

- Wang, G., Xie, Y., Jiang, Y., Mandlekar, A., Xiao, C., Zhu, Y., Fan, L., and Anandkumar, A. (2024). Voyager: An open-ended embodied agent with large language models. *Transactions on Machine Learning Research*. https://openreview.net/forum?id=ehfRiF0R3a. arXiv:2305.16291 (v2 read, with its LaTeX source; v1 source compared).
- MineDojo/Voyager (2023). Voyager source code, commit 55e45a8 (27 July 2023). https://github.com/MineDojo/Voyager. Accessed 22 December 2026.
- Sumers, T. R., Yao, S., Narasimhan, K., and Griffiths, T. L. (2024). Cognitive architectures for language agents. *Transactions on Machine Learning Research*. https://openreview.net/forum?id=1i6ZCvflQJ. arXiv:2309.02427, v3.
