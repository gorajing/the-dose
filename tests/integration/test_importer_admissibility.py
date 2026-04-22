"""Integration tests for the snapshot-first importer (PR 4a).

Exercises the spec §8 algorithm end-to-end against a real in-memory
SQLite database: hash short-circuit, canonical source resolution,
admissibility evaluation, the §8.3 fully-inadmissible branch, the
active/superseded lifecycle, and 1.0 backward compatibility.

Each test asserts declared vs accepted coverage explicitly, not just
green-path success, so admissibility outcomes are visible at the
test level the way they are at the CLI level.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from thedose.application.import_ingredient_research import (
    ImportIngredientResearchUseCase,
)
from thedose.domain.ingredients.value_objects import INCIName, ResearchScope
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.research_snapshot import (
    ResearchSnapshotModel,
)
from thedose.infrastructure.persistence.repositories.ingredient_repo import (
    SQLAlchemyIngredientRepository,
)
from thedose.infrastructure.persistence.repositories.research_snapshot_repo import (
    SQLAlchemyResearchSnapshotRepository,
)
from thedose.infrastructure.persistence.repositories.source_repo import (
    SQLAlchemySourceRepository,
)
from thedose.infrastructure.validation.ingredient_research_packet import (
    validate_packet,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "tests/fixtures/packets"


# --------------------------------------------------------------------------- #
# Fixtures + helpers
# --------------------------------------------------------------------------- #
@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def _build_use_case(session: Session) -> ImportIngredientResearchUseCase:
    return ImportIngredientResearchUseCase(
        ingredient_repo=SQLAlchemyIngredientRepository(session),
        source_repo=SQLAlchemySourceRepository(session),
        research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
    )


def _load(fixture_name: str) -> dict:
    return json.loads((FIXTURES / fixture_name).read_text())


def _snapshot_count(session: Session) -> int:
    return session.query(ResearchSnapshotModel).count()


def _snapshot_statuses(session: Session) -> list[str]:
    return [
        row.status
        for row in session.query(ResearchSnapshotModel)
        .order_by(ResearchSnapshotModel.imported_at)
        .all()
    ]


# --------------------------------------------------------------------------- #
# Green path: v2 packet with admissible claims
# --------------------------------------------------------------------------- #
class TestImporterGreenPath:
    def test_v2_admissible_packet_populates_accepted_truth(
        self, session: Session
    ) -> None:
        use_case = _build_use_case(session)
        validated = validate_packet(_load("glycerin_research_v2.json"))

        report = use_case.execute(validated)
        session.commit()

        assert report.was_new is True
        assert report.snapshot_status == "active"
        assert report.no_op is False
        assert report.rejected_claims_count == 0
        assert report.admissibility_rules_version == "1.0"

    def test_declared_and_accepted_scope_match_when_fully_admissible(
        self, session: Session
    ) -> None:
        """All claims in the v2 fixture use directly_stated + ingredient_specific,
        so the admissibility pass admits all of them and accepted scope
        exactly equals declared scope."""
        use_case = _build_use_case(session)
        validated = validate_packet(_load("glycerin_research_v2.json"))

        report = use_case.execute(validated)
        session.commit()

        assert set(report.declared_coverage_scope) == {
            ResearchScope.cosing,
            ResearchScope.cir,
            ResearchScope.pubmed,
        }
        assert set(report.accepted_coverage_scope) == {
            ResearchScope.cosing,
            ResearchScope.cir,
            ResearchScope.pubmed,
        }

    def test_admissible_claims_promote_into_accepted_truth(
        self, session: Session
    ) -> None:
        use_case = _build_use_case(session)
        validated = validate_packet(_load("glycerin_research_v2.json"))
        use_case.execute(validated)
        session.commit()

        ing_repo = SQLAlchemyIngredientRepository(session)
        ingredient = ing_repo.find_by_inci_name(INCIName("GLYCERIN"))
        assert ingredient is not None
        assert len(ingredient.regulatory_entries) == 2
        # Every promoted claim is stamped with the snapshot id that admitted it.
        snapshot_ids = {
            e.research_snapshot_id for e in ingredient.regulatory_entries
        }
        assert len(snapshot_ids) == 1
        assert None not in snapshot_ids


# --------------------------------------------------------------------------- #
# §8 step 3: packet_hash no-op short-circuit
# --------------------------------------------------------------------------- #
class TestImporterShortCircuit:
    def test_reimporting_identical_packet_returns_no_op(
        self, session: Session
    ) -> None:
        use_case = _build_use_case(session)
        first = use_case.execute(validate_packet(_load("glycerin_research_v2.json")))
        session.commit()
        assert first.no_op is False

        # Second import of the exact same packet bytes should short-circuit.
        second = use_case.execute(
            validate_packet(_load("glycerin_research_v2.json"))
        )
        session.commit()

        assert second.no_op is True
        assert second.snapshot_id == first.snapshot_id
        # No duplicate snapshot row -- only the original survives.
        assert _snapshot_count(session) == 1

    def test_short_circuit_path_writes_no_new_rows(
        self, session: Session
    ) -> None:
        use_case = _build_use_case(session)
        use_case.execute(validate_packet(_load("glycerin_research_v2.json")))
        session.commit()

        snapshot_count_before = _snapshot_count(session)

        use_case.execute(validate_packet(_load("glycerin_research_v2.json")))
        session.commit()

        assert _snapshot_count(session) == snapshot_count_before


# --------------------------------------------------------------------------- #
# §8.3: fully-inadmissible packet becomes a rejected snapshot
# --------------------------------------------------------------------------- #
class TestImporterRejectedPath:
    def test_v2_inadmissible_packet_persists_rejected_snapshot(
        self, session: Session
    ) -> None:
        """All claims use general_knowledge + general_reference → inadmissible.

        The importer persists the snapshot with status=rejected and
        claim rows with admissible_for_scoring=False; accepted truth
        stays empty (coverage_scope=[], regulatory_entries=[]).
        """
        use_case = _build_use_case(session)
        validated = validate_packet(_load("glycerin_research_v2_inadmissible.json"))

        report = use_case.execute(validated)
        session.commit()

        assert report.snapshot_status == "rejected"
        assert report.accepted_coverage_scope == []
        assert report.rejected_claims_count == 1
        assert report.no_op is False

        # Accepted truth on the ingredient is empty.
        ing_repo = SQLAlchemyIngredientRepository(session)
        ingredient = ing_repo.find_by_inci_name(INCIName("GLYCERIN"))
        assert ingredient is not None
        assert ingredient.coverage_scope == []
        assert ingredient.regulatory_entries == []

        # The snapshot itself is persisted (for audit).
        assert _snapshot_statuses(session) == ["rejected"]

    def test_rejected_import_does_not_supersede_prior_active_snapshot(
        self, session: Session
    ) -> None:
        """A fully-inadmissible second import must not clobber a valid first."""
        use_case = _build_use_case(session)

        # First: admissible import → active snapshot + populated accepted truth
        use_case.execute(validate_packet(_load("glycerin_research_v2.json")))
        session.commit()
        ing_repo = SQLAlchemyIngredientRepository(session)
        first_state = ing_repo.find_by_inci_name(INCIName("GLYCERIN"))
        assert first_state is not None
        assert len(first_state.regulatory_entries) == 2

        # Second: inadmissible reimport → rejected snapshot, prior active
        # snapshot remains active, accepted truth is untouched.
        report = use_case.execute(
            validate_packet(_load("glycerin_research_v2_inadmissible.json"))
        )
        session.commit()

        assert report.snapshot_status == "rejected"

        # Prior active snapshot should still be active.
        statuses = _snapshot_statuses(session)
        assert statuses.count("active") == 1
        assert statuses.count("rejected") == 1

        # Accepted truth unchanged.
        reloaded = ing_repo.find_by_inci_name(INCIName("GLYCERIN"))
        assert reloaded is not None
        assert len(reloaded.regulatory_entries) == 2


# --------------------------------------------------------------------------- #
# Active/superseded lifecycle
# --------------------------------------------------------------------------- #
class TestImporterLifecycle:
    def test_new_successful_import_supersedes_prior_active(
        self, session: Session
    ) -> None:
        """Two distinct successful imports create two snapshots: old superseded, new active."""
        use_case = _build_use_case(session)

        # First: full glycerin
        use_case.execute(validate_packet(_load("glycerin_research_v2.json")))
        session.commit()

        # Second: partial (cosing only), reshaped to match glycerin identity
        partial = copy.deepcopy(_load("partial_coverage_research_v2.json"))
        partial["ingredient"]["inci_name"] = "GLYCERIN"
        partial["ingredient"]["cas_number"] = "56-81-5"
        use_case.execute(validate_packet(partial))
        session.commit()

        statuses = _snapshot_statuses(session)
        assert statuses.count("active") == 1
        assert statuses.count("superseded") == 1
        assert _snapshot_count(session) == 2

        # Accepted truth reflects the second import only.
        ing_repo = SQLAlchemyIngredientRepository(session)
        ingredient = ing_repo.find_by_inci_name(INCIName("GLYCERIN"))
        assert ingredient is not None
        assert len(ingredient.regulatory_entries) == 1
        assert set(ingredient.coverage_scope) == {ResearchScope.cosing}


# --------------------------------------------------------------------------- #
# 1.0 backward compatibility
# --------------------------------------------------------------------------- #
class TestImporterV1BackwardCompat:
    def test_v1_packet_imports_as_rejected_under_conservative_defaults(
        self, session: Session
    ) -> None:
        """Spec §15 test 9: 1.0 packet imports still work under conservative defaults.

        Under the snapshot-first importer, "still work" means: the
        packet parses via the 1.0 validator, the snapshot persists
        for audit, and the system does not error out. Because 1.0
        packets have no explicit support metadata, every claim falls
        through to general_knowledge + general_reference, which the
        admissibility matrix rejects -- so 1.0 packets now route
        through the §8.3 inadmissible path and populate accepted
        truth only via human override or 2.0 re-research.
        """
        use_case = _build_use_case(session)
        validated = validate_packet(_load("glycerin_research.json"))

        report = use_case.execute(validated)
        session.commit()

        # Validator accepted the 1.0 schema and persisted the snapshot.
        assert report.snapshot_id is not None
        assert report.snapshot_status == "rejected"
        assert report.rejected_claims_count == 2  # two regulatory entries
        # Conservative defaults flowed through the full flow without error.
        assert report.declared_coverage_scope != []
        assert report.accepted_coverage_scope == []

    def test_v1_packet_produces_inadmissible_snapshot_claims(
        self, session: Session
    ) -> None:
        """Spec §15 test 10: deprecation path preserves conservative defaults exactly.

        Verified by inspecting the persisted snapshot_regulatory_entries
        rows: every row has admissible_for_scoring=False and a
        rejection_reason mentioning "general knowledge".
        """
        from thedose.infrastructure.persistence.models.research_snapshot import (
            SnapshotRegulatoryEntryModel,
        )

        use_case = _build_use_case(session)
        use_case.execute(validate_packet(_load("glycerin_research.json")))
        session.commit()

        claims = session.query(SnapshotRegulatoryEntryModel).all()
        assert len(claims) == 2  # two regulatory entries in the 1.0 fixture
        for claim in claims:
            assert claim.admissible_for_scoring is False
            assert claim.support_origin == "general_knowledge"
            assert claim.support_specificity == "general_reference"
            assert claim.rejection_reason is not None
            assert "general knowledge" in claim.rejection_reason.lower()
