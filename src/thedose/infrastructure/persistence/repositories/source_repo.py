"""SQLAlchemy implementation of SourceRepository."""

from __future__ import annotations

from sqlalchemy.orm import Session

from thedose.application.ports.repositories import SourceRepository
from thedose.domain.sources.entities import Source
from thedose.infrastructure.persistence.mappers import source_mapper
from thedose.infrastructure.persistence.models.source import SourceModel


class SQLAlchemySourceRepository(SourceRepository):
    """Persists Source aggregates via SQLAlchemy."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, source_id: str) -> Source | None:
        model = self._session.get(SourceModel, source_id)
        if model is None:
            return None
        return source_mapper.to_domain(model)

    def find_by_url(self, url: str) -> Source | None:
        model = (
            self._session.query(SourceModel)
            .filter(SourceModel.url == url)
            .first()
        )
        if model is None:
            return None
        return source_mapper.to_domain(model)

    def save(self, source: Source) -> None:
        model = source_mapper.to_model(source)
        self._session.merge(model)
        self._session.commit()
