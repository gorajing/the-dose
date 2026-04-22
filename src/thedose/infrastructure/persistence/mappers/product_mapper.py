"""Mapper: Product domain entity <-> ProductModel ORM model.

Also maps sub-entities: ProductIngredient, BrandClaim.
"""

from __future__ import annotations

from thedose.domain.products.entities import BrandClaim, Product, ProductIngredient
from thedose.domain.products.value_objects import (
    ConcentrationMethod,
    ConcentrationRange,
    ProductFormat,
    ProductType,
)
from thedose.infrastructure.persistence.models.product import (
    ProductIngredientModel,
    ProductModel,
)


# --------------------------------------------------------------------------- #
# BrandClaim <-> JSON dict
# --------------------------------------------------------------------------- #
def _brand_claim_to_dict(claim: BrandClaim) -> dict:
    return {
        "claim": claim.claim,
        "verified": claim.verified,
        "discrepancy_note": claim.discrepancy_note,
    }


def _brand_claim_from_dict(d: dict) -> BrandClaim:
    return BrandClaim(
        claim=d["claim"],
        verified=d.get("verified"),
        discrepancy_note=d.get("discrepancy_note"),
    )


# --------------------------------------------------------------------------- #
# ProductIngredient
# --------------------------------------------------------------------------- #
def _product_ingredient_to_domain(
    model: ProductIngredientModel,
) -> ProductIngredient:
    return ProductIngredient(
        product_id=model.product_id,
        ingredient_id=model.ingredient_id,
        inci_position=model.inci_position,
        concentration=ConcentrationRange(
            min_pct=model.estimated_concentration_min,
            max_pct=model.estimated_concentration_max,
        ),
        concentration_method=ConcentrationMethod(
            model.concentration_estimation_method
        ),
        exceeds_threshold=model.exceeds_threshold,
        threshold_applied=model.threshold_applied,
    )


def _product_ingredient_to_model(
    entity: ProductIngredient,
) -> ProductIngredientModel:
    return ProductIngredientModel(
        product_id=entity.product_id,
        ingredient_id=entity.ingredient_id,
        inci_position=entity.inci_position,
        estimated_concentration_min=entity.concentration.min_pct,
        estimated_concentration_max=entity.concentration.max_pct,
        concentration_estimation_method=entity.concentration_method.value,
        exceeds_threshold=entity.exceeds_threshold,
        threshold_applied=entity.threshold_applied,
    )


# --------------------------------------------------------------------------- #
# ProductFormat helper — nullable
# --------------------------------------------------------------------------- #
def _format_from_db(raw: str | None) -> ProductFormat | None:
    if raw is None:
        return None
    try:
        return ProductFormat(raw)
    except ValueError:
        return None


# --------------------------------------------------------------------------- #
# Product
# --------------------------------------------------------------------------- #
def to_domain(model: ProductModel) -> Product:
    """Convert a ProductModel ORM instance to a Product domain entity."""
    return Product(
        id=model.id,
        brand_id=model.brand_id,
        product_name=model.product_name,
        upc_barcode=model.upc_barcode,
        category=model.category,
        subcategory=model.subcategory,
        product_type=ProductType(model.product_type),
        format=_format_from_db(model.format),
        price=model.price,
        size=model.size,
        price_per_oz=model.price_per_oz,
        purchase_urls=list(model.purchase_urls or []),
        ingredients=[
            _product_ingredient_to_domain(pi) for pi in model.ingredients
        ],
        inci_source_url=model.inci_source_url,
        inci_verified_date=model.inci_verified_date,
        formulation_version=model.formulation_version,
        brand_claims=[
            _brand_claim_from_dict(c) for c in (model.brand_claims or [])
        ],
    )


def to_model(entity: Product) -> ProductModel:
    """Convert a Product domain entity to a ProductModel ORM instance."""
    model = ProductModel(
        id=entity.id,
        brand_id=entity.brand_id,
        product_name=entity.product_name,
        upc_barcode=entity.upc_barcode,
        category=entity.category,
        subcategory=entity.subcategory,
        product_type=entity.product_type.value,
        format=entity.format.value if entity.format is not None else None,
        price=entity.price,
        size=entity.size,
        price_per_oz=entity.price_per_oz,
        purchase_urls=entity.purchase_urls,
        inci_source_url=entity.inci_source_url,
        inci_verified_date=entity.inci_verified_date,
        formulation_version=entity.formulation_version,
        brand_claims=[_brand_claim_to_dict(c) for c in entity.brand_claims],
    )
    model.ingredients = [
        _product_ingredient_to_model(pi) for pi in entity.ingredients
    ]
    return model
