import unittest
from app.engines.drawing_agent import AIDrawingAgent
from app.engines.evaluation import PixelEvaluationEngine, bradley_terry_ratings
from app.storage.history_store import StrategyHistoryStore


class TestP4Evaluation(unittest.TestCase):
    def test_pqs_evaluation_and_strategy_tracking(self):
        agent = AIDrawingAgent()
        result = agent.run("32x32 주황색 고양이", doc_id="p4_cat")

        evaluator = PixelEvaluationEngine()
        pqs = evaluator.evaluate(result.document, semantic_score=85.0, structural_score=82.0)

        self.assertGreater(pqs.total, 70.0)
        self.assertEqual(pqs.compliance, 100.0)

        store = StrategyHistoryStore(":memory:")
        store.record("task_cat", "shape_first_v1", pqs.total)
        store.record("task_cat", "naive_grid_v0", 52.0, failure_reason="jaggy_silhouette")

        best = store.best_strategy()
        self.assertIsNotNone(best)
        self.assertEqual(best[0], "shape_first_v1")
        store.close()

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
