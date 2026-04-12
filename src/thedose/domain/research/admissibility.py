"""Admissibility decision value objects for the research-snapshot ledger.

Per spec §7.2, the decision type is a domain concept. The rule
evaluation logic itself lives in ``application/admissibility.py`` --
this module defines only the value-object shapes that both layers
share.

Pure Python -- ZERO framework imports.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class AdmissibilityResult:
    """The outcome of evaluating a single claim for admission to accepted truth.

    ``admissible_for_scoring`` maps directly to the
    ``snapshot_*.admissible_for_scoring`` column in the ledger.
    ``rejection_reason`` is populated when the claim is inadmissible
    and carries a human-readable explanation for audit.
    ``inferred_authoritative`` flags claims that were admitted under
    ``regulatory_inference + ingredient_specific`` support -- they are
    stored and surfaced in audit/import reporting but do not alter
    scoring math in Tranche 1 (spec §7, end of section).
    """

    admissible_for_scoring: bool
    rejection_reason: str | None
    inferred_authoritative: bool


@dataclass(frozen=True)
class HumanOverride:
    """An explicit human-authored override of an automated admissibility decision.

    Overrides must always be typed (``reason_code``) and auditable
    (``approved_by`` / ``approved_at``). The reason code is a small
    fixed enum defined in the spec §5.4 -- code callers should never
    mint free-form codes. ``reason_notes`` is optional free text for
    context but is never the primary signal.
    """

    admitted: bool
    reason_code: str
    reason_notes: str | None = None
    approved_by: str | None = None
    approved_at: datetime | None = None
