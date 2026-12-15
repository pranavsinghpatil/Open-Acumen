# 9. Reading the results

## The table
```
| Variant | Seeds | Unique train tokens | Epochs | Val loss        | Val perplexity |
| raw     | 3     | 48,052,208          | 0.62   | 4.6531 ± 0.0174 | 104.92 ± 1.82 |
| exact   | 3     | 48,052,208          | 0.62   | 4.6531 ± 0.0174 | 104.92 ± 1.82 |
| minhash | 3     | 48,042,033          | 0.62   | 4.6599 ± 0.0068 | 105.63 ± 0.72 |
```

## Each column
- **Seeds:** 3 runs per pile, each with a different random starting brain.
- **Unique train tokens:** the pile's size. `minhash` is ~10,000 tokens smaller (37 pages removed).
- **Epochs 0.62:** each model read 30M tokens, 62% of its pile.
- **Val loss / Val perplexity:** the exam score. Lower is better.
- **`±` (standard deviation):** how much the 3 seeds disagree. It measures **noise**: the
  score changes this much just from a different random start, with the *same* data.

## Reading it like a scientist
**Rule:** a difference between two piles counts only if it's clearly **bigger than the noise**.

- `raw` vs `exact`: **identical**, down to every decimal. Exact dedup found 0 copies, so the
  piles were the same pages. Same pages + same seed = same run. This is also proof that the
  setup is **fully reproducible**.
- `raw` vs `minhash`: 105.63 vs 104.92, a gap of **0.71**. The seed-to-seed spread is **1.82**.
  The gap is smaller than the noise, so **no real difference**. (It's not "minhash is worse";
  we simply can't tell them apart.)

**Analogy:** three people each weigh themselves on a wobbly scale that jumps ±2 kg. If one
reads 0.7 kg heavier, you can't conclude anything.

## So what did we learn?
1. **FineWeb is already very clean.** In 60,000 pages: 0 exact copies, and only 37 near-copies
   at a loose 0.5 threshold. FineWeb's creators already deduplicated it within each crawl.
2. **Whole-page dedup barely changes this data**, so it can't change the model. This is a
   **null result**, and the project spec said up front that we'd accept and report one.
3. It sets up the next question. In M2 we saw that the near-copies left are **shared
   templates** (paywall text, pop-ups), not copied articles. Removing *repeated sections*
   inside pages, rather than whole pages, is the template-aware "+1" idea.

## Honest limits of this experiment
- **Small scale:** 60k pages, a 6.9M-parameter model, 30M tokens. Effects might appear at larger scale.
- **Less than one epoch:** the models read each page about once. Duplicates hurt most when
  data is **repeated many times** (several epochs), because the model memorises the copies.
- **3 seeds:** enough to see big effects, too few to detect tiny ones.
- **One dataset:** a dirtier dataset (raw Common Crawl) would have far more duplicates.

Writing these down is part of a good report: it says exactly what the result does and
doesn't show.

## Check questions
1. Why are the `raw` and `exact` numbers identical?
2. Why can't we say "MinHash made the model worse"?
3. Name two reasons dedup might matter more in a bigger experiment.
