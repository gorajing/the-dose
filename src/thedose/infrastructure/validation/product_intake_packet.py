"""Pydantic v2 model for the ProductIntakePacket -- file-based product intake.

Validates a product intake packet at the infrastructure boundary,
then produces the kwargs shape accepted by IntakeProductUseCase.execute()
via .to_dto(). The use case itself is untouched -- this is a
validation + format-conversion layer only.

Pydantic lives in infrastructure/validation/ per the clean-architecture
rule: framework imports only in the outermost layer.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from thedose.domain.products.value_objects import ProductFormat, ProductType


class BrandInfoModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    website: str | None = None

    @field_validator("name")
    @classmethod
    def _name_non_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("brand.name must not be empty or whitespace-only")
        return v


class ProductInfoModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_name: str = Field(min_length=1)
    product_type: ProductType
    format: ProductFormat | None = None
    category: str = Field(min_length=1)
    subcategory: str | None = None
    upc_barcode: str | None = None
    price: float | None = None
    size: str | None = None

    @field_validator("product_name")
    @classmethod
    def _product_name_non_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError(
                "product.product_name must not be empty or whitespace-only"
            )
        return v

    @field_validator("category")
    @classmethod
    def _category_non_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("product.category must not be empty or whitespace-only")
        return v


class ProductIntakePacketModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"]
    brand: BrandInfoModel
    product: ProductInfoModel
    inci_string: str = Field(min_length=1)

    @field_validator("inci_string")
    @classmethod
    def _inci_non_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("inci_string must not be empty or whitespace-only")
        return v

    def to_dto(self) -> dict[str, Any]:
        """Produce kwargs accepted by ``IntakeProductUseCase.execute()``.

        The use case signature is::

            execute(
                inci_string: str,
                product_name: str,
                brand_name: str | None,
                product_type: ProductType,
                category: str,
                subcategory: str | None = None,
            )

        The packet carries richer data (brand website, product format, UPC,
        price, size) but the use case doesn't consume it today -- those fields
        are validated for schema integrity and future use, but not forwarded.
        """
        return {
            "inci_string": self.inci_string,
            "product_name": self.product.product_name,
            "brand_name": self.brand.name,
            "product_type": self.product.product_type,
            "category": self.product.category,
            "subcategory": self.product.subcategory,
        }
