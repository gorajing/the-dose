"""Readiness policy constants for AssessProductUseCase.

These are the configurable knobs that govern when a product is
considered ready for safety assessment. Isolated from assess_product.py
so tests can import them cleanly.
"""

from __future__ import annotations

from datetime import timedelta

from thedose.domain.ingredients.value_objects import ResearchScope

# The research dimensions an ingredient must cover before it is
# eligible to be scored. Phase 1 default: CosIng and CIR. PubMed
# improves evidence quality scoring but is not required for readiness.
DEFAULT_REQUIRED_SCOPE: frozenset[ResearchScope] = frozenset(
    {
        ResearchScope.cosing,
        ResearchScope.cir,
    }
)

# How old research is allowed to be before the readiness gate emits
# a staleness warning. Warning only, never blocking -- see
# docs/specs/2026-04-09-packet-based-research-pipeline-design.md §8.3.
STALE_THRESHOLD: timedelta = timedelta(days=540)  # ~18 months
