"""
Application configuration management.

Loads configuration from environment variables and .env file.
Provides typed configuration objects using Pydantic.
"""

import os
import sys
from pathlib import Path
from typing import Optional
from uuid import uuid4

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # ===== DATABASE =====
    database_url: str = Field(
        default="sqlite:///./jafash_store.db",
        description="Local SQLite database by default; PostgreSQL may be configured explicitly"
    )
    environment: str = Field(
        default="production",
        description="Environment: production, staging, development"
    )

    # ===== APPLICATION =====
    app_name: str = Field(default="Shakfaz Store", description="Application name")
    app_version: str = Field(default="1.0.0", description="Application version")
    log_level: str = Field(default="INFO", description="Logging level")
    debug: bool = Field(default=False, description="Debug mode")

    # ===== SECURITY =====
    secret_key: str = Field(
        default="change-me-in-production",
        description="Secret key for JWT tokens"
    )
    password_hash_rounds: int = Field(default=12, description="Bcrypt rounds")
    session_timeout_minutes: int = Field(default=120, description="Session timeout")

    # ===== BUSINESS =====
    currency_code: str = Field(default="NGN", description="Currency code")
    currency_symbol: str = Field(default="₦", description="Currency symbol")
    business_name: str = Field(default="Shakfaz Store", description="Business name")
    business_phone: str = Field(default="", description="Business phone")
    business_email: str = Field(default="", description="Business email")
    business_address: str = Field(default="", description="Business address")
    invoice_prefix: str = Field(default="JFS", description="Invoice prefix")
    invoice_next_number: int = Field(default=1001, description="Next invoice number")
    min_stock_alert_percent: int = Field(default=20, description="Min stock alert %")
    daily_closure_time: str = Field(default="23:59", description="Daily closure time")

    # ===== CLOUD SYNC =====
    enable_cloud_sync: bool = Field(default=False, description="Enable cloud sync")
    cloud_api_url: Optional[str] = Field(default=None, description="Cloud API URL")
    cloud_api_key: Optional[str] = Field(default=None, description="Cloud API key")
    device_id: Optional[str] = Field(default=None, description="Device ID")

    # ===== PRINTER =====
    enable_thermal_printer: bool = Field(default=True, description="Enable printer")
    printer_port: str = Field(default="/dev/ttyUSB0", description="Printer port")
    printer_baudrate: int = Field(default=9600, description="Printer baud rate")
    printer_width_mm: int = Field(default=80, description="Thermal receipt width")

    # ===== DIRECTORIES =====
    backup_dir: str = Field(default="./backups", description="Backup directory")
    log_dir: str = Field(default="./logs", description="Logs directory")
    temp_dir: str = Field(default="./temp", description="Temporary directory")

    # ===== FEATURE FLAGS =====
    enable_sample_data: bool = Field(default=True, description="Enable sample data")
    enable_debug_toolbar: bool = Field(default=False, description="Enable debug toolbar")
    enable_detailed_audit: bool = Field(default=True, description="Enable audit logs")

    # ===== PERFORMANCE =====
    db_pool_size: int = Field(default=5, description="Database pool size")
    db_query_timeout: int = Field(default=30, description="Query timeout")
    cache_ttl: int = Field(default=300, description="Cache TTL")

    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    def get_base_dir(self) -> Path:
        """Get base project directory."""
        # A PyInstaller one-file build runs extracted Python modules from a
        # temporary directory. Persist databases, logs, and backups outside
        # that directory so installed users keep their data between launches.
        if getattr(sys, "frozen", False):
            if os.name == "nt":
                root = Path(os.getenv("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
            else:
                root = Path(os.getenv("XDG_STATE_HOME") or (Path.home() / ".local" / "state"))
            app_dir = root / "ShakfazStore"
            app_dir.mkdir(parents=True, exist_ok=True)
            return app_dir
        return Path(__file__).parent

    def get_app_dir(self) -> Path:
        """Get app directory."""
        return self.get_base_dir() / "app"

    def get_logs_dir(self) -> Path:
        """Get logs directory, creating if needed."""
        log_dir = self.get_base_dir() / self.log_dir
        log_dir.mkdir(exist_ok=True)
        return log_dir

    def get_backups_dir(self) -> Path:
        """Get backups directory, creating if needed."""
        backup_dir = self.get_base_dir() / self.backup_dir
        backup_dir.mkdir(exist_ok=True)
        return backup_dir

    def get_temp_dir(self) -> Path:
        """Get temp directory, creating if needed."""
        temp_dir = self.get_base_dir() / self.temp_dir
        temp_dir.mkdir(exist_ok=True)
        return temp_dir

    def get_device_id(self) -> str:
        """Return a stable per-installation device ID, generating it once."""
        if self.device_id and self.device_id.strip():
            return self.device_id.strip()

        # Keep the ID outside the project directory so every installed copy
        # on a computer shares the same identity without committing it to Git.
        if os.name == "nt":
            root = Path(os.getenv("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
        elif os.name == "posix":
            root = Path(os.getenv("XDG_STATE_HOME") or (Path.home() / ".local" / "state"))
        else:
            root = Path.home() / ".shakfaz-store"
        identity_dir = root / "ShakfazStore"
        identity_dir.mkdir(parents=True, exist_ok=True)
        identity_file = identity_dir / "device_id"
        if identity_file.exists():
            value = identity_file.read_text(encoding="utf-8").strip()
            if value:
                return value
        value = str(uuid4())
        identity_file.write_text(value, encoding="utf-8")
        return value

    @property
    def is_sqlite(self) -> bool:
        """Check if using SQLite database."""
        return "sqlite" in self.database_url.lower()

    @property
    def is_postgresql(self) -> bool:
        """Check if using PostgreSQL database."""
        return "postgresql" in self.database_url.lower()

    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.environment.lower() == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.environment.lower() == "development"

    def get_sqlalchemy_url(self) -> str:
        """Get SQLAlchemy database URL."""
        url = self.database_url
        # Convert sqlite:/// to absolute path if relative
        if url.startswith("sqlite:///") and not url.startswith("sqlite:////"):
            db_name = url.replace("sqlite:///", "")
            abs_path = self.get_base_dir() / db_name
            url = f"sqlite:///{abs_path}"
        return url


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings."""
    return settings
