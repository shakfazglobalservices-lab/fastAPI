"""
Purchase order management service.

Handles purchase order lifecycle, partial receiving, and purchase order queries.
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
    PurchaseOrder, PurchaseOrderItem, PurchaseOrderStatus
)
from app.database.models.financial import SupplierLedgerEntry

logger = get_logger(__name__)


class PurchaseOrderService:
    """
    Purchase order management service.
    
    Handles creation, status workflow, item management, and partial receiving.
    Uses Decimal for all numeric operations.
    """

    def __init__(self, session: Session):
        """
        Initialize purchase order service.
        
        Args:
            session: Database session
        """
        self.session = session
        self.repos = RepositoryFactory(session)

    # ============================================================
    # PURCHASE ORDER LIFECYCLE
    # ============================================================

    def create_purchase_order(
        self,
        po_number: str,
        supplier_id: UUID,
        created_by: UUID,
        order_date: Optional[datetime] = None,
        expected_delivery_date: Optional[datetime] = None,
        notes: Optional[str] = None
    ) -> PurchaseOrder:
        """
        Create a new purchase order.
        
        Args:
            po_number: Unique PO number
            supplier_id: Supplier ID
            created_by: User ID who created this
            order_date: Order date
            expected_delivery_date: Expected delivery date
            notes: Optional notes
            
        Returns:
            Created PurchaseOrder
            
        Raises:
            ValidationError: If validation fails
        """
        try:
            po = self.repos.purchase_order.create(
                po_number=po_number,
                supplier_id=supplier_id,
                created_by=created_by,
                order_date=order_date,
                expected_delivery_date=expected_delivery_date,
                notes=notes
            )
            self.repos.commit()
            logger.info(f"Created purchase order: {po_number}")
            return po
        except ValidationError:
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error creating purchase order: {e}")
            raise

    def get_purchase_order(self, po_id: UUID) -> PurchaseOrder:
        """
        Get purchase order by ID.
        
        Args:
            po_id: Purchase order ID
            
        Returns:
            PurchaseOrder
            
        Raises:
            RecordNotFound: If not found
        """
        return self.repos.purchase_order.read_or_404(po_id)

    def get_purchase_order_by_number(self, po_number: str) -> Optional[PurchaseOrder]:
        """Get purchase order by PO number."""
        return self.repos.purchase_order.get_by_po_number(po_number)

    def update_purchase_order_status(
        self,
        po_id: UUID,
        status: PurchaseOrderStatus,
        updated_by: UUID
    ) -> PurchaseOrder:
        """
        Update purchase order status.
        
        Args:
            po_id: Purchase order ID
            status: New status
            updated_by: User ID
            
        Returns:
            Updated PurchaseOrder
        """
        try:
            po = self.repos.purchase_order.update_status(
                po_id=po_id,
                status=status,
                updated_by=updated_by
            )
            self.repos.commit()
            logger.info(f"Updated PO status: {po_id} -> {status}")
            return po
        except RecordNotFound:
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error updating PO status: {e}")
            raise

    def submit_purchase_order(
        self,
        po_id: UUID,
        total_amount: Optional[Decimal] = None,
        tax_amount: Optional[Decimal] = None,
        shipping_cost: Optional[Decimal] = None,
        updated_by: Optional[UUID] = None
    ) -> PurchaseOrder:
        """
        Submit a purchase order (draft -> submitted).
        
        Args:
            po_id: Purchase order ID
            total_amount: Total order amount
            tax_amount: Tax amount
            shipping_cost: Shipping cost
            updated_by: User ID
            
        Returns:
            Updated PurchaseOrder
        """
        try:
            po = self.repos.purchase_order.read_or_404(po_id)
            
            if po.status != PurchaseOrderStatus.DRAFT:
                raise ValidationError("Only draft POs can be submitted")
            
            if total_amount:
                po.total_amount = Decimal(str(total_amount))
            if tax_amount:
                po.tax_amount = Decimal(str(tax_amount))
            if shipping_cost:
                po.shipping_cost = Decimal(str(shipping_cost))
            
            po.status = PurchaseOrderStatus.SUBMITTED
            if updated_by:
                po.updated_by = updated_by
            
            self.repos.commit()
            logger.info(f"Submitted purchase order: {po_id}")
            return po
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error submitting purchase order: {e}")
            raise

    def confirm_purchase_order(
        self,
        po_id: UUID,
        updated_by: UUID
    ) -> PurchaseOrder:
        """
        Confirm a purchase order (submitted -> confirmed).
        
        Args:
            po_id: Purchase order ID
            updated_by: User ID
            
        Returns:
            Updated PurchaseOrder
        """
        try:
            po = self.repos.purchase_order.read_or_404(po_id)
            
            if po.status != PurchaseOrderStatus.SUBMITTED:
                raise ValidationError("Only submitted POs can be confirmed")
            
            po.status = PurchaseOrderStatus.CONFIRMED
            po.updated_by = updated_by
            
            self.repos.commit()
            logger.info(f"Confirmed purchase order: {po_id}")
            return po
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error confirming purchase order: {e}")
            raise

    def cancel_purchase_order(
        self,
        po_id: UUID,
        reason: Optional[str] = None,
        updated_by: Optional[UUID] = None
    ) -> PurchaseOrder:
        """
        Cancel a purchase order.
        
        Args:
            po_id: Purchase order ID
            reason: Cancellation reason
            updated_by: User ID
            
        Returns:
            Updated PurchaseOrder
        """
        try:
            po = self.repos.purchase_order.read_or_404(po_id)
            
            if po.status == PurchaseOrderStatus.RECEIVED:
                raise ValidationError("Cannot cancel fully received POs")
            
            po.status = PurchaseOrderStatus.CANCELLED
            if reason and not po.notes:
                po.notes = reason
            elif reason:
                po.notes = f"{po.notes}\nCancellation reason: {reason}"
            
            if updated_by:
                po.updated_by = updated_by
            
            self.repos.commit()
            logger.info(f"Cancelled purchase order: {po_id}")
            return po
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error cancelling purchase order: {e}")
            raise

    # ============================================================
    # PURCHASE ORDER ITEMS
    # ============================================================

    def add_item_to_po(
        self,
        po_id: UUID,
        product_id: UUID,
        unit_id: UUID,
        quantity_ordered: Decimal,
        unit_price: Decimal,
        notes: Optional[str] = None
    ) -> PurchaseOrderItem:
        """
        Add an item to a purchase order.
        
        Args:
            po_id: Purchase order ID
            product_id: Product ID
            unit_id: Unit ID
            quantity_ordered: Quantity to order
            unit_price: Price per unit
            notes: Optional notes
            
        Returns:
            Created PurchaseOrderItem
            
        Raises:
            ValidationError: If validation fails
        """
        try:
            quantity_ordered = Decimal(str(quantity_ordered))
            unit_price = Decimal(str(unit_price))
            
            item = self.repos.purchase_order_item.add_item(
                purchase_order_id=po_id,
                product_id=product_id,
                unit_id=unit_id,
                quantity_ordered=quantity_ordered,
                unit_price=unit_price,
                notes=notes
            )
            self.repos.commit()
            logger.info(f"Added item to PO {po_id}")
            return item
        except ValidationError:
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error adding item to PO: {e}")
            raise

    def get_purchase_order_items(self, po_id: UUID) -> List[PurchaseOrderItem]:
        """
        Get all items in a purchase order.
        
        Args:
            po_id: Purchase order ID
            
        Returns:
            List of PurchaseOrderItems
        """
        try:
            # Validate PO exists
            self.repos.purchase_order.read_or_404(po_id)
            return self.repos.purchase_order_item.get_po_items(po_id)
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Error getting PO items: {e}")
            raise

    def calculate_po_totals(self, po_id: UUID) -> Dict[str, Decimal]:
        """
        Calculate total amounts for a PO.
        
        Args:
            po_id: Purchase order ID
            
        Returns:
            Dictionary with subtotal, ordered amount, received amount
        """
        try:
            items = self.get_purchase_order_items(po_id)
            
            subtotal = Decimal(0)
            ordered_amount = Decimal(0)
            received_amount = Decimal(0)
            
            for item in items:
                subtotal += item.total_price
                ordered_amount += item.quantity_ordered * item.unit_price
                received_amount += item.quantity_received * item.unit_price
            
            return {
                "subtotal": subtotal,
                "ordered_amount": ordered_amount,
                "received_amount": received_amount,
                "pending_amount": ordered_amount - received_amount,
                "percent_received": (
                    (received_amount / ordered_amount * 100)
                    if ordered_amount > 0 else Decimal(0)
                )
            }
        except Exception as e:
            logger.error(f"Error calculating PO totals: {e}")
            raise

    # ============================================================
    # RECEIVING & PARTIAL RECEIPT
    # ============================================================

    def record_receipt(
        self,
        item_id: UUID,
        quantity_received: Decimal,
        created_by: Optional[UUID] = None
    ) -> PurchaseOrderItem:
        """
        Record receipt of a PO item.
        
        Args:
            item_id: Purchase order item ID
            quantity_received: Quantity received
            created_by: User ID
            
        Returns:
            Updated PurchaseOrderItem
        """
        try:
            quantity_received = Decimal(str(quantity_received))
            
            # Read the item before updating it so repeated receipt actions post
            # only the newly received quantity into inventory.
            current_item = self.session.query(PurchaseOrderItem).filter(
                PurchaseOrderItem.id == item_id
            ).first()
            if current_item is None:
                raise RecordNotFound(f"Purchase order item not found: {item_id}")
            existing_received = Decimal(str(current_item.quantity_received or 0))
            delta = quantity_received - existing_received
            if delta < 0:
                raise ValidationError("Received quantity cannot be reduced after stock has been posted")

            item = self.repos.purchase_order_item.record_receipt(
                item_id=item_id,
                quantity_received=quantity_received
            )
            if delta > 0:
                # A receipt is an inventory transaction, not just a PO status
                # update. Convert the supplied unit to base units and queue it
                # for cloud synchronization.
                from app.database.models.product import ProductUnit
                from app.services.inventory_service import InventoryService
                product_unit = self.session.query(ProductUnit).filter(
                    ProductUnit.product_id == item.product_id,
                    ProductUnit.unit_id == item.unit_id,
                    ProductUnit.is_enabled.is_(True),
                ).first()
                ratio = Decimal(str(product_unit.conversion_ratio or 1)) if product_unit else Decimal("1")
                InventoryService(self.session).record_purchase_in(
                    product_id=item.product_id,
                    quantity=delta * ratio,
                    unit_id=item.unit_id,
                    purchase_order_id=item.purchase_order.id,
                    notes=f"Supply receipt {item.purchase_order.po_number}",
                    created_by=created_by,
                )
            charge = Decimal(str(delta * item.unit_price)).quantize(Decimal("0.01"))
            if charge > 0:
                self.session.add(SupplierLedgerEntry(
                    supplier_id=item.purchase_order.supplier_id,
                    transaction_type="purchase_receipt",
                    transaction_id=item.purchase_order.id,
                    amount=charge,
                    description=f"Received goods for {item.purchase_order.po_number}",
                    created_by=created_by,
                ))
            
            # Update PO status if fully or partially received
            po = item.purchase_order
            items = self.get_purchase_order_items(po.id)
            
            all_received = all(
                i.quantity_received == i.quantity_ordered for i in items
            )
            any_received = any(i.quantity_received > 0 for i in items)
            
            if all_received:
                po.status = PurchaseOrderStatus.RECEIVED
                po.actual_delivery_date = datetime.utcnow()
            elif any_received:
                po.status = PurchaseOrderStatus.PARTIALLY_RECEIVED
            
            self.repos.commit()
            logger.info(f"Recorded receipt: {item_id} - {quantity_received}")
            return item
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error recording receipt: {e}")
            raise

    def get_pending_receipts(self) -> List[PurchaseOrder]:
        """
        Get purchase orders pending receipt.
        
        Returns:
            List of POs not yet fully received
        """
        try:
            return self.repos.purchase_order.get_pending()
        except Exception as e:
            logger.error(f"Error getting pending receipts: {e}")
            raise

    # ============================================================
    # QUERIES & REPORTING
    # ============================================================

    def get_supplier_purchase_orders(
        self,
        supplier_id: UUID,
        status: Optional[PurchaseOrderStatus] = None
    ) -> List[PurchaseOrder]:
        """
        Get purchase orders for a supplier.
        
        Args:
            supplier_id: Supplier ID
            status: Optional status filter
            
        Returns:
            List of PurchaseOrders
        """
        try:
            # Validate supplier exists
            self.repos.supplier.read_or_404(supplier_id)
            return self.repos.purchase_order.get_by_supplier(supplier_id, status)
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Error getting supplier POs: {e}")
            raise

    def get_purchase_order_status_summary(self) -> Dict[str, int]:
        """
        Get count of POs by status.
        
        Returns:
            Dictionary with status counts
        """
        try:
            statuses = {
                "draft": PurchaseOrderStatus.DRAFT,
                "submitted": PurchaseOrderStatus.SUBMITTED,
                "confirmed": PurchaseOrderStatus.CONFIRMED,
                "partially_received": PurchaseOrderStatus.PARTIALLY_RECEIVED,
                "received": PurchaseOrderStatus.RECEIVED,
                "cancelled": PurchaseOrderStatus.CANCELLED,
            }
            
            summary = {}
            for key, status in statuses.items():
                # This would need a query method in repo
                # For now, return empty
                summary[key] = 0
            
            return summary
        except Exception as e:
            logger.error(f"Error getting PO status summary: {e}")
            raise

    def get_outstanding_po_amount(self, supplier_id: UUID) -> Decimal:
        """
        Get total outstanding amount for a supplier.
        
        Args:
            supplier_id: Supplier ID
            
        Returns:
            Total outstanding amount
        """
        try:
            pos = self.get_supplier_purchase_orders(supplier_id)
            total_outstanding = Decimal(0)
            
            for po in pos:
                if po.status in [
                    PurchaseOrderStatus.SUBMITTED,
                    PurchaseOrderStatus.CONFIRMED,
                    PurchaseOrderStatus.PARTIALLY_RECEIVED
                ]:
                    totals = self.calculate_po_totals(po.id)
                    total_outstanding += totals["pending_amount"]
            
            return total_outstanding
        except Exception as e:
            logger.error(f"Error calculating outstanding amount: {e}")
            raise

    def get_po_summary(self, po_id: UUID) -> Dict[str, Any]:
        """
        Get complete PO summary.
        
        Args:
            po_id: Purchase order ID
            
        Returns:
            Comprehensive PO information
        """
        try:
            po = self.get_purchase_order(po_id)
            items = self.get_purchase_order_items(po_id)
            totals = self.calculate_po_totals(po_id)
            
            return {
                "po": po,
                "supplier": po.supplier,
                "items": items,
                "totals": totals,
                "status": po.status.value,
                "pending_items": [
                    item for item in items
                    if item.quantity_received < item.quantity_ordered
                ]
            }
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Error getting PO summary: {e}")
            raise
