"""Corpus quality audit (execution plan item 7).

Checks for data model edge cases that would be problematic at
1000+ ingredients:
- Duplicate ingredients by CAS or INCI
- Malformed source URLs
- Orphaned queue entries (ingredient deleted, queue entry remains)
- Active snapshots with empty accepted truth

Returns structured findings so the CLI can display them.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy import func
from sqlalchemy.orm import Session

from thedose.infrastructure.persistence.models.ingredient import (
    IngredientModel,
    RegulatoryEntryModel,
)
from thedose.infrastructure.persistence.models.research_queue import (
    ResearchQueueModel,
)
from thedose.infrastructure.persistence.models.research_snapshot import (
    ResearchSnapshotModel,
)
from thedose.infrastructure.persistence.models.source import SourceModel


@dataclass
class AuditFinding:
    category: str
    severity: str  # "error" | "warning"
    detail: str


@dataclass
class AuditReport:
    findings: list[AuditFinding] = field(default_factory=list)

    @property
    def error_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "error")

    @property
    def warning_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "warning")

    @property
    def clean(self) -> bool:
        return self.error_count == 0


def run_corpus_audit(session: Session) -> AuditReport:
    """Run all audit checks and return a report."""
    report = AuditReport()

    _check_duplicate_cas(session, report)
    _check_duplicate_inci(session, report)
    _check_malformed_urls(session, report)
    _check_orphaned_queue_entries(session, report)
    _check_active_snapshot_empty_truth(session, report)

    return report


def _check_duplicate_cas(session: Session, report: AuditReport) -> None:
    dupes = (
        session.query(
            IngredientModel.cas_number,
            func.count(IngredientModel.id).label("cnt"),
        )
        .filter(IngredientModel.cas_number.isnot(None))
        .group_by(IngredientModel.cas_number)
        .having(func.count(IngredientModel.id) > 1)
        .all()
    )
    for cas, cnt in dupes:
        report.findings.append(AuditFinding(
            category="duplicate_cas",
            severity="error",
            detail=f"CAS {cas} appears on {cnt} ingredients",
        ))


def _check_duplicate_inci(session: Session, report: AuditReport) -> None:
    dupes = (
        session.query(
            func.upper(IngredientModel.inci_name),
            func.count(IngredientModel.id).label("cnt"),
        )
        .group_by(func.upper(IngredientModel.inci_name))
        .having(func.count(IngredientModel.id) > 1)
        .all()
    )
    for name, cnt in dupes:
        report.findings.append(AuditFinding(
            category="duplicate_inci",
            severity="error",
            detail=f"INCI '{name}' appears on {cnt} ingredients",
        ))


def _check_malformed_urls(session: Session, report: AuditReport) -> None:
    sources = session.query(SourceModel.id, SourceModel.url).all()
    for src_id, url in sources:
        if not url or not url.startswith(("http://", "https://")):
            report.findings.append(AuditFinding(
                category="malformed_url",
                severity="warning",
                detail=f"Source {src_id}: URL '{url}' is not http(s)",
            ))


def _check_orphaned_queue_entries(session: Session, report: AuditReport) -> None:
    orphans = (
        session.query(ResearchQueueModel.id, ResearchQueueModel.ingredient_id)
        .outerjoin(
            IngredientModel,
            ResearchQueueModel.ingredient_id == IngredientModel.id,
        )
        .filter(IngredientModel.id.is_(None))
        .all()
    )
    for q_id, ing_id in orphans:
        report.findings.append(AuditFinding(
            category="orphaned_queue_entry",
            severity="error",
            detail=f"Queue entry {q_id} references nonexistent ingredient {ing_id}",
        ))


def _check_active_snapshot_empty_truth(
    session: Session, report: AuditReport
) -> None:
    """Find active snapshots where the ingredient has no accepted regulatory entries."""
    active_snapshots = (
        session.query(ResearchSnapshotModel)
        .filter(ResearchSnapshotModel.status == "active")
        .all()
    )
    for snap in active_snapshots:
        reg_count = (
            session.query(func.count(RegulatoryEntryModel.ingredient_id))
            .filter(RegulatoryEntryModel.ingredient_id == snap.ingredient_id)
            .scalar()
        )
        if reg_count == 0:
            report.findings.append(AuditFinding(
                category="active_snapshot_empty_truth",
                severity="warning",
                detail=(
                    f"Ingredient {snap.ingredient_id} has active snapshot "
                    f"{snap.id} but 0 accepted regulatory entries"
                ),
            ))
