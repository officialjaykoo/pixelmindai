from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional


@dataclass
class TaskSpec:
    """Structured requirements produced by Prompt Understanding Engine."""
    prompt: str
    subject: str
    category: str
    width: int = 64
    height: int = 64
    style: str = "pixel_art"
    palette_hint: List[str] = field(default_factory=list)


@dataclass
class PlanStep:
    """A single stage in Shape-first Reasoning."""
    stage: Literal["silhouette", "base_form", "details", "shading"]
    layer: str
    description: str


@dataclass
class PixelPlan:
    """Drawing plan produced by Pixel Planning Engine."""
    spec: TaskSpec
    palette: List[str]
    layers: List[str]
    steps: List[PlanStep]


@dataclass
class PixelCommand:
    """Command sent to the deterministic Pixel Drawing Engine."""
    commandId: str
    timestamp: str
    layer: str
    action: str
    params: Dict[str, Any]


@dataclass
class DrawingResult:
    """3-artifact output from P1 AI Drawing Agent."""
    png_bytes: bytes
    document: Dict[str, Any]
    action_history: List[Dict[str, Any]]
    plan: Optional[PixelPlan] = None
