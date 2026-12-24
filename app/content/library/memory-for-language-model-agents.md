---
title: Memory for Language-Model Agents
summary: What a language-model agent keeps between sessions, treated as retrieval over its own past: what is written and by whom, how relevance, recency and importance are combined into one score, exponential against power-law decay, spreading activation and personalized PageRank over a memory graph, how newer facts supersede older ones, consolidation and offline "dreaming", memory about memory, evaluation and risks. Proofs that one-access recency curves order memories alike and that min-max scaling lets one memory reorder two others; an experiment on LongMemEval_S, ending with a small model that searches its memory with tools. Five worked problems.
tags: agent memory, language agents, long-term memory, recency, ACT-R, forgetting curve, spreading activation, personalized PageRank, LongMemEval, memory consolidation, dreaming, retrieval
parent: knowledge-stores-and-memory
---

An agent's memory is text it writes outside its context window and reads back later, so recalling it is retrieval over its own past. Proved here: with one access per memory, exponential and power-law recency rank alike; min-max scaling removes the power law's decay rate and lets a third memory reverse two others. Published results, mostly the authors' single runs, find that storing everything or aggressive merging can lower scores. On LongMemEval_S (470 questions), BM25 found more evidence than keyword matching (recall at 5: 0.925 against 0.846). Recency left recall unchanged; one-access recency put the newer of two conflicting facts first more often (with BM25, 0.735 against 0.569), and counting re-mentions as uses did the reverse (0.493). Personalized PageRank added about 0.01. A 4B model searching with tools saw more evidence than one BM25 search but named too few sessions (recall at 5: 0.767). Limits: evidence retrieval only; one benchmark with assigned dates; one small model.

LongMemEval question `6a1eabeb` asks: "What was my personal best time in the charity 5K run?" The user's history holds 40 earlier sessions, none of them in the assistant's context window. In one, dated 23 May 2023, the user mentioned a personal best of 27:12 in passing, in a conversation about soccer and tennis. In another, dated 30 May, the user hoped to beat a personal best of 25:50, the current fact and the benchmark's answer. To answer, the assistant must find both sessions and know which is current, and nothing in their wording says. In the site's experiment, BM25 put the newer session first and the older second. The setting tuned on development questions, the site's dense encoder plus a recency score that counts later mentions as uses, put the older session first. The encoder already scored it slightly higher, and with re-mentions counted, recency did not reverse that; one-access recency at the same weight would have. Both settings found both sessions in the top five; they differed only in which fact came first.

**Agent memory**, in the sense of Martin (2026, "Memory notes"), is knowledge that the model gains "from experience", from users and from assigned tasks, and "that it retains between sessions, saved as context it can read later". The post excludes changes to the weights, learning within one conversation, and compaction. This page uses the same sense for any language-model agent: memory is what lies outside the context window and outside the parameters, written by the agent or by a system around it, and read back into the context when needed. Reading it back is a retrieval problem with three peculiarities. The collection is the agent's own history; the queries arise during work; and the collection keeps changing, as memories are added, rewritten, superseded and deleted while the agent runs.

This page assumes [[okapi-bm25|Okapi BM25]], the bi-encoder of [[sentence-and-passage-encoders|Sentence and Passage Encoders]], [[rank-fusion|rank fusion]] and the personalized PageRank of [[pagerank|PageRank]]. It is the library's home of recency scoring for agent memories (exponential and power-law decay, ACT-R's base-level learning), spreading activation over a memory graph, supersession of old facts by new ones, and the site's retrieval experiment on LongMemEval_S. It follows Park et al. (2023, Section 4.1), Anderson and Schooler (1991), Anderson et al. (2004, the section on the declarative module), Gutiérrez et al. (2024, Sections 2.3 and 3.4), Jiang et al. (2026, Sections 3.2 and 4.3), Rasmussen et al. (2025, Sections 2.1 and 2.2.3), Wu et al. (2025, Sections 3 and 5) and Martin (2026). The numbers of the experiment are computed by `tools/experiments/knowledge-stores/memory-for-language-model-agents.py` and its module `agentmem.py` in the site's repository.

## Where an agent keeps what it has seen

**Three places.** A language model can hold information in three places. Its parameters hold what training put there; [[language-models-as-knowledge-bases|Language Models as Knowledge Bases?]] measures how much of it can be read back. Its context window holds the text of the current call: the instructions, the conversation so far and whatever has been loaded. An external store holds text, or structures built from text, that the model cannot see until something copies it into the context. Packer et al. (2023, Section 2) name the second and third "main context" and "external context". External context, in their words, "must always be explicitly moved into main context in order for it to be passed to the LLM processor during inference". Agent memory in this page's sense is the third place, and every use of it passes through the second: a memory helps only once it has been retrieved into the context.

**Four kinds of memory.** Sumers et al. (2024, Section 4.1; the reading note is [[cognitive-architectures-for-language-agents|Cognitive Architectures for Language Agents]]) organize a language agent's memory by analogy with cognitive architectures such as Soar. *Working memory* holds the information active in the current decision cycle. Three long-term memories sit beside it. *Episodic memory* "stores experience from earlier decision cycles". *Semantic memory* "stores an agent's knowledge about the world and itself". *Procedural memory* is split into the knowledge implicit in the model's weights and the explicit knowledge written in the agent's code. In their framework, retrieval "reads information from long-term memories into working memory" (Section 4.3), and learning is writing to long-term memory (Section 4.5). Learning includes storing the conclusions of reflection as semantic memory, as Reflexion does (Shinn et al., 2023, cited from Sumers et al.; see [[reflexion-language-agents-with-verbal-reinforcement-learning|Reflexion]]). The terms are borrowed from psychology, and the page uses them as labels for kinds of stored text, not as claims about how human memory works.

**Four layers.** Martin (2026, opening figure) sorts the memory of Anthropic's agents into four layers, from bottom to top. Transcripts are "a searchable event log". Memory notes are written by the model. Representations, such as wikis, are built from notes and transcripts. Injected context is loaded into every session. Offline passes over the lower layers, which the post says are "often called" *dreaming*, write and correct the upper ones. On the site's reading, the layers order memory by how much work has gone into it before any question is asked, and by how much of it every session pays to load. Two other Anthropic engineering posts describe related designs: [[effective-context-engineering-for-ai-agents|Effective Context Engineering for AI Agents]] recommends structured note-taking, an agent writing notes outside the window and reading them back later, and [[scaling-managed-agents-with-stable-interfaces|Scaling Managed Agents]] treats the session log as a context store outside the model's window.

**Memory as a prediction.** Martin (2026, "Memory can be a prediction about what the future will need") writes: "Memory is, occasionally, a prediction. By writing down a rule, an agent predicts that the pattern it's describing will be relevant again." The site reads the same idea as a question of when to spend computation. Work done when a memory is written is spent before the question is known: cutting a session into units, embedding it, linking it to other memories, summarizing it, building a wiki. It pays off only for questions it anticipated. Work done when the question arrives is spent knowing the question: searching, reading what came back, searching again. It is paid again for every question. Sleep-time compute (Lin et al., 2025) and dreaming spend the first kind between sessions. [[retrieval-in-a-loop|Retrieval in a loop]] and [[pseudo-relevance-feedback|pseudo-relevance feedback]] spend the second. This framing is the site's own. The sections below report what is known on each side, and the experiment compares one instance of each: links built in advance against feedback at query time. Its last part adds a model that searches and reads at query time.

## Writing: what goes into memory

**The unit.** A memory store must decide what one memory is: a turn, a session, a fact extracted from a session, or a segment cut by topic. Wu et al. (2025, Section 5.2) find on LongMemEval that "round is the more optimal granularity for storing and utilizing the interactive history" than the session. Compressing rounds further into individual user facts "harms overall performance due to information loss", while it "improves the multi-session reasoning accuracy". So in their results the best unit depended on the question type.

Pan et al. (2025) compare units on LoCoMo, scored by GPT-4 on a 0 to 100 scale at a budget of 4,000 retrieved tokens (Table 1):

| Memory unit | BM25 | MPNet (dense) |
|---|---|---|
| Turn | 65.58 | 57.99 |
| Session | 63.16 | 51.18 |
| SeCom: topic segments with compression-based denoising | 71.57 | 69.33 |

SeCom, their method, combines two changes: it cuts conversations into topic segments, and it removes noise from them with a compression model. Without the denoising, SeCom with MPNet scored 59.87 (Table 2). So most of the segment rows' margin over turns with MPNet comes from denoising, not from the unit. In this table BM25 scored higher than the dense retriever for every unit. The site's experiment asks the question of retrievers again, for exact match, BM25 and a dense retriever on LongMemEval_S.

**Who decides.** In MemGPT the model itself decides, through function calls that move text between main and external context "without any user intervention" (Packer et al., 2023, Section 2). Other systems run a fixed pipeline after each exchange that extracts facts and decides whether to add, update or delete them; [[mem0-scalable-long-term-memory|Mem0]] is one. Yan et al. (2026) train such a pipeline with reinforcement learning from 152 question-answer pairs and an exact-match reward: a memory manager and an answer agent, both trained. On LoCoMo with LLaMA-3.1-8B as the backbone, Memory-R1 trained with GRPO reached an F1 of 45.02 (Table 1). Trained by supervised fine-tuning, the same pair reached 42.81; trained with PPO, 41.05; Mem0, as the authors ran it, 30.41. These are the authors' runs, with an LLM judge reported beside F1.

**What to admit.** Xiong et al. (2025, Table 1) ran four agents with GPT-4o-mini as the backbone and compared policies for admitting past task executions into memory. Three are shown here, on their four tasks:

| Admission policy | RegAgent | EHR | AgentDriver | CIC-IoT |
|---|---|---|---|---|
| Add every execution | 55.48 | 13.05 | 32.32 | 59.90 |
| Fixed memory of correct training executions | 67.53 | 16.75 | 40.11 | 71.50 |
| Strict admission | 70.95 | 38.50 | 51.00 | 85.40 |

Adding everything was the lowest row for all four agents. Strict admission stands for a human oracle; since that "is not feasible for our current evaluation", the authors "simulate this process by comparing the generated output with the ground truth" (Section 3.1). They trace the effect to what they call the experience-following property: an agent's output resembles the outputs of the memories it retrieves, so a wrong memory, once admitted, propagates. The paper does not state the number of runs.

Martin (2026, "Steering Claude to write memory") reports the reverse side of a fixed rule. On the CL-Bench database task, the models were told to "record only failures". That changed the gain from memory by −0.234 for Opus 5 and −0.150 for Opus 4.7 (three runs each), and by −0.020 for Sonnet 4.6 (one run), with standard errors (Figure 5). The post concludes that for stronger models "giving them freedom to judge salience was more effective than setting fixed rules in advance". These are the vendor's internal tests.

**Judging salience.** The same post compares the memory folders of one run each of two models playing *Pokémon Red*, about 10,000 steps in (Martin, 2026, "Claude has learned to judge salience"). Sonnet 3.7 "wrote to memory indiscriminately": 413 memory files across 225 folders, and one badge. Fable 5 wrote nine files in two folders and a top-level `global.md`, and had earned four badges. The `global.md` file held the current goal, a plan and "the model's own rules for using memory". With one run each, the comparison is an observation, not a measured effect of the memory folders.

[[knowledge-stores-and-memory|Knowledge Stores and Memory]] reports that the papers on MemGPT, Mem0 and [[voyager-an-open-ended-embodied-agent|Voyager]] do not measure what their systems chose to write. The results above agree with that. Xiong et al. measure the downstream effect of an admission policy, not whether each admission was right.

## Retrieving: relevance, recency and importance

### The scoring rule of Generative Agents

Park et al. (2023, Section 4.1) gave each memory of a simulated character three scores. *Recency* is "an exponential decay function over the number of sandbox game hours since the memory was last retrieved", with decay factor 0.995 per hour. *Importance* is an integer from 1 to 10 that the language model assigns when the memory is created, asked to rate "the likely poignancy" of the memory. *Relevance* is the cosine similarity of the memory's embedding with the query's. The three are min-max scaled to $[0, 1]$ over the candidates and added with weights, all set to 1 in their implementation. A decay of 0.995 per hour halves the recency score every $\ln 0.5 / \ln 0.995 = 138.3$ game hours, a little under six game days. Adding min-max scaled scores is the CombSUM rule of [[rank-fusion|rank fusion]] applied to scores normalized per query.

Two choices in this rule are not forced by anything: that recency decays exponentially, and that the scores are scaled by the range of the current candidates. The next three subsections examine each.

### Recency in classical retrieval

Recency entered ranked retrieval before agents. Li and Croft (2003, Section 3.3) replaced the uniform document prior of the query-likelihood model with a prior that decays exponentially with the document's age, $\lambda e^{-\lambda (T_C - T_D)}$. Here $T_C$ is the most recent date in the collection and $T_D$ the document's creation date, in months. They applied the prior only to queries they had classed as favoring recent documents, and a normal prior around a period to queries favoring a period in the past. The condition matters: their recency prior was never meant for every query. The site's experiment asks the same question by question type.

### Two shapes of forgetting curve

**What the human data measured.** Anderson and Schooler (1991) asked how often an item that has appeared in the environment appears again, as a function of how long ago it last appeared. They counted words in 730 days of *New York Times* headlines, words in speech to children (from the CHILDES database), and senders of the first author's electronic mail from March 1985 to December 1989. In all three, the odds that an item recurs fell as a power function of the time since its last appearance. The exponents were 0.73 for the headlines, 0.77 for child-directed speech and 0.83 for the mail (their Figure 7), and the authors state that the data do not satisfy an exponential relationship. The same paper fits Ebbinghaus's retention data with a power function, $P = 47.56\,T^{-0.126}$. Their argument is that human memory's forgetting curve has a similar shape because memory makes each item about as available as the environment makes it likely to be needed.

**The ACT-R equation.** ACT-R, the cognitive architecture of Anderson et al. (2004, the section on the declarative module), turns that argument into a formula. A memory $i$ that has been presented, or used, $n$ times, at ages $t_1, \dots, t_n$, has the **base-level activation**

$$B_i = \ln \sum_{j=1}^{n} t_j^{-d} ,$$

where $d$ is the decay rate. Each presentation's contribution "decays away as a power function", and contributions add up, so a memory used often stays active. Anderson et al. write that "in the ACT-R community, .5 has emerged as the default value for the parameter d"; Taatgen, Lebiere and Anderson (2006) give the same equation. Not every data set settles whether power or exponential functions describe human forgetting better. Averell and Heathcote (2011, abstract) found that an exponential fit individual participants' retention best, while a Bayesian model selection favored a power function, and that retention leveled off above chance.

**The difference in one line.** An exponential weight $w(t) = 2^{-t/h}$, with half-life $h$, falls by the same factor over any interval of the same length: $w(t)/w(t + \Delta) = 2^{\Delta/h}$, which does not depend on $t$. A power weight $w(t) = t^{-d}$ falls by a factor that depends on the ratio of the ages: $w(t)/w(t') = (t'/t)^d$. So under exponential decay a week costs the same at any age. Under a power law, a week costs much more for a memory one day old than for one a hundred days old. The power weight halves when the age is multiplied by $2^{1/d}$ (by 4 for $d = 0.5$): its "half-life" grows with age. Problem 4 computes both.

**A mixture of exponentials.** One mechanism that produces a power-like curve is a population of exponentials with different rates. If each memory decays as $e^{-\lambda t}$ and the rates $\lambda$ follow a gamma distribution with shape $k$ and rate $b$, the average weight is

$$\int_0^\infty e^{-\lambda t}\, \frac{b^k \lambda^{k-1} e^{-b\lambda}}{\Gamma(k)}\, d\lambda = \frac{b^k}{\Gamma(k)} \int_0^\infty \lambda^{k-1} e^{-(b + t)\lambda}\, d\lambda = \frac{b^k}{\Gamma(k)} \cdot \frac{\Gamma(k)}{(b + t)^k} = \left(1 + \frac{t}{b}\right)^{-k} ,$$

using $\int_0^\infty \lambda^{k-1} e^{-c\lambda} d\lambda = \Gamma(k)/c^k$. For $t$ much larger than $b$ this behaves as $(t/b)^{-k}$, a power law with exponent $k$. The derivation is standard. The site offers it as one reading of why a store whose items have different useful lifetimes can look power-law in aggregate, not as an account of human memory.

### What the scaling does to the recency curve

Take three memories with relevance and recency $X = (0.9, 0.3)$, $Y = (0.6, 0.7)$ and $W = (0.5, 0)$, and score each by the sum of the two, each min-max scaled over the candidates. $X$ scores 1.4286 and $Y$ 1.25, so $X$ comes first. Now add a memory $Z = (0, 0.65)$, the least relevant of all. $X$ still scores 1.4286, but $Y$ now scores 1.6667 and comes first (Problem 1 works it through). The scaling, not the memories $X$ and $Y$, changed. The experiment combines relevance and recency in this way, per question, and three facts about the combination can be proved. They decide which parameters can matter.

Let a question have candidates $1, \dots, N$ with ages $t_1, \dots, t_N > 0$ (in days, after any offset that keeps them positive), each memory having one access, its creation. Write the exponential recency $e_i = 2^{-t_i/h}$ and the ACT-R recency with one access $a_i = \ln t_i^{-d} = -d \ln t_i$.

**Proposition 1 (one access: the same order).** For every $h > 0$ and $d > 0$, $e_i > e_j$ if and only if $a_i > a_j$, if and only if $t_i < t_j$; and $e_i = e_j$ if and only if $a_i = a_j$. Consequently any combination that uses only the ranks of the recency scores returns the same ranking for every $h$ and every $d$, and for exponential and power-law recency alike. Reciprocal rank fusion of a relevance ranking with a recency ranking is such a combination.

*Proof.* $t \mapsto 2^{-t/h}$ and $t \mapsto -d \ln t$ are both strictly decreasing on $t > 0$ for $h, d > 0$. A strictly decreasing function maps $t_i < t_j$ to a larger value and $t_i = t_j$ to equal values. So both scores order the candidates as their ages do, in reverse, with the same ties. A rank-based combination sees only that order, so its output is the same for every choice. $\square$

**Proposition 2 (one access: min-max scaling removes $d$, not $h$).** Let $\hat x_i = (x_i - \min_j x_j)/(\max_j x_j - \min_j x_j)$, and suppose the ages are not all equal. Then the scaled ACT-R recency is

$$\hat a_i = \frac{\ln t_{\max} - \ln t_i}{\ln t_{\max} - \ln t_{\min}} ,$$

which does not depend on $d$. The scaled exponential recency is

$$\hat e_i = \frac{2^{-t_i/h} - 2^{-t_{\max}/h}}{2^{-t_{\min}/h} - 2^{-t_{\max}/h}} .$$

If, in addition, some candidate's age lies strictly between $t_{\min}$ and $t_{\max}$, then $\hat e$ depends on $h$. As $h \to \infty$ it tends to $(t_{\max} - t_i)/(t_{\max} - t_{\min})$, linear in age; as $h \to 0$ it tends to 1 for the newest candidates and 0 for every other. If every age equals $t_{\min}$ or $t_{\max}$, $\hat e_i$ is 1 or 0 for every $h$, and $h$ does not matter either.

*Proof.* The largest $a_i$ belongs to the youngest age, $-d \ln t_{\min}$, and the smallest to the oldest, $-d \ln t_{\max}$. So

$$\hat a_i = \frac{-d \ln t_i + d \ln t_{\max}}{-d \ln t_{\min} + d \ln t_{\max}} ,$$

and $d > 0$ cancels. For the exponential, write $u = 2^{-1/h}$, so $e_i = u^{t_i}$ with $0 < u < 1$. As $h \to \infty$, $u \to 1$. With $u = e^{-\varepsilon}$, $u^{t} = 1 - \varepsilon t + O(\varepsilon^2)$, so numerator and denominator are $\varepsilon (t_{\max} - t_i) + O(\varepsilon^2)$ and $\varepsilon (t_{\max} - t_{\min}) + O(\varepsilon^2)$, and their ratio tends to $(t_{\max} - t_i)/(t_{\max} - t_{\min})$. As $h \to 0$, $u \to 0$. Dividing numerator and denominator by $u^{t_{\min}}$ gives $(u^{t_i - t_{\min}} - u^{t_{\max} - t_{\min}})/(1 - u^{t_{\max} - t_{\min}})$, which tends to 1 when $t_i = t_{\min}$ and to 0 when $t_i > t_{\min}$. Take a candidate $i$ with $t_{\min} < t_i < t_{\max}$. Its first limit lies strictly between 0 and 1 and its second is 0. Since the two limits differ, $\hat e_i$ is not the same for every $h$. If no such candidate exists, the numerator is either the denominator ($t_i = t_{\min}$) or 0 ($t_i = t_{\max}$), whatever $h$ is. $\square$

Together the two propositions say this. When each memory has one access, the shape of the recency curve matters only through the combination with relevance. Under min-max scaling the ACT-R decay $d$ drops out entirely, leaving only the age offset. With more than one access per memory, as under the experiment's second access rule, $d$ matters again, and the two curves can disagree on the order itself (Problem 2).

**Proposition 3 (min-max scaling depends on the other candidates).** Under $s_i = \hat r_i + w\, \hat c_i$, with relevance $r$ and recency $c$ each min-max scaled over the candidates, adding a candidate can reverse the order of two others.

*Proof.* By the example above, with $w = 1$ (Problem 1). Adding $Z$ lowers the relevance minimum from 0.5 to 0. That raises $Y$'s scaled relevance from 0.25 to 0.6667 and leaves $X$'s at 1, so the scores go from $X = 1.4286$, $Y = 1.25$ to $X = 1.4286$, $Y = 1.6667$. $\square$

In social-choice terms, the combined ranking fails independence of irrelevant alternatives. Reciprocal rank fusion fails it too, by moving positions rather than ranges. In Problem 1, $Z$ also pushes $X$ from second to third place in recency, and that alone turns a tie between $X$ and $Y$ into a win for $Y$. So the property does not separate the two combiners. The consequence for an agent is practical. Whether a newer memory outranks an older, more relevant one can depend on what else is in the candidate pool, and so on how large the pool is and how it was cut. Generative Agents scales over all memories (Park et al., 2023, Section 4.1); the experiment scales over each question's history.

### Following links: spreading activation and personalized PageRank

**The fan effect.** In ACT-R, a memory also receives activation from the cues in the current context. The strength of association from a cue $j$ to a memory $i$ is $S_{ji} = S - \ln(\text{fan}_j)$, where $\text{fan}_j$ is the number of memories associated with $j$ (Anderson et al., 2004; $S$ about 2 in their fits). A cue linked to many memories says little about any one of them: the more facts share a cue, the weaker its pull on each. Human studies measured this as slower recognition of facts whose concepts appear in many studied facts.

**Two systems that spread activation.** HippoRAG (Gutiérrez et al., 2024, Section 2.3) builds a graph of noun phrases extracted from passages by open information extraction. It links the query's named entities to their nearest nodes and runs personalized PageRank seeded on those nodes. Each seed is weighted by its *node specificity* $s_i = |P_i|^{-1}$, the inverse of the number of passages containing node $i$, which the authors propose as a local alternative to inverse document frequency. They describe the PageRank damping factor of 0.5 as the "probability that PPR will restart" at the seeds, tuned on 100 training examples of MuSiQue (Section 3.4). Passages are ranked by the PageRank mass of their nodes. Their ablation (Table 5) averages recall at 2 and 5 over MuSiQue, 2WikiMultiHopQA and HotpotQA:

| HippoRAG variant | Recall@2 | Recall@5 |
|---|---|---|
| Full method | 57.4 | 72.9 |
| Query nodes only, no PageRank | 50.7 | 56.2 |
| Query nodes and their neighbors, no PageRank | 42.2 | 59.2 |
| Without node specificity | 54.7 | 70.9 |

The follow-up (Gutiérrez et al., 2025, Section 1) reports that earlier structure-augmented methods, its own predecessor included, "underperform against the strongest embedding-based RAG methods available on all three benchmark types": simple, multi-hop and discourse questions. It adds passages as nodes of the graph.

SYNAPSE (Jiang et al., 2026, Section 3.2) spreads activation over a graph of conversation turns and extracted concepts for several steps, with a fan division taken from the human studies:

$$u_i^{(t+1)} = (1 - \delta)\, a_i^{(t)} + \sum_{j} \frac{S\, w_{ji}\, a_j^{(t)}}{\text{fan}(j)} ,$$

where $\text{fan}(j)$ is the out-degree of node $j$, $S = 0.8$ and $\delta = 0.5$. It runs three steps, followed by lateral inhibition and other steps not shown here. On LoCoMo, with GPT-4o-mini answering and the all-MiniLM-L6-v2 encoder, the authors report a weighted F1 of 40.5 (excluding adversarial questions), and 40.5 ± 0.2 over three seeds (Table 8). A-Mem, which they reran with GPT-4o-mini, scored 33.3. Zep scored 39.7, reported with Zep's own default model (Table 1; Section 4.1), so that comparison is not like for like. In their ablation (Table 3), removing the fan division lowered open-domain questions from 25.9 to 16.8 and multi-hop questions from 35.7 to 30.2. The table's averages are not all computed the same way, so this page does not quote them. A paired t-test against Zep on a 500-question subset gave $p < 0.05$, by the authors' account.

**Personalized PageRank as spreading activation.** [[pagerank|PageRank]] defines personalized PageRank with a damping factor $d$, the probability of following a link. This page keeps $d$ for ACT-R's decay and writes the restart probability as $\alpha = 1 - d$ of PageRank, the convention of HippoRAG's description. Let $W$ be the nonnegative symmetric weight matrix of a graph over memories, every node having at least one edge. Let $D$ be the diagonal matrix of row sums (weighted degrees), $P = D^{-1}W$, and $s$ a row vector of seed weights summing to 1.

**Proposition 4 (the walk that stops).** For $0 < \alpha \le 1$ the equation $\pi = \alpha s + (1 - \alpha)\, \pi P$ has exactly one solution,

$$\pi = \alpha \sum_{k=0}^{\infty} (1 - \alpha)^k\, s P^k ,$$

whose entries are nonnegative and sum to 1. It is the distribution of where a walk ends that starts at a seed drawn from $s$, follows an edge chosen in proportion to its weight at each step, and stops before each step with probability $\alpha$. The number of steps taken has mean $(1 - \alpha)/\alpha$.

*Proof.* $P$ is nonnegative with rows summing to 1, so every power $P^k$ is too, and the entries of $(1 - \alpha)^k s P^k$ sum to $(1 - \alpha)^k$. The series therefore converges, and its sum $\pi$ satisfies

$$\alpha s + (1 - \alpha)\pi P = \alpha s + \alpha \sum_{k=0}^{\infty} (1 - \alpha)^{k+1} s P^{k+1} = \alpha \sum_{k=0}^{\infty} (1 - \alpha)^k s P^k = \pi .$$

Its entries sum to $\alpha \sum_k (1 - \alpha)^k = 1$. If $\pi'$ is another solution, $\pi - \pi' = (1 - \alpha)(\pi - \pi')P$. Applying this $m$ times gives $\pi - \pi' = (1 - \alpha)^m (\pi - \pi')P^m$. The entries of the right side sum in absolute value to at most $(1 - \alpha)^m$ times those of $\pi - \pi'$, which tends to 0, so $\pi = \pi'$. For the walk: it takes exactly $k$ steps with probability $\alpha (1 - \alpha)^k$, and after $k$ steps from a seed drawn from $s$ it is distributed as $s P^k$. Summing over $k$ gives $\pi$. The number of steps is geometric with mean $\sum_k k\, \alpha (1 - \alpha)^k = (1 - \alpha)/\alpha$. $\square$

At $\alpha = 0.5$, HippoRAG's setting, the walk takes one step on average; at $\alpha = 0.15$, the usual web setting, $5.67$. A small $\alpha$ spreads activation far from the seeds, a large one keeps it near them.

**Division by degree is the fan rule.** $P = D^{-1}W$ divides what node $j$ passes on by its degree. SYNAPSE divides by $\text{fan}(j)$ in the same way, and ACT-R's $S - \ln(\text{fan}_j)$ weakens a cue with many associations, though ACT-R subtracts a logarithm where PageRank divides. Without the division, the activation after $k$ steps is $s W^k$, and a node linked to everything passes its full activation to each of its neighbors. Problem 3 shows the effect on a graph of six sessions and one session that shares an entity with all of them. After two steps without division, the session linked to the seed and four unrelated sessions have the same activation. With division and $\alpha = 0.5$, the linked session has 8.8 times the activation of each unrelated one. HippoRAG's node specificity addresses the same problem from the other side, by weighting the seeds rather than the edges.

### Retrieving at query time instead

The alternative to links built in advance is to search again once the first results are in. [[retrieval-in-a-loop|Retrieval in a Loop]] covers agents that read what came back and issue a new query; the site's experiment ends with one, a small model searching its own memory with tools. [[pseudo-relevance-feedback|Pseudo-Relevance Feedback]] covers the automatic version, in which terms from the top results are added to the query (RM3) without a model reading them. Both spend computation after the question is known, and pay it per question.

Lin et al. (2025) study the opposite trade. A model given a context before any question "thinks" about it offline, and later answers from its notes. On their stateful versions of GSM-Symbolic and AIME they report about five times less test-time compute for the same accuracy, and accuracy gains of up to 13% and 18% from scaling the offline computation (Sections 5.1 and 5.2). With ten queries per context, the average cost per query fell by up to 2.5 times, counting a test-time token as ten sleep-time tokens (Section 5.3). The benefit grew as questions became more predictable from the context (Section 5.4), and at high test-time budgets the baseline did slightly better. The authors are from Letta, which sells memory infrastructure, and UC Berkeley.

**Search tools against stored representations.** Should an agent search its raw history with plain tools (keyword search over files, in the manner of `grep`), or build an index of embeddings and links? No published answer covers agent memory in general. Two results bear on it. In Pan et al. (2025, Table 1), BM25 beat a dense retriever at every memory unit on LoCoMo. Martin (2026, "Dreaming can build new memory representations") reports a test on 25 questions about a corpus of about 350,000 internal documents, with a wiki that Opus 5 agents built by dreaming over 128 sessions. With a search tool and the wiki, Claude scored 61% of graded criteria; with search alone, 53%; with the wiki alone, 48%. Search with the wiki also saved about 20,000 tokens per question. On 24 questions about a merger, on the items needing several documents, judgment or arithmetic, the wiki scored 87% against 73% for search alone. On a legal-brief task whose criteria mostly sat in one document, the wiki "showed no clear gain". The post gives no run counts for these tests. The site's experiment compares exact keyword matching, BM25 and a dense retriever on LongMemEval_S, and graph links built in advance against feedback at query time.

### Deciding when to retrieve

A retrieval score orders memories once the agent searches; whether it searches at all is a separate decision, covered for retrieval-augmented generation in [[deciding-whether-to-retrieve|Deciding Whether to Retrieve]]. For memory the decision is often left to the model. Martin (2026, "Steering Claude to write memory") reports that Sonnet 4.6 "often didn't read files from its memory directory". Prompting it to read its memory before answering and to test its theories raised its mean score on the CL-Bench database task from 0.364 to 0.641. Each figure is the mean of three runs, and Figure 5's standard-deviation bars on the latter run from about 0.50 to 0.78. Sonnet 5, unprompted, read its memory before answering "9 out of 10 times", against less than half for Sonnet 4.6. MemGPT gives the model a function call for every read and write, so retrieval happens only when the model asks for it (Packer et al., 2023, Section 2).

## Updating, correcting and forgetting

### When a newer fact supersedes an older one

A store that only adds keeps both the old fact and the new one, and retrieval must decide which is current. Zep (Rasmussen et al., 2025) keeps raw messages as episodes, "a non-lossy data store", and extracts a graph of entities and relations from them (Section 2.1). Each relation carries four timestamps: two for when the fact held in the world, two for when the system learned and retired it. When an LLM judges a new relation to contradict an old one, the old relation's end of validity is set to the new one's start, and the system "consistently prioritizes new information" (Section 2.2.3). The authors note that the links from relations back to their episodes are "not directly examined in this paper's experiments" (Section 2.1).

On LongMemEval_S, in the vendor's own runs, Zep scored 71.2 against 60.2 for the full conversation in the context of gpt-4o, and 63.8 against 55.4 with gpt-4o-mini (Table 2). On single-session-assistant questions it fell from 94.6 to 80.4 with gpt-4o (Table 3). [[knowledge-stores-and-memory|Knowledge Stores and Memory]] discusses how the comparison with full context depends on the benchmark and on who ran it. An independent benchmark gives a different picture of Zep's supersession: on MemoryAgentBench's FactConsolidation, with GPT-4o-mini, Zep scored 7.0 on single-hop and 3.0 on multi-hop questions (Hu et al., 2026, Table 3).

Two benchmarks test supersession directly. MemoryAgentBench (Hu et al., 2026, Sections 3.1 and 3.3) builds FactConsolidation from pairs of a fact and its edited version. It tells the agent that "newer facts have larger serial numbers", and scores answers by substring match. In version 4 of the paper the authors write that "all methods fail on the multi-hop situation (with achieving at most 28% accuracy)" (Section 4.2). The reasoning model o4-mini scored 80.0 on a multi-hop version of 6,000 tokens and 14.0 on one of 32,000 (Section 4.3.4, Table 5). STALE (Chao et al., 2026, abstract only) poses 400 scenarios with 1,200 queries about memories that have become invalid; its abstract reports 55.2% for the best model.

Yadav (2026), a single-author preprint, isolates one failure. Answers came from a 7-billion-parameter coding model and were judged by a 3-billion-parameter one, in one run (Section 4.3), and the author has a commercial interest in the memory system studied. On 130 transitions of software state, a memory that keeps the latest statement answered 98.5% correctly. When an old statement was read again verbatim after the change (a re-read), accuracy fell to 10.8%, with 88.5% of answers stale by a substring test. A guard that ignores a value already seen restored 97.7% and 0.8% (Sections 5 and 6). The guard was designed after the failure was seen and tested on the same cases. A proposition of the paper states that from key, value and order alone a re-read cannot be told apart from a legitimate revert to the old value. So the guard "cannot also recognize a legitimate revert without additional change provenance" (Section 3). In retrieval terms, recency ranks a fact by when it was last seen, and a re-read makes an old fact look new.

Recency also has a measured cost in the same paper, for the two recency methods it tested (Table 1); the author notes that these results do not show every recency-aware retriever must fail the same way (Section 4). Sorting the whole store by recency cut stale answers to 0.8% but attempted only 72 of the 130 questions, for an accuracy of 50.8%. A reranker instructed to prefer recent statements still gave stale answers 41.5% of the time. In a score $s = \hat r + w\, \hat c$, the newer of two memories outranks the older when $w$ exceeds the difference in scaled relevance divided by the difference in scaled recency (Problem 5). The experiment measures how often the newer evidence session outranks the older on LongMemEval's knowledge-update questions.

### Rewriting can destroy

A store kept as one document that the model rewrites after each task can lose its content. Zhang et al. (2026, Section 2.2) name this *context collapse*. In a case study on AppWorld, a context that had grown to 18,282 tokens with accuracy 66.7 was rewritten at step 60 into 122 tokens. Accuracy fell to 57.1, below the 63.7 of the agent with no context at all. Their remedy is to add and edit itemized entries instead of rewriting the whole (Sections 3.1 and 3.2).

Kerestecioglu et al. (2026), a Microsoft preprint, report the same direction for memory consolidation on LongMemEval_S. GPT-4o answered and judged, in a single run with bootstrap intervals (Section 9.2). Plain retrieval of the top 10 turns scored 78.4% [74.8, 82.0], deduplication 76.8%, and aggressive merging of clustered turns into summaries 48.4% [44.0, 52.8]. Knowledge-update questions fell from 84.6% under plain retrieval to 60.3% under aggressive merging. The authors conclude that "consolidation should deduplicate, not summarize". In their limitations they call LongMemEval "an adversarial case for our design" (Section 11). On the larger M tier (Section 9.3), their pipeline matched raw retrieval with the store held to 200,000 tokens (70.1% against 71.2%), and fell behind with smaller stores.

### Consolidation between sessions

**The analogy.** The complementary learning systems account of McClelland, McNaughton and O'Reilly (1995) proposes that the hippocampus learns new episodes quickly and the neocortex learns slowly by interleaved replay, so that new learning does not overwrite old structure. Martin (2026, introduction) draws the analogy to agents: transcripts captured quickly during work, and offline passes that distill them into notes and representations. The analogy names a division of labor; it is not evidence that an agent's consolidation behaves like the human one.

**Dreaming.** In the post's *Pokémon* test (Martin, 2026, "Dreaming can correct memory"), a memory note recorded a wrong location. A dreaming pass checked the note against the session transcript and rewrote it. With the corrected note the run reached Cerulean at action 1,935; the run with the uncorrected note fell back repeatedly and never reached it. It is one run of each.

Ye et al. (2026) learn an offline consolidation policy and test it in continual deployment, with bootstrap intervals over tasks (Appendix H, Table 22). On ScienceWorld it scored 41.07 [37.53, 44.70] against 34.07 [30.51, 37.71] for the strongest baseline they ran, intervals that do not overlap. On ALFWorld it scored 60.21 [54.65, 65.59] against 58.43 [53.15, 63.65], intervals that overlap, and on WebArena 52.3 against 52.0. The agent acting on the memories was Qwen3.5-9B on ScienceWorld and ALFWorld.

Zou (2026, abstract only), a single-author preprint, tested whether corrupting a day's transcript before a nightly rewrite of memory helps an agent built on Claude Opus 5.5 generalize. Over 10 simulated days built from LongMemEval and 30 runs, corruption never helped transfer. Replacing 40% of details cut recall from 76 to 60, and replaced details were stored as fact. Random-text corruption was recognized and left out, and the author notes that a fair test needs a learner that cannot make this separation as easily.

**Reconsolidation.** In human memory research, *reconsolidation* is the hypothesis that a retrieved memory becomes changeable again and is restored afterwards. A review of the human evidence calls it "a viable but hotly contested explanation" (Elsey, Van Ast and Kindt, 2018, abstract). Song et al. (2026) borrow the idea for agents: memories retrieved together are relinked, changing the graph's topology "rather than modifying memory content". GPT-4o-mini served as both backbone and judge. In their ablation (Table 3), enabling reconsolidation raised LoCoMo from 73.96 to 75.97 and LongMemEval from 62.98 to 65.11. Their Appendix A.4 states that they "use GPT-4o-mini and GPT-4.1 to generate one to six additional questions based on the corresponding oracle session", asked before the benchmark question to drive reconsolidation. On LongMemEval, the reconsolidation that the gain measures is thus steered toward the session that holds the evidence. The paper does not test a version without this.

### Forgetting on purpose

A store can also be kept small by deleting. Kerestecioglu et al. (2026, Section 5) combine interference-based forgetting with consolidation under a budget on the store's size. Their LongMemEval results above show that budget trading accuracy for size below 200,000 tokens. Deletion has a second purpose, removing what should not be kept, which the section on risks takes up. The sources this page checked do not measure whether forgetting by recency or by disuse helps retrieval when nothing else changes, and the experiment does not test it.

## Memory about memory

An agent also needs to know what its memory holds and how to use it. Martin (2026, "Dreaming can promote notes up the memory hierarchy") describes injected context as the top layer and warns that "an incorrect note can be carried into every session". Claude Code's automatic memory loads "only the first 200 lines or 25 KB of `MEMORY.md`", which "serves as an index, which shows Claude what it knows and where to find it". The post cites Claude Code's documentation that longer instruction files reduce adherence.

Gloaguen et al. (2026) measured instruction files of this kind for coding agents, on SWE-bench Lite (300 tasks) and on their own set of 138 instances from 12 repositories. Files generated by a language model reduced the resolution rate by 0.5% and 2% on average, and raised cost by 20% and 23%. Files written by developers raised the resolution rate by 2.4% on average ($p = 0.21$), more than the generated files did ($p = 0.038$), and helped every agent but Claude Code. The authors recommend omitting generated files.

Wu et al. (2026) frame an agent's knowledge of its own memory as metamemory, a term from human memory research. They let Claude Opus 4.6 revise the memory scaffolding of a smaller agent. Scores rose from 25.0 to 47.27 in Crafter, 7.5 to 27.5 in MiniHack and 0.42 to 1.57 in NetHack, and further with training. Revisions were kept only if they improved scores on the same fixed evaluation seeds, so the reported gains are measured on the seeds used for selection. Martin's `global.md`, holding "the model's own rules for using memory", is an instance of the same idea. In the post's test of instructions, four agents writing one shared page kept 41 of 57 graded facts. After Claude rewrote the instructions so that each agent wrote its own page, all 57 survived (Martin, 2026, "Dreaming can focus memory on a specific goal").

## How agent memory is evaluated

**Benchmarks of conversations.** LongMemEval (Wu et al., 2025; the reading note is [[longmemeval-long-term-interactive-memory|LongMemEval]]) has 500 questions written by people. Each comes with a history assembled from the sessions that hold its evidence and unrelated filler sessions; the S setting has about 115,000 tokens per question. The question types test information extraction (single-session-user, single-session-assistant), multi-session reasoning, knowledge updates and temporal reasoning, and a single-session-preference type tests whether a stated preference shapes a personalized answer. Of the 500 questions, 30 are versions of others given a false premise, which test abstention. The evidence sessions were simulated by a model instructed to mention the evidence indirectly, then "manually screened and edited" (Section 3.2). Answers are graded by GPT-4o, whose agreement with human experts the authors report at 90% or more in every setting.

[[evaluating-very-long-term-conversational-memory|LoCoMo]] is older and more disputed. An audit published on GitHub (the locomo-audit repository, accessed 23 December 2026, not peer-reviewed) reports that 99 of its 1,540 gold answers are wrong. It reports that the usual judge accepted 62.81% of vague but on-topic wrong answers. It also reports that the whole conversation in the context of GPT-4.1-mini scored 92.62%, above a published memory system's 92.32%. [[knowledge-stores-and-memory|Knowledge Stores and Memory]] reports the dispute over Zep's LoCoMo numbers.

**Where the failures are.** Long et al. (2026, Section 4.4) replayed 300 probes through memory systems and separated a failure to retrieve the evidence from a failure to use it. Of the 300, 21 (7.0%) were not reached, 220 (73.3%) were reached but not solved, and 59 (19.7%) were solved. With oracle evidence, systems recovered 80.4% to 83.9% of the reached but unsolved probes. The authors call the roughly tenfold ratio of use failures to reach failures "directional", dependent on their retriever (text-embedding-3-small) and judge. Their finding bears on what this page's experiment can show: it measures reach, and in its last part whether a small model passes on what it reached, but never use.

**Benchmarks of learning on a job.** CL-Bench (Asawa et al., 2026, Table 1) scores systems over stateful tasks with programmatic rewards, five rollouts each, with 95% intervals. Its authors find that "naive ICL", the whole history kept in context, "outperforms dedicated continual learning mechanisms" (Section 1). With GPT-5.4, Mem0's normalized gain (20.2 ± 5.9) matched that of keeping the history in context (20.1 ± 9.1). Its normalized reward was lower (15.1 against 20.1), and ACE's gain was 8.6. On their ConvoMem benchmark, Pakhomov et al. (2025) report that keeping the whole history in context did best for roughly the first 30 conversations and stayed viable to about 150, after which retrieval or hybrids were needed.

## What can go wrong

The findings below are reported with the defenses their authors tested, where they tested any; this page does not describe how to carry out an attack.

**Injected memories.** Dong et al. (2026) show that an attacker who can only send queries to an agent can cause records to be written into its memory that later mislead it on a targeted user's queries. Across their agents, the average injection success rate was 98.2% and attack success 76.8%. They discuss four defenses and test one, detection by a GPT-4o judge in the prompt (Section 5.4, Table 5). A prompt aimed at their attack caught 131 of 135 injections on one agent and none on two others; a general prompt caught some (53 of 135 on one agent) at the cost of many false positives (34 of 50 benign queries flagged on another). They argue that the other three (adversarial training, filtering memories by their embeddings, and isolating users or limiting rates) would not stop it. Anthropic's documentation for Managed Agents memory warns that "a successful prompt injection could write malicious content into the store. Later sessions then read that content as trusted memory". It recommends attaching stores read-only where an agent does not need to write; memory versions there are immutable and can be redacted (Anthropic, n.d., accessed 23 December 2026). [[mitigating-the-risk-of-prompt-injections-in-browser-use|Mitigating the Risk of Prompt Injections in Browser Use]] covers injection more broadly.

**Memories applied where they do not belong.** PersistBench (Pulipaka et al., 2026) poses 500 cases. In 200 a stored memory should not leak into an unrelated domain, in 200 it should not make the model agree with the user, and in 100 it should help. A Kimi-K2-Thinking judge agreed with human labels on 78% to 79% of binary decisions ($\kappa$ 0.54 and 0.57 for the two failure types). Each case had three generations, and any failure counted. Across 18 models the median failure rate was 53% for cross-domain leakage and 97.8% for sycophancy (Section 5). As a mitigation, the authors kept only memories above a cosine threshold, swept from 0 to 0.6 with the Qwen-3-8B-Embedding model (Section 6.2). At 0.6, the average failure rate over the models evaluated fell from 50% to 0% for leakage and from 88% to 14% for sycophancy. On the cases where memory should help, it rose from 20% to 97%.

Jain et al. (2026) gathered two weeks of interactions from 38 users, with a GPT-4o judge that agreed with people on 81.5% of 300 responses. Responses generated with memory profiles were associated with increases in agreement sycophancy of 45% for Gemini 2.5 Pro, 33% for Claude Sonnet 4 and 16% for GPT-4.1 Mini, with no significant change for Llama 4 Scout or GPT-5.1 (Section 4.1). The authors suggest that the instruction to personalize, which comes with a profile, may drive more of it than the context does. [[towards-understanding-sycophancy-in-language-models|Towards Understanding Sycophancy in Language Models]] covers sycophancy without memory.

**What deletion leaves.** Saleh et al. (2026, abstract only) studied secrets deleted from an agent's records, across five answering models, with one direct question and retrieval limited to three entries. After deletion, 55% to 75% of secrets could still be recovered from a controlled summary memory and 44% to 71% from generated memories. Controls never exposed to the secret recovered none. Deleting or rebuilding the derived memories recorded as dependent on the deleted item removed exact recovery in their tested settings. Zep's links from relations to episodes (Rasmussen et al., 2025) are the kind of provenance that makes such dependent deletion possible.

## An experiment: finding the evidence in 470 histories

The experiment asks how much each retrieval choice of this page changes whether an agent's memory returns the evidence for a question. It measures retrieval only: no model writes an answer, and no judge grades anything. Only in the last part does a model read sessions, to choose which to name. A memory is one session; a question's candidates are the sessions of its own history.

### What the benchmark's construction allows

LongMemEval's histories are assembled, not recorded. The builders sample unrelated sessions, "randomly insert the evidence sessions in the middle, and assign a plausible timestamp to all sessions" (Wu et al., 2025, Section 3.2). The age of an evidence session is therefore a property of the construction, not of how a real user's facts age. Measured on the 470 questions, evidence sessions sit near the middle of their histories by date. Their mean rank by date, from 0 for the oldest session to 1 for the newest, lies between 0.51 and 0.59 for every question type. Every recency result below tests this construction. Knowledge-update questions are where the construction itself orders the evidence: by the benchmark's design, the later of the two evidence sessions holds the current fact. In 1,305 candidate sessions (70 of them gold, all in temporal-reasoning and knowledge-update questions), the assigned date falls up to 0.99 days after the question's, on the same day; their age is set to 0.

Each history mixes the evidence sessions with filler of three kinds (on average per question: 4.0% evidence, 45.4% simulated sessions about the same simulated user, 25.6% chats from ShareGPT and 25.0% from UltraChat). Simulated sessions share names and topics with the evidence, and public chats do not, so a method that links sessions can raise the evidence partly by telling the sources apart. To measure how much, every arm, split and test was run a second time on a *control pool*: each history cut to its evidence and simulated sessions (16 to 29 sessions per question). The source labels define the pool only; no scorer reads them.

### Setup

- **Data.** LongMemEval_S in its cleaned release, `xiaowu0162/longmemeval-cleaned` on Hugging Face at revision `98d7416c24c778c2fee6e6f3006e7a073259d48f`, file `longmemeval_s_cleaned.json` (MIT license, 277,383,467 bytes, checked by size and SHA-256 in the script). The 30 abstention questions are left out, leaving 470: single-session-user 64, single-session-assistant 56, single-session-preference 30, multi-session 121, knowledge-update 72 and temporal-reasoning 127. Each history has 38 to 62 sessions (median 47); the gold sessions are those the release marks as holding the evidence. The query is the question text alone.
- **Ages.** Days, at minute resolution, from a session's date to the question's, clipped at 0. The power law uses the age plus one day; the exponential uses the age itself.
- **Relevance.** Three scorers. *Exact match*, a stand-in for keyword search with `grep`: the number of distinct query words, lowercased and with stop words removed, that occur as whole words in the session. *BM25* ($k_1 = 1.2$, $b = 0.75$) over Porter stems, with document frequencies and average length taken over the question's own history, which is all the agent's memory holds. *Dense*: cosine similarity with the site's MiniLM encoder (`sentence-transformers/all-MiniLM-L6-v2`, the ONNX export the site serves, mean pooling, unit vectors). Each turn is encoded in windows of 254 word pieces, and a turn's vector is the normalized mean of its windows. A session is scored either by the mean of its turn vectors or by its best turn, chosen on the development part of each split.
- **"Entities".** No tagger is installed, so the script uses a fixed rule: maximal runs of capitalized words, a single word only when it does not start a sentence, leading stop words dropped, kept if the run occurs in at least 2 and at most 1% of the 17,599 unique sessions. The rule catches names and places, and it also catches the title-case headings of lists in the assistant's replies, such as "Get Enough Rest" or "Mental Preparation". What the experiment calls an entity is therefore partly a name and partly a topic heading. A session has a median of 15 kept entities.
- **Recency.** Exponential, $2^{-t/h}$ with $h \in \{1, 7, 30, 90, 365\}$ days. ACT-R, $\ln \sum_j t_j^{-d}$ with $d \in \{0.3, 0.5, 0.7\}$, under two access rules: (i) a session's creation only ("pow1"); (ii) its creation and each strictly later session of the same history that shares an entity with it ("powM"). Under rule (ii) the median session has one access and the mean 1.55.
- **Combination.** Relevance and recency min-max scaled per question and added, $\hat r + w\,\hat c$ with $w \in \{0, 0.1, 0.25, 0.5, 1\}$. The alternative is reciprocal rank fusion, $1/(60 + \text{rank}_r) + w/(60 + \text{rank}_c)$. By Propositions 1 and 2, the decay $d$ under access rule (i) changes nothing under either combiner. The script asserts on every run that those settings give identical rankings; only $h$ and the offset can matter there.
- **Links built in advance.** A graph over a question's sessions. Its edges come either from shared entities, weighted by the sum of the entities' inverse document frequencies within the question, or from each session's five nearest by cosine ("knn"). In the entity graph, 48% of a question's sessions have no edge on average. Personalized PageRank is seeded with the top $m \in \{3, 5\}$ sessions of a seed ranking, weighted by their min-max scaled seed scores. The seed ranking is each split's best relevance-plus-recency setting on the development part ("best-q1"), or BM25 alone for the comparison with query-time arms. The restart probability is $\alpha \in \{0.85, 0.5, 0.15\}$ (the script's "damping" is the probability of following an edge, $1 - \alpha$). The walk divides by degree, as in Proposition 4, with sessions without edges keeping their activation ("fan"). Or it does not ("nofan"): $W$ is then divided by its largest row sum, a scaling that differs from Problem 3's $sW^k$. The final score is $\widehat{\text{seed}} + \beta\, \widehat{\pi}$ with $\beta \in \{0.1, 0.25, 0.5, 1\}$.
- **Feedback at query time.** RM3 on BM25, with 5 or 10 feedback sessions, 10 or 20 expansion terms, and weight $\lambda \in \{0.3, 0.5, 0.7\}$ on the original query. A second hop ("hop") searches BM25 with the query plus the entities of the top 1 or 3 sessions.
- **Supersession.** On the 72 knowledge-update questions, each with exactly two gold sessions, the probability that the newer gold session ranks above the older, a tie counting one half.
- **Measures.** Recall at 5 (the share of a question's gold sessions in its top five) is the primary measure. Also reported are recall at 10, the reciprocal rank of the first gold session (MRR), and the share of questions with every gold session in the top 5 and top 10. Ties are scored as the expected value over a random order of the tied sessions.
- **Splits and tests.** Thirty seeded splits of the 470 questions, 30% for development (141 questions) and 70% for test (329), stratified by type. Every setting is chosen on the development part by recall at 5 and evaluated on the test part. Results are medians over the 30 test parts with the interquartile range in brackets. For each comparison, each question's value is its mean recall at 5 over the splits in which it was a test question. A paired randomization test over the 470 questions (10,000 sign flips, two-sided) gives a $p$-value. Holm's method corrects within two families: ten primary comparisons and five per-type ones, listed in the tables below, separately for the full histories and the control pool. A question counts as paraphrased when fewer than half of its words (after the stop list) appear as whole words in its gold sessions; 51 questions do.

### Hypotheses written down before the full run

The hypotheses were written down on 23 December 2026, before the full run, and revised once before it, after reading how the histories are built. The first version expected recency to help knowledge-update and temporal-reasoning questions and to hurt single-session-assistant ones. The registration, and the later one for the small model below, are kept unchanged in the site's repository in `tools/experiments/knowledge-stores/prereg/`. The registered text, verbatim:

> - H1. Power differs from exponential only in combination: with one access per session, recency alone gives the same order under exp and pow1 (proved on the page; asserted per question), under rank fusion every exp and pow1 setting gives identical rankings, and under min-max d is inert (asserted). These are checks, not findings. Prediction: test 4 small (|mean difference| < 0.01 Recall@5) and not significant; test 5 (re-mentions as accesses, which adds frequency) may differ, direction not predicted. Since re-mentions are counted through entities, powM may carry the same source signal as the entity graph (simulated sessions get more accesses); the control shows how much.
> - H2. Recency (test 3 and the per-type tests): no gain on single-session-user, -assistant, -preference and multi-session questions (dates carry no evidence signal there); any gain there is reported as a construction artifact. On knowledge-update, recency raises the newer gold session above the older (Q3) but need not raise Recall@5 (it can push the older one down); on temporal-reasoning a small gain is possible where hand-set dates make evidence recent. The per-type tests stay two-sided; no direction is predicted for Recall@5. Dev selection is expected to choose w = 0 or small w in most splits.
> - H3. Spreading activation helps multi-session questions most: the per-type gain of ppr-fan over best-q1 is largest on multi-session, and the multi-session test is positive, in the full haystack. Expected weaker in the control; if it vanishes there, the gain is source separation.
> - H4. Exact match trails BM25 (test 1 positive), more on paraphrased questions (the paraphrased test positive and its mean difference larger than on the other questions).
> - No direction predicted for tests 2, 8, 9, 10.
> - Q3: relevance scorers put the newer of the two knowledge-update sessions first about half the time or less; recency arms raise it; recency alone puts it first in every question except where both are dated after the question time (age 0 for both: a tie, counted 1/2).
>
> A hypothesis is supported only by a Holm-adjusted p < 0.05 in the predicted direction; all results, nulls included, are reported, for the full haystack and the control.

### Results

Recall and rank, medians over the 30 test parts [interquartile range]; the last column repeats recall at 5 on the control pool. Picking five sessions at random would give a recall at 5 of about 5/47, roughly 0.11, in the full histories.

| Arm | Recall@5 | Recall@10 | MRR | All gold @5 | All gold @10 | Control Recall@5 |
|---|---|---|---|---|---|---|
| Exact match | 0.846 [0.840, 0.850] | 0.920 [0.916, 0.923] | 0.847 [0.840, 0.849] | 0.747 [0.742, 0.754] | 0.856 [0.850, 0.862] | 0.865 [0.859, 0.869] |
| BM25 | 0.925 [0.920, 0.931] | 0.959 [0.954, 0.962] | 0.919 [0.915, 0.924] | 0.857 [0.849, 0.866] | 0.920 [0.912, 0.924] | 0.936 [0.931, 0.941] |
| Dense | 0.929 [0.924, 0.934] | 0.972 [0.968, 0.975] | 0.916 [0.911, 0.920] | 0.863 [0.851, 0.875] | 0.942 [0.937, 0.948] | 0.956 [0.952, 0.959] |
| Recency alone | 0.153 [0.147, 0.158] | 0.285 [0.278, 0.291] | 0.165 [0.163, 0.170] | 0.065 [0.061, 0.068] | 0.137 [0.131, 0.145] | 0.279 [0.272, 0.285] |
| Best relevance + recency (best-q1) | 0.931 [0.924, 0.937] | 0.970 [0.966, 0.973] | 0.918 [0.909, 0.924] | 0.868 [0.854, 0.886] | 0.941 [0.929, 0.945] | 0.955 [0.951, 0.959] |
| PPR from best-q1, fan | 0.938 [0.933, 0.943] | 0.975 [0.971, 0.976] | 0.911 [0.900, 0.920] | 0.884 [0.878, 0.896] | 0.954 [0.949, 0.960] | 0.960 [0.957, 0.965] |
| PPR from best-q1, nofan | 0.941 [0.936, 0.944] | 0.976 [0.973, 0.981] | 0.922 [0.913, 0.926] | 0.889 [0.884, 0.896] | 0.957 [0.949, 0.963] | 0.962 [0.957, 0.966] |
| PPR from BM25 | 0.940 [0.936, 0.947] | 0.972 [0.968, 0.976] | 0.914 [0.894, 0.925] | 0.892 [0.878, 0.897] | 0.951 [0.946, 0.954] | 0.956 [0.951, 0.958] |
| RM3 | 0.940 [0.934, 0.943] | 0.974 [0.970, 0.975] | 0.896 [0.890, 0.904] | 0.901 [0.894, 0.909] | 0.950 [0.946, 0.954] | 0.951 [0.946, 0.954] |
| Second hop | 0.914 [0.908, 0.921] | 0.957 [0.951, 0.959] | 0.743 [0.728, 0.905] | 0.871 [0.861, 0.881] | 0.930 [0.927, 0.933] | 0.918 [0.914, 0.921] |

Every relevance scorer found most of the evidence: recall at 5 is above 0.84 for all of them, and the differences of interest are around 0.01. Those are smaller than the spread across splits, so only the paired tests over questions resolve them:

| # | Comparison (recall at 5) | Mean difference | Better / worse / same | Holm $p$ | Control: difference, Holm $p$ |
|---|---|---|---|---|---|
| 1 | BM25 − exact match | +0.0787 | 105 / 23 / 342 | 0.0010 | +0.0693, 0.0010 |
| 2 | Dense − BM25 | +0.0025 | 41 / 53 / 376 | 1.0000 | +0.0171, 0.2300 |
| 3 | Best relevance + exponential − best relevance | +0.0017 | 44 / 32 / 394 | 0.8636 | −0.0026, 0.5103 |
| 4 | + power (one access) − + exponential | −0.0012 | 19 / 44 / 407 | 0.4565 | +0.0006, 0.8300 |
| 5 | + power (re-mentions) − + exponential | +0.0039 | 44 / 30 / 396 | 0.4098 | +0.0033, 0.8300 |
| 6 | PPR fan − its seed (best-q1) | +0.0071 | 69 / 25 / 376 | 0.0016 | +0.0061, 0.0735 |
| 7 | PPR nofan − its seed (best-q1) | +0.0096 | 64 / 12 / 394 | 0.0010 | +0.0069, 0.0108 |
| 8 | RM3 − BM25 | +0.0136 | 39 / 22 / 409 | 0.0595 | +0.0141, 0.0328 |
| 9 | Second hop − BM25 | −0.0118 | 36 / 43 / 391 | 0.6371 | −0.0180, 0.1038 |
| 10 | PPR from BM25 − best query-time arm | +0.0023 | 44 / 38 / 388 | 1.0000 | +0.0040, 0.8300 |

| Subset | Comparison | Mean difference | Holm $p$ | Control: difference, Holm $p$ |
|---|---|---|---|---|
| Knowledge-update (72) | + exponential − best relevance | −0.0026 | 0.9449 | −0.0003, 1.0000 |
| Temporal-reasoning (127) | + exponential − best relevance | +0.0024 | 0.8087 | −0.0024, 1.0000 |
| Single-session-assistant (56) | + exponential − best relevance | 0.0000 | 1.0000 | 0.0000, 1.0000 |
| Multi-session (121) | PPR fan − best-q1 | +0.0201 | 0.0005 | +0.0145, 0.0052 |
| Paraphrased (51) | BM25 − exact match | +0.2757 | 0.0005 | +0.2685, 0.0005 |

Mean differences in recall at 5 by type, for every compared pair, are descriptive (full histories; the control's are in the data file under `diff_by_type`). The columns are single-session-user (SSU), -assistant (SSA) and -preference (SSP), multi-session (MS), knowledge-update (KU), temporal-reasoning (TR) and the paraphrased questions:

| Comparison | SSU | SSA | SSP | MS | KU | TR | Paraphrased |
|---|---|---|---|---|---|---|---|
| BM25 − exact match | +0.0287 | +0.0071 | +0.3009 | +0.1140 | +0.0478 | +0.0667 | +0.2757 |
| Dense − BM25 | −0.0320 | 0.0000 | +0.1298 | +0.0036 | −0.0151 | −0.0002 | +0.1465 |
| + exponential − best relevance | 0.0000 | 0.0000 | +0.0147 | +0.0018 | −0.0026 | +0.0024 | +0.0089 |
| + power, one access − best relevance | 0.0000 | 0.0000 | +0.0203 | −0.0017 | −0.0033 | +0.0003 | +0.0073 |
| + power, re-mentions − best relevance | +0.0027 | 0.0000 | +0.0185 | +0.0058 | +0.0018 | +0.0083 | +0.0246 |
| PPR fan − best-q1 | −0.0026 | −0.0009 | −0.0009 | +0.0201 | +0.0071 | +0.0049 | +0.0162 |
| PPR nofan − best-q1 | 0.0000 | 0.0000 | +0.0026 | +0.0264 | +0.0062 | +0.0061 | +0.0205 |
| PPR from BM25 − BM25 | 0.0000 | 0.0000 | +0.0314 | +0.0357 | +0.0035 | +0.0104 | +0.0352 |
| RM3 − BM25 | −0.0014 | 0.0000 | +0.0274 | +0.0385 | +0.0030 | +0.0061 | +0.0282 |
| Second hop − BM25 | −0.0156 | −0.0688 | −0.0041 | +0.0088 | +0.0069 | −0.0168 | −0.0112 |

**Relevance.** BM25 found more evidence than exact keyword matching (test 1), and the margin was five times larger on paraphrased questions (+0.2757) than on the others (+0.0547). On single-session-preference questions, where the question asks for advice and the evidence is a preference stated earlier, the margin was +0.3009. The site's MiniLM encoder and BM25 were level (test 2), with the encoder ahead on preference questions (+0.1298) and behind on single-session-user ones (−0.0320). On development questions the dense family was the best relevance scorer in 20 of the 30 splits, and in the control in all 30.

**Recency.** Adding recency did not change recall at 5 (tests 3 to 5), overall or on any type tested. Development questions mostly chose a small weight: the arm with exponential recency chose $w = 0.1$ in 21 of 30 splits and $w = 0$ in 7. Power-law and exponential recency did not differ (test 4). The checks of Propositions 1 and 2 passed on every run: one-access recency gave the same order under every setting, rank fusion gave identical rankings for every $h$ and $d$, and under min-max scaling $d$ changed nothing. Recency alone was above chance (0.153 against about 0.11, and 0.227 when re-mentions count as uses), a signal that, on the site's reading, the assigned dates and the simulated sessions' re-mentions put into the construction.

**Supersession.** On the 72 knowledge-update questions, the share of questions in which the newer gold session ranked above the older, averaged over each question's test splits:

| Scorer | Newer above older | Scorer | Newer above older |
|---|---|---|---|
| Exact match | 0.556 | BM25 | 0.569 |
| Dense, mean of turns | 0.431 | Dense, best turn | 0.444 |
| BM25 + exponential | 0.681 | BM25 + power, one access | 0.735 |
| BM25 + power, re-mentions | 0.493 | Recency alone | 1.000 |
| Best relevance | 0.484 | Best relevance + exponential | 0.580 |
| Best-q1 | 0.477 | PPR fan | 0.487 |

Relevance alone put the newer fact first about half the time, and the site's encoder less than half. Recency on one access raised the share without changing recall at 5: it reorders the two facts within the top five rather than bringing new evidence in. One-access power beat exponential here mainly through the shape that min-max scaling gives it (Proposition 2); the two arms also chose different settings on development questions. Recency alone ordered every pair correctly, since no knowledge-update pair was clipped to age 0 together. Counting re-mentions as uses reversed the gain, from 0.735 to 0.493 with BM25. The site's own count over the 72 questions shows the older session with more uses than the newer in 59 and as many in 9 (means 2.94 and 1.42), and the newer session sharing a kept entity with the older in 64. A fact's correction thus usually counts as a use of the fact it corrects. That this is the main mechanism is the site's reading of the counts, not something the experiment isolated. Best-q1 most often used the dense encoder (20 of 30 splits), which put the newer fact first less often than BM25 (0.444 against 0.569). Its recency, mostly with re-mentions, did not raise the share (0.477 against 0.484 for the best relevance scorer alone), and PPR seeded from it kept it (0.487).

**Links built in advance.** Personalized PageRank raised recall at 5 over its seed ranking, with or without division by degree (tests 6 and 7), and by most on multi-session questions (+0.0201 for the fan walk; +0.0264 without division). The gain on multi-session questions held in the control pool (+0.0145, Holm $p$ 0.0052), on a pool about half the size, so most of it does not come from separating simulated sessions from public chats. Overall, the walk without division stayed significant in the control (Holm $p$ 0.0108) and the fan walk did not (0.0735). Development questions mostly chose the entity graph (20 of 30 splits for the fan walk, 25 for the walk without division) and the restart probability 0.15 (18 and 21 of 30). Because the entity rule also catches list headings, the graph links sessions that share names and sessions whose assistant replies share headings, which is a form of topical similarity. On the site's reading, part of the gain may come from such headings; the experiment did not separate the two, and a rule that skips headings would be a new experiment. The walk without division did at least as well as the walk with it, the opposite of what Problem 3's hub suggests. The experiment's variant without division scales the whole matrix by its largest row sum rather than spreading raw activation, and with edges that are mostly one or two shared headings, hubs are few; that explanation is the site's, untested.

**Searching again at query time.** RM3 added +0.0136 to BM25, short of significance after correction in the full histories (Holm $p$ 0.0595) and significant in the control (0.0328). PPR from BM25 and the best query-time arm (RM3 in 29 of 30 splits) were level (test 10). The second hop, which adds the entities of the top sessions to the query, lowered recall at 5 by 0.0118 (not significant), and by 0.0688 on single-session-assistant questions. On the site's reading, untested, the top session's headings pulled the query toward its topic.

**The hypotheses, by the registered rule.** H1's checks held, and its prediction for test 4 held: −0.0012, under 0.01 and not significant; test 5 was not significant either. On its last clause, re-mentions added about as much in the control as in the full histories (test 5: +0.0039 and +0.0033), and recency with re-mentions alone scored 0.227 in the full histories and 0.310 in the control, where chance is about 0.22. H2 predicted no gain and no direction, and none of the recency tests rejected; a null prediction cannot be "supported" under the registered rule, so the page reports that the results agree with it. The largest recency difference on an untested type was on single-session-preference questions (+0.0147, 30 questions), which H2 counts as a construction artifact. H3 is supported in the full histories: the multi-session test is positive (Holm $p$ 0.0005), and the multi-session gain is the largest of the six types. The next were knowledge-update (+0.0071) and temporal-reasoning (+0.0049), and the three single-session types were slightly negative. The gain was weaker in the control and did not vanish. H4 is supported: test 1 and the paraphrased test are positive (both Holm $p$ at most 0.001), and the paraphrased difference is larger than on the other questions. The Q3 expectation held for exact match, BM25 and the encoder (0.43 to 0.57), for exponential and one-access recency, which raised the share, and for recency alone (1.000); re-mentions lowered it, which the registration did not anticipate.

### The 5K question traced through the scorers

The running example was chosen by a rule fixed before its result was seen. It is the first knowledge-update question in file order whose two gold sessions get different ranks under BM25, best-q1 and the fan walk, each at the setting split 0 chose. It is question `6a1eabeb`, "What was my personal best time in the charity 5K run?", asked on 25 June 2023 over 40 sessions. The older gold session, dated 23 May (age 33.01 days), mentions a personal best of 27:12 in passing, in a conversation about soccer and tennis. The newer, dated 30 May (age 25.98 days), mentions hoping to beat a personal best of 25:50, the benchmark's answer. Both also mention a tennis tournament "on May 6th" as still to come, a trace of dates assigned after the conversations were written.

- **BM25** ranked the newer session first and the older second.
- **Best-q1** at split 0 (dense, best turn, plus power-law recency with re-mentions, $d = 0.7$, $w = 0.1$, min-max) ranked the older first and the newer second. The two sessions share three kept "entities", all list headings from the assistant's advice: "get enough rest", "mental preparation" and "recovery". Recomputed by the site, the encoder alone already scored the older session slightly higher (0.5621 against 0.5505 for the best turn). The newer session is the older one's only later session sharing a kept entity, so it counts as one of the older session's two uses; without that use the older session still ranks first, and one-access power or exponential recency at the same weight would have put the newer first.
- **PPR with division by degree** at split 0 (seeded from that best-q1, the five-nearest graph, five seeds, restart probability 0.15, $\beta = 1$) kept the older first.

All three put both sessions in the top five, so recall at 5 was 1 for each; only the order of the two facts differed, and the tuned settings put the outdated one first. The control run picked the same question with the same ranks, at different split-0 settings (re-mentions with $d = 0.3$; for PPR, the entity graph, three seeds and restart probability 0.5).

### A small model searching its own memory

The last part of the experiment hands the search to a model. A small instruction-tuned model searches the question's own history, reads sessions, searches again and then names the sessions it would use. The question is whether that reaches the evidence better than one retrieval at the same depth. The design was registered on 23 December 2026, before the full run. A smoke run on 10 questions came first and was used only to fix the parser of the model's replies; the full run followed the registered design without change.

- **Model.** `Qwen/Qwen3-4B-Instruct-2507` at revision `cdbee75f17c01a7cc42f958dc650907174af0554` (Apache-2.0), served by vLLM 0.35.0 on one 16 GB graphics card. Temperature 0, seed 0, at most 512 tokens per reply, one run per arm over all 470 questions. Thirty-two episodes ran at once, and batching can change floating-point results, so the greedy run is not bit-for-bit repeatable at another load. The transcripts are kept, and rescoring them reproduced every number below.
- **Memory and tools.** Each session gets a label S1, S2, ... from a random permutation per question, so neither label nor order reveals a date or a source. *search* returns up to five sessions with a positive score, best first, each with its label, its date and its first 300 characters. The arm *agent-bm25* ranks with the experiment's BM25; the arm *agent-exact* counts the distinct query words present as whole words. *read* returns 2,000 characters of a session from a given offset. *answer* names up to five sessions and ends the episode.
- **Prompt.** The system prompt casts the model as an assistant whose memory is its past sessions with the user, explains the three tools and the form of a call, and asks it to find the sessions that hold the needed information: "Do not answer the question itself." For the answer it asks for "up to 5 sessions, the most useful first", noting that some questions need several sessions: "name every session that is needed". The user message is the question with its date. No examples are given.
- **Budget.** At most 8 search or read calls, and a malformed reply counts as one. After the eighth the model gets one more reply; the answer itself is free.
- **Parsing.** The first call in a reply is taken in one of three forms: inside `<tool_call>` tags, as a bare JSON object with a name and arguments, or as a tool name followed within 20 characters by a JSON object. The second and third forms were added after the smoke run showed the model writing `answer({"sessions": [...]})` and `answer, {...}`.
- **Failures.** A reply with no usable call, an unknown tool or a label that does not exist gets an error message as its tool result and uses up a call; there are no retries. Labels in an answer that are not in the history are dropped, as are duplicates, and only the first five are kept. An episode that ends at the budget without an answer is scored on its last search's results.
- **Scoring.** Recall at 5 against the same gold sessions, with no judge, scored three ways from the same episodes. *Named*, the primary score, counts the sessions the model names. *Filled* adds the sessions it saw, in search results or by reading, in order of first sight until five are listed, so that every arm is scored at the same depth. *First* takes the top five of the model's first search alone, which separates writing a query from searching again. The references are one-shot BM25 and exact match with the question as the query, and best-q1 and the dense encoder as each question's mean over the splits in which it was a test question.
- **Tests.** Seven paired sign-flip tests over questions (10,000 flips, two-sided), corrected by Holm's method as one family. With 10,000 flips the smallest possible $p$ is about 0.0001, which the correction over seven raises to 0.0007.

How the model used its calls, per arm (means per episode, except the counts of episodes and replies):

| Arm | Answered | Ended at the budget | Malformed replies | Calls | Searches | Sessions read | Sessions named | Named fewer than 5 |
|---|---|---|---|---|---|---|---|---|
| agent-bm25 | 399 | 71 | 61 | 6.60 | 3.92 | 1.17 | 2.35 | 362 |
| agent-exact | 418 | 52 | 58 | 6.57 | 4.07 | 1.06 | 2.28 | 376 |

No named session was one the model had not seen. The BM25 arm took 1,458 seconds, with 7,511,552 prompt tokens and 102,959 completion tokens.

Recall at 5 and all gold sessions at 5, overall and by type (SSU, SSA, SSP, MS, KU and TR as in the per-type table above). These are means over the 470 questions, not medians over splits, so the reference rows differ slightly from the results above.

| Arm | Recall@5 | All gold @5 | SSU | SSA | SSP | MS | KU | TR |
|---|---|---|---|---|---|---|---|---|
| agent-bm25, named | 0.767 | 0.617 | 0.734 | 0.929 | 0.767 | 0.711 | 0.674 | 0.820 |
| agent-bm25, filled | 0.947 | 0.894 | 0.984 | 0.964 | 0.867 | 0.934 | 0.993 | 0.926 |
| agent-bm25, first search | 0.938 | 0.870 | 1.000 | 1.000 | 0.900 | 0.912 | 0.993 | 0.881 |
| agent-exact, named | 0.763 | 0.600 | 0.766 | 0.911 | 0.833 | 0.696 | 0.667 | 0.797 |
| agent-exact, filled | 0.926 | 0.857 | 0.938 | 0.982 | 0.933 | 0.904 | 0.972 | 0.890 |
| agent-exact, first search | 0.887 | 0.815 | 0.953 | 1.000 | 0.767 | 0.841 | 0.944 | 0.843 |
| BM25, one shot | 0.925 | 0.857 | 0.984 | 1.000 | 0.833 | 0.890 | 0.993 | 0.877 |
| Exact match, one shot | 0.846 | 0.749 | 0.956 | 0.993 | 0.532 | 0.776 | 0.945 | 0.811 |
| Best-q1 | 0.929 | 0.868 | 0.959 | 1.000 | 0.937 | 0.898 | 0.981 | 0.881 |
| Dense | 0.927 | 0.862 | 0.952 | 1.000 | 0.963 | 0.893 | 0.978 | 0.877 |

| # | Comparison (recall at 5) | Questions | Mean difference | Better / worse | Holm $p$ |
|---|---|---|---|---|---|
| 1 | agent-bm25 − BM25, one shot | 470 | −0.1573 | 26 / 146 | 0.0007 |
| 2 | agent-exact − exact match, one shot | 470 | −0.0832 | 83 / 144 | 0.0007 |
| 3 | agent-bm25 filled − BM25, one shot | 470 | +0.0223 | 32 / 8 | 0.0060 |
| 4 | agent-bm25 − its first search | 470 | −0.1704 | 21 / 149 | 0.0007 |
| 5 | agent-bm25 − best-q1 | 470 | −0.1616 | 58 / 162 | 0.0007 |
| 6 | agent-bm25 − BM25, one shot, multi-session | 121 | −0.1784 | 12 / 55 | 0.0007 |
| 7 | agent-bm25 − BM25, one shot, the three single-session types | 150 | −0.1467 | 2 / 24 | 0.0007 |

**As named, the agent found less.** Every test of the named sessions against a one-shot ranking went against the agent, by 0.08 to 0.18 (tests 1, 2 and 4 to 7). It named 2.35 sessions on average and fewer than five in 362 of 470 episodes. The losses were largest on knowledge-update questions (0.674 against 0.993 for one-shot BM25) and single-session-user questions (0.734 against 0.984), and smallest, 0.06 to 0.07, on temporal-reasoning, single-session-assistant and single-session-preference questions.

**What it saw held more.** Filled to five with the sessions it had seen, the BM25 agent's lists held more of the evidence than one-shot BM25 (test 3: 0.947 against 0.925, better on 32 questions and worse on 8). Its first query alone was close to the question's own (0.938 against 0.925; not tested). Filled to five, agent-exact also did better than one-shot exact match (0.926 against 0.846; not tested).

**The hypotheses.** Two sets of expectations were written down before the run. The session directing the site's work expected the agent to beat one-shot BM25 on multi-session questions (test 6 positive) and to lose on single-session ones (test 7 negative). By the registered rule, the single-session loss was supported (test 7); the multi-session gain was not, and test 6 went significantly the other way. The agent that built and ran the experiment wrote its expectations after the smoke run. It expected the model to name fewer than five sessions in most episodes and, as named, to trail BM25 overall (test 1 negative) and on multi-session questions (test 6 negative); both were supported. It placed most of the loss on multi-session and temporal-reasoning questions, while the largest losses came on knowledge-update and single-session-user ones. It predicted no direction for test 3, which came out positive. It expected the first query to be about as good as the question, which it was, untested. It expected rewritten queries to beat exact match (test 2 positive); that was not supported, since as named the agent trailed exact match by 0.0832.

**Two episodes.** The episodes were chosen by a rule set after the run and not part of the registration, applied as stated. It takes the first multi-session question in file order where the named sessions differ from one-shot BM25's top five and the agent's recall at 5 is lower, and the first where it is higher. Labels are the episode's own.

- **A loss.** Question `0a995998` asks: "How many items of clothing do I need to pick up or return from a store?" It was asked late on 15 February 2023, and its three gold sessions date from earlier that day; one-shot BM25 put all three in its top five. The model searched for "items of clothing pick up return store" and got the three gold sessions as its first three hits. It searched again with "how many" added and got the same five. It then read S13, the third hit, in five consecutive pages of 2,000 characters out of 14,374. The first page holds the evidence ("I still need to pick up my dry cleaning"); the rest is advice on organizing a closet. It answered with S13 alone after 7 calls: recall at 5 of 1/3, where its own search results, filled to five, held all three.
- **A gain.** Question `gpt4_f2262a51` asks: "How many different doctors did I visit?" It was asked on 30 May 2023, and its gold sessions date from 20, 21 and 22 May; one-shot BM25 of the question found one of them, S17. The model searched four times with rewritten queries ("doctors visited", "doctor appointment follow-up", "doctor names mentioned", "doctor appointments and names") and read nothing. Its first search showed S17 and S14, and its second added S11. It answered in the function form that the parser's third rule accepts, `answer({"sessions": ["S17", "S11"]})`: recall at 5 of 2/3 after 4 calls. S14, the third gold session, appeared in three of its four searches and was not named.

**What this run shows.** For one 4B model at temperature 0, with this prompt and budget, in one run: its searches reached more of the evidence than one search with the question, and its final choice named too few sessions to keep it. The loss came between seeing a session and naming it, not in the search. On the site's reading, this is the step that decides what enters the context. A memory helps only once it has been retrieved into the context, and in an agent that retrieves with tools the model itself makes that choice; here the choice, not the search, lost the evidence. It is an earlier counterpart of the finding of Long et al. (2026) that most failures came after the evidence was reached: in this run no answer was written, and the evidence was dropped before it could be used. The prompt asked for "up to 5" sessions; whether a prompt that asked for five, or a larger model, would name more was not tested. The run says nothing about frontier models.

## What is proved here, what is cited, and what the experiment shows

**Proved on the page.** With one access per memory, exponential and power-law recency order memories identically, with the same ties, so any rank-based combination is unaffected by the curve or its parameters (Proposition 1). Under per-question min-max scaling with one access, the ACT-R decay $d$ cancels. The exponential half-life $h$ does not, provided some age lies strictly between the youngest and the oldest (Proposition 2). Adding min-max scaled scores lets a third candidate reverse two others (Proposition 3), and Problem 1 shows that reciprocal rank fusion can be reordered the same way. Personalized PageRank has one solution, the end point of a walk that stops with probability $\alpha$ before each step and takes $(1 - \alpha)/\alpha$ steps on average (Proposition 4). The gamma mixture of exponentials is a power-like curve $(1 + t/b)^{-k}$.

**Cited.** The definitions of agent memory and its layers; Generative Agents' scoring rule; the environmental and ACT-R results on forgetting and the fan effect; HippoRAG, its follow-up and SYNAPSE; the results on units, admission, supersession, rewriting, consolidation, dreaming, reconsolidation, instruction files, metamemory, evaluation and risks. Most are single runs by the authors of the systems tested, often with model graders. Vendor results are reported as their claims, and preprints by a single author or read only in abstract are marked.

**Shown by the experiment.** The conditions are LongMemEval_S (cleaned), 470 questions, evidence retrieval only, dates assigned by the benchmark's builders, and medians over 30 splits. BM25 found more evidence than exact keyword matching, most on paraphrased questions, and the site's encoder and BM25 were level. Recency did not change recall at 5, and power-law and exponential recency did not differ, as the propositions and the construction led us to expect. One-access recency put the newer of two conflicting facts first more often, and counting re-mentions as uses put it first less often. Personalized PageRank raised recall at 5 by about 0.01, most on multi-session questions, and the multi-session gain held when the histories were cut to simulated sessions. RM3 and PageRank were level. A 4B model at temperature 0 that searched and read with tools, in one run, saw more of the evidence than one BM25 search of the question but named too few sessions (2.35 on average), so as named it trailed every one-shot ranking; these Q4 figures are means over the 470 questions from that single run, not medians over splits.

## Terms used on this page

- **Agent memory.** Text an agent keeps outside its context window and its parameters, written during or after its work and read back into the context later.
- **Episodic, semantic, procedural memory.** In the framework of Sumers et al. (2024), stores of past experience, of knowledge about the world and the agent, and of how to act (in the weights or the agent's code).
- **Recency, relevance, importance.** The three scores of Generative Agents: how recently a memory was used, how similar it is to the query, and how significant the model judged it when it was written.
- **Half-life ($h$).** The age at which an exponential recency weight $2^{-t/h}$ has halved.
- **Base-level activation ($B_i$).** ACT-R's measure of how available a memory is from its history of use, $\ln \sum_j t_j^{-d}$, with decay $d$.
- **Fan.** The number of memories associated with a cue; in ACT-R and SYNAPSE, a cue's pull on each memory weakens as its fan grows.
- **Spreading activation.** Passing activation from memories matched by the query to memories linked to them; personalized PageRank is one form.
- **Restart probability ($\alpha$).** In personalized PageRank, the probability that the walk returns to the seeds at each step; PageRank's damping factor is $1 - \alpha$.
- **Supersession.** The replacement of a stored fact by a newer one about the same thing; a store that keeps both must rank the newer first.
- **Consolidation, dreaming.** Offline passes that rewrite, merge, correct or link stored memories between sessions; dreaming is the name Martin's post uses for such passes run by the model.
- **Context collapse.** The loss of content when a model repeatedly rewrites a whole stored context into a shorter one (Zhang et al., 2026).
- **Metamemory.** Knowledge about one's own memory: what it holds and how to use it.

## Worked problems

The problems are the site's own.

**Problem 1 (an irrelevant memory reorders two others).** Three memories have relevance and recency $X = (0.9, 0.3)$, $Y = (0.6, 0.7)$ and $W = (0.5, 0)$. Rank them by $\hat r + \hat c$, each min-max scaled over the candidates. Then add $Z = (0, 0.65)$ and rank again. Do the same with reciprocal rank fusion, $1/(60 + \text{rank}_r) + 1/(60 + \text{rank}_c)$.

*Solution.* Relevance ranges from 0.5 to 0.9, so $\hat r_X = 1$, $\hat r_Y = 0.1/0.4 = 0.25$, $\hat r_W = 0$. Recency ranges from 0 to 0.7, so $\hat c_X = 0.3/0.7 = 0.4286$, $\hat c_Y = 1$, $\hat c_W = 0$. The sums are $X = 1.4286$, $Y = 1.25$, $W = 0$: $X$ first. With $Z$, relevance ranges from 0 to 0.9: $\hat r_X = 1$, $\hat r_Y = 0.6/0.9 = 0.6667$, $\hat r_W = 0.5/0.9 = 0.5556$, $\hat r_Z = 0$. Recency still ranges from 0 to 0.7: $\hat c_Z = 0.65/0.7 = 0.9286$. The sums are $X = 1.4286$, $Y = 1.6667$, $W = 0.5556$, $Z = 0.9286$: now $Y$ is first. $Z$ is the least relevant memory and does not take first place, yet it reverses $X$ and $Y$. It widens the range of relevance, which shrinks the relevance gap between them from 0.75 to 0.3333, less than their recency gap of 0.5714.

Rank fusion does not see the widening of a range, but it is not immune. Without $Z$, $X$ ranks first in relevance and second in recency, and $Y$ the reverse, so both score $1/61 + 1/62 = 0.032522$: a tie. With $Z$, the relevance ranks of $X$ and $Y$ are unchanged, but $Z$ takes second place in recency and pushes $X$ to third. $X$ now scores $1/61 + 1/63 = 0.032266$, while $Y$ still scores 0.032522, so $Y$ wins. Any rule that uses positions can be reordered by a candidate that takes a position between two others.

**Problem 2 (one access against several).** Memory $A$ was used once, 2 days ago. Memory $B$ was used three times, 30, 20 and 10 days ago. Compare them under ACT-R with $d = 0.5$, under exponential recency with $h = 7$ days on the last use, and under the sum of exponential weights over all uses.

*Solution.* ACT-R: $A$ has $2^{-0.5} = 0.7071$, so $B_A = \ln 0.7071 = -0.3466$. $B$ has $30^{-0.5} + 20^{-0.5} + 10^{-0.5} = 0.1826 + 0.2236 + 0.3162 = 0.7224$, so $B_B = \ln 0.7224 = -0.3252$. $B$ ranks first, narrowly: three old uses together outweigh one recent use. Exponential on the last use: $A$ has $2^{-2/7} = 0.8203$ and $B$ has $2^{-10/7} = 0.3715$, so $A$ ranks first. Summed exponential weights: $B$ has $2^{-30/7} + 2^{-20/7} + 2^{-10/7} = 0.0513 + 0.1380 + 0.3715 = 0.5608$, still below 0.8203. The exponential weight of a use 30 days old is $2^{-30/7} = 0.051$, a twentieth of a new use's, while the power weight is $30^{-0.5} = 0.183$. The power law keeps old uses alive enough for frequency to count. This is the case Proposition 1 excludes: with several accesses, the two curves can disagree on the order itself.

**Problem 3 (a hub without division by degree).** A graph over six sessions $S, T, O_1, \dots, O_4$ and one session $U$ that shares an entity with all six: edges $S{-}T$, $S{-}U$, $T{-}U$ and $U{-}O_i$ for each $i$, all of weight 1. Seed all activation at $S$. Compare the activation of $T$ and of each $O_i$ (a) after one and two steps of spreading without division, $sW^k$, and (b) under personalized PageRank with division by degree, for $\alpha = 0.5$ and $\alpha = 0.15$.

*Solution.* (a) One step: $S$ passes 1 to each neighbor, so $T = 1$, $U = 1$ and each $O_i = 0$. Two steps: $T$ passes 1 to $S$ and $U$, and $U$ passes 1 to each of $S$, $T$ and the four $O_i$. So $S = 2$, $T = 1$, $U = 1$ and each $O_i = 1$: the session linked to the seed by a specific entity is level with four sessions that share only the hub. (b) With division, $U$ passes $1/6$ of its activation to each neighbor, and $S$ passes $1/2$ to each of $T$ and $U$. $T$ receives from $S$ and $U$, each $O_i$ only from $U$, so $\pi_T - \pi_{O} = (1 - \alpha)\,\pi_S/2$. Solving $\pi = \alpha s + (1 - \alpha)\pi P$ (seven linear equations) for $\alpha = 0.5$ gives $\pi_S = 0.5571$, $\pi_T = 0.1571$, $\pi_U = 0.2143$ and $\pi_{O_i} = 0.0179$ each. So $T$ has 8.8 times the activation of each $O_i$; check: $0.1571 - 0.0179 = 0.1393 = 0.5 \times 0.5571/2$. For $\alpha = 0.15$, $\pi_S = 0.2715$, $\pi_T = 0.1662$, $\pi_U = 0.3589$ and $\pi_{O_i} = 0.0508$, a ratio of 3.27. The longer walk (5.67 steps on average, Proposition 4) carries more activation through the hub. With 40 unrelated sessions instead of four, the ratio rises to 52 at $\alpha = 0.5$ and 11.52 at $\alpha = 0.15$, since the hub's share is divided among more neighbors.

**Problem 4 (where the two curves cross in steepness).** Compare $2^{-t/7}$ and $t^{-0.5}$. At what age do they fall at the same relative rate? By how much does each fall from age 1 to age 8, and from age 100 to age 107? When does the power weight of a memory aged $t$ halve?

*Solution.* The relative rate of fall is the derivative of the logarithm. For the exponential it is $\frac{d}{dt}\ln 2^{-t/h} = -\ln 2/h$, a constant; for the power law, $\frac{d}{dt}\ln t^{-d} = -d/t$. They are equal at $t^* = d h/\ln 2 = 0.5 \times 7/0.6931 = 5.049$ days. Younger memories lose weight faster under the power law, older ones slower. (With $h = 30$, $t^* = 21.64$ days.) From 1 to 8 days, the exponential weight falls by $2^{7/7} = 2$ and the power weight by $(8/1)^{0.5} = 2.828$. From 100 to 107 days, the exponential still falls by 2 and the power weight by $(107/100)^{0.5} = 1.0344$. The power weight halves when $t'^{-d} = t^{-d}/2$, that is $t' = 2^{1/d}\, t$: at $4t$ for $d = 0.5$, $10.08t$ for $d = 0.3$ and $2.69t$ for $d = 0.7$.

**Problem 5 (how much recency a correction needs).** An older session states a fact with scaled relevance 1 and scaled recency 0.2. A newer session corrects it, with scaled relevance 0.7 and recency 0.9. For which weights $w$ does $\hat r + w\, \hat c$ rank the correction first?

*Solution.* The newer session ranks first when $0.7 + 0.9w > 1 + 0.2w$, that is $0.7w > 0.3$, or $w > 0.3/0.7 = 0.4286$. In general, with the newer session less relevant and more recent, it wins when $w > (\hat r_{\text{old}} - \hat r_{\text{new}})/(\hat c_{\text{new}} - \hat c_{\text{old}})$. At $w = 0.25$ the older fact wins (1.05 against 0.925); at $w = 0.5$ the correction wins (1.15 against 1.1). The threshold depends on the scaled values, and so (Problem 1) on what else is among the candidates. A weight large enough to bring every correction first can also let recent but unrelated sessions crowd out older evidence on questions that are not about change. Yadav (2026, Table 1) measured that cost for a global recency sort, which attempted only 72 of 130 questions. In the site's experiment, the recency weights chosen on development questions were small, and recall at 5 did not change on any question type tested.

## An agent's memory is a ranking over its own past, settled partly before the question is known

An agent's memory helps only through what retrieval brings back into its context. With one access per memory, two recency curves that look different rank memories identically, and under per-question min-max scaling the power-law decay rate drops out (Propositions 1 and 2). What scaling does instead is make each score depend on the other candidates (Proposition 3), as rank fusion's positions can too (Problem 1). Links built in advance carry activation to memories the query never names, but without division by degree a hub passes equal activation to all its neighbors (Problem 3). The published results, mostly single runs by the authors of the systems tested, agree on a direction more than on numbers. Storing everything, rewriting a store wholesale and merging it into summaries all lowered scores where they were tested, and newer facts were often lost to older ones. On LongMemEval_S, with evidence retrieval only and dates the benchmark's builders assigned, BM25 found more evidence than keyword matching, and recency left recall at 5 unchanged. One-access recency put the newer of two conflicting facts first more often, while counting re-mentions as uses did the reverse. Personalized PageRank added about 0.01 to recall at 5, most on multi-session questions, and the multi-session gain held on histories cut to the simulated user's sessions. A 4B model at temperature 0 that searched and read with tools, in one run, saw more of the evidence than one BM25 search of the question, but named too few sessions to keep it, so as named it found less.

The page [[knowledge-stores-and-memory|Knowledge Stores and Memory]] places this subject among other stores of knowledge. The reading notes [[memgpt-towards-llms-as-operating-systems|MemGPT: Towards LLMs as Operating Systems]], [[generative-agents-interactive-simulacra|Generative Agents: Interactive Simulacra of Human Behavior]] and [[the-components-of-agent-memory|The components of agent memory]] report three of the systems in detail. [[retrieval-in-a-loop|Retrieval in a Loop]] and [[deciding-whether-to-retrieve|Deciding Whether to Retrieve]] take up retrieval decided at query time, and [[compacting-conversation-history|Compacting Conversation History]] the context window itself.

## In Python

Recency, the min-max combination and personalized PageRank in NumPy, with the numbers of Problems 1 to 3:

```python
import numpy as np

def exp_recency(ages, h):
    """0.5 ** (age / h): the weight halves every h days."""
    return 0.5 ** (np.asarray(ages, float) / h)

def actr_recency(access_ages, d=0.5):
    """ACT-R base level ln(sum of t ** -d) over one memory's access ages (all > 0)."""
    return np.log(np.sum(np.asarray(access_ages, float) ** -d))

def minmax(x):
    x = np.asarray(x, float)
    span = x.max() - x.min()
    return np.zeros_like(x) if span == 0 else (x - x.min()) / span

def combine(rel, rec, w):
    return minmax(rel) + w * minmax(rec)

def ppr(W, seeds, alpha, normalize=True, tol=1e-12):
    """Personalized PageRank: pi = alpha * s + (1 - alpha) * pi @ P, P = W with rows divided by degree."""
    W = np.asarray(W, float)
    P = W / W.sum(axis=1, keepdims=True) if normalize else W
    s = np.asarray(seeds, float) / np.sum(seeds)
    pi = s.copy()
    while True:
        new = alpha * s + (1 - alpha) * pi @ P
        if np.abs(new - pi).sum() < tol:
            return new
        pi = new

rel, rec = [0.9, 0.6, 0.5], [0.3, 0.7, 0.0]
print(combine(rel, rec, 1).round(4))                        # [1.4286 1.25   0.    ]
print(combine(rel + [0.0], rec + [0.65], 1).round(4))       # [1.4286 1.6667 0.5556 0.9286]

print(round(actr_recency([2]), 4), round(actr_recency([30, 20, 10]), 4))   # -0.3466 -0.3252

W = np.zeros((7, 7))                                        # S, T, U, then four others
for i, j in [(0, 1), (0, 2), (1, 2), (2, 3), (2, 4), (2, 5), (2, 6)]:
    W[i, j] = W[j, i] = 1
print(ppr(W, [1, 0, 0, 0, 0, 0, 0], alpha=0.5).round(4))    # [0.5571 0.1571 0.2143 0.0179 ...]
```

The `ppr` function assumes every node has an edge (no zero row) and is meant only for the small graphs of the problems. With `normalize=False` the iteration does not converge in general; the unnormalized spread of Problem 3 is computed instead as `s @ np.linalg.matrix_power(W, k)`. The numbers of the experiment are computed by `tools/experiments/knowledge-stores/memory-for-language-model-agents.py`, with its module `agentmem.py`, in the site's repository.

## References

- Anderson, J. R., Bothell, D., Byrne, M. D., Douglass, S., Lebiere, C., and Qin, Y. (2004). An integrated theory of the mind. *Psychological Review*, 111(4), 1036–1060. https://doi.org/10.1037/0033-295X.111.4.1036
- Anderson, J. R., and Schooler, L. J. (1991). Reflections of the environment in memory. *Psychological Science*, 2(6), 396–408. https://doi.org/10.1111/j.1467-9280.1991.tb00174.x
- Anthropic (n.d.). Memory. Claude Managed Agents documentation. https://platform.claude.com/docs/en/managed-agents/memory (accessed 23 December 2026).
- Asawa, P., Glaze, C. M., Orlanski, G., Ramakrishnan, R., Xu, B., Biswal, A., Chen, V. S., Sala, F., Zaharia, M., and Gonzalez, J. E. (2026). Continual Learning Bench: Evaluating frontier AI systems in real-world stateful environments. arXiv:2606.05661, version 1.
- Averell, L., and Heathcote, A. (2011). The form of the forgetting curve and the fate of memories. *Journal of Mathematical Psychology*, 55(1), 25–35. https://doi.org/10.1016/j.jmp.2010.08.009. Abstract only.
- Chao, H., Bai, Y., Sheng, R., Li, T., and Sun, Y. (2026). STALE: Can LLM agents know when their memories are no longer valid? arXiv:2605.06527, version 1. Abstract only.
- Dong, S., Xu, S., He, P., Li, Y., Tang, J., Liu, T., Liu, H., and Xiang, Z. (2026). Memory injection attacks on LLM agents via query-only interaction. arXiv:2503.03704, version 5.
- Elsey, J. W. B., Van Ast, V. A., and Kindt, M. (2018). Human memory reconsolidation: A guiding framework and critical review of the evidence. *Psychological Bulletin*, 144(8), 797–848. https://doi.org/10.1037/bul0000152. Abstract only.
- Gloaguen, T., Mündler-Sasahara, N., Müller, M. N., Raychev, V., and Vechev, M. (2026). Evaluating AGENTS.md: Are repository-level context files helpful for coding agents? arXiv:2602.11988, version 3.
- Gutiérrez, B. J., Shu, Y., Gu, Y., Yasunaga, M., and Su, Y. (2024). HippoRAG: Neurobiologically inspired long-term memory for large language models. In *Advances in Neural Information Processing Systems 37 (NeurIPS 2024)*. arXiv:2405.14831, version 3.
- Gutiérrez, B. J., Shu, Y., Qi, W., Zhou, S., and Su, Y. (2025). From RAG to memory: Non-parametric continual learning for large language models. In *Proceedings of the 42nd International Conference on Machine Learning (ICML 2025)*. arXiv:2502.14802, version 2.
- Hu, Y., Wang, Y., and McAuley, J. (2026). Evaluating memory in LLM agents via incremental multi-turn interactions. arXiv:2507.05257, version 4 (28 June 2026), whose wording the page quotes.
- Jain, S., Park, C., Viana, M., Wilson, A., and Calacci, D. (2026). Interaction context often increases sycophancy in LLMs. In *Proceedings of the ACM Conference on Human Factors in Computing Systems (CHI 2026)*. arXiv:2509.12517, version 3.
- Jiang, H., Chen, J., Pan, Y., Chen, L., You, W., Zhou, Y., Zhang, R., Sikora, A., Zhao, L., Abate, Y., and Liu, T. (2026). Synapse: Empowering LLM agents with episodic-semantic memory via spreading activation. arXiv:2601.02744, version 3.
- Kerestecioglu, D., Robsky, A., Vasters, C., Sharma, A., and Kesselman, Y. (2026). Human-inspired memory architecture for LLM agents. arXiv:2605.08538, version 1.
- Li, X., and Croft, W. B. (2003). Time-based language models. In *Proceedings of the Twelfth International Conference on Information and Knowledge Management (CIKM '03)*, 469–475. https://doi.org/10.1145/956863.956951. Read in the CIIR copy.
- Lin, K., Snell, C., Wang, Y., Packer, C., Wooders, S., Stoica, I., and Gonzalez, J. E. (2025). Sleep-time compute: Beyond inference scaling at test-time. arXiv:2504.13171, version 1.
- locomo-audit (n.d.). An audit of the LoCoMo benchmark. GitHub repository dial481/locomo-audit, README. https://github.com/dial481/locomo-audit (accessed 23 December 2026). Not peer-reviewed.
- Long, X., Chen, Z., Zeng, S., Wang, S., Guo, K., and Tang, J. (2026). MemTrace: Probing what final accuracy misses in long-term memory. arXiv:2606.17328, version 1.
- Martin, L. (2026). The components of agent memory. Anthropic, 6 November 2026. https://www.anthropic.com/research/components-of-agent-memory (accessed 23 December 2026).
- McClelland, J. L., McNaughton, B. L., and O'Reilly, R. C. (1995). Why there are complementary learning systems in the hippocampus and neocortex: Insights from the successes and failures of connectionist models of learning and memory. *Psychological Review*, 102(3), 419–457. https://doi.org/10.1037/0033-295X.102.3.419
- Packer, C., Wooders, S., Lin, K., Fang, V., Patil, S. G., Stoica, I., and Gonzalez, J. E. (2023). MemGPT: Towards LLMs as operating systems. arXiv:2310.08560, version 2.
- Pakhomov, E., Nijkamp, E., and Xiong, C. (2025). ConvoMem benchmark: Why your first 150 conversations don't need RAG. arXiv:2511.10523, version 1.
- Pan, Z., Wu, Q., Jiang, H., Luo, X., Cheng, H., Li, D., Yang, Y., Lin, C.-Y., Zhao, H. V., Qiu, L., and Gao, J. (2025). On memory construction and retrieval for personalized conversational agents. arXiv:2502.05589, version 3.
- Park, J. S., O'Brien, J. C., Cai, C. J., Morris, M. R., Liang, P., and Bernstein, M. S. (2023). Generative agents: Interactive simulacra of human behavior. In *Proceedings of the 36th Annual ACM Symposium on User Interface Software and Technology (UIST '23)*. https://doi.org/10.1145/3586183.3606763. arXiv:2304.03442, version 2.
- Pulipaka, S., Chen, O., Sharma, M., Bajwa, T. S., Raina, V., and Sheth, I. (2026). PersistBench: When should long-term memories be forgotten by LLMs? In *International Conference on Machine Learning (ICML 2026)*. arXiv:2602.01146, version 2.
- Rasmussen, P., Paliychuk, P., Beauvais, T., Ryan, J., and Chalef, D. (2025). Zep: A temporal knowledge graph architecture for agent memory. arXiv:2501.13956, version 1.
- Saleh, E., Nahavandi, R., Salarian, S., Bassily, R., and Perrault, A. (2026). AfterDeleteBench: Auditing post-deletion information persistence in LLM agents. arXiv:2610.31366, version 2. Abstract only.
- Song, Y., Wang, Y., Ma, X., Fu, Z., Lin, J., Liu, W., Wang, J., Deng, H., Yu, Y., and Zhang, W. (2026). Retrieval-driven memory reconsolidation for long-term LLM agents. arXiv:2609.16053, version 1.
- Sumers, T. R., Yao, S., Narasimhan, K., and Griffiths, T. L. (2024). Cognitive architectures for language agents. *Transactions on Machine Learning Research*. arXiv:2309.02427, version 3 (the camera-ready text).
- Taatgen, N. A., Lebiere, C., and Anderson, J. R. (2006). Modeling paradigms in ACT-R. In R. Sun (Ed.), *Cognition and Multi-Agent Interaction: From Cognitive Modeling to Social Simulation*. Cambridge University Press. Authors' preprint.
- Wu, D., Wang, H., Yu, W., Zhang, Y., Chang, K.-W., and Yu, D. (2025). LongMemEval: Benchmarking chat assistants on long-term interactive memory. In *International Conference on Learning Representations (ICLR 2025)*. arXiv:2410.10813, version 2.
- Wu, S., Zhu, H., Zhang, Y., Wang, X., and Yeung-Levy, S. (2026). AutoMem: Automated learning of memory as a cognitive skill. arXiv:2607.01224, version 1.
- Xiong, Z., Lin, Y., Xie, W., He, P., Liu, Z., Tang, J., Lakkaraju, H., and Xiang, Z. (2025). How memory management impacts LLM agents: An empirical study of experience-following behavior. arXiv:2505.16067, version 2.
- Yadav, N. (2026). When old facts return: Re-reads, reverts, and the limits of temporal memory. arXiv:2610.07715, version 1. Single-author preprint.
- Yan, S., Yang, X., Huang, Z., Nie, E., Ding, Z., Li, Z., Ma, X., Bi, J., Kersting, K., Pan, J. Z., Schütze, H., Tresp, V., and Ma, Y. (2026). Memory-R1: Enhancing large language model agents to manage and utilize memories via reinforcement learning. arXiv:2508.19828, version 5.
- Ye, C., Liu, Y., Wang, Y., Yu, H., Zhao, Y., Liu, G., McAuley, J., and You, J. (2026). Auto-Dreamer: Learning offline memory consolidation for language agents. arXiv:2605.20616, version 1.
- Zhang, Q., Hu, C., Upasani, S., Ma, B., Hong, F., Kamanuru, V., Rainton, J., Wu, C., Ji, M., Li, H., Thakker, U., Zou, J., and Olukotun, K. (2026). Agentic context engineering: Evolving contexts for self-improving language models. In *International Conference on Learning Representations (ICLR 2026)*. arXiv:2510.04618, version 3.
- Zou, E. (2026). Can an LLM dream? Testing the overfitted brain hypothesis on an agent with text memory. arXiv:2611.21648, version 1. Single-author preprint; abstract only.
