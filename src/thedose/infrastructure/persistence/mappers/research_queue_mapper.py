"""Mapper: ResearchQueueEntry domain entity <-> ResearchQueueModel ORM model."""

from __future__ import annotations

from thedose.domain.research.entities import ResearchQueueEntry
from thedose.infrastructure.persistence.mappers import ensure_utc
from thedose.infrastructure.persistence.models.research_queue import (
    ResearchQueueModel,
)


def to_domain(model: ResearchQueueModel) -> ResearchQueueEntry:
    return ResearchQueueEntry(
        id=model.id,
        ingredient_id=model.ingredient_id,
        required_scopes=list(model.required_scopes or []),
        missing_scopes=list(model.missing_scopes or []),
        priority=model.priority,
        status=model.status,
        blocked_on=model.blocked_on,
        suggested_retrieval_method=model.suggested_retrieval_method,
        failure_reason=model.failure_reason,
        attempt_count=model.attempt_count,
        last_attempted_at=(
            ensure_utc(model.last_attempted_at)
            if model.last_attempted_at
            else None
        ),
        product_frequency_score=model.product_frequency_score,
        upstream_version_at_research_time=model.upstream_version_at_research_time,
        created_at=ensure_utc(model.created_at),
        updated_at=ensure_utc(model.updated_at),
    )


def to_model(entity: ResearchQueueEntry) -> ResearchQueueModel:
    return ResearchQueueModel(
        id=entity.id,
        ingredient_id=entity.ingredient_id,
        required_scopes=entity.required_scopes,
        missing_scopes=entity.missing_scopes,
        priority=entity.priority,
        status=entity.status,
        blocked_on=entity.blocked_on,
        suggested_retrieval_method=entity.suggested_retrieval_method,
        failure_reason=entity.failure_reason,
        attempt_count=entity.attempt_count,
        last_attempted_at=entity.last_attempted_at,
        product_frequency_score=entity.product_frequency_score,
        upstream_version_at_research_time=entity.upstream_version_at_research_time,
    )
