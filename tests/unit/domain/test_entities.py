"""Comprehensive tests for domain entities.

Tests cover all 6 entity modules.  Written TDD-first: these tests define the
expected behaviour before implementation.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

# --------------------------------------------------------------------------- #
# Value objects (already implemented)
# --------------------------------------------------------------------------- #
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    IngredientClass,
    Jurisdiction,
    ResearchScope,
)
from thedose.domain.products.value_objects import (
    ConcentrationMethod,
    ConcentrationRange,
    ProductComparisonKey,
    ProductFormat,
    ProductType,
)

# --------------------------------------------------------------------------- #
# Entities under test
# --------------------------------------------------------------------------- #
from thedose.domain.sources.entities import (
    AuthorityLevel,
    Source,
    SourceType,
)
from thedose.domain.ingredients.entities import (
    Byproduct,
    EvidenceQuality,
    Ingredient,
    RegulatoryEntry,
    RegulatoryStatus,
    SafetyThreshold,
)
from thedose.domain.brands.entities import (
    AffiliateProgram,
    Brand,
)
from thedose.domain.products.entities import (
    BrandClaim,
    Product,
    ProductIngredient,
)
from thedose.domain.assessments.entities import (
    AssessmentStatus,
    AssessmentTier,
    ConfidenceLevel,
    FlagType,
    IngredientFlag,
    PreservationAssessment,
    ProductFlag,
    SafetyAssessment,
    TrustMetadata,
)
from thedose.domain.content.entities import (
    Content,
    ContentType,
    FreshnessStatus,
)


# =========================================================================== #
# Source
# =========================================================================== #
class TestSourceType:
    """SourceType enum with exactly 11 members.

    `fda_listing` was added 2026-04-23 to support FDA color-additive
    listings (21 CFR Part 73/74), OTC drug monographs (21 CFR Part 347),
    and similar regulatory documents — distinct from fda_caers (adverse
    event reports). Surfaced by Mica and Petrolatum in Tranche 2 sub-batch 5.
    """

    EXPECTED = {
        "cir_report",
        "sccs_opinion",
        "pubmed_study",
        "prop65_listing",
        "cosing_entry",
        "fda_listing",
        "fda_caers",
        "ewg_page",
        "brand_website",
        "retailer_page",
        "lab_report",
    }

    def test_all_members(self) -> None:
        assert {m.name for m in SourceType} == self.EXPECTED

    def test_count(self) -> None:
        assert len(SourceType) == 11


class TestAuthorityLevel:
    """AuthorityLevel enum with exactly 4 members."""

    EXPECTED = {"regulatory", "peer_reviewed", "industry", "brand_self_reported"}

    def test_all_members(self) -> None:
        assert {m.name for m in AuthorityLevel} == self.EXPECTED

    def test_count(self) -> None:
        assert len(AuthorityLevel) == 4


class TestSource:
    """Source entity creation."""

    def test_creation(self) -> None:
        now = datetime(2025, 1, 15, 12, 0, 0, tzinfo=UTC)
        verified_at = datetime(2025, 1, 10, 14, 30, 0, tzinfo=UTC)
        src = Source(
            id="src-001",
            source_type=SourceType.pubmed_study,
            title="Safety of Glycerin",
            url="https://pubmed.example.com/123",
            publication_date=date(2024, 6, 1),
            last_verified_at=verified_at,
            authority_level=AuthorityLevel.peer_reviewed,
            retrieval_method="api",
            date_retrieved=now,
        )
        assert src.id == "src-001"
        assert src.source_type is SourceType.pubmed_study
        assert src.title == "Safety of Glycerin"
        assert src.url == "https://pubmed.example.com/123"
        assert src.publication_date == date(2024, 6, 1)
        assert src.last_verified_at == verified_at
        assert src.authority_level is AuthorityLevel.peer_reviewed
        assert src.retrieval_method == "api"
        assert src.date_retrieved == now

    def test_optional_dates_none(self) -> None:
        src = Source(
            id="src-002",
            source_type=SourceType.ewg_page,
            title="EWG Page",
            url="https://ewg.example.com",
            publication_date=None,
            last_verified_at=None,
            authority_level=AuthorityLevel.industry,
            retrieval_method="scrape",
            date_retrieved=datetime(2025, 3, 1, tzinfo=UTC),
        )
        assert src.publication_date is None
        assert src.last_verified_at is None


# =========================================================================== #
# Ingredient  (+ sub-entities)
# =========================================================================== #
class TestRegulatoryStatus:
    EXPECTED = {"approved", "restricted", "banned", "not_assessed"}

    def test_all_members(self) -> None:
        assert {m.name for m in RegulatoryStatus} == self.EXPECTED


class TestEvidenceQuality:
    EXPECTED = {"extensive", "moderate", "limited", "none"}

    def test_all_members(self) -> None:
        assert {m.name for m in EvidenceQuality} == self.EXPECTED


class TestRegulatoryEntry:
    def test_creation(self) -> None:
        entry = RegulatoryEntry(
            ingredient_id="ing-001",
            jurisdiction=Jurisdiction.cosing,
            status=RegulatoryStatus.approved,
            max_concentration=1.0,
            conditions="rinse-off only",
            assessment_date=date(2023, 5, 1),
            source_id="src-001",
        )
        assert entry.ingredient_id == "ing-001"
        assert entry.jurisdiction is Jurisdiction.cosing
        assert entry.status is RegulatoryStatus.approved
        assert entry.max_concentration == 1.0
        assert entry.conditions == "rinse-off only"
        assert entry.assessment_date == date(2023, 5, 1)
        assert entry.source_id == "src-001"

    def test_optional_fields_none(self) -> None:
        entry = RegulatoryEntry(
            ingredient_id="ing-002",
            jurisdiction=Jurisdiction.fda,
            status=RegulatoryStatus.not_assessed,
            max_concentration=None,
            conditions=None,
            assessment_date=None,
            source_id="src-002",
        )
        assert entry.max_concentration is None
        assert entry.conditions is None
        assert entry.assessment_date is None


class TestSafetyThreshold:
    def test_creation(self) -> None:
        st = SafetyThreshold(
            ingredient_id="ing-001",
            product_type=ProductType.leave_on,
            safe_concentration=0.5,
            threshold_source="CIR 2023",
            threshold_date=date(2023, 1, 1),
            source_id="src-001",
        )
        assert st.ingredient_id == "ing-001"
        assert st.product_type is ProductType.leave_on
        assert st.safe_concentration == 0.5
        assert st.threshold_source == "CIR 2023"
        assert st.threshold_date == date(2023, 1, 1)
        assert st.source_id == "src-001"


class TestByproduct:
    def test_creation(self) -> None:
        bp = Byproduct(
            ingredient_id="ing-001",
            byproduct_name="1,4-Dioxane",
            byproduct_cas="123-91-1",
            formation_process="ethoxylation",
            typical_contamination_level="<10 ppm",
            safety_threshold=10.0,
            detectable_on_label=False,
            source_id="src-010",
        )
        assert bp.byproduct_name == "1,4-Dioxane"
        assert bp.byproduct_cas == "123-91-1"
        assert bp.detectable_on_label is False


class TestIngredient:
    def _make_ingredient(self, **overrides) -> Ingredient:
        defaults = dict(
            id="ing-001",
            cas_number=CASNumber("7732-18-5"),
            inci_name=INCIName("Aqua"),
            common_names=["Water"],
            chemical_formula="H2O",
            ingredient_class=IngredientClass.humectant,
            last_researched_at=datetime(2025, 1, 1, 0, 0),
            imported_at=datetime(2025, 1, 1, 0, 0),
            coverage_scope=[ResearchScope.cosing],
            regulatory_entries=[],
            safety_thresholds=[],
            byproducts=[],
            pubmed_pmids=[],
            evidence_summary="Well studied",
            evidence_quality=EvidenceQuality.extensive,
            known_concerns=[],
            known_benefits=["hydration"],
            ewg_score=1,
            ewg_score_date=date(2024, 1, 1),
            ewg_data_gaps=None,
        )
        defaults.update(overrides)
        return Ingredient(**defaults)

    def test_creation(self) -> None:
        ing = self._make_ingredient()
        assert ing.id == "ing-001"
        assert ing.cas_number == CASNumber("7732-18-5")
        assert ing.inci_name == INCIName("AQUA")
        assert ing.common_names == ["Water"]
        assert ing.chemical_formula == "H2O"
        assert ing.ingredient_class is IngredientClass.humectant
        assert ing.evidence_quality is EvidenceQuality.extensive
        assert ing.ewg_score == 1

    def test_is_stub_true_when_coverage_scope_empty(self) -> None:
        ing = self._make_ingredient(
            coverage_scope=[], last_researched_at=None, imported_at=None
        )
        assert ing.is_stub is True

    def test_is_stub_false_when_coverage_scope_nonempty(self) -> None:
        ing = self._make_ingredient(coverage_scope=[ResearchScope.cosing])
        assert ing.is_stub is False

    def test_get_threshold_for_found(self) -> None:
        threshold = SafetyThreshold(
            ingredient_id="ing-001",
            product_type=ProductType.leave_on,
            safe_concentration=0.5,
            threshold_source="CIR",
            threshold_date=None,
            source_id="src-001",
        )
        ing = self._make_ingredient(safety_thresholds=[threshold])
        result = ing.get_threshold_for(ProductType.leave_on)
        assert result is threshold

    def test_get_threshold_for_not_found(self) -> None:
        threshold = SafetyThreshold(
            ingredient_id="ing-001",
            product_type=ProductType.leave_on,
            safe_concentration=0.5,
            threshold_source="CIR",
            threshold_date=None,
            source_id="src-001",
        )
        ing = self._make_ingredient(safety_thresholds=[threshold])
        assert ing.get_threshold_for(ProductType.rinse_off) is None

    def test_get_regulatory_entry_for_found(self) -> None:
        entry = RegulatoryEntry(
            ingredient_id="ing-001",
            jurisdiction=Jurisdiction.cosing,
            status=RegulatoryStatus.approved,
            max_concentration=None,
            conditions=None,
            assessment_date=None,
            source_id="src-001",
        )
        ing = self._make_ingredient(regulatory_entries=[entry])
        result = ing.get_regulatory_entry_for(Jurisdiction.cosing)
        assert result is entry

    def test_get_regulatory_entry_for_not_found(self) -> None:
        ing = self._make_ingredient(regulatory_entries=[])
        assert ing.get_regulatory_entry_for(Jurisdiction.fda) is None

    def test_optional_cas_number_none(self) -> None:
        ing = self._make_ingredient(cas_number=None)
        assert ing.cas_number is None

    def test_optional_ingredient_class_none(self) -> None:
        ing = self._make_ingredient(ingredient_class=None)
        assert ing.ingredient_class is None


# =========================================================================== #
# Brand
# =========================================================================== #
class TestAffiliateProgram:
    def test_creation(self) -> None:
        ap = AffiliateProgram(
            program_name="Amazon Associates",
            commission_rate=5.0,
            cookie_duration=24,
            link_template="https://amzn.to/{asin}",
        )
        assert ap.program_name == "Amazon Associates"
        assert ap.commission_rate == 5.0
        assert ap.cookie_duration == 24
        assert ap.link_template == "https://amzn.to/{asin}"


class TestBrand:
    def test_creation(self) -> None:
        brand = Brand(
            id="brand-001",
            brand_name="CeraVe",
            parent_company="L'Oreal",
            transparency_score="A",
            ewg_partnership=True,
            fda_caers_event_count=5,
            affiliate_programs=[],
        )
        assert brand.id == "brand-001"
        assert brand.brand_name == "CeraVe"
        assert brand.parent_company == "L'Oreal"
        assert brand.transparency_score == "A"
        assert brand.ewg_partnership is True
        assert brand.fda_caers_event_count == 5

    def test_optional_fields_none(self) -> None:
        brand = Brand(
            id="brand-002",
            brand_name="Indie Brand",
            parent_company=None,
            transparency_score=None,
            ewg_partnership=False,
            fda_caers_event_count=None,
            affiliate_programs=[],
        )
        assert brand.parent_company is None
        assert brand.transparency_score is None
        assert brand.fda_caers_event_count is None


# =========================================================================== #
# Product
# =========================================================================== #
class TestBrandClaim:
    def test_creation(self) -> None:
        bc = BrandClaim(
            claim="Fragrance Free",
            verified=True,
            discrepancy_note=None,
        )
        assert bc.claim == "Fragrance Free"
        assert bc.verified is True
        assert bc.discrepancy_note is None


class TestProductIngredient:
    def test_creation(self) -> None:
        pi = ProductIngredient(
            product_id="prod-001",
            ingredient_id="ing-001",
            inci_position=1,
            concentration=ConcentrationRange(min_pct=0.1, max_pct=1.0),
            concentration_method=ConcentrationMethod.inci_position,
            exceeds_threshold=False,
            threshold_applied="CIR leave-on 0.5%",
        )
        assert pi.product_id == "prod-001"
        assert pi.ingredient_id == "ing-001"
        assert pi.inci_position == 1
        assert pi.concentration == ConcentrationRange(0.1, 1.0)
        assert pi.concentration_method is ConcentrationMethod.inci_position
        assert pi.exceeds_threshold is False
        assert pi.threshold_applied == "CIR leave-on 0.5%"


class TestProduct:
    def _make_product(self, **overrides) -> Product:
        defaults = dict(
            id="prod-001",
            brand_id="brand-001",
            product_name="Daily Moisturizer",
            upc_barcode="012345678901",
            category="skincare",
            subcategory="moisturizer",
            product_type=ProductType.leave_on,
            format=ProductFormat.cream,
            price=14.99,
            size="3 oz",
            price_per_oz=5.0,
            purchase_urls=[{"retailer": "Amazon", "url": "https://amzn.to/xyz"}],
            ingredients=[],
            inci_source_url="https://cerave.com/ingredients",
            inci_verified_date=date(2025, 1, 1),
            formulation_version=1,
            brand_claims=[],
        )
        defaults.update(overrides)
        return Product(**defaults)

    def test_creation(self) -> None:
        prod = self._make_product()
        assert prod.id == "prod-001"
        assert prod.brand_id == "brand-001"
        assert prod.product_name == "Daily Moisturizer"
        assert prod.product_type is ProductType.leave_on
        assert prod.format is ProductFormat.cream
        assert prod.formulation_version == 1

    def test_comparison_key(self) -> None:
        prod = self._make_product()
        key = prod.comparison_key
        assert isinstance(key, ProductComparisonKey)
        assert key.category == "skincare"
        assert key.subcategory == "moisturizer"
        assert key.product_type is ProductType.leave_on

    def test_comparison_key_no_subcategory(self) -> None:
        prod = self._make_product(subcategory=None)
        key = prod.comparison_key
        assert key.subcategory is None

    def test_optional_brand_id_none(self) -> None:
        prod = self._make_product(brand_id=None)
        assert prod.brand_id is None

    def test_optional_format_none(self) -> None:
        prod = self._make_product(format=None)
        assert prod.format is None


# =========================================================================== #
# SafetyAssessment
# =========================================================================== #
class TestAssessmentTier:
    EXPECTED = {"verified_safe", "generally_safe", "insufficient_data", "concerns_identified"}

    def test_all_tiers_exist(self) -> None:
        assert {m.name for m in AssessmentTier} == self.EXPECTED


class TestConfidenceLevel:
    EXPECTED = {"high", "moderate", "low"}

    def test_all_members(self) -> None:
        assert {m.name for m in ConfidenceLevel} == self.EXPECTED


class TestFlagType:
    EXPECTED = {
        "no_data",
        "no_threshold",
        "exceeds_threshold",
        "banned_somewhere",
        "regulatory_discrepancy",
        "limited_jurisdiction_coverage",
        "byproduct_risk",
        "contamination_process",
        "aging_data",
        "stale_data",
        "no_assessment",
        "wide_concentration_range",
        "allergen_risk",
        "stale_snapshot",
        "high_inferred_ratio",
    }

    def test_all_flag_types_exist(self) -> None:
        assert {m.name for m in FlagType} == self.EXPECTED

    def test_count(self) -> None:
        assert len(FlagType) == 15


class TestAssessmentStatus:
    EXPECTED = {"draft", "approved", "published", "archived"}

    def test_all_members(self) -> None:
        assert {m.name for m in AssessmentStatus} == self.EXPECTED


class TestPreservationAssessment:
    EXPECTED = {"adequate", "inadequate", "unknown"}

    def test_all_members(self) -> None:
        assert {m.name for m in PreservationAssessment} == self.EXPECTED


class TestIngredientFlag:
    def test_creation(self) -> None:
        flag = IngredientFlag(
            ingredient_id="ing-001",
            flag_type=FlagType.no_data,
            explanation="No safety data available",
        )
        assert flag.ingredient_id == "ing-001"
        assert flag.flag_type is FlagType.no_data
        assert flag.explanation == "No safety data available"


class TestProductFlag:
    def test_creation(self) -> None:
        flag = ProductFlag(
            flag_type=FlagType.wide_concentration_range,
            explanation="Concentration range is wide",
        )
        assert flag.flag_type is FlagType.wide_concentration_range


class TestTrustMetadata:
    def test_creation(self) -> None:
        tm = TrustMetadata(
            data_coverage_percent=85.0,
            jurisdictions_checked=4,
            jurisdictions_total=5,
            source_count=12,
            authoritative_source_count=8,
            freshness_status="current",
            assessment_scope_note="Full assessment",
        )
        assert tm.data_coverage_percent == 85.0
        assert tm.jurisdictions_checked == 4
        assert tm.jurisdictions_total == 5
        assert tm.source_count == 12
        assert tm.authoritative_source_count == 8
        assert tm.freshness_status == "current"


class TestSafetyAssessment:
    def test_creation(self) -> None:
        now = datetime(2025, 3, 1, 10, 0, 0)
        tm = TrustMetadata(
            data_coverage_percent=90.0,
            jurisdictions_checked=5,
            jurisdictions_total=5,
            source_count=20,
            authoritative_source_count=15,
            freshness_status="current",
            assessment_scope_note="Full coverage",
        )
        assessment = SafetyAssessment(
            id="assess-001",
            product_id="prod-001",
            assessment_date=now,
            algorithm_version="1.0.0",
            composite_tier=AssessmentTier.verified_safe,
            confidence_level=ConfidenceLevel.high,
            trust_metadata=tm,
            ingredient_flags=[],
            product_flags=[],
            preservation_assessment=PreservationAssessment.adequate,
            editorial_notes="All clear",
            status=AssessmentStatus.published,
            source_ids=["src-001", "src-002"],
        )
        assert assessment.id == "assess-001"
        assert assessment.product_id == "prod-001"
        assert assessment.composite_tier is AssessmentTier.verified_safe
        assert assessment.confidence_level is ConfidenceLevel.high
        assert assessment.trust_metadata is tm
        assert assessment.preservation_assessment is PreservationAssessment.adequate
        assert assessment.status is AssessmentStatus.published
        assert assessment.source_ids == ["src-001", "src-002"]

    def test_defaults(self) -> None:
        tm = TrustMetadata(
            data_coverage_percent=50.0,
            jurisdictions_checked=2,
            jurisdictions_total=5,
            source_count=5,
            authoritative_source_count=None,
            freshness_status="stale",
            assessment_scope_note="Partial",
        )
        assessment = SafetyAssessment(
            id="assess-002",
            product_id="prod-002",
            assessment_date=datetime(2025, 4, 1),
            algorithm_version="1.0.0",
            composite_tier=AssessmentTier.insufficient_data,
            confidence_level=ConfidenceLevel.low,
            trust_metadata=tm,
            ingredient_flags=[],
            product_flags=[],
            source_ids=[],
        )
        assert assessment.preservation_assessment is PreservationAssessment.unknown
        assert assessment.editorial_notes is None
        assert assessment.status is AssessmentStatus.draft


# =========================================================================== #
# Content
# =========================================================================== #
class TestContentType:
    EXPECTED = {
        "ingredient_deep_dive",
        "product_roundup",
        "brand_audit",
        "methodology",
        "glossary",
    }

    def test_all_members(self) -> None:
        assert {m.name for m in ContentType} == self.EXPECTED

    def test_count(self) -> None:
        assert len(ContentType) == 5


class TestFreshnessStatus:
    EXPECTED = {"current", "stale_data_detected", "needs_review"}

    def test_all_members(self) -> None:
        assert {m.name for m in FreshnessStatus} == self.EXPECTED


class TestContent:
    def test_creation(self) -> None:
        content = Content(
            id="content-001",
            content_type=ContentType.ingredient_deep_dive,
            title="Is Glycerin Safe?",
            slug="is-glycerin-safe",
            publish_date=date(2025, 2, 1),
            last_updated=date(2025, 3, 1),
            referenced_ingredient_ids=["ing-001"],
            referenced_product_ids=["prod-001"],
            referenced_brand_ids=["brand-001"],
            data_freshness_status=FreshnessStatus.current,
            affiliate_links_present=True,
            ftc_disclosure_included=True,
        )
        assert content.id == "content-001"
        assert content.content_type is ContentType.ingredient_deep_dive
        assert content.title == "Is Glycerin Safe?"
        assert content.slug == "is-glycerin-safe"
        assert content.affiliate_links_present is True
        assert content.ftc_disclosure_included is True

    def test_defaults(self) -> None:
        content = Content(
            id="content-002",
            content_type=ContentType.glossary,
            title="Glossary",
            slug="glossary",
            publish_date=None,
            last_updated=None,
            referenced_ingredient_ids=[],
            referenced_product_ids=[],
            referenced_brand_ids=[],
        )
        assert content.data_freshness_status is FreshnessStatus.current
        assert content.affiliate_links_present is False
        assert content.ftc_disclosure_included is False


class TestIngredientStubSemantics:
    """Stub = empty coverage_scope. Covers both new fields and is_stub rewrite."""

    def test_ingredient_with_empty_coverage_is_stub(self) -> None:
        from datetime import UTC, datetime

        from thedose.domain.ingredients.entities import Ingredient
        from thedose.domain.ingredients.value_objects import INCIName

        ing = Ingredient(
            id="ing-stub",
            cas_number=None,
            inci_name=INCIName("NEW INGREDIENT"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )

        assert ing.is_stub is True

    def test_ingredient_with_nonempty_coverage_is_not_stub(self) -> None:
        from datetime import UTC, datetime

        from thedose.domain.ingredients.entities import Ingredient
        from thedose.domain.ingredients.value_objects import (
            INCIName,
            ResearchScope,
        )

        ing = Ingredient(
            id="ing-real",
            cas_number=None,
            inci_name=INCIName("GLYCERIN"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=datetime(2026, 1, 1, tzinfo=UTC),
            imported_at=datetime(2026, 4, 9, tzinfo=UTC),
            coverage_scope=[ResearchScope.cosing, ResearchScope.cir],
        )

        assert ing.is_stub is False
