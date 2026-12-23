# Preregistration Q4: a small model that searches and reads its memory (for `memory-for-language-model-agents`)

Written 2026-12-23 before the full Q4 run. Only smoke runs on 10 questions were made (the first question of each type
in turn, in file order). They were used to fix the tool-call parser (see "Output parsing") and nothing else. Nothing
below changes after "go"; any change is reported in the memo with its reason. Q1-Q3 (PREREG.md) and their results
file are untouched.

Code: `--q4` mode of `WT/tools/experiments/knowledge-stores/memory-for-language-model-agents.py` (functions `q4_*`,
class `Memory`). Results go to `data/memory-for-language-model-agents-q4.json`. Episodes are cached one per line in
`%TEMP%\agent-memory-cache\q4-1-<arm>.jsonl`, with the full transcripts.

## Model and serving
- `qwen3-4b-instruct-2507`, Hugging Face `Qwen/Qwen3-4B-Instruct-2507` @ cdbee75f17c01a7cc42f958dc650907174af0554
  (Apache-2.0), served by vLLM 0.35.0 through `tools/vllm/run.py serve qwen3-4b-instruct-2507 -- --max-model-len 16384
  --gpu-memory-utilization 0.88`. run.py holds the GPU lock and adds `--seed 0 --enable-prefix-caching`.
- Requests go to `http://127.0.0.1:8000/v1/chat/completions` with temperature 0, seed 0 and max_tokens 512, using
  the model's own chat template.
- 32 episodes run concurrently (one request at a time within an episode). Batching can change floating-point results,
  so a greedy run is not bit-for-bit repeatable at another load. One run per arm, no repeats. The transcripts are kept,
  so the scores can be recomputed from them.

## Questions
All 470 non-abstention questions, in both arms. At the smoke run's pace, the expected runtime is about 15-25 minutes
per arm, under an hour in all (see the message). If an arm fails to finish, the reported subset is the questions
completed, stated as such.

## The memory and the tools (per question: its own haystack only)
- Labels: each session gets a label S1..Sn from a per-question random permutation (`random.Random("q4-labels-<id>")`),
  so neither labels nor haystack order carry the date or the source.
- `search {"query": ...}`: returns up to 5 sessions with a positive score, best first, ties by label number.
  - Arm **agent-bm25** scores with the script's BM25 (k1 1.2, b 0.75, stats over the haystack, query stems).
  - Arm **agent-exact** scores by the number of distinct query words present as whole words (grep-like).
  - Each hit is shown as `S12 (date): ` plus the first 300 characters of the session (turns as `[user] ...`
    `[assistant] ...`, whitespace collapsed). With no hit, the result is "No session matches this query."
- `read {"session": "S12", "offset": 0}`: 2,000 characters of the session text (roles labelled), with its date,
  "characters a-b of N", and "Call read with offset b for more" when more text remains.
- `answer {"sessions": [...]}`: ends the episode.
- Each tool result is sent as a user message `<tool_response>\n...\n(Calls left: n.)\n</tool_response>`. After the last
  call the note reads "(No calls left: call answer now.)".

## Budget
At most 8 search or read calls. A malformed reply counts as a call. After the 8th call the model gets one more reply.
If that reply is not an answer, the episode ends with "budget". The answer call itself is free.

## Prompt (verbatim)
System (agent-bm25; agent-exact replaces the method phrase as shown below):

    You are a personal assistant with a long-term memory: the record of your past chat sessions with this user, each labelled S1, S2, ... and dated. You cannot see the sessions until you search or read them. Your task is to find the sessions that contain the information needed to answer the user's question. Do not answer the question itself.

    You have three tools. Call exactly one tool in each reply, written as
    <tool_call>{"name": "TOOL", "arguments": {...}}</tool_call>
    and nothing else.

    - search, arguments {"query": "some words"}: returns up to 5 sessions that match the query, best first, ranked by keyword relevance (BM25: rarer words and repeated matches count more), each with its label, its date and its first 300 characters.
    - read, arguments {"session": "S12", "offset": 0}: returns 2,000 characters of that session's text, starting at the offset.
    - answer, arguments {"sessions": ["S12", "S3"]}: ends the task. Name up to 5 sessions, the most useful first. Some questions need information from several sessions (for example to count events, compare dates or see how something changed): name every session that is needed.

    You may make at most 8 search or read calls before you answer.

agent-exact method phrase: `ranked by how many of your query's words appear in the session as whole words (like grep)`.

User: `Question (asked on {question_date}): {question}`, with the dataset's date string. No examples; no answer is
asked for.

## Output parsing
The first tool call in a reply is taken, trying these forms in order:
1. `<tool_call>{JSON with "name" and "arguments"}</tool_call>` (the closing tag may be missing).
2. A bare JSON object with "name" and "arguments".
3. A tool name followed within 20 characters by a JSON object of its arguments, as in `answer({...})` or
   `answer, {...}`.

Forms 2 and 3 were added after the smoke run showed the model writing `answer({"sessions": [...]})` and
`answer, {...}`.

## Failure handling
- **Malformed reply** (no parseable call, unknown tool, a read of a label that does not exist): an error message goes
  back as the tool response and the reply counts toward the budget. There are no retries.
- **Answer arguments:** labels not in the haystack are dropped, duplicates are dropped, and only the first 5 are
  kept.
- **Budget exhausted without an answer:** the last search's results (up to 5) stand in for the answer, or nothing if
  the model never searched.
- **Fewer than 5 sessions named:** scored as named (primary). The secondary "filled" score adds the sessions the
  model saw (search hits and reads, in order of first sight) up to 5.

## Scoring
- Recall@5 of the evidence sessions (`answer_session_ids`) and all-evidence@5, per question, overall and per type.
  No judge.
- Variants scored from the same episodes:
  - **named** (primary)
  - **filled** (k equalized at 5)
  - **first**: the top 5 of the model's first search query, through the same tool. This separates writing the query
    from iterating.
- One-shot arms at the same k on the same questions, from the Q1 machinery (recomputed in the same run):
  - bm25 and exact with the question as the query, fixed with no tuning, so their per-question values are exact
  - best-q1 and dense, each question's mean over the Q1 splits where it was a test question
- Recorded per arm: ends (answer or budget), malformed replies, mean calls, searches, reads, sessions named, episodes
  naming fewer than 5, named sessions never seen, tokens, and the wall time.

## Tests
These are paired per-question Recall@5 differences: two-sided sign-flip randomization, 10,000 flips, `default_rng(0)`,
p = (b + 1)/10,001. Holm is applied over this Q4 family of 7:
1. agent-bm25 vs bm25 (one shot)
2. agent-exact vs exact (one shot)
3. agent-bm25-filled vs bm25
4. agent-bm25 vs agent-bm25-first
5. agent-bm25 vs best-q1
6. agent-bm25 vs bm25 on multi-session questions (121)
7. agent-bm25 vs bm25 on single-session questions (user, assistant and preference pooled: 150)

## Hypotheses (before the run)
- **Main session's guess, on record:** the agent beats one-shot BM25 on multi-session questions (test 6 positive)
  and loses on single-session ones (test 7 negative).
- **Mine, from the smoke run:**
  - The agent names fewer than 5 sessions in most episodes. As named, it trails one-shot BM25 overall (test 1
    negative), and most of the loss is on multi-session and temporal questions, where it names one session when two or
    more are needed. So test 6 may come out negative, against the main session's guess.
  - Filled to 5, it is close to BM25 (test 3, no direction).
  - Its first query alone is about as good as the question itself, since it mostly copies the question's words.
  - Against exact match, the agent's rewritten queries help (test 2 positive), because exact match benefits most from
    choosing words.
- A hypothesis is supported only by a Holm-adjusted p < 0.05 in its direction. Every result is reported. Q4 measures a
  4B model at temperature 0 with this prompt; it says nothing about frontier models.
