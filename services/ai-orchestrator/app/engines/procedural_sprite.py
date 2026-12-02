import random
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple


class ProceduralSpriteGenerator:
    """
    Inspired by zfedoran/pixel-sprite-generator:
    Generates symmetrical, organic game sprites with automatic 1px outline and 3-tone shading.
    """

    def generate(
        self,
        width: int = 64,
        height: int = 64,
        seed: int = 42,
        base_color: str = "#64748B",
        highlight_color: str = "#CBD5E1",
        shadow_color: str = "#334155",
        outline_color: str = "#1A1C2C",
    ) -> List[Dict[str, Any]]:
        rng = random.Random(seed)
        # Work on a 16x16 half-grid (mirrored horizontally -> 32x32 or scaled to target)
        half_w = 8
        grid_h = 16
        scale = max(1, min(width, height) // 16)
        offset_x = (width - 16 * scale) // 2
        offset_y = (height - 16 * scale) // 2

        mask = [[0 for _ in range(16)] for _ in range(grid_h)]
        for y in range(2, grid_h - 2):
            for x in range(2, half_w):
                # Higher probability near center spine
                prob = 0.75 - (half_w - x) * 0.1
                if rng.random() < prob:
                    mask[y][x] = 1
                    mask[y][15 - x] = 1

        now = datetime.now(timezone.utc).isoformat()
        commands: List[Dict[str, Any]] = []
        cmd_idx = 0

        def emit_block(gx: int, gy: int, layer: str, color: str) -> None:
            nonlocal cmd_idx
            commands.append(
                {
                    "commandId": f"proc_{cmd_idx}",
                    "timestamp": now,
                    "layer": layer,
                    "action": "draw_region",
                    "params": {
                        "x": offset_x + gx * scale,
                        "y": offset_y + gy * scale,
                        "width": scale,
                        "height": scale,
                        "color": color,
                    },
                }
            )
            cmd_idx += 1

        # Pass 1: Auto-Outline on empty neighbors of solid cells
        for y in range(grid_h):
            for x in range(16):
                if mask[y][x] == 1:
                    continue
                has_neighbor = any(
                    0 <= y + dy < grid_h and 0 <= x + dx < 16 and mask[y + dy][x + dx] == 1
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                )
                if has_neighbor:
                    emit_block(x, y, "Outline", outline_color)

        # Pass 2: Auto-Shading (top/left highlight, bottom shadow, mid base)
        for y in range(grid_h):
            for x in range(16):
                if mask[y][x] != 1:
                    continue
                top_empty = y == 0 or mask[y - 1][x] == 0
                bottom_empty = y == grid_h - 1 or mask[y + 1][x] == 0
                if top_empty:
                    emit_block(x, y, "Highlight", highlight_color)
                elif bottom_empty:
                    emit_block(x, y, "Shadow", shadow_color)
                else:
                    emit_block(x, y, "Main Body", base_color)

        return commands
