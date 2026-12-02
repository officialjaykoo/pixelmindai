import re
from typing import Optional
from ..llm.client import LLMClient
from ..schemas import TaskSpec


class PromptUnderstandingEngine:
    """Converts natural language prompts into structured TaskSpec."""

    def __init__(self, llm: Optional[LLMClient] = None) -> None:
        self.llm = llm

    def understand(self, prompt: str) -> TaskSpec:
        if self.llm and self.llm.is_configured:
            try:
                res = self.llm.chat_json(
                    system_prompt=(
                        "You are the Prompt Understanding Engine for PixelMind AI. "
                        "Extract JSON with keys: subject, category (animal|character|food|item|building|landscape|abstract), "
                        "width (int, default 32), height (int, default 32), palette_hint (list of hex colors)."
                    ),
                    user_prompt=prompt,
                )
                return TaskSpec(
                    prompt=prompt,
                    subject=str(res.get("subject", prompt)),
                    category=str(res.get("category", "animal")),
                    width=int(res.get("width", 32)),
                    height=int(res.get("height", 32)),
                    palette_hint=list(res.get("palette_hint", [])),
                )
            except Exception:
                pass

        # Deterministic rule-based fallback
        width, height = 64, 64
        m = re.search(r"(\d+)\s*[x×]\s*(\d+)", prompt)
        if m:
            width, height = int(m.group(1)), int(m.group(2))

        lower = prompt.lower()
        category = "item"
        if any(k in lower for k in ["cat", "dog", "고양이", "강아지", "동물"]):
            category = "animal"
        elif any(k in lower for k in ["knight", "character", "사람", "캐릭터"]):
            category = "character"

        return TaskSpec(
            prompt=prompt,
            subject=prompt.strip(),
            category=category,
            width=width,
            height=height,
            palette_hint=["#1A1C2C", "#C87942", "#F4B41B", "#FFFFFF"],
        )
