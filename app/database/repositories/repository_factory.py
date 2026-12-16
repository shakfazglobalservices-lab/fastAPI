"""
Repository factory for dependency injection.

Provides a convenient way to get repository instances with shared session.
"""

from sqlalchemy.orm import Session

from app.database.repositories.user_repository import (
    UserRepository,
    RoleRepository,
    PermissionRepository,
    SessionRepository,
)
from app.database.repositories.audit_repository import AuditRepository
from app.database.repositories.product_repository import (
    CategoryRepository,
    UnitRepository,
    ProductRepository,
    ProductUnitRepository,
    ProductPriceRepository,
    OpeningStockRepository,
)
from app.database.repositories.inventory_repository import (
    SupplierRepository,
    StockMovementRepository,
    StockAdjustmentRepository,
    PurchaseOrderRepository,
    PurchaseOrderItemRepository,
    StockTakeRepository,
    StockTakeItemRepository,
)
from app.database.repositories.sales_repository import (
    CustomerRepository,
    InvoiceRepository,
    PaymentRepository,
    SalesOrderItemRepository,
    SalesOrderRepository,
)


class RepositoryFactory:
    """
    Factory for creating repository instances.
    
    Ensures all repositories share the same session for atomic operations.
    """

    def __init__(self, session: Session):
        """
        Initialize factory with session.
        
        Args:
            session: SQLAlchemy session
        """
        self.session = session
        self._user_repo = None
        self._role_repo = None
        self._permission_repo = None
        self._session_repo = None
        self._audit_repo = None
        self._category_repo = None
        self._unit_repo = None
        self._product_repo = None
        self._product_unit_repo = None
        self._product_price_repo = None
        self._opening_stock_repo = None
        # Phase 3: Inventory
        self._supplier_repo = None
        self._stock_movement_repo = None
        self._stock_adjustment_repo = None
        self._purchase_order_repo = None
        self._purchase_order_item_repo = None
        self._stock_take_repo = None
        self._stock_take_item_repo = None
        self._customer_repo = None
        self._sales_order_repo = None
        self._sales_order_item_repo = None
        self._payment_repo = None
        self._invoice_repo = None

    @property
    def user(self) -> UserRepository:
        """Get user repository."""
        if self._user_repo is None:
            self._user_repo = UserRepository(self.session)
        return self._user_repo

    @property
    def role(self) -> RoleRepository:
        """Get role repository."""
        if self._role_repo is None:
            self._role_repo = RoleRepository(self.session)
        return self._role_repo

    @property
    def permission(self) -> PermissionRepository:
        """Get permission repository."""
        if self._permission_repo is None:
            self._permission_repo = PermissionRepository(self.session)
        return self._permission_repo

    @property
    def session_repo(self) -> SessionRepository:
        """Get session repository."""
        if self._session_repo is None:
            self._session_repo = SessionRepository(self.session)
        return self._session_repo

    @property
    def audit(self) -> AuditRepository:
        """Get audit repository."""
        if self._audit_repo is None:
            self._audit_repo = AuditRepository(self.session)
        return self._audit_repo

    @property
    def category(self) -> CategoryRepository:
        """Get category repository."""
        if self._category_repo is None:
            self._category_repo = CategoryRepository(self.session)
        return self._category_repo

    @property
    def unit(self) -> UnitRepository:
        """Get unit repository."""
        if self._unit_repo is None:
            self._unit_repo = UnitRepository(self.session)
        return self._unit_repo

    @property
    def product(self) -> ProductRepository:
        """Get product repository."""
        if self._product_repo is None:
            self._product_repo = ProductRepository(self.session)
        return self._product_repo

    @property
    def product_unit(self) -> ProductUnitRepository:
        """Get product unit repository."""
        if self._product_unit_repo is None:
            self._product_unit_repo = ProductUnitRepository(self.session)
        return self._product_unit_repo

    @property
    def product_price(self) -> ProductPriceRepository:
        """Get product price repository."""
        if self._product_price_repo is None:
            self._product_price_repo = ProductPriceRepository(self.session)
        return self._product_price_repo

    @property
    def opening_stock(self) -> OpeningStockRepository:
        """Get opening stock repository."""
        if self._opening_stock_repo is None:
            self._opening_stock_repo = OpeningStockRepository(self.session)
        return self._opening_stock_repo

    # ============================================================
    # Phase 3: Inventory Repositories
    # ============================================================

    @property
    def supplier(self) -> SupplierRepository:
        """Get supplier repository."""
        if self._supplier_repo is None:
            self._supplier_repo = SupplierRepository(self.session)
        return self._supplier_repo

    @property
    def stock_movement(self) -> StockMovementRepository:
        """Get stock movement repository."""
        if self._stock_movement_repo is None:
            self._stock_movement_repo = StockMovementRepository(self.session)
        return self._stock_movement_repo

    @property
    def stock_adjustment(self) -> StockAdjustmentRepository:
        """Get stock adjustment repository."""
        if self._stock_adjustment_repo is None:
            self._stock_adjustment_repo = StockAdjustmentRepository(self.session)
        return self._stock_adjustment_repo

    @property
    def purchase_order(self) -> PurchaseOrderRepository:
        """Get purchase order repository."""
        if self._purchase_order_repo is None:
            self._purchase_order_repo = PurchaseOrderRepository(self.session)
        return self._purchase_order_repo

    @property
    def purchase_order_item(self) -> PurchaseOrderItemRepository:
        """Get purchase order item repository."""
        if self._purchase_order_item_repo is None:
            self._purchase_order_item_repo = PurchaseOrderItemRepository(self.session)
        return self._purchase_order_item_repo

    @property
    def stock_take(self) -> StockTakeRepository:
        """Get stock take repository."""
        if self._stock_take_repo is None:
            self._stock_take_repo = StockTakeRepository(self.session)
        return self._stock_take_repo

    @property
    def stock_take_item(self) -> StockTakeItemRepository:
        """Get stock take item repository."""
        if self._stock_take_item_repo is None:
            self._stock_take_item_repo = StockTakeItemRepository(self.session)
        return self._stock_take_item_repo

    @property
    def customer(self) -> CustomerRepository:
        if self._customer_repo is None:
            self._customer_repo = CustomerRepository(self.session)
        return self._customer_repo

    @property
    def sales_order(self) -> SalesOrderRepository:
        if self._sales_order_repo is None:
            self._sales_order_repo = SalesOrderRepository(self.session)
        return self._sales_order_repo

    @property
    def sales_order_item(self) -> SalesOrderItemRepository:
        if self._sales_order_item_repo is None:
            self._sales_order_item_repo = SalesOrderItemRepository(self.session)
        return self._sales_order_item_repo

    @property
    def payment(self) -> PaymentRepository:
        if self._payment_repo is None:
            self._payment_repo = PaymentRepository(self.session)
        return self._payment_repo

    @property
    def invoice(self) -> InvoiceRepository:
        if self._invoice_repo is None:
            self._invoice_repo = InvoiceRepository(self.session)
        return self._invoice_repo

    def commit(self) -> None:
        """Commit transaction."""
        self.session.commit()

    def rollback(self) -> None:
        """Rollback transaction."""
        self.session.rollback()

    def close(self) -> None:
        """Close session."""
        self.session.close()
