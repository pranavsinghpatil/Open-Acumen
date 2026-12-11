# DedupBench learning journal

My notes from building [DedupBench](https://github.com/pranavsinghpatil/dedupbench): does MinHash deduplication of training data make a small language model better?
Short, honest, in my own words: what I tried, what surprised me, what I'd explain differently now.

## Entries

| Date | Topic |
|---|---|
| [2026-12-05](2026-12-05-project-setup.md) | Choosing the project, setting up a professional repo |
| [2026-12-08](2026-12-08-streaming-normalising-hashing.md) | Streaming FineWeb, normalising text, exact dedup found 0 duplicates |
| [2026-12-09](2026-12-09-shingles-jaccard-minhash.md) | Shingles, Jaccard, MinHash (lottery analogy), hand-worked hashing |
| [2026-12-11](2026-12-11-lsh.md) | LSH explained with an exam-copying analogy; chunk-size experiment |
| [2026-12-11](2026-12-11-first-near-duplicate-results.md) | 50k FineWeb pages: 71 near-copies, all website templates, none ≥0.7 |

Tweet drafts for learning in public: [tweet-ideas.md](tweet-ideas.md)

Throwaway experiments: [scratch/](scratch/)

## Open questions

- [x] Are the first 10k FineWeb docs all from one crawl dump? Yes, likely: shuffling across dumps gave 2 duplicates in 100k.
- [x] How many near-duplicates does MinHash find? 0 in 5k (≥0.8); 71 in 50k (≥0.5), all templates.
- [ ] Is FineWeb's residual duplication too low to affect training? Likely yes → planted-duplicate experiment?
