from ..schemas import PixelPlan, PlanStep, TaskSpec


class PixelPlanningEngine:
    """Applies Shape-first Reasoning to produce a layered drawing plan."""

    def plan(self, spec: TaskSpec) -> PixelPlan:
        palette = spec.palette_hint or ["#1A1C2C", "#C87942", "#F4B41B", "#FFFFFF"]
        layers = [
            "Base Silhouette",
            "Main Body",
            "Details",
            "Shadow",
            "Highlight",
            "Outline",
        ]
        steps = [
            PlanStep(
                stage="silhouette",
                layer="Base Silhouette",
                description=f"Establish recognizable {spec.width}x{spec.height} silhouette for {spec.subject}",
            ),
            PlanStep(
                stage="base_form",
                layer="Main Body",
                description="Block in primary body proportions and base colors",
            ),
            PlanStep(
                stage="details",
                layer="Details",
                description="Add defining features (eyes, ears, accessories)",
            ),
            PlanStep(
                stage="shading",
                layer="Shadow",
                description="Apply shadow and highlight clusters without banding",
            ),
        ]
        return PixelPlan(spec=spec, palette=palette, layers=layers, steps=steps)
