"""
Tests for the Converter class.
"""

import pytest
from decimal import Decimal
from uuid import uuid4

from app.services.converters import Converter
from app.core.exceptions import ValidationError
from app.database.models.product import UnitConversion


class TestConverterBasics:
    """Test basic converter functionality."""

    def test_converter_initialization(self, converter: Converter):
        """Test converter initializes correctly."""
        assert converter is not None
        assert converter.session is not None
        assert len(converter._conversion_cache) == 0 or converter._cache_loaded

    def test_same_unit_conversion(self, converter: Converter, sample_product):
        """Test converting quantity to the same unit returns unchanged."""
        same_unit_id = sample_product.base_unit_id
        quantity = Decimal("100")
        
        result = converter.convert_quantity(
            from_quantity=quantity,
            from_unit_id=same_unit_id,
            to_unit_id=same_unit_id,
            product_id=sample_product.id
        )
        
        assert result == quantity

    def test_negative_quantity_raises_error(self, converter: Converter, seed_units):
        """Test that negative quantities raise ValidationError."""
        from_unit = seed_units["kg"]
        to_unit = seed_units["g"]
        
        with pytest.raises(ValidationError):
            converter.convert_quantity(
                from_quantity=Decimal("-10"),
                from_unit_id=from_unit.id,
                to_unit_id=to_unit.id
            )

    def test_none_quantity_raises_error(self, converter: Converter, seed_units):
        """Test that None quantity raises ValidationError."""
        from_unit = seed_units["kg"]
        to_unit = seed_units["g"]
        
        with pytest.raises(ValidationError):
            converter.convert_quantity(
                from_quantity=None,
                from_unit_id=from_unit.id,
                to_unit_id=to_unit.id
            )


class TestConverterWithConversions:
    """Test converter with actual conversions."""

    def test_kg_to_g_conversion(self, converter: Converter, seed_units, seed_conversions, test_db):
        """Test kg to g conversion."""
        from_unit = seed_units["kg"]
        to_unit = seed_units["g"]
        
        result = converter.convert_quantity(
            from_quantity=Decimal("1"),
            from_unit_id=from_unit.id,
            to_unit_id=to_unit.id
        )
        
        assert result == Decimal("1000")

    def test_g_to_mg_conversion(self, converter: Converter, seed_units, seed_conversions, test_db):
        """Test g to mg conversion."""
        from_unit = seed_units["g"]
        to_unit = seed_units["mg"]
        
        result = converter.convert_quantity(
            from_quantity=Decimal("1"),
            from_unit_id=from_unit.id,
            to_unit_id=to_unit.id
        )
        
        assert result == Decimal("1000")

    def test_decimal_conversion_precision(self, converter: Converter, seed_units, seed_conversions):
        """Test that conversions maintain decimal precision."""
        from_unit = seed_units["kg"]
        to_unit = seed_units["lb"]
        
        result = converter.convert_quantity(
            from_quantity=Decimal("2.5"),
            from_unit_id=from_unit.id,
            to_unit_id=to_unit.id,
            decimal_places=2
        )
        
        # 2.5 kg * 2.20462 = 5.51155 → 5.51
        assert result == Decimal("5.51")

    def test_liter_to_ml_conversion(self, converter: Converter, seed_units, seed_conversions):
        """Test liter to ml conversion."""
        from_unit = seed_units["l"]
        to_unit = seed_units["ml"]
        
        result = converter.convert_quantity(
            from_quantity=Decimal("0.5"),
            from_unit_id=from_unit.id,
            to_unit_id=to_unit.id
        )
        
        assert result == Decimal("500")

    def test_dozen_to_pieces_conversion(self, converter: Converter, seed_units, seed_conversions):
        """Test dozen to pieces conversion."""
        from_unit = seed_units["dz"]
        to_unit = seed_units["pcs"]
        
        result = converter.convert_quantity(
            from_quantity=Decimal("5"),
            from_unit_id=from_unit.id,
            to_unit_id=to_unit.id
        )
        
        assert result == Decimal("60")


class TestBaseUnitConversions:
    """Test conversions to/from base unit."""

    def test_get_base_unit_quantity_same_unit(self, converter: Converter, sample_product):
        """Test getting base unit quantity when already in base unit."""
        quantity = Decimal("100")
        
        result = converter.get_base_unit_quantity(
            quantity=quantity,
            unit_id=sample_product.base_unit_id,
            product_id=sample_product.id
        )
        
        assert result == quantity

    def test_get_base_unit_quantity_different_unit(
        self, converter: Converter, sample_product, seed_units, seed_conversions, test_db
    ):
        """Test getting base unit quantity from different unit."""
        # sample_product base unit is kg
        # We need g->kg conversion, which requires reverse of kg->g
        # Let's use a unit that has the conversion defined
        # Instead, we can add a product-specific conversion
        g_unit = seed_units["g"]
        kg_unit = seed_units["kg"]
        
        # Add reverse conversion for testing (g to kg = 0.001)
        converter.add_conversion(
            from_unit_id=g_unit.id,
            to_unit_id=kg_unit.id,
            ratio=Decimal("0.001"),
            product_id=sample_product.id
        )
        
        result = converter.get_base_unit_quantity(
            quantity=Decimal("1000"),
            unit_id=g_unit.id,
            product_id=sample_product.id
        )
        
        # 1000 g = 1 kg
        assert result == Decimal("1")

    def test_get_base_unit_quantity_requires_product_id(self, converter: Converter, seed_units):
        """Test that product ID is required."""
        with pytest.raises(ValidationError):
            converter.get_base_unit_quantity(
                quantity=Decimal("100"),
                unit_id=seed_units["kg"].id,
                product_id=None
            )

    def test_get_display_quantity_same_unit(self, converter: Converter, sample_product):
        """Test getting display quantity when target is base unit."""
        quantity = Decimal("100")
        
        result = converter.get_display_quantity(
            base_quantity=quantity,
            target_unit_id=sample_product.base_unit_id,
            product_id=sample_product.id
        )
        
        assert result == quantity

    def test_get_display_quantity_different_unit(
        self, converter: Converter, sample_product, seed_units, seed_conversions
    ):
        """Test getting display quantity in different unit."""
        # sample_product base unit is kg
        # We need kg->g conversion which we have
        g_unit = seed_units["g"]
        kg_unit = seed_units["kg"]
        
        # Ensure we have the conversion
        exists = converter.validate_conversion_path(kg_unit.id, g_unit.id)
        if not exists:
            # Add it if not there
            converter.add_conversion(
                from_unit_id=kg_unit.id,
                to_unit_id=g_unit.id,
                ratio=Decimal("1000")
            )
        
        result = converter.get_display_quantity(
            base_quantity=Decimal("1"),
            target_unit_id=g_unit.id,
            product_id=sample_product.id
        )
        
        # 1 kg = 1000 g
        assert result == Decimal("1000")


class TestCaching:
    """Test conversion caching."""

    def test_cache_loads_on_first_conversion(self, converter: Converter, seed_conversions, seed_units):
        """Test cache is loaded on first conversion."""
        assert not converter._cache_loaded
        
        result = converter.convert_quantity(
            from_quantity=Decimal("1"),
            from_unit_id=seed_units["kg"].id,
            to_unit_id=seed_units["g"].id
        )
        
        assert converter._cache_loaded
        assert len(converter._conversion_cache) > 0

    def test_clear_cache(self, converter: Converter, seed_conversions, seed_units):
        """Test cache clearing."""
        # Load cache
        converter.convert_quantity(
            from_quantity=Decimal("1"),
            from_unit_id=seed_units["kg"].id,
            to_unit_id=seed_units["g"].id
        )
        
        assert converter._cache_loaded
        
        converter.clear_cache()
        
        assert not converter._cache_loaded
        assert len(converter._conversion_cache) == 0

    def test_reload_cache(self, converter: Converter, seed_conversions, seed_units):
        """Test cache reloading."""
        # Load cache
        converter.convert_quantity(
            from_quantity=Decimal("1"),
            from_unit_id=seed_units["kg"].id,
            to_unit_id=seed_units["g"].id
        )
        
        cache_size_1 = len(converter._conversion_cache)
        
        # Reload
        converter.reload_cache()
        
        cache_size_2 = len(converter._conversion_cache)
        
        assert converter._cache_loaded
        assert cache_size_1 == cache_size_2

    def test_cache_stats(self, converter: Converter, seed_conversions, seed_units):
        """Test getting cache statistics."""
        # Before loading
        stats = converter.get_cache_stats()
        assert stats["cache_loaded"] == False
        assert stats["cached_conversions"] == 0
        
        # Load cache
        converter.convert_quantity(
            from_quantity=Decimal("1"),
            from_unit_id=seed_units["kg"].id,
            to_unit_id=seed_units["g"].id
        )
        
        # After loading
        stats = converter.get_cache_stats()
        assert stats["cache_loaded"] == True
        assert stats["cached_conversions"] > 0


class TestConversionValidation:
    """Test conversion validation."""

    def test_invalid_from_unit_raises_error(self, converter: Converter, seed_units):
        """Test that invalid from_unit raises error."""
        fake_unit_id = uuid4()
        
        with pytest.raises(ValidationError):
            converter.convert_quantity(
                from_quantity=Decimal("1"),
                from_unit_id=fake_unit_id,
                to_unit_id=seed_units["g"].id
            )

    def test_missing_conversion_raises_error(self, converter: Converter, seed_units):
        """Test that missing conversion raises error."""
        # Try to convert between units with no conversion defined
        with pytest.raises(ValidationError):
            converter.convert_quantity(
                from_quantity=Decimal("1"),
                from_unit_id=seed_units["m"].id,
                to_unit_id=seed_units["kg"].id
            )

    def test_validate_conversion_path_exists(self, converter: Converter, seed_units, seed_conversions):
        """Test checking if conversion path exists."""
        exists = converter.validate_conversion_path(
            from_unit_id=seed_units["kg"].id,
            to_unit_id=seed_units["g"].id
        )
        
        assert exists == True

    def test_validate_conversion_path_not_exists(self, converter: Converter, seed_units):
        """Test checking if conversion path doesn't exist."""
        exists = converter.validate_conversion_path(
            from_unit_id=seed_units["m"].id,
            to_unit_id=seed_units["kg"].id
        )
        
        assert exists == False


class TestDecimalPrecision:
    """Test decimal precision handling."""

    def test_rounding_half_up(self, converter: Converter, seed_units, seed_conversions):
        """Test ROUND_HALF_UP rounding."""
        from_unit = seed_units["kg"]
        to_unit = seed_units["lb"]
        
        # 1 kg = 2.20462 lb, should round to 2.20
        result = converter.convert_quantity(
            from_quantity=Decimal("1"),
            from_unit_id=from_unit.id,
            to_unit_id=to_unit.id,
            decimal_places=2
        )
        
        assert result == Decimal("2.20")

    def test_zero_decimal_places(self, converter: Converter, seed_units, seed_conversions):
        """Test rounding to zero decimal places."""
        from_unit = seed_units["dz"]
        to_unit = seed_units["pcs"]
        
        result = converter.convert_quantity(
            from_quantity=Decimal("1.5"),
            from_unit_id=from_unit.id,
            to_unit_id=to_unit.id,
            decimal_places=0
        )
        
        # 1.5 * 12 = 18 → 18
        assert result == Decimal("18")

    def test_high_precision_preservation(self, converter: Converter, seed_units, seed_conversions):
        """Test high precision decimal preservation."""
        from_unit = seed_units["kg"]
        to_unit = seed_units["g"]
        
        result = converter.convert_quantity(
            from_quantity=Decimal("1.123456"),
            from_unit_id=from_unit.id,
            to_unit_id=to_unit.id,
            decimal_places=6
        )
        
        assert result == Decimal("1123.456000")


class TestProductSpecificConversions:
    """Test product-specific conversions."""

    def test_add_product_specific_conversion(self, converter: Converter, sample_product, seed_units, test_db):
        """Test adding a product-specific conversion."""
        from_unit = seed_units["case"]
        to_unit = seed_units["pcs"]
        
        conversion = converter.add_conversion(
            from_unit_id=from_unit.id,
            to_unit_id=to_unit.id,
            ratio=Decimal("20"),  # This product's case = 20 pieces
            product_id=sample_product.id
        )
        
        assert conversion.product_id == sample_product.id
        assert conversion.ratio == Decimal("20")
        
        # Verify it's in cache
        key = (from_unit.id, to_unit.id, sample_product.id)
        assert key in converter._conversion_cache

    def test_product_specific_overrides_global(
        self, converter: Converter, sample_product, seed_units, seed_conversions, test_db
    ):
        """Test that product-specific conversion overrides global."""
        # Add product-specific conversion for case->pcs with different ratio
        from_unit = seed_units["case"]
        to_unit = seed_units["pcs"]
        
        converter.add_conversion(
            from_unit_id=from_unit.id,
            to_unit_id=to_unit.id,
            ratio=Decimal("30"),  # Override: case = 30 pieces for this product
            product_id=sample_product.id
        )
        
        # Convert using product-specific
        result = converter.convert_quantity(
            from_quantity=Decimal("1"),
            from_unit_id=from_unit.id,
            to_unit_id=to_unit.id,
            product_id=sample_product.id
        )
        
        assert result == Decimal("30")
