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
                "layer": "Main Body",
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

    def test_highlight_isolated_pixel_is_not_flagged_and_vertical_outline_gap_uses_neighbor_color(self):
        bridge = PixelEngineBridge()
        critic = PixelCriticEngine()
        refiner = PixelRefinementEngine(bridge)

        cmds = [
            {
                "commandId": "h1",
                "timestamp": "2026-12-02T12:00:00Z",
                "layer": "Highlight",
                "action": "set_pixel",
                "params": {"x": 10, "y": 10, "color": "#FFFFFF"},
            },
            {
                "commandId": "o1",
                "timestamp": "2026-12-02T12:00:00Z",
                "layer": "Outline",
                "action": "set_pixel",
                "params": {"x": 20, "y": 10, "color": "#334155"},
            },
            {
                "commandId": "o2",
                "timestamp": "2026-12-02T12:00:00Z",
                "layer": "Outline",
                "action": "set_pixel",
                "params": {"x": 20, "y": 12, "color": "#334155"},
            },
        ]
        _, doc, _ = bridge.execute_commands(cmds, doc_id="p2_fp_test")
        issues = critic.inspect(doc)

        # Highlight isolated pixel must NOT be flagged; vertical outline gap MUST be flagged with #334155FF
        self.assertFalse(any(i.issue_type == "isolated_pixel" and i.layer == "Highlight" for i in issues))
        gap_issues = [i for i in issues if i.issue_type == "outline_gap"]
        self.assertEqual(len(gap_issues), 1)
        self.assertEqual(gap_issues[0].bbox, (20, 11, 1, 1))
        fix_cmds = refiner.build_fix_commands(gap_issues)
        self.assertEqual(fix_cmds[0]["params"]["color"], "#334155FF")

    def test_verify_preservation_rejects_metadata_or_layer_mutations(self):
        import copy
        bridge = PixelEngineBridge()
        refiner = PixelRefinementEngine(bridge)
        _, base_doc, _ = bridge.execute_commands([], doc_id="meta_test")

        for field, bad_val in [("id", "tampered"), ("palette", ["#000000FF"]), ("activeLayerId", "other")]:
            mutated = copy.deepcopy(base_doc)
            mutated[field] = bad_val
            self.assertFalse(refiner.verify_preservation(base_doc, mutated, []))

        mutated_vis = copy.deepcopy(base_doc)
        mutated_vis["layers"][0]["visible"] = False
        self.assertFalse(refiner.verify_preservation(base_doc, mutated_vis, []))

        mutated_op = copy.deepcopy(base_doc)
        mutated_op["layers"][0]["opacity"] = 0.5
        self.assertFalse(refiner.verify_preservation(base_doc, mutated_op, []))

    def test_critic_detects_8_connected_and_promoted_grammar_issues(self):
        bridge = PixelEngineBridge()
        critic = PixelCriticEngine()

        # Diagonal neighbor only -> NOT isolated under 8-connected rule
        # Highlight below Shadow -> light_direction_mismatch
        # Disconnected outline pixels -> inconsistent_outline
        # Scattered single pixels -> fragmented_silhouette
        cmds = [
            {"commandId": "d1", "timestamp": "t", "layer": "Main Body", "action": "set_pixel", "params": {"x": 10, "y": 10, "color": "#C87942"}},
            {"commandId": "d2", "timestamp": "t", "layer": "Main Body", "action": "set_pixel", "params": {"x": 11, "y": 11, "color": "#C87942"}},
            {"commandId": "s1", "timestamp": "t", "layer": "Shadow", "action": "set_pixel", "params": {"x": 20, "y": 10, "color": "#334155"}},
            {"commandId": "h1", "timestamp": "t", "layer": "Highlight", "action": "set_pixel", "params": {"x": 20, "y": 40, "color": "#FFE066"}},
            {"commandId": "o1", "timestamp": "t", "layer": "Outline", "action": "set_pixel", "params": {"x": 30, "y": 10, "color": "#1A1C2C"}},
            {"commandId": "o2", "timestamp": "t", "layer": "Outline", "action": "set_pixel", "params": {"x": 40, "y": 40, "color": "#1A1C2C"}},
        ]
        _, doc, _ = bridge.execute_commands(cmds, width=64, height=64, doc_id="p2_promoted")
        issues = critic.inspect(doc)
        types = {i.issue_type for i in issues}

        self.assertFalse(any(i.issue_type == "isolated_pixel" and i.layer == "Main Body" for i in issues))
        self.assertIn("fragmented_silhouette", types)
        self.assertIn("light_direction_mismatch", types)
        self.assertIn("inconsistent_outline", types)


if __name__ == "__main__":
    unittest.main()
