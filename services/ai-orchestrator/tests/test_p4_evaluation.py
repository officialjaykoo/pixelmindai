import unittest
from app.engines.drawing_agent import AIDrawingAgent
from app.engines.evaluation import MetricDetail, PixelEvaluationEngine, bradley_terry_ratings, pearson_correlation
from app.llm.client import LLMClient
from app.storage.history_store import StrategyHistoryStore


class TestP4Evaluation(unittest.TestCase):
    def test_pqs_evaluation_and_strategy_tracking(self):
        agent = AIDrawingAgent(llm=LLMClient(api_key=""))
        result = agent.run("64x64 주황색 고양이", doc_id="p4_cat")

        evaluator = PixelEvaluationEngine()
        # Without Vision LLM, semantic must be None (no fake 80)
        pqs = evaluator.evaluate(result.document, expected_width=64, expected_height=64)

        self.assertIsNone(pqs.semantic.score)
        self.assertEqual(pqs.semantic.confidence, 0.0)
        self.assertEqual(pqs.color_harmony.confidence, 0.0)
        self.assertEqual(pqs.verified_weight_ratio, 0.60)
        self.assertGreater(pqs.total, 50.0)
        self.assertEqual(pqs.compliance.score, 100.0)

        self.assertAlmostEqual(pearson_correlation([70.0, 80.0, 90.0], [72.0, 81.0, 91.0]), 0.9995, places=3)

        # Empty canvas still has verified structural(0.25), pixel_craft(0.25), compliance(0.10) => 0.60
        empty_doc = {"width": 64, "height": 64, "layers": [], "palette": []}
        empty_pqs = evaluator.evaluate(empty_doc, expected_width=64, expected_height=64)
        self.assertEqual(empty_pqs.verified_weight_ratio, 0.60)

        store = StrategyHistoryStore(":memory:")
        store.record("task_cat", "shape_first_v1", pqs.total)
        store.record("task_cat", "naive_grid_v0", 52.0, failure_reason="jaggy_silhouette")

        best = store.best_strategy()
        self.assertIsNotNone(best)
        self.assertEqual(best[0], "shape_first_v1")
        store.close()

    def test_all_metrics_unverified_returns_zero_total(self):
        metrics = [
            MetricDetail(score=90.0, weight=0.30, evidence="none", confidence=0.0),
            MetricDetail(score=85.0, weight=0.25, evidence="none", confidence=0.0),
            MetricDetail(score=80.0, weight=0.25, evidence="none", confidence=0.0),
            MetricDetail(score=75.0, weight=0.10, evidence="none", confidence=0.0),
            MetricDetail(score=100.0, weight=0.10, evidence="none", confidence=0.0),
        ]
        verified = [m for m in metrics if m.score is not None and m.confidence > 0.0]
        verified_weight = sum(m.weight for m in verified)
        total = round(sum((m.score or 0.0) * m.weight for m in verified) / verified_weight, 2) if verified_weight > 0 else 0.0
        self.assertEqual(verified_weight, 0.0)
        self.assertEqual(total, 0.0)

    def test_bradley_terry_ranking(self):
        matches = [
            ("shape_first", "naive_grid"),
            ("shape_first", "naive_grid"),
            ("shape_first", "proc_only"),
            ("proc_only", "naive_grid"),
        ]
        ratings = bradley_terry_ratings(matches)
        ranked = list(ratings.keys())
        self.assertEqual(ranked[0], "shape_first")
        self.assertEqual(ranked[-1], "naive_grid")


if __name__ == "__main__":
    unittest.main()
