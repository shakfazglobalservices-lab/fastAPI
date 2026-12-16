"""Embedded admin product details editor."""

from uuid import UUID

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QComboBox, QDialog, QFormLayout, QLineEdit, QMessageBox, QPushButton, QTextEdit, QVBoxLayout

from app.database.connection import get_session
from app.database.models.product import Category, Product
from app.services.product_service import ProductService


class ProductEditor(QDialog):
    """Edit safe product master fields without recreating the product."""

    saved = Signal(UUID)

    def __init__(self, product_id: UUID, parent=None):
        super().__init__(parent)
        self.product_id = product_id
        self.session = get_session()
        self.service = ProductService(self.session)
        self.product = self.session.query(Product).filter(Product.id == product_id).first()
        self.setWindowFlags(Qt.Widget)
        self.setWindowTitle("Edit Product")
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.name_input = QLineEdit(self.product.name if self.product else "")
        self.barcode_input = QLineEdit(self.product.barcode or "" if self.product else "")
        self.category_combo = QComboBox()
        categories = self.session.query(Category).filter(Category.is_active.is_(True)).order_by(Category.name.asc()).all()
        for category in categories:
            self.category_combo.addItem(category.name, category.id)
        if self.product:
            index = self.category_combo.findData(self.product.category_id)
            if index >= 0: self.category_combo.setCurrentIndex(index)
        self.description_input = QTextEdit(self.product.description or "" if self.product else "")
        self.description_input.setMaximumHeight(120)
        form.addRow("Product name", self.name_input)
        form.addRow("Barcode", self.barcode_input)
        form.addRow("Category", self.category_combo)
        form.addRow("Description", self.description_input)
        layout.addLayout(form)
        save = QPushButton("Save product changes")
        save.clicked.connect(self._save)
        layout.addWidget(save)

    def _save(self):
        if self.product is None or not self.name_input.text().strip() or self.category_combo.currentData() is None:
            QMessageBox.warning(self, "Cannot save", "Product name and category are required.")
            return
        try:
            product = self.service.update_product(
                self.product_id,
                name=self.name_input.text().strip(),
                barcode=self.barcode_input.text().strip() or None,
                description=self.description_input.toPlainText().strip() or None,
                category_id=self.category_combo.currentData(),
            )
            self.saved.emit(product.id)
            self.accept()
        except Exception as error:
            self.session.rollback()
            QMessageBox.warning(self, "Product not saved", str(error))

    def closeEvent(self, event):
        self.session.close()
        super().closeEvent(event)
