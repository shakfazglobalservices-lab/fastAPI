"""
Pytest configuration and shared fixtures.
"""

import os
import pytest
from decimal import Decimal
from uuid import uuid4
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from app.database.models.base import Base
from app.database.models.auth import User, Role, Permission
from app.database.models.product import Category, Unit, UnitConversion, Product, ProductUnit, ProductPrice, OpeningStock
from app.database.repositories.repository_factory import RepositoryFactory
from app.services.product_service import ProductService
from app.services.converters import Converter


@pytest.fixture(scope="function")
def test_db():
    """Create in-memory SQLite database for testing."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
    # Create all tables
    Base.metadata.create_all(engine)
    
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db_session = SessionLocal()
    
    yield db_session
    
    db_session.close()
    Base.metadata.drop_all(engine)


@pytest.fixture(scope="function")
def seed_units(test_db: Session):
    """Seed test database with standard units."""
    units_data = [
        # Count units
        ("Pieces", "pcs", "count"),
        ("Dozens", "dz", "count"),
        ("Cases", "case", "count"),
        ("Cartons", "ctn", "count"),
        
        # Weight units
        ("Kilogram", "kg", "weight"),
        ("Gram", "g", "weight"),
        ("Milligram", "mg", "weight"),
        ("Pound", "lb", "weight"),
        ("Ounce", "oz", "weight"),
        
        # Volume units
        ("Liter", "l", "volume"),
        ("Milliliter", "ml", "volume"),
        ("Gallon", "gal", "volume"),
        ("Pint", "pt", "volume"),
        
        # Length units
        ("Meter", "m", "length"),
        ("Centimeter", "cm", "length"),
        ("Millimeter", "mm", "length"),
        ("Inch", "in", "length"),
        ("Foot", "ft", "length"),
        ("Yard", "yd", "length"),
        
        # Area units
        ("Square Meter", "m2", "area"),
        ("Square Foot", "ft2", "area"),
        
        # Time units
        ("Hour", "h", "time"),
        ("Minute", "min", "time"),
    ]
    
    units = {}
    for name, code, unit_type in units_data:
        unit = Unit(
            id=uuid4(),
            name=name,
            code=code,
            unit_type=unit_type,
            is_active=True
        )
        test_db.add(unit)
        units[code] = unit
    
    test_db.flush()
    return units


@pytest.fixture(scope="function")
def seed_categories(test_db: Session):
    """Seed test database with categories."""
    categories_data = [
        ("Grains", "Rice, wheat, flour"),
        ("Spices", "Powders and whole spices"),
        ("Legumes", "Lentils, beans, pulses"),
        ("Dairy", "Milk, cheese, yogurt"),
        ("Oils", "Cooking and specialty oils"),
    ]
    
    categories = {}
    for name, desc in categories_data:
        cat = Category(
            id=uuid4(),
            name=name,
            description=desc,
            is_active=True
        )
        test_db.add(cat)
        categories[name] = cat
    
    test_db.flush()
    return categories


@pytest.fixture(scope="function")
def seed_conversions(test_db: Session, seed_units):
    """Seed test database with unit conversions."""
    units = seed_units
    conversions_data = [
        # Weight conversions
        ("kg", "g", Decimal("1000")),
        ("g", "mg", Decimal("1000")),
        ("kg", "lb", Decimal("2.20462")),
        ("lb", "oz", Decimal("16")),
        
        # Volume conversions
        ("l", "ml", Decimal("1000")),
        ("gal", "l", Decimal("3.78541")),
        ("l", "pt", Decimal("2.11338")),
        
        # Length conversions
        ("m", "cm", Decimal("100")),
        ("cm", "mm", Decimal("10")),
        ("m", "ft", Decimal("3.28084")),
        ("ft", "in", Decimal("12")),
        
        # Count conversions
        ("dz", "pcs", Decimal("12")),
        ("case", "pcs", Decimal("24")),
    ]
    
    for from_code, to_code, ratio in conversions_data:
        from_unit = units[from_code]
        to_unit = units[to_code]
        
        conv = UnitConversion(
            id=uuid4(),
            from_unit_id=from_unit.id,
            to_unit_id=to_unit.id,
            ratio=ratio,
            product_id=None,
            is_active=True
        )
        test_db.add(conv)
    
    test_db.flush()


@pytest.fixture(scope="function")
def product_service(test_db: Session):
    """Create ProductService instance for testing."""
    return ProductService(test_db)


@pytest.fixture(scope="function")
def converter(test_db: Session):
    """Create Converter instance for testing."""
    return Converter(test_db)


@pytest.fixture(scope="function")
def sample_product(test_db: Session, seed_categories, seed_units):
    """Create a sample product for testing."""
    category = seed_categories["Grains"]
    base_unit = seed_units["kg"]
    
    product = Product(
        id=uuid4(),
        name="Basmati Rice",
        sku="RICE-001",
        category_id=category.id,
        base_unit_id=base_unit.id,
        barcode="1234567890",
        description="Premium basmati rice",
        is_active=True
    )
    test_db.add(product)
    test_db.flush()
    return product
