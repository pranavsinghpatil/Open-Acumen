import random

from dedupbench.similarity import jaccard, shingles

a = shingles("I love deep learning", k=2)
b = shingles("I love machine learning", k=2)
all_pieces = sorted(a | b)

matches = 0
rounds = 5
rng = random.Random(42)
for _ in range(rounds):
    ranking = all_pieces[:]
    rng.shuffle(ranking)  # one random lottery order
    first_a = min(a, key=ranking.index)  # A's earliest ticket in this order
    first_b = min(b, key=ranking.index)
    print(ranking, first_a, first_b)
    matches += first_a == first_b

print("true Jaccard:     ", jaccard(a, b))
print("MinHash estimate: ", matches / rounds)