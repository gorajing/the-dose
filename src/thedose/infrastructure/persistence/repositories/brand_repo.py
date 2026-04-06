"""SQLAlchemy implementation of BrandRepository."""

from __future__ import annotations

from thedose.domain.brands.entities import AffiliateProgram, Brand
from sqlalchemy.orm import Session

from thedose.application.ports.repositories import BrandRepository
from thedose.infrastructure.persistence.models.brand import BrandModel


# --------------------------------------------------------------------------- #
# AffiliateProgram <-> JSON dict
# --------------------------------------------------------------------------- #
def _affiliate_to_dict(ap: AffiliateProgram) -> dict:
    return {
        "program_name": ap.program_name,
        "commission_rate": ap.commission_rate,
        "cookie_duration": ap.cookie_duration,
        "link_template": ap.link_template,
    }


def _affiliate_from_dict(d: dict) -> AffiliateProgram:
    return AffiliateProgram(
        program_name=d["program_name"],
        commission_rate=d.get("commission_rate"),
        cookie_duration=d.get("cookie_duration"),
        link_template=d.get("link_template"),
    )


# --------------------------------------------------------------------------- #
# Brand <-> BrandModel
# --------------------------------------------------------------------------- #
def _to_domain(model: BrandModel) -> Brand:
    return Brand(
        id=model.id,
        brand_name=model.brand_name,
        parent_company=model.parent_company,
        transparency_score=model.transparency_score,
        ewg_partnership=model.ewg_partnership,
        fda_caers_event_count=model.fda_caers_event_count,
        affiliate_programs=[
            _affiliate_from_dict(a) for a in (model.affiliate_programs or [])
        ],
    )


def _to_model(entity: Brand) -> BrandModel:
    return BrandModel(
        id=entity.id,
        brand_name=entity.brand_name,
        parent_company=entity.parent_company,
        transparency_score=entity.transparency_score,
        ewg_partnership=entity.ewg_partnership,
        fda_caers_event_count=entity.fda_caers_event_count,
        affiliate_programs=[
            _affiliate_to_dict(a) for a in entity.affiliate_programs
        ],
    )


# --------------------------------------------------------------------------- #
# Repository
# --------------------------------------------------------------------------- #
class SQLAlchemyBrandRepository(BrandRepository):
    """Persists Brand aggregates via SQLAlchemy."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, brand_id: str) -> Brand | None:
        model = self._session.get(BrandModel, brand_id)
        if model is None:
            return None
        return _to_domain(model)

    def find_by_name(self, name: str) -> Brand | None:
        model = (
            self._session.query(BrandModel)
            .filter(BrandModel.brand_name == name)
            .first()
        )
        if model is None:
            return None
        return _to_domain(model)

    def save(self, brand: Brand) -> None:
        model = _to_model(brand)
        self._session.merge(model)
        self._session.commit()
