import unittest
from app.engines.pipeline import AutonomousPixelPipeline


class TestEndToEndPipeline(unittest.TestCase):
    def test_p1_p2_p4_integrated_pipeline(self):
        pipeline = AutonomousPixelPipeline()
        res = pipeline.run("32x32 주황색 고양이", doc_id="e2e_cat")

        self.assertTrue(res.refined_png_bytes.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertTrue(res.preservation_verified)
        self.assertGreater(res.pqs.total, 50.0)


if __name__ == "__main__":
    unittest.main()
