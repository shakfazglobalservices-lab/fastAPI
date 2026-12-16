"""
Tests for the ProductService class.
"""

import pytest
from decimal import Decimal
from uuid import uuid4

from app.services.product_service import ProductService
from app.core.exceptions import ValidationError, RecordNotFound
from app.database.models.product import Product, ProductUnit, ProductPrice, OpeningStock


class TestProductRegistration:
    """Test product registration."""

    def test_register_product_success(self, product_service: ProductService, seed_categories, seed_units):
        """Test successful product registration."""
        category = seed_categories["Grains"]
        base_unit = seed_units["kg"]
        
        product = product_service.register_product(
            name="Basmati Rice",
            sku="RICE-001",
            category_id=category.id,
            base_unit_id=base_unit.id,
            barcode="1234567890",
            description="Premium basmati rice"
        )
        
        assert product is not None
        assert product.name == "Basmati Rice"
        assert product.sku == "RICE-001"
        assert product.barcode == "1234567890"
        assert product.is_active == True

    def test_register_product_duplicate_sku_fails(
        self, product_service: ProductService, sample_product, seed_categories, seed_units
    ):
        """Test that duplicate SKU fails."""
        category = seed_categories["Grains"]
        base_unit = seed_units["kg"]
        
        # Try to register with same SKU
        with pytest.raises(ValidationError):
            product_service.register_product(
                name="Different Product",
                sku=sample_product.sku,  # Duplicate SKU
                category_id=category.id,
                base_unit_id=base_unit.id
            )

    def test_register_product_missing_name_fails(
        self, product_service: ProductService, seed_categories, seed_units
    ):
        """Test that missing name fails."""
        category = seed_categories["Grains"]
        base_unit = seed_units["kg"]
        
        with pytest.raises(ValidationError):
            product_service.register_product(
                name="",  # Empty name
                sku="RICE-002",
                category_id=category.id,
                base_unit_id=base_unit.id
            )

    def test_register_product_invalid_category_fails(
        self, product_service: ProductService, seed_units
    ):
        """Test that invalid category fails."""
        fake_category_id = uuid4()
        base_unit = seed_units["kg"]
        
        with pytest.raises(ValidationError):
            product_service.register_product(
                name="Rice",
                sku="RICE-002",
                category_id=fake_category_id,
                base_unit_id=base_unit.id
            )


class TestProductUpdate:
    """Test product updates."""

    def test_update_product_name(self, product_service: ProductService, sample_product):
        """Test updating product name."""
        new_name = "Premium Basmati Rice"
        
        updated = product_service.update_product(
            product_id=sample_product.id,
            name=new_name
        )
        
        assert updated.name == new_name

    def test_update_product_barcode(self, product_service: ProductService, sample_product):
        """Test updating product barcode."""
        new_barcode = "9876543210"
        
        updated = product_service.update_product(
            product_id=sample_product.id,
            barcode=new_barcode
        )
        
        assert updated.barcode == new_barcode

    def test_update_product_inactive(self, product_service: ProductService, sample_product):
        """Test deactivating product."""
        updated = product_service.update_product(
            product_id=sample_product.id,
            is_active=False
        )
        
        assert updated.is_active == False

    def test_update_product_not_found_fails(self, product_service: ProductService):
        """Test updating non-existent product fails."""
        fake_product_id = uuid4()
        
        with pytest.raises(RecordNotFound):
            product_service.update_product(
                product_id=fake_product_id,
                name="New Name"
            )


class TestProductUnits:
    """Test adding units to products."""

    def test_add_unit_to_product_success(
        self, product_service: ProductService, sample_product, seed_units
    ):
        """Test successfully adding unit to product."""
        unit = seed_units["g"]
        
        product_unit = product_service.add_unit_to_product(
            product_id=sample_product.id,
            unit_id=unit.id,
            conversion_ratio=Decimal("0.001")
        )
        
        assert product_unit is not None
        assert product_unit.product_id == sample_product.id
        assert product_unit.unit_id == unit.id
        assert product_unit.conversion_ratio == Decimal("0.001")

    def test_add_unit_duplicate_fails(
        self, product_service: ProductService, sample_product, seed_units
    ):
        """Test that adding same unit twice fails."""
        unit = seed_units["g"]
        
        # Add first time
        product_service.add_unit_to_product(
            product_id=sample_product.id,
            unit_id=unit.id,
            conversion_ratio=Decimal("0.001")
        )
        
        # Try to add again
        with pytest.raises(ValidationError):
            product_service.add_unit_to_product(
                product_id=sample_product.id,
                unit_id=unit.id,
                conversion_ratio=Decimal("0.001")
            )

    def test_add_unit_invalid_ratio_fails(
        self, product_service: ProductService, sample_product, seed_units
    ):
        """Test that invalid ratio fails."""
        unit = seed_units["g"]
        
        with pytest.raises(ValidationError):
            product_service.add_unit_to_product(
                product_id=sample_product.id,
                unit_id=unit.id,
                conversion_ratio=Decimal("0")  # Zero ratio
            )

    def test_get_product_units(
        self, product_service: ProductService, sample_product, seed_units
    ):
        """Test getting product units."""
        unit = seed_units["g"]
        
        product_service.add_unit_to_product(
            product_id=sample_product.id,
            unit_id=unit.id,
            conversion_ratio=Decimal("0.001")
        )
        
        units = product_service.get_product_units(sample_product.id)
        
        assert len(units) == 1
        assert units[0].unit_id == unit.id


class TestProductPrices:
    """Test product pricing."""

    def test_set_selling_price_success(self, product_service: ProductService, sample_product):
        """Test setting selling price."""
        price = Decimal("25.50")
        
        product_price = product_service.set_selling_price(
            product_id=sample_product.id,
            selling_price=price
        )
        
        assert product_price is not None
        assert product_price.selling_price == price
        assert product_price.is_active == True

    def test_set_selling_price_with_minimum(self, product_service: ProductService, sample_product):
        """Test setting price with minimum."""
        selling_price = Decimal("25.50")
        minimum_price = Decimal("20.00")
        
        product_price = product_service.set_selling_price(
            product_id=sample_product.id,
            selling_price=selling_price,
            minimum_price=minimum_price
        )
        
        assert product_price.selling_price == selling_price
        assert product_price.minimum_price == minimum_price

    def test_set_price_zero_fails(self, product_service: ProductService, sample_product):
        """Test that zero price fails."""
        with pytest.raises(ValidationError):
            product_service.set_selling_price(
                product_id=sample_product.id,
                selling_price=Decimal("0")
            )

    def test_set_price_negative_fails(self, product_service: ProductService, sample_product):
        """Test that negative price fails."""
        with pytest.raises(ValidationError):
            product_service.set_selling_price(
                product_id=sample_product.id,
                selling_price=Decimal("-10")
            )

    def test_get_active_price(self, product_service: ProductService, sample_product):
        """Test getting active price."""
        price = Decimal("25.50")
        
        product_service.set_selling_price(
            product_id=sample_product.id,
            selling_price=price
        )
        
        active_price = product_service.get_active_price(sample_product.id)
        
        assert active_price is not None
        assert active_price.selling_price == price
        assert active_price.is_active == True

    def test_set_price_deactivates_old(self, product_service: ProductService, sample_product):
        """Test that setting new price deactivates old one."""
        # Set first price
        product_service.set_selling_price(
            product_id=sample_product.id,
            selling_price=Decimal("20.00")
        )
        
        # Set new price
        product_service.set_selling_price(
            product_id=sample_product.id,
            selling_price=Decimal("25.00")
        )
        
        # Get history
        history = product_service.get_price_history(sample_product.id)
        
        # Should have 2 prices, only 1 active
        assert len(history) >= 2
        active_count = sum(1 for p in history if p.is_active)
        assert active_count == 1

    def test_get_price_history(self, product_service: ProductService, sample_product):
        """Test getting price history."""
        # Set multiple prices
        product_service.set_selling_price(product_id=sample_product.id, selling_price=Decimal("20.00"))
        product_service.set_selling_price(product_id=sample_product.id, selling_price=Decimal("22.00"))
        product_service.set_selling_price(product_id=sample_product.id, selling_price=Decimal("25.00"))
        
        history = product_service.get_price_history(sample_product.id)
        
        assert len(history) >= 3


class TestOpeningStock:
    """Test opening stock operations."""

    def test_record_opening_stock_success(self, product_service: ProductService, sample_product):
        """Test recording opening stock."""
        quantity = Decimal("1000")
        cost = Decimal("15.50")
        
        opening_stock = product_service.record_opening_stock(
            product_id=sample_product.id,
            quantity_base_unit=quantity,
            cost_per_base_unit=cost
        )
        
        assert opening_stock is not None
        assert opening_stock.quantity_base_unit == quantity
        assert opening_stock.cost_per_base_unit == cost
        assert opening_stock.total_value == Decimal("15500")

    def test_record_opening_stock_negative_quantity_fails(
        self, product_service: ProductService, sample_product
    ):
        """Test that negative quantity fails."""
        with pytest.raises(ValidationError):
            product_service.record_opening_stock(
                product_id=sample_product.id,
                quantity_base_unit=Decimal("-10"),
                cost_per_base_unit=Decimal("15.50")
            )

    def test_record_opening_stock_zero_cost_fails(
        self, product_service: ProductService, sample_product
    ):
        """Test that zero cost fails."""
        with pytest.raises(ValidationError):
            product_service.record_opening_stock(
                product_id=sample_product.id,
                quantity_base_unit=Decimal("1000"),
                cost_per_base_unit=Decimal("0")
            )

    def test_get_opening_stock(self, product_service: ProductService, sample_product):
        """Test retrieving opening stock."""
        quantity = Decimal("1000")
        cost = Decimal("15.50")
        
        product_service.record_opening_stock(
            product_id=sample_product.id,
            quantity_base_unit=quantity,
            cost_per_base_unit=cost
        )
        
        opening_stock = product_service.get_opening_stock(sample_product.id)
        
        assert opening_stock is not None
        assert opening_stock.quantity_base_unit == quantity
        assert opening_stock.total_value == Decimal("15500")


class TestProductSearch:
    """Test product search functionality."""

    def test_search_products_by_name(
        self, product_service: ProductService, sample_product, seed_categories, seed_units
    ):
        """Test searching products by name."""
        results = product_service.search_products(query="Basmati")
        
        assert len(results) > 0
        assert any(p.id == sample_product.id for p in results)

    def test_search_products_by_sku(
        self, product_service: ProductService, sample_product
    ):
        """Test searching products by SKU."""
        results = product_service.search_products(query=sample_product.sku)
        
        assert len(results) > 0
        assert results[0].id == sample_product.id

    def test_search_products_by_barcode(
        self, product_service: ProductService, sample_product
    ):
        """Test searching products by barcode."""
        results = product_service.search_products(query=sample_product.barcode)
        
        assert len(results) > 0
        assert results[0].id == sample_product.id

    def test_search_products_case_insensitive(
        self, product_service: ProductService, sample_product
    ):
        """Test that search is case insensitive."""
        results = product_service.search_products(query="basmati rice")
        
        assert len(results) > 0
        assert any(p.id == sample_product.id for p in results)

    def test_search_products_by_category(
        self, product_service: ProductService, sample_product, seed_categories
    ):
        """Test searching products by category."""
        results = product_service.search_products(category_id=sample_product.category_id)
        
        assert len(results) > 0
        assert any(p.id == sample_product.id for p in results)

    def test_search_products_empty_result(self, product_service: ProductService):
        """Test search with no results."""
        results = product_service.search_products(query="NonExistentProduct")
        
        assert len(results) == 0


class TestProductQueries:
    """Test product query operations."""

    def test_get_product_by_sku(self, product_service: ProductService, sample_product):
        """Test getting product by SKU."""
        product = product_service.get_product_by_sku(sample_product.sku)
        
        assert product is not None
        assert product.id == sample_product.id

    def test_get_product_by_barcode(self, product_service: ProductService, sample_product):
        """Test getting product by barcode."""
        product = product_service.get_product_by_barcode(sample_product.barcode)
        
        assert product is not None
        assert product.id == sample_product.id

    def test_get_product_by_id(self, product_service: ProductService, sample_product):
        """Test getting product by ID."""
        product = product_service.get_product(sample_product.id)
        
        assert product is not None
        assert product.id == sample_product.id

    def test_get_all_active_products(
        self, product_service: ProductService, sample_product
    ):
        """Test getting all active products."""
        products = product_service.get_all_active_products()
        
        assert len(products) > 0
        assert any(p.id == sample_product.id for p in products)

    def test_get_product_not_found(self, product_service: ProductService):
        """Test getting non-existent product."""
        with pytest.raises(RecordNotFound):
            product_service.get_product(uuid4())


class TestProductSummary:
    """Test product summary generation."""

    def test_get_product_summary(
        self, product_service: ProductService, sample_product, seed_units
    ):
        """Test getting complete product summary."""
        # Add units
        product_service.add_unit_to_product(
            product_id=sample_product.id,
            unit_id=seed_units["g"].id,
            conversion_ratio=Decimal("0.001")
        )
        
        # Set price
        product_service.set_selling_price(
            product_id=sample_product.id,
            selling_price=Decimal("25.00")
        )
        
        # Record opening stock
        product_service.record_opening_stock(
            product_id=sample_product.id,
            quantity_base_unit=Decimal("1000"),
            cost_per_base_unit=Decimal("15.00")
        )
        
        # Get summary
        summary = product_service.get_product_summary(sample_product.id)
        
        assert summary["product"] is not None
        assert len(summary["units"]) >= 1
        assert summary["active_price"] is not None
        assert summary["opening_stock"] is not None


class TestCategories:
    """Test category operations."""

    def test_create_category_success(self, product_service: ProductService):
        """Test creating category."""
        category = product_service.create_category(
            name="Test Category",
            description="Test description"
        )
        
        assert category is not None
        assert category.name == "Test Category"

    def test_get_categories(self, product_service: ProductService, seed_categories):
        """Test getting categories."""
        categories = product_service.get_categories()
        
        assert len(categories) > 0

    def test_get_category_by_id(self, product_service: ProductService, seed_categories):
        """Test getting category by ID."""
        test_category = list(seed_categories.values())[0]
        
        category = product_service.get_category(test_category.id)
        
        assert category is not None
        assert category.id == test_category.id


class TestUnits:
    """Test unit operations."""

    def test_create_unit_success(self, product_service: ProductService):
        """Test creating unit."""
        unit = product_service.create_unit(
            name="Test Unit",
            code="tu",
            unit_type="test"
        )
        
        assert unit is not None
        assert unit.name == "Test Unit"
        assert unit.code == "tu"

    def test_get_units(self, product_service: ProductService, seed_units):
        """Test getting units."""
        units = product_service.get_units()
        
        assert len(units) > 0

    def test_get_unit_by_code(self, product_service: ProductService, seed_units):
        """Test getting unit by code."""
        unit = product_service.get_unit_by_code("kg")
        
        assert unit is not None
        assert unit.code == "kg"
