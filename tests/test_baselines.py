import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cinematch.data import load_frozen, make_example, verify
from cinematch.models import fit_counts, recommend_all, pair_score, genre_similarity
from cinematch.evaluation import dialogue_metrics, paired_bootstrap


class BaselineTests(unittest.TestCase):
    def test_frozen_eligibility(self):
        fit, val, catalogue, genres = load_frozen(ROOT)
        self.assertEqual((len(fit), len(val), len(catalogue)), (1612, 421, 394))
        self.assertTrue({e["id"] for e in fit}.isdisjoint(e["id"] for e in val))
        self.assertEqual(sum(e["seeds"].isdisjoint(catalogue) for e in val), 7)
        self.assertEqual(sum(e["targets"].isdisjoint(catalogue) for e in val), 6)
        self.assertEqual(sum(bool(genres[q]) for q in catalogue), 393)

    def test_reject_wrong_digest(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            verify(Path(__file__), "0" * 64)

    def test_alias_seen_and_unknown_feedback(self):
        questions = {
            "1": dict(suggested=0, seen=1, liked=1),
            "2": dict(suggested=1, seen=0, liked=1),
            "3": dict(suggested=1, seen=0, liked=2),
            "4": dict(suggested=1, seen=0, liked=1),
        }
        example = make_example(dict(conversationId=1, initiatorQuestions=questions),
                               dict(zip("1234", "AABC")))
        self.assertEqual(example["targets"], {"C"})
        self.assertIsNone(make_example({"initiatorQuestions": []}, {}))

    def test_filter_and_tie_break(self):
        counts = fit_counts([dict(seeds={"S"}, targets={"A", "B", "C"})])
        example = dict(seeds={"unknown"}, seen={"C"})
        rankings = recommend_all(example, ["C", "B", "A"], counts, {})
        self.assertEqual(len(rankings), 6)
        for ranking in rankings.values():
            self.assertEqual(ranking, ["A", "B"])
        self.assertNotIn("unknown", counts[2])

    def test_counts_and_shrinkage(self):
        counts = fit_counts([dict(seeds={"S"}, targets={q}) for q in "AB"])
        self.assertEqual(pair_score("S", "A", "cooccurrence", counts), 1)
        self.assertAlmostEqual(pair_score("S", "A", "cosine", counts), 1 / math.sqrt(2))
        self.assertAlmostEqual(pair_score("S", "A", "cosine_shrinkage", counts),
                               1 / math.sqrt(2) / 11)

    def test_positive_genre_bonus(self):
        counts = fit_counts([dict(seeds={"S"}, targets={"A"})])
        example = dict(seeds={"S", "unknown"}, seen=set())
        genres = {"S": {"x", "y"}, "B": {"y", "z"}}
        self.assertAlmostEqual(genre_similarity(example["seeds"], "B", genres), 1 / 3)
        ranks = recommend_all(example, ["A", "B"], counts, genres, k=1)
        self.assertEqual(ranks["cooccurrence"], ["A"])
        self.assertEqual(ranks["genre_only"], ["B"])
        self.assertEqual(ranks["hybrid"], ["B"])

    def test_metrics_include_unreachable_targets(self):
        recall, ndcg = dialogue_metrics({"B", "outside"}, ["A", "B", "outside"], k=2)
        self.assertEqual(recall, 0.5)
        self.assertAlmostEqual(ndcg, 1 / (math.log2(3) + 1))

    def test_bootstrap_preserves_pairs(self):
        base = np.array([[0., 0.], [0.5, 0.5]])
        scores = {"cooccurrence": base, "hybrid": base + 0.25}
        for row in paired_bootstrap(scores, "hybrid", repetitions=50):
            self.assertEqual(row["95% CI lower"], 0.25)
            self.assertEqual(row["95% CI upper"], 0.25)
            self.assertTrue(row["CI excludes zero"])
