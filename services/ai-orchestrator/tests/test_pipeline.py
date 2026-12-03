import unittest
from unittest.mock import patch
from app.engines.pipeline import AutonomousPixelPipeline
from app.llm.client import LLMClient


class TestEndToEndPipeline(unittest.TestCase):
    def test_p1_p2_p4_integrated_pipeline(self):
        pipeline = AutonomousPixelPipeline()
        # Use offline deterministic agent so test does not depend on network
        pipeline.agent.llm = LLMClient(api_key="")
        res = pipeline.run("64x64 orange cat", doc_id="e2e_cat")

        self.assertTrue(res.refined_png_bytes.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertTrue(res.preservation_verified)
        self.assertGreater(res.pqs.total, 50.0)

    def test_pipeline_rejects_refinement_when_quality_drops(self):
        pipeline = AutonomousPixelPipeline()
        pipeline.agent.llm = LLMClient(api_key="")

        # Force critic to emit an issue and refiner to propose a worse/corrupting change
        with patch.object(pipeline.refiner, "verify_preservation", return_value=False):
            res = pipeline.run("64x64 orange cat", doc_id="e2e_rollback")
            # Initial document must be preserved on rejection
            self.assertEqual(res.refined_document, res.initial.document)


if __name__ == "__main__":
    unittest.main()
