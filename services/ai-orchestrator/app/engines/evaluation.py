import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
from ..analysis.pixel_grammar import PixelGrammarAnalyzer


@dataclass
class MetricDetail:
    """Detailed, auditable evaluation output for a single PQS dimension."""
    score: Optional[float]  # None if not evaluated (no fake default 80)
    weight: float
    evidence: str
    issues: List[str] = field(default_factory=list)
    confidence: float = 1.0  # 0.0 to 1.0
    method: str = "algorithmic"
    evaluator: str = "PixelGrammarAnalyzer"


@dataclass
class PQSBreakdown:
    """Pixel Quality Score (PQS) with full auditability."""
    semantic: MetricDetail
    structural: MetricDetail
    pixel_craft: MetricDetail
    color_harmony: MetricDetail
    compliance: MetricDetail
    total: float
    verified_weight_ratio: float


def _hex_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    if len(h) >= 6:
        r = int(h[0:2], 16) / 255.0
        g = int(h[2:4], 16) / 255.0
        b = int(h[4:6], 16) / 255.0
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    return 0.5


class PixelEvaluationEngine:
    """P2/P4 Evaluation Engine: Auditable PQS without fake default scores."""

    def __init__(self) -> None:
        self.grammar = PixelGrammarAnalyzer()

    def evaluate(
        self,
        document: Dict[str, Any],
        semantic_score: Optional[float] = None,
        semantic_evaluator: str = "none",
        expected_width: int = 64,
        expected_height: int = 64,
    ) -> PQSBreakdown:
        report = self.grammar.analyze(document)

        # 1. Semantic (never fake 80 when unverified)
        if semantic_score is None:
            semantic = MetricDetail(
                score=None,
                weight=0.30,
                evidence="No Vision LLM or human rating provided.",
                issues=["semantic_unverified"],
                confidence=0.0,
                method="unverified",
                evaluator=semantic_evaluator,
            )
        else:
            semantic = MetricDetail(
                score=round(semantic_score, 2),
                weight=0.30,
                evidence=f"Evaluated by {semantic_evaluator}.",
                issues=[],
                confidence=0.85,
                method="vision_or_human",
                evaluator=semantic_evaluator,
            )

        # 2. Structural (computed from real silhouette connectivity, outline, and light consistency)
        if report.total_pixels == 0:
            struct_score = 0.0
            struct_issues = ["empty_canvas"]
        else:
            struct_score = round(
                report.largest_cluster_ratio * 40.0
                + (report.outline_consistency / 100.0) * 35.0
                + (report.light_direction_score / 100.0) * 25.0,
                2,
            )
            struct_issues = []
            if report.largest_cluster_ratio < 0.5:
                struct_issues.append("fragmented_silhouette")
            if report.outline_consistency < 70.0:
                struct_issues.append("broken_outline")

        structural = MetricDetail(
            score=struct_score,
            weight=0.25,
            evidence=f"largest_cluster_ratio={report.largest_cluster_ratio}, outline={report.outline_consistency}%, light={report.light_direction_score}%",
            issues=struct_issues,
            confidence=0.8,
            method="structural_graph_analysis",
            evaluator="PixelGrammarAnalyzer",
        )

        # 3. Pixel Craft
        craft_issues = []
        if report.isolated_pixel_count > 0:
            craft_issues.append(f"isolated_pixels={report.isolated_pixel_count}")
        if report.jaggy_count > 0:
            craft_issues.append(f"jaggies={report.jaggy_count}")
        if report.banding_count > 0:
            craft_issues.append(f"banding={report.banding_count}")

        pixel_craft = MetricDetail(
            score=report.craft_score,
            weight=0.25,
            evidence=f"4-clusters={report.cluster_count_4}, 8-clusters={report.cluster_count_8}, total_px={report.total_pixels}",
            issues=craft_issues,
            confidence=0.95,
            method="rule_based_pixel_grammar",
            evaluator="PixelGrammarAnalyzer",
        )

        # 4. Color Harmony (computed from ACTUAL used colors, distinct from declared palette)
        used_colors = sorted({
            col
            for layer in document.get("layers", [])
            if layer.get("visible", True)
            for col in layer.get("pixels", {}).values()
        })
        declared_palette = document.get("palette", [])
        if not used_colors:
            harmony_score = 0.0
            harmony_issues = ["no_used_colors"]
            lum_spread = 0.0
        else:
            lums = [_hex_luminance(c) for c in used_colors]
            lum_spread = round(max(lums) - min(lums), 3)
            size_score = 100.0 if len(used_colors) <= 16 else max(40.0, 100.0 - (len(used_colors) - 16) * 2.5)
            contrast_score = min(100.0, lum_spread * 125.0)
            harmony_score = round(size_score * 0.5 + contrast_score * 0.5, 2)
            harmony_issues = []
            if lum_spread < 0.25:
                harmony_issues.append("low_luminance_contrast")
            if len(used_colors) > 24:
                harmony_issues.append("excessive_used_colors")

        color_harmony = MetricDetail(
            score=harmony_score,
            weight=0.10,
            evidence=f"used_colors={len(used_colors)}, declared_palette={len(declared_palette)}, luminance_spread={lum_spread}",
            issues=harmony_issues,
            confidence=0.0,  # Unverified against human ratings
            method="unverified_heuristic_used_colors",
            evaluator="ColorHarmonyAnalyzer",
        )

        # 5. Compliance
        w_ok = document.get("width") == expected_width
        h_ok = document.get("height") == expected_height
        comp_score = 100.0 if (w_ok and h_ok) else 50.0
        comp_issues = [] if (w_ok and h_ok) else [f"expected_{expected_width}x{expected_height}_got_{document.get('width')}x{document.get('height')}"]
        compliance = MetricDetail(
            score=comp_score,
            weight=0.10,
            evidence=f"dimensions={document.get('width')}x{document.get('height')}",
            issues=comp_issues,
            confidence=1.0,
            method="exact_spec_check",
            evaluator="ComplianceChecker",
        )

        # Normalized weighted total over verified metrics ONLY (score is not None AND confidence > 0)
        metrics = [semantic, structural, pixel_craft, color_harmony, compliance]
        verified_metrics = [m for m in metrics if m.score is not None and m.confidence > 0.0]
        verified_weight = sum(m.weight for m in verified_metrics)
        weighted_sum = sum((m.score or 0.0) * m.weight for m in verified_metrics)
        total = round(weighted_sum / verified_weight, 2) if verified_weight > 0 else 0.0

        return PQSBreakdown(
            semantic=semantic,
            structural=structural,
            pixel_craft=pixel_craft,
            color_harmony=color_harmony,
            compliance=compliance,
            total=total,
            verified_weight_ratio=round(verified_weight, 2),
        )


def pearson_correlation(xs: List[float], ys: List[float]) -> float:
    """Measure correlation between PQS scores and human evaluation scores."""
    if len(xs) != len(ys) or len(xs) < 2:
        return 0.0
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den_x = math.sqrt(sum((x - mx) ** 2 for x in xs))
    den_y = math.sqrt(sum((y - my) ** 2 for y in ys))
    if den_x == 0 or den_y == 0:
        return 0.0
    return round(num / (den_x * den_y), 4)


def bradley_terry_ratings(
    matches: List[Tuple[str, str]],
    iterations: int = 50,
) -> Dict[str, float]:
    """Compute Bradley-Terry strength scores from head-to-head (winner, loser) pairs."""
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
