"""Tests for the ProductIntakePacket Pydantic schema.

Symmetric with test_packet_schemas.py -- validates a file-based
product intake packet at the infrastructure boundary and produces
keyword arguments for IntakeProductUseCase.execute().
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from thedose.domain.products.value_objects import ProductType
from thedose.infrastructure.validation.product_intake_packet import (
    ProductIntakePacketModel,
)


def _valid_product_packet() -> dict:
    return {
        "schema_version": "1.0",
        "brand": {
            "name": "Cerave",
            "website": "https://www.cerave.com",
        },
        "product": {
            "product_name": "Moisturizing Cream",
            "product_type": "leave_on",
            "format": "cream",
            "category": "moisturizer",
            "subcategory": None,
            "upc_barcode": None,
            "price": 19.99,
            "size": "16 oz",
        },
        "inci_string": (
            "Water, Glycerin, Cetearyl Alcohol, Caprylic/Capric Triglyceride, "
            "Hyaluronic Acid, Ceramide NP, Phytosphingosine, Cholesterol, "
            "Sodium Lauroyl Lactylate, Carbomer, Dimethicone, "
            "Behentrimonium Methosulfate, Ethylhexylglycerin, "
            "Sodium Hyaluronate, Phenoxyethanol"
        ),
    }


class TestValidProductPacket:
    def test_parses(self) -> None:
        ProductIntakePacketModel.model_validate(_valid_product_packet())

    def test_to_dto_returns_kwargs_for_use_case(self) -> None:
        """to_dto() must produce kwargs accepted by
        IntakeProductUseCase.execute(). Its signature is:
            execute(
                inci_string, product_name, brand_name,
                product_type, category, subcategory=None,
            )
        """
        model = ProductIntakePacketModel.model_validate(_valid_product_packet())
        kwargs = model.to_dto()

        assert isinstance(kwargs, dict)
        assert set(kwargs.keys()) == {
            "inci_string",
            "product_name",
            "brand_name",
            "product_type",
            "category",
            "subcategory",
        }
        assert kwargs["product_name"] == "Moisturizing Cream"
        assert kwargs["brand_name"] == "Cerave"
        assert kwargs["product_type"] is ProductType.leave_on
        assert kwargs["category"] == "moisturizer"
        assert kwargs["subcategory"] is None
        assert "Glycerin" in kwargs["inci_string"]

    def test_to_dto_is_accepted_by_use_case_signature(self) -> None:
        """Double-check by unpacking into a fake callable with the real
        signature. If the shape drifts, this test will TypeError."""
        import inspect

        from thedose.application.intake_product import IntakeProductUseCase

        sig = inspect.signature(IntakeProductUseCase.execute)
        # Drop 'self' when binding
        params = {
            name: p for name, p in sig.parameters.items() if name != "self"
        }

        model = ProductIntakePacketModel.model_validate(_valid_product_packet())
        kwargs = model.to_dto()

        # Every key we emit must be a parameter on execute()
        for key in kwargs:
            assert key in params, (
                f"to_dto() emitted {key!r} but execute() has no such parameter"
            )
        # Every required parameter must be present in our kwargs
        for name, p in params.items():
            if p.default is inspect.Parameter.empty:
                assert name in kwargs, (
                    f"to_dto() missing required execute() parameter {name!r}"
                )


class TestSchemaVersion:
    def test_rejects_v2(self) -> None:
        raw = _valid_product_packet()
        raw["schema_version"] = "2.0"

        with pytest.raises(ValidationError):
            ProductIntakePacketModel.model_validate(raw)

    def test_rejects_missing(self) -> None:
        raw = _valid_product_packet()
        del raw["schema_version"]

        with pytest.raises(ValidationError):
            ProductIntakePacketModel.model_validate(raw)


class TestInciString:
    def test_rejects_empty_inci(self) -> None:
        raw = _valid_product_packet()
        raw["inci_string"] = ""

        with pytest.raises(ValidationError):
            ProductIntakePacketModel.model_validate(raw)

    def test_rejects_whitespace_only_inci(self) -> None:
        raw = _valid_product_packet()
        raw["inci_string"] = "   "

        with pytest.raises(ValidationError):
            ProductIntakePacketModel.model_validate(raw)


class TestProductType:
    def test_rejects_unknown_product_type(self) -> None:
        raw = _valid_product_packet()
        raw["product"]["product_type"] = "not_a_type"

        with pytest.raises(ValidationError):
            ProductIntakePacketModel.model_validate(raw)


class TestProductName:
    def test_rejects_empty_name(self) -> None:
        raw = _valid_product_packet()
        raw["product"]["product_name"] = ""

        with pytest.raises(ValidationError):
            ProductIntakePacketModel.model_validate(raw)

    def test_rejects_whitespace_only_name(self) -> None:
        raw = _valid_product_packet()
        raw["product"]["product_name"] = "   "

        with pytest.raises(ValidationError):
            ProductIntakePacketModel.model_validate(raw)


class TestBrandName:
    def test_rejects_empty_brand_name(self) -> None:
        raw = _valid_product_packet()
        raw["brand"]["name"] = ""

        with pytest.raises(ValidationError):
            ProductIntakePacketModel.model_validate(raw)

    def test_rejects_whitespace_only_brand_name(self) -> None:
        raw = _valid_product_packet()
        raw["brand"]["name"] = "   "

        with pytest.raises(ValidationError):
            ProductIntakePacketModel.model_validate(raw)


class TestCategory:
    def test_rejects_empty_category(self) -> None:
        raw = _valid_product_packet()
        raw["product"]["category"] = ""

        with pytest.raises(ValidationError):
            ProductIntakePacketModel.model_validate(raw)
