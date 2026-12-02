from typing import Any, Dict, List


def render_ascii_grid(document: Dict[str, Any]) -> str:
    """
    Inspired by junyudev/pixel-art:
    Render visible pixels as a compact text grid so LLMs can inspect exact spatial layout.
    """
    width = int(document.get("width", 32))
    height = int(document.get("height", 32))
    grid = [["." for _ in range(width)] for _ in range(height)]

    color_to_char: Dict[str, str] = {}
    symbols = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

    for layer in document.get("layers", []):
        if not layer.get("visible", True):
            continue
        for key, color in layer.get("pixels", {}).items():
            xs, ys = key.split(",")
            x, y = int(xs), int(ys)
            if 0 <= x < width and 0 <= y < height:
                if color not in color_to_char:
                    color_to_char[color] = symbols[len(color_to_char) % len(symbols)]
                grid[y][x] = color_to_char[color]

    return "\n".join("".join(row) for row in grid)


def swap_palette_color(
    document: Dict[str, Any],
    old_color: str,
    new_color: str,
) -> Dict[str, Any]:
    """
    Inspired by Klad & deterministic-pixel-art:
    Deterministically replace a color across all layers without altering pixel coordinates.
    """
    old_norm = old_color.upper()
    new_norm = new_color.upper()
    if len(old_norm) == 7:
        old_norm += "FF"
    if len(new_norm) == 7:
        new_norm += "FF"

    for layer in document.get("layers", []):
        pixels = layer.get("pixels", {})
        for key, val in list(pixels.items()):
            if val.upper() == old_norm:
                pixels[key] = new_norm

    palette = document.get("palette", [])
    document["palette"] = [new_norm if c.upper() == old_norm else c for c in palette]
    return document


def get_mcp_tool_definitions() -> List[Dict[str, Any]]:
    """
    Inspired by Aseprite AI Artist:
    Standard MCP-compatible tool schemas for external AI agents.
    """
    return [
        {
            "name": "pixel_set",
            "description": "Set a single integer-coordinate pixel on a target layer.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "layer": {"type": "string"},
                    "x": {"type": "integer"},
                    "y": {"type": "integer"},
                    "color": {"type": "string"},
                },
                "required": ["layer", "x", "y", "color"],
            },
        },
        {
            "name": "pixel_draw_circle",
            "description": "Draw a deterministic midpoint circle on a target layer.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "layer": {"type": "string"},
                    "cx": {"type": "integer"},
                    "cy": {"type": "integer"},
                    "radius": {"type": "integer"},
                    "filled": {"type": "boolean"},
                    "color": {"type": "string"},
                },
                "required": ["layer", "cx", "cy", "radius", "color"],
            },
        },
    ]
