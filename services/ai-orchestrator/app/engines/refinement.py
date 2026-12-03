from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple
from ..bridge.pixel_bridge import PixelEngineBridge
from .critic import CriticIssue


class PixelRefinementEngine:
    """P2 Pixel Refinement: Targets only defective regions and verifies full document & non-target preservation."""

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
        """Verify that full document metadata, layer properties, and non-target pixels are 100% identical."""
        for meta_key in ("id", "version", "width", "height", "background", "palette", "activeLayerId"):
            if before_doc.get(meta_key) != after_doc.get(meta_key):
                return False

        b_list = before_doc.get("layers", [])
        a_list = after_doc.get("layers", [])
        if len(b_list) != len(a_list):
            return False

        # Resolve target_bboxes by layer id or layer name
        name_to_id = {l.get("name"): l.get("id") for l in b_list}
        target_set = set()
        for layer_ref, (bx, by, bw, bh) in target_bboxes:
            lid = name_to_id.get(layer_ref, layer_ref)
            for dy in range(bh):
                for dx in range(bw):
                    target_set.add((lid, f"{bx + dx},{by + dy}"))

        for bl, al in zip(b_list, a_list):
            if (
                bl.get("id") != al.get("id")
                or bl.get("name") != al.get("name")
                or bl.get("visible") != al.get("visible")
                or bl.get("opacity") != al.get("opacity")
            ):
                return False

            lid = bl.get("id")
            b_pixels = bl.get("pixels", {})
            a_pixels = al.get("pixels", {})
            all_keys = set(b_pixels.keys()) | set(a_pixels.keys())
            for key in all_keys:
                if (lid, key) in target_set:
                    continue
                if b_pixels.get(key) != a_pixels.get(key):
                    return False
        return True
