"""
Inventory and stock management service.

Handles stock level queries, movements recording, reorder management, and stock reconciliation.
"""

from decimal import Decimal
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.logger import get_logger
from app.core.exceptions import ValidationError, RecordNotFound
from app.database.repositories.repository_factory import RepositoryFactory
from app.database.models.inventory import (
    StockMovement, StockMovementType, StockAdjustment, AdjustmentType
)
from app.database.models.product import Product
from app.database.models.product import OpeningStock
from app.services.sync_payload import queue_model

logger = get_logger(__name__)


class InventoryService:
    """
    Inventory management service.
    
    Coordinates stock movements, adjustments, and inventory queries.
    Uses Decimal for all numeric operations to ensure precision.
    """

    def __init__(self, session: Session):
        """
        Initialize inventory service.
        
        Args:
            session: Database session
        """
        self.session = session
        self.repos = RepositoryFactory(session)

    # ============================================================
    # STOCK LEVEL QUERIES
    # ============================================================

    def get_stock_level(self, product_id: UUID) -> Decimal:
        """
        Get current stock level for a product.
        
        Args:
            product_id: Product ID
            
        Returns:
            Current stock quantity in base unit
        """
        try:
            # Validate product exists
            self.repos.product.read_or_404(product_id)
            
            level = self.repos.stock_movement.get_product_stock_level(product_id)
            # Older product registrations stored opening quantity only in
            # opening_stocks. Use it as a baseline until a movement backfill
            # is performed; avoid double-counting products with an OPENING row.
            has_opening_movement = self.session.query(StockMovement).filter(
                StockMovement.product_id == product_id,
                StockMovement.movement_type == StockMovementType.OPENING,
            ).first()
            if has_opening_movement is None:
                opening = self.session.query(OpeningStock).filter(
                    OpeningStock.product_id == product_id
                ).order_by(OpeningStock.stock_date.desc()).first()
                if opening:
                    level += Decimal(str(opening.quantity_base_unit or 0))
            return level
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Error getting stock level: {e}")
            raise

    def get_low_stock_products(
        self,
        threshold: Optional[Decimal] = None
    ) -> List[Dict[str, Any]]:
        """
        Get products below reorder level.
        
        Args:
            threshold: Custom threshold (uses product reorder_level if not provided)
            
        Returns:
            List of products with low stock
        """
        try:
            products = self.repos.product.get_all_active()
            low_stock = []
            
            for product in products:
                # Skip if no reorder level set
                if not product.reorder_level:
                    continue
                
                current_level = self.get_stock_level(product.id)
                reorder_threshold = threshold or product.reorder_level
                
                if current_level <= reorder_threshold:
                    low_stock.append({
                        "product_id": product.id,
                        "product": product,
                        "current_level": current_level,
                        "reorder_level": product.reorder_level,
                        "reorder_quantity": product.reorder_quantity,
                        "shortage": product.reorder_level - current_level
                    })
            
            # Sort by shortage amount (most urgent first)
            low_stock.sort(key=lambda x: x["shortage"], reverse=True)
            return low_stock
        except Exception as e:
            logger.error(f"Error getting low stock products: {e}")
            raise

    def get_stock_summary(self) -> Dict[str, Any]:
        """
        Get overall inventory summary.
        
        Returns:
            Summary with total products, total stock value, low stock count
        """
        try:
            all_products = self.repos.product.get_all_active()
            
            total_products = len(all_products)
            total_stock_items = 0
            total_stock_value = Decimal(0)
            low_stock_count = 0
            
            for product in all_products:
                stock_level = self.get_stock_level(product.id)
                total_stock_items += stock_level
                
                # Get current price
                price = self.repos.product_price.get_active_price(product.id)
                if price:
                    total_stock_value += stock_level * price.selling_price
                
                # Check if low stock
                if product.reorder_level and stock_level <= product.reorder_level:
                    low_stock_count += 1
            
            return {
                "total_products": total_products,
                "total_stock_items": total_stock_items,
                "total_stock_value": total_stock_value,
                "low_stock_count": low_stock_count
            }
        except Exception as e:
            logger.error(f"Error getting stock summary: {e}")
            raise

    # ============================================================
    # STOCK MOVEMENTS
    # ============================================================

    def record_opening_stock(
        self,
        product_id: UUID,
        quantity: Decimal,
        unit_id: UUID,
        notes: Optional[str] = None,
        created_by: Optional[UUID] = None
    ) -> StockMovement:
        """
        Record opening stock movement.
        
        Args:
            product_id: Product ID
            quantity: Quantity in base unit
            unit_id: Unit ID
            notes: Optional notes
            created_by: User ID
            
        Returns:
            Created StockMovement
        """
        try:
            quantity = Decimal(str(quantity))
            if quantity <= 0:
                raise ValidationError("Opening stock quantity must be positive")
            
            movement = self.repos.stock_movement.create(
                product_id=product_id,
                movement_type=StockMovementType.OPENING,
                quantity_base_unit=quantity,
                unit_id=unit_id,
                quantity_in_unit=quantity,
                notes=notes,
                created_by=created_by
            )
            self.repos.commit()
            queue_model(self.session, "stock_movement", movement)
            self.repos.commit()
            logger.info(f"Recorded opening stock: {product_id} - {quantity}")
            return movement
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error recording opening stock: {e}")
            raise

    def record_purchase_in(
        self,
        product_id: UUID,
        quantity: Decimal,
        unit_id: UUID,
        purchase_order_id: Optional[UUID] = None,
        notes: Optional[str] = None,
        created_by: Optional[UUID] = None
    ) -> StockMovement:
        """
        Record purchase/receiving of stock.
        
        Args:
            product_id: Product ID
            quantity: Quantity received in base unit
            unit_id: Unit ID
            purchase_order_id: Reference PO ID
            notes: Optional notes
            created_by: User ID
            
        Returns:
            Created StockMovement
        """
        try:
            quantity = Decimal(str(quantity))
            if quantity <= 0:
                raise ValidationError("Purchase quantity must be positive")
            
            movement = self.repos.stock_movement.create(
                product_id=product_id,
                movement_type=StockMovementType.PURCHASE_IN,
                quantity_base_unit=quantity,
                unit_id=unit_id,
                quantity_in_unit=quantity,
                reference_type="purchase_order" if purchase_order_id else None,
                reference_id=purchase_order_id,
                notes=notes,
                created_by=created_by
            )
            self.repos.commit()
            queue_model(self.session, "stock_movement", movement)
            self.repos.commit()
            logger.info(f"Recorded purchase: {product_id} - {quantity}")
            return movement
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error recording purchase: {e}")
            raise

    def record_sale_out(
        self,
        product_id: UUID,
        quantity: Decimal,
        unit_id: UUID,
        notes: Optional[str] = None,
        created_by: Optional[UUID] = None
    ) -> StockMovement:
        """
        Record sale/stock out movement.
        
        Args:
            product_id: Product ID
            quantity: Quantity sold (positive)
            unit_id: Unit ID
            notes: Optional notes
            created_by: User ID
            
        Returns:
            Created StockMovement (with negative quantity)
        """
        try:
            quantity = Decimal(str(quantity))
            if quantity <= 0:
                raise ValidationError("Sale quantity must be positive")
            
            # Check sufficient stock
            current_level = self.get_stock_level(product_id)
            if current_level < quantity:
                raise ValidationError(
                    f"Insufficient stock. Available: {current_level}, Requested: {quantity}"
                )
            
            # Record as negative movement
            movement = self.repos.stock_movement.create(
                product_id=product_id,
                movement_type=StockMovementType.SALE_OUT,
                quantity_base_unit=-quantity,  # Negative for outflow
                unit_id=unit_id,
                quantity_in_unit=-quantity,
                notes=notes,
                created_by=created_by
            )
            self.repos.commit()
            queue_model(self.session, "stock_movement", movement)
            self.repos.commit()
            logger.info(f"Recorded sale: {product_id} - {quantity}")
            return movement
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error recording sale: {e}")
            raise

    def record_return_in(
        self,
        product_id: UUID,
        quantity: Decimal,
        unit_id: UUID,
        reason: Optional[str] = None,
        created_by: Optional[UUID] = None
    ) -> StockMovement:
        """
        Record return/stock in movement.
        
        Args:
            product_id: Product ID
            quantity: Quantity returned (positive)
            unit_id: Unit ID
            reason: Reason for return
            created_by: User ID
            
        Returns:
            Created StockMovement
        """
        try:
            quantity = Decimal(str(quantity))
            if quantity <= 0:
                raise ValidationError("Return quantity must be positive")
            
            movement = self.repos.stock_movement.create(
                product_id=product_id,
                movement_type=StockMovementType.RETURN_IN,
                quantity_base_unit=quantity,
                unit_id=unit_id,
                quantity_in_unit=quantity,
                notes=reason,
                created_by=created_by
            )
            self.repos.commit()
            queue_model(self.session, "stock_movement", movement)
            self.repos.commit()
            logger.info(f"Recorded return: {product_id} - {quantity}")
            return movement
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error recording return: {e}")
            raise

    def get_movement_history(
        self,
        product_id: UUID,
        limit: int = 100
    ) -> List[StockMovement]:
        """
        Get complete stock movement history for a product.
        
        Args:
            product_id: Product ID
            limit: Maximum records to return
            
        Returns:
            List of stock movements
        """
        try:
            # Validate product exists
            self.repos.product.read_or_404(product_id)
            
            return self.repos.stock_movement.get_movement_history(product_id)
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Error getting movement history: {e}")
            raise

    # ============================================================
    # STOCK ADJUSTMENTS
    # ============================================================

    def create_adjustment(
        self,
        product_id: UUID,
        adjustment_type: AdjustmentType,
        quantity_before: Decimal,
        quantity_adjusted: Decimal,
        reason: Optional[str] = None,
        notes: Optional[str] = None,
        created_by: Optional[UUID] = None
    ) -> StockAdjustment:
        """
        Create a stock adjustment.
        
        Args:
            product_id: Product ID
            adjustment_type: Type of adjustment
            quantity_before: Stock before adjustment
            quantity_adjusted: Amount to adjust
            reason: Reason for adjustment
            notes: Additional notes
            created_by: User ID
            
        Returns:
            Created StockAdjustment
        """
        try:
            quantity_before = Decimal(str(quantity_before))
            quantity_adjusted = Decimal(str(quantity_adjusted))
            quantity_after = quantity_before + quantity_adjusted
            
            if quantity_after < 0:
                raise ValidationError("Adjustment would result in negative stock")
            
            adjustment = self.repos.stock_adjustment.create(
                product_id=product_id,
                adjustment_type=adjustment_type,
                quantity_before=quantity_before,
                quantity_adjusted=quantity_adjusted,
                quantity_after=quantity_after,
                reason=reason,
                notes=notes,
                created_by=created_by
            )
            self.repos.commit()
            queue_model(self.session, "stock_adjustment", adjustment)
            self.repos.commit()
            logger.info(f"Created adjustment: {product_id} - {quantity_adjusted}")
            return adjustment
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error creating adjustment: {e}")
            raise

    def approve_adjustment(
        self,
        adjustment_id: UUID,
        approved_by: UUID
    ) -> StockAdjustment:
        """
        Approve a stock adjustment.
        
        Args:
            adjustment_id: Adjustment ID
            approved_by: User ID approving this
            
        Returns:
            Updated StockAdjustment
        """
        try:
            adjustment = self.repos.stock_adjustment.approve(
                adjustment_id=adjustment_id,
                approved_by=approved_by
            )
            self.repos.commit()
            logger.info(f"Approved adjustment: {adjustment_id}")
            return adjustment
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error approving adjustment: {e}")
            raise

    def get_pending_adjustments(self) -> List[StockAdjustment]:
        """Get all pending (unapproved) adjustments."""
        try:
            return self.repos.stock_adjustment.get_pending()
        except Exception as e:
            logger.error(f"Error getting pending adjustments: {e}")
            raise

    def get_product_adjustments(self, product_id: UUID) -> List[StockAdjustment]:
        """Get all adjustments for a product."""
        try:
            self.repos.product.read_or_404(product_id)
            return self.repos.stock_adjustment.get_product_adjustments(product_id)
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Error getting product adjustments: {e}")
            raise

    # ============================================================
    # REORDER MANAGEMENT
    # ============================================================

    def set_reorder_level(
        self,
        product_id: UUID,
        reorder_level: Decimal,
        reorder_quantity: Optional[Decimal] = None,
        updated_by: Optional[UUID] = None
    ) -> Product:
        """
        Set reorder level and quantity for a product.
        
        Args:
            product_id: Product ID
            reorder_level: Stock level to trigger reorder
            reorder_quantity: Standard reorder quantity
            updated_by: User ID
            
        Returns:
            Updated Product
        """
        try:
            product = self.repos.product.read_or_404(product_id)
            
            reorder_level = Decimal(str(reorder_level))
            if reorder_level < 0:
                raise ValidationError("Reorder level cannot be negative")
            
            product.reorder_level = reorder_level
            
            if reorder_quantity is not None:
                reorder_quantity = Decimal(str(reorder_quantity))
                if reorder_quantity <= 0:
                    raise ValidationError("Reorder quantity must be positive")
                product.reorder_quantity = reorder_quantity
            
            self.repos.commit()
            logger.info(f"Updated reorder level for {product_id}")
            return product
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error setting reorder level: {e}")
            raise

    def should_reorder(self, product_id: UUID) -> bool:
        """
        Check if product should be reordered.
        
        Args:
            product_id: Product ID
            
        Returns:
            True if current stock <= reorder level
        """
        try:
            product = self.repos.product.read_or_404(product_id)
            
            if not product.reorder_level:
                return False
            
            current_level = self.get_stock_level(product_id)
            return current_level <= product.reorder_level
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Error checking reorder status: {e}")
            raise

    # ============================================================
    # REPORTING & ANALYTICS
    # ============================================================

    def get_stock_variance_report(self) -> List[Dict[str, Any]]:
        """
        Get products with significant variance (adjusted recently).
        
        Returns:
            List of products with recent adjustments
        """
        try:
            all_products = self.repos.product.get_all_active()
            variances = []
            
            for product in all_products:
                adjustments = self.repos.stock_adjustment.get_product_adjustments(
                    product.id
                )
                
                if not adjustments:
                    continue
                
                # Sum recent adjustments
                total_variance = sum(
                    adj.quantity_adjusted for adj in adjustments[-10:]  # Last 10
                )
                
                if total_variance != 0:
                    variances.append({
                        "product_id": product.id,
                        "product": product,
                        "total_variance": total_variance,
                        "adjustment_count": len(adjustments),
                        "recent_adjustments": adjustments[-5:]
                    })
            
            # Sort by absolute variance
            variances.sort(
                key=lambda x: abs(x["total_variance"]),
                reverse=True
            )
            return variances
        except Exception as e:
            logger.error(f"Error generating variance report: {e}")
            raise

    def get_inventory_health_check(self) -> Dict[str, Any]:
        """
        Get overall inventory health status.
        
        Returns:
            Health check summary
        """
        try:
            summary = self.get_stock_summary()
            low_stock = self.get_low_stock_products()
            pending_adjustments = self.get_pending_adjustments()
            
            return {
                "summary": summary,
                "low_stock_products": len(low_stock),
                "pending_adjustments": len(pending_adjustments),
                "health_status": "critical" if len(low_stock) > 5 else "warning" if len(low_stock) > 0 else "healthy"
            }
        except Exception as e:
            logger.error(f"Error checking inventory health: {e}")
            raise
