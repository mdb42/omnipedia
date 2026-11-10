# Language models from scratch: scripts

Scripts behind the numbers and code blocks in the library collection
`language-models-from-scratch` (the character-level GPT of github.com/mdb42/ml-demos,
`gpt_text_model/`). Local only; `tools/` is not deployed. No neural model is trained here, and
torch is not needed (numpy only; `bpe_check.py` also needs the `tokenizers` package).

Run from this directory. `input.txt` is tiny-shakespeare; without it the scripts download it
from Karpathy's char-rnn repository. `ROOT` is a clone's `gpt_text_model` directory.

    python dataset_stats.py [input.txt]   # vocabulary, split sizes, example chunks and batches, reference losses
    python initial_loss.py [input.txt]    # loss of an untrained bigram table (30 seeded tables, median and IQR)
    python attention_example.py           # the masked attention worked example; variance of q.k; softmax sharpness
    python param_counts.py [ROOT]         # exact parameter counts per step, checked against the files' hyperparameters
    python sample_check.py [input.txt]    # which words of the walkthrough's samples occur in the training text
    python snippets.py ROOT check ../../../app/content/library/*.md    # every code block still matches the files
    python snippets.py ROOT diff train_gpt_3_1.py train_gpt_3_2.py 1   # print a diff for an article
    python bpe_check.py [input.txt] [OUT_DIR]   # the BPE tokenizer: vocabulary reached, token count, special tokens after reloading

Figures: `tools/figures/building-self-attention.py` and `tools/figures/assembling-the-transformer-block.py`
(the latter imports `param_counts.py`).
