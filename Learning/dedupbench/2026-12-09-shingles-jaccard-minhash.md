# 2026-12-09: Shingles, Jaccard and MinHash

## Milestone 1 wrapped up
FineWeb loader + exact dedup + 18 tests, all CI-checked. Finding recorded in the spec:
exact dedup found 2 duplicates in 100k shuffled docs, so near-duplicates are the real question.

## Shingles: measuring "mostly the same"
Cut a page into overlapping k-word pieces. "the cat sat on the mat" with k=3 →
`the cat sat` · `cat sat on` · `sat on the` · `on the mat`.
One changed word only breaks the pieces that touch it.

## Jaccard similarity
shared pieces ÷ all distinct pieces (from **both** pages).
"I love deep learning" vs "I love machine learning" (k=2): 1 shared, 5 distinct → **0.2**.
My mistake: I first counted 4 distinct. Count every piece from both sides.
Real code uses k=5, because short phrases like "of the" are shared by everything.

## Why Jaccard alone doesn't scale
Comparing every pair: 1,000 pages ≈ 500k comparisons, 1M pages ≈ 500 **billion**.
Double the pages → 4× the work (it grows with the square).

## MinHash: the lottery analogy
Each page is a bag of tickets (its shingles). Put all tickets in a random order; each page
picks its earliest ticket. Two pages pick the same ticket exactly when the earliest of all
their tickets is a shared one, so **P(match) = Jaccard**.
Do 128 draws → each page keeps 128 picks = its **signature**. Fraction of matching positions ≈ Jaccard.

**Why it matters:** each page computes its signature *alone, once*. After that, comparing two
pages = comparing 128 numbers, not thousands of pieces.

More draws → the estimate *settles* (10 rounds gave 0.4, 10,000 gave 0.2009). Like coin flips.

## From shuffle to real code
Shuffling is slow, so each draw is a formula: `(a × piece_number + b) % PRIME`.
Different random a, b = a different order. Worked by hand with % 11:
draw a=2,b=1 → A picks 0, B picks 5 (no match); draw a=4,b=0 → both pick `i love` (match).
NumPy builds the whole draws × pieces table at once (`np.outer`) and takes each row's minimum.

## Next: LSH
Cut signatures into bands; only pages identical in some band become candidates. Like finding
twins by grouping people by birthday, then by hometown.
