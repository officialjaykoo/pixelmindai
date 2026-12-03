import unittest
from app.engines.benchmark import BenchmarkRunner, build_benchmark_suite_105
from app.llm.client import LLMClient


class TestP6Benchmark(unittest.TestCase):
    def test_benchmark_runner_executes_all_categories(self):
        runner = BenchmarkRunner()
        runner.pipeline.agent.llm = LLMClient(api_key="")
        summary = runner.run_suite()

        self.assertEqual(summary.total_tasks, 7)
        self.assertEqual(summary.passed_preservation, 7)
        self.assertGreater(summary.avg_pqs, 70.0)
        self.assertGreater(summary.total_duration_ms, 0.0)

    def test_105_task_suite_train_holdout_split(self):
        suite = build_benchmark_suite_105()
        self.assertEqual(len(suite), 105)
        train = [t for t in suite if t.split == "train"]
        holdout = [t for t in suite if t.split == "holdout"]
        self.assertEqual(len(train), 70)
        self.assertEqual(len(holdout), 35)


if __name__ == "__main__":
    unittest.main()
