"""Integration tests for corpus audit (execution plan item 7)."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from thedose.application.corpus_audit import run_corpus_audit
from thedose.infrastructure.persistence.models import Base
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


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def _add_ingredient(
    session: Session, ingredient_id: str, inci_name: str,
    cas_number: str | None = None,
) -> None:
    session.add(IngredientModel(
        id=ingredient_id,
        cas_number=cas_number,
        inci_name=inci_name,
        common_names=[],
        coverage_scope=[],
        pubmed_pmids=[],
        evidence_quality="none",
        known_concerns=[],
        known_benefits=[],
    ))
    session.flush()


def _add_source(
    session: Session, source_id: str, url: str = "https://example.com",
) -> None:
    session.add(SourceModel(
        id=source_id,
        source_type="cosing_entry",
        title="Test Source",
        url=url,
        authority_level="regulatory",
        retrieval_method="manual_read",
        date_retrieved=datetime.now(UTC),
    ))
    session.flush()


class TestAuditCleanCorpus:
    def test_clean_corpus_produces_no_findings(self, session: Session) -> None:
        _add_ingredient(session, "ing-001", "GLYCERIN", "56-81-5")
        _add_source(session, "src-001")
        report = run_corpus_audit(session)
        assert report.clean is True
        assert report.error_count == 0


class TestAuditDuplicateCAS:
    def test_unique_cas_produces_no_finding(self, session: Session) -> None:
        """SQLite enforces CAS uniqueness at the DB level. The audit
        check exists for Postgres migration where the constraint may
        need to be relaxed for data import."""
        _add_ingredient(session, "ing-001", "GLYCERIN", "56-81-5")
        _add_ingredient(session, "ing-002", "WATER", "7732-18-5")
        report = run_corpus_audit(session)
        cas_findings = [f for f in report.findings if f.category == "duplicate_cas"]
        assert len(cas_findings) == 0


class TestAuditDuplicateINCI:
    def test_duplicate_inci_detected(self, session: Session) -> None:
        _add_ingredient(session, "ing-001", "GLYCERIN")
        _add_ingredient(session, "ing-002", "glycerin")  # different case
        report = run_corpus_audit(session)
        inci_findings = [f for f in report.findings if f.category == "duplicate_inci"]
        assert len(inci_findings) == 1


class TestAuditMalformedURLs:
    def test_malformed_url_detected(self, session: Session) -> None:
        _add_source(session, "src-001", url="not-a-url")
        report = run_corpus_audit(session)
        url_findings = [f for f in report.findings if f.category == "malformed_url"]
        assert len(url_findings) == 1

    def test_valid_url_not_flagged(self, session: Session) -> None:
        _add_source(session, "src-001", url="https://example.com/good")
        report = run_corpus_audit(session)
        url_findings = [f for f in report.findings if f.category == "malformed_url"]
        assert len(url_findings) == 0


class TestAuditOrphanedQueue:
    def test_orphaned_queue_entry_detected(self, session: Session) -> None:
        # Queue entry with no matching ingredient.
        session.add(ResearchQueueModel(
            id="q-orphan",
            ingredient_id="nonexistent-ing",
            required_scopes=[],
            missing_scopes=[],
            priority=0,
            status="pending",
            attempt_count=0,
            product_frequency_score=0,
        ))
        session.flush()

        report = run_corpus_audit(session)
        orphan_findings = [
            f for f in report.findings if f.category == "orphaned_queue_entry"
        ]
        assert len(orphan_findings) == 1


class TestAuditActiveSnapshotEmptyTruth:
    def test_active_snapshot_with_no_regulatory_entries_flagged(
        self, session: Session,
    ) -> None:
        _add_ingredient(session, "ing-001", "GLYCERIN")
        session.add(ResearchSnapshotModel(
            id="snap-001",
            ingredient_id="ing-001",
            packet_schema_version="2.0",
            admissibility_rules_version="1.0",
            packet_hash="abc",
            raw_packet_json={},
            declared_coverage_scope=["cosing"],
            accepted_coverage_scope=["cosing"],
            last_researched_at=datetime.now(UTC),
            imported_at=datetime.now(UTC),
            claude_model="test",
            prompt_version="test/1.0",
            status="active",
        ))
        session.flush()

        report = run_corpus_audit(session)
        empty_findings = [
            f for f in report.findings
            if f.category == "active_snapshot_empty_truth"
        ]
        assert len(empty_findings) == 1
