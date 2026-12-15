# 1. The big picture

## The question
Big language models (like ChatGPT) learn from huge piles of web pages. The web is full of
copies: the same article on many sites, the same cookie banner on millions of pages. People
remove these copies before training ("deduplication"), because they believe it helps.

**M1 and M2** built tools to *find* copies:
- M1, **exact dedup:** finds pages that are identical, letter for letter.
- M2, **MinHash + LSH:** finds pages that are *nearly* identical (e.g. 80% the same).

**M3** asks the next question: *does removing them actually make a model better?* To know,
we have to train a model and measure it.

## The analogy for all of M3
We train a **student** who learns to read by one exercise only: *cover the next word, guess
it, check.* We give three identical students three different reading piles, then give all
three the same exam. Whoever scores best had the best pile.

| Real thing | In the analogy |
|---|---|
| FineWeb | A giant library |
| 60,000 sampled pages | The books we borrow |
| Validation set (2,000 pages) | The exam, locked away |
| `raw`, `exact`, `minhash` | Three reading piles |
| Tokenizer | A dictionary that turns words into numbers |
| Model | The student's brain |
| Training | Studying |
| Perplexity | The exam score (lower = better) |
| Seed | Which random "starting brain" the student has |

## The flow, start to end

```
FineWeb (Hugging Face)
   │  data.py: sample 60,000 pages, a few from many places
   ▼
60,000 pages
   │  variants.py: lock away 2,000 as the exam, remove leaked copies
   ▼
58,000 training pages ──► raw      (all of them)
                     ├──► exact    (identical copies removed)
                     └──► minhash  (identical + near copies removed)
   │  tokenizer.py: learn a dictionary of 8,192 text pieces, turn every pile into numbers
   ▼
raw.npy, exact.npy, minhash.npy, validation.npy   (files of numbers)
   │  model.py + train.py: train a fresh model on each pile, 3 times (seeds 0, 1, 2)
   ▼
9 trained models, each scored on the same exam
   │  experiment.py: average the 3 scores per pile
   ▼
Results table
```

The notebook runs this in **3 commands**:
1. `dedupbench prepare`: everything above the "9 trained models" line
2. `dedupbench train --all`: the 9 training runs
3. `dedupbench summarise`: the results table

## Why it's a fair test
**Change only one thing at a time.** To test whether a new charger charges your phone faster,
you'd use the same phone, start at the same battery level, and swap only the charger.

In M3, every model has the same size and settings, reads the same amount of text (30M tokens),
and starts from the same random seed. The **only** thing that changes is the pile. So any
difference in score must come from the pile.

## Words you'll meet (one line each)
- **Token:** a small piece of text (a word or part of a word), stored as a number.
- **Model:** a function with millions of adjustable numbers (**parameters**) that takes tokens
  in and predicts the next token.
- **Training:** adjusting those numbers so the predictions get better.
- **Loss:** how wrong a prediction was. Training tries to make it small.
- **Perplexity:** loss turned into an easy-to-read score: "how many words is the model
  choosing between".
- **Seed:** a number that fixes all randomness, so a run can be repeated exactly.
- **GPU:** a chip that does many multiplications at once, which makes training fast.

## Check questions
1. In one sentence, what is M3 testing?
2. Why do all 9 models read exactly 30M tokens, whatever the pile's size?
3. Which file turns text into numbers? Which one learns from them?
