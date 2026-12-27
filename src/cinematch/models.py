"""Notebook 03 collaborative scores and Notebook 04 reciprocal rank fusion."""
from collections import Counter, defaultdict

METHODS = ("popularity", "cooccurrence", "cosine", "cosine_shrinkage", "genre_only", "hybrid")
SHRINKAGE = 10
CONTENT_WEIGHT = 0.25
RRF_K = 60


def fit_counts(examples):
    popularity, frequency = Counter(), Counter()
    pairs = defaultdict(Counter)
    for example in examples:
        popularity.update(example["targets"])
        frequency.update(example["seeds"])
        for seed in example["seeds"]:
            pairs[seed].update(example["targets"])
    return popularity, frequency, dict(pairs)


def pair_score(seed, target, method, counts):
    popularity, frequency, pairs = counts
    count = pairs.get(seed, {}).get(target, 0)
    if method == "cooccurrence" or not count:
        return count
    cosine = count / (frequency[seed] * popularity[target]) ** 0.5
    if method == "cosine_shrinkage":
        return cosine * count / (count + SHRINKAGE)
    return cosine


def genre_similarity(seeds, target, genres):
    film = genres.get(target)
    if not film:
        return 0.0
    overlaps = []
    for seed in seeds:
        other = genres.get(seed)
        if other:
            overlaps.append(len(other & film) / len(other | film))
    return sum(overlaps) / len(overlaps) if overlaps else 0.0


def recommend_all(example, catalogue, counts, genres, k=10):
    popularity = counts[0]
    candidates = [q for q in catalogue if q not in example["seen"]]
    seeds = sorted(example["seeds"])  # Stable floating-point summation across processes.

    def rank(scores):
        return sorted(candidates, key=lambda q: (-scores[q], -popularity[q], q))

    rankings = {"popularity": rank(popularity)}
    for method in ("cooccurrence", "cosine", "cosine_shrinkage"):
        scores = {q: sum(pair_score(s, q, method, counts) for s in seeds) for q in candidates}
        rankings[method] = rank(scores)

    content = {q: genre_similarity(seeds, q, genres) for q in candidates}
    rankings["genre_only"] = rank(content)
    collaborative = rankings["cooccurrence"]
    # Fuse full rankings before truncation. Zero overlap earns no genre bonus.
    positive = [q for q in rankings["genre_only"] if content[q] > 0]
    fused = {q: (1 - CONTENT_WEIGHT) / (RRF_K + i)
             for i, q in enumerate(collaborative, 1)}
    for i, q in enumerate(positive, 1):
        fused[q] += CONTENT_WEIGHT / (RRF_K + i)
    rankings["hybrid"] = rank(fused) if positive else collaborative
    return {method: ranking[:k] for method, ranking in rankings.items()}
