from dataclasses import dataclass
from typing import Any, Dict, Set, Tuple


@dataclass
class GrammarReport:
    """Quantitative Pixel Craft / Pixel Grammar analysis report."""
    total_pixels: int
    cluster_count_4: int
    cluster_count_8: int
    largest_cluster_ratio: float
    isolated_pixel_count: int
    jaggy_count: int
    banding_count: int
    outline_consistency: float
    light_direction_score: float
    palette_size: int
    craft_score: float  # 0.0 to 100.0


class PixelGrammarAnalyzer:
    """P1/P3 Pixel Grammar: Analyzes 4/8-connected clusters, jaggies, banding, outline & light consistency."""

    def _count_clusters(self, coords: Set[Tuple[int, int]], eight_way: bool) -> Tuple[int, int, int]:
        visited: Set[Tuple[int, int]] = set()
        clusters = 0
        isolated = 0
        largest = 0
        offsets = (
            ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))
            if eight_way
            else ((1, 0), (-1, 0), (0, 1), (0, -1))
        )

        for pt in sorted(coords):
            if pt in visited:
                continue
            clusters += 1
            stack = [pt]
            size = 0
            while stack:
                cx, cy = stack.pop()
                if (cx, cy) in visited or (cx, cy) not in coords:
                    continue
                visited.add((cx, cy))
                size += 1
                for dx, dy in offsets:
                    nxt = (cx + dx, cy + dy)
                    if nxt in coords and nxt not in visited:
                        stack.append(nxt)
            if size == 1:
                isolated += 1
            if size > largest:
                largest = size
        return clusters, isolated, largest

    def analyze(self, document: Dict[str, Any]) -> GrammarReport:
        layers = document.get("layers", [])
        pixel_map: Dict[Tuple[int, int], str] = {}
        outline_coords: Set[Tuple[int, int]] = set()
        highlight_ys: list[int] = []
        shadow_ys: list[int] = []
        colors: Set[str] = set()

        for layer in layers:
            if not layer.get("visible", True):
                continue
            lname = layer.get("name", "")
            for key, color in layer.get("pixels", {}).items():
                xs, ys = key.split(",")
                pt = (int(xs), int(ys))
                pixel_map[pt] = color
                colors.add(color)
                if lname == "Outline":
                    outline_coords.add(pt)
                elif lname == "Highlight":
                    highlight_ys.append(pt[1])
                elif lname == "Shadow":
                    shadow_ys.append(pt[1])

        coords = set(pixel_map.keys())
        total = len(coords)
        if total == 0:
            return GrammarReport(
                total_pixels=0,
                cluster_count_4=0,
                cluster_count_8=0,
                largest_cluster_ratio=0.0,
                isolated_pixel_count=0,
                jaggy_count=0,
                banding_count=0,
                outline_consistency=0.0,
                light_direction_score=0.0,
                palette_size=0,
                craft_score=0.0,
            )

        c4, isolated, largest4 = self._count_clusters(coords, eight_way=False)
        c8, _, _ = self._count_clusters(coords, eight_way=True)
        largest_ratio = round(largest4 / total, 4)

        jaggy_count = 0
        banding_count = 0
        for x, y in coords:
            has_h = (x + 1, y) in coords or (x - 1, y) in coords
            has_v = (x, y + 1) in coords or (x, y - 1) in coords
            if has_h and has_v and (x + 1, y + 1) not in coords and (x - 1, y - 1) not in coords:
                jaggy_count += 1
            # Detect parallel 1px color bands
            c0 = pixel_map[(x, y)]
            c_right = pixel_map.get((x + 1, y))
            c_down = pixel_map.get((x, y + 1))
            if c_right and c_down and c_right != c0 and c_down == c0 and pixel_map.get((x + 1, y + 1)) == c_right:
                banding_count += 1

        # Outline consistency: ratio of outline pixels that have >=1 8-connected outline neighbor
        if outline_coords:
            connected_out = sum(
                1
                for ox, oy in outline_coords
                if any((ox + dx, oy + dy) in outline_coords for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0))
            )
            outline_consistency = round((connected_out / len(outline_coords)) * 100.0, 2)
        else:
            outline_consistency = 70.0  # lineless style allowed

        # Light direction: top-left light expects average Highlight Y <= average Shadow Y
        if highlight_ys and shadow_ys:
            avg_h = sum(highlight_ys) / len(highlight_ys)
            avg_s = sum(shadow_ys) / len(shadow_ys)
            light_direction_score = 100.0 if avg_h <= avg_s else 60.0
        else:
            light_direction_score = 80.0

        isolated_penalty = (isolated / total) * 40.0
        jaggy_penalty = min(25.0, (jaggy_count / total) * 20.0)
        banding_penalty = min(15.0, (banding_count / total) * 15.0)
        craft_score = max(0.0, round(100.0 - isolated_penalty - jaggy_penalty - banding_penalty, 2))

        return GrammarReport(
            total_pixels=total,
            cluster_count_4=c4,
            cluster_count_8=c8,
            largest_cluster_ratio=largest_ratio,
            isolated_pixel_count=isolated,
            jaggy_count=jaggy_count,
            banding_count=banding_count,
            outline_consistency=outline_consistency,
            light_direction_score=light_direction_score,
            palette_size=len(colors),
            craft_score=craft_score,
        )
