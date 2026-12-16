"""
Authentication service for user login, logout, and session management.

Handles authentication workflows with security, audit logging, and permission checking.
"""

from typing import Optional, Dict, List, Tuple
from uuid import UUID
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.core.logger import get_logger
from app.core.security import PasscodeValidator, TokenManager, SessionManager
from app.core.exceptions import (
    InvalidCredentials,
    SessionExpired,
    SessionNotFound,
    PermissionDenied,
    RecordNotFound,
    DatabaseError,
)
from app.database.repositories.repository_factory import RepositoryFactory
from app.database.models.auth import User, UserSession
from config import settings

logger = get_logger(__name__)


class AuthService:
    """
    Authentication and authorization service.
    
    Handles user login, logout, session management, and permission checks.
    """

    def __init__(self, session: Session):
        """
        Initialize auth service.
        
        Args:
            session: Database session
        """
        self.session = session
        self.repos = RepositoryFactory(session)

    def login(
        self,
        username: str,
        passcode: str,
        ip_address: str = ""
    ) -> Tuple[User, str, str]:
        """
        Authenticate user and create session.
        
        Args:
            username: Username
            passcode: 6-character alphanumeric passcode
            ip_address: IP address of login attempt
            
        Returns:
            Tuple of (User, session_token, full_name)
            
        Raises:
            InvalidCredentials: If username/passcode invalid
            DatabaseError: If database error
        """
        try:
            # Find user by username
            user = self.repos.user.get_by_username(username)
            if user is None:
                # Log failed attempt
                self.repos.audit.create_log(
                    user_id=None,
                    action="login",
                    entity_type="User",
                    entity_id=None,
                    ip_address=ip_address,
                    status="failed",
                    error_message=f"User not found: {username}"
                )
                raise InvalidCredentials(f"Invalid username or passcode")
            
            # Check if user is active
            if not user.is_active:
                self.repos.audit.create_log(
                    user_id=user.id,
                    action="login",
                    entity_type="User",
                    entity_id=user.id,
                    ip_address=ip_address,
                    status="failed",
                    error_message="User account is inactive"
                )
                raise InvalidCredentials("User account is inactive")
            
            # Verify hashes and transparently upgrade legacy plaintext values.
            if not PasscodeValidator.verify_passcode(passcode, user.passcode):
                self.repos.audit.create_log(
                    user_id=user.id,
                    action="login",
                    entity_type="User",
                    entity_id=user.id,
                    ip_address=ip_address,
                    status="failed",
                    error_message="Invalid passcode"
                )
                raise InvalidCredentials("Invalid username or passcode")

            if not PasscodeValidator.is_hashed(user.passcode):
                user.passcode = PasscodeValidator.hash_passcode(passcode)
            
            # Create session
            session_token = TokenManager.create_session_token()
            expires_at = datetime.utcnow() + timedelta(
                minutes=settings.session_timeout_minutes
            )
            
            user_session = UserSession(
                user_id=user.id,
                session_token=session_token,
                ip_address=ip_address,
                expires_at=expires_at
            )
            self.session.add(user_session)
            
            # Update last login
            self.repos.user.update_last_login(user.id, ip_address)
            
            # Log successful login
            self.repos.audit.create_log(
                user_id=user.id,
                action="login",
                entity_type="User",
                entity_id=user.id,
                ip_address=ip_address,
                status="success"
            )
            
            self.session.commit()
            
            logger.info(f"User login successful: {username}")
            
            return user, session_token, user.full_name
            
        except (InvalidCredentials, RecordNotFound):
            raise
        except Exception as e:
            self.session.rollback()
            logger.error(f"Login error: {e}", exc_info=True)
            raise DatabaseError(f"Login failed: {str(e)}")

    def logout(
        self,
        user_id: UUID,
        session_token: str,
        ip_address: str = ""
    ) -> bool:
        """
        Logout user and invalidate session.
        
        Args:
            user_id: User ID
            session_token: Session token to invalidate
            ip_address: IP address
            
        Returns:
            True if logout successful
        """
        try:
            # Invalidate session
            success = self.repos.session_repo.invalidate_session(session_token)
            
            if success:
                # Log logout
                self.repos.audit.create_log(
                    user_id=user_id,
                    action="logout",
                    entity_type="User",
                    entity_id=user_id,
                    ip_address=ip_address,
                    status="success"
                )
                self.session.commit()
                logger.info(f"User logout successful: {user_id}")
            
            return success
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"Logout error: {e}", exc_info=True)
            raise DatabaseError(f"Logout failed: {str(e)}")

    def validate_session(self, session_token: str) -> Optional[Dict]:
        """
        Validate session token and return user info.
        
        Args:
            session_token: Session token
            
        Returns:
            Dictionary with user and session info, or None if invalid
        """
        try:
            # Get session from repository
            user_session = self.repos.session_repo.get_by_token(session_token)
            if user_session is None:
                logger.warning(f"Invalid session token: {session_token[:8]}...")
                return None
            
            # Check expiration
            if datetime.utcnow() > user_session.expires_at:
                logger.warning(f"Session expired: {session_token[:8]}...")
                self.repos.session_repo.invalidate_session(session_token)
                self.session.commit()
                return None
            
            # Get user
            user = self.repos.user.read(user_session.user_id)
            if user is None or not user.is_active:
                logger.warning(f"User not found or inactive: {user_session.user_id}")
                return None
            
            # Update last activity
            user_session.last_activity = datetime.utcnow()
            self.session.flush()
            
            return {
                "user_id": user.id,
                "username": user.username,
                "full_name": user.full_name,
                "email": user.email,
                "role": user.role.name if user.role else None,
                "role_id": user.role_id,
                "is_active": user.is_active,
                "session_token": session_token,
                "expires_at": user_session.expires_at,
            }
            
        except Exception as e:
            logger.error(f"Session validation error: {e}", exc_info=True)
            return None

    def get_user_permissions(self, user_id: UUID) -> List[str]:
        """
        Get all permissions for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            List of permission action strings
            
        Raises:
            RecordNotFound: If user doesn't exist
        """
        try:
            return self.repos.user.get_user_permissions(user_id)
        except RecordNotFound:
            raise
        except Exception as e:
            logger.error(f"Failed to get permissions: {e}")
            raise DatabaseError(f"Failed to get permissions: {str(e)}")

    def has_permission(
        self,
        user_id: UUID,
        permission_action: str
    ) -> bool:
        """
        Check if user has specific permission.
        
        Args:
            user_id: User ID
            permission_action: Permission action to check
            
        Returns:
            True if user has permission
        """
        try:
            return self.repos.user.has_permission(user_id, permission_action)
        except Exception as e:
            logger.error(f"Permission check error: {e}")
            return False

    def require_permission(
        self,
        user_id: UUID,
        permission_action: str
    ) -> None:
        """
        Require permission or raise exception.
        
        Args:
            user_id: User ID
            permission_action: Permission action
            
        Raises:
            PermissionDenied: If user lacks permission
        """
        if not self.has_permission(user_id, permission_action):
            raise PermissionDenied(user_id, permission_action)

    def change_passcode(
        self,
        user_id: UUID,
        new_passcode: str,
        ip_address: str = ""
    ) -> User:
        """
        Change user passcode.
        
        Args:
            user_id: User ID
            new_passcode: New 6-character alphanumeric passcode
            ip_address: IP address
            
        Returns:
            Updated user
            
        Raises:
            RecordNotFound: If user not found
            ValueError: If passcode format invalid
            DatabaseError: If error
        """
        try:
            # Get user
            user = self.repos.user.read_or_404(user_id)
            
            # Validate new passcode format
            if not PasscodeValidator.is_valid_passcode_format(new_passcode):
                raise ValueError("Passcode must be exactly 6 alphanumeric characters (e.g., 1A5G34)")
            
            # Update passcode
            user.passcode = PasscodeValidator.hash_passcode(new_passcode)
            self.session.flush()
            
            # Log passcode change
            self.repos.audit.create_log(
                user_id=user_id,
                action="change_passcode",
                entity_type="User",
                entity_id=user_id,
                ip_address=ip_address,
                status="success",
                changes={"passcode": "changed"}
            )
            
            self.session.commit()
            logger.info(f"Passcode changed for user: {user.username}")
            
            return user
            
        except (RecordNotFound, ValueError):
            raise
        except Exception as e:
            self.session.rollback()
            logger.error(f"Passcode change error: {e}", exc_info=True)
            raise DatabaseError(f"Passcode change failed: {str(e)}")

    def invalidate_all_sessions(
        self,
        user_id: UUID,
        reason: str = "User logout"
    ) -> int:
        """
        Invalidate all sessions for a user.
        
        Args:
            user_id: User ID
            reason: Reason for invalidation
            
        Returns:
            Number of sessions invalidated
        """
        try:
            count = self.repos.session_repo.invalidate_user_sessions(user_id)
            
            if count > 0:
                self.repos.audit.create_log(
                    user_id=user_id,
                    action="logout_all",
                    entity_type="User",
                    entity_id=user_id,
                    status="success",
                    changes={"sessions_invalidated": count}
                )
                self.session.commit()
            
            return count
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"Failed to invalidate sessions: {e}")
            raise DatabaseError(f"Failed to invalidate sessions: {str(e)}")

    def clean_expired_sessions(self) -> int:
        """
        Clean up expired sessions.
        
        Returns:
            Number of sessions cleaned
        """
        try:
            from sqlalchemy import and_
            
            cutoff_time = datetime.utcnow()
            
            expired_sessions = self.session.query(UserSession).filter(
                and_(
                    UserSession.expires_at < cutoff_time,
                    UserSession.is_active.is_(True)
                )
            ).all()
            
            count = 0
            for session in expired_sessions:
                session.is_active = False
                count += 1
            
            if count > 0:
                self.session.flush()
                logger.info(f"Cleaned up {count} expired sessions")
            
            return count
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"Failed to clean sessions: {e}")
            raise DatabaseError(f"Failed to clean sessions: {str(e)}")

    def get_session_info(self, session_token: str) -> Optional[Dict]:
        """
        Get detailed session information.
        
        Args:
            session_token: Session token
            
        Returns:
            Dictionary with session details or None
        """
        try:
            user_session = self.repos.session_repo.get_by_token(session_token)
            if user_session is None:
                return None
            
            user = self.repos.user.read(user_session.user_id)
            
            return {
                "user_id": user.id,
                "username": user.username,
                "full_name": user.full_name,
                "role": user.role.name,
                "login_at": user_session.login_at,
                "last_activity": user_session.last_activity,
                "expires_at": user_session.expires_at,
                "ip_address": user_session.ip_address,
                "is_active": user_session.is_active,
            }
            
        except Exception as e:
            logger.error(f"Failed to get session info: {e}")
            return None


class AuthContext:
    """
    Authentication context for current user.
    
    Holds user and session information for the current request.
    """

    def __init__(
        self,
        user_id: UUID,
        username: str,
        full_name: str,
        role: str,
        role_id: UUID,
        permissions: List[str],
        session_token: str,
        expires_at: datetime
    ):
        """Initialize auth context."""
        self.user_id = user_id
        self.username = username
        self.full_name = full_name
        self.role = role
        self.role_id = role_id
        self.permissions = set(permissions)
        self.session_token = session_token
        self.expires_at = expires_at

    def has_permission(self, permission_action: str) -> bool:
        """Check if user has permission."""
        return permission_action in self.permissions

    def require_permission(self, permission_action: str) -> None:
        """Require permission or raise."""
        if not self.has_permission(permission_action):
            raise PermissionDenied(self.user_id, permission_action)

    def is_expired(self) -> bool:
        """Check if session is expired."""
        return datetime.utcnow() > self.expires_at

    def __repr__(self) -> str:
        return f"<AuthContext {self.username} ({self.role})>"
