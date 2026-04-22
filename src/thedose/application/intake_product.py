"""IntakeProductUseCase -- orchestrates product intake from an INCI string.

Parses an INCI list, resolves ingredients, estimates concentrations,
and creates a Product aggregate.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from thedose.application.ports.repositories import (
    BrandRepository,
    IngredientRepository,
    ProductRepository,
)
from thedose.domain.ingredients.entities import Ingredient
from thedose.domain.ingredients.value_objects import INCIName, IngredientClass
from thedose.domain.products.entities import Product, ProductIngredient
from thedose.domain.products.value_objects import (
    ConcentrationMethod,
    ConcentrationRange,
    ProductType,
)


# --------------------------------------------------------------------------- #
# Concentration norms by IngredientClass
# --------------------------------------------------------------------------- #
_CLASS_CONCENTRATION_NORMS: dict[IngredientClass, tuple[float, float]] = {
    IngredientClass.surfactant: (5.0, 30.0),
    IngredientClass.emollient: (3.0, 20.0),
    IngredientClass.humectant: (2.0, 10.0),
    IngredientClass.uv_filter: (2.0, 10.0),
    IngredientClass.preservative: (0.1, 2.0),
    IngredientClass.fragrance: (0.1, 2.0),
    IngredientClass.colorant: (0.01, 1.0),
    IngredientClass.active: (0.5, 10.0),
}

_DEFAULT_CONCENTRATION: tuple[float, float] = (0.1, 10.0)
_AFTER_ONE_PERCENT_LINE: tuple[float, float] = (0.0, 1.0)

# Common low-concentration ingredient markers
_LOW_CONC_MARKERS: set[str] = {
    "PHENOXYETHANOL",
    "ETHYLHEXYLGLYCERIN",
    "SODIUM BENZOATE",
    "POTASSIUM SORBATE",
    "TOCOPHEROL",
    "CITRIC ACID",
    "XANTHAN GUM",
    "DISODIUM EDTA",
    "BHT",
    "FRAGRANCE",
    "PARFUM",
    "CI 77891",
    "CI 77491",
    "CI 77492",
    "CI 77499",
    "LIMONENE",
    "LINALOOL",
}


# --------------------------------------------------------------------------- #
# IntakeReport
# --------------------------------------------------------------------------- #
@dataclass
class IntakeReport:
    """Result of product intake, including stubs needing lookup."""

    product: Product
    stubs_needing_lookup: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# Module-level helpers
# --------------------------------------------------------------------------- #
def parse_inci_list(inci_string: str) -> list[str]:
    """Split an INCI string on commas, strip whitespace, filter empty."""
    return [name.strip() for name in inci_string.split(",") if name.strip()]


def find_one_percent_line(names: list[str], ingredients: list[Ingredient]) -> int:
    """Find the position where low-concentration ingredients start.

    Scans the INCI list for known low-concentration markers
    (preservatives, fragrances, etc.) and returns the 0-based
    position of the first one found. Returns len(names) if
    no marker is detected.
    """
    # Build a lookup of INCI name -> Ingredient for class-based detection
    ingredient_map: dict[str, Ingredient] = {}
    for ing in ingredients:
        ingredient_map[str(ing.inci_name).upper()] = ing

    for i, name in enumerate(names):
        upper_name = name.upper().strip()

        # Check against known low-concentration markers
        if upper_name in _LOW_CONC_MARKERS:
            return i

        # Check if ingredient is a known preservative or fragrance class
        ing = ingredient_map.get(upper_name)
        if ing is not None and ing.ingredient_class in (
            IngredientClass.preservative,
            IngredientClass.fragrance,
            IngredientClass.colorant,
        ):
            return i

    return len(names)


def estimate_concentration(
    position: int,
    total_ingredients: int,
    ingredient_class: IngredientClass | None,
    is_after_one_percent_line: bool,
) -> tuple[ConcentrationRange, ConcentrationMethod]:
    """Estimate concentration range for an ingredient based on INCI position.

    Returns (ConcentrationRange, ConcentrationMethod).
    """
    if is_after_one_percent_line:
        return (
            ConcentrationRange(
                min_pct=_AFTER_ONE_PERCENT_LINE[0],
                max_pct=_AFTER_ONE_PERCENT_LINE[1],
            ),
            ConcentrationMethod.one_percent_rule,
        )

    # Use class-based norms if available
    if ingredient_class is not None and ingredient_class in _CLASS_CONCENTRATION_NORMS:
        min_pct, max_pct = _CLASS_CONCENTRATION_NORMS[ingredient_class]
    else:
        min_pct, max_pct = _DEFAULT_CONCENTRATION

    return (
        ConcentrationRange(min_pct=min_pct, max_pct=max_pct),
        ConcentrationMethod.inci_position,
    )


# --------------------------------------------------------------------------- #
# Use case
# --------------------------------------------------------------------------- #
class IntakeProductUseCase:
    """Orchestrates product intake from an INCI ingredient string."""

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
        category: str,
        subcategory: str | None = None,
    ) -> IntakeReport:
        """Intake a product from its INCI string.

        1. Parses the INCI list.
        2. Resolves the brand.
        3. Finds or creates ingredient stubs.
        4. Estimates concentrations.
        5. Creates and saves the Product.
        6. Returns an IntakeReport with stub list.
        """
        # 1. Parse INCI
        names = parse_inci_list(inci_string)
        if not names:
            raise ValueError("INCI string is empty or contains no valid ingredient names")

        # 2. Resolve brand
        brand_id: str | None = None
        if brand_name:
            brand = self._brand_repo.find_by_name(brand_name)
            if brand is not None:
                brand_id = brand.id

        # 3. Resolve ingredients (find or create stubs)
        resolved_ingredients: list[Ingredient] = []
        stubs_needing_lookup: list[str] = []

        for name in names:
            inci = INCIName(name)
            ingredient = self._ingredient_repo.find_by_inci_name(inci)
            if ingredient is None:
                # Create stub (no research coverage yet)
                ingredient = Ingredient(
                    id=str(uuid.uuid4()),
                    cas_number=None,
                    inci_name=inci,
                    common_names=[],
                    chemical_formula=None,
                    ingredient_class=None,
                    last_researched_at=None,
                    imported_at=None,
                    coverage_scope=[],
                )
                self._ingredient_repo.save(ingredient)
                stubs_needing_lookup.append(str(inci))
            elif ingredient.is_stub:
                stubs_needing_lookup.append(str(inci))

            resolved_ingredients.append(ingredient)

        # 4. Estimate concentrations
        one_pct_line = find_one_percent_line(names, resolved_ingredients)
        product_id = str(uuid.uuid4())

        product_ingredients: list[ProductIngredient] = []
        for i, (name, ingredient) in enumerate(zip(names, resolved_ingredients)):
            is_after = i >= one_pct_line
            conc_range, conc_method = estimate_concentration(
                position=i,
                total_ingredients=len(names),
                ingredient_class=ingredient.ingredient_class,
                is_after_one_percent_line=is_after,
            )

            pi = ProductIngredient(
                product_id=product_id,
                ingredient_id=ingredient.id,
                inci_position=i + 1,
                concentration=conc_range,
                concentration_method=conc_method,
                exceeds_threshold=False,
                threshold_applied=None,
            )
            product_ingredients.append(pi)

        # 5. Create and save Product
        product = Product(
            id=product_id,
            brand_id=brand_id,
            product_name=product_name,
            upc_barcode=None,
            category=category,
            subcategory=subcategory,
            product_type=product_type,
            format=None,
            price=None,
            size=None,
            price_per_oz=None,
            purchase_urls=[],
            ingredients=product_ingredients,
            inci_source_url=None,
            inci_verified_date=None,
            formulation_version=1,
            brand_claims=[],
        )
        self._product_repo.save(product)

        # 6. Return report
        return IntakeReport(
            product=product,
            stubs_needing_lookup=stubs_needing_lookup,
        )
