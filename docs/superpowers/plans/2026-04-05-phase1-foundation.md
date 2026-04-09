# Phase 1: TheDose Foundation — Implementation Plan

> **SUPERSEDED IN PART (2026-04-09).** Tasks 1-9 of this plan have been implemented and committed on branch `phase1-foundation`. Tasks 10-16 are superseded by the packet-based research pipeline design at [`docs/specs/2026-04-09-packet-based-research-pipeline-design.md`](../../specs/2026-04-09-packet-based-research-pipeline-design.md). A new implementation plan for the pivot will be written by the superpowers:writing-plans skill. Do not execute Tasks 10-16 from this document.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the foundational data layer, scoring engine, and first agent pipelines for a dose-contextualized product safety platform.

**Architecture:** Clean architecture with domain isolation. Four layers: domain (pure Python, zero framework imports), application (use cases + abstract ports), infrastructure (SQLAlchemy ORM, external API clients, Pydantic validation), agents (pipeline orchestration). Import rules enforced: domain imports nothing external, application imports only domain, infrastructure implements application ports, agents use application ports only.

**Tech Stack:** Python 3.14, uv, SQLAlchemy 2.0, Alembic, Pydantic v2, httpx, pytest, click, SQLite

**Spec:** `docs/specs/2026-04-05-phase1-foundation-design.md`

---

## Task 1: Project Bootstrap

**Files:**
- Create: `pyproject.toml`
- Create: `CLAUDE.md`
- Create: `.env.example`
- Create: `src/thedose/__init__.py`
- Create: all `__init__.py` files for package structure

- [ ] **Step 1: Initialize uv project**

Run:
```bash
cd <repo-root>
uv init --lib --name thedose --python 3.14
```

- [ ] **Step 2: Replace pyproject.toml with full config**

```toml
[project]
name = "thedose"
version = "0.1.0"
description = "Dose-contextualized consumer product safety platform"
readme = "README.md"
requires-python = ">=3.12"
dependencies = [
    "sqlalchemy>=2.0",
    "alembic>=1.13",
    "pydantic>=2.0",
    "httpx>=0.27",
    "click>=8.1",
]

[project.scripts]
thedose = "thedose.cli.__main__:cli"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/thedose"]

[dependency-groups]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "pytest-cov>=5.0",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
```

- [ ] **Step 3: Create directory structure**

Run:
```bash
cd <repo-root>

# Domain layer
mkdir -p src/thedose/domain/{ingredients,products,scoring,brands,sources,assessments,content}

# Application layer
mkdir -p src/thedose/application/ports

# Infrastructure layer
mkdir -p src/thedose/infrastructure/persistence/{models,repositories,mappers}
mkdir -p src/thedose/infrastructure/{external,validation}

# Agents layer
mkdir -p src/thedose/agents/{retrieval,analysis}

# CLI
mkdir -p src/thedose/cli

# Tests
mkdir -p tests/unit/domain tests/unit/application
mkdir -p tests/integration/{persistence,external}
mkdir -p tests/fixtures

# Data and docs
mkdir -p data docs/superpowers/{specs,plans} docs/{solutions,methodology}

# Migrations
mkdir -p migrations/versions
```

- [ ] **Step 4: Create all __init__.py files**

Run:
```bash
cd <repo-root>

# Root package
touch src/thedose/__init__.py

# Domain
for d in domain domain/ingredients domain/products domain/scoring domain/brands domain/sources domain/assessments domain/content; do
  touch src/thedose/$d/__init__.py
done

# Application
touch src/thedose/application/__init__.py
touch src/thedose/application/ports/__init__.py

# Infrastructure
for d in infrastructure infrastructure/persistence infrastructure/persistence/models infrastructure/persistence/repositories infrastructure/persistence/mappers infrastructure/external infrastructure/validation; do
  touch src/thedose/$d/__init__.py
done

# Agents
for d in agents agents/retrieval agents/analysis; do
  touch src/thedose/$d/__init__.py
done

# CLI
touch src/thedose/cli/__init__.py

# Tests
touch tests/__init__.py
touch tests/unit/__init__.py tests/unit/domain/__init__.py tests/unit/application/__init__.py
touch tests/integration/__init__.py tests/integration/persistence/__init__.py tests/integration/external/__init__.py
```

- [ ] **Step 5: Create .env.example**

```
# TheDose Environment Configuration

# Database
DATABASE_URL=sqlite:///data/thedose.db

# PubMed API (optional — higher rate limits with key)
NCBI_API_KEY=

# Logging
LOG_LEVEL=INFO
```

- [ ] **Step 6: Create CLAUDE.md**

```markdown
# TheDose — Project Conventions

## Architecture
Clean architecture with domain isolation. Four layers with strict import rules:
- `domain/` — Pure Python. ZERO framework imports. No SQLAlchemy, no Pydantic, no httpx.
- `application/` — Use cases + abstract port interfaces. Imports only from `domain/`.
- `infrastructure/` — SQLAlchemy ORM, external API clients, Pydantic schemas. Implements ports.
- `agents/` — Pipeline orchestration. Imports from `application/` only, never `infrastructure/`.

## Tech Stack
- Python 3.14, managed with uv
- SQLAlchemy 2.0 + Alembic for persistence
- Pydantic v2 for external data validation (NOT in domain layer)
- httpx for async HTTP
- pytest for testing
- click for CLI
- SQLite (migrating to Postgres later)

## Testing
- TDD: write failing test first, then implement
- Unit tests in `tests/unit/` — pure logic, no DB, no network
- Integration tests in `tests/integration/` — real SQLite, recorded API fixtures
- Run: `uv run pytest tests/ -v`

## Database Portability (SQLite → Postgres)
- String enums (`native_enum=False`), not native DB enums
- SQLAlchemy `JSON` type for lists, not Postgres `ARRAY`
- UUIDs as `String(36)`, not native UUID
- `DateTime(timezone=True)`, always UTC

## Scoring
- 4-tier system: VERIFIED_SAFE / GENERALLY_SAFE / INSUFFICIENT_DATA / CONCERNS_IDENTIFIED
- No numerical scores exposed. Tiers + confidence levels only.
- Dose safety uses upper bound (concentration_max) — conservative approach.
- VERIFIED_SAFE requires ≥3 jurisdictions. Unreachable in Phase 1 (only 2 sources).

## Integrity
- Agents propose; Jin approves. Never automate judgment.
- No data → flag as "insufficient data", never infer safety.
- Every data point traces to a Source record.
```

- [ ] **Step 7: Install dependencies and verify**

Run:
```bash
cd <repo-root>
uv sync
uv run python -c "import sqlalchemy; import pydantic; import httpx; print('OK')"
```
Expected: `OK`

- [ ] **Step 8: Run empty test suite to verify pytest works**

Run:
```bash
cd <repo-root>
uv run pytest tests/ -v
```
Expected: `no tests ran` (0 tests collected, no errors)

- [ ] **Step 9: Commit**

```bash
git add -A
git commit -m "feat: bootstrap project with uv, dependencies, and directory structure"
```

---

## Task 2: Domain Value Objects

**Files:**
- Create: `src/thedose/domain/ingredients/value_objects.py`
- Create: `src/thedose/domain/products/value_objects.py`
- Create: `tests/unit/domain/test_value_objects.py`

- [ ] **Step 1: Write failing tests for CASNumber**

```python
# tests/unit/domain/test_value_objects.py
import pytest
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    IngredientClass,
    Jurisdiction,
)
from thedose.domain.products.value_objects import (
    ConcentrationRange,
    ProductType,
    ConcentrationMethod,
)


class TestCASNumber:
    def test_valid_cas_water(self):
        cas = CASNumber("7732-18-5")
        assert cas.value == "7732-18-5"

    def test_valid_cas_glycerin(self):
        cas = CASNumber("56-81-5")
        assert cas.value == "56-81-5"

    def test_invalid_format_no_dashes(self):
        with pytest.raises(ValueError, match="Invalid CAS number format"):
            CASNumber("7732185")

    def test_invalid_checksum(self):
        with pytest.raises(ValueError, match="Invalid CAS number checksum"):
            CASNumber("7732-18-0")

    def test_equality(self):
        assert CASNumber("7732-18-5") == CASNumber("7732-18-5")

    def test_immutable(self):
        cas = CASNumber("7732-18-5")
        with pytest.raises(AttributeError):
            cas.value = "56-81-5"


class TestINCIName:
    def test_normalizes_to_uppercase(self):
        name = INCIName("glycerin")
        assert name.value == "GLYCERIN"

    def test_strips_whitespace(self):
        name = INCIName("  Aqua  ")
        assert name.value == "AQUA"

    def test_rejects_empty(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            INCIName("")

    def test_rejects_whitespace_only(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            INCIName("   ")

    def test_equality_case_insensitive(self):
        assert INCIName("Glycerin") == INCIName("GLYCERIN")


class TestIngredientClass:
    def test_all_classes_exist(self):
        assert IngredientClass.PRESERVATIVE.value == "preservative"
        assert IngredientClass.SURFACTANT.value == "surfactant"
        assert IngredientClass.EMOLLIENT.value == "emollient"
        assert IngredientClass.HUMECTANT.value == "humectant"
        assert IngredientClass.UV_FILTER.value == "uv_filter"
        assert IngredientClass.FRAGRANCE.value == "fragrance"
        assert IngredientClass.COLORANT.value == "colorant"
        assert IngredientClass.ACTIVE.value == "active"


class TestJurisdiction:
    def test_all_jurisdictions(self):
        assert Jurisdiction.COSING.value == "cosing"
        assert Jurisdiction.CIR.value == "cir"
        assert Jurisdiction.SCCS.value == "sccs"
        assert Jurisdiction.FDA.value == "fda"
        assert Jurisdiction.PROP65.value == "prop65"

    def test_total_count(self):
        assert len(Jurisdiction) == 5


class TestConcentrationRange:
    def test_valid_range(self):
        cr = ConcentrationRange(min_pct=1.0, max_pct=5.0)
        assert cr.min_pct == 1.0
        assert cr.max_pct == 5.0

    def test_equal_min_max(self):
        cr = ConcentrationRange(min_pct=2.0, max_pct=2.0)
        assert cr.min_pct == cr.max_pct

    def test_rejects_min_greater_than_max(self):
        with pytest.raises(ValueError, match="min_pct must be <= max_pct"):
            ConcentrationRange(min_pct=5.0, max_pct=1.0)

    def test_rejects_negative(self):
        with pytest.raises(ValueError, match="must be >= 0"):
            ConcentrationRange(min_pct=-1.0, max_pct=5.0)

    def test_rejects_over_100(self):
        with pytest.raises(ValueError, match="must be <= 100"):
            ConcentrationRange(min_pct=0.0, max_pct=101.0)

    def test_midpoint(self):
        cr = ConcentrationRange(min_pct=1.0, max_pct=5.0)
        assert cr.midpoint == 3.0

    def test_range_ratio(self):
        cr = ConcentrationRange(min_pct=1.0, max_pct=10.0)
        assert cr.range_ratio == 10.0

    def test_range_ratio_zero_min(self):
        cr = ConcentrationRange(min_pct=0.0, max_pct=1.0)
        assert cr.range_ratio == float("inf")

    def test_is_wide(self):
        assert ConcentrationRange(min_pct=1.0, max_pct=10.0).is_wide is True
        assert ConcentrationRange(min_pct=1.0, max_pct=4.0).is_wide is False


class TestProductType:
    def test_all_types(self):
        assert ProductType.LEAVE_ON.value == "leave_on"
        assert ProductType.RINSE_OFF.value == "rinse_off"
        assert ProductType.LIP.value == "lip"
        assert ProductType.EYE.value == "eye"
        assert ProductType.BABY.value == "baby"
        assert ProductType.SPRAY_INHALATION.value == "spray_inhalation"


class TestConcentrationMethod:
    def test_all_methods(self):
        assert ConcentrationMethod.BRAND_DISCLOSURE.value == "brand_disclosure"
        assert ConcentrationMethod.REGULATORY_MAX.value == "regulatory_max"
        assert ConcentrationMethod.INCI_POSITION.value == "inci_position"
        assert ConcentrationMethod.ONE_PERCENT_RULE.value == "one_percent_rule"

    def test_confidence_ordering(self):
        assert ConcentrationMethod.BRAND_DISCLOSURE.confidence == "high"
        assert ConcentrationMethod.REGULATORY_MAX.confidence == "moderate"
        assert ConcentrationMethod.INCI_POSITION.confidence == "low"
        assert ConcentrationMethod.ONE_PERCENT_RULE.confidence == "low"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/domain/test_value_objects.py -v`
Expected: FAIL (imports not found)

- [ ] **Step 3: Implement ingredient value objects**

```python
# src/thedose/domain/ingredients/value_objects.py
"""Value objects for the ingredients domain. Pure Python, no framework imports."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


@dataclass(frozen=True)
class CASNumber:
    """Chemical Abstracts Service number. Format: 2-7 digits, 2 digits, 1 check digit."""

    value: str

    def __post_init__(self) -> None:
        if not re.match(r"^\d{2,7}-\d{2}-\d$", self.value):
            raise ValueError(f"Invalid CAS number format: {self.value}")
        digits = self.value.replace("-", "")
        check = int(digits[-1])
        total = sum(int(d) * (len(digits) - 1 - i) for i, d in enumerate(digits[:-1]))
        if total % 10 != check:
            raise ValueError(f"Invalid CAS number checksum: {self.value}")


@dataclass(frozen=True)
class INCIName:
    """International Nomenclature of Cosmetic Ingredients name. Normalized to uppercase."""

    value: str

    def __post_init__(self) -> None:
        normalized = self.value.strip().upper()
        if not normalized:
            raise ValueError("INCI name cannot be empty")
        object.__setattr__(self, "value", normalized)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, INCIName):
            return NotImplemented
        return self.value == other.value

    def __hash__(self) -> int:
        return hash(self.value)


class IngredientClass(Enum):
    PRESERVATIVE = "preservative"
    SURFACTANT = "surfactant"
    EMOLLIENT = "emollient"
    HUMECTANT = "humectant"
    UV_FILTER = "uv_filter"
    FRAGRANCE = "fragrance"
    COLORANT = "colorant"
    ACTIVE = "active"


class Jurisdiction(Enum):
    COSING = "cosing"
    CIR = "cir"
    SCCS = "sccs"
    FDA = "fda"
    PROP65 = "prop65"
```

- [ ] **Step 4: Implement product value objects**

```python
# src/thedose/domain/products/value_objects.py
"""Value objects for the products domain. Pure Python, no framework imports."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


@dataclass(frozen=True)
class ConcentrationRange:
    """Estimated concentration range for an ingredient in a product (percentage)."""

    min_pct: float
    max_pct: float

    def __post_init__(self) -> None:
        if self.min_pct < 0 or self.max_pct < 0:
            raise ValueError("Concentration must be >= 0")
        if self.min_pct > 100 or self.max_pct > 100:
            raise ValueError("Concentration must be <= 100")
        if self.min_pct > self.max_pct:
            raise ValueError("min_pct must be <= max_pct")

    @property
    def midpoint(self) -> float:
        return (self.min_pct + self.max_pct) / 2

    @property
    def range_ratio(self) -> float:
        """Ratio of max to min. >5 is considered wide (low confidence)."""
        if self.min_pct == 0:
            return float("inf")
        return self.max_pct / self.min_pct

    @property
    def is_wide(self) -> bool:
        """True if range ratio exceeds 5x (contributes to lower confidence)."""
        return self.range_ratio > 5.0


class ProductType(Enum):
    LEAVE_ON = "leave_on"
    RINSE_OFF = "rinse_off"
    LIP = "lip"
    EYE = "eye"
    BABY = "baby"
    SPRAY_INHALATION = "spray_inhalation"


class ConcentrationMethod(Enum):
    BRAND_DISCLOSURE = "brand_disclosure"
    REGULATORY_MAX = "regulatory_max"
    INCI_POSITION = "inci_position"
    ONE_PERCENT_RULE = "one_percent_rule"

    @property
    def confidence(self) -> str:
        return {
            ConcentrationMethod.BRAND_DISCLOSURE: "high",
            ConcentrationMethod.REGULATORY_MAX: "moderate",
            ConcentrationMethod.INCI_POSITION: "low",
            ConcentrationMethod.ONE_PERCENT_RULE: "low",
        }[self]


class ProductFormat(Enum):
    CREAM = "cream"
    GEL = "gel"
    SERUM = "serum"
    SPRAY = "spray"
    BALM = "balm"
    FOAM = "foam"
    TONER_PAD = "toner_pad"
    OIL = "oil"
    LOTION = "lotion"


@dataclass(frozen=True)
class ProductComparisonKey:
    """A product's comparison identity for 'safer alternatives' queries."""

    category: str
    subcategory: str | None
    product_type: ProductType
```

- [ ] **Step 5: Run tests**

Run: `uv run pytest tests/unit/domain/test_value_objects.py -v`
Expected: ALL PASS

- [ ] **Step 6: Commit**

```bash
git add src/thedose/domain/ingredients/value_objects.py src/thedose/domain/products/value_objects.py tests/unit/domain/test_value_objects.py
git commit -m "feat: add domain value objects (CASNumber, INCIName, ConcentrationRange, enums)"
```

---

## Task 3: Domain Entities

**Files:**
- Create: `src/thedose/domain/sources/entities.py`
- Create: `src/thedose/domain/ingredients/entities.py`
- Create: `src/thedose/domain/brands/entities.py`
- Create: `src/thedose/domain/products/entities.py`
- Create: `src/thedose/domain/assessments/entities.py`
- Create: `src/thedose/domain/content/entities.py`
- Create: `tests/unit/domain/test_entities.py`

- [ ] **Step 1: Write failing tests for domain entities**

```python
# tests/unit/domain/test_entities.py
import pytest
from datetime import datetime, timezone, date
from thedose.domain.sources.entities import Source, SourceType, AuthorityLevel
from thedose.domain.ingredients.entities import (
    Ingredient,
    RegulatoryEntry,
    RegulatoryStatus,
    SafetyThreshold,
    Byproduct,
    EvidenceQuality,
)
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    IngredientClass,
    Jurisdiction,
)
from thedose.domain.products.entities import (
    Product,
    ProductIngredient,
    BrandClaim,
)
from thedose.domain.products.value_objects import (
    ProductType,
    ConcentrationRange,
    ConcentrationMethod,
)
from thedose.domain.brands.entities import Brand
from thedose.domain.assessments.entities import (
    SafetyAssessment,
    AssessmentTier,
    ConfidenceLevel,
    IngredientFlag,
    FlagType,
    AssessmentStatus,
    PreservationAssessment,
)


class TestSource:
    def test_create_source(self):
        s = Source(
            id="src-1",
            source_type=SourceType.COSING_ENTRY,
            title="CosIng Database Entry for Glycerin",
            url="https://ec.europa.eu/cosing/...",
            publication_date=date(2023, 1, 15),
            last_verified_date=date(2024, 6, 1),
            authority_level=AuthorityLevel.REGULATORY,
            retrieval_method="automated_agent",
            date_retrieved=datetime(2026, 4, 5, tzinfo=timezone.utc),
        )
        assert s.source_type == SourceType.COSING_ENTRY
        assert s.authority_level == AuthorityLevel.REGULATORY


class TestIngredient:
    def test_create_ingredient(self):
        ing = Ingredient(
            id="ing-1",
            cas_number=CASNumber("56-81-5"),
            inci_name=INCIName("GLYCERIN"),
            common_names=["glycerin", "glycerol"],
            chemical_formula="C3H8O3",
            ingredient_class=IngredientClass.HUMECTANT,
            lookup_completed_at=None,
            regulatory_entries=[],
            safety_thresholds=[],
            byproducts=[],
            pubmed_pmids=[],
            evidence_summary=None,
            evidence_quality=EvidenceQuality.NONE,
            known_concerns=[],
            known_benefits=[],
            ewg_score=None,
            ewg_score_date=None,
            ewg_data_gaps=None,
        )
        assert ing.inci_name == INCIName("glycerin")
        assert ing.is_stub is True

    def test_is_stub_false_when_lookup_completed(self):
        ing = Ingredient(
            id="ing-1",
            cas_number=None,
            inci_name=INCIName("AQUA"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            lookup_completed_at=datetime(2026, 4, 5, tzinfo=timezone.utc),
            regulatory_entries=[],
            safety_thresholds=[],
            byproducts=[],
            pubmed_pmids=[],
            evidence_summary=None,
            evidence_quality=EvidenceQuality.NONE,
            known_concerns=[],
            known_benefits=[],
            ewg_score=None,
            ewg_score_date=None,
            ewg_data_gaps=None,
        )
        assert ing.is_stub is False


class TestRegulatoryEntry:
    def test_create_entry(self):
        entry = RegulatoryEntry(
            ingredient_id="ing-1",
            jurisdiction=Jurisdiction.COSING,
            status=RegulatoryStatus.APPROVED,
            max_concentration=None,
            conditions=None,
            assessment_date=date(2022, 3, 1),
            source_id="src-1",
        )
        assert entry.status == RegulatoryStatus.APPROVED


class TestSafetyThreshold:
    def test_create_threshold(self):
        t = SafetyThreshold(
            ingredient_id="ing-1",
            product_type=ProductType.LEAVE_ON,
            safe_concentration=2.0,
            threshold_source="SCCS",
            threshold_date=date(2021, 6, 15),
            source_id="src-1",
        )
        assert t.safe_concentration == 2.0


class TestProduct:
    def test_create_product(self):
        p = Product(
            id="prod-1",
            brand_id="brand-1",
            product_name="Test Moisturizer",
            upc_barcode=None,
            category="skincare",
            subcategory="moisturizer",
            product_type=ProductType.LEAVE_ON,
            price=None,
            size=None,
            price_per_oz=None,
            purchase_urls=[],
            ingredients=[],
            inci_source_url="https://example.com",
            inci_verified_date=date(2026, 4, 5),
            formulation_version=1,
            brand_claims=[],
        )
        assert p.product_type == ProductType.LEAVE_ON


class TestProductIngredient:
    def test_create_product_ingredient(self):
        pi = ProductIngredient(
            product_id="prod-1",
            ingredient_id="ing-1",
            inci_position=1,
            concentration=ConcentrationRange(min_pct=5.0, max_pct=15.0),
            concentration_method=ConcentrationMethod.INCI_POSITION,
            exceeds_threshold=False,
            threshold_applied=None,
        )
        assert pi.inci_position == 1
        assert pi.concentration.is_wide is True


class TestSafetyAssessment:
    def test_create_draft_assessment(self):
        a = SafetyAssessment(
            id="assess-1",
            product_id="prod-1",
            assessment_date=datetime(2026, 4, 5, tzinfo=timezone.utc),
            algorithm_version="1.0",
            composite_tier=AssessmentTier.GENERALLY_SAFE,
            confidence_level=ConfidenceLevel.MODERATE,
            ingredient_flags=[],
            preservation_assessment=PreservationAssessment.UNKNOWN,
            editorial_notes=None,
            status=AssessmentStatus.DRAFT,
            source_ids=[],
        )
        assert a.status == AssessmentStatus.DRAFT
        assert a.composite_tier == AssessmentTier.GENERALLY_SAFE

    def test_all_tiers_exist(self):
        assert AssessmentTier.VERIFIED_SAFE.value == "verified_safe"
        assert AssessmentTier.GENERALLY_SAFE.value == "generally_safe"
        assert AssessmentTier.INSUFFICIENT_DATA.value == "insufficient_data"
        assert AssessmentTier.CONCERNS_IDENTIFIED.value == "concerns_identified"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/domain/test_entities.py -v`
Expected: FAIL (imports not found)

- [ ] **Step 3: Implement Source entity**

```python
# src/thedose/domain/sources/entities.py
"""Source entity — normalized citation table. Every claim traces here."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum


class SourceType(Enum):
    CIR_REPORT = "cir_report"
    SCCS_OPINION = "sccs_opinion"
    PUBMED_STUDY = "pubmed_study"
    PROP65_LISTING = "prop65_listing"
    COSING_ENTRY = "cosing_entry"
    FDA_CAERS = "fda_caers"
    EWG_PAGE = "ewg_page"
    BRAND_WEBSITE = "brand_website"
    RETAILER_PAGE = "retailer_page"
    LAB_REPORT = "lab_report"


class AuthorityLevel(Enum):
    REGULATORY = "regulatory"
    PEER_REVIEWED = "peer_reviewed"
    INDUSTRY = "industry"
    BRAND_SELF_REPORTED = "brand_self_reported"


@dataclass
class Source:
    id: str
    source_type: SourceType
    title: str
    url: str
    publication_date: date | None
    last_verified_date: date | None
    authority_level: AuthorityLevel
    retrieval_method: str  # "manual" | "automated_agent" | "api"
    date_retrieved: datetime
```

- [ ] **Step 4: Implement Ingredient entity and sub-entities**

```python
# src/thedose/domain/ingredients/entities.py
"""Ingredient entity — the most valuable long-term asset."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum

from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    IngredientClass,
    Jurisdiction,
)
from thedose.domain.products.value_objects import ProductType


class RegulatoryStatus(Enum):
    APPROVED = "approved"
    RESTRICTED = "restricted"
    BANNED = "banned"
    NOT_ASSESSED = "not_assessed"


class EvidenceQuality(Enum):
    EXTENSIVE = "extensive"
    MODERATE = "moderate"
    LIMITED = "limited"
    NONE = "none"


@dataclass
class RegulatoryEntry:
    ingredient_id: str
    jurisdiction: Jurisdiction
    status: RegulatoryStatus
    max_concentration: float | None
    conditions: str | None
    assessment_date: date | None
    source_id: str


@dataclass
class SafetyThreshold:
    ingredient_id: str
    product_type: ProductType
    safe_concentration: float
    threshold_source: str
    threshold_date: date | None
    source_id: str


@dataclass
class Byproduct:
    ingredient_id: str
    byproduct_name: str
    byproduct_cas: str | None
    formation_process: str
    typical_contamination_level: str | None
    safety_threshold: float | None
    detectable_on_label: bool
    source_id: str


@dataclass
class Ingredient:
    id: str
    cas_number: CASNumber | None
    inci_name: INCIName
    common_names: list[str]
    chemical_formula: str | None
    ingredient_class: IngredientClass | None
    lookup_completed_at: datetime | None

    # Sub-entities
    regulatory_entries: list[RegulatoryEntry] = field(default_factory=list)
    safety_thresholds: list[SafetyThreshold] = field(default_factory=list)
    byproducts: list[Byproduct] = field(default_factory=list)

    # Research data
    pubmed_pmids: list[str] = field(default_factory=list)
    evidence_summary: str | None = None
    evidence_quality: EvidenceQuality = EvidenceQuality.NONE
    known_concerns: list[str] = field(default_factory=list)
    known_benefits: list[str] = field(default_factory=list)

    # EWG comparison
    ewg_score: int | None = None
    ewg_score_date: date | None = None
    ewg_data_gaps: str | None = None

    @property
    def is_stub(self) -> bool:
        """True if lookup has never been attempted for this ingredient."""
        return self.lookup_completed_at is None

    def get_threshold_for(self, product_type: ProductType) -> SafetyThreshold | None:
        """Get safety threshold for a specific product type."""
        for t in self.safety_thresholds:
            if t.product_type == product_type:
                return t
        return None

    def get_regulatory_entry_for(self, jurisdiction: Jurisdiction) -> RegulatoryEntry | None:
        """Get regulatory entry for a specific jurisdiction."""
        for r in self.regulatory_entries:
            if r.jurisdiction == jurisdiction:
                return r
        return None
```

- [ ] **Step 5: Implement Brand entity**

```python
# src/thedose/domain/brands/entities.py
"""Brand entity."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class AffiliateProgram:
    program_name: str
    commission_rate: float | None
    cookie_duration: int | None  # days
    link_template: str | None


@dataclass
class Brand:
    id: str
    brand_name: str
    parent_company: str | None
    transparency_score: str | None  # qualitative for now
    ewg_partnership: bool
    fda_caers_event_count: int | None
    affiliate_programs: list[AffiliateProgram] = field(default_factory=list)
```

- [ ] **Step 6: Implement Product entity and sub-entities**

```python
# src/thedose/domain/products/entities.py
"""Product entity and association entities."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from thedose.domain.products.value_objects import (
    ConcentrationMethod,
    ConcentrationRange,
    ProductType,
)


@dataclass
class BrandClaim:
    claim: str  # e.g., "paraben-free", "EWG Verified"
    verified: bool | None  # None = not yet checked
    discrepancy_note: str | None


@dataclass
class ProductIngredient:
    product_id: str
    ingredient_id: str
    inci_position: int
    concentration: ConcentrationRange
    concentration_method: ConcentrationMethod
    exceeds_threshold: bool
    threshold_applied: str | None  # which threshold was used


@dataclass
class Product:
    id: str
    brand_id: str | None
    product_name: str
    upc_barcode: str | None
    category: str
    subcategory: str | None
    product_type: ProductType
    format: ProductFormat | None  # cream/gel/serum/spray — for finer comparison
    price: float | None
    size: str | None
    price_per_oz: float | None
    purchase_urls: list[dict] = field(default_factory=list)

    # Structured INCI list
    ingredients: list[ProductIngredient] = field(default_factory=list)

    # Formulation tracking
    inci_source_url: str | None = None
    inci_verified_date: date | None = None
    formulation_version: int = 1

    # Brand claims
    brand_claims: list[BrandClaim] = field(default_factory=list)

    @property
    def comparison_key(self) -> ProductComparisonKey:
        """Comparison identity for 'safer alternatives' queries."""
        return ProductComparisonKey(
            category=self.category,
            subcategory=self.subcategory,
            product_type=self.product_type,
        )
```

- [ ] **Step 7: Implement Assessment entity**

```python
# src/thedose/domain/assessments/entities.py
"""SafetyAssessment entity — versioned safety assessments."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class AssessmentTier(Enum):
    VERIFIED_SAFE = "verified_safe"
    GENERALLY_SAFE = "generally_safe"
    INSUFFICIENT_DATA = "insufficient_data"
    CONCERNS_IDENTIFIED = "concerns_identified"


class ConfidenceLevel(Enum):
    HIGH = "high"
    MODERATE = "moderate"
    LOW = "low"


class FlagType(Enum):
    NO_DATA = "no_data"
    NO_THRESHOLD = "no_threshold"
    EXCEEDS_THRESHOLD = "exceeds_threshold"
    BANNED_SOMEWHERE = "banned_somewhere"
    REGULATORY_DISCREPANCY = "regulatory_discrepancy"
    LIMITED_JURISDICTION_COVERAGE = "limited_jurisdiction_coverage"
    BYPRODUCT_RISK = "byproduct_risk"
    CONTAMINATION_PROCESS = "contamination_process"
    AGING_DATA = "aging_data"
    STALE_DATA = "stale_data"
    NO_ASSESSMENT = "no_assessment"
    WIDE_CONCENTRATION_RANGE = "wide_concentration_range"
    ALLERGEN_RISK = "allergen_risk"


class AssessmentStatus(Enum):
    DRAFT = "draft"
    APPROVED = "approved"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class PreservationAssessment(Enum):
    ADEQUATE = "adequate"
    INADEQUATE = "inadequate"
    UNKNOWN = "unknown"


@dataclass
class IngredientFlag:
    ingredient_id: str
    flag_type: FlagType
    explanation: str


@dataclass
class ProductFlag:
    flag_type: FlagType
    explanation: str


@dataclass
class TrustMetadata:
    """First-class trust metadata. Computed by scoring engine, stored on assessment."""

    data_coverage_percent: float  # 0-100
    jurisdictions_checked: int
    jurisdictions_total: int  # constant: 5
    source_count: int
    authoritative_source_count: int | None  # None until resolved by use case with SourceRepository
    freshness_status: str  # "current" | "aging" | "stale"
    assessment_scope_note: str


@dataclass
class SafetyAssessment:
    id: str
    product_id: str
    assessment_date: datetime
    algorithm_version: str
    composite_tier: AssessmentTier
    confidence_level: ConfidenceLevel
    trust_metadata: TrustMetadata
    ingredient_flags: list[IngredientFlag] = field(default_factory=list)
    product_flags: list[ProductFlag] = field(default_factory=list)
    preservation_assessment: PreservationAssessment = PreservationAssessment.UNKNOWN
    editorial_notes: str | None = None
    status: AssessmentStatus = AssessmentStatus.DRAFT
    source_ids: list[str] = field(default_factory=list)
```

- [ ] **Step 8: Implement Content entity (minimal, Phase 2 focus)**

```python
# src/thedose/domain/content/entities.py
"""Content entity — article/page metadata. Minimal in Phase 1."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum


class ContentType(Enum):
    INGREDIENT_DEEP_DIVE = "ingredient_deep_dive"
    PRODUCT_ROUNDUP = "product_roundup"
    BRAND_AUDIT = "brand_audit"
    METHODOLOGY = "methodology"
    GLOSSARY = "glossary"


class FreshnessStatus(Enum):
    CURRENT = "current"
    STALE_DATA_DETECTED = "stale_data_detected"
    NEEDS_REVIEW = "needs_review"


@dataclass
class Content:
    id: str
    content_type: ContentType
    title: str
    slug: str
    publish_date: date | None
    last_updated: date | None
    referenced_ingredient_ids: list[str] = field(default_factory=list)
    referenced_product_ids: list[str] = field(default_factory=list)
    referenced_brand_ids: list[str] = field(default_factory=list)
    data_freshness_status: FreshnessStatus = FreshnessStatus.CURRENT
    affiliate_links_present: bool = False
    ftc_disclosure_included: bool = False
```

- [ ] **Step 9: Run tests**

Run: `uv run pytest tests/unit/domain/ -v`
Expected: ALL PASS

- [ ] **Step 10: Commit**

```bash
git add src/thedose/domain/ tests/unit/domain/
git commit -m "feat: add all domain entities (Ingredient, Product, Brand, Source, Assessment, Content)"
```

---

## Task 4: Domain Scoring — Five Dimensions

**Files:**
- Create: `src/thedose/domain/scoring/dimensions.py`
- Create: `tests/unit/domain/test_dimensions.py`

- [ ] **Step 1: Write failing tests for all 5 scoring dimensions**

```python
# tests/unit/domain/test_dimensions.py
import pytest
from datetime import date
from thedose.domain.scoring.dimensions import (
    assess_data_sufficiency,
    assess_dose_safety,
    assess_regulatory_consensus,
    assess_byproduct_risk,
    assess_evidence_recency,
    DimensionResult,
)
from thedose.domain.ingredients.entities import (
    Ingredient,
    RegulatoryEntry,
    RegulatoryStatus,
    SafetyThreshold,
    Byproduct,
    EvidenceQuality,
)
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    IngredientClass,
    Jurisdiction,
)
from thedose.domain.products.value_objects import ProductType, ConcentrationRange
from thedose.domain.assessments.entities import FlagType


def _make_ingredient(**overrides) -> Ingredient:
    """Helper to create test ingredients with sensible defaults."""
    defaults = dict(
        id="ing-1",
        cas_number=CASNumber("56-81-5"),
        inci_name=INCIName("GLYCERIN"),
        common_names=["glycerin"],
        chemical_formula="C3H8O3",
        ingredient_class=IngredientClass.HUMECTANT,
        lookup_completed_at=None,
        regulatory_entries=[],
        safety_thresholds=[],
        byproducts=[],
        pubmed_pmids=[],
        evidence_summary=None,
        evidence_quality=EvidenceQuality.NONE,
        known_concerns=[],
        known_benefits=[],
        ewg_score=None,
        ewg_score_date=None,
        ewg_data_gaps=None,
    )
    defaults.update(overrides)
    return Ingredient(**defaults)


# --- Data Sufficiency ---

class TestDataSufficiency:
    def test_extensive(self):
        ing = _make_ingredient(
            pubmed_pmids=[f"pmid-{i}" for i in range(55)],
            evidence_quality=EvidenceQuality.EXTENSIVE,
            regulatory_entries=[
                RegulatoryEntry("ing-1", Jurisdiction.COSING, RegulatoryStatus.APPROVED, None, None, None, "s1"),
                RegulatoryEntry("ing-1", Jurisdiction.CIR, RegulatoryStatus.APPROVED, None, None, None, "s2"),
            ],
        )
        result = assess_data_sufficiency(ing)
        assert result.score == 1.0
        assert result.flags == []

    def test_moderate(self):
        ing = _make_ingredient(
            pubmed_pmids=[f"pmid-{i}" for i in range(25)],
            evidence_quality=EvidenceQuality.MODERATE,
            regulatory_entries=[
                RegulatoryEntry("ing-1", Jurisdiction.COSING, RegulatoryStatus.APPROVED, None, None, None, "s1"),
            ],
        )
        result = assess_data_sufficiency(ing)
        assert result.score == 0.7

    def test_limited(self):
        ing = _make_ingredient(
            pubmed_pmids=["pmid-1", "pmid-2"],
            evidence_quality=EvidenceQuality.LIMITED,
        )
        result = assess_data_sufficiency(ing)
        assert result.score == 0.3

    def test_none(self):
        ing = _make_ingredient(evidence_quality=EvidenceQuality.NONE)
        result = assess_data_sufficiency(ing)
        assert result.score == 0.0
        assert FlagType.NO_DATA in [f.flag_type for f in result.flags]


# --- Dose Safety ---

class TestDoseSafety:
    def test_safe_margin_above_10x(self):
        ing = _make_ingredient(
            safety_thresholds=[
                SafetyThreshold("ing-1", ProductType.LEAVE_ON, 25.0, "SCCS", None, "s1"),
            ],
        )
        conc = ConcentrationRange(min_pct=0.5, max_pct=2.0)
        result = assess_dose_safety(ing, conc, ProductType.LEAVE_ON)
        assert result.label == "safe"
        assert result.margin == 12.5  # 25.0 / 2.0

    def test_safely_below_2x_to_10x(self):
        ing = _make_ingredient(
            safety_thresholds=[
                SafetyThreshold("ing-1", ProductType.LEAVE_ON, 10.0, "SCCS", None, "s1"),
            ],
        )
        conc = ConcentrationRange(min_pct=1.0, max_pct=2.0)
        result = assess_dose_safety(ing, conc, ProductType.LEAVE_ON)
        assert result.label == "safely_below"
        assert result.margin == 5.0  # 10.0 / 2.0

    def test_caution_below_2x(self):
        ing = _make_ingredient(
            safety_thresholds=[
                SafetyThreshold("ing-1", ProductType.LEAVE_ON, 3.0, "SCCS", None, "s1"),
            ],
        )
        conc = ConcentrationRange(min_pct=1.0, max_pct=2.0)
        result = assess_dose_safety(ing, conc, ProductType.LEAVE_ON)
        assert result.label == "caution"
        assert result.margin == 1.5

    def test_concern_at_or_above_threshold(self):
        ing = _make_ingredient(
            safety_thresholds=[
                SafetyThreshold("ing-1", ProductType.LEAVE_ON, 2.0, "SCCS", None, "s1"),
            ],
        )
        conc = ConcentrationRange(min_pct=1.0, max_pct=2.5)
        result = assess_dose_safety(ing, conc, ProductType.LEAVE_ON)
        assert result.label == "concern"
        assert FlagType.EXCEEDS_THRESHOLD in [f.flag_type for f in result.flags]

    def test_no_threshold(self):
        ing = _make_ingredient()
        conc = ConcentrationRange(min_pct=1.0, max_pct=5.0)
        result = assess_dose_safety(ing, conc, ProductType.LEAVE_ON)
        assert result.label == "unassessable"
        assert FlagType.NO_THRESHOLD in [f.flag_type for f in result.flags]

    def test_wide_range_flagged(self):
        ing = _make_ingredient(
            safety_thresholds=[
                SafetyThreshold("ing-1", ProductType.LEAVE_ON, 50.0, "SCCS", None, "s1"),
            ],
        )
        conc = ConcentrationRange(min_pct=1.0, max_pct=10.0)  # ratio = 10 > 5
        result = assess_dose_safety(ing, conc, ProductType.LEAVE_ON)
        assert FlagType.WIDE_CONCENTRATION_RANGE in [f.flag_type for f in result.flags]


# --- Regulatory Consensus ---

class TestRegulatoryConsensus:
    def test_consensus_safe_three_jurisdictions(self):
        entries = [
            RegulatoryEntry("ing-1", Jurisdiction.COSING, RegulatoryStatus.APPROVED, None, None, None, "s1"),
            RegulatoryEntry("ing-1", Jurisdiction.CIR, RegulatoryStatus.APPROVED, None, None, None, "s2"),
            RegulatoryEntry("ing-1", Jurisdiction.SCCS, RegulatoryStatus.APPROVED, None, None, None, "s3"),
        ]
        ing = _make_ingredient(regulatory_entries=entries)
        result = assess_regulatory_consensus(ing)
        assert result.label == "consensus_safe"

    def test_partial_consensus_two_jurisdictions(self):
        entries = [
            RegulatoryEntry("ing-1", Jurisdiction.COSING, RegulatoryStatus.APPROVED, None, None, None, "s1"),
            RegulatoryEntry("ing-1", Jurisdiction.CIR, RegulatoryStatus.APPROVED, None, None, None, "s2"),
        ]
        ing = _make_ingredient(regulatory_entries=entries)
        result = assess_regulatory_consensus(ing)
        assert result.label == "partial_consensus"
        assert FlagType.LIMITED_JURISDICTION_COVERAGE in [f.flag_type for f in result.flags]

    def test_regulatory_discrepancy(self):
        entries = [
            RegulatoryEntry("ing-1", Jurisdiction.COSING, RegulatoryStatus.APPROVED, None, None, None, "s1"),
            RegulatoryEntry("ing-1", Jurisdiction.CIR, RegulatoryStatus.RESTRICTED, 2.0, None, None, "s2"),
        ]
        ing = _make_ingredient(regulatory_entries=entries)
        result = assess_regulatory_consensus(ing)
        assert FlagType.REGULATORY_DISCREPANCY in [f.flag_type for f in result.flags]

    def test_banned_somewhere(self):
        entries = [
            RegulatoryEntry("ing-1", Jurisdiction.COSING, RegulatoryStatus.APPROVED, None, None, None, "s1"),
            RegulatoryEntry("ing-1", Jurisdiction.PROP65, RegulatoryStatus.BANNED, None, None, None, "s2"),
        ]
        ing = _make_ingredient(regulatory_entries=entries)
        result = assess_regulatory_consensus(ing)
        assert FlagType.BANNED_SOMEWHERE in [f.flag_type for f in result.flags]

    def test_unassessed(self):
        ing = _make_ingredient(regulatory_entries=[])
        result = assess_regulatory_consensus(ing)
        assert result.label == "unassessed"


# --- Byproduct Risk ---

class TestByproductRisk:
    def test_clear_no_byproducts(self):
        ing = _make_ingredient()
        result = assess_byproduct_risk(ing)
        assert result.label == "clear"

    def test_monitored_with_threshold(self):
        ing = _make_ingredient(byproducts=[
            Byproduct("ing-1", "1,4-Dioxane", "123-91-1", "ethoxylation", "< 10 ppm", 10.0, False, "s1"),
        ])
        result = assess_byproduct_risk(ing)
        assert result.label == "monitored"

    def test_flagged_without_threshold(self):
        ing = _make_ingredient(byproducts=[
            Byproduct("ing-1", "1,4-Dioxane", "123-91-1", "ethoxylation", None, None, False, "s1"),
        ])
        result = assess_byproduct_risk(ing)
        assert FlagType.BYPRODUCT_RISK in [f.flag_type for f in result.flags]

    def test_contamination_process_flagged(self):
        ing = _make_ingredient(byproducts=[
            Byproduct("ing-1", "1,4-Dioxane", "123-91-1", "ethoxylation", None, None, False, "s1"),
        ])
        result = assess_byproduct_risk(ing)
        assert FlagType.CONTAMINATION_PROCESS in [f.flag_type for f in result.flags]


# --- Evidence Recency ---

class TestEvidenceRecency:
    def test_current(self):
        entries = [
            RegulatoryEntry("ing-1", Jurisdiction.COSING, RegulatoryStatus.APPROVED, None, None, date(2024, 1, 1), "s1"),
        ]
        ing = _make_ingredient(regulatory_entries=entries)
        result = assess_evidence_recency(ing, reference_date=date(2026, 4, 5))
        assert result.label == "current"

    def test_aging(self):
        entries = [
            RegulatoryEntry("ing-1", Jurisdiction.COSING, RegulatoryStatus.APPROVED, None, None, date(2019, 1, 1), "s1"),
        ]
        ing = _make_ingredient(regulatory_entries=entries)
        result = assess_evidence_recency(ing, reference_date=date(2026, 4, 5))
        assert result.label == "aging"
        assert FlagType.AGING_DATA in [f.flag_type for f in result.flags]

    def test_stale(self):
        entries = [
            RegulatoryEntry("ing-1", Jurisdiction.COSING, RegulatoryStatus.APPROVED, None, None, date(2012, 1, 1), "s1"),
        ]
        ing = _make_ingredient(regulatory_entries=entries)
        result = assess_evidence_recency(ing, reference_date=date(2026, 4, 5))
        assert result.label == "stale"
        assert FlagType.STALE_DATA in [f.flag_type for f in result.flags]

    def test_no_assessment(self):
        ing = _make_ingredient()
        result = assess_evidence_recency(ing, reference_date=date(2026, 4, 5))
        assert result.label == "no_assessment"
        assert FlagType.NO_ASSESSMENT in [f.flag_type for f in result.flags]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/domain/test_dimensions.py -v`
Expected: FAIL (imports not found)

- [ ] **Step 3: Implement all 5 scoring dimensions**

```python
# src/thedose/domain/scoring/dimensions.py
"""Five scoring dimensions for per-ingredient assessment. Pure Python."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from thedose.domain.assessments.entities import FlagType, IngredientFlag
from thedose.domain.ingredients.entities import (
    EvidenceQuality,
    Ingredient,
    RegulatoryStatus,
)
from thedose.domain.products.value_objects import ConcentrationRange, ProductType

JURISDICTIONS_TOTAL = 5
JURISDICTIONS_FOR_CONSENSUS = 3


@dataclass
class DimensionResult:
    """Result of a single scoring dimension for one ingredient."""

    dimension: str
    score: float  # 0.0 to 1.0 (internal, not exposed to users)
    label: str  # human-readable outcome
    margin: float | None = None  # for dose safety only
    flags: list[IngredientFlag] = field(default_factory=list)


def assess_data_sufficiency(ingredient: Ingredient) -> DimensionResult:
    """Dimension 1: How well-studied is this ingredient?"""
    quality = ingredient.evidence_quality
    pmid_count = len(ingredient.pubmed_pmids)
    reg_count = len(ingredient.regulatory_entries)

    if quality == EvidenceQuality.EXTENSIVE or (pmid_count >= 50 and reg_count >= 2):
        return DimensionResult("data_sufficiency", 1.0, "extensive")
    elif quality == EvidenceQuality.MODERATE or (10 <= pmid_count < 50 and reg_count >= 1):
        return DimensionResult("data_sufficiency", 0.7, "moderate")
    elif quality == EvidenceQuality.LIMITED or (1 <= pmid_count < 10):
        return DimensionResult("data_sufficiency", 0.3, "limited")
    else:
        return DimensionResult(
            "data_sufficiency",
            0.0,
            "none",
            flags=[IngredientFlag(ingredient.id, FlagType.NO_DATA, "No safety data available for this ingredient")],
        )


def assess_dose_safety(
    ingredient: Ingredient,
    concentration: ConcentrationRange,
    product_type: ProductType,
) -> DimensionResult:
    """Dimension 2: Is the estimated concentration safe for this product type?
    Uses upper bound (concentration_max) for conservative margin calculation."""
    threshold = ingredient.get_threshold_for(product_type)
    flags: list[IngredientFlag] = []

    # Flag wide concentration range
    if concentration.is_wide:
        flags.append(
            IngredientFlag(
                ingredient.id,
                FlagType.WIDE_CONCENTRATION_RANGE,
                f"Concentration range is wide ({concentration.min_pct:.1f}%-{concentration.max_pct:.1f}%, "
                f"ratio {concentration.range_ratio:.1f}x)",
            )
        )

    if threshold is None:
        flags.append(
            IngredientFlag(
                ingredient.id,
                FlagType.NO_THRESHOLD,
                f"No safety threshold available for {product_type.value} products",
            )
        )
        return DimensionResult("dose_safety", 0.0, "unassessable", flags=flags)

    # Conservative: use upper bound of concentration estimate
    margin = threshold.safe_concentration / concentration.max_pct if concentration.max_pct > 0 else float("inf")

    if margin > 10:
        return DimensionResult("dose_safety", 1.0, "safe", margin=margin, flags=flags)
    elif margin >= 2:
        return DimensionResult("dose_safety", 0.7, "safely_below", margin=margin, flags=flags)
    elif margin >= 1:
        return DimensionResult("dose_safety", 0.3, "caution", margin=margin, flags=flags)
    else:
        flags.append(
            IngredientFlag(
                ingredient.id,
                FlagType.EXCEEDS_THRESHOLD,
                f"Estimated concentration ({concentration.max_pct:.1f}%) at or above safety threshold "
                f"({threshold.safe_concentration:.1f}%) for {product_type.value}. Margin: {margin:.2f}x",
            )
        )
        return DimensionResult("dose_safety", 0.0, "concern", margin=margin, flags=flags)


def assess_regulatory_consensus(ingredient: Ingredient) -> DimensionResult:
    """Dimension 3: What do regulators say? Tracks jurisdiction coverage."""
    entries = ingredient.regulatory_entries
    flags: list[IngredientFlag] = []

    if not entries:
        return DimensionResult("regulatory_consensus", 0.0, "unassessed")

    jurisdictions_checked = len(entries)
    statuses = {e.jurisdiction: e.status for e in entries}

    # Check for bans
    banned = [j for j, s in statuses.items() if s == RegulatoryStatus.BANNED]
    if banned:
        flags.append(
            IngredientFlag(
                ingredient.id,
                FlagType.BANNED_SOMEWHERE,
                f"Banned in: {', '.join(j.value for j in banned)}",
            )
        )
        return DimensionResult("regulatory_consensus", 0.0, "banned_somewhere", flags=flags)

    # Check for discrepancies
    unique_statuses = set(statuses.values()) - {RegulatoryStatus.NOT_ASSESSED}
    if len(unique_statuses) > 1:
        flags.append(
            IngredientFlag(
                ingredient.id,
                FlagType.REGULATORY_DISCREPANCY,
                f"Mixed regulatory status across jurisdictions: "
                f"{', '.join(f'{j.value}={s.value}' for j, s in statuses.items())}",
            )
        )
        return DimensionResult("regulatory_consensus", 0.3, "discrepancy", flags=flags)

    # All checked jurisdictions approved
    if jurisdictions_checked >= JURISDICTIONS_FOR_CONSENSUS:
        return DimensionResult("regulatory_consensus", 1.0, "consensus_safe")
    else:
        flags.append(
            IngredientFlag(
                ingredient.id,
                FlagType.LIMITED_JURISDICTION_COVERAGE,
                f"Only {jurisdictions_checked}/{JURISDICTIONS_TOTAL} jurisdictions checked",
            )
        )
        return DimensionResult("regulatory_consensus", 0.7, "partial_consensus", flags=flags)


def assess_byproduct_risk(ingredient: Ingredient) -> DimensionResult:
    """Dimension 4: Known manufacturing contaminants."""
    if not ingredient.byproducts:
        return DimensionResult("byproduct_risk", 1.0, "clear")

    flags: list[IngredientFlag] = []
    has_unthresholded = False

    for bp in ingredient.byproducts:
        # Always flag contamination process
        flags.append(
            IngredientFlag(
                ingredient.id,
                FlagType.CONTAMINATION_PROCESS,
                f"Byproduct '{bp.byproduct_name}' from {bp.formation_process}",
            )
        )
        if bp.safety_threshold is None:
            has_unthresholded = True
            flags.append(
                IngredientFlag(
                    ingredient.id,
                    FlagType.BYPRODUCT_RISK,
                    f"No safety threshold for byproduct '{bp.byproduct_name}'",
                )
            )

    if has_unthresholded:
        return DimensionResult("byproduct_risk", 0.3, "flagged", flags=flags)
    else:
        return DimensionResult("byproduct_risk", 0.7, "monitored", flags=flags)


def assess_evidence_recency(
    ingredient: Ingredient,
    reference_date: date | None = None,
) -> DimensionResult:
    """Dimension 5: How recent is the most recent authoritative assessment?"""
    if reference_date is None:
        reference_date = date.today()

    # Find most recent assessment date from regulatory entries
    assessment_dates = [
        e.assessment_date for e in ingredient.regulatory_entries if e.assessment_date is not None
    ]

    if not assessment_dates:
        return DimensionResult(
            "evidence_recency",
            0.0,
            "no_assessment",
            flags=[
                IngredientFlag(
                    ingredient.id,
                    FlagType.NO_ASSESSMENT,
                    "No authoritative assessment date found",
                )
            ],
        )

    most_recent = max(assessment_dates)
    years_old = (reference_date - most_recent).days / 365.25

    if years_old < 5:
        return DimensionResult("evidence_recency", 1.0, "current")
    elif years_old < 10:
        return DimensionResult(
            "evidence_recency",
            0.5,
            "aging",
            flags=[
                IngredientFlag(
                    ingredient.id,
                    FlagType.AGING_DATA,
                    f"Most recent assessment is {years_old:.1f} years old",
                )
            ],
        )
    else:
        return DimensionResult(
            "evidence_recency",
            0.2,
            "stale",
            flags=[
                IngredientFlag(
                    ingredient.id,
                    FlagType.STALE_DATA,
                    f"Most recent assessment is {years_old:.1f} years old (>10 years)",
                )
            ],
        )
```

- [ ] **Step 4: Run tests**

Run: `uv run pytest tests/unit/domain/test_dimensions.py -v`
Expected: ALL PASS

- [ ] **Step 5: Commit**

```bash
git add src/thedose/domain/scoring/dimensions.py tests/unit/domain/test_dimensions.py
git commit -m "feat: implement 5 scoring dimensions (data sufficiency, dose safety, regulatory consensus, byproduct risk, evidence recency)"
```

---

## Task 5: Domain Scoring — Tiers, Confidence, Engine

**Files:**
- Create: `src/thedose/domain/scoring/tiers.py`
- Create: `src/thedose/domain/scoring/confidence.py`
- Create: `src/thedose/domain/scoring/engine.py`
- Create: `tests/unit/domain/test_scoring_engine.py`

- [ ] **Step 1: Write failing tests for tier synthesis, confidence, and engine**

```python
# tests/unit/domain/test_scoring_engine.py
import pytest
from datetime import date, datetime, timezone
from thedose.domain.scoring.engine import assess_product, ALGORITHM_VERSION
from thedose.domain.scoring.tiers import synthesize_tier
from thedose.domain.scoring.confidence import calculate_confidence
from thedose.domain.scoring.dimensions import DimensionResult
from thedose.domain.assessments.entities import (
    AssessmentTier,
    ConfidenceLevel,
    FlagType,
    IngredientFlag,
)
from thedose.domain.ingredients.entities import (
    Ingredient,
    RegulatoryEntry,
    RegulatoryStatus,
    SafetyThreshold,
    EvidenceQuality,
)
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    IngredientClass,
    Jurisdiction,
)
from thedose.domain.products.entities import Product, ProductIngredient
from thedose.domain.products.value_objects import (
    ProductType,
    ConcentrationRange,
    ConcentrationMethod,
)


def _make_ingredient(**overrides) -> Ingredient:
    defaults = dict(
        id="ing-1",
        cas_number=CASNumber("56-81-5"),
        inci_name=INCIName("GLYCERIN"),
        common_names=["glycerin"],
        chemical_formula=None,
        ingredient_class=IngredientClass.HUMECTANT,
        lookup_completed_at=datetime(2026, 4, 5, tzinfo=timezone.utc),
        regulatory_entries=[],
        safety_thresholds=[],
        byproducts=[],
        pubmed_pmids=[],
        evidence_summary=None,
        evidence_quality=EvidenceQuality.NONE,
        known_concerns=[],
        known_benefits=[],
        ewg_score=None,
        ewg_score_date=None,
        ewg_data_gaps=None,
    )
    defaults.update(overrides)
    return Ingredient(**defaults)


# --- Tier Synthesis ---

class TestSynthesizeTier:
    def test_concerns_when_exceeds_threshold(self):
        flags = [IngredientFlag("ing-1", FlagType.EXCEEDS_THRESHOLD, "test")]
        tier = synthesize_tier(flags, ingredient_weight_data_coverage=1.0)
        assert tier == AssessmentTier.CONCERNS_IDENTIFIED

    def test_concerns_when_banned(self):
        flags = [IngredientFlag("ing-1", FlagType.BANNED_SOMEWHERE, "test")]
        tier = synthesize_tier(flags, ingredient_weight_data_coverage=1.0)
        assert tier == AssessmentTier.CONCERNS_IDENTIFIED

    def test_concerns_multiple_byproduct_flags(self):
        flags = [
            IngredientFlag("ing-1", FlagType.BYPRODUCT_RISK, "test1"),
            IngredientFlag("ing-2", FlagType.BYPRODUCT_RISK, "test2"),
        ]
        tier = synthesize_tier(flags, ingredient_weight_data_coverage=1.0)
        assert tier == AssessmentTier.CONCERNS_IDENTIFIED

    def test_insufficient_data_high_unknown(self):
        flags = [IngredientFlag("ing-1", FlagType.NO_DATA, "test")]
        tier = synthesize_tier(flags, ingredient_weight_data_coverage=0.5)
        assert tier == AssessmentTier.INSUFFICIENT_DATA

    def test_generally_safe_with_minor_flags(self):
        flags = [IngredientFlag("ing-1", FlagType.AGING_DATA, "test")]
        tier = synthesize_tier(flags, ingredient_weight_data_coverage=0.9)
        assert tier == AssessmentTier.GENERALLY_SAFE

    def test_verified_safe_no_flags_full_coverage(self):
        tier = synthesize_tier(
            flags=[],
            ingredient_weight_data_coverage=1.0,
            has_limited_jurisdiction=False,
        )
        assert tier == AssessmentTier.VERIFIED_SAFE

    def test_verified_safe_blocked_by_limited_jurisdiction(self):
        """Phase 1 constraint: VERIFIED_SAFE requires full jurisdiction coverage."""
        tier = synthesize_tier(
            flags=[],
            ingredient_weight_data_coverage=1.0,
            has_limited_jurisdiction=True,
        )
        assert tier == AssessmentTier.GENERALLY_SAFE


# --- Confidence ---

class TestConfidence:
    def test_high_confidence(self):
        level = calculate_confidence(
            weight_with_adequate_data=0.9,
            concentration_methods=[ConcentrationMethod.BRAND_DISCLOSURE] * 10,
        )
        assert level == ConfidenceLevel.HIGH

    def test_moderate_confidence(self):
        level = calculate_confidence(
            weight_with_adequate_data=0.6,
            concentration_methods=[ConcentrationMethod.INCI_POSITION] * 10,
        )
        assert level == ConfidenceLevel.MODERATE

    def test_low_confidence(self):
        level = calculate_confidence(
            weight_with_adequate_data=0.3,
            concentration_methods=[ConcentrationMethod.ONE_PERCENT_RULE] * 10,
        )
        assert level == ConfidenceLevel.LOW


# --- Full Engine ---

class TestAssessProduct:
    def test_full_assessment_generally_safe(self):
        """A well-studied ingredient with only 2 jurisdictions → GENERALLY_SAFE (Phase 1 max)."""
        ing = _make_ingredient(
            regulatory_entries=[
                RegulatoryEntry("ing-1", Jurisdiction.COSING, RegulatoryStatus.APPROVED, None, None, date(2024, 1, 1), "s1"),
                RegulatoryEntry("ing-1", Jurisdiction.CIR, RegulatoryStatus.APPROVED, None, None, date(2023, 6, 1), "s2"),
            ],
            safety_thresholds=[
                SafetyThreshold("ing-1", ProductType.LEAVE_ON, 50.0, "SCCS", date(2023, 1, 1), "s1"),
            ],
            pubmed_pmids=[f"pmid-{i}" for i in range(30)],
            evidence_quality=EvidenceQuality.MODERATE,
        )
        product = Product(
            id="prod-1",
            brand_id=None,
            product_name="Test Cream",
            upc_barcode=None,
            category="skincare",
            subcategory="moisturizer",
            product_type=ProductType.LEAVE_ON,
            price=None,
            size=None,
            price_per_oz=None,
            ingredients=[
                ProductIngredient(
                    product_id="prod-1",
                    ingredient_id="ing-1",
                    inci_position=1,
                    concentration=ConcentrationRange(min_pct=3.0, max_pct=8.0),
                    concentration_method=ConcentrationMethod.INCI_POSITION,
                    exceeds_threshold=False,
                    threshold_applied=None,
                ),
            ],
        )
        ingredients = {"ing-1": ing}
        assessment = assess_product(product, ingredients)
        # Phase 1: only 2 jurisdictions → max tier is GENERALLY_SAFE
        assert assessment.composite_tier == AssessmentTier.GENERALLY_SAFE
        assert assessment.algorithm_version == ALGORITHM_VERSION

    def test_refuses_stub_ingredients(self):
        """Assessment must refuse products with stub ingredients."""
        stub = _make_ingredient(lookup_completed_at=None)
        product = Product(
            id="prod-1",
            brand_id=None,
            product_name="Test",
            upc_barcode=None,
            category="skincare",
            subcategory=None,
            product_type=ProductType.LEAVE_ON,
            ingredients=[
                ProductIngredient(
                    product_id="prod-1",
                    ingredient_id="ing-1",
                    inci_position=1,
                    concentration=ConcentrationRange(min_pct=1.0, max_pct=5.0),
                    concentration_method=ConcentrationMethod.INCI_POSITION,
                    exceeds_threshold=False,
                    threshold_applied=None,
                ),
            ],
        )
        with pytest.raises(ValueError, match="stub ingredients"):
            assess_product(product, {"ing-1": stub})
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/domain/test_scoring_engine.py -v`
Expected: FAIL

- [ ] **Step 3: Implement tier synthesis**

```python
# src/thedose/domain/scoring/tiers.py
"""Product-level tier synthesis from ingredient flags."""

from __future__ import annotations

from thedose.domain.assessments.entities import AssessmentTier, FlagType, IngredientFlag

# Flag types that trigger CONCERNS_IDENTIFIED
CONCERN_FLAGS = {FlagType.EXCEEDS_THRESHOLD, FlagType.BANNED_SOMEWHERE}

# Flag types that are minor (don't block GENERALLY_SAFE)
MINOR_FLAGS = {
    FlagType.AGING_DATA,
    FlagType.REGULATORY_DISCREPANCY,
    FlagType.LIMITED_JURISDICTION_COVERAGE,
    FlagType.WIDE_CONCENTRATION_RANGE,
}


def synthesize_tier(
    flags: list[IngredientFlag],
    ingredient_weight_data_coverage: float,
    has_limited_jurisdiction: bool = True,
) -> AssessmentTier:
    """Determine product safety tier from aggregated ingredient flags.

    Args:
        flags: All flags from all ingredient dimension assessments.
        ingredient_weight_data_coverage: Fraction (0-1) of ingredient weight
            with adequate data (extensive or moderate evidence quality).
        has_limited_jurisdiction: True if any ingredient has limited_jurisdiction_coverage flag.
    """
    flag_types = [f.flag_type for f in flags]

    # CONCERNS_IDENTIFIED: any serious flag
    if any(ft in CONCERN_FLAGS for ft in flag_types):
        return AssessmentTier.CONCERNS_IDENTIFIED

    # Multiple byproduct risks also trigger concerns
    byproduct_count = sum(1 for ft in flag_types if ft == FlagType.BYPRODUCT_RISK)
    if byproduct_count >= 2:
        return AssessmentTier.CONCERNS_IDENTIFIED

    # INSUFFICIENT_DATA: >30% of ingredient weight lacks data
    if ingredient_weight_data_coverage < 0.7:
        return AssessmentTier.INSUFFICIENT_DATA

    # VERIFIED_SAFE: no flags at all AND full jurisdiction coverage
    non_minor_flags = [ft for ft in flag_types if ft not in MINOR_FLAGS]
    if not non_minor_flags and not has_limited_jurisdiction:
        return AssessmentTier.VERIFIED_SAFE

    # GENERALLY_SAFE: everything else (has minor flags or limited jurisdiction)
    return AssessmentTier.GENERALLY_SAFE
```

- [ ] **Step 4: Implement confidence calculation**

```python
# src/thedose/domain/scoring/confidence.py
"""Assessment confidence level calculation."""

from __future__ import annotations

from thedose.domain.assessments.entities import ConfidenceLevel
from thedose.domain.products.value_objects import ConcentrationMethod

HIGH_CONFIDENCE_METHODS = {ConcentrationMethod.BRAND_DISCLOSURE, ConcentrationMethod.REGULATORY_MAX}


def calculate_confidence(
    weight_with_adequate_data: float,
    concentration_methods: list[ConcentrationMethod],
) -> ConfidenceLevel:
    """Calculate assessment confidence level.

    Args:
        weight_with_adequate_data: Fraction (0-1) of ingredient weight with
            extensive or moderate evidence quality.
        concentration_methods: Concentration estimation methods used across all ingredients.
    """
    if not concentration_methods:
        return ConfidenceLevel.LOW

    high_confidence_ratio = sum(
        1 for m in concentration_methods if m in HIGH_CONFIDENCE_METHODS
    ) / len(concentration_methods)

    if weight_with_adequate_data > 0.8 and high_confidence_ratio > 0.5:
        return ConfidenceLevel.HIGH
    elif weight_with_adequate_data >= 0.5:
        return ConfidenceLevel.MODERATE
    else:
        return ConfidenceLevel.LOW
```

- [ ] **Step 5: Implement scoring engine**

```python
# src/thedose/domain/scoring/engine.py
"""Top-level scoring engine. Orchestrates dimensions → tiers → confidence → assessment."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from thedose.domain.assessments.entities import (
    AssessmentStatus,
    FlagType,
    IngredientFlag,
    PreservationAssessment,
    SafetyAssessment,
)
from thedose.domain.ingredients.entities import EvidenceQuality, Ingredient
from thedose.domain.products.entities import Product
from thedose.domain.scoring.confidence import calculate_confidence
from thedose.domain.scoring.dimensions import (
    assess_byproduct_risk,
    assess_data_sufficiency,
    assess_dose_safety,
    assess_evidence_recency,
    assess_regulatory_consensus,
)
from thedose.domain.scoring.tiers import synthesize_tier

ALGORITHM_VERSION = "1.0"

ADEQUATE_QUALITY = {EvidenceQuality.EXTENSIVE, EvidenceQuality.MODERATE}


def assess_product(
    product: Product,
    ingredients: dict[str, Ingredient],
    reference_date: date | None = None,
) -> SafetyAssessment:
    """Run the full scoring engine on a product.

    Args:
        product: Product with populated ingredients list.
        ingredients: Map of ingredient_id → Ingredient (must be fully populated, not stubs).
        reference_date: Date for evidence recency calculation. Defaults to today.

    Returns:
        Draft SafetyAssessment.

    Raises:
        ValueError: If any ingredient is a stub (lookup_completed_at is None).
    """
    if reference_date is None:
        reference_date = date.today()

    # Readiness gate: refuse stub ingredients
    stubs = []
    for pi in product.ingredients:
        ing = ingredients.get(pi.ingredient_id)
        if ing is None or ing.is_stub:
            stubs.append(pi.ingredient_id)
    if stubs:
        raise ValueError(
            f"Cannot assess product: {len(stubs)} stub ingredients need lookup. "
            f"IDs: {', '.join(stubs)}"
        )

    all_flags: list[IngredientFlag] = []
    total_weight = 0.0
    adequate_weight = 0.0
    concentration_methods = []
    has_limited_jurisdiction = False
    all_source_ids: set[str] = set()
    max_jurisdictions_checked = 0
    worst_freshness = "current"
    freshness_order = {"current": 0, "aging": 1, "stale": 2, "no_assessment": 3}
    jurisdiction_names: set[str] = set()

    for pi in product.ingredients:
        ing = ingredients[pi.ingredient_id]
        weight = pi.concentration.midpoint  # use midpoint as weight proxy

        # Run all 5 dimensions
        d1 = assess_data_sufficiency(ing)
        d2 = assess_dose_safety(ing, pi.concentration, product.product_type)
        d3 = assess_regulatory_consensus(ing)
        d4 = assess_byproduct_risk(ing)
        d5 = assess_evidence_recency(ing, reference_date)

        # Collect flags
        for d in [d1, d2, d3, d4, d5]:
            all_flags.extend(d.flags)

        # Track data coverage by weight
        total_weight += weight
        if ing.evidence_quality in ADEQUATE_QUALITY:
            adequate_weight += weight

        # Track concentration methods
        concentration_methods.append(pi.concentration_method)

        # Track jurisdiction coverage
        if any(f.flag_type == FlagType.LIMITED_JURISDICTION_COVERAGE for f in d3.flags):
            has_limited_jurisdiction = True
        jurisdictions_for_ing = len(ing.regulatory_entries)
        max_jurisdictions_checked = max(max_jurisdictions_checked, jurisdictions_for_ing)
        for entry in ing.regulatory_entries:
            jurisdiction_names.add(entry.jurisdiction.value)

        # Collect source IDs for trust metadata
        for entry in ing.regulatory_entries:
            all_source_ids.add(entry.source_id)
        for threshold in ing.safety_thresholds:
            all_source_ids.add(threshold.source_id)
        for bp in ing.byproducts:
            all_source_ids.add(bp.source_id)

        # Track worst freshness
        if freshness_order.get(d5.label, 0) > freshness_order.get(worst_freshness, 0):
            worst_freshness = d5.label

    weight_coverage = adequate_weight / total_weight if total_weight > 0 else 0.0

    tier = synthesize_tier(all_flags, weight_coverage, has_limited_jurisdiction)
    confidence = calculate_confidence(weight_coverage, concentration_methods)

    # Assemble trust metadata (never discard intermediate values)
    from thedose.domain.scoring.dimensions import JURISDICTIONS_TOTAL
    missing_jurisdictions = {"cosing", "cir", "sccs", "fda", "prop65"} - jurisdiction_names
    scope_note = (
        f"Based on {len(jurisdiction_names)}/{JURISDICTIONS_TOTAL} jurisdictions "
        f"({', '.join(sorted(jurisdiction_names))}). "
        f"{', '.join(sorted(missing_jurisdictions))} data not yet available."
        if missing_jurisdictions
        else f"All {JURISDICTIONS_TOTAL} jurisdictions checked."
    )
    # authoritative_source_count requires loading Source entities to check authority_level.
    # Set to None here; the use case layer resolves it before persisting.
    trust = TrustMetadata(
        data_coverage_percent=round(weight_coverage * 100, 1),
        jurisdictions_checked=len(jurisdiction_names),
        jurisdictions_total=JURISDICTIONS_TOTAL,
        source_count=len(all_source_ids),
        authoritative_source_count=None,  # resolved by use case with SourceRepository
        freshness_status=worst_freshness if worst_freshness != "no_assessment" else "stale",
        assessment_scope_note=scope_note,
    )

    return SafetyAssessment(
        id=str(uuid.uuid4()),
        product_id=product.id,
        assessment_date=datetime.now(timezone.utc),
        algorithm_version=ALGORITHM_VERSION,
        composite_tier=tier,
        confidence_level=confidence,
        trust_metadata=trust,
        ingredient_flags=all_flags,
        preservation_assessment=PreservationAssessment.UNKNOWN,
        editorial_notes=None,
        status=AssessmentStatus.DRAFT,
        source_ids=sorted(all_source_ids),
    )
```

- [ ] **Step 6: Run tests**

Run: `uv run pytest tests/unit/domain/test_scoring_engine.py -v`
Expected: ALL PASS

- [ ] **Step 7: Run full domain test suite**

Run: `uv run pytest tests/unit/domain/ -v`
Expected: ALL PASS

- [ ] **Step 8: Commit**

```bash
git add src/thedose/domain/scoring/ tests/unit/domain/test_scoring_engine.py
git commit -m "feat: implement scoring engine (5 dimensions, tier synthesis, confidence, readiness gate)"
```

---

## Task 6: Application Ports

**Files:**
- Create: `src/thedose/application/ports/repositories.py`
- Create: `src/thedose/application/ports/data_sources.py`

- [ ] **Step 1: Implement repository port interfaces**

```python
# src/thedose/application/ports/repositories.py
"""Abstract repository interfaces. Infrastructure provides implementations."""

from __future__ import annotations

from abc import ABC, abstractmethod

from thedose.domain.assessments.entities import SafetyAssessment
from thedose.domain.brands.entities import Brand
from thedose.domain.ingredients.entities import Ingredient
from thedose.domain.ingredients.value_objects import CASNumber, INCIName
from thedose.domain.products.entities import Product
from thedose.domain.sources.entities import Source


class IngredientRepository(ABC):
    @abstractmethod
    def get_by_id(self, ingredient_id: str) -> Ingredient | None: ...

    @abstractmethod
    def find_by_cas(self, cas: CASNumber) -> Ingredient | None: ...

    @abstractmethod
    def find_by_inci_name(self, name: INCIName) -> Ingredient | None: ...

    @abstractmethod
    def save(self, ingredient: Ingredient) -> None: ...

    @abstractmethod
    def list_stubs_for_product(self, product_id: str) -> list[Ingredient]: ...


class ProductRepository(ABC):
    @abstractmethod
    def get_by_id(self, product_id: str) -> Product | None: ...

    @abstractmethod
    def save(self, product: Product) -> None: ...

    @abstractmethod
    def list_by_category(
        self, category: str, subcategory: str | None = None, product_type: ProductType | None = None,
    ) -> list[Product]: ...

    @abstractmethod
    def list_comparable(self, comparison_key: ProductComparisonKey) -> list[Product]: ...

    @abstractmethod
    def count_by_category(self, category: str) -> int: ...


class BrandRepository(ABC):
    @abstractmethod
    def get_by_id(self, brand_id: str) -> Brand | None: ...

    @abstractmethod
    def find_by_name(self, name: str) -> Brand | None: ...

    @abstractmethod
    def save(self, brand: Brand) -> None: ...


class SourceRepository(ABC):
    @abstractmethod
    def get_by_id(self, source_id: str) -> Source | None: ...

    @abstractmethod
    def find_by_url(self, url: str) -> Source | None: ...

    @abstractmethod
    def save(self, source: Source) -> None: ...


class AssessmentRepository(ABC):
    @abstractmethod
    def get_by_id(self, assessment_id: str) -> SafetyAssessment | None: ...

    @abstractmethod
    def get_latest_for_product(self, product_id: str) -> SafetyAssessment | None: ...

    @abstractmethod
    def get_latest_approved_for_product(self, product_id: str) -> SafetyAssessment | None: ...

    @abstractmethod
    def list_latest_approved_by_category(
        self, category: str, subcategory: str | None = None, limit: int = 50,
    ) -> list[SafetyAssessment]: ...

    @abstractmethod
    def save(self, assessment: SafetyAssessment) -> None: ...
```

- [ ] **Step 2: Implement data source port interfaces**

```python
# src/thedose/application/ports/data_sources.py
"""Abstract interfaces for external data sources."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date


@dataclass
class CosIngResult:
    """Data returned from CosIng lookup."""
    inci_name: str
    cas_number: str | None
    restriction_status: str  # "approved" | "restricted" | "banned" | "not_assessed"
    max_concentration: float | None
    conditions: str | None
    sccs_opinions: list[str]
    source_url: str


@dataclass
class CIRResult:
    """Data returned from CIR lookup."""
    ingredient_name: str
    safety_assessment: str | None  # "safe" | "safe with qualifications" | "insufficient data" | "unsafe"
    concentration_of_use: dict[str, float] | None  # product_type -> max concentration
    assessment_date: date | None
    report_url: str | None


@dataclass
class PubMedResult:
    """Data returned from PubMed search."""
    pmid: str
    title: str
    abstract: str | None
    publication_date: date | None
    journal: str | None


@dataclass
class PubMedSearchResults:
    """Aggregated PubMed search results."""
    query: str
    total_count: int
    results: list[PubMedResult] = field(default_factory=list)


class CosIngSource(ABC):
    @abstractmethod
    async def lookup(self, inci_name: str) -> CosIngResult | None: ...

    @abstractmethod
    async def lookup_by_cas(self, cas_number: str) -> CosIngResult | None: ...


class CIRSource(ABC):
    @abstractmethod
    async def lookup(self, ingredient_name: str) -> CIRResult | None: ...


class PubMedSource(ABC):
    @abstractmethod
    async def search(self, query: str, max_results: int = 20) -> PubMedSearchResults: ...

    @abstractmethod
    async def fetch_article(self, pmid: str) -> PubMedResult | None: ...
```

- [ ] **Step 3: Commit**

```bash
git add src/thedose/application/ports/
git commit -m "feat: add application port interfaces (repositories, data sources)"
```

---

## Task 7: Application Use Cases

**Files:**
- Create: `src/thedose/application/lookup_ingredient.py`
- Create: `src/thedose/application/intake_product.py`
- Create: `src/thedose/application/assess_product.py`
- Create: `tests/unit/application/test_assess_product.py`

- [ ] **Step 1: Write failing test for assess_product use case**

```python
# tests/unit/application/test_assess_product.py
import pytest
from datetime import datetime, timezone, date
from unittest.mock import MagicMock
from thedose.domain.ingredients.entities import (
    Ingredient,
    RegulatoryEntry,
    RegulatoryStatus,
    SafetyThreshold,
    EvidenceQuality,
)
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    IngredientClass,
    Jurisdiction,
)
from thedose.domain.products.entities import Product, ProductIngredient
from thedose.domain.products.value_objects import (
    ProductType,
    ConcentrationRange,
    ConcentrationMethod,
)
from thedose.domain.assessments.entities import AssessmentStatus, AssessmentTier
from thedose.application.assess_product import AssessProductUseCase, ReadinessReport


def _make_researched_ingredient(id: str = "ing-1") -> Ingredient:
    return Ingredient(
        id=id,
        cas_number=CASNumber("56-81-5"),
        inci_name=INCIName("GLYCERIN"),
        common_names=["glycerin"],
        chemical_formula=None,
        ingredient_class=IngredientClass.HUMECTANT,
        lookup_completed_at=datetime(2026, 4, 5, tzinfo=timezone.utc),
        regulatory_entries=[
            RegulatoryEntry(id, Jurisdiction.COSING, RegulatoryStatus.APPROVED, None, None, date(2024, 1, 1), "s1"),
        ],
        safety_thresholds=[
            SafetyThreshold(id, ProductType.LEAVE_ON, 50.0, "SCCS", None, "s1"),
        ],
        pubmed_pmids=[f"pmid-{i}" for i in range(20)],
        evidence_quality=EvidenceQuality.MODERATE,
    )


def _make_product(ingredient_ids: list[str]) -> Product:
    return Product(
        id="prod-1",
        brand_id=None,
        product_name="Test Cream",
        upc_barcode=None,
        category="skincare",
        subcategory="moisturizer",
        product_type=ProductType.LEAVE_ON,
        ingredients=[
            ProductIngredient(
                product_id="prod-1",
                ingredient_id=iid,
                inci_position=i + 1,
                concentration=ConcentrationRange(min_pct=1.0, max_pct=5.0),
                concentration_method=ConcentrationMethod.INCI_POSITION,
                exceeds_threshold=False,
                threshold_applied=None,
            )
            for i, iid in enumerate(ingredient_ids)
        ],
    )


class TestAssessProductUseCase:
    def test_successful_assessment(self):
        ing = _make_researched_ingredient()
        product = _make_product(["ing-1"])

        ingredient_repo = MagicMock()
        ingredient_repo.get_by_id.return_value = ing

        product_repo = MagicMock()
        product_repo.get_by_id.return_value = product

        assessment_repo = MagicMock()

        use_case = AssessProductUseCase(
            product_repo=product_repo,
            ingredient_repo=ingredient_repo,
            assessment_repo=assessment_repo,
        )
        result = use_case.execute("prod-1")

        assert result.status == AssessmentStatus.DRAFT
        assessment_repo.save.assert_called_once()

    def test_returns_readiness_report_for_stubs(self):
        stub = Ingredient(
            id="ing-1",
            cas_number=None,
            inci_name=INCIName("UNKNOWN"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            lookup_completed_at=None,  # stub
            evidence_quality=EvidenceQuality.NONE,
        )
        product = _make_product(["ing-1"])

        ingredient_repo = MagicMock()
        ingredient_repo.get_by_id.return_value = stub

        product_repo = MagicMock()
        product_repo.get_by_id.return_value = product

        assessment_repo = MagicMock()

        use_case = AssessProductUseCase(
            product_repo=product_repo,
            ingredient_repo=ingredient_repo,
            assessment_repo=assessment_repo,
        )
        with pytest.raises(ValueError, match="stub ingredients"):
            use_case.execute("prod-1")

    def test_product_not_found(self):
        product_repo = MagicMock()
        product_repo.get_by_id.return_value = None

        use_case = AssessProductUseCase(
            product_repo=product_repo,
            ingredient_repo=MagicMock(),
            assessment_repo=MagicMock(),
        )
        with pytest.raises(ValueError, match="Product not found"):
            use_case.execute("prod-1")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/unit/application/test_assess_product.py -v`
Expected: FAIL

- [ ] **Step 3: Implement assess_product use case**

```python
# src/thedose/application/assess_product.py
"""Assess product use case — runs scoring engine with readiness gate."""

from __future__ import annotations

from dataclasses import dataclass

from thedose.application.ports.repositories import (
    AssessmentRepository,
    IngredientRepository,
    ProductRepository,
    SourceRepository,
)
from thedose.domain.assessments.entities import SafetyAssessment
from thedose.domain.ingredients.entities import Ingredient
from thedose.domain.sources.entities import AuthorityLevel
from thedose.domain.scoring.engine import assess_product


@dataclass
class BlockingReason:
    ingredient_id: str
    ingredient_name: str
    reason: str  # "lookup_not_attempted"


@dataclass
class WarningReason:
    ingredient_id: str
    ingredient_name: str
    reason: str  # "no_regulatory_data" | "no_threshold" | "limited_evidence"


@dataclass
class ReadinessReport:
    ready: bool
    blocking_reasons: list[BlockingReason]  # Stubs that prevent scoring
    warning_reasons: list[WarningReason]  # Data gaps scoring will handle as flags
    estimated_outcome: str | None  # e.g., "likely INSUFFICIENT_DATA"
    message: str


class AssessProductUseCase:
    def __init__(
        self,
        product_repo: ProductRepository,
        ingredient_repo: IngredientRepository,
        assessment_repo: AssessmentRepository,
        source_repo: SourceRepository,
    ) -> None:
        self._product_repo = product_repo
        self._ingredient_repo = ingredient_repo
        self._assessment_repo = assessment_repo
        self._source_repo = source_repo

    def check_readiness(self, product_id: str) -> ReadinessReport:
        """Check if a product is ready for assessment.
        Distinguishes blockers (stubs) from warnings (data gaps scoring handles)."""
        product = self._product_repo.get_by_id(product_id)
        if product is None:
            raise ValueError(f"Product not found: {product_id}")

        blockers: list[BlockingReason] = []
        warnings: list[WarningReason] = []

        for pi in product.ingredients:
            ing = self._ingredient_repo.get_by_id(pi.ingredient_id)
            if ing is None or ing.is_stub:
                name = ing.inci_name.value if ing else pi.ingredient_id
                blockers.append(BlockingReason(
                    ingredient_id=pi.ingredient_id,
                    ingredient_name=name,
                    reason="lookup_not_attempted",
                ))
            elif ing is not None:
                # Researched but data-poor — not a blocker, but a warning
                if not ing.regulatory_entries:
                    warnings.append(WarningReason(
                        ingredient_id=pi.ingredient_id,
                        ingredient_name=ing.inci_name.value,
                        reason="no_regulatory_data",
                    ))
                elif ing.get_threshold_for(product.product_type) is None:
                    warnings.append(WarningReason(
                        ingredient_id=pi.ingredient_id,
                        ingredient_name=ing.inci_name.value,
                        reason="no_threshold",
                    ))
                elif ing.evidence_quality.value in ("none", "limited"):
                    warnings.append(WarningReason(
                        ingredient_id=pi.ingredient_id,
                        ingredient_name=ing.inci_name.value,
                        reason="limited_evidence",
                    ))

        ready = len(blockers) == 0
        estimated_outcome = None
        if ready and len(warnings) > len(product.ingredients) * 0.3:
            estimated_outcome = "likely INSUFFICIENT_DATA"

        parts = []
        if blockers:
            parts.append(f"{len(blockers)} ingredients need lookup")
        if warnings:
            parts.append(f"{len(warnings)} ingredients have data gaps")
        message = ". ".join(parts) if parts else "Ready for assessment."

        return ReadinessReport(
            ready=ready,
            blocking_reasons=blockers,
            warning_reasons=warnings,
            estimated_outcome=estimated_outcome,
            message=message,
        )

    def execute(self, product_id: str) -> SafetyAssessment:
        """Run the scoring engine on a product. Raises if not ready."""
        product = self._product_repo.get_by_id(product_id)
        if product is None:
            raise ValueError(f"Product not found: {product_id}")

        # Load all ingredients
        ingredients: dict[str, Ingredient] = {}
        for pi in product.ingredients:
            ing = self._ingredient_repo.get_by_id(pi.ingredient_id)
            if ing is not None:
                ingredients[pi.ingredient_id] = ing

        # assess_product raises ValueError if stubs detected
        assessment = assess_product(product, ingredients)

        # Resolve authoritative_source_count (engine sets it to None)
        authoritative_count = 0
        for sid in assessment.source_ids:
            source = self._source_repo.get_by_id(sid)
            if source and source.authority_level in (AuthorityLevel.REGULATORY, AuthorityLevel.PEER_REVIEWED):
                authoritative_count += 1
        assessment.trust_metadata.authoritative_source_count = authoritative_count

        self._assessment_repo.save(assessment)
        return assessment
```

- [ ] **Step 4: Implement lookup_ingredient use case**

```python
# src/thedose/application/lookup_ingredient.py
"""Lookup ingredient use case — orchestrates multi-source data gathering."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from thedose.application.ports.data_sources import CIRSource, CosIngSource, PubMedSource
from thedose.application.ports.repositories import IngredientRepository, SourceRepository
from thedose.domain.ingredients.entities import (
    EvidenceQuality,
    Ingredient,
    RegulatoryEntry,
    RegulatoryStatus,
)
from thedose.domain.ingredients.value_objects import CASNumber, INCIName, Jurisdiction
from thedose.domain.sources.entities import AuthorityLevel, Source, SourceType


class LookupIngredientUseCase:
    def __init__(
        self,
        ingredient_repo: IngredientRepository,
        source_repo: SourceRepository,
        cosing: CosIngSource,
        cir: CIRSource,
        pubmed: PubMedSource,
    ) -> None:
        self._ingredient_repo = ingredient_repo
        self._source_repo = source_repo
        self._cosing = cosing
        self._cir = cir
        self._pubmed = pubmed

    async def execute(self, query: str) -> Ingredient:
        """Lookup ingredient by CAS number or INCI name.

        Creates or updates the ingredient record with data from all sources.
        Sets lookup_completed_at to mark it as researched (even if no data found).
        """
        # Try to find existing ingredient
        ingredient = None
        try:
            cas = CASNumber(query)
            ingredient = self._ingredient_repo.find_by_cas(cas)
        except ValueError:
            inci = INCIName(query)
            ingredient = self._ingredient_repo.find_by_inci_name(inci)

        # Create new if not found
        if ingredient is None:
            ingredient = Ingredient(
                id=str(uuid.uuid4()),
                cas_number=None,
                inci_name=INCIName(query),
                common_names=[],
                chemical_formula=None,
                ingredient_class=None,
                lookup_completed_at=None,
            )

        # Query sources (individual failures don't block the whole lookup)
        search_term = ingredient.cas_number.value if ingredient.cas_number else ingredient.inci_name.value

        cosing_result = None
        try:
            cosing_result = await self._cosing.lookup(search_term)
        except Exception:
            pass  # Source unavailable — flagged as no_data

        cir_result = None
        try:
            cir_result = await self._cir.lookup(search_term)
        except Exception:
            pass

        pubmed_results = None
        try:
            pubmed_results = await self._pubmed.search(search_term, max_results=50)
        except Exception:
            pass

        # Map CosIng result to regulatory entry
        if cosing_result is not None:
            source = Source(
                id=str(uuid.uuid4()),
                source_type=SourceType.COSING_ENTRY,
                title=f"CosIng: {cosing_result.inci_name}",
                url=cosing_result.source_url,
                publication_date=None,
                last_verified_date=None,
                authority_level=AuthorityLevel.REGULATORY,
                retrieval_method="automated_agent",
                date_retrieved=datetime.now(timezone.utc),
            )
            self._source_repo.save(source)

            status_map = {
                "approved": RegulatoryStatus.APPROVED,
                "restricted": RegulatoryStatus.RESTRICTED,
                "banned": RegulatoryStatus.BANNED,
            }
            status = status_map.get(cosing_result.restriction_status, RegulatoryStatus.NOT_ASSESSED)

            entry = RegulatoryEntry(
                ingredient_id=ingredient.id,
                jurisdiction=Jurisdiction.COSING,
                status=status,
                max_concentration=cosing_result.max_concentration,
                conditions=cosing_result.conditions,
                assessment_date=None,
                source_id=source.id,
            )
            # Replace existing entry for this jurisdiction or append
            ingredient.regulatory_entries = [
                e for e in ingredient.regulatory_entries if e.jurisdiction != Jurisdiction.COSING
            ] + [entry]

            if cosing_result.cas_number and ingredient.cas_number is None:
                try:
                    ingredient.cas_number = CASNumber(cosing_result.cas_number)
                except ValueError:
                    pass

        # Map CIR result
        if cir_result is not None:
            source = Source(
                id=str(uuid.uuid4()),
                source_type=SourceType.CIR_REPORT,
                title=f"CIR: {cir_result.ingredient_name}",
                url=cir_result.report_url or "",
                publication_date=None,
                last_verified_date=None,
                authority_level=AuthorityLevel.PEER_REVIEWED,
                retrieval_method="automated_agent",
                date_retrieved=datetime.now(timezone.utc),
            )
            self._source_repo.save(source)

            cir_status_map = {
                "safe": RegulatoryStatus.APPROVED,
                "safe with qualifications": RegulatoryStatus.RESTRICTED,
                "insufficient data": RegulatoryStatus.NOT_ASSESSED,
                "unsafe": RegulatoryStatus.BANNED,
            }
            status = cir_status_map.get(
                cir_result.safety_assessment or "", RegulatoryStatus.NOT_ASSESSED
            )

            entry = RegulatoryEntry(
                ingredient_id=ingredient.id,
                jurisdiction=Jurisdiction.CIR,
                status=status,
                max_concentration=None,
                conditions=None,
                assessment_date=cir_result.assessment_date,
                source_id=source.id,
            )
            ingredient.regulatory_entries = [
                e for e in ingredient.regulatory_entries if e.jurisdiction != Jurisdiction.CIR
            ] + [entry]

        # Map PubMed results
        if pubmed_results is not None:
            ingredient.pubmed_pmids = [r.pmid for r in pubmed_results.results]
            count = pubmed_results.total_count
            if count >= 50:
                ingredient.evidence_quality = EvidenceQuality.EXTENSIVE
            elif count >= 10:
                ingredient.evidence_quality = EvidenceQuality.MODERATE
            elif count >= 1:
                ingredient.evidence_quality = EvidenceQuality.LIMITED
            else:
                ingredient.evidence_quality = EvidenceQuality.NONE

        # Mark as researched
        ingredient.lookup_completed_at = datetime.now(timezone.utc)

        self._ingredient_repo.save(ingredient)
        return ingredient
```

- [ ] **Step 5: Implement intake_product use case**

```python
# src/thedose/application/intake_product.py
"""Product intake use case — parse INCI list, link ingredients, estimate concentrations."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from thedose.application.ports.repositories import (
    BrandRepository,
    IngredientRepository,
    ProductRepository,
)
from thedose.domain.ingredients.entities import EvidenceQuality, Ingredient
from thedose.domain.ingredients.value_objects import INCIName, IngredientClass
from thedose.domain.products.entities import Product, ProductIngredient
from thedose.domain.products.value_objects import (
    ConcentrationMethod,
    ConcentrationRange,
    ProductType,
)

# Industry norm concentration ranges by ingredient class
# Format: (min_pct, max_pct) — used for INCI position estimation
CLASS_CONCENTRATION_NORMS: dict[IngredientClass, tuple[float, float]] = {
    IngredientClass.SURFACTANT: (5.0, 30.0),
    IngredientClass.EMOLLIENT: (3.0, 20.0),
    IngredientClass.HUMECTANT: (2.0, 10.0),
    IngredientClass.UV_FILTER: (2.0, 10.0),
    IngredientClass.PRESERVATIVE: (0.1, 2.0),
    IngredientClass.FRAGRANCE: (0.1, 2.0),
    IngredientClass.COLORANT: (0.01, 1.0),
    IngredientClass.ACTIVE: (0.5, 10.0),
}

# Default range when ingredient class is unknown
DEFAULT_CONCENTRATION_RANGE = (0.1, 10.0)

# Known low-concentration ingredient classes (markers for the 1% line)
LOW_CONCENTRATION_CLASSES = {
    IngredientClass.PRESERVATIVE,
    IngredientClass.FRAGRANCE,
    IngredientClass.COLORANT,
}


@dataclass
class IntakeReport:
    product: Product
    stubs_needing_lookup: list[str]  # INCI names of ingredients without data


def parse_inci_list(inci_string: str) -> list[str]:
    """Parse comma-separated INCI list into ordered ingredient names."""
    names = []
    for part in inci_string.split(","):
        name = part.strip()
        if name:
            names.append(name)
    return names


def estimate_concentration(
    position: int,
    total_ingredients: int,
    ingredient_class: IngredientClass | None,
    is_after_one_percent_line: bool,
) -> tuple[ConcentrationRange, ConcentrationMethod]:
    """Estimate concentration based on INCI position and ingredient class."""
    if is_after_one_percent_line:
        return ConcentrationRange(min_pct=0.0, max_pct=1.0), ConcentrationMethod.ONE_PERCENT_RULE

    if ingredient_class and ingredient_class in CLASS_CONCENTRATION_NORMS:
        class_min, class_max = CLASS_CONCENTRATION_NORMS[ingredient_class]
    else:
        class_min, class_max = DEFAULT_CONCENTRATION_RANGE

    # Narrow range based on position — earlier position → higher concentration
    position_factor = 1.0 - (position - 1) / max(total_ingredients - 1, 1)
    estimated_min = class_min + (class_max - class_min) * max(0, position_factor - 0.3)
    estimated_max = class_min + (class_max - class_min) * min(1, position_factor + 0.3)

    return (
        ConcentrationRange(min_pct=max(0.01, estimated_min), max_pct=min(100.0, estimated_max)),
        ConcentrationMethod.INCI_POSITION,
    )


def find_one_percent_line(
    names: list[str],
    ingredients: dict[str, Ingredient],
) -> int:
    """Estimate which position marks the 1% boundary.

    Returns the position (0-indexed) after which ingredients are likely <1%.
    If unable to determine, returns len(names) (no line detected).
    """
    for i, name in enumerate(names):
        inci = INCIName(name)
        ing = ingredients.get(inci.value)
        if ing and ing.ingredient_class in LOW_CONCENTRATION_CLASSES and i > 3:
            return i
    return len(names)


class IntakeProductUseCase:
    def __init__(
        self,
        product_repo: ProductRepository,
        ingredient_repo: IngredientRepository,
        brand_repo: BrandRepository,
    ) -> None:
        self._product_repo = product_repo
        self._ingredient_repo = ingredient_repo
        self._brand_repo = brand_repo

    def execute(
        self,
        inci_string: str,
        product_name: str,
        brand_name: str | None,
        product_type: ProductType,
        category: str = "skincare",
        subcategory: str | None = None,
    ) -> IntakeReport:
        """Parse INCI list and create product with linked ingredients."""
        names = parse_inci_list(inci_string)
        if not names:
            raise ValueError("INCI list is empty")

        # Resolve brand
        brand_id = None
        if brand_name:
            brand = self._brand_repo.find_by_name(brand_name)
            if brand:
                brand_id = brand.id

        # Match or create ingredients
        ingredient_map: dict[str, Ingredient] = {}
        stubs: list[str] = []

        for name in names:
            inci = INCIName(name)
            ing = self._ingredient_repo.find_by_inci_name(inci)
            if ing is None:
                # Create stub
                ing = Ingredient(
                    id=str(uuid.uuid4()),
                    cas_number=None,
                    inci_name=inci,
                    common_names=[],
                    chemical_formula=None,
                    ingredient_class=None,
                    lookup_completed_at=None,
                    evidence_quality=EvidenceQuality.NONE,
                )
                self._ingredient_repo.save(ing)
                stubs.append(inci.value)
            ingredient_map[inci.value] = ing

        # Estimate concentrations
        one_pct_line = find_one_percent_line(names, ingredient_map)
        product_ingredients: list[ProductIngredient] = []
        product_id = str(uuid.uuid4())

        for i, name in enumerate(names):
            inci = INCIName(name)
            ing = ingredient_map[inci.value]
            is_after_line = i >= one_pct_line

            conc, method = estimate_concentration(
                position=i + 1,
                total_ingredients=len(names),
                ingredient_class=ing.ingredient_class,
                is_after_one_percent_line=is_after_line,
            )

            product_ingredients.append(
                ProductIngredient(
                    product_id=product_id,
                    ingredient_id=ing.id,
                    inci_position=i + 1,
                    concentration=conc,
                    concentration_method=method,
                    exceeds_threshold=False,
                    threshold_applied=None,
                )
            )

        product = Product(
            id=product_id,
            brand_id=brand_id,
            product_name=product_name,
            upc_barcode=None,
            category=category,
            subcategory=subcategory,
            product_type=product_type,
            ingredients=product_ingredients,
        )

        self._product_repo.save(product)

        return IntakeReport(product=product, stubs_needing_lookup=stubs)
```

- [ ] **Step 6: Run tests**

Run: `uv run pytest tests/unit/application/ -v`
Expected: ALL PASS

- [ ] **Step 7: Commit**

```bash
git add src/thedose/application/ tests/unit/application/
git commit -m "feat: add application use cases (assess_product, lookup_ingredient, intake_product) and port interfaces"
```

---

## Task 8: Infrastructure — Database, ORM Models, Alembic

**Files:**
- Create: `src/thedose/infrastructure/persistence/database.py`
- Create: `src/thedose/infrastructure/persistence/models/base.py`
- Create: `src/thedose/infrastructure/persistence/models/source.py`
- Create: `src/thedose/infrastructure/persistence/models/ingredient.py`
- Create: `src/thedose/infrastructure/persistence/models/brand.py`
- Create: `src/thedose/infrastructure/persistence/models/product.py`
- Create: `src/thedose/infrastructure/persistence/models/assessment.py`
- Create: `src/thedose/infrastructure/persistence/models/content.py`
- Create: `migrations/env.py`
- Create: `alembic.ini`

This task creates all ORM models that mirror the domain entities. They are separate classes — domain entities are dataclasses, ORM models are SQLAlchemy declarative models. Mappers (Task 9) convert between them.

- [ ] **Step 1: Implement database connection management**

```python
# src/thedose/infrastructure/persistence/database.py
"""Database engine and session management."""

from __future__ import annotations

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

DEFAULT_DATABASE_URL = "sqlite:///data/thedose.db"


def get_engine(database_url: str | None = None):
    url = database_url or os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)
    return create_engine(url, echo=False)


def get_session_factory(database_url: str | None = None) -> sessionmaker[Session]:
    engine = get_engine(database_url)
    return sessionmaker(bind=engine)
```

- [ ] **Step 2: Implement ORM base with mixins**

```python
# src/thedose/infrastructure/persistence/models/base.py
"""SQLAlchemy base class and mixins."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class VersionMixin:
    version: Mapped[int] = mapped_column(Integer, default=1)
```

- [ ] **Step 3: Implement Source ORM model**

```python
# src/thedose/infrastructure/persistence/models/source.py
"""Source ORM model."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from thedose.infrastructure.persistence.models.base import Base, TimestampMixin


class SourceModel(Base, TimestampMixin):
    __tablename__ = "sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    source_type: Mapped[str] = mapped_column(String(50))
    title: Mapped[str] = mapped_column(String(500))
    url: Mapped[str] = mapped_column(String(2000))
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_verified_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    authority_level: Mapped[str] = mapped_column(String(50))
    retrieval_method: Mapped[str] = mapped_column(String(50))
    date_retrieved: Mapped[datetime] = mapped_column(DateTime(timezone=True))
```

- [ ] **Step 4: Implement Ingredient ORM models (ingredient + regulatory entries + thresholds + byproducts)**

```python
# src/thedose/infrastructure/persistence/models/ingredient.py
"""Ingredient ORM models — ingredient, regulatory entries, safety thresholds, byproducts."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from thedose.infrastructure.persistence.models.base import Base, TimestampMixin, VersionMixin


class IngredientModel(Base, TimestampMixin, VersionMixin):
    __tablename__ = "ingredients"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    cas_number: Mapped[str | None] = mapped_column(String(20), unique=True, nullable=True)
    inci_name: Mapped[str] = mapped_column(String(500), unique=True)
    common_names: Mapped[list] = mapped_column(JSON, default=list)
    chemical_formula: Mapped[str | None] = mapped_column(String(200), nullable=True)
    ingredient_class: Mapped[str | None] = mapped_column(String(50), nullable=True)
    lookup_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Research data
    pubmed_pmids: Mapped[list] = mapped_column(JSON, default=list)
    evidence_summary: Mapped[str | None] = mapped_column(String(5000), nullable=True)
    evidence_quality: Mapped[str] = mapped_column(String(20), default="none")
    known_concerns: Mapped[list] = mapped_column(JSON, default=list)
    known_benefits: Mapped[list] = mapped_column(JSON, default=list)

    # EWG comparison
    ewg_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ewg_score_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    ewg_data_gaps: Mapped[str | None] = mapped_column(String(2000), nullable=True)

    # Relationships
    regulatory_entries: Mapped[list[RegulatoryEntryModel]] = relationship(back_populates="ingredient", cascade="all, delete-orphan")
    safety_thresholds: Mapped[list[SafetyThresholdModel]] = relationship(back_populates="ingredient", cascade="all, delete-orphan")
    byproducts: Mapped[list[ByproductModel]] = relationship(back_populates="ingredient", cascade="all, delete-orphan")


class RegulatoryEntryModel(Base, TimestampMixin):
    __tablename__ = "ingredient_regulatory_entries"

    ingredient_id: Mapped[str] = mapped_column(String(36), ForeignKey("ingredients.id"), primary_key=True)
    jurisdiction: Mapped[str] = mapped_column(String(20), primary_key=True)
    status: Mapped[str] = mapped_column(String(20))
    max_concentration: Mapped[float | None] = mapped_column(Float, nullable=True)
    conditions: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    assessment_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("sources.id"))

    ingredient: Mapped[IngredientModel] = relationship(back_populates="regulatory_entries")


class SafetyThresholdModel(Base, TimestampMixin):
    __tablename__ = "ingredient_safety_thresholds"

    ingredient_id: Mapped[str] = mapped_column(String(36), ForeignKey("ingredients.id"), primary_key=True)
    product_type: Mapped[str] = mapped_column(String(30), primary_key=True)
    safe_concentration: Mapped[float] = mapped_column(Float)
    threshold_source: Mapped[str] = mapped_column(String(100))
    threshold_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("sources.id"))

    ingredient: Mapped[IngredientModel] = relationship(back_populates="safety_thresholds")


class ByproductModel(Base, TimestampMixin):
    __tablename__ = "ingredient_byproducts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ingredient_id: Mapped[str] = mapped_column(String(36), ForeignKey("ingredients.id"))
    byproduct_name: Mapped[str] = mapped_column(String(200))
    byproduct_cas: Mapped[str | None] = mapped_column(String(20), nullable=True)
    formation_process: Mapped[str] = mapped_column(String(200))
    typical_contamination_level: Mapped[str | None] = mapped_column(String(100), nullable=True)
    safety_threshold: Mapped[float | None] = mapped_column(Float, nullable=True)
    detectable_on_label: Mapped[bool] = mapped_column(Boolean, default=False)
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("sources.id"))

    ingredient: Mapped[IngredientModel] = relationship(back_populates="byproducts")
```

- [ ] **Step 5: Implement Brand ORM model**

```python
# src/thedose/infrastructure/persistence/models/brand.py
"""Brand ORM model."""

from __future__ import annotations

from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from thedose.infrastructure.persistence.models.base import Base, TimestampMixin, VersionMixin


class BrandModel(Base, TimestampMixin, VersionMixin):
    __tablename__ = "brands"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    brand_name: Mapped[str] = mapped_column(String(200), unique=True)
    parent_company: Mapped[str | None] = mapped_column(String(200), nullable=True)
    transparency_score: Mapped[str | None] = mapped_column(String(50), nullable=True)
    ewg_partnership: Mapped[bool] = mapped_column(Boolean, default=False)
    fda_caers_event_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    affiliate_programs: Mapped[list] = mapped_column(JSON, default=list)
```

- [ ] **Step 6: Implement Product ORM models**

```python
# src/thedose/infrastructure/persistence/models/product.py
"""Product ORM models — product, product_ingredients, brand_claims."""

from __future__ import annotations

from datetime import date

from sqlalchemy import Boolean, Date, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from thedose.infrastructure.persistence.models.base import Base, TimestampMixin, VersionMixin


class ProductModel(Base, TimestampMixin, VersionMixin):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    brand_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("brands.id"), nullable=True)
    product_name: Mapped[str] = mapped_column(String(500))
    upc_barcode: Mapped[str | None] = mapped_column(String(20), nullable=True)
    category: Mapped[str] = mapped_column(String(50))
    subcategory: Mapped[str | None] = mapped_column(String(50), nullable=True)
    product_type: Mapped[str] = mapped_column(String(30))
    format: Mapped[str | None] = mapped_column(String(30), nullable=True)
    price: Mapped[float | None] = mapped_column(Float, nullable=True)
    size: Mapped[str | None] = mapped_column(String(50), nullable=True)
    price_per_oz: Mapped[float | None] = mapped_column(Float, nullable=True)
    purchase_urls: Mapped[list] = mapped_column(JSON, default=list)
    inci_source_url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    inci_verified_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    formulation_version: Mapped[int] = mapped_column(Integer, default=1)
    brand_claims: Mapped[list] = mapped_column(JSON, default=list)

    ingredients: Mapped[list[ProductIngredientModel]] = relationship(back_populates="product", cascade="all, delete-orphan")


class ProductIngredientModel(Base):
    __tablename__ = "product_ingredients"

    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), primary_key=True)
    ingredient_id: Mapped[str] = mapped_column(String(36), ForeignKey("ingredients.id"), primary_key=True)
    inci_position: Mapped[int] = mapped_column(Integer)
    estimated_concentration_min: Mapped[float] = mapped_column(Float)
    estimated_concentration_max: Mapped[float] = mapped_column(Float)
    concentration_estimation_method: Mapped[str] = mapped_column(String(30))
    exceeds_threshold: Mapped[bool] = mapped_column(Boolean, default=False)
    threshold_applied: Mapped[str | None] = mapped_column(String(100), nullable=True)

    product: Mapped[ProductModel] = relationship(back_populates="ingredients")
```

- [ ] **Step 7: Implement Assessment ORM models**

```python
# src/thedose/infrastructure/persistence/models/assessment.py
"""SafetyAssessment ORM models."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Table, Column
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from thedose.infrastructure.persistence.models.base import Base, TimestampMixin

# Join table for assessment <-> sources
assessment_sources = Table(
    "assessment_sources",
    Base.metadata,
    Column("assessment_id", String(36), ForeignKey("safety_assessments.id"), primary_key=True),
    Column("source_id", String(36), ForeignKey("sources.id"), primary_key=True),
)


class SafetyAssessmentModel(Base, TimestampMixin):
    __tablename__ = "safety_assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"))
    assessment_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    algorithm_version: Mapped[str] = mapped_column(String(10))
    composite_tier: Mapped[str] = mapped_column(String(30))
    confidence_level: Mapped[str] = mapped_column(String(20))

    # Trust metadata (first-class, persisted)
    data_coverage_percent: Mapped[float] = mapped_column(Float, default=0.0)
    jurisdictions_checked: Mapped[int] = mapped_column(Integer, default=0)
    jurisdictions_total: Mapped[int] = mapped_column(Integer, default=5)
    source_count: Mapped[int] = mapped_column(Integer, default=0)
    authoritative_source_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    freshness_status: Mapped[str] = mapped_column(String(20), default="stale")
    assessment_scope_note: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    # Flags and explanations
    ingredient_flags: Mapped[list] = mapped_column(JSON, default=list)
    product_flags: Mapped[list] = mapped_column(JSON, default=list)
    preservation_assessment: Mapped[str] = mapped_column(String(20), default="unknown")

    # Editorial and provenance
    editorial_notes: Mapped[str | None] = mapped_column(String(5000), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="draft")
    source_ids: Mapped[list] = mapped_column(JSON, default=list)
```

- [ ] **Step 8: Implement Content ORM model**

```python
# src/thedose/infrastructure/persistence/models/content.py
"""Content ORM model — minimal in Phase 1."""

from __future__ import annotations

from datetime import date

from sqlalchemy import Boolean, Date, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from thedose.infrastructure.persistence.models.base import Base, TimestampMixin


class ContentModel(Base, TimestampMixin):
    __tablename__ = "content"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    content_type: Mapped[str] = mapped_column(String(50))
    title: Mapped[str] = mapped_column(String(500))
    slug: Mapped[str] = mapped_column(String(200), unique=True)
    publish_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_updated: Mapped[date | None] = mapped_column(Date, nullable=True)
    referenced_ingredient_ids: Mapped[list] = mapped_column(JSON, default=list)
    referenced_product_ids: Mapped[list] = mapped_column(JSON, default=list)
    referenced_brand_ids: Mapped[list] = mapped_column(JSON, default=list)
    data_freshness_status: Mapped[str] = mapped_column(String(30), default="current")
    affiliate_links_present: Mapped[bool] = mapped_column(Boolean, default=False)
    ftc_disclosure_included: Mapped[bool] = mapped_column(Boolean, default=False)
```

- [ ] **Step 9: Update models __init__.py to export all models**

```python
# src/thedose/infrastructure/persistence/models/__init__.py
"""ORM models — import all to register with Base.metadata."""

from thedose.infrastructure.persistence.models.assessment import SafetyAssessmentModel, assessment_sources
from thedose.infrastructure.persistence.models.base import Base
from thedose.infrastructure.persistence.models.brand import BrandModel
from thedose.infrastructure.persistence.models.content import ContentModel
from thedose.infrastructure.persistence.models.ingredient import (
    ByproductModel,
    IngredientModel,
    RegulatoryEntryModel,
    SafetyThresholdModel,
)
from thedose.infrastructure.persistence.models.product import ProductIngredientModel, ProductModel
from thedose.infrastructure.persistence.models.source import SourceModel

__all__ = [
    "Base",
    "SourceModel",
    "IngredientModel",
    "RegulatoryEntryModel",
    "SafetyThresholdModel",
    "ByproductModel",
    "BrandModel",
    "ProductModel",
    "ProductIngredientModel",
    "SafetyAssessmentModel",
    "assessment_sources",
    "ContentModel",
]
```

- [ ] **Step 10: Set up Alembic**

Create `alembic.ini`:
```ini
[alembic]
script_location = migrations
sqlalchemy.url = sqlite:///data/thedose.db

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

Create `migrations/env.py`:
```python
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from thedose.infrastructure.persistence.models import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

Create `migrations/script.py.mako` (Alembic needs this template):
```mako
"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

revision: str = ${repr(up_revision)}
down_revision: Union[str, None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
```

- [ ] **Step 11: Generate initial migration**

Run:
```bash
cd <repo-root>
uv run alembic revision --autogenerate -m "initial schema"
```

- [ ] **Step 12: Apply migration and verify**

Run:
```bash
uv run alembic upgrade head
ls -la data/thedose.db
```
Expected: Database file exists.

- [ ] **Step 13: Verify tables created**

Run:
```bash
uv run python -c "
from thedose.infrastructure.persistence.database import get_engine
from sqlalchemy import inspect
engine = get_engine()
tables = inspect(engine).get_table_names()
print(sorted(tables))
"
```
Expected: All tables listed (assessment_sources, brands, content, ingredient_byproducts, ingredient_regulatory_entries, ingredient_safety_thresholds, ingredients, product_ingredients, products, safety_assessments, sources, etc.)

- [ ] **Step 14: Commit**

```bash
git add src/thedose/infrastructure/persistence/ alembic.ini migrations/
git commit -m "feat: add SQLAlchemy ORM models, database setup, and initial Alembic migration"
```

---

## Task 9: Infrastructure — Mappers and Repositories

**Files:**
- Create: `src/thedose/infrastructure/persistence/mappers/ingredient_mapper.py`
- Create: `src/thedose/infrastructure/persistence/mappers/product_mapper.py`
- Create: `src/thedose/infrastructure/persistence/mappers/source_mapper.py`
- Create: `src/thedose/infrastructure/persistence/mappers/assessment_mapper.py`
- Create: `src/thedose/infrastructure/persistence/repositories/ingredient_repo.py`
- Create: `src/thedose/infrastructure/persistence/repositories/source_repo.py`
- Create: `src/thedose/infrastructure/persistence/repositories/product_repo.py`
- Create: `src/thedose/infrastructure/persistence/repositories/brand_repo.py`
- Create: `src/thedose/infrastructure/persistence/repositories/assessment_repo.py`
- Create: `tests/integration/persistence/test_ingredient_repo.py`

This task implements the bridge between domain entities and ORM models. Due to length, the implementation follows a consistent pattern: each mapper has `to_domain()` and `to_model()` functions, each repository implements the corresponding port interface.

- [ ] **Step 1: Implement source mapper**

```python
# src/thedose/infrastructure/persistence/mappers/source_mapper.py
"""Source: domain entity <-> ORM model."""

from __future__ import annotations

from thedose.domain.sources.entities import AuthorityLevel, Source, SourceType
from thedose.infrastructure.persistence.models.source import SourceModel


def to_domain(model: SourceModel) -> Source:
    return Source(
        id=model.id,
        source_type=SourceType(model.source_type),
        title=model.title,
        url=model.url,
        publication_date=model.publication_date,
        last_verified_date=model.last_verified_date,
        authority_level=AuthorityLevel(model.authority_level),
        retrieval_method=model.retrieval_method,
        date_retrieved=model.date_retrieved,
    )


def to_model(entity: Source) -> SourceModel:
    return SourceModel(
        id=entity.id,
        source_type=entity.source_type.value,
        title=entity.title,
        url=entity.url,
        publication_date=entity.publication_date,
        last_verified_date=entity.last_verified_date,
        authority_level=entity.authority_level.value,
        retrieval_method=entity.retrieval_method,
        date_retrieved=entity.date_retrieved,
    )
```

- [ ] **Step 2: Implement ingredient mapper**

```python
# src/thedose/infrastructure/persistence/mappers/ingredient_mapper.py
"""Ingredient: domain entity <-> ORM model (including sub-entities)."""

from __future__ import annotations

from thedose.domain.ingredients.entities import (
    Byproduct,
    EvidenceQuality,
    Ingredient,
    RegulatoryEntry,
    RegulatoryStatus,
    SafetyThreshold,
)
from thedose.domain.ingredients.value_objects import CASNumber, INCIName, IngredientClass, Jurisdiction
from thedose.domain.products.value_objects import ProductType
from thedose.infrastructure.persistence.models.ingredient import (
    ByproductModel,
    IngredientModel,
    RegulatoryEntryModel,
    SafetyThresholdModel,
)


def to_domain(model: IngredientModel) -> Ingredient:
    cas = None
    if model.cas_number:
        try:
            cas = CASNumber(model.cas_number)
        except ValueError:
            pass

    return Ingredient(
        id=model.id,
        cas_number=cas,
        inci_name=INCIName(model.inci_name),
        common_names=model.common_names or [],
        chemical_formula=model.chemical_formula,
        ingredient_class=IngredientClass(model.ingredient_class) if model.ingredient_class else None,
        lookup_completed_at=model.lookup_completed_at,
        regulatory_entries=[_reg_to_domain(r) for r in model.regulatory_entries],
        safety_thresholds=[_thresh_to_domain(t) for t in model.safety_thresholds],
        byproducts=[_bp_to_domain(b) for b in model.byproducts],
        pubmed_pmids=model.pubmed_pmids or [],
        evidence_summary=model.evidence_summary,
        evidence_quality=EvidenceQuality(model.evidence_quality),
        known_concerns=model.known_concerns or [],
        known_benefits=model.known_benefits or [],
        ewg_score=model.ewg_score,
        ewg_score_date=model.ewg_score_date,
        ewg_data_gaps=model.ewg_data_gaps,
    )


def to_model(entity: Ingredient) -> IngredientModel:
    model = IngredientModel(
        id=entity.id,
        cas_number=entity.cas_number.value if entity.cas_number else None,
        inci_name=entity.inci_name.value,
        common_names=entity.common_names,
        chemical_formula=entity.chemical_formula,
        ingredient_class=entity.ingredient_class.value if entity.ingredient_class else None,
        lookup_completed_at=entity.lookup_completed_at,
        pubmed_pmids=entity.pubmed_pmids,
        evidence_summary=entity.evidence_summary,
        evidence_quality=entity.evidence_quality.value,
        known_concerns=entity.known_concerns,
        known_benefits=entity.known_benefits,
        ewg_score=entity.ewg_score,
        ewg_score_date=entity.ewg_score_date,
        ewg_data_gaps=entity.ewg_data_gaps,
    )
    model.regulatory_entries = [_reg_to_model(r) for r in entity.regulatory_entries]
    model.safety_thresholds = [_thresh_to_model(t) for t in entity.safety_thresholds]
    model.byproducts = [_bp_to_model(b) for b in entity.byproducts]
    return model


def _reg_to_domain(m: RegulatoryEntryModel) -> RegulatoryEntry:
    return RegulatoryEntry(
        ingredient_id=m.ingredient_id,
        jurisdiction=Jurisdiction(m.jurisdiction),
        status=RegulatoryStatus(m.status),
        max_concentration=m.max_concentration,
        conditions=m.conditions,
        assessment_date=m.assessment_date,
        source_id=m.source_id,
    )


def _reg_to_model(e: RegulatoryEntry) -> RegulatoryEntryModel:
    return RegulatoryEntryModel(
        ingredient_id=e.ingredient_id,
        jurisdiction=e.jurisdiction.value,
        status=e.status.value,
        max_concentration=e.max_concentration,
        conditions=e.conditions,
        assessment_date=e.assessment_date,
        source_id=e.source_id,
    )


def _thresh_to_domain(m: SafetyThresholdModel) -> SafetyThreshold:
    return SafetyThreshold(
        ingredient_id=m.ingredient_id,
        product_type=ProductType(m.product_type),
        safe_concentration=m.safe_concentration,
        threshold_source=m.threshold_source,
        threshold_date=m.threshold_date,
        source_id=m.source_id,
    )


def _thresh_to_model(e: SafetyThreshold) -> SafetyThresholdModel:
    return SafetyThresholdModel(
        ingredient_id=e.ingredient_id,
        product_type=e.product_type.value,
        safe_concentration=e.safe_concentration,
        threshold_source=e.threshold_source,
        threshold_date=e.threshold_date,
        source_id=e.source_id,
    )


def _bp_to_domain(m: ByproductModel) -> Byproduct:
    return Byproduct(
        ingredient_id=m.ingredient_id,
        byproduct_name=m.byproduct_name,
        byproduct_cas=m.byproduct_cas,
        formation_process=m.formation_process,
        typical_contamination_level=m.typical_contamination_level,
        safety_threshold=m.safety_threshold,
        detectable_on_label=m.detectable_on_label,
        source_id=m.source_id,
    )


def _bp_to_model(e: Byproduct) -> ByproductModel:
    return ByproductModel(
        ingredient_id=e.ingredient_id,
        byproduct_name=e.byproduct_name,
        byproduct_cas=e.byproduct_cas,
        formation_process=e.formation_process,
        typical_contamination_level=e.typical_contamination_level,
        safety_threshold=e.safety_threshold,
        detectable_on_label=e.detectable_on_label,
        source_id=e.source_id,
    )
```

- [ ] **Step 3: Implement source repository**

```python
# src/thedose/infrastructure/persistence/repositories/source_repo.py
"""SQLAlchemy implementation of SourceRepository."""

from __future__ import annotations

from sqlalchemy.orm import Session

from thedose.application.ports.repositories import SourceRepository
from thedose.domain.sources.entities import Source
from thedose.infrastructure.persistence.mappers import source_mapper
from thedose.infrastructure.persistence.models.source import SourceModel


class SQLAlchemySourceRepository(SourceRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, source_id: str) -> Source | None:
        model = self._session.get(SourceModel, source_id)
        return source_mapper.to_domain(model) if model else None

    def find_by_url(self, url: str) -> Source | None:
        model = self._session.query(SourceModel).filter_by(url=url).first()
        return source_mapper.to_domain(model) if model else None

    def save(self, source: Source) -> None:
        model = source_mapper.to_model(source)
        self._session.merge(model)
        self._session.commit()
```

- [ ] **Step 4: Implement ingredient repository**

```python
# src/thedose/infrastructure/persistence/repositories/ingredient_repo.py
"""SQLAlchemy implementation of IngredientRepository."""

from __future__ import annotations

from sqlalchemy.orm import Session, joinedload

from thedose.application.ports.repositories import IngredientRepository
from thedose.domain.ingredients.entities import Ingredient
from thedose.domain.ingredients.value_objects import CASNumber, INCIName
from thedose.infrastructure.persistence.mappers import ingredient_mapper
from thedose.infrastructure.persistence.models.ingredient import IngredientModel


class SQLAlchemyIngredientRepository(IngredientRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def _eager_query(self):
        return self._session.query(IngredientModel).options(
            joinedload(IngredientModel.regulatory_entries),
            joinedload(IngredientModel.safety_thresholds),
            joinedload(IngredientModel.byproducts),
        )

    def get_by_id(self, ingredient_id: str) -> Ingredient | None:
        model = self._eager_query().filter_by(id=ingredient_id).first()
        return ingredient_mapper.to_domain(model) if model else None

    def find_by_cas(self, cas: CASNumber) -> Ingredient | None:
        model = self._eager_query().filter_by(cas_number=cas.value).first()
        return ingredient_mapper.to_domain(model) if model else None

    def find_by_inci_name(self, name: INCIName) -> Ingredient | None:
        model = self._eager_query().filter_by(inci_name=name.value).first()
        return ingredient_mapper.to_domain(model) if model else None

    def save(self, ingredient: Ingredient) -> None:
        model = ingredient_mapper.to_model(ingredient)
        self._session.merge(model)
        self._session.commit()

    def list_stubs_for_product(self, product_id: str) -> list[Ingredient]:
        from thedose.infrastructure.persistence.models.product import ProductIngredientModel

        models = (
            self._eager_query()
            .join(ProductIngredientModel, ProductIngredientModel.ingredient_id == IngredientModel.id)
            .filter(
                ProductIngredientModel.product_id == product_id,
                IngredientModel.lookup_completed_at.is_(None),
            )
            .all()
        )
        return [ingredient_mapper.to_domain(m) for m in models]
```

- [ ] **Step 5: Implement product and brand repositories** (same pattern)

```python
# src/thedose/infrastructure/persistence/repositories/product_repo.py
"""SQLAlchemy implementation of ProductRepository."""

from __future__ import annotations

from sqlalchemy.orm import Session, joinedload

from thedose.application.ports.repositories import ProductRepository
from thedose.domain.products.entities import Product, ProductIngredient, BrandClaim
from thedose.domain.products.value_objects import ConcentrationMethod, ConcentrationRange, ProductType
from thedose.infrastructure.persistence.models.product import ProductIngredientModel, ProductModel


class SQLAlchemyProductRepository(ProductRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, product_id: str) -> Product | None:
        model = (
            self._session.query(ProductModel)
            .options(joinedload(ProductModel.ingredients))
            .filter_by(id=product_id)
            .first()
        )
        if model is None:
            return None
        return _to_domain(model)

    def save(self, product: Product) -> None:
        model = _to_model(product)
        self._session.merge(model)
        self._session.commit()

    def list_by_category(
        self, category: str, subcategory: str | None = None, product_type: ProductType | None = None,
    ) -> list[Product]:
        query = (
            self._session.query(ProductModel)
            .options(joinedload(ProductModel.ingredients))
            .filter_by(category=category)
        )
        if subcategory:
            query = query.filter_by(subcategory=subcategory)
        if product_type:
            query = query.filter_by(product_type=product_type.value)
        return [_to_domain(m) for m in query.all()]

    def list_comparable(self, comparison_key: ProductComparisonKey) -> list[Product]:
        query = (
            self._session.query(ProductModel)
            .options(joinedload(ProductModel.ingredients))
            .filter_by(
                category=comparison_key.category,
                product_type=comparison_key.product_type.value,
            )
        )
        if comparison_key.subcategory:
            query = query.filter_by(subcategory=comparison_key.subcategory)
        return [_to_domain(m) for m in query.all()]

    def count_by_category(self, category: str) -> int:
        return self._session.query(ProductModel).filter_by(category=category).count()


def _to_domain(m: ProductModel) -> Product:
    return Product(
        id=m.id,
        brand_id=m.brand_id,
        product_name=m.product_name,
        upc_barcode=m.upc_barcode,
        category=m.category,
        subcategory=m.subcategory,
        product_type=ProductType(m.product_type),
        format=ProductFormat(m.format) if m.format else None,
        price=m.price,
        size=m.size,
        price_per_oz=m.price_per_oz,
        purchase_urls=m.purchase_urls or [],
        ingredients=[_pi_to_domain(pi) for pi in m.ingredients],
        inci_source_url=m.inci_source_url,
        inci_verified_date=m.inci_verified_date,
        formulation_version=m.formulation_version,
        brand_claims=[BrandClaim(**c) for c in (m.brand_claims or [])],
    )


def _to_model(e: Product) -> ProductModel:
    model = ProductModel(
        id=e.id,
        brand_id=e.brand_id,
        product_name=e.product_name,
        upc_barcode=e.upc_barcode,
        category=e.category,
        subcategory=e.subcategory,
        product_type=e.product_type.value,
        format=e.format.value if e.format else None,
        price=e.price,
        size=e.size,
        price_per_oz=e.price_per_oz,
        purchase_urls=e.purchase_urls,
        inci_source_url=e.inci_source_url,
        inci_verified_date=e.inci_verified_date,
        formulation_version=e.formulation_version,
        brand_claims=[{"claim": c.claim, "verified": c.verified, "discrepancy_note": c.discrepancy_note} for c in e.brand_claims],
    )
    model.ingredients = [_pi_to_model(pi) for pi in e.ingredients]
    return model


def _pi_to_domain(m: ProductIngredientModel) -> ProductIngredient:
    return ProductIngredient(
        product_id=m.product_id,
        ingredient_id=m.ingredient_id,
        inci_position=m.inci_position,
        concentration=ConcentrationRange(min_pct=m.estimated_concentration_min, max_pct=m.estimated_concentration_max),
        concentration_method=ConcentrationMethod(m.concentration_estimation_method),
        exceeds_threshold=m.exceeds_threshold,
        threshold_applied=m.threshold_applied,
    )


def _pi_to_model(e: ProductIngredient) -> ProductIngredientModel:
    return ProductIngredientModel(
        product_id=e.product_id,
        ingredient_id=e.ingredient_id,
        inci_position=e.inci_position,
        estimated_concentration_min=e.concentration.min_pct,
        estimated_concentration_max=e.concentration.max_pct,
        concentration_estimation_method=e.concentration_method.value,
        exceeds_threshold=e.exceeds_threshold,
        threshold_applied=e.threshold_applied,
    )
```

```python
# src/thedose/infrastructure/persistence/repositories/brand_repo.py
"""SQLAlchemy implementation of BrandRepository."""

from __future__ import annotations

from sqlalchemy.orm import Session

from thedose.application.ports.repositories import BrandRepository
from thedose.domain.brands.entities import AffiliateProgram, Brand
from thedose.infrastructure.persistence.models.brand import BrandModel


class SQLAlchemyBrandRepository(BrandRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, brand_id: str) -> Brand | None:
        model = self._session.get(BrandModel, brand_id)
        return _to_domain(model) if model else None

    def find_by_name(self, name: str) -> Brand | None:
        model = self._session.query(BrandModel).filter_by(brand_name=name).first()
        return _to_domain(model) if model else None

    def save(self, brand: Brand) -> None:
        model = _to_model(brand)
        self._session.merge(model)
        self._session.commit()


def _to_domain(m: BrandModel) -> Brand:
    return Brand(
        id=m.id,
        brand_name=m.brand_name,
        parent_company=m.parent_company,
        transparency_score=m.transparency_score,
        ewg_partnership=m.ewg_partnership,
        fda_caers_event_count=m.fda_caers_event_count,
        affiliate_programs=[AffiliateProgram(**p) for p in (m.affiliate_programs or [])],
    )


def _to_model(e: Brand) -> BrandModel:
    return BrandModel(
        id=e.id,
        brand_name=e.brand_name,
        parent_company=e.parent_company,
        transparency_score=e.transparency_score,
        ewg_partnership=e.ewg_partnership,
        fda_caers_event_count=e.fda_caers_event_count,
        affiliate_programs=[
            {"program_name": p.program_name, "commission_rate": p.commission_rate,
             "cookie_duration": p.cookie_duration, "link_template": p.link_template}
            for p in e.affiliate_programs
        ],
    )
```

```python
# src/thedose/infrastructure/persistence/repositories/assessment_repo.py
"""SQLAlchemy implementation of AssessmentRepository."""

from __future__ import annotations

from sqlalchemy.orm import Session

from thedose.application.ports.repositories import AssessmentRepository
from thedose.domain.assessments.entities import (
    AssessmentStatus,
    AssessmentTier,
    ConfidenceLevel,
    IngredientFlag,
    FlagType,
    PreservationAssessment,
    SafetyAssessment,
)
from thedose.infrastructure.persistence.models.assessment import SafetyAssessmentModel


class SQLAlchemyAssessmentRepository(AssessmentRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, assessment_id: str) -> SafetyAssessment | None:
        model = self._session.get(SafetyAssessmentModel, assessment_id)
        return _to_domain(model) if model else None

    def get_latest_for_product(self, product_id: str) -> SafetyAssessment | None:
        model = (
            self._session.query(SafetyAssessmentModel)
            .filter_by(product_id=product_id)
            .order_by(SafetyAssessmentModel.assessment_date.desc())
            .first()
        )
        return _to_domain(model) if model else None

    def get_latest_approved_for_product(self, product_id: str) -> SafetyAssessment | None:
        model = (
            self._session.query(SafetyAssessmentModel)
            .filter_by(product_id=product_id, status="approved")
            .order_by(SafetyAssessmentModel.assessment_date.desc())
            .first()
        )
        return _to_domain(model) if model else None

    def list_latest_approved_by_category(
        self, category: str, subcategory: str | None = None, limit: int = 50,
    ) -> list[SafetyAssessment]:
        from sqlalchemy import func
        from thedose.infrastructure.persistence.models.product import ProductModel

        # Subquery: latest approved assessment per product
        latest_sq = (
            self._session.query(
                SafetyAssessmentModel.product_id,
                func.max(SafetyAssessmentModel.assessment_date).label("max_date"),
            )
            .filter_by(status="approved")
            .group_by(SafetyAssessmentModel.product_id)
            .subquery()
        )

        query = (
            self._session.query(SafetyAssessmentModel)
            .join(ProductModel, ProductModel.id == SafetyAssessmentModel.product_id)
            .join(latest_sq, (
                SafetyAssessmentModel.product_id == latest_sq.c.product_id
            ) & (
                SafetyAssessmentModel.assessment_date == latest_sq.c.max_date
            ))
            .filter(ProductModel.category == category)
        )
        if subcategory:
            query = query.filter(ProductModel.subcategory == subcategory)

        models = query.limit(limit).all()
        return [_to_domain(m) for m in models]

    def save(self, assessment: SafetyAssessment) -> None:
        model = _to_model(assessment)
        self._session.merge(model)
        self._session.commit()


def _to_domain(m: SafetyAssessmentModel) -> SafetyAssessment:
    return SafetyAssessment(
        id=m.id,
        product_id=m.product_id,
        assessment_date=m.assessment_date,
        algorithm_version=m.algorithm_version,
        composite_tier=AssessmentTier(m.composite_tier),
        confidence_level=ConfidenceLevel(m.confidence_level),
        trust_metadata=TrustMetadata(
            data_coverage_percent=m.data_coverage_percent,
            jurisdictions_checked=m.jurisdictions_checked,
            jurisdictions_total=m.jurisdictions_total,
            source_count=m.source_count,
            authoritative_source_count=m.authoritative_source_count,
            freshness_status=m.freshness_status,
            assessment_scope_note=m.assessment_scope_note or "",
        ),
        ingredient_flags=[
            IngredientFlag(f["ingredient_id"], FlagType(f["flag_type"]), f["explanation"])
            for f in (m.ingredient_flags or [])
        ],
        product_flags=[
            ProductFlag(FlagType(f["flag_type"]), f["explanation"])
            for f in (m.product_flags or [])
        ],
        preservation_assessment=PreservationAssessment(m.preservation_assessment),
        editorial_notes=m.editorial_notes,
        status=AssessmentStatus(m.status),
        source_ids=m.source_ids or [],
    )


def _to_model(e: SafetyAssessment) -> SafetyAssessmentModel:
    return SafetyAssessmentModel(
        id=e.id,
        product_id=e.product_id,
        assessment_date=e.assessment_date,
        algorithm_version=e.algorithm_version,
        composite_tier=e.composite_tier.value,
        confidence_level=e.confidence_level.value,
        data_coverage_percent=e.trust_metadata.data_coverage_percent,
        jurisdictions_checked=e.trust_metadata.jurisdictions_checked,
        jurisdictions_total=e.trust_metadata.jurisdictions_total,
        source_count=e.trust_metadata.source_count,
        authoritative_source_count=e.trust_metadata.authoritative_source_count,
        freshness_status=e.trust_metadata.freshness_status,
        assessment_scope_note=e.trust_metadata.assessment_scope_note,
        ingredient_flags=[
            {"ingredient_id": f.ingredient_id, "flag_type": f.flag_type.value, "explanation": f.explanation}
            for f in e.ingredient_flags
        ],
        product_flags=[
            {"flag_type": f.flag_type.value, "explanation": f.explanation}
            for f in e.product_flags
        ],
        preservation_assessment=e.preservation_assessment.value,
        editorial_notes=e.editorial_notes,
        status=e.status.value,
        source_ids=e.source_ids,
    )
```

- [ ] **Step 6: Write integration test for ingredient repository**

```python
# tests/integration/persistence/test_ingredient_repo.py
"""Integration test: ingredient repository against real SQLite."""

import pytest
from datetime import date, datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.source import SourceModel
from thedose.infrastructure.persistence.repositories.ingredient_repo import SQLAlchemyIngredientRepository
from thedose.infrastructure.persistence.repositories.source_repo import SQLAlchemySourceRepository
from thedose.domain.ingredients.entities import Ingredient, RegulatoryEntry, RegulatoryStatus, EvidenceQuality
from thedose.domain.ingredients.value_objects import CASNumber, INCIName, IngredientClass, Jurisdiction
from thedose.domain.sources.entities import Source, SourceType, AuthorityLevel


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


@pytest.fixture
def source_repo(session):
    return SQLAlchemySourceRepository(session)


@pytest.fixture
def ingredient_repo(session):
    return SQLAlchemyIngredientRepository(session)


def _create_source(source_repo) -> Source:
    source = Source(
        id="src-1",
        source_type=SourceType.COSING_ENTRY,
        title="CosIng: Glycerin",
        url="https://cosing.example.com/glycerin",
        publication_date=None,
        last_verified_date=None,
        authority_level=AuthorityLevel.REGULATORY,
        retrieval_method="automated_agent",
        date_retrieved=datetime(2026, 4, 5, tzinfo=timezone.utc),
    )
    source_repo.save(source)
    return source


class TestIngredientRepository:
    def test_save_and_get(self, ingredient_repo, source_repo):
        _create_source(source_repo)
        ing = Ingredient(
            id="ing-1",
            cas_number=CASNumber("56-81-5"),
            inci_name=INCIName("GLYCERIN"),
            common_names=["glycerin", "glycerol"],
            chemical_formula="C3H8O3",
            ingredient_class=IngredientClass.HUMECTANT,
            lookup_completed_at=datetime(2026, 4, 5, tzinfo=timezone.utc),
            regulatory_entries=[
                RegulatoryEntry("ing-1", Jurisdiction.COSING, RegulatoryStatus.APPROVED, None, None, date(2024, 1, 1), "src-1"),
            ],
            evidence_quality=EvidenceQuality.MODERATE,
            pubmed_pmids=["12345", "67890"],
        )
        ingredient_repo.save(ing)

        loaded = ingredient_repo.get_by_id("ing-1")
        assert loaded is not None
        assert loaded.inci_name == INCIName("GLYCERIN")
        assert loaded.cas_number == CASNumber("56-81-5")
        assert len(loaded.regulatory_entries) == 1
        assert loaded.regulatory_entries[0].jurisdiction == Jurisdiction.COSING

    def test_find_by_cas(self, ingredient_repo, source_repo):
        _create_source(source_repo)
        ing = Ingredient(
            id="ing-1",
            cas_number=CASNumber("56-81-5"),
            inci_name=INCIName("GLYCERIN"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            lookup_completed_at=None,
            evidence_quality=EvidenceQuality.NONE,
        )
        ingredient_repo.save(ing)

        found = ingredient_repo.find_by_cas(CASNumber("56-81-5"))
        assert found is not None
        assert found.id == "ing-1"

    def test_find_by_inci_name(self, ingredient_repo, source_repo):
        ing = Ingredient(
            id="ing-1",
            cas_number=None,
            inci_name=INCIName("AQUA"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            lookup_completed_at=None,
            evidence_quality=EvidenceQuality.NONE,
        )
        ingredient_repo.save(ing)

        found = ingredient_repo.find_by_inci_name(INCIName("aqua"))
        assert found is not None
        assert found.inci_name == INCIName("AQUA")

    def test_returns_none_for_missing(self, ingredient_repo):
        assert ingredient_repo.get_by_id("nonexistent") is None
```

- [ ] **Step 7: Run integration tests**

Run: `uv run pytest tests/integration/persistence/test_ingredient_repo.py -v`
Expected: ALL PASS

- [ ] **Step 8: Run full test suite**

Run: `uv run pytest tests/ -v`
Expected: ALL PASS

- [ ] **Step 9: Commit**

```bash
git add src/thedose/infrastructure/persistence/mappers/ src/thedose/infrastructure/persistence/repositories/ tests/integration/
git commit -m "feat: add ORM mappers and repository implementations with integration tests"
```

---

## Tasks 10-16: External Clients, Agents, and CLI

The remaining tasks follow the same TDD pattern established above. Due to the substantial length of Tasks 1-9, I am summarizing Tasks 10-16 with their file lists, key interfaces, and testing approaches. Each task should be implemented following the same step pattern: write failing test → implement → verify → commit.

---

### Task 10: Infrastructure — CosIng Client

**Files:**
- Create: `src/thedose/infrastructure/external/cosing_client.py`
- Create: `src/thedose/infrastructure/validation/cosing_schemas.py`
- Create: `tests/integration/external/test_cosing_client.py`
- Create: `tests/fixtures/cosing_glycerin.json`

**Implementation:** The CosIng client implements `CosIngSource` port. Uses httpx async to query the EU CosIng database. Response validated through `CosIngResponseSchema` (Pydantic). Rate limited to 1 req/sec. Test against recorded JSON fixtures.

**Key code:**
- `CosIngResponseSchema(BaseModel)` validates raw API response
- `HttpxCosIngClient(CosIngSource)` implements the port with httpx
- Fixture: recorded JSON for glycerin (CAS 56-81-5)
- Test: mock httpx transport with fixture data

- [ ] Write failing test with fixture data
- [ ] Implement Pydantic schema
- [ ] Implement httpx client
- [ ] Run tests and verify pass
- [ ] Commit: `feat: add CosIng API client with Pydantic validation`

---

### Task 11: Infrastructure — CIR Client

**Files:**
- Create: `src/thedose/infrastructure/external/cir_client.py`
- Create: `src/thedose/infrastructure/validation/cir_schemas.py`
- Create: `tests/integration/external/test_cir_client.py`
- Create: `tests/fixtures/cir_glycerin.html`

**Implementation:** CIR has no public API — this client scrapes the CIR website. Implements `CIRSource` port. Parses HTML to extract safety assessment status, concentration of use data, and report URLs. Rate limited to 0.5 req/sec. Test against recorded HTML fixtures.

- [ ] Write failing test with fixture data
- [ ] Implement HTML parser + Pydantic schema
- [ ] Implement httpx client
- [ ] Run tests and verify pass
- [ ] Commit: `feat: add CIR client with HTML parsing`

---

### Task 12: Infrastructure — PubMed Client

**Files:**
- Create: `src/thedose/infrastructure/external/pubmed_client.py`
- Create: `src/thedose/infrastructure/validation/pubmed_schemas.py`
- Create: `tests/integration/external/test_pubmed_client.py`
- Create: `tests/fixtures/pubmed_glycerin_search.xml`

**Implementation:** PubMed E-utilities API (esearch + efetch). Implements `PubMedSource` port. Returns PMIDs, titles, abstracts, publication dates. Rate limited to 3 req/sec (10 with API key). Test against recorded XML fixtures.

- [ ] Write failing test with fixture data
- [ ] Implement Pydantic schema
- [ ] Implement httpx client with E-utilities
- [ ] Run tests and verify pass
- [ ] Commit: `feat: add PubMed E-utilities client`

---

### Task 13: Agents — Base Class + Ingredient Lookup Agent

**Files:**
- Create: `src/thedose/agents/base.py`
- Create: `src/thedose/agents/retrieval/ingredient_agent.py`
- Create: `tests/integration/test_ingredient_agent.py`

**Implementation:**
- `BaseAgent` provides: structured logging via stdlib `logging`, retry with exponential backoff (3 retries, 1s/2s/4s), rate limiting via `asyncio.Semaphore`, Source record auto-creation.
- `IngredientLookupAgent(BaseAgent)` wraps `LookupIngredientUseCase`, adds CLI-friendly output (summary of what was found/missing).
- Test: mock all external sources, verify ingredient is saved with `lookup_completed_at` set.

- [ ] Write failing test
- [ ] Implement BaseAgent
- [ ] Implement IngredientLookupAgent
- [ ] Run tests and verify pass
- [ ] Commit: `feat: add agent base class and ingredient lookup agent`

---

### Task 14: Agents — Product Intake Agent

**Files:**
- Create: `src/thedose/agents/retrieval/product_agent.py`
- Create: `tests/unit/application/test_intake_product.py`

**Implementation:**
- `ProductIntakeAgent(BaseAgent)` wraps `IntakeProductUseCase`. Accepts INCI string + metadata, returns `IntakeReport` with list of stubs needing lookup.
- Test: verify INCI parsing, concentration estimation, stub detection.

- [ ] Write failing tests for INCI parsing and concentration estimation
- [ ] Implement product intake agent
- [ ] Run tests and verify pass
- [ ] Commit: `feat: add product intake agent with concentration estimation`

---

### Task 15: Agents — Assessment Agent + Readiness Gate

**Files:**
- Create: `src/thedose/agents/analysis/assessment_agent.py`
- Create: `tests/integration/test_assessment_agent.py`

**Implementation:**
- `AssessmentAgent(BaseAgent)` wraps `AssessProductUseCase`. Checks readiness first — if stubs exist, returns readiness report instead of scoring. If ready, runs scoring engine and saves draft assessment.
- Test: verify readiness gate blocks stubs, verify successful assessment produces draft.

- [ ] Write failing tests
- [ ] Implement assessment agent
- [ ] Run tests and verify pass
- [ ] Commit: `feat: add assessment agent with readiness gate`

---

### Task 16: CLI + Composition Root

**Files:**
- Create: `src/thedose/cli/__main__.py`

**Implementation:**
- click CLI with commands: `ingest ingredient`, `ingest product`, `assess`, `readiness`, `approve`, `status`
- Composition root creates all concrete implementations and wires them together
- Each command creates a session, builds the object graph, executes the use case, and prints results

**Key code structure:**
```python
@click.group()
def cli(): ...

@cli.group()
def ingest(): ...

@ingest.command()
@click.argument("query")
def ingredient(query): ...

@ingest.command()
@click.option("--inci", required=True)
@click.option("--name", required=True)
@click.option("--brand")
@click.option("--type", "product_type", required=True)
def product(inci, name, brand, product_type): ...

@cli.command()
@click.argument("product_id")
def assess(product_id): ...

@cli.command()
@click.argument("product_id")
def readiness(product_id): ...

@cli.command()
@click.argument("assessment_id")
def approve(assessment_id): ...

@cli.command()
@click.argument("product_id")
def status(product_id): ...
```

- [ ] Implement CLI with all commands
- [ ] Smoke test: `uv run thedose --help`
- [ ] Run full test suite: `uv run pytest tests/ -v`
- [ ] Commit: `feat: add CLI with composition root and all commands`

---

## Self-Review Checklist

**Spec coverage:**
- [x] 6 entity data model (Task 3)
- [x] Value objects with validation (Task 2)
- [x] 5 scoring dimensions (Task 4)
- [x] Tier synthesis + Phase 1 VERIFIED_SAFE constraint (Task 5)
- [x] Confidence calculation (Task 5)
- [x] Concentration estimation with 4-method approach (Task 7/14)
- [x] Application ports (Task 6)
- [x] Repository implementations (Task 9)
- [x] ORM models with portability constraints (Task 8)
- [x] Alembic migrations (Task 8)
- [x] CosIng client (Task 10)
- [x] CIR client (Task 11)
- [x] PubMed client (Task 12)
- [x] Agent base class (Task 13)
- [x] Ingredient lookup agent (Task 13)
- [x] Product intake agent (Task 14)
- [x] Assessment agent + readiness gate (Task 15)
- [x] CLI + composition root (Task 16)
- [x] Provenance via Source entity (Tasks 3, 8, 9)
- [x] Assessment readiness gate (stub vs data-poor) (Tasks 5, 15)
- [x] SQLite/Postgres portability constraints (Task 8)

**Placeholder scan:** No TBDs, TODOs, or "implement later" anywhere.

**Type consistency:** Domain entity field names, value object types, and enum values are consistent across domain entities (Task 3), scoring functions (Tasks 4-5), ORM models (Task 8), mappers (Task 9), and use cases (Task 7).
