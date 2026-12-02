from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


def image_to_pixel_commands(
    image_path: str | Path,
    width: int = 64,
    height: int = 64,
    max_colors: int = 16,
) -> List[Dict[str, Any]]:
    """
    Inspired by painebenjamin/unfake.py:
    Downscales any PNG/JPG to an exact integer pixel grid with color quantization
    and emits PixelEngine set_pixel commands.
    """
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError(
            "Pillow is required for image_to_pixel_commands. Install with: pip install Pillow"
        ) from exc

    img = Image.open(image_path).convert("RGBA")
    resized = img.resize((width, height), Image.Resampling.NEAREST)
    quantized = resized.quantize(colors=max_colors, method=Image.Quantize.FASTOCTREE).convert("RGBA")

    now = datetime.now(timezone.utc).isoformat()
    commands: List[Dict[str, Any]] = []
    idx = 0
    pixels = quantized.load()
    for y in range(height):
        for x in range(width):
            r, g, b, a = pixels[x, y]
            if a < 128:
                continue
            hex_color = f"#{r:02X}{g:02X}{b:02X}"
            commands.append(
                {
                    "commandId": f"img_{idx}",
                    "timestamp": now,
                    "layer": "Main Body",
                    "action": "set_pixel",
                    "params": {"x": x, "y": y, "color": hex_color},
                }
            )
            idx += 1
    return commands
