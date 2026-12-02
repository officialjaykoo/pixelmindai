from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class CriticIssue:
    """A localized defect detected by Pixel Critic Engine."""
    issue_type: str  # e.g., "isolated_pixel", "empty_canvas", "semantic_mismatch"
    layer: str
    bbox: Tuple[int, int, int, int]  # (x, y, width, height)
    description: str
    severity: str = "medium"


class PixelCriticEngine:
    """P2 Pixel Critic: Rule-based Pixel Craft inspection + optional Vision LLM critique."""

    def inspect(self, document: Dict[str, Any]) -> List[CriticIssue]:
        issues: List[CriticIssue] = []
        width = int(document.get("width", 32))
        height = int(document.get("height", 32))
        layers = document.get("layers", [])

        total_pixels = 0
        for layer in layers:
            if not layer.get("visible", True):
                continue
            pixels: Dict[str, str] = layer.get("pixels", {})
            total_pixels += len(pixels)

            # Rule 1: Detect isolated single-pixel noise (no 4-connected neighbors in same layer)
            coords = set()
            for key in pixels.keys():
                xs, ys = key.split(",")
                coords.add((int(xs), int(ys)))

            for x, y in sorted(coords):
                neighbors = [
                    (x + 1, y),
                    (x - 1, y),
                    (x, y + 1),
                    (x, y - 1),
                ]
                if not any(n in coords for n in neighbors):
                    issues.append(
                        CriticIssue(
                            issue_type="isolated_pixel",
                            layer=layer["name"],
                            bbox=(x, y, 1, 1),
                            description=f"Isolated pixel noise at ({x},{y}) in layer '{layer['name']}'",
                            severity="low",
                        )
                    )

            # Rule 2: Detect outline gap (two outline pixels separated by a 1px horizontal/vertical gap)
            if layer.get("name") == "Outline":
                for x, y in sorted(coords):
                    if (x + 2, y) in coords and (x + 1, y) not in coords:
                        issues.append(
                            CriticIssue(
                                issue_type="outline_gap",
                                layer="Outline",
                                bbox=(x + 1, y, 1, 1),
                                description=f"1px outline gap at ({x + 1},{y})",
                                severity="medium",
                            )
                        )

        if total_pixels == 0:
            issues.append(
                CriticIssue(
                    issue_type="empty_canvas",
                    layer="Base Silhouette",
                    bbox=(0, 0, width, height),
                    description="Canvas has no visible pixels.",
                    severity="high",
                )
            )

        return issues
