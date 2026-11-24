---
title: Scaling the Shakespeare GPT
summary: Phase 5 of building a character-level GPT. Configurable depth, dropout in attention, feedforward and residual paths, the final hyperparameters and 10,788,929 parameters, checkpointing, sample generation during training, the trained model's Shakespeare-like output, and what that output does and does not show.
tags: language models, transformers, dropout, hyperparameters, text generation, PyTorch, tutorial
topic: language-models-from-scratch
---

The finished character-level GPT has the lecture's settings: 6 blocks of 6 heads, 384 dimensions, a 256-character context, batch 64, dropout 0.2 and learning rate 3e-4, for 10,788,929 parameters, 98.6 percent of them in the blocks. Dropout sits on the attention weights, inside the feedforward layer and on each sub-layer's output, more heavily than in the lecture code. In the run the walkthrough reports, validation loss fell from 2.07 to 1.48 nats per character (perplexity about 4.4). Its samples keep the form of the plays and coin words absent from the text, but hold neither meter nor meaning. *Hamlet* is not in tiny-shakespeare, so the "To be, or not to be" prompt says nothing about overfitting.

At the end of [[assembling-the-transformer-block]] the model has the full GPT architecture at toy size: 32-dimensional embeddings, 8 characters of context, 42,369 parameters. This last phase of [[language-models-from-scratch|the walkthrough]] makes it big enough to write recognizable Shakespearean dialogue. It makes the depth configurable, adds dropout to keep the larger model from memorizing its training text, raises every size to its final value, and adds the machinery that a long training run needs: checkpoints that save progress, and text samples that show what the model has learned so far. It ends with what the trained model wrote, and what such writing does and does not show.

The code for this phase is in [steps/5_scaling the_model](https://github.com/mdb42/ml-demos/tree/master/gpt_text_model/steps/5_scaling%20the_model) (the folder name contains a space), and the finished program is [train_gpt.py](https://github.com/mdb42/ml-demos/blob/master/gpt_text_model/train_gpt.py). Parameter counts come from `tools/experiments/gpt/param_counts.py` and the checks on the samples from `tools/experiments/gpt/sample_check.py`, both in this site's repository. No model was trained for this article: training losses and samples are those reported in the walkthrough, from the run it describes.

## Configurable depth and hyperparameters in one place

How deep should the model be? More blocks give more processing, at more cost. Rather than hard-coding three blocks, the next step file builds `n_layer` of them with a list comprehension, and moves the number of heads and the head size up to the hyperparameters at the top of the program, so that every architectural choice is set in one place. Step file: [train_gpt_5_3.py](https://github.com/mdb42/ml-demos/blob/master/gpt_text_model/steps/5_scaling%20the_model/train_gpt_5_3.py), which covers the walkthrough's sections 5.1 and 5.2.

```diff
--- train_gpt_4_10.py
+++ train_gpt_5_3.py
@@ -16,2 +16,5 @@
 num_train_steps = 10000
+n_layer = 3  # Number of Transformer blocks
+num_heads = 4  # Number of attention heads
+head_size = C // num_heads  # Size of each head (C is the total embedding dimension)
 
@@ -175,3 +178,3 @@
 class BigramLanguageModel(nn.Module):
-    def __init__(self):
+    def __init__(self, n_layer, num_heads, head_size):
         super().__init__()
@@ -180,10 +183,5 @@
 
-        num_heads = 4  # Number of attention heads
-        head_size = C // num_heads  # Size of each head (C is the total embedding dimension)
-
-        # Stack multiple Transformer Blocks
+        # Stack multiple Transformer Blocks dynamically based on n_layer
         self.transformer_blocks = nn.Sequential(
-            TransformerBlock(num_heads, head_size),  # First Transformer Block
-            TransformerBlock(num_heads, head_size),  # Second Transformer Block
-            TransformerBlock(num_heads, head_size)   # Third Transformer Block (you can add more)
+            *[TransformerBlock(num_heads, head_size) for _ in range(n_layer)]  # Stack n_layer blocks
         )
@@ -216,2 +214,3 @@
         return logits
+
 
@@ -229,5 +228,4 @@
 
-
-
-model = BigramLanguageModel()
+# Create the BigramLanguageModel with the required arguments
+model = BigramLanguageModel(n_layer=n_layer, num_heads=num_heads, head_size=head_size)
 
```

The settings are interdependent. The batch size sets how many sequences are processed in parallel; `block_size` how far back the model can see; `C` the width of every token's representation; `n_layer` the depth; `num_heads` how many attention patterns are computed in parallel; and `head_size = C // num_heads` how wide each is. Splitting `C` among the heads lets them specialize, but only if each head keeps enough dimensions to work with.

## Dropout against memorization

A model with millions of parameters trained on a million characters can memorize long stretches of its text instead of learning general patterns (a [[nearest-neighbor-language-models|nearest neighbor language model]] stores the text outright and looks it up instead). **Dropout** is a defense: during training, each element of a layer's output is set to zero with probability $p$, independently at every step, and the survivors are multiplied by $1/(1-p)$ so that the expected value of each element is unchanged; during evaluation the layer does nothing (PyTorch's `nn.Dropout` documentation). Because any unit may vanish, no unit can rely on a particular combination of others being present. Hinton et al. (2012) introduced the idea, reporting that randomly omitting half of the feature detectors on each training case substantially reduced overfitting. One way to see it is that every step trains a different random subnetwork, all sharing weights, and evaluation without dropout approximates averaging them.

Dropout zeroes activations, the values flowing through the network, not the weights or connections themselves. It first goes into the Transformer block, applied to the output of the attention and of the feedforward layer before each is added to the residual stream, with a default rate of 0.1. Step file: [train_gpt_5_4.py](https://github.com/mdb42/ml-demos/blob/master/gpt_text_model/steps/5_scaling%20the_model/train_gpt_5_4.py).

```diff
--- train_gpt_5_3.py
+++ train_gpt_5_4.py
@@ -156,6 +156,6 @@
 ####################################################################################################
-# Transformer Block with Projection Layers
+# Transformer Block with Dropout
 
 class TransformerBlock(nn.Module):
-    def __init__(self, num_heads, head_size):
+    def __init__(self, num_heads, head_size, dropout=0.1):
         super().__init__()
@@ -165,8 +165,10 @@
         self.ln2 = nn.LayerNorm(C)  # LayerNorm before feedforward network
+        self.dropout = nn.Dropout(dropout)  # Dropout layer
 
     def forward(self, x):
-        # Communication through multi-head attention with LayerNorm
-        x = x + self.multi_head_attention(self.ln1(x))  # Apply LayerNorm1 and residual connection
-        # Computation through feedforward network with LayerNorm
-        x = x + self.feed_forward(self.ln2(x))  # Apply LayerNorm2 and residual connection
+        # Communication through multi-head attention with LayerNorm and Dropout
+        x = x + self.dropout(self.multi_head_attention(self.ln1(x)))  # Apply Dropout after multi-head attention
+
+        # Computation through feedforward network with LayerNorm and Dropout
+        x = x + self.dropout(self.feed_forward(self.ln2(x)))  # Apply Dropout after feedforward network
         return x
@@ -297,2 +299,3 @@
 
+model.eval()  # Switch dropout off for generation
 idx = torch.zeros((1, 1), dtype=torch.long, device=device)
```

Placing dropout inside the residual branch regularizes what each sub-layer adds while leaving the residual path itself untouched.

The last hunk was added in 2026 for this edition. With dropout in the model, the model behaves differently in training and in use, and PyTorch chooses between the two by a mode flag that every module carries: `model.train()` turns dropout on and `model.eval()` turns it off (PyTorch, `nn.Module`), and a newly built module is in training mode. `estimate_loss` switches to evaluation mode for its measurements and ends with `model.train()`, so unless something switches dropout off, the sample at the end of the program is drawn with it active: at every generated character, a random tenth of the activations in each residual branch is dropped. The walkthrough's step file follows the lecture here, whose code draws its final sample the same way, straight after a training loop whose last `estimate_loss` ends in training mode (Karpathy, 2023). In a demonstration the difference is hard to see, since the program runs to the end and prints plausible text; the samples are merely drawn from a noisier, weaker version of the trained model. A program whose purpose is to produce text should produce it with the trained model at its best, so `model.eval()` is now called before generating, as nanoGPT's sampling script does (Karpathy, 2022). The general rule is that a model with dropout (or batch normalization) has two behaviors, and code that uses the model should set the mode it needs rather than rely on whatever mode the last function left behind.

The model then takes the rate as a parameter and passes it to every block, so a single setting controls regularization throughout the depth. Step file: [train_gpt_5_5.py](https://github.com/mdb42/ml-demos/blob/master/gpt_text_model/steps/5_scaling%20the_model/train_gpt_5_5.py).

```diff
--- train_gpt_5_4.py
+++ train_gpt_5_5.py
@@ -177,6 +177,6 @@
 ####################################################################################################
-# The Bigram Language Model with Final LayerNorm
+# The Bigram Language Model with Dropout
 
 class BigramLanguageModel(nn.Module):
-    def __init__(self, n_layer, num_heads, head_size):
+    def __init__(self, n_layer, num_heads, head_size, dropout=0.1):
         super().__init__()
@@ -185,6 +185,6 @@
 
-        # Stack multiple Transformer Blocks dynamically based on n_layer
-        self.transformer_blocks = nn.Sequential(
-            *[TransformerBlock(num_heads, head_size) for _ in range(n_layer)]  # Stack n_layer blocks
-        )
+        # Stack multiple Transformer Blocks with Dropout
+        self.transformer_blocks = nn.Sequential(*[
+            TransformerBlock(num_heads, head_size, dropout=dropout) for _ in range(n_layer)
+        ])
 
@@ -192,2 +192,3 @@
         self.LM_head = nn.Linear(C, vocab_size)  # Language Modeling Head
+
 
```

## Dropout throughout the attention and feedforward layers

The walkthrough's sections 5.5 to 5.10 add dropout inside every component and set the final sizes; one step file, [train_gpt_5_11.py](https://github.com/mdb42/ml-demos/blob/master/gpt_text_model/steps/5_scaling%20the_model/train_gpt_5_11.py), contains all of it. Its components, which are also those of the finished program, are shown here as they stand in `train_gpt.py`.

**In each attention head**, dropout is applied to the attention weights after the softmax and before they multiply the values. Each step, a random subset of the connections between positions is cut, so the model cannot depend on any one attention pattern being available:

```python
class SelfAttentionHead(nn.Module):
    def __init__(self, head_size, dropout_rate):
        super().__init__()
        self.head_size = head_size
        self.query = nn.Linear(C, head_size, bias=False)
        self.key = nn.Linear(C, head_size, bias=False)
        self.value = nn.Linear(C, head_size, bias=False)
        self.dropout = nn.Dropout(dropout_rate)  # Dropout after attention weights

        mask = torch.tril(torch.ones(block_size, block_size))
        self.register_buffer('mask', mask)

    def forward(self, x):
        B, T, C = x.shape

        Q = self.query(x)
        K = self.key(x)
        V = self.value(x)

        affinities = Q @ K.transpose(-2, -1) / (self.head_size ** 0.5)
        affinities = affinities.masked_fill(self.mask[:T, :T] == 0, float('-inf'))

        attention_weights = F.softmax(affinities, dim=-1)
        attention_weights = self.dropout(attention_weights)  # Apply dropout to attention weights

        out = attention_weights @ V
        return out
```

One detail of the walkthrough's text needs a correction: after dropout the weights in a row no longer sum to one. The surviving weights are scaled up by $1/(1-p)$ and the dropped ones are zero, so each row sums to one only on average.

**In multi-head attention**, dropout is applied to the output of the projection that combines the heads (the code's comment says "before projecting", but the call applies it after):

```python
class MultiHeadAttention(nn.Module):
    def __init__(self, num_heads, head_size, dropout_rate):
        super().__init__()
        self.heads = nn.ModuleList([SelfAttentionHead(head_size, dropout_rate) for _ in range(num_heads)])
        self.projection = nn.Linear(num_heads * head_size, C)
        self.dropout = nn.Dropout(dropout_rate)  # Dropout after projection

    def forward(self, x):
        # Concatenate the outputs of all heads
        out = torch.cat([head(x) for head in self.heads], dim=-1)
        # Apply dropout before projecting back to original size
        return self.dropout(self.projection(out))
```

**In the feedforward layer**, dropout is applied in the expanded $4C$-dimensional space, after the ReLU and before the second linear map. Since ReLU outputs are already zero wherever the input was negative, dropout here can only remove positive activations:

```python
class FeedForwardLayer(nn.Module):
    def __init__(self, C, dropout_rate):
        super().__init__()
        self.fc1 = nn.Linear(C, 4 * C)  # Expand to 4x the embedding size
        self.fc2 = nn.Linear(4 * C, C)  # Project back down to embedding size
        self.relu = nn.ReLU()  # ReLU non-linearity
        self.dropout = nn.Dropout(dropout_rate)  # Dropout for regularization

    def forward(self, x):
        x = self.fc1(x)  # First linear transformation
        x = self.relu(x)  # Apply ReLU
        x = self.dropout(x)  # Apply dropout after ReLU
        return self.fc2(x)  # Project back to original dimension
```

**In the block**, the dropout on each sub-layer's output from section 5.3 remains:

```python
class TransformerBlock(nn.Module):
    def __init__(self, num_heads, head_size, dropout_rate):
        super().__init__()
        self.multi_head_attention = MultiHeadAttention(num_heads, head_size, dropout_rate)
        self.feed_forward = FeedForwardLayer(C, dropout_rate)
        self.ln1 = nn.LayerNorm(C)
        self.ln2 = nn.LayerNorm(C)
        self.dropout = nn.Dropout(dropout_rate)  # Apply dropout with the given rate

    def forward(self, x):
        # Multi-head attention with dropout
        x = x + self.dropout(self.multi_head_attention(self.ln1(x)))
        # Feedforward layer with dropout
        x = x + self.dropout(self.feed_forward(self.ln2(x)))
        return x
```

The placement differs from the lecture code. In Karpathy's `gpt.py` there are three dropout layers per block: on the attention weights, after the attention projection, and at the end of the feedforward layer, after its second linear map; the block itself adds none. Here the feedforward dropout sits before the second linear map instead, and the block applies its own dropout on top, so the attention output passes through two independent dropout masks in a row (each element survives with probability $0.8 \times 0.8 = 0.64$ at rate 0.2). The original Transformer applies dropout "to the output of each sub-layer, before it is added to the sub-layer input and normalized", and to the sums of embeddings and positional encodings, at a rate of 0.1 (Vaswani et al., 2017, Section 5.4). All of these are reasonable regularizers; the walkthrough's arrangement simply regularizes more heavily than the lecture's.

## The final hyperparameters

The same step sets every size to its final value:

```diff
--- train_gpt_5_5.py
+++ train_gpt_5_11.py
@@ -8,7 +8,10 @@
 
-# Hyperparameters
-batch_size = 32
-block_size = 8
-C = 32  # Embedding dimensions
-learning_rate = 1e-4
+# Updated Hyperparameters
+batch_size = 64  # Increased batch size
+block_size = 256  # Increased block size for more context
+C = 384  # Increased embedding dimension
+learning_rate = 3e-4  # Lowered learning rate for stable training
+n_layer = 6  # Increased number of layers
+num_heads = 6  # Increased number of attention heads
+dropout_rate = 0.2  # Dropout rate for regularization
 eval_interval = 100
```

The reasoning behind each choice, as the walkthrough gives it:

- **Context and batch.** A context of 256 characters instead of 8 lets the model see several lines at once, enough for the rhythm of verse and the alternation of speakers; 64 sequences per batch instead of 32 give steadier gradients. The cost of attention grows with the square of the context, since every position is compared with every earlier one.
- **Width and heads.** 384 dimensions split across 6 heads give each head 64 dimensions, the head size of the original Transformer (Vaswani et al., 2017, Section 3.2.2), enough for each head to learn a meaningful pattern.
- **Depth.** Six blocks instead of three.
- **Learning rate and dropout.** The learning rate is 3e-4 and the dropout rate 0.2, a stronger regularization for a model whose larger capacity makes memorization a real risk. The code's comment calls the learning rate "lowered"; it is lower than the 1e-3 of phases 2 and 3, but higher than the 1e-4 used since step 3.18.

These are exactly the settings of the lecture code (batch 64, context 256, 384 dimensions, 6 heads, 6 layers, dropout 0.2, learning rate 3e-4). The model has 10,788,929 parameters, the same as the lecture's, since the layer shapes are identical:

| Component | Parameters |
|---|---|
| Token embedding, 65 × 384 | 24,960 |
| Position embedding, 256 × 384 | 98,304 |
| Each block: query, key and value projections, 6 heads × 3 × 384 × 64 | 442,368 |
| Each block: attention output projection, 384 × 384 + 384 | 147,840 |
| Each block: feedforward, 384 × 1,536 + 1,536 + 1,536 × 384 + 384 | 1,181,568 |
| Each block: two layer normalizations, 2 × 2 × 384 | 1,536 |
| Six blocks, 6 × 1,773,312 | 10,639,872 |
| Final layer normalization | 768 |
| LM head, 384 × 65 + 65 | 25,025 |
| **Total** | **10,788,929** |

Nearly all the parameters, 98.6 percent, are in the blocks, and two thirds of each block is the feedforward layer. The embeddings and the LM head are small because the vocabulary has only 65 characters; with a subword vocabulary they grow large, as [[bpe-tokenized-shakespeare-gpt]] shows.

The model class now also takes every hyperparameter as a constructor argument (walkthrough section 5.10). The configuration is not yet fully self-contained: the attention head still reads the global `C` and `block_size`, and `forward` and `generate` read the global `block_size`, so the arguments must match the globals. Packing the settings into a configuration object passed to every module, as nanoGPT does, would remove that coupling.

## Saving and loading checkpoints

A run of 10,000 steps on a model of this size takes long enough that losing it to an interruption is costly. A **checkpoint** saves the model's weights and the optimizer's state to disk. The optimizer state matters because Adam keeps running averages of each parameter's gradients; restarting without them would change the course of training. Step file: [train_gpt_5_12.py](https://github.com/mdb42/ml-demos/blob/master/gpt_text_model/steps/5_scaling%20the_model/train_gpt_5_12.py).

```diff
--- train_gpt_5_11.py
+++ train_gpt_5_12.py
@@ -304,2 +304,26 @@
 ####################################################################################################
+# Save the Model
+
+def save_checkpoint(model, optimizer, epoch, checkpoint_dir='checkpoints'):
+    if not os.path.exists(checkpoint_dir):
+        os.makedirs(checkpoint_dir)
+    checkpoint_path = os.path.join(checkpoint_dir, f'model_epoch_{epoch}.pth')
+    torch.save({
+        'model_state_dict': model.state_dict(),
+        'optimizer_state_dict': optimizer.state_dict(),
+        'epoch': epoch,
+    }, checkpoint_path)
+    print(f"Checkpoint saved: {checkpoint_path}")
+
+####################################################################################################
+# Load the Model
+def load_checkpoint(model, optimizer, checkpoint_path):
+    checkpoint = torch.load(checkpoint_path, map_location=device)
+    model.load_state_dict(checkpoint['model_state_dict'])
+    optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
+    start_epoch = checkpoint['epoch']
+    print(f"Resuming from epoch {start_epoch}")
+    return start_epoch
+
+####################################################################################################
 # Generating Text
```

The files are named `model_epoch_<n>.pth`, but `n` is the training step, not an epoch (a full pass over the data). Checkpoints make it possible to pause and resume training across sessions, to branch experiments from a given point, to share partly trained models, and to study how the model's output changes over training.

`torch.load` is given `map_location=device`, a change made in 2026 for this edition. The lecture saves no checkpoints; the walkthrough added them so that a long run could be paused and resumed, which happens on the computer that wrote them. A saved tensor records the device it lived on, and by default `torch.load` restores it to that device (PyTorch, `torch.load`). Without `map_location`, a checkpoint written during a run on a GPU cannot be loaded on a computer without one: loading stops with the error "Attempting to deserialize object on a CUDA device". `map_location` tells `torch.load` where to put the tensors instead, and mapping them to the current `device` makes a checkpoint portable between machines, as nanoGPT's are (Karpathy, 2022). That portability matters once checkpoints travel, most commonly when a model is trained on a borrowed or rented GPU and then used to generate text on a laptop. The later [[bpe-tokenized-shakespeare-gpt|tokenized version]] of the program already loaded its checkpoints this way, and the change was carried back from it.

## Resuming training from a checkpoint

The training loop now saves a checkpoint at every evaluation, every 100 steps, and the program tries to resume from a saved one before training. Step file: [train_gpt_5_13.py](https://github.com/mdb42/ml-demos/blob/master/gpt_text_model/steps/5_scaling%20the_model/train_gpt_5_13.py).

```diff
--- train_gpt_5_12.py
+++ train_gpt_5_13.py
@@ -328,2 +308,31 @@
 ####################################################################################################
+# Training Loop
+
+optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
+
+def train_model(start_step=0):
+    for step in range(start_step, num_train_steps):
+        xb, yb = get_batch('train')
+        logits = model(xb)
+        loss = compute_loss(logits, yb)
+        optimizer.zero_grad()
+        loss.backward()
+        optimizer.step()
+
+        if step % eval_interval == 0:
+            losses = estimate_loss()
+            print(f"Step {step}, Train Loss: {losses['train']}, Val Loss: {losses['val']}")
+            # Save checkpoint at each evaluation interval
+            save_checkpoint(model, optimizer, step)
+
+# Attempt to load from a checkpoint
+start_epoch = 0
+checkpoint_path = 'checkpoints/model_epoch_9900.pth'  # Replace with your checkpoint path
+if os.path.exists(checkpoint_path):
+    start_epoch = load_checkpoint(model, optimizer, checkpoint_path) + 1  # The saved step is done; resume after it
+
+# Start or resume training
+train_model(start_step=start_epoch)
+
+####################################################################################################
 # Generating Text
```

At most one interval of training, 100 steps, is lost to an interruption. Resuming is another addition beyond the lecture, which trains in a single uninterrupted run. Two details of this code were revised in 2026 for this edition, and both come down to being exact about which steps a checkpoint contains.

**Which file to resume from.** The resume path is written by hand and must name a file that exists. The original path, `model_epoch_9999.pth`, names the last step of the loop, a natural choice, but checkpoints are saved only at steps 0, 100, ..., 9,900, so that file is never written and the program starts afresh without any message saying so. The path now names `model_epoch_9900.pth`, the last checkpoint the loop writes, as the walkthrough's appendix did. The next step file names `model_epoch_4100.pth`, apparently a checkpoint from a real run.

**Where to resume.** The checkpoint for step $s$ is saved after that step's update, so it holds the weights after steps $0$ to $s$. The original code resumed at step $s$, so that step ran a second time, and its checkpoint was then overwritten with weights one update further on than its name says. The revised code resumes at $s + 1$. One repeated update does little harm to a model and is invisible in the output, but it is the familiar off-by-one question of resumable loops, and it breaks the property that a checkpoint's number states how much training it contains. A useful habit is to decide, and write in a comment, whether a saved counter means "the last step completed" or "the next step to run". Even with the change, a resumed run is not identical to an uninterrupted one, because the checkpoint does not save the random number generators that choose the batches and the dropout masks.

## Watching the model learn through samples

Loss numbers say how well the model predicts, but not what it has learned. The next step generates text from three prompts at every checkpoint, so that its progress can be read. Step file: [train_gpt_5_14.py](https://github.com/mdb42/ml-demos/blob/master/gpt_text_model/steps/5_scaling%20the_model/train_gpt_5_14.py).

```diff
--- train_gpt_5_13.py
+++ train_gpt_5_14.py
@@ -308,2 +308,23 @@
 ####################################################################################################
+# Generate Text
+
+def generate_text():
+    """Generates text starting from predefined prompts."""
+    model.eval()  # Switch dropout off for generation
+    scenarios = {
+        "Start with 'A'": "A",
+        "Start with 'The'": "The",
+        "Start with 'To be, or not to be, that is the '": "To be, or not to be, that is the "
+    }
+
+    for description, start_text in scenarios.items():
+        print(f"\n--- {description} ---")
+        idx = torch.tensor([encode(start_text)], dtype=torch.long).to(device)
+        generated_sequence = model.generate(idx, max_new_tokens=256)
+        generated_text = decode(generated_sequence[0].tolist())
+        print(generated_text)
+    model.train()  # Back to training mode, since training calls this function
+
+
+####################################################################################################
 # Training Loop
@@ -312,2 +333,3 @@
 
+# Update the training loop to call the generate_text_scenarios function at each checkpoint
 def train_model(start_step=0):
@@ -326,2 +348,4 @@
             save_checkpoint(model, optimizer, step)
+            # Generate text after saving the checkpoint
+            generate_text()
 
@@ -329,3 +353,3 @@
 start_epoch = 0
-checkpoint_path = 'checkpoints/model_epoch_9900.pth'  # Replace with your checkpoint path
+checkpoint_path = 'checkpoints/model_epoch_4100.pth'  # Replace with your checkpoint path
 if os.path.exists(checkpoint_path):
@@ -336,9 +360,3 @@
 
-####################################################################################################
-# Generating Text
-
-model.eval()  # Switch dropout off for generation
-idx = torch.zeros((1, 1), dtype=torch.long, device=device)
-generated_sequence = model.generate(idx, max_new_tokens=100)
-generated_text = decode(generated_sequence[0].tolist())
-print(generated_text)
+# Generate text after training
+generate_text()
```

The three prompts probe different things: `A` tests how the model begins a line; `The` tests common phrase openings; and `To be, or not to be, that is the ` tests what the model does with the most famous line in Shakespeare. As the following sections show, that line is not in the training text at all.

`generate_text` switches the model to evaluation mode before sampling, for the reason given with `train_gpt_5_4.py` above, and back to training mode before it returns, because the training loop calls it every 100 steps: without the second call, the next 100 steps would train with dropout switched off. The original `generate_text` sampled as the lecture code does, in training mode, after an `estimate_loss` that ends with `model.train()` (Karpathy, 2023), so the samples printed during training were drawn with dropout active. As a running view of progress they served their purpose; with the two calls they show the model as it would be used.

## The finished program

The finished `train_gpt.py` replaces the fixed sequence of "load, train, generate" with a small interactive program: it loads the most recent checkpoint it finds and then accepts the commands `train`, `load <step>`, `generate <prompt>`, `help` and `exit`. At start-up it looks for the checkpoint with the highest step number:

```python
def get_path_to_latest_checkpoint():
    """Return the path to the latest checkpoint file"""
    checkpoint_dir = 'checkpoints'
    if not os.path.exists(checkpoint_dir):
        return None

    # Only files named like model_epoch_<step>.pth, so other files in the folder are ignored
    checkpoint_files = [f for f in os.listdir(checkpoint_dir) if f.startswith('model_epoch_') and f.endswith('.pth')]
    if not checkpoint_files:
        return None

    checkpoint_files.sort(key=lambda x: int(x.split('_')[2].split('.')[0]))
    latest_checkpoint = checkpoint_files[-1]
    return os.path.join(checkpoint_dir, latest_checkpoint)
```

and loads it, recording in `start_epoch`, a variable at module level, where training should resume:

```python
def main():
    global start_epoch
    # Attempt to load from a checkpoint
    checkpoint_path = get_path_to_latest_checkpoint()
    if checkpoint_path and os.path.exists(checkpoint_path):
        start_epoch = load_checkpoint(model, optimizer, checkpoint_path) + 1  # The saved step is done; resume after it

    run()
```

Start-up was revised in three places in this edition, each a situation the walkthrough's own use of the program did not reach. Checkpointing was added to the walkthrough while a long training run was already under way, so from then on the program always started with a `checkpoints` folder in place, and a fresh start was never exercised. On a first run there is no such folder, so `get_path_to_latest_checkpoint` returns `None`, and the original code passed that straight to `os.path.exists`, which raises a `TypeError` for `None` instead of returning `False`; for someone running the program for the first time, it stopped before showing its menu. The test `checkpoint_path and ...` now handles it. The folder listing assumed that every file in `checkpoints/` is a checkpoint, which holds while only the program writes there; a stray file such as `desktop.ini` made the sort key raise an `IndexError`, and the listing now keeps only names of the form `model_epoch_<n>.pth`. And `main` stored the loaded step in a local variable that nothing read. Loading a checkpoint to generate from it worked as intended, but the `train` command started again from step 0 and overwrote the earlier checkpoints, so resuming training from the menu was not possible. `start_epoch` is now shared by `main`, the `load` command and the `train` command, and training resumes after the loaded step, as in `train_gpt_5_13.py`.

The interaction loop reads one command at a time:

```python
def run():
    global start_epoch
    print("Welcome to the GPT Text Model Trainer!")
    help()
    while True:
        command = input("Enter a command: ")
        if command == "exit":
            break
        elif command == "help":
            help()
        elif command.startswith("load"):
            parts = command.split()
            if len(parts) == 2 and parts[1].isdigit():
                load(int(parts[1]))
            else:
                print("Usage: load <epoch>")
        elif command == "train":
            train_model(start_step=start_epoch)
            start_epoch = num_train_steps  # Training is complete
        elif command.startswith("generate"):
            # Everything after the command is taken as the prompt.
            prompt = command[len("generate "):]
            generate(prompt or "The")
        else:
            print("Invalid command. Please try again.")
    pass
```

Its revisions all concern input that is not in the form the loop expects. Typed as intended, with a step number after `load` and a one-word prompt after `generate`, the original commands do their jobs; a tool has to answer whatever is typed. In the original loop, `help` was listed in the menu but answered "Invalid command"; `generate` used only the first word of the prompt (`command.split()[1]`), and Python raised an `IndexError` when no prompt was given; `load` raised an error when the step was missing or not a number; and `train` ignored the loaded step. Now `generate` takes everything after the command, with "The" as the default prompt, and after a completed run `start_epoch` is set to `num_train_steps`, so a second `train` does nothing instead of starting over. The `generate` function also reports characters that are not in the 65-character vocabulary, such as `"`, which tiny-shakespeare never uses, rather than stopping with a `KeyError` inside `encode`, and it switches the model to evaluation mode and back, like `generate_text`.

## From demonstration to program

The code in these articles is the revised version. The original, which I wrote as an undergraduate for a technical-writing course, follows a lecture in which Karpathy builds the model live, improvising as he goes; I followed it closely, from his spoken instructions and from what could be inferred about the steps he took off screen. The deliverable was a paper explaining the model to readers without a technical background, not a piece of software, and the code's job was to make each step of that explanation real: to train on tiny-shakespeare and generate text on one computer, as the lecture's code does. It does that job. The revisions concern what changes when the same code becomes a program in its own right, one that is run from a fresh start, stopped and resumed, moved between machines, pointed at other texts, or given input nobody planned for. Few of those situations arise in a live demonstration. In 2026, for this edition, the changes were made in the repository rather than documented (mdb42, 2026). Each was made in the step file where the code first appears and carried through every later file, so the diffs between steps still show only what each step is about. Each one illustrates a general practice:

- **A text file's encoding is part of its format.** Python's defaults suit tiny-shakespeare on every platform; for the other texts in the catalog on Windows, reading and writing without naming an encoding stopped with an error or doubled the line breaks ([[tiny-shakespeare-data-pipeline]]). Both programs also print a character that the output's encoding cannot represent as `?`, rather than stop with an error ([[bpe-tokenized-shakespeare-gpt]]).
- **Every new tensor belongs on the model's device.** The generation code, written before the program had a device, created its starting tensor on the CPU, which matters only on a computer with a GPU ([[bigram-language-model]]).
- **Generation needs evaluation mode.** Like the lecture's code, the original drew its samples with dropout active (`train_gpt_5_4.py` and the samples during training, above).
- **A checkpoint should load on any device.** `map_location` lets a checkpoint written on a GPU load on a CPU (above).
- **A checkpoint's number must say exactly what it contains.** The resume path named a step that is never saved, and resuming repeated the saved step (above).
- **Saved state must be written and read back.** The finished program loaded a checkpoint for generating but trained from step 0 (above), and the tokenized program did not save the last 99 steps of a run ([[bpe-tokenized-shakespeare-gpt]]).
- **Start-up must handle the empty and the unexpected case.** A first run without a checkpoint folder, or a stray file in it, stopped the program before its menu (above).
- **Input should be checked before it is used.** The interactive commands expected a well-formed argument and a prompt made of characters in the vocabulary (above).
- **Separate models need separate checkpoints, and a tokenizer must be saved completely.** Run in the same folder as the character-level program, the tokenized program loaded its checkpoints, and after its first run it no longer treated its special tokens as special ([[bpe-tokenized-shakespeare-gpt]]).

Two behaviors of the step files were kept as they are on purpose, because each is the problem the following step solves: in `train_gpt_2_6.py`, `batch_size = 32` has no effect because `get_batch` keeps its own default of 4 ([[bigram-language-model]]), and in `train_gpt_3_16.py` generation cannot continue once the sequence grows past `block_size` ([[building-self-attention]]).

## What training looks like

The walkthrough describes what to expect over a run, in three stages:

- **Early (about the first 20 percent).** The loss drops quickly as the model learns basic character patterns; generated text begins to show structure, such as spacing and capitalization; simple common words start to appear.
- **Middle (about 20 to 60 percent).** The loss falls more slowly as the model works on subtler patterns; coherent phrases and basic grammar appear, along with Shakespeare's vocabulary.
- **Late (the final 40 percent).** Improvements in the loss are small; the text looks increasingly like Shakespeare's style and the layout of a play script, and longer-range patterns appear.

In the run described in the walkthrough, the validation loss fell from 2.07 to 1.48 (the walkthrough does not say at which steps these were measured). For comparison, the nanoGPT README reports a best validation loss of 1.4697 for its character-level model with the same depth, width and context on the same text (Karpathy, 2022), and the bigram models of [[bigram-language-model]] cannot go below about 2.45 even on their training text. In [[perplexity-and-source-coding|perplexity]] terms, 1.48 nats per character is $e^{1.48} \approx 4.4$: the model is, on average, about as uncertain as a choice among four or five equally likely characters, against 65 for a uniform guess.

## Shakespeare-like text from the trained model

The walkthrough reports these samples from the trained model. The first:

```text
GLOUCESTER:
These art but bleeding love, these words:
Welcome, I bid thee, Romeo
I mean to live as I am, drunk with thee,
And spelling the rest in honor
I know a perfect request, but I have not need
```

The model has learned the form of the text: a speaker's name in capitals followed by a colon, short lines, archaic pronouns ("thee"), and phrases with the sound of Elizabethan verse ("bleeding love"). It has also crossed plays: in the training text, Gloucester is a speaker in the history plays (he opens *Richard III* with "Now is the winter of our discontent"), while Romeo belongs to *Romeo and Juliet*. A second sample:

```text
In suspicion'd applaud unpleased,
In rain, expectantly to steel death's bones;
And three fallows I leave and behold thy infection
Rid me of size, and not another dream
```

Several of these words do not occur anywhere in the training text: "suspicion'd", "fallows", "expectantly" and "spelling" are absent, and "honor" (from the first sample) appears there only as "honour". The model composed them from familiar pieces, for example the `'d` ending of verbs such as "banish'd" and the plural `s`, rather than copying them. That is what a character-level model can do and a word-level model with a fixed vocabulary cannot. The lines do not, however, keep a consistent meter or a coherent meaning.

What interested me most personally was the famous prompt. The model continued it differently each time and never with Hamlet's actual words:

```text
To be, or not to be, that is the earth
Which, shown now, I was in for hell!

To be, or not to be, that is the fruit
Given all who swears to hunger

To be, or  not to be, that is the point
Of sword drawn and arrows fallen
```

The walkthrough first read this as a sign that dropout had kept the model from overfitting to the phrase. The training text cannot support that reading, because *Hamlet* is not in tiny-shakespeare: the words "To be, or not to be" and "that is the question" never occur in it, and no speaker is named Hamlet. The model could not reproduce a line it never saw, with or without dropout. What the samples do show is that it continues an unfamiliar prompt in the style it learned, and differently on each draw, which is the sampling at work. The phrase "that is the" itself occurs only three times in the training text.

Just as often, the model produces text that keeps the structure of dialogue while saying nothing:

```text
BRUTUS:
Fawn, of 'tis not whom I
So doth I oft bride my heart to joys,
These state a tread in persuasion cut off.

Lord Mayor:
Into the shapes should be spoken by
Two on the been which of of the
```

The format is right: speaker names that occur in the training text, line lengths, punctuation. The content is not: "Two on the been which of of the" is a string of common words with no grammar.

## The shape of meaning

"Words without thoughts never to heaven go," says Claudius in *Hamlet* (Act 3, Scene 3), the play the model never read. The technical side of building a language model proved surprisingly approachable: with free tools, public-domain text and the basic principles of machine learning, we built a system that generates text with much of the look of Shakespeare. As its output shows, though, not all of that text means anything. Much of it keeps the expected format and structure without conveying information; we might say it is information-shaped without actually saying anything. With incoherence disguised as real information, the harder problem is not building these models but interpreting their outputs reliably and usefully.

That problem grows with the models. If a small character-level model can produce output that makes us pause over its meaning, interpretation will be harder for systems whose outputs are far more convincing. And if models eventually reason better than people in some domains, it becomes a real question how we would tell when a model is being incoherent from when we have reached the limits of our own understanding. The technical barriers to building language models are lower than one might expect; the philosophical and practical challenges of understanding what they produce remain.

## Beyond one sample at a time

This model generates text one character at a time along a single path. Large language models are often used differently. **Chain-of-thought prompting** has a model write out a series of intermediate reasoning steps before its answer, which Wei et al. (2022) showed improves large models' performance on arithmetic, commonsense and symbolic reasoning tasks. **Tree of Thoughts** (Yao et al., 2023) goes further: the model proposes several candidate intermediate steps, evaluates them itself, and searches over the resulting tree with lookahead and backtracking, rather than committing to one path. Extending a small generator like this one with such a search would be one way to experiment with more deliberate generation. Both move from plain next-token prediction towards structured inference built on top of it.

## Final thoughts on training a GPT model

Training a character-level GPT on Shakespeare teaches more than its implementation. As the model learned Shakespeare's patterns one character at a time, building it meant breaking a complex architecture into its basic components, and each step, from bigram predictions to multi-head attention, showed something about language modeling. The gap between this model and industrial ones is vast: they use subword tokens rather than characters, and train on a large share of the world's written text rather than one author. But the principles are the same: attention to context, learned patterns, and probabilistic prediction. Natural next experiments are other tokenizations (the next article, [[bpe-tokenized-shakespeare-gpt]], tries one), larger datasets, and more deliberate decoding.

## References

- Hinton, G. E., Srivastava, N., Krizhevsky, A., Sutskever, I., and Salakhutdinov, R. R. (2012). Improving neural networks by preventing co-adaptation of feature detectors. arXiv:1207.0580.
- Karpathy, A. (2022). nanoGPT [Software repository, MIT license]. https://github.com/karpathy/nanoGPT. Cited: README, validation loss of the shakespeare_char model; `train.py` and `sample.py` (`map_location=device` when loading a checkpoint, `model.eval()` before sampling).
- Karpathy, A. (2023). Let's build GPT: from scratch, in code, spelled out [Video lecture]. https://www.youtube.com/watch?v=kCc8FmEb1nY. Code: https://github.com/karpathy/ng-video-lecture
- mdb42 (2026). Fix bugs in the GPT walkthrough programs and step files [Pull request #1]. ml-demos. https://github.com/mdb42/ml-demos/pull/1
- PyTorch. `torch.load` documentation (the `map_location` argument). https://docs.pytorch.org/docs/stable/generated/torch.load.html
- PyTorch. `torch.nn.Module` documentation (`train` and `eval`). https://docs.pytorch.org/docs/stable/generated/torch.nn.Module.html
- PyTorch. `torch.nn.Dropout` documentation (scaling by $1/(1-p)$ during training, identity during evaluation). https://docs.pytorch.org/docs/stable/generated/torch.nn.Dropout.html
- Shakespeare, W. *Hamlet*, Act 3, Scene 3. Folger Shakespeare Library edition, https://www.folger.edu/explore/shakespeares-works/hamlet/
- Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., and Polosukhin, I. (2017). Attention is all you need. In *Advances in Neural Information Processing Systems 30*. arXiv:1706.03762. Cited: Section 3.2.2 (head size 64), Section 5.4 (residual dropout).
- Wei, J., Wang, X., Schuurmans, D., Bosma, M., Ichter, B., Xia, F., Chi, E., Le, Q., and Zhou, D. (2022). Chain-of-thought prompting elicits reasoning in large language models. arXiv:2201.11903.
- Yao, S., Yu, D., Zhao, J., Shafran, I., Griffiths, T. L., Cao, Y., and Narasimhan, K. (2023). Tree of thoughts: Deliberate problem solving with large language models. In *Advances in Neural Information Processing Systems 36*. arXiv:2305.10601.
- Code for this article: [gpt_text_model/steps/5_scaling the_model](https://github.com/mdb42/ml-demos/tree/master/gpt_text_model/steps/5_scaling%20the_model) and [train_gpt.py](https://github.com/mdb42/ml-demos/blob/master/gpt_text_model/train_gpt.py) in github.com/mdb42/ml-demos.
