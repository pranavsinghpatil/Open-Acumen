# DedupBench learning journal

My notes from building [DedupBench](https://github.com/pranavsinghpatil/dedupbench): does MinHash deduplication of training data make a small language model better?
Short, honest, in my own words: what I tried, what surprised me, what I'd explain differently now.

## Entries

| Date | Topic |
|---|---|
| [2026-12-05](2026-12-05-project-setup.md) | Choosing the project, setting up a professional repo |
| [2026-12-08](2026-12-08-streaming-normalising-hashing.md) | Streaming FineWeb, normalising text, exact dedup found 0 duplicates |

Tweet drafts for learning in public: [tweet-ideas.md](tweet-ideas.md)

## Open questions

- [ ] Are the first 10k FineWeb docs all from one crawl dump? (Would explain 0 exact duplicates.)
- [ ] How many *near*-duplicates does MinHash find in the same 10k?
