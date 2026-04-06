"""ORM models package.

Importing this module ensures all models are registered with ``Base.metadata``
so that Alembic autogenerate and ``create_all`` work correctly.
"""

from thedose.infrastructure.persistence.models.assessment import (
    SafetyAssessmentModel,
    assessment_sources,
)
from thedose.infrastructure.persistence.models.base import Base, TimestampMixin, VersionMixin
from thedose.infrastructure.persistence.models.brand import BrandModel
from thedose.infrastructure.persistence.models.content import ContentModel
from thedose.infrastructure.persistence.models.ingredient import (
    ByproductModel,
    IngredientModel,
    RegulatoryEntryModel,
    SafetyThresholdModel,
)
from thedose.infrastructure.persistence.models.product import (
    ProductIngredientModel,
    ProductModel,
)
from thedose.infrastructure.persistence.models.source import SourceModel

__all__ = [
    "Base",
    "TimestampMixin",
    "VersionMixin",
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
