# 2026-12-11: First near-duplicate results on real FineWeb

Ran my `find_near_duplicates()` (MinHash 128 perms, LSH 32 bands, 3-word shingles,
verified with exact Jaccard) on shuffled FineWeb `sample-10BT`.

| Sample | Threshold | Confirmed pairs |
|---|---|---|
| 5,000 pages | 0.8 | 0 |
| 50,000 pages | 0.5 | 71 |

Breakdown of the 71 pairs at 50k: ≥0.6: 8 · ≥0.7: 0 · ≥0.8: 0.

## What the top pairs actually were
Not copied articles: **website templates**.
- two package pages from the same software site (different packages)
- two ads for the same "demographics report" product
- two "please log in / no data available" paywall stubs
- two review pop-ups identical except a random username

Shared boilerplate makes them look ~60% similar while the real content differs.

## Why this matters
At the planned 0.8 threshold dedup removes **nothing**; at 0.5 it removes 0.14% of pages.
Raw and deduplicated training data would be almost identical, so a model comparison would show
no difference *for a boring reason*. Caught before spending any GPU time.

Lesson: **look at the data before training.** Counting isn't enough; reading 5 examples
changed the plan.
