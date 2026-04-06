"""SQLAlchemy implementation of AssessmentRepository."""

from __future__ import annotations

from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from thedose.application.ports.repositories import AssessmentRepository
from thedose.domain.assessments.entities import SafetyAssessment
from thedose.infrastructure.persistence.mappers import assessment_mapper
from thedose.infrastructure.persistence.models.assessment import (
    SafetyAssessmentModel,
)
from thedose.infrastructure.persistence.models.product import ProductModel


class SQLAlchemyAssessmentRepository(AssessmentRepository):
    """Persists SafetyAssessment aggregates via SQLAlchemy."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, assessment_id: str) -> SafetyAssessment | None:
        model = self._session.get(SafetyAssessmentModel, assessment_id)
        if model is None:
            return None
        return assessment_mapper.to_domain(model)

    def get_latest_for_product(
        self, product_id: str
    ) -> SafetyAssessment | None:
        model = (
            self._session.query(SafetyAssessmentModel)
            .filter(SafetyAssessmentModel.product_id == product_id)
            .order_by(desc(SafetyAssessmentModel.assessment_date))
            .first()
        )
        if model is None:
            return None
        return assessment_mapper.to_domain(model)

    def get_latest_approved_for_product(
        self, product_id: str
    ) -> SafetyAssessment | None:
        model = (
            self._session.query(SafetyAssessmentModel)
            .filter(
                SafetyAssessmentModel.product_id == product_id,
                SafetyAssessmentModel.status == "approved",
            )
            .order_by(desc(SafetyAssessmentModel.assessment_date))
            .first()
        )
        if model is None:
            return None
        return assessment_mapper.to_domain(model)

    def list_latest_approved_by_category(
        self,
        category: str,
        subcategory: str | None = None,
        limit: int = 50,
    ) -> list[SafetyAssessment]:
        # Subquery: latest approved assessment_date per product_id
        latest_sub = (
            self._session.query(
                SafetyAssessmentModel.product_id,
                func.max(SafetyAssessmentModel.assessment_date).label(
                    "max_date"
                ),
            )
            .filter(SafetyAssessmentModel.status == "approved")
            .group_by(SafetyAssessmentModel.product_id)
            .subquery()
        )

        query = (
            self._session.query(SafetyAssessmentModel)
            .join(
                latest_sub,
                (
                    SafetyAssessmentModel.product_id
                    == latest_sub.c.product_id
                )
                & (
                    SafetyAssessmentModel.assessment_date
                    == latest_sub.c.max_date
                ),
            )
            .join(
                ProductModel,
                ProductModel.id == SafetyAssessmentModel.product_id,
            )
            .filter(
                SafetyAssessmentModel.status == "approved",
                ProductModel.category == category,
            )
        )

        if subcategory is not None:
            query = query.filter(ProductModel.subcategory == subcategory)

        models = query.limit(limit).all()
        return [assessment_mapper.to_domain(m) for m in models]

    def save(self, assessment: SafetyAssessment) -> None:
        model = assessment_mapper.to_model(assessment)
        self._session.merge(model)
        self._session.commit()
