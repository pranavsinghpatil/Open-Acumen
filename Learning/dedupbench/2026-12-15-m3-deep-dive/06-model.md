# 6. `model.py`: the GPT model

## Why this file exists
This is the "student's brain": the thing we train on each pile and then score. It's a
**GPT-style Transformer**, the same design behind ChatGPT, just tiny: 6.9 million
parameters against GPT-3's 175 billion.

## The one job: predict the next token
Give the model a window of 256 tokens. At **every position** it guesses which token comes next.

```
input:   The  cat  sat  on   the
target:  cat  sat  on   the  mat
```
Position 1 sees "The" and should guess "cat". Position 5 sees "The cat sat on the" and should
guess "mat". One window gives 256 guessing exercises at once.

The rule: a position may look only at itself and **earlier** tokens, never later ones.
Otherwise it could just peek at the answer. This is called **causal** (or masked) attention.

## What the model outputs
For each position it outputs **8,192 scores**, one per vocabulary piece. These are called
**logits**. Bigger means "more likely next". Turned into probabilities, they might say
"mat" 30%, "floor" 12%, "sofa" 8%, and so on.

## The parts, in the order data flows through them

**1. Token embedding:** a lookup table with one row of 256 numbers per vocabulary piece
(8,192 × 256 = 2.1M parameters). It turns each token number into a list of 256 numbers that
can carry *meaning*. Training moves similar words closer together.
*Analogy:* each word gets a 256-question personality profile, learned rather than hand-written.

**2. Position embedding:** another table, one row per position 0 to 255. It's added on, so the
model knows *where* each word is. "Dog bites man" ≠ "man bites dog".

**3. Six Transformer blocks.** Each block refines every position's 256 numbers in two steps:

- **Self-attention (look around):** each position asks "which earlier words matter for me?"
  and gathers information from them.
  *Analogy:* reading "she" in a sentence, you look back to find who "she" is.
  How it works: every position makes three vectors. The **query** is "what I'm looking for",
  the **key** is "what I contain", and the **value** is "what I'll share". A query that
  matches a key well gets a big weight, and the position takes a weighted mix of the values.
  We use **8 heads**: 8 independent lookers, each free to focus on something different
  (grammar, topic, names…).

- **Feed-forward (think):** a small 2-layer network applied to each position on its own:
  256 → 1,024 → 256 numbers, with a **GELU** in between. GELU is a smooth "bend" that lets the
  network learn non-straight-line patterns.

- Around both steps:
  - **LayerNorm** rescales the numbers to a steady range before each step, which keeps
    training stable.
  - **Residual connection** (`x = x + step(x)`): each step *adds* to what was there instead of
    replacing it. Information can flow through all 6 blocks without fading out.

**4. Final LayerNorm + output head:** turns each position's 256 numbers into 8,192 logits.
The head **reuses the token-embedding table** ("weight tying", as GPT-2 does). That saves
2.1M parameters and works well.

## Parameter count (our config)
| Part | Parameters |
|---|---|
| Token embedding (shared with output head) | 2,097,152 |
| Position embedding | 65,536 |
| One block (attention + feed-forward + norms) | 789,760 |
| × 6 blocks | 4,738,560 |
| **Total** | **6,901,760 ≈ 6.9M** |

## The code, piece by piece

```python
@dataclass(frozen=True)
class ModelConfig:
    vocab_size: int = 8192
    context: int = 256   # tokens per window
    layers: int = 6      # number of blocks
    heads: int = 8       # attention heads per block
    width: int = 256     # numbers per position
    dropout: float = 0.0
```
A **dataclass** is a simple container for settings. `frozen=True` means it can't be changed
after creation, so a config can't be modified by accident halfway through a run.

```python
q, k, v = self.qkv(x).split(width, dim=2)
y = F.scaled_dot_product_attention(q, k, v, is_causal=True)
```
One linear layer makes query, key and value together, which we split into three.
PyTorch's built-in attention does the "match queries to keys, mix values" step.
`is_causal=True` is the no-peeking rule.

```python
x = x + self.attention(self.norm1(x))
x = x + self.feed_forward(self.norm2(x))
```
One block: normalise → attend → add back; normalise → think → add back.

```python
x = self.token_embedding(tokens) + self.position_embedding(positions)
for block in self.blocks:
    x = block(x)
logits = self.head(self.final_norm(x))
return F.cross_entropy(logits.view(-1, logits.size(-1)), targets.reshape(-1))
```
The whole model in 4 lines. Given the correct next tokens (`targets`), it returns the
**loss** instead of the logits (note 7).

```python
nn.init.normal_(module.weight, mean=0.0, std=0.02)
```
**Initialisation:** before training, all parameters are small random numbers. *Which* random
numbers depends on the **seed**. That's the "starting brain".

## Check questions
1. Why can't position 10 look at position 11?
2. What do the 8,192 logits at a position represent?
3. What do attention and feed-forward each do, in one sentence each?
4. What does the seed change about the model?
