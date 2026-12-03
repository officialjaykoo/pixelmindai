import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from ..bridge.pixel_bridge import PixelEngineBridge
from ..llm.client import LLMClient
from ..schemas import DrawingResult, PixelPlan
from .planning import PixelPlanningEngine
from .understanding import PromptUnderstandingEngine

logger = logging.getLogger(__name__)


class AIDrawingAgent:
    """P1 Autonomous AI Drawing Agent: Prompt -> Plan -> Pixel Commands -> 3-Artifact Bundle."""

    def __init__(
        self,
        llm: Optional[LLMClient] = None,
        bridge: Optional[PixelEngineBridge] = None,
    ) -> None:
        self.llm = llm or LLMClient()
        self.understanding = PromptUnderstandingEngine(self.llm)
        self.planning = PixelPlanningEngine()
        self.bridge = bridge or PixelEngineBridge()

    def _generate_commands(self, plan: PixelPlan) -> List[Dict[str, Any]]:
        if self.llm.is_configured:
            # Stage 1: Try Imagen 3 image generation -> 64x64 pixel quantization
            try:
                import tempfile
                from pathlib import Path
                from .image_to_pixel import image_to_pixel_commands

                img_bytes = self.llm.generate_image(
                    f"clean 2D pixel art game sprite of {plan.spec.subject}, centered, isolated on white background"
                )
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
                    tf.write(img_bytes)
                    tmp_path = Path(tf.name)
                try:
                    cmds = image_to_pixel_commands(
                        tmp_path,
                        width=plan.spec.width,
                        height=plan.spec.height,
                        max_colors=24,
                    )
                    if cmds:
                        return cmds
                finally:
                    tmp_path.unlink(missing_ok=True)
            except Exception as exc:
                logger.debug("Imagen stage skipped/failed: %s", exc)

            # Stage 2: Fallback to Gemini text-based command generation
            try:
                res = self.llm.chat_json(
                    system_prompt=(
                        "You are the PixelMind AI Drawing Agent. "
                        "Generate a JSON object with key 'commands' containing 25 to 40 pixel commands to draw a complete, recognizable sprite. "
                        "Each command has: commandId, timestamp, layer (Base Silhouette|Main Body|Details|Shadow|Highlight|Outline), "
                        "action (set_pixel|draw_line|draw_rect|draw_circle|draw_region), params (integer coords only, hex color #RRGGBB). "
                        "Draw ALL parts in order: head/helmet, torso/armor, arms, weapon/shield, legs/boots, 1px outline, and top-left highlight / bottom-right shadow. "
                        "CRITICAL: Keep the background transparent. NEVER fill the entire 64x64 canvas with draw_region."
                    ),
                    user_prompt=(
                        f"Subject: {plan.spec.subject}\n"
                        f"Canvas: {plan.spec.width}x{plan.spec.height}\n"
                        f"Palette: {plan.palette}\n"
                        f"Steps: {[s.description for s in plan.steps]}"
                    ),
                )
                cmds = res.get("commands", [])
                if isinstance(cmds, list) and len(cmds) > 0:
                    return cmds
            except Exception as exc:
                logger.warning("LLM chat_json failed, falling back to deterministic shape-first commands: %s", exc)

        return self._fallback_commands(plan)

    @staticmethod
    def _fallback_commands(plan: PixelPlan) -> List[Dict[str, Any]]:
        """Deterministic Shape-first fallback when no LLM API key is configured or commands fail sanitization."""
        now = datetime.now(timezone.utc).isoformat()
        w, h = plan.spec.width, plan.spec.height
        cx, cy = w // 2, h // 2
        primary = plan.palette[1] if len(plan.palette) > 1 else "#C87942"
        accent = plan.palette[2] if len(plan.palette) > 2 else "#F4B41B"
        dark = plan.palette[0] if len(plan.palette) > 0 else "#1A1C2C"

        return [
            {
                "commandId": "cmd_001",
                "timestamp": now,
                "layer": "Base Silhouette",
                "action": "draw_circle",
                "params": {"cx": cx, "cy": cy + 2, "radius": max(4, w // 4), "filled": True, "color": primary},
            },
            {
                "commandId": "cmd_002",
                "timestamp": now,
                "layer": "Main Body",
                "action": "draw_circle",
                "params": {"cx": cx, "cy": cy - 3, "radius": max(3, w // 6), "filled": True, "color": accent},
            },
            {
                "commandId": "cmd_003",
                "timestamp": now,
                "layer": "Details",
                "action": "set_pixel",
                "params": {"x": cx - 2, "y": cy - 4, "color": dark},
            },
            {
                "commandId": "cmd_004",
                "timestamp": now,
                "layer": "Details",
                "action": "set_pixel",
                "params": {"x": cx + 2, "y": cy - 4, "color": dark},
            },
        ]

    @staticmethod
    def _sanitize_commands(commands: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        import re
        valid_layers = {"Background", "Base Silhouette", "Main Body", "Details", "Shadow", "Highlight", "Outline"}
        valid_actions = {"set_pixel", "erase_pixel", "draw_line", "draw_rect", "draw_circle", "draw_region", "flood_fill"}
        int_keys = {"x", "y", "x0", "y0", "x1", "y1", "cx", "cy", "radius", "width", "height"}
        color_aliases = {
            "black": "#1A1C2C", "white": "#FFFFFF", "red": "#E43B44",
            "orange": "#F4B41B", "yellow": "#FFE066", "blue": "#3B82F6",
            "green": "#3E8948", "brown": "#8B4513", "gray": "#64748B", "grey": "#64748B",
        }
        hex_re = re.compile(r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
        cleaned: List[Dict[str, Any]] = []
        for idx, cmd in enumerate(commands):
            action = cmd.get("action")
            if action not in valid_actions:
                continue
            layer = cmd.get("layer", "Main Body")
            if layer not in valid_layers:
                layer = "Main Body"
            params = dict(cmd.get("params", {}))
            for k in int_keys:
                if k in params and isinstance(params[k], (int, float)):
                    params[k] = int(round(params[k]))
            req_map = {
                "set_pixel": ("x", "y"),
                "erase_pixel": ("x", "y"),
                "flood_fill": ("x", "y"),
                "draw_line": ("x0", "y0", "x1", "y1"),
                "draw_rect": ("x", "y", "width", "height"),
                "draw_region": ("x", "y", "width", "height"),
                "draw_circle": ("cx", "cy", "radius"),
            }
            if not all(isinstance(params.get(rk), int) for rk in req_map[action]):
                continue
            if action == "draw_circle" and params["radius"] < 0:
                continue
            if action != "erase_pixel":
                raw_c = str(params.get("color", "#1A1C2C")).strip()
                if not hex_re.match(raw_c):
                    raw_c = color_aliases.get(raw_c.lower(), "#1A1C2C")
                params["color"] = raw_c
            cleaned.append({
                "commandId": str(cmd.get("commandId", f"ai_{idx}")),
                "timestamp": str(cmd.get("timestamp", datetime.now(timezone.utc).isoformat())),
                "layer": layer,
                "action": action,
                "params": params,
            })
        return cleaned

    def run(self, prompt: str, doc_id: str = "p1_auto_doc") -> DrawingResult:
        spec = self.understanding.understand(prompt)
        plan = self.planning.plan(spec)
        commands = self._sanitize_commands(self._generate_commands(plan))
        if not commands:
            commands = self._sanitize_commands(self._fallback_commands(plan))
        png_bytes, document, action_history = self.bridge.execute_commands(
            commands=commands,
            width=spec.width,
            height=spec.height,
            doc_id=doc_id,
        )
        return DrawingResult(
            png_bytes=png_bytes,
            document=document,
            action_history=action_history,
            plan=plan,
        )
