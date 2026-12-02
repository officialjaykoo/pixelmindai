import unittest
from app.engines.benchmark import BenchmarkRunner


class TestP6Benchmark(unittest.TestCase):
    def test_benchmark_runner_executes_all_categories(self):
        runner = BenchmarkRunner()
        summary = runner.run_suite()

        self.assertEqual(summary.total_tasks, 7)
        self.assertEqual(summary.passed_preservation, 7)
        self.assertGreater(summary.avg_pqs, 70.0)
        self.assertGreater(summary.total_duration_ms, 0.0)


if __name__ == "__main__":
    unittest.main()
