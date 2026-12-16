"""
Unit conversion engine for accurate quantity conversions.

Implements Decimal-based conversions with in-memory caching for performance.
Handles both global and product-specific conversion ratios.
"""

from typing import Optional, Dict, Tuple, List
from uuid import UUID
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache

from sqlalchemy.orm import Session

from app.core.logger import get_logger
from app.core.exceptions import ValidationError, RecordNotFound
from app.database.repositories.repository_factory import RepositoryFactory
from app.database.models.product import Unit, UnitConversion, Product

logger = get_logger(__name__)


class Converter:
    """
    Unit conversion engine.
    
    Handles conversion between units using Decimal for precision.
    Supports both global and product-specific conversion ratios.
    Caches conversions in memory for performance.
    """

    def __init__(self, session: Session):
        """
        Initialize converter.
        
        Args:
            session: Database session
        """
        self.session = session
        self.repos = RepositoryFactory(session)
        
        # In-memory cache: (from_unit_id, to_unit_id, product_id) -> ratio
        self._conversion_cache: Dict[Tuple[UUID, UUID, Optional[UUID]], Decimal] = {}
        self._cache_loaded = False

    def _load_conversions(self) -> None:
        """
        Load all conversions into memory cache.
        
        Called lazily on first conversion request.
        """
        if self._cache_loaded:
            return
        
        try:
            # Load all active global conversions
            conversions = self.session.query(UnitConversion)\
                .filter(UnitConversion.is_active == True)\
                .all()
            
            for conv in conversions:
                key = (conv.from_unit_id, conv.to_unit_id, conv.product_id)
                self._conversion_cache[key] = Decimal(str(conv.ratio))
            
            self._cache_loaded = True
            logger.debug(f"Loaded {len(self._conversion_cache)} conversions into cache")
        except Exception as e:
            logger.error(f"Error loading conversions: {e}")
            raise

    def _get_conversion_ratio(
        self,
        from_unit_id: UUID,
        to_unit_id: UUID,
        product_id: Optional[UUID] = None
    ) -> Optional[Decimal]:
        """
        Get conversion ratio from internal cache.
        
        Checks product-specific first, then global.
        
        Args:
            from_unit_id: Source unit
            to_unit_id: Target unit
            product_id: Optional product ID for product-specific conversions
            
        Returns:
            Conversion ratio, or None if not found
        """
        self._load_conversions()
        
        # Try product-specific first
        if product_id:
            key = (from_unit_id, to_unit_id, product_id)
            if key in self._conversion_cache:
                return self._conversion_cache[key]
        
        # Try global conversion
        global_key = (from_unit_id, to_unit_id, None)
        if global_key in self._conversion_cache:
            return self._conversion_cache[global_key]
        
        return None

    def convert_quantity(
        self,
        from_quantity: Decimal,
        from_unit_id: UUID,
        to_unit_id: UUID,
        product_id: Optional[UUID] = None,
        decimal_places: int = 6
    ) -> Decimal:
        """
        Convert quantity from one unit to another.
        
        Args:
            from_quantity: Quantity in source unit
            from_unit_id: Source unit ID
            to_unit_id: Target unit ID
            product_id: Optional product ID for product-specific conversions
            decimal_places: Number of decimal places to round to
            
        Returns:
            Converted quantity in target unit
            
        Raises:
            ValidationError: If conversion not possible or invalid input
        """
        # Validate input
        if from_quantity is None:
            raise ValidationError("Quantity cannot be None")
        
        from_quantity = Decimal(str(from_quantity))
        
        if from_quantity < 0:
            raise ValidationError("Quantity cannot be negative")
        
        # Same unit, no conversion needed
        if from_unit_id == to_unit_id:
            return from_quantity
        
        # Get conversion ratio
        ratio = self._get_conversion_ratio(from_unit_id, to_unit_id, product_id)
        
        if ratio is None:
            raise ValidationError(
                f"No conversion defined from {from_unit_id} to {to_unit_id}"
            )
        
        # Perform conversion
        result = from_quantity * ratio
        
        # Round to specified decimal places
        if decimal_places >= 0:
            quantizer = Decimal(10) ** -decimal_places
            result = result.quantize(quantizer, rounding=ROUND_HALF_UP)
        
        logger.debug(
            f"Converted {from_quantity} {from_unit_id} to {result} {to_unit_id}"
        )
        
        return result

    def get_base_unit_quantity(
        self,
        quantity: Decimal,
        unit_id: UUID,
        product_id: Optional[UUID] = None,
        decimal_places: int = 6
    ) -> Decimal:
        """
        Convert any quantity to base unit quantity.
        
        Args:
            quantity: Quantity in given unit
            unit_id: Unit ID
            product_id: Product ID (required to get base unit)
            decimal_places: Number of decimal places to round to
            
        Returns:
            Equivalent quantity in base unit
            
        Raises:
            ValidationError: If conversion fails
            RecordNotFound: If product not found
        """
        if not product_id:
            raise ValidationError("Product ID required to convert to base unit")
        
        # Get product and base unit
        product = self.repos.product.read_or_404(product_id)
        
        # Same unit as base, no conversion needed
        if unit_id == product.base_unit_id:
            return Decimal(str(quantity))
        
        # Convert to base unit
        return self.convert_quantity(
            from_quantity=quantity,
            from_unit_id=unit_id,
            to_unit_id=product.base_unit_id,
            product_id=product_id,
            decimal_places=decimal_places
        )

    def get_display_quantity(
        self,
        base_quantity: Decimal,
        target_unit_id: UUID,
        product_id: Optional[UUID] = None,
        decimal_places: int = 6
    ) -> Decimal:
        """
        Convert base unit quantity to display unit quantity.
        
        Args:
            base_quantity: Quantity in base unit
            target_unit_id: Target display unit ID
            product_id: Product ID (required to get base unit)
            decimal_places: Number of decimal places to round to
            
        Returns:
            Equivalent quantity in target unit
            
        Raises:
            ValidationError: If conversion fails
            RecordNotFound: If product not found
        """
        if not product_id:
            raise ValidationError("Product ID required to convert from base unit")
        
        # Get product and base unit
        product = self.repos.product.read_or_404(product_id)
        
        # Same unit as base, no conversion needed
        if target_unit_id == product.base_unit_id:
            return Decimal(str(base_quantity))
        
        # Convert from base unit
        return self.convert_quantity(
            from_quantity=base_quantity,
            from_unit_id=product.base_unit_id,
            to_unit_id=target_unit_id,
            product_id=product_id,
            decimal_places=decimal_places
        )

    def add_conversion(
        self,
        from_unit_id: UUID,
        to_unit_id: UUID,
        ratio: Decimal,
        product_id: Optional[UUID] = None,
        description: Optional[str] = None
    ) -> UnitConversion:
        """
        Add a new conversion ratio.
        
        Updates cache automatically.
        
        Args:
            from_unit_id: Source unit ID
            to_unit_id: Target unit ID
            ratio: Conversion ratio
            product_id: Optional product ID for product-specific conversion
            description: Optional description
            
        Returns:
            Created UnitConversion
            
        Raises:
            ValidationError: If validation fails
        """
        if ratio <= 0:
            raise ValidationError("Ratio must be positive")
        
        ratio = Decimal(str(ratio))
        
        try:
            # Create conversion
            conversion = UnitConversion(
                from_unit_id=from_unit_id,
                to_unit_id=to_unit_id,
                ratio=ratio,
                product_id=product_id,
                description=description,
                is_active=True
            )
            self.session.add(conversion)
            self.session.flush()
            
            # Update cache
            key = (from_unit_id, to_unit_id, product_id)
            self._conversion_cache[key] = ratio
            
            logger.info(f"Added conversion: {from_unit_id} → {to_unit_id} (ratio: {ratio})")
            return conversion
        except Exception as e:
            logger.error(f"Error adding conversion: {e}")
            raise

    def clear_cache(self) -> None:
        """Clear conversion cache."""
        self._conversion_cache.clear()
        self._cache_loaded = False
        logger.debug("Conversion cache cleared")

    def reload_cache(self) -> None:
        """Reload conversion cache."""
        self.clear_cache()
        self._load_conversions()
        logger.debug("Conversion cache reloaded")

    # Utility methods

    def get_conversions_from_unit(
        self,
        from_unit_id: UUID,
        product_id: Optional[UUID] = None
    ) -> List[Tuple[Unit, Decimal]]:
        """
        Get all possible conversions from a unit.
        
        Args:
            from_unit_id: Source unit ID
            product_id: Optional product ID
            
        Returns:
            List of (target_unit, ratio) tuples
        """
        self._load_conversions()
        
        results = []
        
        # Collect all conversions from this unit
        conversion_keys = []
        
        # Product-specific first
        if product_id:
            for (from_id, to_id, prod_id), ratio in self._conversion_cache.items():
                if from_id == from_unit_id and prod_id == product_id:
                    conversion_keys.append((to_id, ratio))
        
        # Then global
        for (from_id, to_id, prod_id), ratio in self._conversion_cache.items():
            if from_id == from_unit_id and prod_id is None:
                conversion_keys.append((to_id, ratio))
        
        # Remove duplicates (product-specific overrides global)
        seen = set()
        for to_id, ratio in conversion_keys:
            if to_id not in seen:
                seen.add(to_id)
                target_unit = self.repos.unit.read(to_id)
                if target_unit:
                    results.append((target_unit, ratio))
        
        return results

    def validate_conversion_path(
        self,
        from_unit_id: UUID,
        to_unit_id: UUID,
        product_id: Optional[UUID] = None
    ) -> bool:
        """
        Check if conversion is possible between two units.
        
        Args:
            from_unit_id: Source unit ID
            to_unit_id: Target unit ID
            product_id: Optional product ID
            
        Returns:
            True if conversion is possible
        """
        return self._get_conversion_ratio(from_unit_id, to_unit_id, product_id) is not None

    def get_cache_stats(self) -> Dict[str, int]:
        """Get cache statistics."""
        return {
            "cached_conversions": len(self._conversion_cache),
            "cache_loaded": self._cache_loaded,
        }
