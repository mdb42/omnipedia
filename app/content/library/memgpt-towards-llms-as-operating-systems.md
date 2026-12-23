---
title: MemGPT: Towards LLMs as Operating Systems
summary: Packer and colleagues' preprint treats the prompt as main memory and lets the model page text in and out of a message log and a vector database by function calls, warned when the prompt fills. In v2, with GPT-4, multi-session recall rose from 32.1% to 92.5% against a summary-only baseline, under a generous model judge. Also: document QA and nested lookups, instruction asymmetries, the released code, and later disputes.
tags: agent memory, MemGPT, virtual context management, function calling, archival memory, recall memory, long context, reading note
date: 2023-10-12
authors: Charles Packer, Sarah Wooders, Kevin Lin, Vivian Fang, Shishir G. Patil, Ion Stoica, Joseph E. Gonzalez (UC Berkeley)
source: https://arxiv.org/abs/2310.08560
parent: knowledge-stores-and-memory
---

Packer and colleagues (UC Berkeley; arXiv preprint, October 2023, revised February 2024) propose MemGPT, which treats the prompt as main memory and lets the model page text in and out of a log of every message and a vector database by its own function calls. In v2, on multi-session recall, MemGPT with GPT-4 answered 92.5% correctly against 32.1% for GPT-4 given a summary of earlier sessions (Table 2), graded by an unnamed model judge told to be generous. On 50 document questions it scored 0.72 with GPT-4, one question above the best baseline (read from Figure 5; v1 placed it below GPT-4), and completed nested key-value lookups base models failed (Figure 7). Limits: no repeated runs; v1's numbers differ; MemGPT was told to guess where baselines were told to abstain.

A user tells a chat agent, on 7 February, "fun my bf james baked me a birthday cake". A system alert reports memory pressure, and the agent calls `working_context.append("Birthday is February 7")` and `working_context.append("Boyfriend named James")`. A week later the user says "actually james and i broke up", and the agent calls `working_context.replace("Boyfriend named James", "Ex-boyfriend named James")` (Figures 1 and 4 of the paper, v2). Nothing in the language model changed. The agent kept the facts because it wrote them into a block of its own prompt before older messages were pushed out, and it can correct them because the same functions edit that block.

The paper asks how a model with a fixed context window can behave as if its context were unbounded. The authors give two reasons why a longer window alone is not their answer: self-attention's cost grows quadratically with context length, and "long-context models struggle to utilize additional context effectively", citing Liu et al.'s lost-in-the-middle results (Section 1). Their Table 1 (data collected January 2024) lists windows from 2,000 tokens for the first Llama to 200,000 for Yi-34B-200k, with GPT-4 Turbo at 128,000, and the text notes that an annual report (SEC Form 10-K) "can easily pass the million token mark" (Section 3.2). The answer borrowed from operating systems is **virtual memory**: a program sees more memory than physically exists because the system pages data between fast main memory and slow disk. In **MemGPT** the prompt is main memory, two databases are the disk, and the paging is done by the language model itself, through function calls it chooses to make. The authors describe their main contribution as "a hierarchical tiered memory that uses a long-context LLM as the implementation of main memory" (Section 4).

**Version of record.** The paper exists only as an arXiv preprint (2310.08560). Version 1 was posted on 12 October 2023, the date given above; version 2 on 12 February 2024, still the latest when checked on 22 December 2026. The v2 source uses the ICML 2024 style file in its "accepted" mode, but the paper is not among the 2,610 papers of the ICML 2024 proceedings (PMLR volume 235, checked by title on 22 December 2026), and no other peer-reviewed version was found. This note follows v2, read with its LaTeX source, and reports where v1 differs; the two versions report different numbers for the same task. Section numbers are v2's (Section 2 the design, Section 3 the experiments, Section 4 related work, Section 6 the appendix). The authors' affiliation is given as UC Berkeley. The paper's website links the repository `cpacker/MemGPT`, now `letta-ai/letta` on GitHub. The note's remarks on code refer to two commits of it, named where used. Cite the paper, not this note.

## Terms used in this note

- **Main context.** The paper's name for the prompt tokens: everything "in-context" that the model reads on an inference step (Section 2).
- **External context.** Anything held outside the context window, which "must always be explicitly moved into main context" before the model can use it (Section 2).
- **Recall storage.** The message database: every message and model output, kept "indefinitely" (Section 2.2). The paper calls it recall storage and, in places, recall memory.
- **Archival storage.** "A read/write database storing arbitrary length text objects" (Section 2.2), searched by embedding similarity in the document experiments. In places called archival memory.
- **Working context.** A "fixed-size read/write block of unstructured text, writeable only via MemGPT function calls" inside the prompt (Section 2.1). The appendix's persona prompt calls the same block "core memory".
- **Queue manager** and **function executor.** The two parts of MemGPT that act on the prompt: the first adds messages, logs them and evicts old ones (Section 2.2); the second parses the model's output and runs the function calls in it (Section 2.3).
- **Virtual context management.** The paper's name for the whole technique.

## How the memory works

### The three tiers

MemGPT splits the prompt into three contiguous parts (Section 2.1, Figure 3):

1. **System instructions**, read-only: how MemGPT's control flow works, what each memory level is for, and the schemas of the memory functions, with natural-language descriptions (Section 2.3).
2. **Working context**, read-write by function call only. In conversation it holds "key facts, preferences, and other important information about the user and the persona the agent is adopting".
3. **A FIFO queue** of recent messages: user and agent messages, system messages such as memory warnings, and function calls with their outputs. Its first entry is a system message holding "a recursive summary of messages that have been evicted from the queue".

Outside the prompt are recall storage (the full message history) and archival storage (arbitrary text, including uploaded documents). In the document experiments, archival search ran on PostgreSQL with the pgvector extension and an [[hnsw|HNSW]] index over OpenAI `text-embedding-ada-002` embeddings, by cosine similarity (Section 3.2.1); v1 names Faiss as the similarity search for the same task (v1, Section 3.2.1). The v1 text describes three ways to query external context, by timestamp, by text and by embedding (v1, Section 2.2); v2 does not repeat the list.

### When things are written

- **Every message is logged automatically.** The queue manager appends each incoming message to the queue and writes both it and the model's output to recall storage (Section 2.2). Nothing the model sees is lost; it may only leave the prompt.
- **Eviction is automatic; saving is the model's choice.** When the prompt passes a "warning token count" (the example given is 70% of the window), the queue manager inserts a "memory pressure" warning so the model can use functions to copy important information from the queue into working context or archival storage. At the "flush token count" (example: 100%), the manager evicts a block of messages (example: 50% of the window) and folds them into a new recursive summary (Section 2.2). The percentages are given as examples, and the settings used in each experiment are not stated. In the MemGPT package at the date of v2 (commit `a0139b5`, 12 February 2024), the warning fraction is 0.75 (`MESSAGE_SUMMARY_WARNING_FRAC`) and the warning text asks the model to save important information "immediately by calling function core_memory_append, core_memory_replace, or archival_memory_insert" (`memgpt/constants.py`, checked 22 December 2026).
- **Self-directed edits.** The model may write to working context or archival storage at any time, not only under pressure. In v2 the example figures show the writes after a memory-pressure alert and the correction described above (Figures 1 and 4). v1's figures show a write with no memory warning (a birthday and a favorite cake, v1 Figure 2) and a correction from "I watch horror movies." to "I like romantic comedies." (v1 Figure 4).

### How it is retrieved

Retrieval is a function call the model decides to make, with a query it writes: `recall_storage.search("six flags")` for an earlier conversation (Figure 2), `archival_storage.search("nobel physics", page=2)` for documents (Figure 6). Results are **paginated** so that a search cannot overflow the window; the document-QA figure shows "Showing 10 of 124 results (page 1/13)" (Figure 6), while the package's default page size at commit `a0139b5` is 5 (`RETRIEVAL_QUERY_DEFAULT_PAGE_SIZE`). Retrieved messages are appended to the back of the queue, so they re-enter the prompt as ordinary queue entries (Section 2.2). Ranking inside archival search in the document experiments is the vector index's cosine similarity, with no recency or importance term. The model's own judgment decides when to search, what to search for, and when to stop paging. [[deciding-whether-to-retrieve|Deciding Whether to Retrieve]] and [[conversational-query-rewriting|Rewriting Questions in a Conversation]] study the first two decisions on their own.

### Function chaining and events

MemGPT's inference is driven by **events**: user messages, system messages such as memory warnings, user actions such as a login or a finished upload, and "timed events that are run on a regular schedule", which let MemGPT run "unprompted" (Section 2.4). After each function call the model can set a flag, `request_heartbeat=true`, asking to run again immediately with the function's output in context; without it the processor **yields** and waits for the next external event "(e.g. a user message or scheduled interrupt)" (Section 2.4, Figure 3). Chaining is what allows multi-step retrieval, such as paging through results or following a chain of keys. The function executor parses each output, runs valid calls and feeds back results and errors, such as trying to add to main context "when it is already at maximum capacity" (Section 2.3). The v1 abstract described the design as using "interrupts to manage control flow between itself and the user"; v2's abstract drops the word, and its conclusion keeps "hierarchical memory management and interrupts".

### What enters the context

On every step, the MemGPT model reads the fixed system instructions and function schemas, the current working context, the recursive summary of evicted messages, and the queue of recent messages, including any search results it has pulled in. Everything else is outside until the model asks for it. The v1 text notes the cost of this design: the system instructions and function schemas take part of the window, so fewer documents fit in the prompt at once than for a baseline using the same model (v1, Section 3.2.1).

## What the paper measures and finds

Three OpenAI models were used, as the processor of MemGPT and as baselines without it: `gpt-4-1106-preview` ("GPT-4 Turbo", 128,000 tokens), `gpt-4-0613` ("GPT-4", 8,192) and `gpt-3.5-turbo-1106` (16,385) (Section 3). All are production models accessed through OpenAI's API. The paper reports no repeated runs, variances or confidence intervals for any result.

### Deep memory retrieval (consistency)

**Task** (Section 3.1.1). The Multi-Session Chat dataset (Xu et al. 2021) has chats of five sessions, each "roughly a dozen messages", between crowdworkers playing consistent personas. The authors added a sixth session with one question that refers back to an earlier session, generated by a separate language model told to write a question answerable only from the old chat log, not the persona (prompt in Appendix 6.1.3). The paper does not state the number of questions; Zep's authors later describe the task as 500 conversations (Rasmussen et al., 2025, Section 4.2).

**What was varied.** The baseline model saw "a lossy summarization of the past five conversations"; MemGPT had the full history in recall storage, reachable by paginated search.

**Grading.** An LLM judge labeled each answer CORRECT or WRONG against the gold answer (prompt in Appendix 6.1.2). Neither version names the judge model; the text cites work showing that GPT-4 agrees highly with human evaluators, which implies but does not state that GPT-4 was the judge, and the paper reports no validation of its own judge ([[language-models-as-judges|Language Models as Judges]] sets out what such a check measures and how a judge's errors bias a score). The judge prompt tells it to "be generous with your grading - as long as it touches on the same topic as the gold answer, it should be counted as CORRECT", and counts "I'm sorry, I don't remember" as wrong. ROUGE-L recall is also reported, because answers were longer than the gold labels.

**Results** (Table 2, v2). With each of the three models, MemGPT answered more questions correctly than the same model given the summary; the largest gap was with GPT-4 (92.5% against 32.1%). The table also gives ROUGE-L recall:

| Model | Accuracy | ROUGE-L (R) |
|---|---|---|
| GPT-3.5 Turbo | 38.7% | 0.394 |
| + MemGPT | 66.9% | 0.629 |
| GPT-4 | 32.1% | 0.296 |
| + MemGPT | 92.5% | 0.814 |
| GPT-4 Turbo | 35.3% | 0.359 |
| + MemGPT | 93.4% | 0.827 |

**Version 1 reported different numbers for the same task.** v1's Table 2 names its models only as "gpt-3.5" and "gpt-4" and uses different baseline variants: non-oracle baselines from 55.6% to 79.2% (GPT-3.5 and GPT-4, given a summary of sessions 1 to 5 or a summary of sessions 1 to 4 plus session 5 verbatim; GPT-4 with the summary of sessions 1 to 5 scored 63.0%), MemGPT 82.4% (ROUGE-L recall 0.743), and oracle baselines given the gold personas at 70.0% and 79.8%, with MemGPT given persona and recall at 84.0% (v1, Section 3.1.2). In v2 the comparable figures are 32.1% for GPT-4 with a summary and 92.5% for MemGPT with GPT-4. v2 does not mention or explain the change; the baseline prompt printed in v2's appendix (see "The instructions used" below) is one candidate difference, but the paper does not say whether v1 used it.

### Conversation opener (engagement)

**Task** (Section 3.1.2). MemGPT writes the first message of the next session so that it draws on what is known about the user. Openers were scored by similarity to the gold persona statements (SIM-1, the closest persona fragment; SIM-3, the mean of the top three) and to the human-written opener (SIM-H). The similarity measure (embedding model) is not named.

**Results** (Table 3, v2): human opener 0.800 / 0.800 / 1.000; MemGPT with GPT-3.5 Turbo 0.830 / 0.812 / 0.817; with GPT-4 0.868 / 0.843 / 0.773; with GPT-4 Turbo 0.857 / 0.828 / 0.767 (SIM-1 / SIM-3 / SIM-H). There is no baseline without MemGPT in v2. The text says "storing information in working context is key to generating engaging openers", a sentence carried over from v1, where it was supported by an ablation (v1 Table 3: with working context and recall storage, CSIM-1 0.817; working context only 0.820; recall storage only 0.749). v2 drops the ablation table but keeps the sentence. v1 gave the human opener 0.823 on CSIM-1, where v2 gives 0.800. A higher similarity to persona statements than the human opener's means the opener mentions more persona facts; whether that makes it more engaging was not judged by people.

### Multi-document question answering

**Task** (Section 3.2.1), from Liu et al. (2023): questions from NaturalQuestions-Open, Wikipedia from late 2018 as the corpus, and a retriever that ranks passages by `text-embedding-ada-002` similarity. Baselines receive the top $K$ passages in the prompt, truncated to fit when $K$ is large; MemGPT has the whole corpus in archival storage and pages through search results itself. A subset of 50 questions was sampled (v1 says "a subset of 50 questions for each point in the graph"). An LLM judge was meant to require both the answer and the supporting document text (Appendix 6.1.5; see the released code below for how it was applied).

**Results** (Figure 5, which prints no values; all values here are read from the figure by this note, where the plotted points fall on multiples of 0.02, one question in 50). MemGPT is drawn as a horizontal line, at 0.72 with GPT-4 and GPT-4 Turbo and 0.40 with GPT-3.5: one measured accuracy per processor, drawn across every $K$, because MemGPT reads the whole corpus whatever $K$ the baselines get. GPT-4 as a baseline goes from 0.42 at one document to a peak of 0.70 at 10 and falls to 0.12 at 200 as truncation removes text; GPT-4 Turbo stays between 0.56 and 0.68 from 10 to 200 documents (0.56 at 200); GPT-3.5 Turbo peaks at 0.56 and ends at 0.28. MemGPT with GPT-4 is thus above every baseline point, by 0.02 (one question in 50, in a single run) at GPT-4's peak, and MemGPT with GPT-3.5 is below its own baseline at 4 of the 7 document counts (5 to 50). The caption calls MemGPT's performance "unaffected by increased context length". The authors observe that the gold document "often appears outside of the first dozen retrieved results" and that MemGPT "will often stop paging through retriever results before exhausting the retriever database" (Section 3.2.1). v1 added that MemGPT sometimes paused to ask the user to narrow the query and that "these questions are counted as failed answers", and that MemGPT had "a lower average accuracy than GPT-4" because its instructions occupy part of the window (v1, Section 3.2.1); v2 does not repeat either point.

### Nested key-value retrieval

**Task** (Section 3.2.2), a new variant of Liu et al.'s synthetic task: 140 key-value pairs of 128-bit UUIDs (about 8,000 tokens, the GPT-4 baseline's window), where a value may itself be a key, so the answer needs up to several lookups in sequence. Thirty ordering configurations were sampled (the text does not say whether per level). The text says nesting levels run from 0 to 4; Figure 7 plots levels 0 to 3.

**Results** (Figure 7, values read from the figure by this note). MemGPT with GPT-4 was correct at every plotted level (1.0). MemGPT with GPT-4 Turbo fell to about 0.7 at level 2 and 0.6 at level 3. The baselines collapsed: GPT-3.5 reached 0 at level 1; GPT-4 was about 0.3 at level 1 and 0 at level 3; GPT-4 Turbo about 0.5 at level 1 and 0 at level 3. MemGPT with GPT-3.5 fell like the baselines (about 0.2 at level 1), although the text groups it with GPT-4 Turbo as beginning "to drop off in performance at 2 nesting levels". v1 said GPT-4 reached 0 "by 4 nesting levels" (v1, Section 3.2.2); v2 says by 3.

Where the key-value pairs were held is described two ways in the paper. The text says MemGPT with GPT-4 performs the lookup "by accessing the key-value pairs stored in main context repeatedly via function queries" (Section 3.2.2; v1 says "main memory"). The example figure shows it issuing one `archival_storage.search` per key until a search returns only one result, "indicating that it is not also a key" (Figure 8), and the task persona tells it the answer "will ALWAYS be in your archival memory" (Appendix 6.1.6). The released experiment script settles it for the code: the pairs are inserted into archival storage, searched by text (next section).

## How the released experiment code differs from the paper

The scripts for the document and key-value tasks were added to the repository on 28 March 2024 (commit `0f38548`, "Add nested KV and doc QA experiment scripts for paper"), six weeks after v2; whether these exact scripts produced the figures is not stated. Checked on 22 December 2026, they differ from the paper's description in five places:

- **Document-QA scoring.** `llm_judge_doc_qa.py` first checks whether any gold answer string appears in the response. If one does, the response is scored correct with no judge and no check of the document text, even if it also says "INSUFFICIENT INFORMATION"; a response with no gold string that contains "INSUFFICIENT INFORMATION" is scored incorrect; only the rest go to the LLM judge, which is `gpt-4-0613`. The paper says the judge was used to ensure that "the answer is properly derived from the retrieved documents" (Section 3.2.1); in the code that check applies only to responses the string match missed. A commented-out prompt for detecting invented documents carries the note "did not end up using since no cases of cheating were observed".
- **What MemGPT is scored on.** For MemGPT the script takes the last message MemGPT generated as its reply, and MemGPT is run once per model with no document count, consistent with the single flat line in Figure 5.
- **Document-QA sample.** `doc_qa.py` takes the first 50 questions of one file of Liu et al.'s data (`cutoff = 50`) for every model and document count, so all points of Figure 5 share one question set; v1 had described a random sample "for each point in the graph". The evaluation script also scores baselines at 700 documents, which Figure 5 does not plot.
- **Key-value search.** `nested_kv.py` replaces archival search with text search ("we temporarily override archival memory search with text search for this experiment"), because the UUIDs are "out of distribution for the embedding model", and inserts the pairs without embeddings. The task therefore did not test embedding retrieval.
- **Key-value samples.** The script's docstring repeats the paper's 30 orderings, but its runner, `run.sh`, loops over 11 seeds (0 to 10) for nesting levels 4 to 1. Every value plotted in Figure 7 is a multiple of 0.1, which 11 samples per point cannot give (0.5, for one, is not a whole number of elevenths); the values fit 10 samples per point better than 30. This inference is the note's.

No script for the two chat tasks is in that commit, so the DMR judge model stays unnamed.

## The instructions used

Each task used a written persona or preprompt, printed in Appendix 6.1 ("edited for brevity", the authors say); the full prompts are in the released code.

- **Chat persona** (MemGPT, DMR; Appendix 6.1.1): it tells the agent to stay in role, never to say it is an AI, and "If the user asks me a question, I should reply with a best guess using the information in core memory and conversation_search."
- **Chat baseline preprompt** (DMR; Appendix 6.1.1): the summary of prior conversations, followed by "If you do not have enough information to answer the question, reply 'NO ANSWER'."

The two DMR conditions therefore differ in instruction as well as in memory: MemGPT is told to guess, the baseline is told to abstain, and the generous judge scores an abstention as wrong. The paper does not discuss this difference or test either condition with the other's instruction; the observation is this note's.

- **Document QA** (Appendix 6.1.4): MemGPT is told "The answer to the users question will ALWAYS be in your archival memory, so remember to keep searching if you can't find the answer." Baselines are told to reply "INSUFFICIENT INFORMATION" if no document contains the answer, and that "Your response will only be considered correct if you provide both the answer and relevant document text, or say 'INSUFFICIENT INFORMATION'". The judge prompt (Appendix 6.1.5) and the released scorer both count that reply as incorrect. Baselines were thus told an abstention could count as correct, and it never did; this observation is also the note's.
- **Nested KV** (Appendix 6.1.6): the MemGPT persona adds "DO NOT STOP SEARCHING UNTIL YOU VERIFY THAT THE VALUE IS NOT A KEY." The baseline prompt explains the nested lookup with an example.

How the model manages memory is itself governed by instructions: the system prompt's description of the memory hierarchy and the function schemas are, in the authors' words, how "self-directed editing and retrieval" is implemented (Section 2.3). Their wording is not printed in the paper and was not varied.

## Later work on the reported results

Two later papers by authors of competing memory products report MemGPT numbers. Both are vendors' papers on arXiv; this note reports them and does not adjudicate.

- **Zep on deep memory retrieval** (Rasmussen et al., 2025, Section 4.2, Table 1). Zep's authors cite MemGPT's 93.4% with GPT-4 Turbo and its baseline's 35.3%, and report their own runs on the same task: 94.4% for GPT-4 Turbo given the full conversation, 78.6% given session summaries, and 94.8% for Zep. Their runs used `gpt-4-turbo-2024-04-09`, a later checkpoint than MemGPT's `gpt-4-1106-preview`, graded by an LLM judge. They argue that each conversation "contains only 60 messages, easily fitting within current LLM context windows", that the questions are "single-turn, fact-retrieval questions", and that many are ambiguously phrased. They also report that they could not reproduce MemGPT's results with gpt-4o-mini "due to insufficient methodological details", and that their attempt to run MemGPT on LongMemEval, by adding the messages to archival storage, produced no successful answers (Section 4.3.1).
- **Mem0 on LoCoMo** (Chhikara et al., 2025, Section 3, Table 1 and Appendix A). Mem0's authors list MemGPT among "established" LoCoMo baselines with F1 scores taken from earlier publications "where gpt-4o-mini was used" (single-hop 26.65, multi-hop 9.15, open-domain 41.04, temporal 25.52), without a judge score. Mem0's judge prompt adapts "elements from the prompt released by Packer et al.", "generous" instruction included (Appendix A), so the grading choice described above carried into Mem0's LoCoMo scores.

## Limitations and open questions

- **No peer review**, and numbers changed between versions without explanation.
- **No repeated runs**, no variances, an unstated number of DMR questions, 50 document-QA questions, and a recall test whose conversations, Zep's authors argue, fit in current context windows (see "Later work on the reported results").
- **Model-graded results.** DMR is graded by a language model the paper does not name, with instructions to be generous; document QA, in the released code, by a string match first and `gpt-4-0613` only for responses the match missed; openers by a similarity score whose model is not named. No validation against human judgment is reported.
- **Instruction asymmetries** between MemGPT and baselines in DMR and document QA (see "The instructions used").
- **Dependence on strong function calling.** v1's limitations section (v1, Section 5.1) reported that GPT-4 models "rarely made syntactic or semantic errors" on the MemGPT functions, while GPT-3.5 and Llama 2 70B variants "consistently generated incorrect function calls" or invented functions; v2 drops the section, but its results show the same pattern (MemGPT with GPT-3.5 at about 0.40 on document QA, and the text attributes this to "its limited function calling capabilities", Section 3.2.1).
- **Stopping early.** The model ends searches before exhausting relevant results (Section 3.2.1), so retrieval depth is a model decision with no guarantee.
- **What is not tested.** Writes to working context and archival storage are illustrated by examples, not evaluated: there is no measurement of what the model chose to save under memory pressure, whether saved facts were correct, or how the recursive summary degrades over time. [[compacting-conversation-history|Compacting Conversation History]] takes up the last of these: it derives how many summaries a fact has passed through as a function of its age in tokens and measures, with two small open models, what share of planted facts survives each pass.

## Research questions

1. **How much of the DMR gap is instruction rather than memory?** Running the baseline with MemGPT's "best guess" instruction, and MemGPT with the baseline's abstention instruction, would separate the two.
2. **What does the model save under memory pressure?** Logging every write to working context and archival storage over long chats, and checking each against the conversation, would give the precision and recall of self-directed saving.
3. **When does the model stop searching?** Recording the rank of the gold passage against the last page MemGPT read, over many questions, would measure how early stopping limits document QA.
4. **Do the reported gains hold with repeated runs and human grading?** Repeating DMR with several seeds and a human-validated judge would give intervals for Table 2.
5. **Does a fixed retrieval rule do as well as model-chosen paging?** Comparing MemGPT's self-directed search with a fixed rule that always inserts the top recall results before answering would show what the model's choices add.
6. **Does the document-QA comparison hold under the scoring the paper describes?** Rescoring the released outputs with the judge alone, requiring the supporting document text for every response, and once with abstentions counted as correct for baselines, would show how much the string match and the abstention rule move Figure 5.

## How it connects

- **Other memory systems in the library.** [[mem0-scalable-long-term-memory|Mem0]] has a model decide whether each extracted fact is added, updated, deleted or left alone (Chhikara et al., 2025, Section 2), a narrower form of the self-directed editing here; [[longmemeval-long-term-interactive-memory]] and [[evaluating-very-long-term-conversational-memory]] are later benchmarks of the multi-session recall that DMR probes. These connections are the note's.
- **Among the notes written with it.** [[generative-agents-interactive-simulacra]] retrieves by a fixed score over every record, where MemGPT lets the model issue queries; MemGPT's related-work section cites that paper as adding memory to language models and using the model as a planner (Section 4). [[reflexion-language-agents-with-verbal-reinforcement-learning]] keeps a small memory always in the prompt, close to MemGPT's working context without the external tiers. [[cognitive-architectures-for-language-agents]] does not discuss MemGPT, but its terms fit: main context as working memory, recall storage as episodic memory, archival storage as semantic memory, and memory edits as learning actions; this mapping is the note's.
- **In the library.** Archival search is dense retrieval ([[sentence-and-passage-encoders]], [[hnsw]]) inside a model-controlled loop, the pattern surveyed in [[retrieval-in-a-loop]]; the paper's own related work places it beside FLARE, which lets the model decide when and what to retrieve, and beside WebGPT's pagination (Section 4). The document-QA collapse of truncating baselines is the effect discussed in [[assembling-the-context]], the home on this site of Liu et al.'s position results. Retrieving into a bounded window, against reading everything in a larger one, is costed per query in tokens, prefill compute and price in [[long-context-versus-retrieval|Long Context versus Retrieval]]. [[the-components-of-agent-memory]] credits researchers at Letta and UC Berkeley with sleep-time compute, and describes later practice in which an agent writes memory notes and an offline pass reorganizes them. These connections are the note's.

## What paging by the model buys

MemGPT's design moves the decision of what to keep and what to fetch from a fixed rule into the model's own function calls. On the tasks the paper measured, that choice paid off where the answer had to be found, not remembered in summary: with GPT-4 as the processor, searching the full message history beat reading a summary on multi-session questions (92.5% against 32.1%), and repeated lookups completed nested keys that GPT-4 alone lost. The same choice is also its limit. The model stops paging early, with a weaker function caller (GPT-3.5) MemGPT falls below its own baseline at most document counts on document QA, and what the model saved under memory pressure was never measured. The gains are reported from single runs, under instructions and scoring that differ between MemGPT and its baselines, and in Zep's later runs, with a newer GPT-4 Turbo checkpoint and Zep's own judge, giving the model the full conversation scored 94.4% on the same recall task, above MemGPT's reported 93.4%. [[compacting-conversation-history|Compacting Conversation History]] measures what the recursive summary loses; [[mem0-scalable-long-term-memory]] and [[longmemeval-long-term-interactive-memory]] carry model-managed memory into larger benchmarks.

## References

- Packer, C., Wooders, S., Lin, K., Fang, V., Patil, S. G., Stoica, I., and Gonzalez, J. E. (2023). MemGPT: Towards LLMs as operating systems. arXiv:2310.08560. Version 2 (12 February 2024) with its LaTeX source; version 1 (12 October 2023) for comparison.
- Letta (formerly MemGPT). Source repository, `letta-ai/letta` on GitHub: commit `a0139b5` (12 February 2024) for package defaults and commit `0f38548` (28 March 2024) for `paper_experiments/`. Accessed 22 December 2026.
- Rasmussen, P., Paliychuk, P., Beauvais, T., Ryan, J., and Chalef, D. (2025). Zep: A temporal knowledge graph architecture for agent memory. arXiv:2501.13956. Version 1 (20 January 2025).
- Chhikara, P., Khant, D., Aryan, S., Singh, T., and Yadav, D. (2025). Mem0: Building production-ready AI agents with scalable long-term memory. arXiv:2504.19413. Version 1 (28 April 2025).
- Liu, N. F., Lin, K., Hewitt, J., Paranjape, A., Bevilacqua, M., Petroni, F., and Liang, P. (2023). Lost in the middle: How language models use long contexts. arXiv:2307.03172. Cited from Packer et al. (2023).
- Xu, J., Szlam, A., and Weston, J. (2021). Beyond goldfish memory: Long-term open-domain conversation. arXiv:2107.07567. Cited from Packer et al. (2023).
