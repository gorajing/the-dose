"""Research snapshot domain entities.

Pure Python -- ZERO framework imports (no SQLAlchemy, no Pydantic).

These entities mirror the research-snapshot ledger tables introduced
by PR 1 and populated by PR 4+. String fields (``status``,
``support_origin``, ``support_specificity``,
``human_override_reason_code``, ``verification_method``) stay as plain
strings in PR 2; PR 3 may lift them to value-object enums once
``application/admissibility.py`` needs the type-level guarantees.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any


# --------------------------------------------------------------------------- #
# SnapshotSource -- per-snapshot retrieval metadata
# --------------------------------------------------------------------------- #
@dataclass
class SnapshotSource:
    """Links a snapshot to a canonical source with retrieval metadata."""

    snapshot_id: str
    source_id: str
    retrieved_at: datetime
    verification_method: str
    source_specificity: str
    retrieval_notes: str | None
    content_hash: str | None


# --------------------------------------------------------------------------- #
# SnapshotRegulatoryEntry
# --------------------------------------------------------------------------- #
@dataclass
class SnapshotRegulatoryEntry:
    """A regulatory claim captured in a snapshot, with admissibility metadata."""

    id: str
    snapshot_id: str
    ingredient_id: str
    jurisdiction: str
    status: str
    max_concentration: float | None
    restriction_text: str | None
    assessment_date: date | None
    source_id: str
    support_origin: str
    support_specificity: str
    support_excerpt_json: dict[str, Any] | None
    admissible_for_scoring: bool
    rejection_reason: str | None
    human_override_admitted: bool | None
    human_override_reason_code: str | None
    human_override_reason_notes: str | None
    human_override_approved_by: str | None
    human_override_approved_at: datetime | None


# --------------------------------------------------------------------------- #
# SnapshotSafetyThreshold
# --------------------------------------------------------------------------- #
@dataclass
class SnapshotSafetyThreshold:
    """A safety-threshold claim captured in a snapshot, with admissibility metadata."""

    id: str
    snapshot_id: str
    ingredient_id: str
    product_type: str
    safe_concentration: float
    threshold_source: str
    threshold_date: date | None
    source_id: str
    support_origin: str
    support_specificity: str
    support_excerpt_json: dict[str, Any] | None
    admissible_for_scoring: bool
    rejection_reason: str | None
    human_override_admitted: bool | None
    human_override_reason_code: str | None
    human_override_reason_notes: str | None
    human_override_approved_by: str | None
    human_override_approved_at: datetime | None


# --------------------------------------------------------------------------- #
# SnapshotByproduct
# --------------------------------------------------------------------------- #
@dataclass
class SnapshotByproduct:
    """A byproduct claim captured in a snapshot, with admissibility metadata.

    ``natural_key`` provides cross-snapshot identity (see spec sec. 5.4.1).
    """

    id: str
    snapshot_id: str
    ingredient_id: str
    natural_key: str
    byproduct_name: str
    byproduct_cas: str | None
    formation_process: str
    typical_contamination_level: str | None
    safety_threshold: float | None
    detectable_on_label: bool
    source_id: str
    support_origin: str
    support_specificity: str
    support_excerpt_json: dict[str, Any] | None
    admissible_for_scoring: bool
    rejection_reason: str | None
    human_override_admitted: bool | None
    human_override_reason_code: str | None
    human_override_reason_notes: str | None
    human_override_approved_by: str | None
    human_override_approved_at: datetime | None


# --------------------------------------------------------------------------- #
# ResearchQueueEntry -- explicit research operations state (spec §5.8)
# --------------------------------------------------------------------------- #
@dataclass
class ResearchQueueEntry:
    """Makes research operations explicit system state.

    Answers: what should be researched next, why it's blocked, and which
    platform fix would unblock the most ingredients at once.
    """

    id: str
    ingredient_id: str
    required_scopes: list[str]
    missing_scopes: list[str]
    priority: int
    status: str  # pending | in_progress | blocked | completed
    blocked_on: str | None
    suggested_retrieval_method: str | None
    failure_reason: str | None
    attempt_count: int
    last_attempted_at: datetime | None
    product_frequency_score: int
    upstream_version_at_research_time: str | None
    created_at: datetime | None = None
    updated_at: datetime | None = None


# --------------------------------------------------------------------------- #
# ResearchSnapshot -- ledger root
# --------------------------------------------------------------------------- #
@dataclass
class ResearchSnapshot:
    """Immutable audit record of a single import attempt."""

    id: str
    ingredient_id: str
    packet_schema_version: str
    admissibility_rules_version: str
    packet_hash: str
    raw_packet_json: dict[str, Any]
    declared_coverage_scope: list[str]
    accepted_coverage_scope: list[str]
    last_researched_at: datetime
    imported_at: datetime
    claude_model: str
    claude_session_id: str | None
    prompt_version: str
    status: str

    # Child collections default to empty; populated either by the
    # mapper on load or by the importer on construction.
    snapshot_sources: list[SnapshotSource] = field(default_factory=list)
    snapshot_regulatory_entries: list[SnapshotRegulatoryEntry] = field(
        default_factory=list
    )
    snapshot_safety_thresholds: list[SnapshotSafetyThreshold] = field(
        default_factory=list
    )
    snapshot_byproducts: list[SnapshotByproduct] = field(default_factory=list)
