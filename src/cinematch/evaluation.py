import math

import numpy as np

METRICS = ("Recall@10", "NDCG@10")


def dialogue_metrics(targets, predictions, k=10):
    hits = [i for i, q in enumerate(predictions[:k]) if q in targets]
    dcg = sum(1 / math.log2(i + 2) for i in hits)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(k, len(targets))))
    return len(hits) / len(targets), dcg / ideal


def paired_bootstrap(scores, method, repetitions=5000):
    differences = scores[method] - scores["cooccurrence"]
    # Reset per comparison, then advance the same generator across metrics.
    rng = np.random.default_rng(42)
    for column, metric in enumerate(METRICS):
        d = differences[:, column]
        means = [d[rng.integers(0, len(d), size=len(d))].mean() for _ in range(repetitions)]
        low, high = np.percentile(means, [2.5, 97.5])
        yield {"Comparison": f"{method} \u2212 cooccurrence", "Metric": metric,
               "Mean difference": d.mean(), "95% CI lower": low, "95% CI upper": high,
               "CI excludes zero": bool(low > 0 or high < 0)}
