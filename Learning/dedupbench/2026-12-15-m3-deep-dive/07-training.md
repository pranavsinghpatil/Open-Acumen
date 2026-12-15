# 7. `train.py`: how the model learns, and how we score it

## Why this file exists
`model.py` defines the brain. `train.py` is the **study routine** that fills it with
knowledge, plus the **exam** that scores it.

## Idea 1: loss, the number that says "how wrong"
For each position, the model gives a probability to the correct next token. If it gave the
right answer 50%, that's good. If it gave it 0.1%, that's bad.

**Cross-entropy loss** = −log(probability given to the correct token), averaged over all positions.

| Probability on the right answer | Loss |
|---|---|
| 100% | 0 (perfect) |
| 50% | 0.69 |
| 1% | 4.6 |
| 1/8,192 (pure guessing) | 9.0 |

So a brand-new model starts near **9.0**. Our runs ended near **4.6**.

## Idea 2: learning = nudging every parameter downhill
Analogy: **finding the bottom of a valley in fog.** You can't see the valley, but you can feel
which way the ground slopes under your feet. Take a small step downhill, feel again, repeat.

- The "ground" is the loss. The "position" is the 6.9M parameters.
- **Backpropagation** (`loss.backward()`) works out, for every parameter, which direction
  makes the loss smaller. That direction is the **gradient**.
- The **optimiser** takes the step. We use **AdamW**, a smarter stepper that adapts the step
  size per parameter and gently pulls weights toward zero (**weight decay**, 0.1), which
  discourages memorising.

## Idea 3: the learning rate, i.e. how big each step is
Too big and you jump over the valley. Too small and you never get there. Our **schedule**:
1. **Warm-up** (first 100 steps): grow from tiny to 0.001. At the start the gradients are
   chaotic, so we step carefully.
2. **Cosine decay** (the rest): slowly shrink to 0.0001 along a smooth curve, taking
   finer steps as we settle into the valley.

## Idea 4: batches and steps
Each **step** uses a **batch** of **64 random windows × 256 tokens = 16,384 tokens**.
30,000,000 tokens ÷ 16,384 = **1,831 steps**, the number in your log.

Random windows mean each step sees bits of many different pages. With a 48M-token pile and
a 30M-token budget, the model reads roughly 62% of its pile (**0.62 epochs**). An **epoch**
is one full read of the pile.

## Idea 5: the exam, and perplexity
After training, we score the model on the 2,000 exam pages: the **same** 1M tokens for every
model, cut into consecutive 256-token windows. We compute the average loss on them
(**validation loss**) and convert it:

**Perplexity = e^(loss).** Our loss 4.653 → e^4.653 ≈ **104.9**.

Meaning: the model is, on average, as unsure as if it were **choosing evenly between ~105
tokens**. Pure guessing would be 8,192. Lower is better.

## The code, piece by piece

```python
@dataclass(frozen=True)
class TrainConfig:
    tokens: int = 30_000_000
    batch_size: int = 64
    learning_rate: float = 1e-3      # 0.001
    min_learning_rate: float = 1e-4  # 0.0001
    warmup_steps: int = 100
    weight_decay: float = 0.1
    eval_tokens: int = 1_000_000
```
All training settings. `30_000_000` is just 30000000 written readably.

```python
def sample_batch(tokens, context, batch_size, generator):
    starts = torch.randint(len(tokens) - context, (batch_size,), generator=generator).tolist()
    x = np.stack([tokens[s : s + context] for s in starts])
    y = np.stack([tokens[s + 1 : s + 1 + context] for s in starts])
```
Pick 64 random start points. `x` is the window, and `y` is the *same window shifted by one*:
the answers. The `generator` is seeded, so the batches are the same every run with that seed.

```python
set_seed(seed)
model = GPT(model_config).to(device)
optimizer = torch.optim.AdamW(model.parameters(), lr=..., weight_decay=...)
```
Fix all randomness, build a fresh model, move it to the GPU (`.to("cuda")`), and create the
optimiser.

```python
for step in range(steps):
    for group in optimizer.param_groups:
        group["lr"] = learning_rate(step, steps, train_config)   # schedule
    x, y = sample_batch(...)                                     # get a batch
    with torch.autocast(device_type="cuda", dtype=torch.float16, enabled=use_amp):
        loss = model(x.to(device), y.to(device))                 # guess + measure
    optimizer.zero_grad(set_to_none=True)                        # clear old gradients
    scaler.scale(loss).backward()                                # backpropagation
    scaler.unscale_(optimizer)
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)      # cap step size
    scaler.step(optimizer)                                       # take the step
    scaler.update()
```
That's the heart of all deep learning: **guess → measure → find direction → step**, repeated.
- `autocast(float16)` is **mixed precision**: the GPU does most maths in 16-bit numbers, which
  is about 2× faster on a T4. The `scaler` multiplies the loss up first, so tiny gradients
  don't round to zero in 16-bit.
- `clip_grad_norm_(…, 1.0)`: if a gradient is unusually huge, shrink it, so one bad batch
  can't throw the model off.

```python
if (step + 1) % max(1, steps // 10) == 0:
    logger.info("step %d/%d, train loss %.4f", ...)
```
Print progress every 10% of steps. Those are the `step 183/1831, train loss 6.04` lines.

```python
@torch.no_grad()
def evaluate(model, tokens, max_tokens, device):
```
The exam. `no_grad` = don't compute gradients (we're not learning here), which saves memory
and time. `model.eval()` switches off training-only behaviour.

```python
return {"val_loss": ..., "val_perplexity": math.exp(val_loss), "final_train_loss": ...,
        "parameters": ..., "steps": ..., "train_tokens_seen": ..., "train_tokens_unique": ...,
        "epochs": ..., "seconds": ...}
```
Everything we report about a run.

## What it produced in our run
- Every run: 1,831 steps, about 3 minutes on the T4.
- Train loss: ~6.0 at step 183 → ~4.58 at the end.
- Validation loss ≈ 4.65 → perplexity ≈ 105.

## Check questions
1. A model starts with loss ~9.0. Why that number?
2. In the fog-valley analogy, what are the gradient and the learning rate?
3. Why do we shift the window by one token to get the answers?
4. What does a perplexity of 105 mean in plain words?
