"""SQLAlchemy implementation of ResearchQueueRepository."""

from __future__ import annotations

from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from thedose.application.ports.repositories import ResearchQueueRepository
from thedose.domain.research.entities import ResearchQueueEntry
from thedose.infrastructure.persistence.mappers import research_queue_mapper
from thedose.infrastructure.persistence.models.research_queue import (
    ResearchQueueModel,
)


class SQLAlchemyResearchQueueRepository(ResearchQueueRepository):
    """Persists ResearchQueueEntry entities via SQLAlchemy."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, entry_id: str) -> ResearchQueueEntry | None:
        model = self._session.get(ResearchQueueModel, entry_id)
        if model is None:
            return None
        return research_queue_mapper.to_domain(model)

    def find_by_ingredient(
        self, ingredient_id: str
    ) -> ResearchQueueEntry | None:
        model = (
            self._session.query(ResearchQueueModel)
            .filter(ResearchQueueModel.ingredient_id == ingredient_id)
            .first()
        )
        if model is None:
            return None
        return research_queue_mapper.to_domain(model)

    def save(self, entry: ResearchQueueEntry) -> None:
        model = research_queue_mapper.to_model(entry)
        self._session.merge(model)

    def list_by_status(
        self, status: str, limit: int = 50
    ) -> list[ResearchQueueEntry]:
        models = (
            self._session.query(ResearchQueueModel)
            .filter(ResearchQueueModel.status == status)
            .order_by(desc(ResearchQueueModel.priority))
            .limit(limit)
            .all()
        )
        return [research_queue_mapper.to_domain(m) for m in models]

    def list_by_priority(self, limit: int = 50) -> list[ResearchQueueEntry]:
        models = (
            self._session.query(ResearchQueueModel)
            .filter(
                ResearchQueueModel.status.in_(["pending", "blocked"])
            )
            .order_by(desc(ResearchQueueModel.priority))
            .limit(limit)
            .all()
        )
        return [research_queue_mapper.to_domain(m) for m in models]

    def count_by_blocked_on(self) -> dict[str, int]:
        rows = (
            self._session.query(
                ResearchQueueModel.blocked_on,
                func.count(ResearchQueueModel.id),
            )
            .filter(ResearchQueueModel.blocked_on.isnot(None))
            .group_by(ResearchQueueModel.blocked_on)
            .all()
        )
        return {reason: count for reason, count in rows}
