# 4. `variants.py`: the exam, leakage, and the three piles

## Why this file exists
From the 60,000 pages it builds:
- one **validation set** (the exam), shared by every model;
- three **training piles**: `raw`, `exact`, `minhash`.

This is where M1's and M2's code is actually used.

## Idea 1: the validation set (the exam)
A model's score on pages it trained on says little: it may have **memorised** them. A fair
score needs pages it has **never seen**. So the first 2,000 pages are locked away as the
exam before anything else, and no model ever trains on them.

## Idea 2: leakage
If a training page is a copy, or near-copy, of an exam page, the exam has **leaked** into the
homework. The model would score unfairly well on that exam page. So we remove from training
every page that duplicates or near-duplicates an exam page, **from all three piles**, so the
piles stay comparable.

In our run: `removed_for_leakage: 0`. Nothing leaked, but the check had to run to know that.

## Idea 3: the three piles
| Pile | Rule | Our run |
|---|---|---|
| `raw` | Every training page (after the leakage check) | 58,000 |
| `exact` | Identical pages removed, keeping the first of each | 58,000 (0 copies found) |
| `minhash` | Start from `exact`, then remove near-copies, keeping one per group | 57,963 (37 removed) |

`exact` uses **M1**: normalise the text (lowercase, tidy spaces and Unicode), then take a
**SHA-256 fingerprint**. Same fingerprint means identical text.

`minhash` uses **M2**: 3-word shingles, a 128-number MinHash signature, LSH buckets (32 bands),
then a real Jaccard check. Pages with Jaccard **≥ 0.5** count as near-copies. Why 0.5? M2
found **no** pairs at 0.7 or higher in FineWeb, so a stricter threshold would remove nothing
and `minhash` would just equal `exact`.

## Idea 4: groups of near-copies
Suppose A is similar to B, and B is similar to C, but A and C are not quite similar to each
other. Which do we keep? We treat A, B and C as **one group** and keep only one (the earliest).

Analogy: friend circles. If A knows B and B knows C, they're all in one circle, even if A
has never met C. This is a classic algorithm called **union-find**.

## The code, piece by piece

```python
validation = list(documents[:validation_size])
pool = list(documents[validation_size:])
```
The first 2,000 pages are the exam and the rest are training candidates. (The sampler already
shuffled them, so the first 2,000 are a random selection.)

```python
keyed = {("val", i): text for i, text in enumerate(validation)}
keyed |= {("train", i): text for i, text in enumerate(pool)}
pairs = find_near_duplicates(keyed, threshold=threshold, ...)
```
- Each page gets a **label** such as `("val", 5)` or `("train", 812)`, so we always know which
  side a page is on.
- `|=` merges the second dictionary into the first.
- **One** near-duplicate search over all 60,000 pages, using your M2 function, finds every
  similar pair. That single result serves both the leakage check and the `minhash` pile.
  This is the slowest part of Step 1, about 3 minutes.

```python
validation_hashes = {doc_hash(text) for text in validation}
leaked = {i for i, text in enumerate(pool) if doc_hash(text) in validation_hashes}
for left, right in pairs:
    if {left[0], right[0]} == {"val", "train"}:
        leaked.add(left[1] if left[0] == "train" else right[1])
clean = [i for i in range(len(pool)) if i not in leaked]
```
**Leakage check.**
1. Exact: any training page whose fingerprint matches an exam page's.
2. Near: any similar pair that has one exam page and one training page. We record the
   training side.
3. `clean` = the training pages that survived. This is the `raw` pile.

```python
seen = set()
for i in clean:
    fingerprint = doc_hash(pool[i])
    if fingerprint not in seen:
        seen.add(fingerprint)
        exact.append(i)
```
**The `exact` pile.** Walk through the pages. Keep a page only if we haven't seen its
fingerprint before. A **set** is a collection with fast "is it in here?" checks.

```python
train_pairs = [...pairs where both pages are training pages that survived exact...]
leaders = _group_leaders(len(exact), train_pairs)
minhash = [doc for pos, doc in enumerate(exact) if leaders[pos] == pos]
```
**The `minhash` pile.** Take the near-duplicate pairs among the `exact` survivors, group them
(union-find), and keep each group's **leader**, the earliest page.

```python
def _group_leaders(size, pairs):
    leader = list(range(size))          # at first, everyone leads their own group
    def find(i):                        # follow leaders up to the top
        while leader[i] != i:
            leader[i] = leader[leader[i]]   # shortcut ("path halving"), keeps it fast
            i = leader[i]
        return i
    for a, b in pairs:                  # merge the two groups; the smaller number leads
        root_a, root_b = find(a), find(b)
        if root_a != root_b:
            leader[max(root_a, root_b)] = min(root_a, root_b)
    return [find(i) for i in range(size)]
```
That's the whole union-find: every page points to a leader, and merging two groups makes one
leader point to the other.

```python
save_variants(...)  # writes data/m3/text/validation.jsonl, raw.jsonl, exact.jsonl, minhash.jsonl, stats.json
```
**JSONL** = one JSON object per line, here `{"text": "..."}`. It's easy to read back and
easy to inspect by eye.

## What it produced in our run
```
pool 60,000 → validation 2,000 + training 58,000
removed_for_leakage 0
raw 58,000 · exact 58,000 · minhash 57,963
near_duplicate_pairs 92 (among training pages)
```
92 pairs collapsed into groups, and 37 pages were dropped. That's 0.06% of the data.

## Check questions
1. Why does the leakage check remove pages from **all three** piles, not just one?
2. Why is the `minhash` pile built from `exact`, not from `raw`?
3. A~B and B~C: how many of the three pages survive, and which one?
4. Why did we use threshold 0.5 rather than the usual 0.8?
