import unittest
from app.analysis.pixel_grammar import PixelGrammarAnalyzer
from app.bridge.pixel_bridge import PixelEngineBridge
from app.engines.intelligence import get_resolution_strategy


class TestP3Intelligence(unittest.TestCase):
    def test_pixel_grammar_detects_clusters_and_isolated_pixels(self):
        bridge = PixelEngineBridge()
        cmds = [
            {
                "commandId": "c1",
                "timestamp": "2026-12-02T12:00:00Z",
                "layer": "Main Body",
                "action": "draw_region",
                "params": {"x": 8, "y": 8, "width": 4, "height": 4, "color": "#C87942"},
            },
            {
                "commandId": "c2",
                "timestamp": "2026-12-02T12:00:00Z",
                "layer": "Details",
                "action": "set_pixel",
                "params": {"x": 1, "y": 1, "color": "#FF0000"},
            },
        ]
        _, doc, _ = bridge.execute_commands(cmds, doc_id="p3_test")
        report = PixelGrammarAnalyzer().analyze(doc)

        self.assertEqual(report.total_pixels, 17)
        self.assertEqual(report.cluster_count_4, 2)
        self.assertEqual(report.cluster_count_8, 2)
        self.assertEqual(report.isolated_pixel_count, 1)
        self.assertEqual(report.palette_size, 2)
        self.assertGreater(report.craft_score, 0.0)

    def test_resolution_strategies(self):
        s16 = get_resolution_strategy(16, 16)
        s32 = get_resolution_strategy(32, 32)
        s64 = get_resolution_strategy(64, 64)
        s128 = get_resolution_strategy(128, 128)

        self.assertEqual(s16.focus, "iconic_silhouette")
        self.assertEqual(s32.focus, "core_form_and_features")
        self.assertEqual(s64.focus, "expression_and_details")
        self.assertEqual(s128.focus, "texture_and_refined_shading")


if __name__ == "__main__":
    unittest.main()
