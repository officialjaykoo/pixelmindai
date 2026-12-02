from dataclasses import dataclass
from typing import Any, Dict, List, Set, Tuple


@dataclass
class GrammarReport:
    """Quantitative Pixel Craft / Pixel Grammar analysis report."""
    total_pixels: int
    cluster_count: int
    isolated_pixel_count: int
    jaggy_count: int
    palette_size: int
    craft_score: float  # 0.0 to 100.0


class PixelGrammarAnalyzer:
    """P3 Pixel Grammar: Inspects clusters, jaggies, and palette discipline."""

    def analyze(self, document: Dict[str, Any]) -> GrammarReport:
        layers = document.get("layers", [])
        coords: Set[Tuple[int, int]] = set()
        colors: Set[str] = set()

        for layer in layers:
            if not layer.get("visible", True):
                continue
            for key, color in layer.get("pixels", {}).items():
                xs, ys = key.split(",")
                coords.add((int(xs), int(ys)))
                colors.add(color)

        total = len(coords)
        if total == 0:
            return GrammarReport(
                total_pixels=0,
                cluster_count=0,
                isolated_pixel_count=0,
                jaggy_count=0,
                palette_size=0,
                craft_score=0.0,
            )

        # Connected components (4-connected clusters)
        visited: Set[Tuple[int, int]] = set()
        cluster_count = 0
        isolated_count = 0

        for pt in sorted(coords):
            if pt in visited:
                continue
            cluster_count += 1
            stack = [pt]
            size = 0
            while stack:
                cx, cy = stack.pop()
                if (cx, cy) in visited or (cx, cy) not in coords:
                    continue
                visited.add((cx, cy))
                size += 1
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if (nx, ny) in coords and (nx, ny) not in visited:
                        stack.append((nx, ny))
            if size == 1:
                isolated_count += 1

        # Simple L-corner / jaggy heuristic: pixel with >=2 orthogonal neighbors forming irregular steps
        jaggy_count = 0
        for x, y in coords:
            has_h = (x + 1, y) in coords or (x - 1, y) in coords
            has_v = (x, y + 1) in coords or (x, y - 1) in coords
            if has_h and has_v:
                # Check if diagonal opposite is empty (sharp 1px staircase)
                if (x + 1, y + 1) not in coords and (x - 1, y - 1) not in coords:
                    jaggy_count += 1

        # Score calculation (higher is cleaner)
        isolated_penalty = (isolated_count / total) * 40.0
        jaggy_penalty = min(30.0, (jaggy_count / total) * 20.0)
        craft_score = max(0.0, round(100.0 - isolated_penalty - jaggy_penalty, 2))

        return GrammarReport(
            total_pixels=total,
            cluster_count=cluster_count,
            isolated_pixel_count=isolated_count,
            jaggy_count=jaggy_count,
            palette_size=len(colors),
            craft_score=craft_score,
        )
