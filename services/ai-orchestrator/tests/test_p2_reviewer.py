import unittest
from app.bridge.pixel_bridge import PixelEngineBridge
from app.engines.critic import PixelCriticEngine
from app.engines.refinement import PixelRefinementEngine


class TestP2Reviewer(unittest.TestCase):
    def test_critic_detects_isolated_pixel_and_refinement_preserves_rest(self):
        bridge = PixelEngineBridge()
        critic = PixelCriticEngine()
        refiner = PixelRefinementEngine(bridge)

        # Draw a valid 4x4 block + 1 isolated noise pixel at (2, 2)
        base_cmds = [
            {
                "commandId": "c1",
                "timestamp": "2026-12-02T12:00:00Z",
                "layer": "Main Body",
                "action": "draw_region",
                "params": {"x": 10, "y": 10, "width": 4, "height": 4, "color": "#C87942"},
            },
            {
                "commandId": "c2",
                "timestamp": "2026-12-02T12:00:00Z",
                "layer": "Details",
                "action": "set_pixel",
                "params": {"x": 2, "y": 2, "color": "#FF0000"},
            },
        ]
        _, before_doc, _ = bridge.execute_commands(base_cmds, doc_id="p2_test")

        issues = critic.inspect(before_doc)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].issue_type, "isolated_pixel")
        self.assertEqual(issues[0].bbox, (2, 2, 1, 1))

        fix_cmds = refiner.build_fix_commands(issues)
        _, after_doc, _ = bridge.execute_commands(base_cmds + fix_cmds, doc_id="p2_test")

        # Verify isolated pixel is gone and non-target pixels are 100% preserved
        after_issues = critic.inspect(after_doc)
        self.assertEqual(len(after_issues), 0)
        self.assertTrue(
            refiner.verify_preservation(
                before_doc,
                after_doc,
                [(issues[0].layer, issues[0].bbox)],
            )
        )


if __name__ == "__main__":
    unittest.main()
