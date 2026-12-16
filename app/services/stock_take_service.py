"""
Stock take (physical inventory count) service.

Handles stock take sessions, physical counts, variance analysis, and reconciliation.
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
    StockTake, StockTakeItem, StockTakeStatus, AdjustmentType
)

logger = get_logger(__name__)


class StockTakeService:
    """
    Stock take (physical inventory count) service.
    
    Manages stock take sessions, records physical counts, analyzes variances,
    and creates adjustments for discrepancies.
    """

    def __init__(self, session: Session):
        """
        Initialize stock take service.
        
        Args:
            session: Database session
        """
        self.session = session
        self.repos = RepositoryFactory(session)

    # ============================================================
    # STOCK TAKE SESSION MANAGEMENT
    # ============================================================

    def create_stock_take(
        self,
        stock_take_number: str,
        created_by: UUID,
        start_date: Optional[datetime] = None,
        notes: Optional[str] = None
    ) -> StockTake:
        """
        Create a new stock take session.
        
        Args:
            stock_take_number: Unique stock take number
            created_by: User ID who created this
            start_date: Session start date/time
            notes: Optional notes
            
        Returns:
            Created StockTake
            
        Raises:
            ValidationError: If validation fails
        """
        try:
            st = self.repos.stock_take.create(
                stock_take_number=stock_take_number,
                created_by=created_by,
                start_date=start_date,
                notes=notes
            )
            self.repos.commit()
            logger.info(f"Created stock take: {stock_take_number}")
            return st
        except ValidationError:
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error creating stock take: {e}")
            raise

    def get_stock_take(self, stock_take_id: UUID) -> StockTake:
        """Get stock take by ID."""
        return self.repos.stock_take.read_or_404(stock_take_id)

    def get_active_stock_takes(self) -> List[StockTake]:
        """Get all active stock take sessions."""
        return self.repos.stock_take.get_active()

    # ============================================================
    # PHYSICAL COUNT RECORDING
    # ============================================================

    def record_physical_count(
        self,
        stock_take_id: UUID,
        product_id: UUID,
        unit_id: UUID,
        physical_quantity: Decimal,
        system_quantity: Optional[Decimal] = None,
        notes: Optional[str] = None,
        created_by: Optional[UUID] = None
    ) -> StockTakeItem:
        """
        Record physical count for a product.
        
        Args:
            stock_take_id: Stock take session ID
            product_id: Product ID
            unit_id: Unit ID
            physical_quantity: Physically counted quantity
            system_quantity: System quantity (optional, calculated if not provided)
            notes: Optional notes
            created_by: User ID who recorded this
            
        Returns:
            Created StockTakeItem
            
        Raises:
            ValidationError: If validation fails
        """
        try:
            physical_quantity = Decimal(str(physical_quantity))
            
            # If system_quantity not provided, get current stock level
            if system_quantity is None:
                from app.services.inventory_service import InventoryService
                inv_service = InventoryService(self.session)
                system_quantity = inv_service.get_stock_level(product_id)
            else:
                system_quantity = Decimal(str(system_quantity))
            
            item = self.repos.stock_take_item.record_count(
                stock_take_id=stock_take_id,
                product_id=product_id,
                unit_id=unit_id,
                physical_quantity=physical_quantity,
                system_quantity=system_quantity,
                notes=notes,
                created_by=created_by
            )
            self.repos.commit()
            logger.info(f"Recorded physical count: {product_id} - {physical_quantity}")
            return item
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error recording physical count: {e}")
            raise

    def get_stock_take_items(self, stock_take_id: UUID) -> List[StockTakeItem]:
        """Get all counted items in a stock take."""
        try:
            self.repos.stock_take.read_or_404(stock_take_id)
            return self.repos.stock_take_item.get_stock_take_items(stock_take_id)
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Error getting stock take items: {e}")
            raise

    # ============================================================
    # VARIANCE ANALYSIS
    # ============================================================

    def get_stock_take_variances(
        self,
        stock_take_id: UUID,
        variance_only: bool = True
    ) -> List[StockTakeItem]:
        """
        Get items with variances (differences between physical and system).
        
        Args:
            stock_take_id: Stock take ID
            variance_only: Only items with non-zero variance
            
        Returns:
            List of StockTakeItems with variances
        """
        try:
            self.repos.stock_take.read_or_404(stock_take_id)
            return self.repos.stock_take_item.get_variances(
                stock_take_id=stock_take_id,
                variance_only=variance_only
            )
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Error getting variances: {e}")
            raise

    def get_variance_summary(self, stock_take_id: UUID) -> Dict[str, Any]:
        """
        Get variance analysis summary for stock take.
        
        Args:
            stock_take_id: Stock take ID
            
        Returns:
            Summary with totals and statistics
        """
        try:
            items = self.get_stock_take_items(stock_take_id)
            variances = self.get_stock_take_variances(stock_take_id, variance_only=False)
            
            total_items = len(items)
            items_with_variance = len([v for v in variances if v.variance != 0])
            total_variance = sum(v.variance for v in variances if v.variance)
            
            positive_variance = sum(
                v.variance for v in variances if v.variance and v.variance > 0
            )
            negative_variance = sum(
                v.variance for v in variances if v.variance and v.variance < 0
            )
            
            return {
                "total_items_counted": total_items,
                "items_with_variance": items_with_variance,
                "percent_variance": (
                    (items_with_variance / total_items * 100) if total_items > 0 else 0
                ),
                "total_variance": total_variance,
                "positive_variance": positive_variance,
                "negative_variance": negative_variance,
                "variance_items": variances
            }
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Error getting variance summary: {e}")
            raise

    # ============================================================
    # STOCK TAKE COMPLETION & RECONCILIATION
    # ============================================================

    def mark_as_completed(
        self,
        stock_take_id: UUID,
        completed_by: UUID
    ) -> StockTake:
        """
        Mark stock take as completed.
        
        Args:
            stock_take_id: Stock take ID
            completed_by: User ID
            
        Returns:
            Updated StockTake
        """
        try:
            st = self.repos.stock_take.read_or_404(stock_take_id)
            
            if st.status != StockTakeStatus.IN_PROGRESS:
                raise ValidationError("Only in-progress stock takes can be completed")
            
            st.status = StockTakeStatus.COMPLETED
            st.end_date = datetime.utcnow()
            st.completed_at = datetime.utcnow()
            st.completed_by = completed_by
            
            self.repos.commit()
            logger.info(f"Marked stock take as completed: {stock_take_id}")
            return st
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error completing stock take: {e}")
            raise

    def close_stock_take(
        self,
        stock_take_id: UUID,
        completed_by: UUID
    ) -> StockTake:
        """
        Close stock take (completed -> closed).
        
        Args:
            stock_take_id: Stock take ID
            completed_by: User ID
            
        Returns:
            Updated StockTake
        """
        try:
            st = self.repos.stock_take.close(stock_take_id, completed_by)
            self.repos.commit()
            logger.info(f"Closed stock take: {stock_take_id}")
            return st
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error closing stock take: {e}")
            raise

    # ============================================================
    # RECONCILIATION & ADJUSTMENTS
    # ============================================================

    def create_adjustments_from_variances(
        self,
        stock_take_id: UUID,
        created_by: UUID,
        auto_approve: bool = False
    ) -> List[Any]:
        """
        Create stock adjustments for all variances.
        
        Args:
            stock_take_id: Stock take ID
            created_by: User ID creating adjustments
            auto_approve: Whether to auto-approve adjustments
            
        Returns:
            List of created adjustments
        """
        try:
            variances = self.get_stock_take_variances(stock_take_id, variance_only=True)
            adjustments = []
            
            from app.services.inventory_service import InventoryService
            inv_service = InventoryService(self.session)
            
            for var_item in variances:
                if var_item.variance == 0:
                    continue
                
                # Create adjustment
                adjustment = inv_service.create_adjustment(
                    product_id=var_item.product_id,
                    adjustment_type=AdjustmentType.PHYSICAL_COUNT,
                    quantity_before=var_item.system_quantity,
                    quantity_adjusted=var_item.variance,
                    reason=f"Stock take {stock_take_id}",
                    created_by=created_by
                )
                
                if auto_approve:
                    adjustment = inv_service.approve_adjustment(
                        adjustment.id,
                        approved_by=created_by
                    )
                
                adjustments.append(adjustment)
            
            logger.info(f"Created {len(adjustments)} adjustments from stock take")
            return adjustments
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error creating adjustments: {e}")
            raise

    def reconcile_stock_take(
        self,
        stock_take_id: UUID,
        completed_by: UUID,
        auto_approve: bool = True
    ) -> Dict[str, Any]:
        """
        Complete stock reconciliation workflow.
        
        Args:
            stock_take_id: Stock take ID
            completed_by: User ID
            auto_approve: Auto-approve adjustments
            
        Returns:
            Reconciliation summary
        """
        try:
            # Mark as completed
            st = self.mark_as_completed(stock_take_id, completed_by)
            
            # Get variance summary
            summary = self.get_variance_summary(stock_take_id)
            
            # Create adjustments
            adjustments = self.create_adjustments_from_variances(
                stock_take_id,
                completed_by,
                auto_approve=auto_approve
            )
            
            # Close stock take
            st = self.close_stock_take(stock_take_id, completed_by)
            
            return {
                "stock_take": st,
                "variance_summary": summary,
                "adjustments_created": len(adjustments),
                "status": "reconciled"
            }
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error reconciling stock take: {e}")
            raise

    # ============================================================
    # REPORTING
    # ============================================================

    def get_stock_take_report(self, stock_take_id: UUID) -> Dict[str, Any]:
        """
        Get complete stock take report.
        
        Args:
            stock_take_id: Stock take ID
            
        Returns:
            Comprehensive report
        """
        try:
            st = self.get_stock_take(stock_take_id)
            items = self.get_stock_take_items(stock_take_id)
            variance_summary = self.get_variance_summary(stock_take_id)
            
            return {
                "stock_take": st,
                "items_counted": len(items),
                "variance_summary": variance_summary,
                "status": st.status.value,
                "created_by_id": st.created_by,
                "completed_by_id": st.completed_by,
                "duration": (
                    (st.completed_at - st.start_date).total_seconds() / 60
                    if st.completed_at else None
                )
            }
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Error getting stock take report: {e}")
            raise

    def get_outstanding_stock_takes(self) -> List[StockTake]:
        """
        Get stock takes not yet closed.
        
        Returns:
            List of open stock takes
        """
        try:
            return self.repos.stock_take.get_active()
        except Exception as e:
            logger.error(f"Error getting outstanding stock takes: {e}")
            raise

    def get_stock_take_history(self, limit: int = 20) -> List[StockTake]:
        """
        Get recent stock takes.
        
        Args:
            limit: Maximum records to return
            
        Returns:
            List of stock takes
        """
        try:
            # This would need a query method in repo
            # For now, return empty
            return []
        except Exception as e:
            logger.error(f"Error getting stock take history: {e}")
            raise
