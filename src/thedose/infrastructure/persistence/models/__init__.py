"""ORM models package.

Importing this module ensures all models are registered with ``Base.metadata``
so that Alembic autogenerate and ``create_all`` work correctly.
"""

from thedose.infrastructure.persistence.models.assessment import (
    SafetyAssessmentModel,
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
from thedose.infrastructure.persistence.models.research_queue import (
    ResearchQueueModel,
)
from thedose.infrastructure.persistence.models.research_snapshot import (
    ResearchSnapshotModel,
    SnapshotByproductModel,
    SnapshotRegulatoryEntryModel,
    SnapshotSafetyThresholdModel,
    SnapshotSourceModel,
)
from thedose.infrastructure.persistence.models.slug_alias import (
    CasToSlugModel,
    SlugAliasModel,
)
from thedose.infrastructure.persistence.models.source import SourceModel
from thedose.infrastructure.persistence.models.source_archive import (
    SourceArchiveModel,
)

__all__ = [
    "Base",
    "TimestampMixin",
    "VersionMixin",
    "SourceModel",
    "SourceArchiveModel",
    "IngredientModel",
    "RegulatoryEntryModel",
    "SafetyThresholdModel",
    "ByproductModel",
    "BrandModel",
    "ProductModel",
    "ProductIngredientModel",
    "SafetyAssessmentModel",
    "ContentModel",
    "ResearchSnapshotModel",
    "SnapshotSourceModel",
    "SnapshotRegulatoryEntryModel",
    "SnapshotSafetyThresholdModel",
    "SnapshotByproductModel",
    "ResearchQueueModel",
    "SlugAliasModel",
    "CasToSlugModel",
]
