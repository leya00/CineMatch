"""Run the frozen validation experiment from a source checkout."""
import csv
import sys
from pathlib import Path
from tempfile import mkdtemp

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from cinematch.data import load_frozen, rows
from cinematch.evaluation import METRICS, dialogue_metrics, paired_bootstrap
from cinematch.models import METHODS, fit_counts, recommend_all


def save(path, records):
    with path.open("x", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def compare(originals, results, genre_results, intervals):
    checks = []
    for filename, records, keys in [
        ("validation_model_results.csv", results[:4], ("Method",)),
        ("hybrid_validation_results.csv", genre_results, ("Method",)),
        ("paired_bootstrap_results.csv", intervals[:4], ("Comparison", "Metric")),
        ("hybrid_bootstrap_results.csv", intervals[4:], ("Comparison", "Metric")),
    ]:
        def key(row):
            return tuple(row[k] for k in keys)

        historical = rows(originals / filename)
        expected = {key(row): row for row in historical}
        if len(historical) != len(records) or set(expected) != {key(row) for row in records}:
            raise ValueError(f"Unexpected reference rows in {filename}")
        for row in records:
            for field, value in row.items():
                if field in keys:
                    continue
                reference = expected[key(row)][field]
                if isinstance(value, bool):
                    delta = int(str(value) != reference)
                else:
                    delta = float(value) - float(reference)
                checks.append(dict(file=filename, row=" / ".join(key(row)), field=field,
                                   original=reference, reproduced=value, delta=delta,
                                   passed=abs(delta) <= 1e-12))
    return checks


def main():
    fit, validation, catalogue, genres = load_frozen(ROOT)
    counts = fit_counts(fit)
    scores = {method: [] for method in METHODS}
    for example in validation:
        for method, ranking in recommend_all(example, catalogue, counts, genres).items():
            scores[method].append(dialogue_metrics(example["targets"], ranking))
    scores = {method: np.array(values) for method, values in scores.items()}
    # Notebook 03 reduces both columns together. Notebook 04 reduces
    # each separately, giving even the shared baseline slightly different rounding.
    genre_results = []
    for method in ("cooccurrence", "genre_only", "hybrid"):
        values = scores[method]
        genre_results.append({"Method": method, METRICS[0]: values[:, 0].mean(),
                              METRICS[1]: values[:, 1].mean(), "Validation dialogues": len(values)})
    results = []
    for method, values in scores.items():
        recall, ndcg = values.mean(axis=0)
        if method in ("genre_only", "hybrid"):
            recall, ndcg = values[:, 0].mean(), values[:, 1].mean()
        print(f"{method:18} Recall@10 {recall:.16f}  NDCG@10 {ndcg:.16f}")
        results.append({"Method": method, METRICS[0]: recall, METRICS[1]: ndcg,
                        "Validation dialogues": len(values)})
    intervals = [row for method in METHODS[2:] for row in paired_bootstrap(scores, method)]
    runs = ROOT / "reports/runs"
    runs.mkdir(exist_ok=True)
    output = Path(mkdtemp(prefix="v1-", dir=runs))
    print(output)
    save(output / "validation.csv", results)
    save(output / "bootstrap.csv", intervals)
    checks = compare(ROOT / "reports/experiment_v1", results, genre_results, intervals)
    save(output / "comparison.csv", checks)
    failures = [check for check in checks if not check["passed"]]
    print(f"{len(checks)} checks, max absolute delta {max(abs(c['delta']) for c in checks)}")
    if failures:
        for check in failures:
            print(check)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
