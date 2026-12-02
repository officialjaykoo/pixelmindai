import json
from pathlib import Path
from typing import Any, Dict, List

_LOSPEC_PATH = Path(__file__).with_name("lospec_palettes.json")
LOSPEC_PALETTES: Dict[str, Dict[str, Any]] = (
    json.loads(_LOSPEC_PATH.read_text(encoding="utf-8"))
    if _LOSPEC_PATH.exists()
    else {}
)

# Curated classic pixel art palettes (inspired by Lospec / PICO-8 / Sweetie 16)
CURATED_PALETTES: Dict[str, List[str]] = {
    "sweetie16": [
        "#1A1C2C", "#5D275D", "#B13E53", "#EF7D57",
        "#FFCD75", "#A7F070", "#38B764", "#257179",
        "#29366F", "#3B5DC9", "#41A6F6", "#73EFF7",
        "#F4F4F4", "#94B0C2", "#566C86", "#333C57",
    ],
    "pico8": [
        "#000000", "#1D2B53", "#7E2553", "#008751",
        "#AB5236", "#5F574F", "#C2C3C7", "#FFF1E8",
        "#FF004D", "#FFA300", "#FFEC27", "#00E436",
        "#29ADFF", "#83769C", "#FF77A8", "#FFCCAA",
    ],
    "fantasy_knight": [
        "#1A1C2C", "#334155", "#64748B", "#CBD5E1",
        "#5A2D0C", "#8B4513", "#C87942", "#F4B41B",
        "#991B1B", "#E43B44", "#2563EB", "#38BDF8",
    ],
    "nature_forest": [
        "#14281D", "#22442D", "#3E8948", "#63C74D",
        "#3A2618", "#6E472B", "#A06941", "#D4A373",
        "#2563EB", "#38BDF8", "#FDE047", "#FFFFFF",
    ],
}


def search_lospec_palette(query: str) -> List[str]:
    """Search the 100 curated Lospec palettes by title or tag."""
    q = query.lower().strip()
    for slug, info in LOSPEC_PALETTES.items():
        if q in slug or q in info.get("title", "").lower() or any(q in t.lower() for t in info.get("tags", [])):
            return info["colors"]
    return CURATED_PALETTES["sweetie16"]


def recommend_palette(prompt: str) -> List[str]:
    """Select the best matching curated palette for a prompt."""
    lower = prompt.lower()
    if any(k in lower for k in ["knight", "sword", "armor", "기사", "검사"]):
        return CURATED_PALETTES["fantasy_knight"]
    if any(k in lower for k in ["tree", "forest", "house", "나무", "숲", "집"]):
        return CURATED_PALETTES["nature_forest"]
    if any(k in lower for k in ["retro", "8bit", "game", "레트로"]):
        return CURATED_PALETTES["pico8"]
    return CURATED_PALETTES["sweetie16"]
