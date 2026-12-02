from dataclasses import dataclass
from typing import List


@dataclass
class ResolutionStrategy:
    """Resolution-specific representation strategy."""
    resolution: int
    focus: str
    max_recommended_colors: int
    detail_priorities: List[str]


def get_resolution_strategy(width: int, height: int) -> ResolutionStrategy:
    size = max(width, height)
    if size <= 16:
        return ResolutionStrategy(
            resolution=16,
            focus="iconic_silhouette",
            max_recommended_colors=8,
            detail_priorities=["silhouette", "high_contrast_primary_shape"],
        )
    if size <= 32:
        return ResolutionStrategy(
            resolution=32,
            focus="core_form_and_features",
            max_recommended_colors=16,
            detail_priorities=["silhouette", "proportions", "defining_features"],
        )
    if size <= 64:
        return ResolutionStrategy(
            resolution=64,
            focus="expression_and_details",
            max_recommended_colors=32,
            detail_priorities=["silhouette", "proportions", "facial_expression", "shading_clusters"],
        )
    return ResolutionStrategy(
        resolution=128,
        focus="texture_and_refined_shading",
        max_recommended_colors=64,
        detail_priorities=["silhouette", "anatomy", "texture", "dithering_and_ramps"],
    )
