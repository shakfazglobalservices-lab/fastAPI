"""
Login window for Shakfaz Store.

Provides user authentication interface with username/password fields,
error handling, loading state, and session management.
"""

from typing import Optional, Callable
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QMessageBox
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QPixmap, QIcon

from app.core.logger import get_logger
from app.core.exceptions import AuthenticationError, DatabaseError
from app.database.connection import get_session
from app.services.auth_service import AuthService
from app.services.session_service import SessionService
from app.ui.styles.theme import theme
from app.ui.styles.stylesheet import get_stylesheet
from app.ui.styles.icons import StandardIcons
from app.ui.components.inputs import ValidatedLineEdit
from app.ui.components.buttons import PrimaryButton, SecondaryButton, LoadingButton
from app.ui.components.labels import Heading1, Heading2, SecondaryLabel, ErrorLabel

logger = get_logger(__name__)


class LoginWindow(QMainWindow):
    """
    Login window for user authentication.
    
    Signals:
        login_success: Emitted when login is successful
        login_failed: Emitted when login fails
    """

    login_success = Signal()
    login_failed = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None):
        """
        Initialize login window.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.auth_service = AuthService(get_session())
        self.setWindowTitle("Shakfaz Store - Login")
        self.setWindowIcon(StandardIcons.login())
        self.setMinimumSize(600, 500)
        self.setMaximumSize(600, 500)
        
        # Apply stylesheet
        self.setStyleSheet(get_stylesheet())
        
        # Center on screen
        self._center_on_screen()
        
        # Setup UI
        self._setup_ui()
        
        logger.info("Login window initialized")

    def _setup_ui(self) -> None:
        """Setup login window UI."""
        # Main container
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        central_widget.setStyleSheet(f"""
            QWidget {{
                background-color: {theme.colors.NAVY_DEEP};
            }}
        """)
        
        # Main layout - centered
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_layout.addStretch()
        
        # Content area (white card) - maximum 450px wide
        content_widget = QWidget()
        content_widget.setMaximumWidth(450)
        content_widget.setStyleSheet(f"""
            QWidget {{
                background-color: {theme.colors.WHITE};
                border-radius: {theme.components.CARD_RADIUS}px;
            }}
        """)
        
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(40, 40, 40, 40)
        content_layout.setSpacing(0)
        content_widget.setLayout(content_layout)
        
        # Title
        title = Heading1("Shakfaz Store")
        title.setAlignment(Qt.AlignCenter)
        content_layout.addWidget(title)
        
        # Subtitle
        subtitle = Heading2("User Login")
        subtitle.setAlignment(Qt.AlignCenter)
        content_layout.addWidget(subtitle)
        content_layout.addSpacing(24)
        
        # Error label (hidden by default)
        self.error_label = ErrorLabel()
        self.error_label.setVisible(False)
        self.error_label.setWordWrap(True)
        self.error_label.setAlignment(Qt.AlignCenter)
        content_layout.addWidget(self.error_label)
        
        # Username section
        username_label = QLabel("Username")
        username_label.setStyleSheet(f"""
            QLabel {{
                font-weight: 600;
                color: {theme.colors.TEXT_PRIMARY};
                font-size: 13px;
            }}
        """)
        content_layout.addWidget(username_label)
        content_layout.addSpacing(6)
        
        self.username_input = ValidatedLineEdit(
            placeholder="Enter your username"
        )
        self.username_input.setFixedHeight(40)
        self.username_input.setStyleSheet(f"""
            QLineEdit {{
                border: 1px solid {theme.colors.LIGHT_GRAY};
                border-radius: 6px;
                padding: 10px 12px;
                font-size: 13px;
                background-color: {theme.colors.WHITE};
            }}
            QLineEdit:focus {{
                border: 2px solid {theme.colors.TEAL};
                padding: 9px 12px;
            }}
        """)
        content_layout.addWidget(self.username_input)
        content_layout.addSpacing(16)
        
        # Passcode section
        passcode_label = QLabel("Passcode (6 characters)")
        passcode_label.setStyleSheet(f"""
            QLabel {{
                font-weight: 600;
                color: {theme.colors.TEXT_PRIMARY};
                font-size: 13px;
            }}
        """)
        content_layout.addWidget(passcode_label)
        content_layout.addSpacing(6)
        
        self.passcode_input = ValidatedLineEdit("Enter 6-character passcode (e.g., 1A5G34)")
        self.passcode_input.setFixedHeight(40)
        self.passcode_input.setMaxLength(6)
        self.passcode_input.setStyleSheet(f"""
            QLineEdit {{
                border: 1px solid {theme.colors.LIGHT_GRAY};
                border-radius: 6px;
                padding: 10px 12px;
                font-size: 13px;
                background-color: {theme.colors.WHITE};
                font-family: 'Courier New', monospace;
                font-weight: bold;
            }}
            QLineEdit:focus {{
                border: 2px solid {theme.colors.TEAL};
                padding: 9px 12px;
            }}
        """)
        content_layout.addWidget(self.passcode_input)
        content_layout.addSpacing(20)
        
        # Buttons - equal width
        button_layout = QHBoxLayout()
        button_layout.setSpacing(12)
        
        self.login_button = LoadingButton("Login")
        self.login_button.setFixedHeight(40)
        self.login_button.setStyleSheet(f"""
            QPushButton {{
                background-color: {theme.colors.TEAL};
                color: white;
                border: none;
                border-radius: 6px;
                font-weight: 600;
                font-size: 13px;
            }}
            QPushButton:hover {{
                background-color: {theme.colors.TEAL_DARK};
            }}
            QPushButton:pressed {{
                background-color: {theme.colors.TEAL_DARK};
            }}
            QPushButton:disabled {{
                background-color: {theme.colors.GRAY};
                color: {theme.colors.LIGHT_GRAY};
            }}
        """)
        self.login_button.clicked.connect(self._on_login_clicked)
        button_layout.addWidget(self.login_button)
        
        clear_button = SecondaryButton("Clear")
        clear_button.setFixedHeight(40)
        clear_button.setStyleSheet(f"""
            QPushButton {{
                background-color: {theme.colors.LIGHT_GRAY};
                color: {theme.colors.TEXT_PRIMARY};
                border: 1px solid {theme.colors.GRAY};
                border-radius: 6px;
                font-weight: 600;
                font-size: 13px;
            }}
            QPushButton:hover {{
                background-color: {theme.colors.OFF_WHITE};
            }}
        """)
        clear_button.clicked.connect(self._on_clear_clicked)
        button_layout.addWidget(clear_button)
        
        content_layout.addLayout(button_layout)
        content_layout.addSpacing(20)
        
        # Footer
        footer = QLabel("Shakfaz Store. All rights reserved.")
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet(f"""
            QLabel {{
                font-size: 11px;
                color: {theme.colors.GRAY};
            }}
        """)
        content_layout.addWidget(footer)
        
        # Center the card horizontally
        center_layout = QHBoxLayout()
        center_layout.addStretch()
        center_layout.addWidget(content_widget)
        center_layout.addStretch()
        
        main_layout.addLayout(center_layout)
        main_layout.addStretch()
        
        central_widget.setLayout(main_layout)

    def _on_login_clicked(self) -> None:
        """Handle login button click."""
        username = self.username_input.text().strip()
        passcode = self.passcode_input.text().strip()
        
        # Validate inputs
        if not username or not passcode:
            self._show_error("Please enter both username and passcode")
            return
        
        if len(passcode) != 6:
            self._show_error("Passcode must be exactly 6 characters")
            return
        
        # Disable button and show loading state
        self.login_button.set_loading(True)
        
        # Attempt login
        try:
            logger.info(f"Attempting login for user: {username}")
            
            # Login returns (user, session_token, full_name)
            user, session_token, full_name = self.auth_service.login(
                username=username,
                passcode=passcode
            )
            
            # Get user permissions
            permissions = self.auth_service.get_user_permissions(user.id)
            
            # Create auth context
            from app.services.auth_service import AuthContext
            from datetime import datetime, timedelta
            from config import settings
            
            auth_context = AuthContext(
                user_id=user.id,
                username=user.username,
                full_name=full_name,
                role=user.role.name if user.role else "Unknown",
                role_id=user.role_id,
                permissions=permissions,
                session_token=session_token,
                expires_at=datetime.utcnow() + timedelta(minutes=settings.session_timeout_minutes)
            )
            
            # Set global session context
            SessionService.set_current_context(auth_context)
            
            logger.info(f"Login successful for user: {username} (role: {auth_context.role})")
            
            # Emit success signal
            self.login_success.emit()
            
            # Hide loading state
            self.login_button.set_loading(False)
            
            # Keep the login window alive so logout can return to it.
            self.hide()
            
        except AuthenticationError as e:
            logger.warning(f"Authentication failed: {str(e)}")
            self._show_error(str(e))
            self.login_button.set_loading(False)
            
        except DatabaseError as e:
            logger.error(f"Database error during login: {str(e)}")
            self._show_error("Database error. Please try again later.")
            self.login_button.set_loading(False)
            
        except Exception as e:
            logger.error(f"Unexpected error during login: {str(e)}")
            self._show_error("An unexpected error occurred. Please try again.")
            self.login_button.set_loading(False)

    def _on_clear_clicked(self) -> None:
        """Handle clear button click."""
        self.username_input.clear()
        self.passcode_input.clear()
        self.error_label.setVisible(False)
        self.username_input.setFocus()

    def _show_error(self, message: str) -> None:
        """
        Show error message.
        
        Args:
            message: Error message to display
        """
        self.error_label.setText(f"❌ {message}")
        self.error_label.setVisible(True)
        logger.debug(f"Login error shown: {message}")

    def _hide_error(self) -> None:
        """Hide error message."""
        self.error_label.setVisible(False)

    def _center_on_screen(self) -> None:
        """Center window on screen."""
        from PySide6.QtWidgets import QApplication
        
        screen = QApplication.primaryScreen()
        if screen:
            center = screen.availableGeometry().center()
            geometry = self.frameGeometry()
            geometry.moveCenter(center)
            self.move(geometry.topLeft())

    def keyPressEvent(self, event) -> None:
        """Handle key press events."""
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            # Login on Enter key
            if not self.login_button.is_loading():
                self._on_login_clicked()
        elif event.key() == Qt.Key.Key_Escape:
            # Exit on Escape key
            self.close()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event) -> None:
        """Handle window close event."""
        logger.info("Login window closed")
        super().closeEvent(event)
