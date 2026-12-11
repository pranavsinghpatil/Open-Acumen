"""Watch LSH pick which pairs of sentences to compare. Change CHUNK_SIZE and rerun."""

from collections import defaultdict
from itertools import combinations

from dedupbench.minhash import MinHasher
from dedupbench.similarity import jaccard, shingles

CHUNK_SIZE = 4  # numbers per chunk. Try 1, 2, 4, 8, 16.

sentences = {
    "A": "the quick brown fox jumps over the lazy dog near the river bank today",
    "B": "the quick brown fox jumps over the lazy dog near the river bank tonight",
    "C": "the quick brown fox leaps over the lazy cat near the old river bank",
    "D": "machine learning models need clean data to learn useful patterns well",
    "E": "machine learning models need clean data to learn useful patterns fast",
    "F": "my grandmother bakes the best apple pie in the whole small town",
}

# 1. MinHash: every sentence becomes a 128-number fingerprint, computed once, alone.
hasher = MinHasher(num_perm=128)
pieces = {name: shingles(text, k=3) for name, text in sentences.items()}
fingerprints = {name: hasher.signature(p) for name, p in pieces.items()}

# 2. LSH: cut each fingerprint into chunks; sentences with an identical chunk share a bucket.
buckets = defaultdict(set)
for name, fp in fingerprints.items():
    for start in range(0, 128, CHUNK_SIZE):
        chunk = tuple(fp[start : start + CHUNK_SIZE])
        buckets[(start, chunk)].add(name)

candidates = set()
for names in buckets.values():
    candidates.update(combinations(sorted(names), 2))

# 3. Only candidates get the real (slow) Jaccard check.
all_pairs = list(combinations(sorted(sentences), 2))
print(f"CHUNK_SIZE = {CHUNK_SIZE}: comparing {len(candidates)} of {len(all_pairs)} pairs\n")
for a, b in all_pairs:
    sim = jaccard(pieces[a], pieces[b])
    mark = "COMPARED" if (a, b) in candidates else "  skipped"
    print(f"{mark}  {a}-{b}  true similarity {sim:.2f}")
