"""
Tests for product repositories.
"""

import pytest
from decimal import Decimal
from uuid import uuid4

from app.database.repositories.product_repository import (
    CategoryRepository, UnitRepository, ProductRepository,
    ProductUnitRepository, ProductPriceRepository, OpeningStockRepository
)
from app.core.exceptions import ValidationError, RecordNotFound


class TestCategoryRepository:
    """Test CategoryRepository operations."""

    def test_create_category_success(self, test_db):
        """Test creating a category."""
        repo = CategoryRepository(test_db)
        
        category = repo.create(
            name="Grains",
            description="Rice, wheat, etc."
        )
        
        assert category is not None
        assert category.name == "Grains"
        assert category.is_active == True

    def test_create_category_duplicate_fails(self, test_db):
        """Test creating duplicate category fails."""
        repo = CategoryRepository(test_db)
        
        repo.create(name="Grains", description="Desc")
        
        with pytest.raises(ValidationError):
            repo.create(name="Grains", description="Different description")

    def test_create_category_empty_name_fails(self, test_db):
        """Test creating category with empty name fails."""
        repo = CategoryRepository(test_db)
        
        with pytest.raises(ValidationError):
            repo.create(name="", description="Desc")

    def test_get_active_categories(self, test_db, seed_categories):
        """Test getting active categories."""
        repo = CategoryRepository(test_db)
        
        categories = repo.get_active()
        
        assert len(categories) > 0
        assert all(c.is_active for c in categories)

    def test_read_category_by_id(self, test_db, seed_categories):
        """Test reading category by ID."""
        repo = CategoryRepository(test_db)
        test_cat = list(seed_categories.values())[0]
        
        category = repo.read(test_cat.id)
        
        assert category is not None
        assert category.id == test_cat.id

    def test_read_nonexistent_category(self, test_db):
        """Test reading non-existent category returns None."""
        repo = CategoryRepository(test_db)
        
        category = repo.read(uuid4())
        
        assert category is None

    def test_read_or_404_nonexistent(self, test_db):
        """Test read_or_404 raises error for non-existent."""
        repo = CategoryRepository(test_db)
        
        with pytest.raises(RecordNotFound):
            repo.read_or_404(uuid4())


class TestUnitRepository:
    """Test UnitRepository operations."""

    def test_create_unit_success(self, test_db):
        """Test creating a unit."""
        repo = UnitRepository(test_db)
        
        unit = repo.create(
            name="Kilogram",
            code="kg",
            unit_type="weight",
            description="Weight measurement"
        )
        
        assert unit is not None
        assert unit.name == "Kilogram"
        assert unit.code == "kg"
        assert unit.is_active == True

    def test_create_unit_duplicate_code_fails(self, test_db):
        """Test creating unit with duplicate code fails."""
        repo = UnitRepository(test_db)
        
        repo.create(name="Kilogram", code="kg", unit_type="weight")
        
        with pytest.raises(Exception):  # Duplicate code constraint
            repo.create(name="Kilogram2", code="kg", unit_type="weight")

    def test_get_active_units(self, test_db, seed_units):
        """Test getting active units."""
        repo = UnitRepository(test_db)
        
        units = repo.get_active()
        
        assert len(units) > 0
        assert all(u.is_active for u in units)

    def test_get_unit_by_code(self, test_db, seed_units):
        """Test getting unit by code."""
        repo = UnitRepository(test_db)
        
        unit = repo.get_by_code("kg")
        
        assert unit is not None
        assert unit.code == "kg"

    def test_read_unit_by_id(self, test_db, seed_units):
        """Test reading unit by ID."""
        repo = UnitRepository(test_db)
        kg_unit = seed_units["kg"]
        
        unit = repo.read(kg_unit.id)
        
        assert unit is not None
        assert unit.id == kg_unit.id


class TestProductRepository:
    """Test ProductRepository operations."""

    def test_create_product_success(self, test_db, seed_categories, seed_units):
        """Test creating a product."""
        repo = ProductRepository(test_db)
        category = list(seed_categories.values())[0]
        base_unit = seed_units["kg"]
        
        product = repo.create(
            name="Basmati Rice",
            sku="RICE-001",
            category_id=category.id,
            base_unit_id=base_unit.id,
            barcode="1234567890"
        )
        
        assert product is not None
        assert product.name == "Basmati Rice"
        assert product.sku == "RICE-001"
        assert product.is_active == True

    def test_create_product_duplicate_sku_fails(
        self, test_db, seed_categories, seed_units, sample_product
    ):
        """Test creating product with duplicate SKU fails."""
        repo = ProductRepository(test_db)
        category = list(seed_categories.values())[0]
        base_unit = seed_units["kg"]
        
        with pytest.raises(ValidationError):
            repo.create(
                name="Different Product",
                sku=sample_product.sku,  # Duplicate
                category_id=category.id,
                base_unit_id=base_unit.id
            )

    def test_create_product_invalid_category_fails(
        self, test_db, seed_units
    ):
        """Test creating product with invalid category fails."""
        repo = ProductRepository(test_db)
        base_unit = seed_units["kg"]
        
        with pytest.raises(ValidationError):
            repo.create(
                name="Rice",
                sku="RICE-002",
                category_id=uuid4(),  # Non-existent category
                base_unit_id=base_unit.id
            )

    def test_search_product_by_name(self, test_db, sample_product):
        """Test searching product by name."""
        repo = ProductRepository(test_db)
        
        results = repo.search(query="Basmati")
        
        assert len(results) > 0
        assert results[0].id == sample_product.id

    def test_search_product_by_sku(self, test_db, sample_product):
        """Test searching product by SKU."""
        repo = ProductRepository(test_db)
        
        results = repo.search(query=sample_product.sku)
        
        assert len(results) > 0
        assert results[0].id == sample_product.id

    def test_search_product_by_barcode(self, test_db, sample_product):
        """Test searching product by barcode."""
        repo = ProductRepository(test_db)
        
        results = repo.search(query=sample_product.barcode)
        
        assert len(results) > 0
        assert results[0].id == sample_product.id

    def test_search_product_case_insensitive(self, test_db, sample_product):
        """Test search is case insensitive."""
        repo = ProductRepository(test_db)
        
        results = repo.search(query="BASMATI")
        
        assert len(results) > 0
        assert results[0].id == sample_product.id

    def test_get_product_by_sku(self, test_db, sample_product):
        """Test getting product by SKU."""
        repo = ProductRepository(test_db)
        
        product = repo.get_by_sku(sample_product.sku)
        
        assert product is not None
        assert product.id == sample_product.id

    def test_get_product_by_barcode(self, test_db, sample_product):
        """Test getting product by barcode."""
        repo = ProductRepository(test_db)
        
        product = repo.get_by_barcode(sample_product.barcode)
        
        assert product is not None
        assert product.id == sample_product.id

    def test_get_all_active_products(self, test_db, sample_product):
        """Test getting all active products."""
        repo = ProductRepository(test_db)
        
        products = repo.get_all_active()
        
        assert len(products) > 0
        assert any(p.id == sample_product.id for p in products)


class TestProductUnitRepository:
    """Test ProductUnitRepository operations."""

    def test_add_unit_success(self, test_db, sample_product, seed_units):
        """Test adding unit to product."""
        repo = ProductUnitRepository(test_db)
        unit = seed_units["g"]
        
        pu = repo.add_unit(
            product_id=sample_product.id,
            unit_id=unit.id,
            conversion_ratio=Decimal("0.001")
        )
        
        assert pu is not None
        assert pu.product_id == sample_product.id
        assert pu.unit_id == unit.id

    def test_add_unit_duplicate_fails(self, test_db, sample_product, seed_units):
        """Test adding same unit twice fails."""
        repo = ProductUnitRepository(test_db)
        unit = seed_units["g"]
        
        repo.add_unit(
            product_id=sample_product.id,
            unit_id=unit.id,
            conversion_ratio=Decimal("0.001")
        )
        
        with pytest.raises(ValidationError):
            repo.add_unit(
                product_id=sample_product.id,
                unit_id=unit.id,
                conversion_ratio=Decimal("0.001")
            )

    def test_add_unit_invalid_ratio_fails(self, test_db, sample_product, seed_units):
        """Test adding unit with invalid ratio fails."""
        repo = ProductUnitRepository(test_db)
        unit = seed_units["g"]
        
        with pytest.raises(ValidationError):
            repo.add_unit(
                product_id=sample_product.id,
                unit_id=unit.id,
                conversion_ratio=Decimal("0")  # Invalid
            )

    def test_get_product_units(self, test_db, sample_product, seed_units):
        """Test getting product units."""
        repo = ProductUnitRepository(test_db)
        unit = seed_units["g"]
        
        repo.add_unit(
            product_id=sample_product.id,
            unit_id=unit.id,
            conversion_ratio=Decimal("0.001")
        )
        
        units = repo.get_product_units(sample_product.id)
        
        assert len(units) == 1
        assert units[0].unit_id == unit.id


class TestProductPriceRepository:
    """Test ProductPriceRepository operations."""

    def test_set_price_success(self, test_db, sample_product):
        """Test setting price."""
        repo = ProductPriceRepository(test_db)
        
        price = repo.set_price(
            product_id=sample_product.id,
            selling_price=Decimal("25.50"),
            minimum_price=Decimal("20.00")
        )
        
        assert price is not None
        assert price.selling_price == Decimal("25.50")
        assert price.minimum_price == Decimal("20.00")
        assert price.is_active == True

    def test_set_price_zero_fails(self, test_db, sample_product):
        """Test setting zero price fails."""
        repo = ProductPriceRepository(test_db)
        
        with pytest.raises(ValidationError):
            repo.set_price(
                product_id=sample_product.id,
                selling_price=Decimal("0")
            )

    def test_set_price_negative_fails(self, test_db, sample_product):
        """Test setting negative price fails."""
        repo = ProductPriceRepository(test_db)
        
        with pytest.raises(ValidationError):
            repo.set_price(
                product_id=sample_product.id,
                selling_price=Decimal("-10")
            )

    def test_set_price_deactivates_old(self, test_db, sample_product):
        """Test that new price deactivates old one."""
        repo = ProductPriceRepository(test_db)
        
        # Set first price
        repo.set_price(
            product_id=sample_product.id,
            selling_price=Decimal("20.00")
        )
        test_db.flush()
        
        # Set new price
        repo.set_price(
            product_id=sample_product.id,
            selling_price=Decimal("25.00")
        )
        test_db.flush()
        
        # Check history
        history = repo.get_price_history(sample_product.id)
        
        # One should be inactive, one active
        active = sum(1 for p in history if p.is_active)
        assert active == 1

    def test_get_active_price(self, test_db, sample_product):
        """Test getting active price."""
        repo = ProductPriceRepository(test_db)
        
        repo.set_price(
            product_id=sample_product.id,
            selling_price=Decimal("25.50")
        )
        
        active_price = repo.get_active_price(sample_product.id)
        
        assert active_price is not None
        assert active_price.selling_price == Decimal("25.50")
        assert active_price.is_active == True

    def test_get_price_history(self, test_db, sample_product):
        """Test getting price history."""
        repo = ProductPriceRepository(test_db)
        
        # Set multiple prices
        repo.set_price(product_id=sample_product.id, selling_price=Decimal("20.00"))
        test_db.flush()
        repo.set_price(product_id=sample_product.id, selling_price=Decimal("22.00"))
        test_db.flush()
        repo.set_price(product_id=sample_product.id, selling_price=Decimal("25.00"))
        
        history = repo.get_price_history(sample_product.id)
        
        assert len(history) >= 3


class TestOpeningStockRepository:
    """Test OpeningStockRepository operations."""

    def test_record_opening_stock_success(self, test_db, sample_product):
        """Test recording opening stock."""
        repo = OpeningStockRepository(test_db)
        
        stock = repo.record(
            product_id=sample_product.id,
            quantity_base_unit=Decimal("1000"),
            cost_per_base_unit=Decimal("15.50"),
            notes="Initial stock"
        )
        
        assert stock is not None
        assert stock.quantity_base_unit == Decimal("1000")
        assert stock.cost_per_base_unit == Decimal("15.50")
        assert stock.total_value == Decimal("15500")

    def test_record_opening_stock_negative_quantity_fails(self, test_db, sample_product):
        """Test that negative quantity fails."""
        repo = OpeningStockRepository(test_db)
        
        with pytest.raises(ValidationError):
            repo.record(
                product_id=sample_product.id,
                quantity_base_unit=Decimal("-10"),
                cost_per_base_unit=Decimal("15.50")
            )

    def test_record_opening_stock_zero_cost_fails(self, test_db, sample_product):
        """Test that zero cost fails."""
        repo = OpeningStockRepository(test_db)
        
        with pytest.raises(ValidationError):
            repo.record(
                product_id=sample_product.id,
                quantity_base_unit=Decimal("1000"),
                cost_per_base_unit=Decimal("0")
            )

    def test_get_product_opening_stock(self, test_db, sample_product):
        """Test getting product opening stock."""
        repo = OpeningStockRepository(test_db)
        
        repo.record(
            product_id=sample_product.id,
            quantity_base_unit=Decimal("1000"),
            cost_per_base_unit=Decimal("15.50")
        )
        
        stock = repo.get_product_opening_stock(sample_product.id)
        
        assert stock is not None
        assert stock.quantity_base_unit == Decimal("1000")

    def test_get_total_opening_value(self, test_db, sample_product, seed_categories, seed_units):
        """Test getting total opening value."""
        repo = OpeningStockRepository(test_db)
        
        repo.record(
            product_id=sample_product.id,
            quantity_base_unit=Decimal("1000"),
            cost_per_base_unit=Decimal("15.50")
        )
        
        total = repo.get_total_opening_value()
        
        assert total >= Decimal("15500")
