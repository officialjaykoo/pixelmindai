import unittest
from app.engines.drawing_agent import AIDrawingAgent
from app.llm.client import LLMClient


class TestP1DrawingAgent(unittest.TestCase):
    def test_autonomous_drawing_pipeline_produces_three_artifacts(self):
        agent = AIDrawingAgent(llm=LLMClient(api_key=""))
        result = agent.run("32x32 주황색 고양이", doc_id="test_cat_001")

        # 1. PNG signature check
        self.assertTrue(result.png_bytes.startswith(b"\x89PNG\r\n\x1a\n"))

        # 2. Pixel Document check
        self.assertEqual(result.document["id"], "test_cat_001")
        self.assertEqual(result.document["width"], 32)
        self.assertEqual(result.document["height"], 32)
        self.assertGreaterEqual(len(result.document["layers"]), 6)

        # 3. Action History check
        self.assertGreaterEqual(len(result.action_history), 4)
        self.assertIn(
            result.action_history[0]["action"],
            {"set_pixel", "draw_line", "draw_rect", "draw_circle", "draw_region"},
        )


if __name__ == "__main__":
    unittest.main()
