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
| [2026-12-15](2026-12-15-m3-deep-dive/README.md) | Milestone 3 deep dive (11 parts): sampling, tokenizer, GPT model, training, results, crashes, video outline |

Tweet drafts for learning in public: [tweet-ideas.md](tweet-ideas.md)

Throwaway experiments: [scratch/](scratch/)

## Open questions

- [x] Are the first 10k FineWeb docs all from one crawl dump? Yes, likely: shuffling across dumps gave 2 duplicates in 100k.
- [x] How many near-duplicates does MinHash find? 0 in 5k (≥0.8); 71 in 50k (≥0.5), all templates.
- [x] Is FineWeb's residual duplication too low to affect training? Yes: raw, exact and MinHash
  models score the same within seed noise (perplexity ≈105). See the M3 deep dive.
- [ ] Does removing repeated *sections* (templates) inside pages help where whole-page dedup can't?
