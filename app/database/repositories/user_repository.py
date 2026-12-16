"""
User repository for user management operations.

Handles user CRUD operations, authentication lookups, and role management.
"""

from typing import Optional, List
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.core.logger import get_logger
from app.core.exceptions import (
    RecordNotFound,
    DuplicateRecord,
    DatabaseError,
)
from app.database.repositories.base_repository import BaseRepository
from app.database.models.auth import User, Role, Permission, RolePermission

logger = get_logger(__name__)


class UserRepository(BaseRepository):
    """Repository for user management."""

    model = User

    def __init__(self, session: Session):
        """Initialize user repository."""
        super().__init__(session)

    def get_by_username(self, username: str) -> Optional[User]:
        """
        Get user by username.
        
        Args:
            username: Username to find
            
        Returns:
            User instance or None if not found
        """
        try:
            return self.session.query(User).filter(
                User.username == username,
                User.deleted_at.is_(None)
            ).first()
        except Exception as e:
            logger.error(f"Failed to get user by username: {e}")
            raise DatabaseError(f"Failed to get user: {str(e)}")

    def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email.
        
        Args:
            email: Email to find
            
        Returns:
            User instance or None if not found
        """
        try:
            return self.session.query(User).filter(
                User.email == email,
                User.deleted_at.is_(None)
            ).first()
        except Exception as e:
            logger.error(f"Failed to get user by email: {e}")
            raise DatabaseError(f"Failed to get user: {str(e)}")

    def get_by_username_or_404(self, username: str) -> User:
        """
        Get user by username, raise if not found.
        
        Args:
            username: Username to find
            
        Returns:
            User instance
            
        Raises:
            RecordNotFound: If user doesn't exist
        """
        user = self.get_by_username(username)
        if user is None:
            raise RecordNotFound(f"User '{username}' not found")
        return user

    def get_active_users(
        self,
        skip: int = 0,
        limit: int = 50
    ) -> List[User]:
        """
        Get list of active users.
        
        Args:
            skip: Number of records to skip
            limit: Maximum records to return
            
        Returns:
            List of active users
        """
        try:
            return self.session.query(User).filter(
                User.is_active.is_(True),
                User.deleted_at.is_(None)
            ).offset(skip).limit(limit).all()
        except Exception as e:
            logger.error(f"Failed to get active users: {e}")
            raise DatabaseError(f"Failed to get users: {str(e)}")

    def get_users_by_role(
        self,
        role_id: UUID,
        skip: int = 0,
        limit: int = 50
    ) -> List[User]:
        """
        Get users by role.
        
        Args:
            role_id: Role ID to filter by
            skip: Number of records to skip
            limit: Maximum records to return
            
        Returns:
            List of users with given role
        """
        try:
            return self.session.query(User).filter(
                User.role_id == role_id,
                User.deleted_at.is_(None)
            ).offset(skip).limit(limit).all()
        except Exception as e:
            logger.error(f"Failed to get users by role: {e}")
            raise DatabaseError(f"Failed to get users: {str(e)}")

    def count_active_users(self) -> int:
        """
        Count active users.
        
        Returns:
            Count of active users
        """
        try:
            return self.session.query(User).filter(
                User.is_active.is_(True),
                User.deleted_at.is_(None)
            ).count()
        except Exception as e:
            logger.error(f"Failed to count active users: {e}")
            raise DatabaseError(f"Failed to count users: {str(e)}")

    def deactivate_user(self, user_id: UUID) -> User:
        """
        Deactivate a user.
        
        Args:
            user_id: User ID
            
        Returns:
            Updated user
            
        Raises:
            RecordNotFound: If user doesn't exist
        """
        user = self.read_or_404(user_id)
        user.is_active = False
        self.session.flush()
        logger.info(f"Deactivated user: {user.username}")
        return user

    def activate_user(self, user_id: UUID) -> User:
        """
        Activate a user.
        
        Args:
            user_id: User ID
            
        Returns:
            Updated user
            
        Raises:
            RecordNotFound: If user doesn't exist
        """
        user = self.read_or_404(user_id)
        user.is_active = True
        self.session.flush()
        logger.info(f"Activated user: {user.username}")
        return user

    def update_last_login(self, user_id: UUID, ip_address: str = "") -> User:
        """
        Update user's last login timestamp and IP.
        
        Args:
            user_id: User ID
            ip_address: IP address of login
            
        Returns:
            Updated user
            
        Raises:
            RecordNotFound: If user doesn't exist
        """
        from datetime import datetime
        user = self.read_or_404(user_id)
        user.last_login = datetime.utcnow()
        user.last_login_ip = ip_address
        self.session.flush()
        logger.debug(f"Updated last login for user: {user.username}")
        return user

    def get_user_permissions(self, user_id: UUID) -> List[str]:
        """
        Get all permissions for a user (via their role).
        
        Args:
            user_id: User ID
            
        Returns:
            List of permission action strings
            
        Raises:
            RecordNotFound: If user doesn't exist
        """
        try:
            user = self.read_or_404(user_id)
            
            # Get permissions through role
            permissions = self.session.query(Permission.action).join(
                RolePermission,
                Permission.id == RolePermission.permission_id
            ).filter(
                RolePermission.role_id == user.role_id,
                Permission.deleted_at.is_(None)
            ).all()
            
            return [p[0] for p in permissions]
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Failed to get user permissions: {e}")
            raise DatabaseError(f"Failed to get permissions: {str(e)}")

    def has_permission(self, user_id: UUID, permission_action: str) -> bool:
        """
        Check if user has specific permission.
        
        Args:
            user_id: User ID
            permission_action: Permission action to check
            
        Returns:
            True if user has permission, False otherwise
        """
        try:
            permissions = self.get_user_permissions(user_id)
            return permission_action in permissions
        except Exception as e:
            logger.warning(f"Failed to check permission: {e}")
            return False


class RoleRepository(BaseRepository):
    """Repository for role management."""

    model = Role

    def __init__(self, session: Session):
        """Initialize role repository."""
        super().__init__(session)

    def get_by_name(self, name: str) -> Optional[Role]:
        """
        Get role by name.
        
        Args:
            name: Role name
            
        Returns:
            Role instance or None if not found
        """
        try:
            return self.session.query(Role).filter(
                Role.name == name,
                Role.deleted_at.is_(None)
            ).first()
        except Exception as e:
            logger.error(f"Failed to get role by name: {e}")
            raise DatabaseError(f"Failed to get role: {str(e)}")

    def get_by_name_or_404(self, name: str) -> Role:
        """
        Get role by name, raise if not found.
        
        Args:
            name: Role name
            
        Returns:
            Role instance
            
        Raises:
            RecordNotFound: If role doesn't exist
        """
        role = self.get_by_name(name)
        if role is None:
            raise RecordNotFound(f"Role '{name}' not found")
        return role

    def get_active_roles(self) -> List[Role]:
        """
        Get all active roles.
        
        Returns:
            List of active roles
        """
        try:
            return self.session.query(Role).filter(
                Role.is_active.is_(True),
                Role.deleted_at.is_(None)
            ).all()
        except Exception as e:
            logger.error(f"Failed to get active roles: {e}")
            raise DatabaseError(f"Failed to get roles: {str(e)}")

    def add_permission(self, role_id: UUID, permission_id: UUID) -> None:
        """
        Add permission to role.
        
        Args:
            role_id: Role ID
            permission_id: Permission ID
            
        Raises:
            RecordNotFound: If role or permission doesn't exist
            DuplicateRecord: If permission already assigned
        """
        try:
            # Verify role exists
            role = self.read_or_404(role_id)
            
            # Verify permission exists
            permission = self.session.query(Permission).filter(
                Permission.id == permission_id
            ).first()
            if permission is None:
                raise RecordNotFound(f"Permission {permission_id} not found")
            
            # Check if already assigned
            existing = self.session.query(RolePermission).filter(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission_id
            ).first()
            if existing:
                raise DuplicateRecord(f"Permission already assigned to role")
            
            # Add permission
            rp = RolePermission(role_id=role_id, permission_id=permission_id)
            self.session.add(rp)
            self.session.flush()
            logger.info(f"Added permission {permission.action} to role {role.name}")
            
        except (RecordNotFound, DuplicateRecord):
            raise
        except Exception as e:
            self.session.rollback()
            logger.error(f"Failed to add permission to role: {e}")
            raise DatabaseError(f"Failed to add permission: {str(e)}")

    def remove_permission(self, role_id: UUID, permission_id: UUID) -> None:
        """
        Remove permission from role.
        
        Args:
            role_id: Role ID
            permission_id: Permission ID
            
        Raises:
            RecordNotFound: If role, permission, or assignment doesn't exist
        """
        try:
            # Verify role exists
            self.read_or_404(role_id)
            
            # Find assignment
            rp = self.session.query(RolePermission).filter(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission_id
            ).first()
            
            if rp is None:
                raise RecordNotFound("Permission not assigned to role")
            
            # Remove permission
            self.session.delete(rp)
            self.session.flush()
            logger.info(f"Removed permission from role {role_id}")
            
        except RecordNotFound:
            raise
        except Exception as e:
            self.session.rollback()
            logger.error(f"Failed to remove permission from role: {e}")
            raise DatabaseError(f"Failed to remove permission: {str(e)}")

    def get_role_permissions(self, role_id: UUID) -> List[Permission]:
        """
        Get all permissions for a role.
        
        Args:
            role_id: Role ID
            
        Returns:
            List of Permission objects
            
        Raises:
            RecordNotFound: If role doesn't exist
        """
        try:
            # Verify role exists
            self.read_or_404(role_id)
            
            # Get permissions
            permissions = self.session.query(Permission).join(
                RolePermission,
                Permission.id == RolePermission.permission_id
            ).filter(
                RolePermission.role_id == role_id,
                Permission.deleted_at.is_(None)
            ).all()
            
            return permissions
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Failed to get role permissions: {e}")
            raise DatabaseError(f"Failed to get permissions: {str(e)}")


class PermissionRepository(BaseRepository):
    """Repository for permission management."""

    model = Permission

    def __init__(self, session: Session):
        """Initialize permission repository."""
        super().__init__(session)

    def get_by_action(self, action: str) -> Optional[Permission]:
        """
        Get permission by action.
        
        Args:
            action: Permission action
            
        Returns:
            Permission instance or None if not found
        """
        try:
            return self.session.query(Permission).filter(
                Permission.action == action,
                Permission.deleted_at.is_(None)
            ).first()
        except Exception as e:
            logger.error(f"Failed to get permission by action: {e}")
            raise DatabaseError(f"Failed to get permission: {str(e)}")

    def get_by_module(self, module: str) -> List[Permission]:
        """
        Get permissions by module.
        
        Args:
            module: Module name
            
        Returns:
            List of permissions
        """
        try:
            return self.session.query(Permission).filter(
                Permission.module == module,
                Permission.deleted_at.is_(None)
            ).all()
        except Exception as e:
            logger.error(f"Failed to get permissions by module: {e}")
            raise DatabaseError(f"Failed to get permissions: {str(e)}")

    def get_all_permissions(self) -> List[Permission]:
        """
        Get all permissions.
        
        Returns:
            List of all active permissions
        """
        try:
            return self.session.query(Permission).filter(
                Permission.deleted_at.is_(None)
            ).order_by(Permission.action).all()
        except Exception as e:
            logger.error(f"Failed to get all permissions: {e}")
            raise DatabaseError(f"Failed to get permissions: {str(e)}")


class SessionRepository(BaseRepository):
    """Repository for user session management."""

    model = None  # Will be set dynamically

    def __init__(self, session: Session):
        """Initialize session repository."""
        from app.database.models.auth import UserSession
        self.model = UserSession
        super().__init__(session)

    def get_by_token(self, token: str):
        """
        Get session by token.
        
        Args:
            token: Session token
            
        Returns:
            UserSession instance or None
        """
        try:
            from app.database.models.auth import UserSession
            return self.session.query(UserSession).filter(
                UserSession.session_token == token,
                UserSession.is_active.is_(True),
                UserSession.deleted_at.is_(None)
            ).first()
        except Exception as e:
            logger.error(f"Failed to get session by token: {e}")
            raise DatabaseError(f"Failed to get session: {str(e)}")

    def get_active_sessions_for_user(self, user_id: UUID):
        """
        Get active sessions for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            List of active sessions
        """
        try:
            from app.database.models.auth import UserSession
            return self.session.query(UserSession).filter(
                UserSession.user_id == user_id,
                UserSession.is_active.is_(True),
                UserSession.deleted_at.is_(None)
            ).all()
        except Exception as e:
            logger.error(f"Failed to get user sessions: {e}")
            raise DatabaseError(f"Failed to get sessions: {str(e)}")

    def invalidate_session(self, token: str) -> bool:
        """
        Invalidate (logout) a session.
        
        Args:
            token: Session token
            
        Returns:
            True if invalidated, False if not found
        """
        try:
            from datetime import datetime
            from app.database.models.auth import UserSession
            
            session = self.session.query(UserSession).filter(
                UserSession.session_token == token
            ).first()
            
            if session is None:
                return False
            
            session.is_active = False
            session.logout_at = datetime.utcnow()
            self.session.flush()
            logger.info(f"Invalidated session: {token[:8]}...")
            return True
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"Failed to invalidate session: {e}")
            raise DatabaseError(f"Failed to invalidate session: {str(e)}")

    def invalidate_user_sessions(self, user_id: UUID) -> int:
        """
        Invalidate all sessions for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            Number of sessions invalidated
        """
        try:
            from datetime import datetime
            from app.database.models.auth import UserSession
            
            sessions = self.session.query(UserSession).filter(
                UserSession.user_id == user_id,
                UserSession.is_active.is_(True)
            ).all()
            
            count = 0
            for session in sessions:
                session.is_active = False
                session.logout_at = datetime.utcnow()
                count += 1
            
            if count > 0:
                self.session.flush()
                logger.info(f"Invalidated {count} sessions for user {user_id}")
            
            return count
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"Failed to invalidate user sessions: {e}")
            raise DatabaseError(f"Failed to invalidate sessions: {str(e)}")
