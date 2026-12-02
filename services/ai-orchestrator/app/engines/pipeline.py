from dataclasses import dataclass
from typing import Any, Dict, List
from .critic import CriticIssue, PixelCriticEngine
from .drawing_agent import AIDrawingAgent
from .evaluation import PQSBreakdown, PixelEvaluationEngine
from .refinement import PixelRefinementEngine
from ..schemas import DrawingResult


@dataclass
class PipelineResult:
    """End-to-end P1 -> P2 -> P4 autonomous execution result."""
    initial: DrawingResult
    issues_found: List[CriticIssue]
    refined_document: Dict[str, Any]
    refined_png_bytes: bytes
    preservation_verified: bool
    pqs: PQSBreakdown


class AutonomousPixelPipeline:
    """Integrates P1 Drawing, P2 Critic & Refinement, and P4 PQS Evaluation."""

    def __init__(self) -> None:
        self.agent = AIDrawingAgent()
        self.critic = PixelCriticEngine()
        self.refiner = PixelRefinementEngine(self.agent.bridge)
        self.evaluator = PixelEvaluationEngine()

    def run(self, prompt: str, doc_id: str = "pipeline_doc") -> PipelineResult:
        initial = self.agent.run(prompt, doc_id=doc_id)
        issues = self.critic.inspect(initial.document)

        refined_doc = initial.document
        refined_png = initial.png_bytes
        preserved = True

        if issues:
            fix_cmds = self.refiner.build_fix_commands(issues)
            if fix_cmds:
                refined_png, refined_doc, _ = self.agent.bridge.execute_commands(
                    commands=initial.action_history + fix_cmds,
                    width=initial.document["width"],
                    height=initial.document["height"],
                    doc_id=doc_id,
                )
                preserved = self.refiner.verify_preservation(
                    initial.document,
                    refined_doc,
                    [(i.layer, i.bbox) for i in issues],
                )

        pqs = self.evaluator.evaluate(
            refined_doc,
            expected_width=initial.document["width"],
            expected_height=initial.document["height"],
        )

        return PipelineResult(
            initial=initial,
            issues_found=issues,
            refined_document=refined_doc,
            refined_png_bytes=refined_png,
            preservation_verified=preserved,
            pqs=pqs,
        )
