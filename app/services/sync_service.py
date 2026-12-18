"""Offline-first synchronization outbox and HTTP transport for Phase 7."""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, Optional, Protocol
from uuid import UUID, uuid4

import httpx
from sqlalchemy.orm import Session

from config import settings
from app.core.exceptions import ConflictError, SyncAuthError, SyncError
from app.database.models.sync import SyncCheckpoint, SyncConflict, SyncOperation
from app.core.logger import get_logger

logger = get_logger(__name__)


class SyncTransport(Protocol):
    """Transport contract used by the sync service and test doubles."""

    def push(self, operation: Dict[str, Any]) -> Dict[str, Any]: ...

    def pull(self, cursor: Optional[str], limit: int = 100) -> Dict[str, Any]: ...


class HttpSyncTransport:
    """Small authenticated HTTP transport for the Phase 7 backend contract."""

    def __init__(self, base_url: str, api_key: Optional[str] = None, timeout: int = 45):
        self.base_url = base_url.strip().rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.device_id = settings.get_device_id()

    def push(self, operation: Dict[str, Any]) -> Dict[str, Any]:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        headers["X-Device-Id"] = self.device_id
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            response = httpx.post(
                f"{self.base_url}/api/v1/sync/push",
                json=operation,
                headers=headers,
                timeout=self.timeout,
                # Desktop installations may inherit stale HTTP(S)_PROXY
                # variables. Render is directly reachable over HTTPS, so do
                # not route synchronization through an unrelated proxy.
                trust_env=False,
            )
        except httpx.HTTPError as error:
            raise SyncError(f"Cloud sync transport unavailable at {self.base_url}: {error}") from error
        if response.status_code in (401, 403):
            raise SyncAuthError("Cloud sync authentication failed")
        if response.status_code == 409:
            raise ConflictError(response.text or "Cloud sync conflict detected")
        if response.status_code >= 400:
            detail = response.text[:500].replace("\n", " ") if response.text else "no response body"
            raise SyncError(f"Cloud sync rejected operation ({response.status_code}): {detail}")
        return response.json() if response.content else {}

    def pull(self, cursor: Optional[str], limit: int = 100) -> Dict[str, Any]:
        headers = {"Accept": "application/json"}
        headers["X-Device-Id"] = self.device_id
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            response = httpx.get(
                f"{self.base_url}/api/v1/sync/pull",
                params={"cursor": cursor, "limit": limit} if cursor else {"limit": limit},
                headers=headers,
                timeout=self.timeout,
                trust_env=False,
            )
        except httpx.HTTPError as error:
            raise SyncError(f"Cloud sync transport unavailable at {self.base_url}: {error}") from error
        if response.status_code in (401, 403):
            raise SyncAuthError("Cloud sync authentication failed")
        if response.status_code >= 400:
            detail = response.text[:500].replace("\n", " ") if response.text else "no response body"
            raise SyncError(f"Cloud sync pull rejected ({response.status_code}): {detail}")
        return response.json() if response.content else {"events": [], "next_cursor": cursor}


class SyncService:
    """Manages durable outbox operations without coupling business services to HTTP."""

    def __init__(self, session: Session, transport: Optional[SyncTransport] = None):
        self.session = session
        if transport is not None:
            self.transport = transport
        elif settings.enable_cloud_sync and settings.cloud_api_url and settings.cloud_api_key:
            self.transport = HttpSyncTransport(settings.cloud_api_url, settings.cloud_api_key)
        else:
            self.transport = None

    def enqueue(
        self,
        entity_type: str,
        entity_id: UUID | str,
        operation: str,
        payload: Dict[str, Any],
        operation_key: Optional[str] = None,
    ) -> SyncOperation:
        """Add or return an idempotent pending mutation."""
        key = operation_key or f"{entity_type}:{entity_id}:{operation}:{uuid4()}"
        existing = self.session.query(SyncOperation).filter(
            SyncOperation.operation_key == key
        ).first()
        if existing:
            return existing
        item = SyncOperation(
            operation_key=key,
            entity_type=entity_type,
            entity_id=str(entity_id),
            operation=operation,
            payload=payload,
            status="pending",
        )
        self.session.add(item)
        self.session.flush()
        return item

    def pending_count(self) -> int:
        return self.session.query(SyncOperation).filter(
            SyncOperation.status.in_(("pending", "failed")),
        ).count()

    def entity_has_remote_record(self, entity_type: str, entity_id: UUID | str) -> bool:
        """Return whether an entity has crossed the local/cloud sync boundary."""
        return self.session.query(SyncOperation.id).filter(
            SyncOperation.entity_type == entity_type,
            SyncOperation.entity_id == str(entity_id),
            SyncOperation.status.in_(("sent", "acknowledged", "received")),
        ).first() is not None

    def reconcile_local_outbox(self) -> int:
        """Queue local master data created before outbox hooks were installed.

        This is intentionally run immediately before every sync. It makes the
        sync button a reliable recovery point for existing installations where
        products, categories, or units were created by an older application
        build that did not enqueue mutations yet.
        """
        from app.database.models.product import (
            Category, Unit, Product, ProductUnit, ProductPrice, OpeningStock,
        )
        from app.database.models.inventory import Supplier
        from app.database.models.sales import Customer

        sources = (
            ("category", Category),
            ("unit", Unit),
            ("product", Product),
            ("product_unit", ProductUnit),
            ("product_price", ProductPrice),
            ("opening_stock", OpeningStock),
            ("supplier", Supplier),
            ("customer", Customer),
        )
        queued = 0
        for entity_type, model in sources:
            query = self.session.query(model)
            if hasattr(model, "is_active"):
                query = query.filter(model.is_active.is_(True))
            if entity_type == "product_price":
                query = query.filter(model.is_active.is_(True))
            for record in query.all():
                snapshot = record.to_dict()
                # Independently installed clients can have different UUIDs
                # for seeded reference rows. Include natural keys so the
                # cloud projection can resolve those foreign keys safely.
                if entity_type == "product":
                    if record.base_unit:
                        snapshot["_base_unit_code"] = record.base_unit.code
                    if record.category:
                        snapshot["_category_name"] = record.category.name
                    if record.supplier:
                        snapshot["_supplier_name"] = record.supplier.name
                elif entity_type == "product_unit" and record.unit:
                    snapshot["_unit_code"] = record.unit.code
                # A stable revision key gives an updated local row a new
                # operation while avoiding a new operation on every click.
                revision = (
                    snapshot.get("updated_at")
                    or snapshot.get("last_updated_at")
                    or snapshot.get("effective_from")
                    or snapshot.get("created_at")
                    or str(record.id)
                )
                key = f"reconcile:{entity_type}:{record.id}:{revision}"
                existing = self.session.query(SyncOperation).filter(
                    SyncOperation.entity_type == entity_type,
                    SyncOperation.entity_id == str(record.id),
                    SyncOperation.operation == "upsert",
                    SyncOperation.status.in_(("pending", "failed")),
                ).order_by(SyncOperation.queued_at.asc()).first()
                if existing:
                    if entity_type in {"product", "product_unit"}:
                        existing.payload = snapshot
                    continue
                if self.session.query(SyncOperation.id).filter(
                    SyncOperation.operation_key == key
                ).first():
                    continue
                self.enqueue(
                    entity_type=entity_type,
                    entity_id=record.id,
                    operation="upsert",
                    payload=snapshot,
                    operation_key=key,
                )
                queued += 1
        if queued:
            self.session.commit()
        return queued

    def open_conflict_count(self) -> int:
        return self.session.query(SyncConflict).filter(SyncConflict.resolution == "open").count()

    def push_pending(self, limit: int = 50) -> Dict[str, int | str]:
        """Push retryable operations and retain failures/conflicts locally."""
        if self.transport is None:
            return {"status": "disabled", "sent": 0, "failed": 0, "conflicts": 0}

        now = datetime.utcnow()
        operations = self.session.query(SyncOperation).filter(
            SyncOperation.status.in_(("pending", "failed")),
            (SyncOperation.next_attempt_at.is_(None) | (SyncOperation.next_attempt_at <= now)),
        ).all()
        dependency_order = {
            "category": 10,
            "unit": 10,
            "supplier": 10,
            "customer": 10,
            "product": 20,
            "product_unit": 30,
            "product_price": 40,
            "opening_stock": 50,
            "stock_movement": 60,
        }
        operations = sorted(
            operations,
            key=lambda item: (dependency_order.get(item.entity_type, 100), item.queued_at),
        )[:limit]
        sent = failed = conflicts = 0
        errors = []
        for item in operations:
            item.status = "sent"
            item.attempts += 1
            item.sent_at = now
            self.session.flush()
            request = {
                "operation_key": item.operation_key,
                "entity_type": item.entity_type,
                "entity_id": item.entity_id,
                "operation": item.operation,
                "payload": item.payload,
                "attempt": item.attempts,
            }
            try:
                response = self.transport.push(request)
                item.status = "acknowledged"
                item.remote_version = str(response.get("version")) if response.get("version") is not None else None
                item.acknowledged_at = datetime.utcnow()
                item.last_error = None
                sent += 1
            except ConflictError as error:
                item.status = "conflict"
                item.last_error = str(error)
                self.session.add(SyncConflict(
                    operation_id=item.id,
                    entity_type=item.entity_type,
                    entity_id=item.entity_id,
                    local_payload=item.payload or {},
                    remote_payload={"error": str(error)},
                ))
                conflicts += 1
                errors.append(f"{item.entity_type}:{item.entity_id} — conflict: {error}")
            except SyncAuthError:
                item.status = "failed"
                item.last_error = "Cloud authentication failed"
                item.next_attempt_at = now + timedelta(minutes=15)
                failed += 1
                errors.append(f"{item.entity_type}:{item.entity_id} — authentication failed")
                self.session.commit()
                raise
            except SyncError as error:
                item.status = "failed"
                item.last_error = str(error)
                item.next_attempt_at = now + timedelta(seconds=min(3600, 2 ** min(item.attempts, 10)))
                failed += 1
                errors.append(f"{item.entity_type}:{item.entity_id} — {error}")
        self.session.commit()
        return {"status": "complete", "sent": sent, "failed": failed, "conflicts": conflicts, "errors": errors}

    def resolve_conflict(self, conflict_id: UUID, resolution: str, resolved_by: Optional[UUID] = None) -> None:
        """Resolve a conflict explicitly and make the operation retryable if requested."""
        if resolution not in {"local", "remote", "dismissed"}:
            raise ValueError("Resolution must be local, remote, or dismissed")
        conflict = self.session.query(SyncConflict).filter(SyncConflict.id == conflict_id).first()
        if conflict is None:
            raise ValueError("Sync conflict not found")
        conflict.resolution = resolution
        conflict.resolved_by = resolved_by
        conflict.resolved_at = datetime.utcnow()
        operation = self.session.query(SyncOperation).filter(SyncOperation.id == conflict.operation_id).first()
        if operation and resolution == "local":
            operation.status = "pending"
            operation.next_attempt_at = None
        self.session.commit()

    def _materialize_sales_order(self, event: Dict[str, Any]) -> None:
        """Project a pulled sales event into the local read database.

        The cloud stream is an append-only transport, while the desktop UI
        reads the normal SQLAlchemy tables.  Persisting the event alone is
        therefore insufficient for an administrator on another device: the
        order must also be upserted locally before Sales History/Orders can
        display it.
        """
        from app.database.models.sales import (
            Invoice, InvoiceStatus, Payment, PaymentMethod, PaymentStatus,
            SalesOrder, SalesOrderItem, SalesOrderStatus,
        )

        payload = event.get("payload") or {}
        order_id = UUID(str(event["entity_id"]))
        created_by = UUID(str(payload["created_by"])) if payload.get("created_by") else None
        if created_by is None:
            raise ValueError("sales_order event has no created_by")

        def parse_datetime(value: Any) -> Optional[datetime]:
            if not value:
                return None
            return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(tzinfo=None)

        def parse_decimal(value: Any, default: str = "0") -> Decimal:
            return Decimal(str(value if value is not None else default))

        order = self.session.query(SalesOrder).filter(SalesOrder.id == order_id).first()
        if order is None:
            order = SalesOrder(id=order_id, created_by=created_by)
            self.session.add(order)

        order.order_number = payload.get("order_number") or str(order_id)
        order.order_date = parse_datetime(payload.get("order_date")) or datetime.utcnow()
        order.customer_id = UUID(str(payload["customer_id"])) if payload.get("customer_id") else None
        order.subtotal = parse_decimal(payload.get("subtotal"))
        order.discount_amount = parse_decimal(payload.get("discount_amount"))
        order.tax_amount = parse_decimal(payload.get("tax_amount"))
        order.total_amount = parse_decimal(payload.get("total_amount"))
        order.amount_paid = parse_decimal(payload.get("amount_paid"))
        order.change_amount = parse_decimal(payload.get("change_amount"))
        order.created_by = created_by
        order.completed_at = parse_datetime(payload.get("completed_at"))
        order.status = SalesOrderStatus(payload.get("status", SalesOrderStatus.COMPLETED.value))
        payment_method = payload.get("payment_method")
        order.payment_method = PaymentMethod(payment_method) if payment_method else None
        self.session.flush()

    def _materialize_master_event(self, event: Dict[str, Any]) -> None:
        """Project pulled catalog events into local POS-readable tables."""
        from app.database.models.inventory import Supplier
        from app.database.models.product import (
            Category, Product, ProductPrice, ProductUnit, Unit, OpeningStock,
        )

        entity_type = event.get("entity_type")
        payload = event.get("payload") or {}

        def uid(value: Any) -> Optional[UUID]:
            return UUID(str(value)) if value else None

        def decimal(value: Any, default: str = "0") -> Decimal:
            return Decimal(str(value if value is not None else default))

        def dt(value: Any) -> Optional[datetime]:
            if not value:
                return None
            return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(tzinfo=None)

        entity_id = uid(event.get("entity_id"))
        if entity_id is None:
            raise ValueError(f"{entity_type} event has no valid entity_id")

        if entity_type == "category":
            row = self.session.get(Category, entity_id) or self.session.query(Category).filter(
                Category.name == payload.get("name")
            ).first()
            if row is None:
                row = Category(id=entity_id)
                self.session.add(row)
            row.name = payload.get("name") or row.name
            row.description = payload.get("description")
            row.is_active = bool(payload.get("is_active", True))
            return

        if entity_type == "unit":
            row = self.session.get(Unit, entity_id) or self.session.query(Unit).filter(
                (Unit.code == payload.get("code")) | (Unit.name == payload.get("name"))
            ).first()
            if row is None:
                row = Unit(id=entity_id)
                self.session.add(row)
            row.name = payload.get("name") or row.name
            row.code = payload.get("code") or row.code
            row.unit_type = payload.get("unit_type") or row.unit_type or "count"
            row.description = payload.get("description")
            row.is_active = bool(payload.get("is_active", True))
            return

        if entity_type == "supplier":
            row = self.session.get(Supplier, entity_id) or self.session.query(Supplier).filter(
                Supplier.name == payload.get("name")
            ).first()
            if row is None:
                row = Supplier(id=entity_id)
                self.session.add(row)
            for field in ("name", "contact_person", "email", "phone", "address", "city", "state", "country", "postal_code", "payment_terms", "tax_id", "website", "notes"):
                if field in payload:
                    setattr(row, field, payload.get(field))
            row.is_active = bool(payload.get("is_active", True))
            return

        if entity_type == "product":
            category_id = uid(payload.get("category_id"))
            if payload.get("_category_name"):
                category = self.session.query(Category).filter(Category.name == payload["_category_name"]).first()
                category_id = category.id if category else category_id
            base_unit_id = uid(payload.get("base_unit_id"))
            if payload.get("_base_unit_code"):
                unit = self.session.query(Unit).filter(Unit.code == payload["_base_unit_code"]).first()
                base_unit_id = unit.id if unit else base_unit_id
            if not category_id or not base_unit_id:
                raise ValueError("product references a category or base unit not yet available locally")
            supplier_id = uid(payload.get("supplier_id"))
            if payload.get("_supplier_name"):
                supplier = self.session.query(Supplier).filter(Supplier.name == payload["_supplier_name"]).first()
                supplier_id = supplier.id if supplier else supplier_id
            row = self.session.get(Product, entity_id) or self.session.query(Product).filter(
                Product.sku == payload.get("sku")
            ).first()
            if row is None:
                row = Product(id=entity_id)
                self.session.add(row)
            row.name = payload.get("name") or row.name
            row.sku = payload.get("sku") or row.sku
            row.barcode = payload.get("barcode")
            row.category_id = category_id
            row.base_unit_id = base_unit_id
            row.supplier_id = supplier_id
            row.reorder_level = decimal(payload.get("reorder_level")) if payload.get("reorder_level") is not None else None
            row.reorder_quantity = decimal(payload.get("reorder_quantity")) if payload.get("reorder_quantity") is not None else None
            row.description = payload.get("description")
            row.is_active = bool(payload.get("is_active", True))
            if payload.get("registered_at"):
                row.registered_at = dt(payload.get("registered_at"))
            if payload.get("last_updated_at"):
                row.last_updated_at = dt(payload.get("last_updated_at"))
            self.session.flush()
            return

        if entity_type == "product_unit":
            product_id = uid(payload.get("product_id"))
            unit_id = uid(payload.get("unit_id"))
            if payload.get("_unit_code"):
                unit = self.session.query(Unit).filter(Unit.code == payload["_unit_code"]).first()
                unit_id = unit.id if unit else unit_id
            if not product_id or not unit_id:
                raise ValueError("product_unit references a product or unit not yet available locally")
            row = self.session.get(ProductUnit, entity_id) or self.session.query(ProductUnit).filter(
                ProductUnit.product_id == product_id, ProductUnit.unit_id == unit_id
            ).first()
            if row is None:
                row = ProductUnit(id=entity_id)
                self.session.add(row)
            row.product_id = product_id
            row.unit_id = unit_id
            row.conversion_ratio = decimal(payload.get("conversion_ratio"), "1")
            row.is_enabled = bool(payload.get("is_enabled", True))
            row.display_order = str(payload.get("display_order", "0"))
            self.session.flush()
            return

        if entity_type == "product_price":
            product_id = uid(payload.get("product_id"))
            if not product_id:
                raise ValueError("product_price has no product_id")
            row = self.session.get(ProductPrice, entity_id)
            if row is None:
                row = ProductPrice(id=entity_id)
                self.session.add(row)
            row.product_id = product_id
            row.product_unit_id = uid(payload.get("product_unit_id"))
            row.selling_price = decimal(payload.get("selling_price"))
            row.minimum_price = decimal(payload["minimum_price"]) if payload.get("minimum_price") is not None else None
            row.effective_from = dt(payload.get("effective_from")) or datetime.utcnow()
            row.effective_to = dt(payload.get("effective_to"))
            row.is_active = bool(payload.get("is_active", True))
            self.session.flush()
            return

        if entity_type == "opening_stock":
            product_id = uid(payload.get("product_id"))
            if not product_id:
                raise ValueError("opening_stock has no product_id")
            row = self.session.get(OpeningStock, entity_id)
            if row is None:
                row = OpeningStock(id=entity_id)
                self.session.add(row)
            row.product_id = product_id
            row.quantity_base_unit = decimal(payload.get("quantity_base_unit"))
            row.cost_per_base_unit = decimal(payload.get("cost_per_base_unit"))
            row.total_value = decimal(payload.get("total_value"))
            row.stock_date = dt(payload.get("stock_date")) or datetime.utcnow()
            row.notes = payload.get("notes")
            self.session.flush()
            return

        raise ValueError(f"unsupported master event: {entity_type}")

        # Rebuild children from the authoritative event snapshot. This is
        # idempotent and also handles a later correction to an order payload.
        self.session.query(SalesOrderItem).filter(
            SalesOrderItem.sales_order_id == order_id
        ).delete(synchronize_session=False)
        self.session.query(Payment).filter(
            Payment.sales_order_id == order_id
        ).delete(synchronize_session=False)
        self.session.query(Invoice).filter(
            Invoice.sales_order_id == order_id
        ).delete(synchronize_session=False)

        for item_data in payload.get("items", []):
            self.session.add(SalesOrderItem(
                id=UUID(str(item_data["id"])),
                sales_order_id=order_id,
                product_id=UUID(str(item_data["product_id"])),
                product_unit_id=UUID(str(item_data["product_unit_id"])) if item_data.get("product_unit_id") else None,
                unit_id=UUID(str(item_data["unit_id"])),
                quantity=parse_decimal(item_data.get("quantity")),
                base_quantity=parse_decimal(item_data.get("base_quantity")),
                unit_price=parse_decimal(item_data.get("unit_price")),
                unit_cost=parse_decimal(item_data["unit_cost"]) if item_data.get("unit_cost") is not None else None,
                discount_percent=parse_decimal(item_data.get("discount_percent")),
                discount_amount=parse_decimal(item_data.get("discount_amount")),
                item_total=parse_decimal(item_data.get("item_total")),
            ))

        for payment_data in payload.get("payments", []):
            self.session.add(Payment(
                id=UUID(str(payment_data["id"])),
                sales_order_id=order_id,
                payment_method=PaymentMethod(payment_data["payment_method"]),
                amount=parse_decimal(payment_data.get("amount")),
                reference_number=payment_data.get("reference_number"),
                status=PaymentStatus(payment_data.get("status", PaymentStatus.COMPLETED.value)),
                processed_at=parse_datetime(payment_data.get("processed_at")),
                created_by=created_by,
            ))

        invoice_data = payload.get("invoice")
        if invoice_data:
            self.session.add(Invoice(
                invoice_number=invoice_data.get("invoice_number") or f"INV-{order.order_number}",
                sales_order_id=order_id,
                customer_name=invoice_data.get("customer_name") or "Walk-in customer",
                customer_email=invoice_data.get("customer_email"),
                customer_phone=invoice_data.get("customer_phone"),
                status=InvoiceStatus(invoice_data.get("status", InvoiceStatus.ISSUED.value)),
                created_by=created_by,
            ))
        self.session.flush()

    def pull_changes(self, stream: str = "default", limit: int = 100) -> Dict[str, int | str]:
        """Pull remote events after the durable cursor and retain them locally."""
        if self.transport is None:
            return {"status": "disabled", "received": 0, "duplicates": 0}
        checkpoint = self.session.query(SyncCheckpoint).filter(SyncCheckpoint.stream == stream).first()
        cursor = checkpoint.cursor if checkpoint else None
        response = self.transport.pull(cursor, limit)
        received = duplicates = 0
        for event in response.get("events", []):
            key = event.get("operation_key")
            if not key:
                continue
            existing = self.session.query(SyncOperation).filter(SyncOperation.operation_key == key).first()
            if existing:
                if existing.status in {"pending", "sent"}:
                    existing.status = "acknowledged"
                    existing.remote_version = str(event.get("version")) if event.get("version") is not None else existing.remote_version
                    existing.acknowledged_at = datetime.utcnow()
                duplicates += 1
                continue
            if event.get("entity_type") == "sales_order" and event.get("operation") in {"upsert", "create"}:
                try:
                    with self.session.begin_nested():
                        self._materialize_sales_order(event)
                except Exception as error:
                    # Keep the event for audit/retry visibility. A malformed
                    # event must not prevent the cursor from advancing, but
                    # log the exact reason for diagnosis.
                    logger.warning("Could not materialize pulled sales order %s: %s", event.get("entity_id"), error)
            elif event.get("entity_type") in {"category", "unit", "supplier", "product", "product_unit", "product_price", "opening_stock"} and event.get("operation") in {"upsert", "create"}:
                try:
                    with self.session.begin_nested():
                        self._materialize_master_event(event)
                except Exception as error:
                    logger.warning("Could not materialize pulled %s %s: %s", event.get("entity_type"), event.get("entity_id"), error)
            self.session.add(SyncOperation(
                operation_key=key,
                entity_type=event.get("entity_type", "unknown"),
                entity_id=str(event.get("entity_id", "")),
                operation=event.get("operation", "upsert"),
                payload=event.get("payload") or {},
                status="received",
                remote_version=str(event.get("version")) if event.get("version") is not None else None,
                acknowledged_at=datetime.utcnow(),
            ))
            received += 1
        next_cursor = response.get("next_cursor", cursor)
        if checkpoint is None:
            checkpoint = SyncCheckpoint(stream=stream)
            self.session.add(checkpoint)
        checkpoint.cursor = next_cursor
        self.session.commit()
        return {"status": "complete", "received": received, "duplicates": duplicates}

    def sync(self, stream: str = "default") -> Dict[str, int | str]:
        """Push local changes, then pull remote changes using the saved cursor."""
        reconciled = self.reconcile_local_outbox()
        pushed = self.push_pending()
        pulled = self.pull_changes(stream=stream)
        return {
            **pushed,
            "reconciled": reconciled,
            **{f"pull_{key}": value for key, value in pulled.items() if key != "status"},
        }
