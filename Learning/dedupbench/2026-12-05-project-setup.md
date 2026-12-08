# 2026-12-05: Choosing the project and setting up the repo

## Why DedupBench
I had a list of 12 "advanced ML" project ideas. Most were either too hardware-hungry
(70B fine-tunes, multi-GPU FSDP) or too broad to finish. I picked data deduplication because:
- it's real ML engineering (data quality decides model quality), not an LLM-API wrapper
- it has a genuine research question I can test on a laptop + free GPU
- it can grow (bigger data, semantic dedup) without starting over

**Research question:** does removing near-duplicates (MinHash) help a small LM trained on a
fixed compute budget, compared with exact dedup and no dedup?

## Dataset: why FineWeb over TinyStories
TinyStories is the safe choice (tiny models learn it fast). I chose FineWeb because it's what
real labs train on, and its duplication is real: FineWeb removed duplicates *within* each
Common Crawl dump but not *across* dumps. Harder, but closer to real work.

## Repo tooling, and what each tool is for
- **uv**: installs packages and locks exact versions (`uv.lock`) so every machine matches.
- **ruff**: catches style problems and likely bugs, and auto-formats.
- **mypy (strict)**: checks the type hints (`n: int -> Iterator[str]`) actually hold.
- **pytest**: tests are written-down claims about what a function does, re-checked on every change.
- **pre-commit + GitHub Actions CI**: run all of the above automatically, locally and on GitHub.

## Rules I'm following to avoid technical debt
1. One working slice at a time. 2. Simple code. 3. Baselines before fancy methods.
4. Record every experiment. 5. New ideas go to a future-work list, not into the current milestone.
