# 12. Lessons: the hard parts, step by step

The five topics that were still unclear after the first read: perplexity, batches/steps/
epochs, the training loop, `data.py`, and the model's flow. Every code block here is
**runnable in a Colab cell**. Run them, change one number, and watch what changes.
Lessons 1–4 need nothing installed; lesson 5 needs the project installed (notebook cell 2).

---

## Lesson 1: perplexity (recap)

**Perplexity = "how many words the model is torn between", on average.**

- The model gives a probability to the correct next word, e.g. 25%.
- **Loss** = −log(probability) = −log(0.25) = 1.386.
- **Perplexity** = e^loss = e^1.386 = **4**. In other words, 1 ÷ 0.25.

| Probability on the right word | Loss | Perplexity ("torn between") |
|---|---|---|
| 100% | 0 | 1 |
| 50% | 0.69 | 2 |
| 25% | 1.39 | 4 |
| 1% | 4.6 | 100 |
| 1 in 8,192 (pure guess) | 9.0 | 8,192 |

On the exam, our models averaged loss 4.653 → perplexity **≈105**. Training shrank
"torn between 8,192" to "torn between ~105".

It's measured on **unseen** exam pages, so a low number means real learning, not
memorising (memorising = **overfitting**: good on training pages, bad on new ones).

---

## Lesson 2: batches, steps, epochs, the mechanics

### First, how text sits in memory
After tokenizing, a whole pile is **one long line of numbers**, every page glued end to end
(with `<|endoftext|>` between pages). Nothing else: no pages, no sentences, just a stream.

### What a "card" (window) is
Pick a random position in the stream and cut out 256 numbers in a row. That's the input,
`x`. Now cut again **one position later**. That's the answer sheet, `y`. In `y`, position k
holds the word that comes *after* position k of `x`. So one card is 256 guessing exercises.

### See it with real (tiny) numbers
A pretend pile of 14 words, cards of 4 tokens, 2 cards per batch:

```python
import numpy as np

words = "the cat sat on the mat . the dog sat on the log .".split()
vocab = sorted(set(words))                      # every distinct word, once
word_to_id = {w: i for i, w in enumerate(vocab)}
tokens = np.array([word_to_id[w] for w in words])
print("vocab:       ", vocab)
print("token stream:", tokens)

context, batch_size = 4, 2                      # cards of 4 tokens, 2 cards per round
rng = np.random.default_rng(0)
starts = rng.integers(0, len(tokens) - context, size=batch_size)
for s in starts:
    x = tokens[s : s + context]                 # the card
    y = tokens[s + 1 : s + 1 + context]         # the answers: same card shifted by one
    print("start", s, " x:", [vocab[i] for i in x], "  y:", [vocab[i] for i in y])
```
Output:
```
vocab:        ['.', 'cat', 'dog', 'log', 'mat', 'on', 'sat', 'the']
token stream: [7 1 6 5 7 4 0 7 2 6 5 7 3 0]
start 8  x: ['dog', 'sat', 'on', 'the']   y: ['sat', 'on', 'the', 'log']
start 6  x: ['.', 'the', 'dog', 'sat']   y: ['the', 'dog', 'sat', 'on']
```
**Read the first card column by column:** after "dog" the answer is "sat", after "dog sat"
it's "on", after "dog sat on" it's "the", after "dog sat on the" it's "log".
4 tokens = 4 exercises.

### Batch, step, epoch
- **Batch** = several cards processed together. Here 2; in M3, **64**.
- **Step** = one round: take a batch → model guesses → measure loss → adjust the
  weights once. Then a **new** random batch.
- **Epoch** = enough steps to have read as many tokens as the pile holds.

**M3's numbers:** 64 cards × 256 tokens = **16,384 tokens per step**.
30,000,000 ÷ 16,384 = **1,831 steps**. The `raw` pile has 48,052,208 tokens, so
30M ÷ 48M = **0.62 epochs**.

### Why 64 cards at once?
1. **Speed:** a GPU does 64 cards in parallel, almost as fast as 1.
2. **Steadier direction:** each card "votes" on how to adjust; averaging 64 votes cancels out
   the noise of any single odd card.

### Why it matters for dedup
At 0.62 epochs, the model sees most pages **once or never**, so a duplicate is read at most
about twice. At several epochs, a duplicated page is read many more times than a unique one,
and the model starts memorising it. That's when dedup is expected to help most.

---

## Lesson 3: one training step, line by line (watch a model learn)

The full M3 loop is in `train.py`. Below is the **same loop** on a model so small you can
see everything. The model is just a table: for each word, a score for every possible next
word. (It looks back only **one** word; GPT looks back up to 256 using attention, but the
training loop is identical.)

```python
import torch
import torch.nn.functional as F

torch.manual_seed(0)
words = "the cat sat on the mat . the dog sat on the log .".split() * 20
vocab = sorted(set(words))
word_to_id = {w: i for i, w in enumerate(vocab)}
data = torch.tensor([word_to_id[w] for w in words])
V = len(vocab)                                  # 8 words
context, batch_size = 4, 8

# The smallest possible "language model": a table with one row per word.
# Row i holds V scores: how likely each word is to come AFTER word i.
model = torch.nn.Embedding(V, V)
optimizer = torch.optim.AdamW(model.parameters(), lr=0.1)

for step in range(101):
    starts = torch.randint(len(data) - context, (batch_size,))          # 1. pick cards
    x = torch.stack([data[s : s + context] for s in starts])
    y = torch.stack([data[s + 1 : s + 1 + context] for s in starts])
    logits = model(x)                                                    # 2. guess
    loss = F.cross_entropy(logits.view(-1, V), y.view(-1))              # 3. how wrong?
    optimizer.zero_grad()                                                # 4. clear old directions
    loss.backward()                                                      # 5. find downhill direction
    optimizer.step()                                                     # 6. take one step
    if step % 20 == 0:
        print(f"step {step:3d}   loss {loss.item():.3f}   perplexity {loss.exp().item():.2f}")

probs = F.softmax(model(torch.tensor([word_to_id["sat"]])), dim=-1)[0]
print("After 'sat', the model predicts:")
for i in probs.argsort(descending=True)[:3]:
    print(f"   {vocab[i]!r:8} {probs[i].item():.0%}")
```
Output:
```
step   0   loss 3.139   perplexity 23.07
step  20   loss 0.840   perplexity 2.32
step  40   loss 0.431   perplexity 1.54
step  60   loss 0.418   perplexity 1.52
step  80   loss 0.420   perplexity 1.52
step 100   loss 0.506   perplexity 1.66
After 'sat', the model predicts:
   'on'     98%
   'dog'    1%
   'cat'    0%
```

### The six numbered lines are the whole of deep learning
1. **Pick cards:** random windows `x` and their answers `y` (lesson 2).
2. **Guess:** `model(x)` returns, for every position, a score for each of the 8 words (the **logits**).
3. **How wrong:** `cross_entropy` turns the scores into probabilities and takes
   −log(probability of the correct word), averaged over all positions = the **loss**.
4. **Clear old directions:** PyTorch adds up gradients by default, so wipe last step's.
5. **Find the downhill direction:** `loss.backward()` works out, for **every number in the
   table**, whether nudging it up or down would lower the loss, and how strongly. That is the
   **gradient**.
6. **Take one step:** the optimiser (AdamW) nudges every number a little in its downhill
   direction. **Learning rate** (`lr=0.1`) = how big the nudge is.

### Why the loss stops at ~0.42 instead of 0
After "sat" the next word is **always** "on", so the model learns it (98%). But after "the"
it can be cat, mat, dog or log, **equally often**. No model can do better than 25% each
there. Those positions keep the loss above zero. **Some uncertainty is in the language
itself.** That's also why real models never reach perplexity 1.

### Things to try (change one at a time)
- `lr=0.1` → `lr=0.001`: after 100 steps the loss is still ~3.0. The steps are too small to
  get anywhere in time.
- `lr=0.1` → `lr=50.0`: the loss gets stuck bouncing around ~1.0 instead of settling at ~0.42.
  The steps are so big they keep jumping over the bottom of the valley.
- `batch_size = 8` → `1`: the loss line gets jumpier from step to step (each step now
  averages 4 exercises instead of 32).

(These are the results we got with seed 0; yours will match if you keep the seed.)

### How M3's `train.py` adds to this loop
| Addition | Why |
|---|---|
| **Learning-rate schedule** (warm up 100 steps, then cosine decay) | Small careful steps at first, big ones in the middle, fine ones at the end |
| **Gradient clipping** (`clip_grad_norm_ 1.0`) | If one batch gives a huge gradient, shrink it so the model isn't thrown off |
| **Mixed precision** (`autocast` + `GradScaler`) | Do the maths in 16-bit on the GPU, ~2× faster; the scaler prevents tiny numbers rounding to 0 |
| **Seeded generator** | The same seed picks the same cards in the same order, so runs repeat exactly |
| **Progress log** every 10% | The `step 183/1831, train loss …` lines |
| **`evaluate()` at the end** | The exam: same 1M exam tokens for every model, no learning (`no_grad`) |

---

## Lesson 4: `data.py`, simplified

**The goal:** 60,000 pages drawn from *all over* FineWeb, the same every run, without loading
too much into memory at once.

**The structure:** FineWeb = 15 files (bookcases). Each file is split into **row groups**
(shelves) of consecutive pages, and pages on one shelf come from the same crawl month.
A row group can be read **by itself**, without reading the rest of the file.

Here is the exact logic of `sample_fineweb`, on a pretend library small enough to print:

```python
import random

# A tiny pretend FineWeb: 3 files ("bookcases"), each with 4 row groups ("shelves")
# of 5 pages. A page is just a label like "f1-s2-p3" (file 1, shelf 2, page 3).
library = {
    f"file{f}": [[f"f{f}-s{s}-p{p}" for p in range(5)] for s in range(4)]
    for f in range(3)
}

# 1. Write down every shelf: (file, shelf number). data.py reads this from file metadata.
shelves = [(name, s) for name in sorted(library) for s in range(len(library[name]))]
print("all shelves:", len(shelves))

# 2. Shuffle the list of shelves with a fixed seed: same "random" order every run.
rng = random.Random(42)
rng.shuffle(shelves)

# 3. Visit shelves in that order; take at most 2 random pages from each.
n, per_shelf = 7, 2
sample = []
for name, s in shelves:
    pages = library[name][s]                         # read ONE shelf (one row group)
    take = min(per_shelf, len(pages), n - len(sample))
    sample += rng.sample(pages, take)                # distinct random pages from it
    print(f"visited {name} shelf {s}: took {take}, total {len(sample)}")
    if len(sample) == n:
        break

# 4. Shuffle the pages themselves, so the first ones (the exam) are a fair mix.
rng.shuffle(sample)
print("sample:", sample)
```
Output:
```
all shelves: 12
visited file1 shelf 3: took 2, total 2
visited file1 shelf 1: took 2, total 4
visited file0 shelf 2: took 2, total 6
visited file2 shelf 0: took 1, total 7
sample: ['f1-s1-p0', 'f2-s0-p4', 'f1-s3-p0', 'f1-s1-p1', 'f0-s2-p1', 'f0-s2-p0', 'f1-s3-p4']
```

### Mapping to the real `data.py`
| Toy step | Real `data.py` | Real numbers |
|---|---|---|
| `library` | `HfFileSystem()` + `fs.glob(pattern)`: the 15 Parquet files on Hugging Face | 15 files |
| 1. list shelves | open each file, read only its **metadata** (`num_row_groups`) | 14,874 row groups |
| 2. shuffle shelves | `rng.permutation(len(row_groups))` with seed 42 | same order every run |
| 3. read ONE shelf | `read_row_group(group, columns=["text"])` downloads just that block, just the text | ~one block in memory |
| take ≤ 2 | take ≤ **500** pages per row group | 60,000 ÷ 500 ≈ 120 row groups |
| forget the shelf | `del texts`, `gc.collect()`, `release_unused()` free the memory | peak 1.0 GB |
| 4. shuffle pages | `rng.permutation(len(documents))` | the first 2,000 become a fair exam |

**Try:** change `per_shelf = 2` to `1`. You'll visit more shelves for the same 7 pages, so the
sample is more spread out. That's the trade-off behind 500: smaller = more spread, but more
blocks to download.

---

## Lesson 5: `model.py`, following one sentence through the model

**What goes in:** token ids. **What comes out:** for every position, 8,192 scores (one per
vocabulary piece). The highest score is the model's best guess for the next token.

```python
import torch
from dedupbench.model import GPT, ModelConfig

torch.manual_seed(0)
model = GPT(ModelConfig(vocab_size=8192, context=256, layers=6, heads=8, width=256)).eval()

tokens = torch.tensor([[464, 3797, 3332, 319, 262]])   # 1 sentence, 5 token ids
positions = torch.arange(tokens.shape[1])               # 0, 1, 2, 3, 4
print("0. token ids          ", tuple(tokens.shape))

x = model.token_embedding(tokens)
print("1. token embedding    ", tuple(x.shape))
x = x + model.position_embedding(positions)
print("2. + position         ", tuple(x.shape))
for block in model.blocks:
    x = block(x)
print("3. after 6 blocks     ", tuple(x.shape))
logits = model.head(model.final_norm(x))
print("4. logits             ", tuple(logits.shape))
print("5. best guess per position:", logits.argmax(dim=-1).tolist())
print("   parameters:", f"{model.num_parameters():,}")
```
Output:
```
0. token ids           (1, 5)
1. token embedding     (1, 5, 256)
2. + position          (1, 5, 256)
3. after 6 blocks      (1, 5, 256)
4. logits              (1, 5, 8192)
5. best guess per position: [[1351, 3312, 3096, 5397, 2348]]
   parameters: 6,901,760
```

### Reading the shapes
A **shape** says how many numbers there are along each direction. `(1, 5, 256)` = 1 sentence ×
5 positions × 256 numbers per position.

0. **`(1, 5)`**: 5 token ids, one sentence.
1. **Token embedding → `(1, 5, 256)`**: each id is replaced by its row in an 8,192 × 256
   table: 256 numbers that describe that token. These rows are learned during training;
   similar tokens end up with similar rows.
2. **+ position → still `(1, 5, 256)`**: we *add* a learned row for position 0, 1, 2…
   so the same word at a different place looks slightly different.
3. **6 blocks → still `(1, 5, 256)`**: the shape never changes inside the blocks; the
   numbers get *richer*. Each block:
   - **attention:** each position mixes in information from itself and **earlier** positions
     (never later ones). Position 4 ("the") can gather "someone sat on…" from positions 0–3.
   - **feed-forward:** each position processes what it gathered, on its own.
   - plus **LayerNorm** (keeps numbers in a steady range) and the **residual** `x + …`
     (adds to what was there, never replaces it).
4. **Head → `(1, 5, 8192)`**: each position's 256 numbers become 8,192 scores, one per
   possible next token.
5. **argmax** picks the highest score at each position = the guess.

**Why the guesses are meaningless here:** this model was just created with random weights
(the seed decides which). It has learned nothing, so its guesses are random ids. Training
(lesson 3) is what turns these random numbers into useful ones. Note that M3 did **not save
the trained weights**, only each run's scores, because the experiment needed the scores, not the models.

### Where the 6.9M numbers live
| Part | Count |
|---|---|
| Token table 8,192 × 256 (shared with the head) | 2,097,152 |
| Position table 256 × 256 | 65,536 |
| Each block (attention 263k + feed-forward 525k + norms) | 789,760 |
| × 6 blocks | 4,738,560 |
| **Total** | **6,901,760** |

---

## Check questions
1. In lesson 2's first card, what is the 3rd exercise (input → answer)?
2. In lesson 3, why can't the loss reach 0?
3. What happens to the loss if you make the learning rate huge? Why?
4. In `data.py`, why do we read only the `text` column and one row group at a time?
5. In lesson 5, the shape stays `(1, 5, 256)` through all 6 blocks. So what *changes*?
