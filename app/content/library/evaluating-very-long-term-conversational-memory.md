---
title: Evaluating Very Long-Term Conversational Memory of LLM Agents
summary: Maharana and colleagues' ACL 2024 paper builds LoCoMo, ten generated, human-edited conversations of about 600 turns, and tests models on 1,986 questions scored by partial-match F1. gpt-4-turbo scored 51.6 against 87.9 for humans, longer windows lowered adversarial scores, and retrieving observations beat raw turns. The note adds the released scorer, which grades adversarial questions as a two-way choice, and a human row identical to the arXiv version's.
tags: agent memory, conversational memory, LoCoMo, benchmark, long context, retrieval-augmented generation, generative agents, evaluation, reading note
date: 2024-02-27
authors: Adyasha Maharana, Dong-Ho Lee, Sergey Tulyakov, Mohit Bansal, Francesco Barbieri, Yuwei Fang (University of North Carolina at Chapel Hill; University of Southern California; Snap Inc.)
source: https://aclanthology.org/2024.acl-long.747/
parent: knowledge-stores-and-memory
---

Maharana, Lee, Tulyakov, Bansal, Barbieri and Fang (ACL 2024) build LoCoMo: ten conversations of about 600 turns and 16,000 tokens over up to 32 sessions, written by two gpt-3.5-turbo agents with personas and event timelines, then edited by people, with 1,986 questions scored by partial-match F1. Every model scored far below the paper's human 87.9; the best, gpt-4-turbo with a 128K window, scored 51.6 (Table 2). For gpt-3.5-turbo, widening the window from 4K to 16K tokens raised every answerable category and cut the adversarial (unanswerable) score from 34.8 to 14.8. With that model reading, five retrieved observations scored 43.3, five raw turns 38.8 (Table 3). Limits: generated conversations, one run per model, no intervals, and a human row the paper never explains, identical in its arXiv version.

In a session dated 8 May 2023, Caroline tells Melanie that she went to an LGBTQ support group "yesterday" (Figure 9 of the paper). The question set released with LoCoMo asks when Caroline went, and its gold answer is 7 May 2023: answering takes the session's date and the word "yesterday" together, from the first of the conversation's 19 sessions, which run from May to October 2023. The paper asks whether language models can answer such questions over conversations that run for months. Earlier studies of long-term dialogue had evaluated within about 1,000 tokens over five sessions (Section 1), so whether long-context models or retrieval cope with much longer conversations had not been measured; the authors call it "unexplored" (Abstract). LoCoMo was later adopted as a test bed for memory systems, including [[mem0-scalable-long-term-memory|Mem0]].

**Version of record.** The paper appeared in the Proceedings of the 62nd Annual Meeting of the ACL (Volume 1: Long Papers), Bangkok, August 2024, pages 13851 to 13870, DOI 10.18653/v1/2024.acl-long.747; this note follows that PDF, read from the ACL Anthology. Its only arXiv version (2402.17753v1, 27 February 2024, the date above) describes a larger and shorter dataset: 50 conversations of about 300 turns and 9K tokens over up to 35 sessions, with 7,512 questions (arXiv Section 1 and Table 5), against 10 conversations of about 600 turns and 16K tokens over up to 32 sessions, with 1,986 questions, in the proceedings (Section 1 and Table 5). The model lists and results also differ: the arXiv version uses no Llama-3, Gemini or Claude model, and states improvements of "22-66%" and a gap to humans of 56%, against 12-20% and 36% in the proceedings (Section 1). The proceedings' 36 matches the difference in F1 points between 87.9 and 51.6 (36.3; this note's arithmetic). Later papers cite both versions: [[longmemeval-long-term-interactive-memory|LongMemEval]] cites the proceedings but describes LoCoMo with the arXiv figures, 50 chat histories (Wu et al., 2025, Section 2) and 7,512 questions (their Table 1), while Mem0's authors describe the 10-conversation release (Chhikara et al., 2025, Section 3.1). The note also read the code and data the authors released (project page snap-research.github.io/locomo; repository `snap-research/locomo`, commit `3eb6f2c` of 13 August 2024, the head of the repository when checked on 22 December 2026). Cite the paper, not this note.

## Terms used in this note

- **Session.** One dated conversation between the two speakers; a conversation in LoCoMo is a sequence of sessions days to months apart.
- **Temporal event graph.** For each speaker, a list of dated life events with causal links between them ("caused_by"), generated before the conversation and used to steer it (Section 3.2, Figure 6).
- **Observation.** A short factual statement about a speaker, extracted by a language model from a session, with the turn IDs it came from; for example, "Melanie is busy with kids and work" (Appendix A.2.1, Figure 9). Observations are both part of the generating agents' memory and one of the retrieval units tested.
- **Session summary.** A language model's summary of a session, conditioned on the previous session's summary (Section 3.3, Figure 8).
- **Adversarial question.** In the paper's words, a question "designed to trick the agent into providing wrong answers, with the expectation that the agent will correctly identify them as unanswerable" (Section 4.1).
- **F1 (partial match).** Token-overlap F1 between a predicted and a gold answer after normalization; the paper says only that it computes F1 after normalizing both answers (Section 4.1). [[open-domain-question-answering|Open-Domain Question Answering]] is the site's home of token F1 as SQuAD's script computes it; LoCoMo's released scorer differs from that script in the ways given under "How the released code scores answers".
- **Recall@k.** For retrieval runs, how much of a question's annotated evidence the top $k$ retrieved items cover (Section 4.1); for session summaries, whether the summary of the right session was retrieved (Section 6.1, footnote 9).

## How the conversations were generated

LoCoMo's conversations are written by two language-model agents and then corrected by people, in five steps (Section 3, Figure 3; prompts in Appendix A):

1. **Personas.** A persona of 4 to 5 sentences from the Multi-Session Chat (MSC) dataset is expanded by gpt-3.5-turbo into a full description, with one in-context example (Section 3.1, Appendix A.1). The prompt asks for details "such as their name, age, marital status, gender, job" (Figure 5).
2. **Event graphs.** text-davinci-003, conditioned on the persona, generates up to 25 events over 6 to 12 months: three independent events first, then batches caused by events already in the graph (Section 3.2, Appendix A.2, Figure 6).
3. **Two agents talk.** Each speaker is an agent on gpt-3.5-turbo with modules from the generative-agents architecture of Park et al. (2023) (Section 3.3). Its memory has two parts: after each session the agent writes a summary, conditioned on the previous one; and each turn is turned into an observation and stored in a long-term memory. A response in the next session is conditioned on the latest summary, on what the paper calls reflections drawn from retrieved observations, on the current session so far, on the persona, and on the events from the speaker's graph dated between the last session and this one. The authors say this last input "induced" the long-term temporal narratives (Section 3.3): it is how speakers come to report new life events across sessions.
4. **Images.** An agent may share an image: it writes a caption, turns it into search keywords and fetches a web image; the receiving agent sees a BLIP-2 caption of it and reacts (Section 3.3, footnotes 3 and 4, Figure 10). Image captions are also saved to long-term memory (footnote 2).
5. **Human editing.** Annotators fixed long-range inconsistencies, removed or replaced irrelevant images, and checked that conversations matched the event graphs, removing events that never came up (Section 3.4, Appendix A.3). They edited "nearly 15%" of turns and removed or substituted about 19% of images (Section 3.4). The annotators were in-house; the paper gives neither their number nor their demographics, which it says it could not obtain (Appendix B.3).

The resulting dataset has 10 conversations, with on average 27.2 sessions, 21.6 turns per session, 16,618.1 tokens and 35.8 ground-truth events per conversation, and 91.2 images (Table 5); Table 1 gives 588.2 turns per conversation, and its caption puts the average conversation at 16 times MSC's length. The released file has the same numbers of conversations, sessions, turns and questions per category. Mem0's authors describe the same ten conversations as about 26,000 tokens on average (Chhikara et al., 2025, Section 3.1). LoCoMo names no tokenizer; Mem0 counts its token figures with tiktoken's cl100k_base (Section 3.2) but does not say how the 26,000 was counted. The paper states that the dataset "will be released" under CC BY-NC 4.0 (Appendix B.2).

## The three tasks

LoCoMo poses three tasks over each conversation (Section 4, Figure 2): question answering, event summarization and multimodal dialogue generation.

**Question answering** (Section 4.1; counts from Table 5) has five categories of question:

| Category | What it requires | Questions |
|---|---|---|
| Single-hop | an answer from one session | 841 (42.3%) |
| Multi-hop | information from several sessions | 282 (14.2%) |
| Temporal reasoning | time cues in the conversation | 321 (16.1%) |
| Open-domain knowledge | a speaker's information plus commonsense or world knowledge | 96 (4.8%) |
| Adversarial | to be recognized as unanswerable | 446 (22.4%) |

Gold answers were taken from the conversation's wording "as much as possible", and models were instructed to copy the conversation's wording when they could, so that partial-match F1 is meaningful. Each question is annotated with the turn IDs that hold its answer, which gives recall@k for retrieval runs (Section 4.1). The paper does not say who wrote the questions or how the human score was obtained (how many people, with what access to the conversation).

**Event summarization** (Section 4.2). A model summarizes a speaker's events over a period. The summary is scored against the event graph with FActScore (Min et al., 2023), adapted to give precision (summary facts found in the graph), recall (graph facts found in the summary) and their F1, computed with the metric's default package (Appendix C.2). ROUGE scores are reported beside it (Table 4). The paper reports no check of the adapted metric against human judgment.

**Multimodal dialogue generation** (Section 4.3). Three MiniGPT-5 variants, trained on 50 further generated conversations that were not human-edited, predict the next turn and image; they are scored with MM-Relevance, BLEU and ROUGE-L (Section 5, Table 7).

## How the released code scores answers

The released question-answering scorer (`task_eval/evaluation.py` and `task_eval/gpt_utils.py` at commit `3eb6f2c`, checked 22 December 2026) fills in what Section 4.1 leaves out, and it scores the adversarial category with no F1 at all. The paper does not say that its tables came from this code.

- **Answerable questions.** Both answers are lowercased and stripped of punctuation, commas and the words "a", "an", "the" and "and"; each remaining token is Porter-stemmed, and F1 is computed over the two bags of tokens. For the category the code comments call multi-hop, the gold answer is split at commas and each part is matched with its best-scoring part of the prediction, and the scores are averaged. For category 3 (the open-domain questions, by the counts below) only the first of several gold answers separated by semicolons is used.
- **Adversarial questions.** The code poses each as a choice between two options, "Not mentioned in the conversation" and a wrong answer, in random order. An answer scores 1 if it picks that option by its letter or contains "not mentioned" or "no information available", and 0 otherwise. So the adversarial column of Tables 2 and 3, if it was produced by this code, is the share of such answers, not a token F1; a free-text answer without either phrase scores 0, whatever it says.
- **Recall@k.** Recall is the share of a question's evidence turns found among the retrieved items, or for summaries the share of evidence sessions whose summary was retrieved.

The released data numbers the categories 1 to 5 in an order different from the paper's: by their counts, category 1 has the 282 multi-hop questions (as the code's comment also says), 2 the 321 temporal, 3 the 96 open-domain, 4 the 841 single-hop and 5 the 446 adversarial. Its adversarial entries store the wrong option in a field named `adversarial_answer`, while the scoring code builds the two-way choice from a field named `answer`. A user of the release has to map the categories and fields by hand.

## What enters the model's context

Three setups were tested on question answering (Section 5, Appendix C.1):

- **Base**: models with short windows (Mistral-7B-Instruct-v0.2 with 8K tokens; Llama-2-70b-chat and Llama-3-70B-Instruct with 4K). Earlier dialogue is cut so that the rest fits, and the task description comes after the dialogue history.
- **Long context**: as much of the conversation as the window holds: gpt-3.5-turbo at 4K, 8K, 12K and 16K tokens, gemini-1.0-pro (1M), claude-3-sonnet (200K) and gpt-4-turbo (128K). The three largest windows exceed the average conversation length of 16,618 tokens (Table 5); the paper does not give the longest conversation's length.
- **RAG**: DRAGON (Lin et al., 2023) retrieves the top $k$ items and gpt-3.5-turbo reads them. Three kinds of item were compared: dialogue turns, observations and session summaries.

The paper names the Gemini model inconsistently: Section 5, Table 2 and Section 6.2 say gemini-1.0-pro, while Section 6.1 says "gemini-pro-1.5". Which model was run cannot be settled from the paper; this note uses the table's label.

Images are replaced by their BLIP-2 captions for question answering and summarization (Section 5). All runs used temperature 0 and top-p 1, through the OpenAI, Gemini and Claude APIs and Hugging Face "as of May 2024", and the paper reports "a single inference run for each model" (Appendix C.2); no variance or interval is reported for any table.

## Question answering with whole conversations in the window

On LoCoMo's 1,986 questions, scored by partial-match F1 against the gold answers, the best model, gpt-4-turbo with a 128K window, scored 51.6 overall against 87.9 for humans (Table 2). The table's rows, F1 per category:

| Model (context) | Single-hop | Multi-hop | Temporal | Open-domain | Adversarial | Overall |
|---|---|---|---|---|---|---|
| Human | 95.1 | 85.8 | 92.6 | 75.4 | 89.4 | 87.9 |
| Llama-3-70B-Instruct (4K) | 17.0 | 17.0 | 12.0 | 13.0 | 80.0 | 30.1 |
| gpt-3.5-turbo (4K) | 23.8 | 18.0 | 15.6 | 20.4 | 34.8 | 23.9 |
| gpt-3.5-turbo (16K) | 52.6 | 36.7 | 24.3 | 24.0 | 14.8 | 35.9 |
| gemini-1.0-pro (1M) | 62.4 | 35.3 | 34.2 | 19.0 | 5.2 | 39.1 |
| claude-3-sonnet (200K) | 70.7 | 38.1 | 26.9 | 52.2 | 2.5 | 42.8 |
| gpt-4-turbo (128K) | 72.3 | 51.5 | 51.4 | 38.5 | 15.7 | 51.6 |

The other two base models scored 18.7 (Mistral) and 18.4 (Llama-2) overall. The authors draw out three patterns (Section 6.1):

- **More context, lower adversarial scores.** For gpt-3.5-turbo, overall F1 rose with the window "mainly due to large improvements in single-hop and multi-hop scenarios", and between 4K and 16K every answerable category rose while the adversarial score fell from 34.8 to 14.8; gpt-4-turbo scored 15.7 on adversarial questions against 80.0 for Llama-3-70B-Instruct with 4K. The authors read this as models being "easily misled into generating hallucinations" in long contexts, and Section 1 adds that long-context models are "especially prone to misassigning dialogs or events to the wrong speaker". If the adversarial column was scored by the released code, part of the fall could also come from how answers are phrased, since an answer that does not use one of two phrases scores 0. That reading is this note's, and no experiment in the paper separates the two.
- **Finding a fact is easier than combining several.** The gap between single-hop and multi-hop scores leads the authors to say that models have become "reasonably good at 'memorizing' a large context window" but find it hard "to perform complex reasoning over the recalled context".
- **Temporal and open-domain questions were the hardest**, in the authors' summary. Of Table 2's ten model rows, temporal questions are among a model's two lowest answerable categories in all ten, and open-domain questions in six (the count is this note's). claude-3-sonnet is the clearest exception, with 52.2 on open-domain questions, above its multi-hop (38.1) and temporal (26.9) scores.

**The human row and its overall score.** The human row is not explained anywhere in the paper, and it is the same, to the digit in all six cells, as the human row of the arXiv version, whose question set is different (7,512 questions over 50 conversations, against 1,986 over 10). Every model row's overall score in Table 2 equals the mean of its category scores weighted by the question counts of Table 5, to within 0.1, which the rounding of the printed scores allows; the human row does not: that weighting gives 91.1, not 87.9 (and also 91.1 under the arXiv version's counts). The arithmetic is this note's; the paper does not say how the human overall was formed.

## Question answering with retrieval

With gpt-3.5-turbo as the reader and DRAGON as the retriever, retrieving observations scored higher than retrieving dialogue turns at k = 5, 10 and 25, and at 50 if the mislabeled row is read as k = 50 (below), and session summaries scored lowest (Table 3). Overall F1, with recall@k of the evidence in parentheses:

| Retrieved unit | k = 5 | k = 10 | k = 25 |
|---|---|---|---|
| Dialogue turns | 38.8 (56.7) | 39.7 (66.2) | 41.0 (76.7) |
| Observations | 43.3 (56.2) | 42.8 (61.3) | 42.1 (67.5) |

Dialogue at k = 50 scored 40.5 (recall 82.7). Table 3 has a fourth observation row, labeled k = 5 a second time; by its position and its higher recall it is the k = 50 row, which is what the arXiv version's table labels its fourth observation row. It scored 40.6 (recall 71.2). Session summaries scored 29.0, 30.9 and 32.0 at k = 2, 5 and 10, although the summary of the right session was retrieved at rates of 65.9 to 84.7; the authors attribute this to "loss of information" in summarizing (Section 6.1).

The authors call the observation advantage "a noticeable 5% improvement" (43.3 against 38.8 at k = 5) and conclude that retrieval does best "when dialogues are transformed into a database of assertions (observations)" (Section 1). Five observations and five turns reached almost the same evidence recall (56.2 and 56.7), so the higher F1 for observations did not come from finding more of the evidence; this comparison is the note's. Adding observations lowered the score, which the authors read as showing that the "signal-to-noise (SNR) ratio in retrieved contexts" matters for how accurately a model uses them (Section 6.1). The adversarial column falls with $k$ here too: from 21.5 to 9.9 for dialogue turns between 5 and 50 items, and from 32.5 to 20.4 for observations (Table 3; the parallel with the long-context results is this note's).

The best retrieval result, 43.3 with five observations, is above gpt-3.5-turbo with a 16K window (35.9) and below gpt-4-turbo with a 128K window (51.6), a comparison across readers. The authors also report that open-domain questions "degrade in the RAG setting" (Section 6.1): the row labeled "None" scored 29.5 on them, above every retrieval run (19.0 to 26.5). That row needs care. The paper does not say what context, if any, the reader received in it; its six scores are identical to the arXiv version's "None" row, which in turn matches that version's gpt-3.5-turbo base run with a 4K window, on the 50-conversation question set; and its overall, 22.4, is the question-weighted mean of its category scores under neither version's counts (23.1 here, 22.1 under the arXiv counts, whose printed overalls often depart from that version's own counts). The identity is in the two tables; that comparisons with the row may be across question sets is this note's inference.

## Event summarization and multimodal generation

**Event summarization.** gpt-4-turbo produced the best event summaries, with a FActScore F1 of 48.9 against gemini-1.0-pro's 44.2, claude-3-sonnet's 43.1, Llama-3-70B-Instruct's 37.8 and Mistral's 32.3 (Table 4); no model was compared with a human summary. The paper describes summarizing incrementally, session by session (Section 5, Appendix C.1), and names Llama-3-70B-Instruct with its 4K window as using it, with "only a 2.4% drop" in ROUGE-L but "a nearly 10% drop" in FActScore against the long-context models (Section 6.2); whether the long-context models also summarized incrementally is not clear from the text. A manual analysis found five kinds of error: missing information, hallucinated details, misread dialogue cues such as humor or sarcasm, inaccurate speaker attributions, and insignificant exchanges treated as salient events (Section 6.2). The examples in Table 6 come from gpt-3.5-turbo, a model not in Table 4, and the paper does not say how many summaries were analyzed or by whom.

**Multimodal generation.** Training MiniGPT-5 with retrieved observations as extra context gave the best MM-Relevance, 55.8 with five observations against 54.2 for the base model and at most 54.7 with summaries (Table 7), and relevance fell as dialogue history grew (Section 6.3, Figure 4). The authors call the observation variant "significantly improved"; the paper reports single runs (Appendix C.2) and no test.

## The prompts used

LoCoMo's text is written by prompted models, so its content follows from its prompts (Appendix A, Figures 5 to 10). The event-graph prompt asks for events with dates and causes, and to "Generate as many causal connections as possible" (Figure 6). The observation prompt asks for "objective factual information about the speaker that can be used as a database about them", to avoid "abstract observations about the dynamics between the two speakers", and not to "leave out any information" (Figure 9). The summary prompt asks for "key details about both speakers" and "time references wherever possible" (Figure 8).

The same kind of observation that the generating agents stored as memory is the retrieval unit that scored best on the question-answering task: the benchmark's text was produced by agents whose memory took the form that then won. The paper does not discuss this; the point is this note's, and research question 2 below asks how to test it.

## Limitations and later critique

- **The authors' own** (Section 8): the conversations are machine-generated and "may not fully reflect the nuances of real-world online conversations"; the web images lack the visual consistency of personal photos, so captions can replace them; English only; closed-source generators. They add that language models give verbose answers even when asked for short ones, which makes their answers hard to score, and that "Our evaluation framework suffers from the same challenges".
- **Small and single-run.** Ten conversations, one run per model, no intervals. Category sizes are uneven: open-domain has 96 questions.
- **Partial-match F1.** A correct paraphrase can score low and a wrong answer that shares words can score high; the authors steer gold answers and model outputs toward the conversation's wording to limit this. Mem0's authors make the same objection, with the example of "Alice was born in March" against "Alice is born in July", and add an LLM judge beside F1 and BLEU-1, reporting the mean of 10 judge runs (Chhikara et al., 2025, Section 3.2). A judge has errors of its own: [[language-models-as-judges|Language Models as Judges]] derives how its sensitivity and specificity bias a judged score and can shrink or reverse a comparison between systems.
- **Adversarial category.** Its scores move opposite to the others as context grows, so the overall score mixes two behaviors; the released code scores it as a two-way choice, not by F1. Mem0's evaluation left it out "because ground truth answers were unavailable" (Chhikara et al., 2025, Section 3.1).
- **Human baseline unstated.** How 87.9 was measured is not described; the row is unchanged from the arXiv version, whose questions differ.
- **Published critique.** Daniel Chalef and Preston Rasmussen of Zep, in a post disputing Mem0's results (Chalef and Rasmussen, 6 May 2025, updated 3 June 2026), argue that LoCoMo's conversations, "around 16,000-26,000 tokens", fit easily in modern context windows; that it lacks questions on knowledge updates; and that it has data-quality problems: an adversarial category "unusable due to missing ground truth answers", questions about images whose BLIP descriptions lack the needed information, questions that attribute actions to the wrong speaker, and ambiguous questions with several correct answers. The post is by a vendor in a dispute over results on this benchmark, and it gives no counts for these problems.

## Research questions

1. **How do memory methods rank on human-written long conversations?** Collecting real multi-month conversations (with consent) and asking the same five question types would test whether results on generated dialogue transfer.
2. **Does the observation advantage depend on the generator's memory format?** Building a version of LoCoMo with agents that stored raw turns or summaries, and re-running the three retrieval units, would show whether observations win because the text was written around them.
3. **How reliable are the gold answers?** Having two annotators independently answer a sample of questions from the conversations, and measuring agreement per category, would give the error rate of the benchmark itself.
4. **How large is the adversarial trade-off at fixed model?** Plotting adversarial and answerable scores for one model across many window sizes would separate the effect of context length from the effect of model choice in Table 2.
5. **How much of the adversarial fall is answer format?** Rescoring the same model outputs with a judge that accepts any refusal, beside the released phrase match, at each window size, would show how much of the drop from 34.8 to 14.8 survives a scorer indifferent to wording.
6. **What do the adversarial questions test?** Classifying each adversarial question by whether it names the speaker who did not say the evidence turn, and scoring models separately on those and the rest, would show how much of the category is speaker attribution, the error Section 1 and Section 6.2 report, and whether the wrong speaker attributions that Zep's post reports are adversarial questions working as designed.

## How it connects

The connections below are this note's unless a paper is named.

- [[mem0-scalable-long-term-memory|Mem0]] evaluates its memory system on LoCoMo's ten conversations, without the adversarial category and with an LLM judge beside F1 and BLEU-1 (Chhikara et al., 2025, Sections 3.1 and 3.2).
- [[longmemeval-long-term-interactive-memory|LongMemEval]] places LoCoMo among benchmarks built on human-human conversation and says that all earlier long-term memory benchmarks, LoCoMo included, "fail to evaluate recall of information provided by the assistant or reasoning with updated user information" (Wu et al., 2025, Section 1); in LoCoMo the two speakers are both language-model agents.
- [[the-components-of-agent-memory|The components of agent memory]] reports a post that sorts agent memory into transcripts, notes the agent writes, representations such as wikis, and injected context. LoCoMo's dialogue turns and observations correspond to the first two layers, and Table 3 compares retrieval over them on the same questions.
- [[retrieval-augmented-generation|Retrieval-Augmented Generation]] and [[passages-and-chunking|Passages and Chunking]] treat the choice of retrieval unit for documents; Table 3 is that choice for a conversation. [[dense-passage-retrieval|Dense Passage Retrieval]] covers the kind of dense retriever that DRAGON is.
- [[evaluating-retrieval-augmented-systems|Evaluating Retrieval-Augmented Systems]] separates retrieval errors from reader errors; LoCoMo's recall@k beside answer F1 allows the same split, as when session summaries are retrieved often and still answered poorly.
- [[measuring-long-context-use|Measuring What a Model Reads in a Long Context]] treats how much of a long context a model uses, with synthetic tasks such as the needle-in-a-haystack test and RULER; Table 2's gap between single-hop and multi-hop questions bears on the same question for conversations.
- [[compacting-conversation-history|Compacting Conversation History]] sets LoCoMo's summary results beside a recorded run that follows planted facts through repeated summarization.
- [[conversational-query-rewriting|Rewriting Questions in a Conversation]] treats the conversation from the other side: not as the collection searched but as the context a follow-up question depends on, rewritten into a query that stands alone.
- [[from-local-to-global-a-graphrag-approach|GraphRAG]] pre-summarizes a document corpus; LoCoMo's session summaries are a conversational counterpart, and on LoCoMo's questions they scored below finer units. [[language-models-as-knowledge-bases|Language Models as Knowledge Bases?]] measures knowledge held in a model's weights rather than in a store.

## References

- Maharana, A., Lee, D.-H., Tulyakov, S., Bansal, M., Barbieri, F., and Fang, Y. (2024). Evaluating very long-term conversational memory of LLM agents. In *Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)*, pages 13851–13870. https://doi.org/10.18653/v1/2024.acl-long.747 (arXiv:2402.17753, v1, which differs; see above. Released code and data: github.com/snap-research/locomo, commit 3eb6f2c, checked 22 December 2026.)
- Chhikara, P., Khant, D., Aryan, S., Singh, T., and Yadav, D. (2025). Mem0: Building production-ready AI agents with scalable long-term memory. arXiv:2504.19413, v1.
- Wu, D., Wang, H., Yu, W., Zhang, Y., Chang, K.-W., and Yu, D. (2025). LongMemEval: Benchmarking chat assistants on long-term interactive memory. In *Proceedings of ICLR 2025*. Read as arXiv:2410.10813v2, which carries the ICLR 2025 header.
- Chalef, D., and Rasmussen, P. (2025, May 6; updated 2026, June 3). Lies, damn lies, & statistics: Is Mem0 really SOTA in agent memory? Zep blog. https://blog.getzep.com/lies-damn-lies-statistics-is-mem0-really-sota-in-agent-memory/ (Accessed 22 December 2026.)
- Park, J. S., O'Brien, J., Cai, C. J., Morris, M. R., Liang, P., and Bernstein, M. S. (2023). Generative agents: Interactive simulacra of human behavior. In *Proceedings of the 36th Annual ACM Symposium on User Interface Software and Technology*. Cited from Maharana et al. (2024).
- Min, S., Krishna, K., Lyu, X., Lewis, M., Yih, W., Koh, P. W., Iyyer, M., Zettlemoyer, L., and Hajishirzi, H. (2023). FActScore: Fine-grained atomic evaluation of factual precision in long form text generation. arXiv:2305.14251. Cited from Maharana et al. (2024).
- Lin, S.-C., Asai, A., Li, M., Oguz, B., Lin, J., Mehdad, Y., Yih, W., and Chen, X. (2023). How to train your DRAGON: Diverse augmentation towards generalizable dense retrieval. In *Findings of the Association for Computational Linguistics: EMNLP 2023*, pages 6385–6400. Cited from Maharana et al. (2024).
