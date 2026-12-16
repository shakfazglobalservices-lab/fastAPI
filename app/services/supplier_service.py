"""
Supplier management service.

Handles supplier CRUD operations, search, and supplier-related queries.
"""

from typing import Optional, List, Dict, Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.logger import get_logger
from app.core.exceptions import ValidationError, RecordNotFound
from app.database.repositories.repository_factory import RepositoryFactory
from app.services.sync_payload import queue_model
from app.database.models.inventory import Supplier

logger = get_logger(__name__)


class SupplierService:
    """
    Supplier management service.
    
    Handles supplier information, search, and supplier-related queries.
    """

    def __init__(self, session: Session):
        """
        Initialize supplier service.
        
        Args:
            session: Database session
        """
        self.session = session
        self.repos = RepositoryFactory(session)

    # ============================================================
    # SUPPLIER CRUD
    # ============================================================

    def create_supplier(
        self,
        name: str,
        contact_person: Optional[str] = None,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        address: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        country: Optional[str] = None,
        postal_code: Optional[str] = None,
        payment_terms: Optional[str] = None,
        tax_id: Optional[str] = None,
        website: Optional[str] = None,
        notes: Optional[str] = None,
        created_by: Optional[UUID] = None
    ) -> Supplier:
        """
        Create a new supplier.
        
        Args:
            name: Supplier name (required)
            contact_person: Contact person name
            email: Email address
            phone: Phone number
            address: Street address
            city: City
            state: State/province
            country: Country
            postal_code: Postal code
            payment_terms: Payment terms (e.g., "Net 30")
            tax_id: Tax ID
            website: Website URL
            notes: Additional notes
            created_by: User ID
            
        Returns:
            Created Supplier
            
        Raises:
            ValidationError: If validation fails
        """
        try:
            supplier = self.repos.supplier.create(
                name=name,
                contact_person=contact_person,
                email=email,
                phone=phone,
                address=address,
                city=city,
                state=state,
                country=country,
                postal_code=postal_code,
                payment_terms=payment_terms,
                tax_id=tax_id,
                website=website,
                notes=notes,
                created_by=created_by
            )
            self.repos.commit()
            queue_model(self.session, "supplier", supplier)
            self.repos.commit()
            logger.info(f"Created supplier: {name}")
            return supplier
        except ValidationError:
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error creating supplier: {e}")
            raise

    def get_supplier(self, supplier_id: UUID) -> Supplier:
        """
        Get supplier by ID.
        
        Args:
            supplier_id: Supplier ID
            
        Returns:
            Supplier
            
        Raises:
            RecordNotFound: If not found
        """
        return self.repos.supplier.read_or_404(supplier_id)

    def update_supplier(
        self,
        supplier_id: UUID,
        name: Optional[str] = None,
        contact_person: Optional[str] = None,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        address: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        country: Optional[str] = None,
        postal_code: Optional[str] = None,
        payment_terms: Optional[str] = None,
        tax_id: Optional[str] = None,
        website: Optional[str] = None,
        notes: Optional[str] = None,
        is_active: Optional[bool] = None,
        updated_by: Optional[UUID] = None
    ) -> Supplier:
        """
        Update supplier information.
        
        Args:
            supplier_id: Supplier ID
            name: New name (optional)
            contact_person: New contact person (optional)
            email: New email (optional)
            phone: New phone (optional)
            address: New address (optional)
            city: New city (optional)
            state: New state (optional)
            country: New country (optional)
            postal_code: New postal code (optional)
            payment_terms: New payment terms (optional)
            tax_id: New tax ID (optional)
            website: New website (optional)
            notes: New notes (optional)
            is_active: Active status (optional)
            updated_by: User ID
            
        Returns:
            Updated Supplier
            
        Raises:
            RecordNotFound: If not found
        """
        try:
            updates = {}
            
            if name is not None:
                updates["name"] = name
            if contact_person is not None:
                updates["contact_person"] = contact_person
            if email is not None:
                updates["email"] = email
            if phone is not None:
                updates["phone"] = phone
            if address is not None:
                updates["address"] = address
            if city is not None:
                updates["city"] = city
            if state is not None:
                updates["state"] = state
            if country is not None:
                updates["country"] = country
            if postal_code is not None:
                updates["postal_code"] = postal_code
            if payment_terms is not None:
                updates["payment_terms"] = payment_terms
            if tax_id is not None:
                updates["tax_id"] = tax_id
            if website is not None:
                updates["website"] = website
            if notes is not None:
                updates["notes"] = notes
            if is_active is not None:
                updates["is_active"] = is_active
            if updated_by is not None:
                updates["updated_by"] = updated_by
            
            supplier = self.repos.supplier.update(supplier_id, **updates)
            self.repos.commit()
            queue_model(self.session, "supplier", supplier)
            self.repos.commit()
            logger.info(f"Updated supplier: {supplier_id}")
            return supplier
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error updating supplier: {e}")
            raise

    def deactivate_supplier(
        self,
        supplier_id: UUID,
        updated_by: Optional[UUID] = None
    ) -> Supplier:
        """
        Deactivate a supplier.
        
        Args:
            supplier_id: Supplier ID
            updated_by: User ID
            
        Returns:
            Updated Supplier
        """
        try:
            supplier = self.repos.supplier.update(
                supplier_id,
                is_active=False,
                updated_by=updated_by
            )
            self.repos.commit()
            queue_model(self.session, "supplier", supplier)
            self.repos.commit()
            logger.info(f"Deactivated supplier: {supplier_id}")
            return supplier
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error deactivating supplier: {e}")
            raise

    # ============================================================
    # SUPPLIER SEARCH & QUERIES
    # ============================================================

    def search_suppliers(
        self,
        query: Optional[str] = None,
        is_active: bool = True
    ) -> List[Supplier]:
        """
        Search suppliers by name, email, or city.
        
        Args:
            query: Search query
            is_active: Filter by active status
            
        Returns:
            List of matching suppliers
        """
        try:
            return self.repos.supplier.search(query=query, is_active=is_active)
        except Exception as e:
            logger.error(f"Error searching suppliers: {e}")
            raise

    def get_all_active_suppliers(self) -> List[Supplier]:
        """Get all active suppliers."""
        try:
            return self.repos.supplier.get_all_active()
        except Exception as e:
            logger.error(f"Error getting active suppliers: {e}")
            raise

    def get_suppliers_by_city(self, city: str) -> List[Supplier]:
        """Get suppliers in a specific city."""
        try:
            return self.repos.supplier.search(query=city, is_active=True)
        except Exception as e:
            logger.error(f"Error getting suppliers by city: {e}")
            raise

    def get_suppliers_by_country(self, country: str) -> List[Supplier]:
        """Get suppliers in a specific country."""
        try:
            return self.repos.supplier.search(query=country, is_active=True)
        except Exception as e:
            logger.error(f"Error getting suppliers by country: {e}")
            raise

    # ============================================================
    # SUPPLIER RELATIONSHIPS & ANALYTICS
    # ============================================================

    def get_supplier_purchase_orders(
        self,
        supplier_id: UUID
    ) -> List[Any]:
        """
        Get all purchase orders from a supplier.
        
        Args:
            supplier_id: Supplier ID
            
        Returns:
            List of purchase orders
        """
        try:
            # Validate supplier exists
            self.repos.supplier.read_or_404(supplier_id)
            
            return self.repos.purchase_order.get_by_supplier(supplier_id)
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Error getting supplier POs: {e}")
            raise

    def get_supplier_products(self, supplier_id: UUID) -> List[Any]:
        """
        Get all products associated with a supplier.
        
        Args:
            supplier_id: Supplier ID
            
        Returns:
            List of products
        """
        try:
            # Validate supplier exists
            supplier = self.repos.supplier.read_or_404(supplier_id)
            
            # Return products linked to this supplier
            return supplier.products if hasattr(supplier, 'products') else []
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Error getting supplier products: {e}")
            raise

    def get_supplier_summary(self, supplier_id: UUID) -> Dict[str, Any]:
        """
        Get complete supplier summary.
        
        Args:
            supplier_id: Supplier ID
            
        Returns:
            Comprehensive supplier information
        """
        try:
            supplier = self.get_supplier(supplier_id)
            purchase_orders = self.get_supplier_purchase_orders(supplier_id)
            products = self.get_supplier_products(supplier_id)
            
            # Count POs by status
            po_counts = {}
            for po in purchase_orders:
                status = po.status.value if hasattr(po.status, 'value') else str(po.status)
                po_counts[status] = po_counts.get(status, 0) + 1
            
            return {
                "supplier": supplier,
                "total_purchase_orders": len(purchase_orders),
                "po_counts": po_counts,
                "total_products": len(products),
                "contact_info": {
                    "email": supplier.email,
                    "phone": supplier.phone,
                    "address": supplier.address,
                    "city": supplier.city,
                    "country": supplier.country
                },
                "payment_terms": supplier.payment_terms,
                "is_active": supplier.is_active
            }
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Error getting supplier summary: {e}")
            raise

    # ============================================================
    # SUPPLIER MANAGEMENT QUERIES
    # ============================================================

    def get_top_suppliers_by_orders(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get top suppliers by purchase order count.
        
        Args:
            limit: Maximum suppliers to return
            
        Returns:
            List of suppliers with order counts
        """
        try:
            suppliers = self.get_all_active_suppliers()
            supplier_orders = []
            
            for supplier in suppliers:
                pos = self.get_supplier_purchase_orders(supplier.id)
                if pos:
                    supplier_orders.append({
                        "supplier": supplier,
                        "po_count": len(pos),
                        "last_po_date": max(po.order_date for po in pos)
                    })
            
            # Sort by PO count
            supplier_orders.sort(key=lambda x: x["po_count"], reverse=True)
            return supplier_orders[:limit]
        except Exception as e:
            logger.error(f"Error getting top suppliers: {e}")
            raise

    def get_supplier_statistics(self) -> Dict[str, Any]:
        """
        Get overall supplier statistics.
        
        Returns:
            Statistics summary
        """
        try:
            all_suppliers = self.repos.supplier.search(is_active=None)
            active_suppliers = self.get_all_active_suppliers()
            
            return {
                "total_suppliers": len(all_suppliers),
                "active_suppliers": len(active_suppliers),
                "inactive_suppliers": len(all_suppliers) - len(active_suppliers),
                "percent_active": (
                    (len(active_suppliers) / len(all_suppliers) * 100)
                    if all_suppliers else 0
                )
            }
        except Exception as e:
            logger.error(f"Error getting supplier statistics: {e}")
            raise
