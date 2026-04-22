"""Mapper: Source domain entity <-> SourceModel ORM model."""

from __future__ import annotations

from thedose.domain.sources.entities import AuthorityLevel, Source, SourceType
from thedose.infrastructure.persistence.mappers import ensure_utc
from thedose.infrastructure.persistence.models.source import SourceModel


def to_domain(model: SourceModel) -> Source:
    """Convert a SourceModel ORM instance to a Source domain entity."""
    return Source(
        id=model.id,
        source_type=SourceType(model.source_type),
        title=model.title,
        url=model.url,
        publication_date=model.publication_date,
        last_verified_at=ensure_utc(model.last_verified_at),
        authority_level=AuthorityLevel(model.authority_level),
        retrieval_method=model.retrieval_method,
        date_retrieved=ensure_utc(model.date_retrieved),
    )


def to_model(entity: Source) -> SourceModel:
    """Convert a Source domain entity to a SourceModel ORM instance."""
    return SourceModel(
        id=entity.id,
        source_type=entity.source_type.value,
        title=entity.title,
        url=entity.url,
        publication_date=entity.publication_date,
        last_verified_at=entity.last_verified_at,
        authority_level=entity.authority_level.value,
        retrieval_method=entity.retrieval_method,
        date_retrieved=entity.date_retrieved,
    )
