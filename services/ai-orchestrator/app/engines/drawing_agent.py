from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from ..bridge.pixel_bridge import PixelEngineBridge
from ..llm.client import LLMClient
from ..schemas import DrawingResult, PixelPlan
from .planning import PixelPlanningEngine
from .understanding import PromptUnderstandingEngine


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
            try:
                res = self.llm.chat_json(
                    system_prompt=(
                        "You are the PixelMind AI Drawing Agent. "
                        "Generate a JSON object with key 'commands' containing an array of pixel commands. "
                        "Each command has: commandId, timestamp, layer (Base Silhouette|Main Body|Details|Shadow|Highlight|Outline), "
                        "action (set_pixel|draw_line|draw_rect|draw_circle|draw_region|flood_fill), params (integer coords only)."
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
            except Exception:
                pass

        # Deterministic Shape-first fallback when no LLM API key is configured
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

    def run(self, prompt: str, doc_id: str = "p1_auto_doc") -> DrawingResult:
        spec = self.understanding.understand(prompt)
        plan = self.planning.plan(spec)
        commands = self._generate_commands(plan)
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
