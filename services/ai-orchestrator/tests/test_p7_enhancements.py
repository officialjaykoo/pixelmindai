import unittest
from app.engines.drawing_agent import AIDrawingAgent
from app.engines.p7_enhancements import (
    get_mcp_tool_definitions,
    render_ascii_grid,
    swap_palette_color,
)
from app.llm.client import LLMClient


class TestP7Enhancements(unittest.TestCase):
    def test_ascii_grid_and_palette_swap(self):
        agent = AIDrawingAgent(llm=LLMClient(api_key=""))
        res = agent.run("32x32 orange cat", doc_id="p7_cat")

        ascii_art = render_ascii_grid(res.document)
        lines = ascii_art.splitlines()
        self.assertEqual(len(lines), 32)
        self.assertEqual(len(lines[0]), 32)
        self.assertIn("A", ascii_art)

        target_color = res.document["palette"][0]
        swapped = swap_palette_color(res.document, target_color, "#3B82F6")
        self.assertIn("#3B82F6FF", swapped["palette"])
        self.assertNotIn(target_color, swapped["palette"])

    def test_mcp_tool_definitions(self):
        tools = get_mcp_tool_definitions()
        self.assertGreaterEqual(len(tools), 2)
        self.assertEqual(tools[0]["name"], "pixel_set")


if __name__ == "__main__":
    unittest.main()
