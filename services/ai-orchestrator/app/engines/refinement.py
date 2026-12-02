from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple
from ..bridge.pixel_bridge import PixelEngineBridge
from .critic import CriticIssue


class PixelRefinementEngine:
    """P2 Pixel Refinement: Targets only defective regions and verifies non-target preservation."""

    def __init__(self, bridge: PixelEngineBridge | None = None) -> None:
        self.bridge = bridge or PixelEngineBridge()

    def build_fix_commands(self, issues: List[CriticIssue]) -> List[Dict[str, Any]]:
        now = datetime.now(timezone.utc).isoformat()
        commands: List[Dict[str, Any]] = []
        for idx, issue in enumerate(issues):
            if issue.issue_type == "isolated_pixel":
                x, y, _, _ = issue.bbox
                commands.append(
                    {
                        "commandId": f"refine_{idx}",
                        "timestamp": now,
                        "layer": issue.layer,
                        "action": "erase_pixel",
                        "params": {"x": x, "y": y},
                    }
                )
        return commands

    @staticmethod
    def verify_preservation(
        before_doc: Dict[str, Any],
        after_doc: Dict[str, Any],
        target_bboxes: List[Tuple[str, Tuple[int, int, int, int]]],
    ) -> bool:
        """Verify that pixels outside target_bboxes are 100% identical before and after refinement."""
        target_set = set()
        for layer_name, (bx, by, bw, bh) in target_bboxes:
            for dy in range(bh):
                for dx in range(bw):
                    target_set.add((layer_name, f"{bx + dx},{by + dy}"))

        before_layers = {l["name"]: l.get("pixels", {}) for l in before_doc.get("layers", [])}
        after_layers = {l["name"]: l.get("pixels", {}) for l in after_doc.get("layers", [])}

        for layer_name, b_pixels in before_layers.items():
            a_pixels = after_layers.get(layer_name, {})
            all_keys = set(b_pixels.keys()) | set(a_pixels.keys())
            for key in all_keys:
                if (layer_name, key) in target_set:
                    continue
                if b_pixels.get(key) != a_pixels.get(key):
                    return False
        return True
