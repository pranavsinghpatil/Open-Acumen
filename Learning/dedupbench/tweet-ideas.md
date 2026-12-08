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
