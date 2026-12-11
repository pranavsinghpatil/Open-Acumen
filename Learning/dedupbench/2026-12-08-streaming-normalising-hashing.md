# 2026-12-08: Streaming, normalising and hashing text

## Streaming data bigger than my RAM
FineWeb `sample-10BT` is 10 billion tokens. I never download it all:
`load_dataset(..., streaming=True)` fetches one document at a time.
- `islice(stream, n)` = "stop after n items" (like `list[:n]` for streams)
- `yield` makes a function a **generator**: it hands back one item, pauses, continues when asked.
  This is how you process data larger than memory.

## Normalising text before comparing
Goal: two copies of the same page should look identical to the computer.
- **NFKC** (Unicode normalisation): characters that *look* the same but are different bytes
  become the same: fullwidth `Ｈｅｌｌｏ` → `Hello`, ligature `ﬁ` → `fi`.
- `.lower()`: case doesn't matter.
- `" ".join(text.split())`: any run of spaces/tabs/newlines → one space.

**Bug I learned from: order matters.** `ℌello` (a math-style H) has no lowercase form, so
`lower()` leaves it alone, then NFKC turns it into a capital `H`. Lowercasing first gives
`Hello`; NFKC first gives `hello`. Correct order: NFKC, then lowercase.

**Design lesson:** normalise only the *comparison key*. The loader still returns raw text,
because the model must train on the original (capitals, paragraphs). One job per function.

## Hashing + sets for exact dedup
- **SHA-256** turns any text into a 64-character fingerprint. Same input, same hash.
- Store hashes, not texts: a page is a few KB, a hash is 64 bytes. At millions of docs that's
  GBs vs ~64 MB.
- A **set** keeps only unique items, and membership checks are fast however big it gets.
  `len(set_of_hashes)` = number of unique documents.

## Result: 10,000 docs → 10,000 unique. Zero exact duplicates.
Not a bug. Likely reason: FineWeb already removed duplicates within each crawl dump, and the
first 10k streamed docs probably come from one dump. *(To verify: count `row["dump"]`.)*

**Why this matters:** exact dedup finding nothing on a "clean" dataset is the motivation for
MinHash. Near-duplicates (same article, different date/footer) are invisible to SHA-256.

## What I'd explain in an interview
"Exact hashing is the baseline. On FineWeb it found nothing in 10k docs because of the
dataset's own per-dump dedup, so any benefit must come from near-duplicate detection or
cross-dump duplicates. That's what MinHash has to prove."

## Update: sampling across dumps → 100,000 docs, 99,998 unique (2 exact copies)
The first 10k docs all came from the start of the dataset (one crawl month), which was already
cleaned. Shuffling (seed 42) picks pages from across many months. Result: 2 exact copies in 100k.

So the guess "more than 0" was right, but the number is tiny (0.002%). Why: sample-10BT is a small
random handful of the full FineWeb, so the chance of grabbing *both* copies of a repeated page is
low. **Takeaway:** exact dedup removes almost nothing here. If dedup matters on this data, it has
to come from *near*-copies, which is exactly what MinHash is for.
