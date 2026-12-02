from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class CriticIssue:
    """A localized defect detected by Pixel Critic Engine with evidence and confidence."""
    issue_type: str  # "isolated_pixel" | "outline_gap" | "empty_canvas"
    layer: str
    bbox: Tuple[int, int, int, int]  # (x, y, width, height)
    description: str
    severity: str = "medium"
    evidence: str = ""
    confidence: float = 0.0
    suggested_color: Optional[str] = None


class PixelCriticEngine:
    """P1 Pixel Critic: Context-aware inspection preventing highlight & intentional-gap false positives."""

    def inspect(self, document: Dict[str, Any]) -> List[CriticIssue]:
        issues: List[CriticIssue] = []
        width = int(document.get("width", 64))
        height = int(document.get("height", 64))
        layers = document.get("layers", [])

        total_pixels = 0
        for layer in layers:
            if not layer.get("visible", True):
                continue
            lname = layer.get("name", "")
            pixels: Dict[str, str] = layer.get("pixels", {})
            total_pixels += len(pixels)

            coords: Dict[Tuple[int, int], str] = {}
            for key, color in pixels.items():
                xs, ys = key.split(",")
                coords[(int(xs), int(ys))] = color

            # Rule 1: Isolated pixel (skip Highlight/Details layers to avoid false positives on specular highlights/eyes)
            if lname not in ("Highlight", "Details"):
                for (x, y) in sorted(coords.keys()):
                    neighbors = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
                    if not any(n in coords for n in neighbors):
                        issues.append(
                            CriticIssue(
                                issue_type="isolated_pixel",
                                layer=lname,
                                bbox=(x, y, 1, 1),
                                description=f"Isolated pixel noise at ({x},{y}) in layer '{lname}'",
                                severity="low",
                                evidence="0 of 4 orthogonal neighbors present",
                                confidence=0.75,
                            )
                        )

            # Rule 2: Horizontal & vertical 1px outline gap (use neighbor color, not hardcoded)
            if lname == "Outline":
                for (x, y), col in sorted(coords.items()):
                    if (x + 2, y) in coords and (x + 1, y) not in coords and coords[(x + 2, y)] == col:
                        issues.append(
                            CriticIssue(
                                issue_type="outline_gap",
                                layer="Outline",
                                bbox=(x + 1, y, 1, 1),
                                description=f"1px horizontal outline gap at ({x + 1},{y})",
                                severity="medium",
                                evidence=f"matching outline color {col} at ({x},{y}) and ({x+2},{y})",
                                confidence=0.8,
                                suggested_color=col,
                            )
                        )
                    if (x, y + 2) in coords and (x, y + 1) not in coords and coords[(x, y + 2)] == col:
                        issues.append(
                            CriticIssue(
                                issue_type="outline_gap",
                                layer="Outline",
                                bbox=(x, y + 1, 1, 1),
                                description=f"1px vertical outline gap at ({x},{y + 1})",
                                severity="medium",
                                evidence=f"matching outline color {col} at ({x},{y}) and ({x},{y+2})",
                                confidence=0.8,
                                suggested_color=col,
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
                    evidence="visible_pixel_count=0",
                    confidence=1.0,
                )
            )

        return issues
