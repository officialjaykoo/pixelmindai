from dataclasses import dataclass
from typing import Any, Dict, List, Tuple
from ..analysis.pixel_grammar import PixelGrammarAnalyzer


@dataclass
class PQSBreakdown:
    """Pixel Quality Score (PQS) — 100-point weighted evaluation."""
    semantic: float      # 30%
    structural: float    # 25%
    pixel_craft: float   # 25%
    color_harmony: float # 10%
    compliance: float    # 10%
    total: float


class PixelEvaluationEngine:
    """P4 Evaluation Engine: Computes PQS from structural, grammar, and compliance signals."""

    def __init__(self) -> None:
        self.grammar = PixelGrammarAnalyzer()

    def evaluate(
        self,
        document: Dict[str, Any],
        semantic_score: float = 80.0,
        structural_score: float = 80.0,
        expected_width: int = 32,
        expected_height: int = 32,
    ) -> PQSBreakdown:
        report = self.grammar.analyze(document)
        pixel_craft = report.craft_score

        # Color harmony: reward concise palettes (2..16 colors)
        if report.palette_size == 0:
            color_harmony = 0.0
        elif report.palette_size <= 16:
            color_harmony = 95.0
        else:
            color_harmony = max(40.0, 95.0 - (report.palette_size - 16) * 2.0)

        # Compliance: exact canvas dimensions
        w_ok = document.get("width") == expected_width
        h_ok = document.get("height") == expected_height
        compliance = 100.0 if (w_ok and h_ok) else 50.0

        total = round(
            semantic_score * 0.30
            + structural_score * 0.25
            + pixel_craft * 0.25
            + color_harmony * 0.10
            + compliance * 0.10,
            2,
        )
        return PQSBreakdown(
            semantic=semantic_score,
            structural=structural_score,
            pixel_craft=pixel_craft,
            color_harmony=color_harmony,
            compliance=compliance,
            total=total,
        )


def bradley_terry_ratings(
    matches: List[Tuple[str, str]],
    iterations: int = 50,
) -> Dict[str, float]:
    """
    Inspired by junyudev/pixel-art (Pixel Bench):
    Compute Bradley-Terry strength scores from head-to-head (winner, loser) pairs.
    """
    players = sorted({p for pair in matches for p in pair})
    if not players:
        return {}
    scores: Dict[str, float] = {p: 1.0 for p in players}
    wins: Dict[str, int] = {p: 0 for p in players}
    for w, _ in matches:
        wins[w] += 1

    for _ in range(iterations):
        next_scores: Dict[str, float] = {}
        for p in players:
            denom = 0.0
            for w, l in matches:
                if w == p or l == p:
                    other = l if w == p else w
                    denom += 1.0 / (scores[p] + scores[other])
            next_scores[p] = (wins[p] / denom) if denom > 0 and wins[p] > 0 else 0.01
        mean_s = sum(next_scores.values()) / len(next_scores)
        scores = {p: round(v / mean_s, 4) for p, v in next_scores.items()}

    return dict(sorted(scores.items(), key=lambda kv: kv[1], reverse=True))
