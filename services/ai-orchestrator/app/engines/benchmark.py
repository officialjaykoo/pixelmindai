import time
from dataclasses import dataclass
from typing import List
from .pipeline import AutonomousPixelPipeline


@dataclass
class BenchmarkTask:
    task_id: str
    category: str
    prompt: str


@dataclass
class BenchmarkSummary:
    total_tasks: int
    passed_preservation: int
    avg_pqs: float
    total_duration_ms: float


DEFAULT_BENCHMARK_SAMPLE: List[BenchmarkTask] = [
    BenchmarkTask("bm_01", "animal", "32x32 orange cat"),
    BenchmarkTask("bm_02", "character", "32x32 pixel knight"),
    BenchmarkTask("bm_03", "food", "32x32 red apple"),
    BenchmarkTask("bm_04", "item", "32x32 iron sword"),
    BenchmarkTask("bm_05", "building", "32x32 wooden house"),
    BenchmarkTask("bm_06", "landscape", "32x32 sunset hill"),
    BenchmarkTask("bm_07", "abstract", "32x32 geometric gem"),
]


class BenchmarkRunner:
    """P6: Executes Pixel Benchmark tasks and aggregates PQS & preservation metrics."""

    def __init__(self) -> None:
        self.pipeline = AutonomousPixelPipeline()

    def run_suite(self, tasks: List[BenchmarkTask] | None = None) -> BenchmarkSummary:
        suite = tasks or DEFAULT_BENCHMARK_SAMPLE
        start = time.perf_counter()
        pqs_scores: List[float] = []
        preserved_count = 0

        for task in suite:
            res = self.pipeline.run(task.prompt, doc_id=task.task_id)
            pqs_scores.append(res.pqs.total)
            if res.preservation_verified:
                preserved_count += 1

        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        avg_pqs = round(sum(pqs_scores) / len(pqs_scores), 2) if pqs_scores else 0.0

        return BenchmarkSummary(
            total_tasks=len(suite),
            passed_preservation=preserved_count,
            avg_pqs=avg_pqs,
            total_duration_ms=elapsed_ms,
        )
