# Tweet ideas (learning in public)

1. Started a new project: DedupBench.
   Question: does removing near-duplicate training data actually make a small language model better,
   on a fixed compute budget?
   Not an LLM wrapper. Data, algorithms, training, evaluation. Building it in public. 🧵

2. Ran exact dedup on 10,000 FineWeb documents.
   Result: 10,000 unique. Zero duplicates.
   Not a bug: FineWeb already dedups within each crawl. So the real question is what *near*-duplicates
   are still hiding. That's where MinHash comes in.

3. Small bug, big lesson: text normalisation order matters.
   lower() then NFKC: "ℌello" → "Hello"
   NFKC then lower(): "ℌello" → "hello"
   Some Unicode characters have no lowercase form until NFKC rewrites them.

4. Why store hashes instead of documents when deduplicating?
   One web page ≈ a few KB. One SHA-256 hash = 64 bytes.
   At a million documents: GBs vs ~64 MB.
   Scale changes which design is "correct".

5. How do you process 10 billion tokens on a laptop?
   You don't load them. You stream them.
   Python generators (`yield`) hand you one document at a time, so memory stays flat
   whether you read 10 docs or 10 million.

6. Before writing a single model, I set up: locked dependencies, linting, strict type checks,
   tests and CI.
   Not for show. A research result is only as trustworthy as the code that produced it.

7. MinHash in one sentence:
   Shuffle all the 5-word phrases from two documents. The chance both documents' *first* phrase
   is the same = their Jaccard similarity.
   Repeat 128 times and every document becomes a 128-number fingerprint.

8. Why near-duplicate detection needs tricks:
   1,000 docs → 500k pair comparisons.
   1,000,000 docs → 500 billion.
   MinHash shrinks each doc to 128 numbers; LSH skips almost all pairs.

9. LSH explained with cheating detection:
   Cut each 128-answer exam into 32 blocks of 4. Flag two students only if one block matches exactly.
   Copiers (80% same) almost always get flagged. Strangers (20% same) almost never.
   That's how near-duplicate search skips billions of comparisons.

10. Ran LSH on 6 sentences with 3 chunk sizes:
   size 1 → 4 comparisons (2 wasted)
   size 4 → 2 comparisons (exactly the 2 near-copies)
   size 16 → 0 comparisons (missed both)
   Tuning LSH = choosing which mistake you can afford.

11. Ran MinHash near-duplicate search on 50,000 FineWeb pages.
   Pairs ≥ 0.5 similar: 71. ≥ 0.7: zero.
   And the "near-copies"? Not copied articles. Website templates: paywall stubs, review pop-ups,
   product pages sharing boilerplate. Read your data before you train on it.

12. Trained 9 small GPTs (6.9M params) on FineWeb: raw vs exact-dedup vs MinHash-dedup, 3 seeds each.
   Perplexity: 104.9 · 104.9 · 105.6. Seed noise: ±1.8.
   Dedup made no measurable difference, because FineWeb is already clean: 0 exact copies in 58k pages.
   A null result is still a result.

13. My data pipeline kept dying at 30,000 of 60,000 pages. No Python error, just "Killed", exit 137.
   137 = the OS killed it for using too much memory.
   Fix: read Parquet one row group at a time, text column only. Peak memory: 1.0 GB.

14. Two of my models got *exactly* the same score, to every decimal.
   Not a bug: exact dedup removed 0 pages, so the two training sets were identical.
   Same data + same seed = same model. That's what reproducible looks like.
