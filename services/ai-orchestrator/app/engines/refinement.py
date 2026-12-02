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
            elif issue.issue_type == "outline_gap" and issue.suggested_color:
                x, y, _, _ = issue.bbox
                commands.append(
                    {
                        "commandId": f"refine_{idx}",
                        "timestamp": now,
                        "layer": issue.layer,
                        "action": "set_pixel",
                        "params": {"x": x, "y": y, "color": issue.suggested_color},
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
        if (
            before_doc.get("width") != after_doc.get("width")
            or before_doc.get("height") != after_doc.get("height")
            or before_doc.get("background") != after_doc.get("background")
            or before_doc.get("activeLayerId") != after_doc.get("activeLayerId")
        ):
            return False

        b_list = before_doc.get("layers", [])
        a_list = after_doc.get("layers", [])
        if len(b_list) != len(a_list):
            return False

        for bl, al in zip(b_list, a_list):
            if (
                bl.get("id") != al.get("id")
                or bl.get("name") != al.get("name")
                or bl.get("visible") != al.get("visible")
                or bl.get("opacity") != al.get("opacity")
            ):
                return False

        target_set = set()
        for layer_name, (bx, by, bw, bh) in target_bboxes:
            for dy in range(bh):
                for dx in range(bw):
                    target_set.add((layer_name, f"{bx + dx},{by + dy}"))

        before_layers = {l["name"]: l.get("pixels", {}) for l in before_doc.get("layers", [])}
        after_layers = {l["name"]: l.get("pixels", {}) for l in after_doc.get("layers", [])}

        all_layer_names = set(before_layers.keys()) | set(after_layers.keys())
        for layer_name in all_layer_names:
            b_pixels = before_layers.get(layer_name, {})
            a_pixels = after_layers.get(layer_name, {})
            all_keys = set(b_pixels.keys()) | set(a_pixels.keys())
            for key in all_keys:
                if (layer_name, key) in target_set:
                    continue
                if b_pixels.get(key) != a_pixels.get(key):
                    return False
        return True
