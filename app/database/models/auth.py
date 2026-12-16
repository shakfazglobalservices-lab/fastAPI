"""
Authentication and authorization models.

Models for users, roles, permissions, sessions, and audit logs.
"""

from datetime import datetime
from typing import Optional, List
import uuid

from sqlalchemy import (
    Column, String, Boolean, DateTime, ForeignKey, Table,
    UniqueConstraint, Index, Text, Integer
)
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.database.models.base import Base, GUID
from app.core.logger import get_logger

logger = get_logger(__name__)


class Role(Base):
    """
    User role (Owner, Manager, Salesperson).
    
    Predefined roles that define user groups and their permissions.
    """
    __tablename__ = "roles"

    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    users = relationship("User", back_populates="role")
    permissions = relationship(
        "Permission",
        secondary="role_permissions",
        back_populates="roles"
    )

    __table_args__ = (
        Index("idx_role_name", "name"),
        Index("idx_role_is_active", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<Role {self.name}>"


class Permission(Base):
    """
    Granular permission (action).
    
    Individual permissions that can be assigned to roles.
    Examples: create_sale, view_reports, manage_users, etc.
    """
    __tablename__ = "permissions"

    action = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(String(500), nullable=True)
    module = Column(String(50), nullable=True, index=True)

    # Relationships
    roles = relationship(
        "Role",
        secondary="role_permissions",
        back_populates="permissions"
    )

    __table_args__ = (
        Index("idx_permission_action", "action"),
        Index("idx_permission_module", "module"),
    )

    def __repr__(self) -> str:
        return f"<Permission {self.action}>"


class RolePermission(Base):
    """
    Mapping between roles and permissions.
    
    Defines which permissions are assigned to each role.
    """
    __tablename__ = "role_permissions"

    role_id = Column(GUID(), ForeignKey("roles.id"), nullable=False, index=True)
    permission_id = Column(
        GUID(),
        ForeignKey("permissions.id"),
        nullable=False,
        index=True
    )

    __table_args__ = (
        UniqueConstraint("role_id", "permission_id", name="uq_role_permission"),
        Index("idx_role_permission_role_id", "role_id"),
        Index("idx_role_permission_permission_id", "permission_id"),
    )

    def __repr__(self) -> str:
        return f"<RolePermission role_id={self.role_id} permission_id={self.permission_id}>"


class User(Base):
    """
    User account.
    
    Individual users with 6-character alphanumeric passcodes and role assignment.
    Passcodes are stored as bcrypt hashes.
    """
    __tablename__ = "users"

    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=True, index=True)
    passcode = Column(String(255), nullable=True)
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    
    # Role assignment. Legacy imports may omit this until migration completes;
    # the auth service still requires an active role for successful login.
    role_id = Column(GUID(), ForeignKey("roles.id"), nullable=True, index=True)
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    
    # Login tracking
    last_login = Column(DateTime, nullable=True)
    last_login_ip = Column(String(45), nullable=True)  # IPv4 + IPv6
    
    # Contact info
    phone = Column(String(20), nullable=True)

    # Relationships
    role = relationship("Role", back_populates="users")
    sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("username", name="uq_user_username"),
        Index("idx_user_username", "username"),
        Index("idx_user_email", "email"),
        Index("idx_user_is_active", "is_active"),
        Index("idx_user_last_login", "last_login"),
    )

    @property
    def full_name(self) -> str:
        """Get user's full name."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.username

    @property
    def initials(self) -> str:
        """Get user initials for avatar."""
        if self.first_name and self.last_name:
            return f"{self.first_name[0]}{self.last_name[0]}".upper()
        return self.username[:2].upper()

    def __repr__(self) -> str:
        return f"<User {self.username}>"


class UserSession(Base):
    """
    Active user session.
    
    Tracks active login sessions with token and timeout info.
    """
    __tablename__ = "user_sessions"

    user_id = Column(GUID(), ForeignKey("users.id"), nullable=False, index=True)
    session_token = Column(String(255), unique=True, nullable=False, index=True)
    login_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    logout_at = Column(DateTime, nullable=True)
    ip_address = Column(String(45), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    last_activity = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False)

    # Relationships
    user = relationship("User", back_populates="sessions")

    __table_args__ = (
        UniqueConstraint("session_token", name="uq_session_token"),
        Index("idx_session_user_id", "user_id"),
        Index("idx_session_is_active", "is_active"),
        Index("idx_session_expires_at", "expires_at"),
    )

    def __repr__(self) -> str:
        return f"<UserSession user_id={self.user_id} token={self.session_token[:8]}...>"


class AuditLog(Base):
    """
    Audit log entry.
    
    Records all sensitive operations for compliance and debugging.
    """
    __tablename__ = "audit_logs"

    user_id = Column(GUID(), ForeignKey("users.id"), nullable=True, index=True)
    action = Column(String(100), nullable=False, index=True)
    entity_type = Column(String(50), nullable=False, index=True)
    entity_id = Column(GUID(), nullable=True, index=True)
    old_values = Column(Text, nullable=True)  # JSON
    new_values = Column(Text, nullable=True)  # JSON
    changes = Column(Text, nullable=True)  # JSON
    ip_address = Column(String(45), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    status = Column(String(20), default="success", nullable=False)  # success, failed
    error_message = Column(Text, nullable=True)

    # Relationships
    user = relationship("User", back_populates="audit_logs")

    __table_args__ = (
        Index("idx_audit_user_id", "user_id"),
        Index("idx_audit_action", "action"),
        Index("idx_audit_entity", "entity_type", "entity_id"),
        Index("idx_audit_timestamp", "timestamp"),
        Index("idx_audit_user_action", "user_id", "action"),
    )

    def __repr__(self) -> str:
        return f"<AuditLog {self.action} entity_id={self.entity_id}>"
