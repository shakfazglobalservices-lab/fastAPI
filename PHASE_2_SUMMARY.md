# Phase 2: Products, Units, Prices & Opening Stock

## Overview

Phase 2 implements a complete product configuration system with flexible multi-unit support, accurate unit conversion engine using Decimal precision, comprehensive price history tracking, and opening stock management. This phase builds on Phase 1's authentication and user management foundations.

**Status**: ✅ Complete
**Tests**: 105 tests, 87% coverage
**Completion Date**: December 12, 2026

---

## Architecture

### Component Hierarchy

```
Product Management System
├── Database Layer
│   ├── Models (product.py)
│   │   ├── Category
│   │   ├── Unit
│   │   ├── UnitConversion
│   │   ├── Product
│   │   ├── ProductUnit
│   │   ├── ProductPrice
│   │   └── OpeningStock
│   │
│   └── Repositories (product_repository.py)
│       ├── CategoryRepository
│       ├── UnitRepository
│       ├── ProductRepository
│       ├── ProductUnitRepository
│       ├── ProductPriceRepository
│       └── OpeningStockRepository
│
├── Service Layer
│   ├── ProductService (product_service.py)
│   │   └── Coordinates all product operations
│   │
│   └── Converter (converters.py)
│       └── Unit conversion engine with caching
│
└── UI Layer
    ├── ProductListWindow (products_window.py)
    │   └── Display products with search/filter/pagination
    │
    ├── ProductRegistrationWizard (product_registration_form.py)
    │   └── 7-step product registration workflow
    │
    └── Price Management Dialogs (price_management_dialog.py)
        ├── PriceManagementDialog
        └── PriceHistoryDialog
```

### Database Schema

```
categories
├── id (UUID, PK)
├── name (String, Unique)
├── description (Text)
└── is_active (Boolean)

units
├── id (UUID, PK)
├── name (String, Unique)
├── code (String, Unique)
├── unit_type (String)
│   └── Values: "count", "weight", "volume", "length", "area", "time"
├── description (Text)
└── is_active (Boolean)

unit_conversions (Global and Product-Specific)
├── id (UUID, PK)
├── from_unit_id (UUID, FK → units)
├── to_unit_id (UUID, FK → units)
├── ratio (Numeric 18,6)
├── product_id (UUID, FK → products, Nullable)
├── description (Text)
└── is_active (Boolean)

products
├── id (UUID, PK)
├── name (String)
├── sku (String, Unique)
├── barcode (String, Nullable)
├── category_id (UUID, FK → categories)
├── base_unit_id (UUID, FK → units)
├── description (Text)
├── is_active (Boolean)
└── created_at (DateTime)

product_units
├── id (UUID, PK)
├── product_id (UUID, FK → products)
├── unit_id (UUID, FK → units)
├── conversion_ratio (Numeric 18,6)
├── is_enabled (Boolean)
└── display_order (String)

product_prices (Price History)
├── id (UUID, PK)
├── product_id (UUID, FK → products)
├── product_unit_id (UUID, FK → product_units, Nullable)
├── selling_price (Numeric 18,6)
├── minimum_price (Numeric 18,6, Nullable)
├── effective_from (DateTime)
├── effective_to (DateTime, Nullable)
├── is_active (Boolean)
└── created_at (DateTime)

opening_stock
├── id (UUID, PK)
├── product_id (UUID, FK → products)
├── quantity_base_unit (Numeric 18,6)
├── cost_per_base_unit (Numeric 18,6)
├── total_value (Numeric 18,6)
├── notes (Text)
└── created_at (DateTime)
```

---

## Key Features

### 1. Flexible Multi-Unit System

**Concept**: Each product has a base unit (for internal tracking) plus any number of additional units (for purchasing/selling).

**Example**:
- Base Unit: Kilogram (kg)
- Purchase Units: Carton (1 carton = 25 kg), Box (1 box = 5 kg)
- Selling Units: Bag (1 bag = 1 kg), Small Pack (1 small pack = 500 g)

**Implementation**:
- `ProductUnit` table links products to units with conversion ratios
- All conversions are relative to the base unit
- Simplifies calculations and reduces conversion errors

**Use Cases**:
- Bulk buying in large units, retail selling in small units
- Different suppliers using different units
- Product variants with different packaging

### 2. Accurate Unit Conversion Engine

**Technology**: Decimal-based with ROUND_HALF_UP rounding

**Features**:
- Global conversions (kg ↔ g, liter ↔ ml, etc.)
- Product-specific conversions (box = 10 units for product A, 12 for product B)
- In-memory caching for performance
- Lazy cache loading

**Example Conversions**:
```
1 kg = 1000 g
1 liter = 1000 ml
1 carton = 25 kg
1 kg = 2.20462 lb
```

**Methods**:
- `convert_quantity()`: Convert between any two units
- `get_base_unit_quantity()`: Convert to base unit
- `get_display_quantity()`: Convert from base unit to display unit
- `validate_conversion_path()`: Check if conversion exists

### 3. Price History Tracking

**Purpose**: Maintain financial audit trail and retrieve historical costs for COGS calculations.

**Features**:
- Track when prices change
- Support effective dates (future prices)
- Multiple prices per unit (for different customer segments)
- Automatic deactivation of old prices
- Price statistics (min, max, average)

**Fields**:
- `selling_price`: Current price
- `minimum_price`: Floor price (optional)
- `effective_from`: When price becomes valid
- `effective_to`: When price expires
- `is_active`: Whether price is currently in use

**Example Timeline**:
```
2026-01-01: Price = 100 (old, inactive)
2026-06-01: Price = 110 (old, inactive)
2026-12-01: Price = 120 (current, active)
```

### 4. Opening Stock Management

**Purpose**: Track initial inventory and calculate inventory value.

**Fields**:
- `quantity_base_unit`: Opening quantity in base unit
- `cost_per_base_unit`: Cost per unit
- `total_value`: Calculated as quantity × cost (for valuation)

**Use Cases**:
- System initialization
- Inventory audits
- Weighted average cost calculations

---

## Workflows

### Workflow 1: Product Registration (Complete Flow)

**Step-by-Step**:

1. **Product Information**
   - Enter name, SKU, barcode, category, description
   - SKU must be unique
   - Validation at each field

2. **Select Base Unit**
   - Choose primary unit for internal tracking
   - Affects all quantity conversions
   - Cannot be changed after registration

3. **Add Purchase Units** (Optional)
   - Add units used for buying (carton, box, etc.)
   - Define conversion ratio (e.g., 1 carton = 25 kg)
   - Multiple units supported

4. **Add Selling Units** (Optional)
   - Add units used for selling (bag, pack, etc.)
   - Define conversion ratio (e.g., 1 bag = 1 kg)
   - Multiple units supported

5. **Set Unit Prices**
   - Set selling price for each unit
   - Optional minimum price
   - All prices saved to history

6. **Record Opening Stock**
   - Enter opening quantity (in base unit)
   - Enter cost per base unit
   - System calculates total value
   - Optional notes (e.g., "Initial inventory from warehouse")

7. **Review & Confirm**
   - Display complete product summary
   - Verify all details before saving
   - Atomic transaction (all-or-nothing)

**Validation**:
- Product name and SKU are required
- SKU must be unique
- Conversion ratios must be positive
- Prices must be positive
- Opening cost must be positive

---

### Workflow 2: Search and Filter Products

**Features**:

1. **Search** (Case-Insensitive)
   - By product name
   - By SKU
   - By barcode

2. **Filter**
   - By category
   - By active status

3. **Display**
   - Paginated table (25 items/page)
   - Columns: SKU, Name, Category, Base Unit, Current Price, Opening Stock
   - Action buttons: Edit, Delete

**Example Search**:
```
Query: "rice"
Results:
- RICE-001: Basmati Rice
- RICE-002: White Rice
- RICE-003: Brown Rice
```

---

### Workflow 3: Update Product Prices

**Step-by-Step**:

1. **Access Price Management**
   - From product list → Edit button
   - Opens PriceManagementDialog

2. **Review Price History**
   - Display all historical prices
   - Show effective dates
   - Indicate active price with green highlight

3. **Update Price**
   - Enter new selling price
   - Optional minimum price (validation: min < selling)
   - Set effective date
   - Add optional notes

4. **Save**
   - Deactivates old price automatically
   - Creates new price record
   - Updates price history

**Example History**:
```
2026-01-01 | 100.00 | —      | Inactive
2026-06-01 | 110.00 | —      | Inactive
2026-12-01 | 120.00 | 100.00 | Active ✓
```

---

### Workflow 4: Unit Conversion

**Use Case**: Calculate how many bags needed to fulfill order.

**Example**:
```
Customer order: 50 kg rice
Available unit: 1 bag = 1 kg

Calculation:
get_display_quantity(
  base_quantity=50,
  target_unit_id=bag_id,
  product_id=rice_id
)
Result: 50 bags needed
```

---

## Service Layer

### ProductService

**Location**: `app/services/product_service.py`

**Key Methods**:

#### Product Management
```python
# Register new product
product = service.register_product(
    name="Basmati Rice",
    sku="RICE-001",
    category_id=category_uuid,
    base_unit_id=unit_uuid,
    barcode="123456789",
    description="Premium rice"
)

# Update product
product = service.update_product(
    product_id=product_uuid,
    name="New Name",
    is_active=False
)

# Search products
products = service.search_products(
    query="rice",
    category_id=category_uuid,
    is_active=True
)

# Get single product
product = service.get_product(product_uuid)
```

#### Unit Management
```python
# Add unit to product
product_unit = service.add_unit_to_product(
    product_id=product_uuid,
    unit_id=unit_uuid,
    conversion_ratio=Decimal("0.001")
)

# Get product units
units = service.get_product_units(product_uuid)
```

#### Price Management
```python
# Set selling price
price = service.set_selling_price(
    product_id=product_uuid,
    selling_price=Decimal("25.50"),
    minimum_price=Decimal("20.00")
)

# Get active price
price = service.get_active_price(product_uuid)

# Get price history
history = service.get_price_history(product_uuid)
```

#### Stock Management
```python
# Record opening stock
stock = service.record_opening_stock(
    product_id=product_uuid,
    quantity_base_unit=Decimal("1000"),
    cost_per_base_unit=Decimal("15.50"),
    notes="Initial stock"
)

# Get opening stock
stock = service.get_opening_stock(product_uuid)
```

---

### Converter

**Location**: `app/services/converters.py`

**Key Methods**:

```python
# Convert between units
result = converter.convert_quantity(
    from_quantity=Decimal("1"),
    from_unit_id=kg_uuid,
    to_unit_id=g_uuid,
    product_id=product_uuid,  # Optional, for product-specific conversion
    decimal_places=2
)
# Result: 1000 (kg → g)

# Convert to base unit
base_qty = converter.get_base_unit_quantity(
    quantity=Decimal("1000"),
    unit_id=g_uuid,
    product_id=product_uuid
)
# Result: 1 (1000 g → 1 kg)

# Convert from base unit
display_qty = converter.get_display_quantity(
    base_quantity=Decimal("1"),
    target_unit_id=g_uuid,
    product_id=product_uuid
)
# Result: 1000 (1 kg → 1000 g)

# Validate conversion path
exists = converter.validate_conversion_path(
    from_unit_id=kg_uuid,
    to_unit_id=g_uuid
)
# Result: True if conversion exists

# Cache management
converter.clear_cache()
converter.reload_cache()
stats = converter.get_cache_stats()
```

---

## Unit System

### Standard Units (Seeded)

**Count Units** (4):
- Pieces (pcs)
- Dozens (dz)
- Cases (case)
- Cartons (ctn)

**Weight Units** (5):
- Kilogram (kg)
- Gram (g)
- Milligram (mg)
- Pound (lb)
- Ounce (oz)

**Volume Units** (4):
- Liter (l)
- Milliliter (ml)
- Gallon (gal)
- Pint (pt)

**Length Units** (5):
- Meter (m)
- Centimeter (cm)
- Millimeter (mm)
- Inch (in)
- Foot (ft)
- Yard (yd)

**Area Units** (2):
- Square Meter (m²)
- Square Foot (ft²)

**Time Units** (2):
- Hour (h)
- Minute (min)

### Global Conversions (Seeded)

```
Weight:
1 kg = 1000 g = 1000000 mg
1 kg = 2.20462 lb = 35.274 oz

Volume:
1 l = 1000 ml
1 gal = 3.78541 l

Length:
1 m = 100 cm = 1000 mm
1 m = 3.28084 ft = 39.3701 in
1 ft = 12 in

Count:
1 dozen = 12 pieces
1 case = 24 pieces
```

---

## Testing

### Test Coverage

| Module | Tests | Coverage |
|--------|-------|----------|
| Converter | 27 | 77% |
| ProductService | 48 | 84% |
| Repositories | 30 | 97% |
| **Total** | **105** | **87%** |

### Test Categories

**Converter Tests** (`test_converters.py`):
- Basic functionality (same unit, error cases)
- Conversions with actual ratios
- Base unit conversions
- Display unit conversions
- Caching behavior
- Decimal precision
- Product-specific conversions

**ProductService Tests** (`test_product_service.py`):
- Product registration and updates
- Unit management
- Price management
- Opening stock
- Product search
- Category and unit operations

**Repository Tests** (`test_repositories.py`):
- CRUD operations for all entities
- Search and filtering
- Validation and constraints
- Price history tracking
- Atomic transactions

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app.services.converters --cov=app.services.product_service --cov-report=term-missing

# Run specific test class
pytest tests/test_product_service.py::TestProductPrices -v

# Run with detailed output
pytest tests/ -vv --tb=short
```

---

## Technical Decisions

| Decision | Rationale | Alternative Rejected |
|----------|-----------|----------------------|
| **Decimal(18,6) precision** | Avoids floating-point rounding errors in financial calculations | Float (accumulates errors) |
| **ProductPrice history tracking** | Enables audit trail and COGS calculations | Single price field (can't track changes) |
| **Product-specific conversions** | Supports different unit ratios per product (e.g., box = 10 for product A, 12 for product B) | Global conversions only (inflexible) |
| **Opening cost required** | Needed for inventory valuation and weighted average costing | Optional cost (can't value stock) |
| **In-memory conversion cache** | Improves performance for frequent conversions | Database lookup every time (slow) |
| **ROUND_HALF_UP rounding** | Standard rounding method used in accounting | ROUND_DOWN (biased), ROUND_UP (biased) |
| **Case-insensitive search** | Better user experience, matches expectations | Exact case matching (poor UX) |
| **Base unit approach** | Simplifies conversions (all ratios relative to base) | Store all pairwise ratios (complex) |

---

## Performance Considerations

### Optimization Techniques

1. **Conversion Caching**
   - Cache loaded on first conversion request
   - Lazy loading strategy
   - Significantly reduces database queries

2. **Pagination**
   - ProductListWindow uses 25 items per page
   - Prevents loading thousands of products at once
   - Improves UI responsiveness

3. **Decimal Precision**
   - Uses Numeric(18,6) for financial data
   - Avoids float precision issues
   - Ensures accurate calculations

### Query Patterns

```python
# Efficient: Uses index on SKU
product = repo.get_by_sku("RICE-001")

# Efficient: Filters active products first
active_products = service.get_all_active_products()

# Efficient: Partial search with ILIKE
results = service.search_products(query="rice")
```

---

## Error Handling

### Exception Hierarchy

```
ValidationError
├── Empty product name
├── Duplicate SKU
├── Invalid unit ratio
├── Invalid price (zero/negative)
└── Invalid opening cost

RecordNotFound
├── Product not found
├── Category not found
├── Unit not found
└── Conversion not found

DatabaseError
├── Transaction failure
└── Constraint violation
```

### Examples

```python
try:
    product = service.register_product(...)
except ValidationError as e:
    # Handle validation error
    logger.error(f"Validation failed: {e}")
    show_error_dialog(str(e))
except RecordNotFound as e:
    # Handle not found error
    logger.error(f"Record not found: {e}")
    show_error_dialog("Category not found")
except DatabaseError as e:
    # Handle database error
    logger.error(f"Database error: {e}")
    show_error_dialog("Failed to save product")
```

---

## Security & Data Integrity

### Input Validation

- Empty strings rejected
- Decimal values validated (no negative, no zero for prices/costs)
- UUID format validated
- Unique constraints enforced (SKU, barcode, unit codes)

### Atomic Transactions

```python
try:
    # All operations succeed or all fail
    product = service.register_product(...)
    for unit in units:
        service.add_unit_to_product(...)
    for price in prices:
        service.set_selling_price(...)
    service.record_opening_stock(...)
    self.session.commit()
except Exception:
    self.session.rollback()
    raise
```

### Audit Trail

- Price history maintained (effective_from, effective_to)
- Opening stock recorded with timestamp
- All changes timestamped in database

---

## Integration Points

### Phase 1 Integration
- Uses User management from Phase 1
- Respects role-based permissions
- Audit logging available through AuditRepository

### Phase 3 (Upcoming)
- Converter will be used for inventory calculations
- Price history needed for COGS calculations
- Opening stock needed for inventory valuation

---

## Future Enhancements

### Planned for Phase 3+

1. **Inventory Tracking**
   - Track stock levels by unit
   - Calculate stock value using opening cost and conversions

2. **Bulk Pricing**
   - Different prices by quantity tier
   - Volume discounts

3. **Unit Reclassification**
   - Allow changing base unit (migration logic)
   - Convert all quantities to new base unit

4. **Price Versioning**
   - Multiple currency support
   - Tax calculation integration

5. **Advanced Conversions**
   - Bidirectional conversion paths
   - Automatic reverse conversion calculation

---

## Documentation Files

| File | Purpose |
|------|---------|
| `PHASE_2_SUMMARY.md` | This document - comprehensive Phase 2 overview |
| `DATABASE_DESIGN.md` | Detailed schema documentation |
| `app/database/models/product.py` | Model docstrings and type hints |
| `app/services/product_service.py` | Service method docstrings |
| `app/services/converters.py` | Converter method docstrings |
| `tests/test_*.py` | Test examples and usage patterns |

---

## Quick Reference

### Key Classes

```python
from app.database.models.product import (
    Category, Unit, Product, ProductUnit, ProductPrice, OpeningStock
)
from app.services.product_service import ProductService
from app.services.converters import Converter
from app.database.repositories.product_repository import (
    CategoryRepository, UnitRepository, ProductRepository, ...
)
```

### Common Operations

```python
# Initialize services
session = get_db_session()
product_service = ProductService(session)
converter = Converter(session)

# Register product
product = product_service.register_product(
    name="Rice", sku="RICE-001", category_id=cat_id, base_unit_id=unit_id
)

# Add unit
product_service.add_unit_to_product(
    product_id=product.id, unit_id=bag_id, conversion_ratio=Decimal("1")
)

# Set price
product_service.set_selling_price(
    product_id=product.id, selling_price=Decimal("25.00")
)

# Record opening stock
product_service.record_opening_stock(
    product_id=product.id,
    quantity_base_unit=Decimal("1000"),
    cost_per_base_unit=Decimal("15.00")
)

# Convert units
qty = converter.convert_quantity(
    from_quantity=Decimal("100"),
    from_unit_id=from_unit.id,
    to_unit_id=to_unit.id,
    product_id=product.id
)
```

---

## Support & Troubleshooting

### Common Issues

**Issue**: "No conversion defined from X to Y"
- **Cause**: Conversion ratio not found in database
- **Solution**: Add conversion using `add_conversion()` method

**Issue**: Price validation fails
- **Cause**: Price is zero, negative, or minimum > selling
- **Solution**: Use positive prices, minimum < selling price

**Issue**: Search returns no results
- **Cause**: Product not active or exact SKU/barcode match required
- **Solution**: Check product is active, use partial search for name

---

## Version Information

- **Phase**: 2 of 5
- **Release Date**: December 12, 2026
- **Python**: 3.14+
- **SQLAlchemy**: 2.0.23+
- **Status**: ✅ Production Ready

---

**Last Updated**: December 12, 2026
**Next Phase**: Phase 3 - Inventory & Stock Management
