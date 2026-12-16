"""Invoice and 80mm receipt generation for completed sales."""

from pathlib import Path
from typing import Optional
from uuid import UUID

from app.core.exceptions import FileOperationError, RecordNotFound
from app.database.models.sales import Invoice, SalesOrder, SalesOrderItem
from config import settings


class InvoiceService:
    """Generate durable invoice and thermal receipt PDFs."""

    def __init__(self, session):
        self.session = session
        self.output_dir = settings.get_base_dir() / "invoices"
        self.output_dir.mkdir(exist_ok=True)

    def get_invoice(self, invoice_id: UUID) -> Invoice:
        invoice = self.session.query(Invoice).filter(Invoice.id == invoice_id).first()
        if invoice is None:
            raise RecordNotFound(f"Invoice not found: {invoice_id}")
        return invoice

    def get_order_invoice(self, order_id: UUID) -> Optional[Invoice]:
        return self.session.query(Invoice).filter(
            Invoice.sales_order_id == order_id
        ).order_by(Invoice.created_at.desc()).first()

    def generate_pdf(self, invoice_id: UUID) -> str:
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import letter
            from reportlab.pdfgen import canvas
        except ImportError as error:
            raise FileOperationError(
                "PDF generation requires reportlab. Install the project requirements."
            ) from error
        invoice = self.get_invoice(invoice_id)
        order = self.session.query(SalesOrder).filter(
            SalesOrder.id == invoice.sales_order_id
        ).first()
        if order is None:
            raise RecordNotFound(f"Sales order not found: {invoice.sales_order_id}")
        items = self.session.query(SalesOrderItem).filter(
            SalesOrderItem.sales_order_id == order.id
        ).order_by(SalesOrderItem.created_at.asc()).all()
        path = self.output_dir / f"{invoice.invoice_number}.pdf"
        document = canvas.Canvas(str(path), pagesize=letter)
        width, height = letter
        y = height - 54
        document.setTitle(invoice.invoice_number)
        document.setFont("Helvetica-Bold", 18)
        document.drawString(54, y, settings.business_name)
        y -= 24
        document.setFont("Helvetica", 10)
        document.drawString(54, y, "Sales invoice")
        document.drawRightString(width - 54, y, invoice.invoice_number)
        y -= 22
        document.setStrokeColor(colors.HexColor("#D1D5DB"))
        document.line(54, y, width - 54, y)
        y -= 24
        document.setFillColor(colors.HexColor("#374151"))
        document.drawString(54, y, f"Customer: {invoice.customer_name}")
        document.drawRightString(width - 54, y, invoice.invoice_date.strftime("%Y-%m-%d %H:%M"))
        y -= 28
        document.setFillColor(colors.black)
        document.setFont("Helvetica-Bold", 10)
        document.drawString(54, y, "Item")
        document.drawRightString(width - 210, y, "Qty")
        document.drawRightString(width - 130, y, "Price")
        document.drawRightString(width - 54, y, "Total")
        y -= 8
        document.line(54, y, width - 54, y)
        document.setFont("Helvetica", 10)
        for item in items:
            y -= 20
            if y < 100:
                document.showPage()
                y = height - 54
            document.drawString(54, y, item.product.name[:42])
            document.drawRightString(width - 210, y, f"{item.quantity:,.2f}")
            document.drawRightString(width - 130, y, f"{item.unit_price:,.2f}")
            document.drawRightString(width - 54, y, f"{item.item_total:,.2f}")
        y -= 28
        document.setFont("Helvetica-Bold", 12)
        document.drawRightString(width - 54, y, f"TOTAL: NGN {order.total_amount:,.2f}")
        y -= 22
        document.setFont("Helvetica", 10)
        document.drawRightString(width - 54, y, f"Paid: NGN {order.amount_paid:,.2f}")
        y -= 18
        document.drawRightString(width - 54, y, f"Change: NGN {order.change_amount:,.2f}")
        document.setFont("Helvetica-Oblique", 9)
        document.drawString(54, 42, "Thank you for your business.")
        document.save()
        invoice.pdf_path = str(path)
        self.session.commit()
        return str(path)

    def generate_receipt(self, invoice_id: UUID) -> str:
        try:
            from reportlab.pdfgen import canvas
        except ImportError as error:
            raise FileOperationError(
                "Receipt generation requires reportlab. Install the project requirements."
            ) from error
        invoice = self.get_invoice(invoice_id)
        order = self.session.query(SalesOrder).filter(
            SalesOrder.id == invoice.sales_order_id
        ).first()
        items = self.session.query(SalesOrderItem).filter(
            SalesOrderItem.sales_order_id == order.id
        ).order_by(SalesOrderItem.created_at.asc()).all()
        width = 226.77
        height = max(260, 150 + len(items) * 30)
        path = self.output_dir / f"{invoice.invoice_number}-80mm.pdf"
        document = canvas.Canvas(str(path), pagesize=(width, height))
        y = height - 28
        document.setFont("Helvetica-Bold", 12)
        document.drawCentredString(width / 2, y, settings.business_name)
        y -= 18
        document.setFont("Helvetica", 8)
        document.drawCentredString(width / 2, y, invoice.invoice_number)
        y -= 18
        document.line(10, y, width - 10, y)
        document.setFont("Helvetica", 8)
        for item in items:
            y -= 16
            document.drawString(10, y, item.product.name[:22])
            document.drawRightString(width - 10, y, f"{item.item_total:,.2f}")
            y -= 11
            document.drawString(10, y, f"{item.quantity:,.2f} x {item.unit_price:,.2f}")
        y -= 16
        document.line(10, y, width - 10, y)
        y -= 18
        document.setFont("Helvetica-Bold", 10)
        document.drawRightString(width - 10, y, f"TOTAL NGN {order.total_amount:,.2f}")
        y -= 16
        document.setFont("Helvetica", 8)
        document.drawRightString(width - 10, y, f"Paid {order.amount_paid:,.2f}  Change {order.change_amount:,.2f}")
        document.drawCentredString(width / 2, 18, "Thank you for your business.")
        document.save()
        return str(path)
