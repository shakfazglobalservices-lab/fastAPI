"""
Session service for managing authentication context.

Provides current user context and session utilities.
"""

from typing import Optional
from uuid import UUID
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.core.logger import get_logger
from app.core.exceptions import SessionNotFound
from app.services.auth_service import AuthContext, AuthService
from config import settings

logger = get_logger(__name__)


class SessionService:
    """
    Session management and context tracking.
    
    Maintains current user session state.
    """

    # Thread-local storage for current session
    _current_context: Optional[AuthContext] = None

    def __init__(self, db_session: Session):
        """
        Initialize session service.
        
        Args:
            db_session: Database session
        """
        self.db_session = db_session
        self.auth_service = AuthService(db_session)

    def login(
        self,
        username: str,
        password: str,
        ip_address: str = ""
    ) -> AuthContext:
        """
        Login user and create session.
        
        Args:
            username: Username
            password: Password
            ip_address: IP address
            
        Returns:
            AuthContext for current user
            
        Raises:
            InvalidCredentials: If auth fails
        """
        try:
            user, session_token, full_name = self.auth_service.login(
                username,
                password,
                ip_address
            )
            
            # Get permissions
            permissions = self.auth_service.get_user_permissions(user.id)
            
            # Create context
            context = AuthContext(
                user_id=user.id,
                username=user.username,
                full_name=full_name,
                role=user.role.name,
                role_id=user.role_id,
                permissions=permissions,
                session_token=session_token,
                expires_at=datetime.utcnow() + timedelta(
                    minutes=settings.session_timeout_minutes
                )
            )
            
            # Set as current context
            SessionService._current_context = context
            
            logger.info(f"Session created for user: {username}")
            return context
            
        except Exception as e:
            logger.error(f"Login failed: {e}")
            raise

    def logout(self) -> bool:
        """
        Logout current user.
        
        Returns:
            True if logout successful
        """
        if self._current_context is None:
            return False
        
        try:
            self.auth_service.logout(
                self._current_context.user_id,
                self._current_context.session_token
            )
            
            SessionService._current_context = None
            logger.info("User logged out")
            return True
            
        except Exception as e:
            logger.error(f"Logout error: {e}")
            return False

    @classmethod
    def get_current_context(cls) -> Optional[AuthContext]:
        """
        Get current authentication context.
        
        Returns:
            AuthContext if user is logged in, None otherwise
        """
        return cls._current_context

    @classmethod
    def set_current_context(cls, context: Optional[AuthContext]) -> None:
        """
        Set current authentication context.
        
        Args:
            context: AuthContext to set
        """
        cls._current_context = context

    @classmethod
    def clear_current_context(cls) -> None:
        """Clear the current authenticated user context."""
        cls._current_context = None

    @classmethod
    def require_auth(cls) -> AuthContext:
        """
        Require authentication.
        
        Returns:
            Current AuthContext
            
        Raises:
            SessionNotFound: If not authenticated
        """
        context = cls.get_current_context()
        if context is None:
            raise SessionNotFound("Not authenticated")
        
        if context.is_expired():
            cls._current_context = None
            raise SessionNotFound("Session expired")
        
        return context

    @classmethod
    def is_authenticated(cls) -> bool:
        """Check if user is authenticated."""
        context = cls.get_current_context()
        if context is None:
            return False
        
        if context.is_expired():
            cls._current_context = None
            return False
        
        return True

    @classmethod
    def get_current_user_id(cls) -> Optional[UUID]:
        """Get current user ID."""
        context = cls.get_current_context()
        return context.user_id if context else None

    @classmethod
    def get_current_username(cls) -> Optional[str]:
        """Get current username."""
        context = cls.get_current_context()
        return context.username if context else None

    @classmethod
    def get_current_role(cls) -> Optional[str]:
        """Get current user role."""
        context = cls.get_current_context()
        return context.role if context else None


def get_current_context() -> Optional[AuthContext]:
    """
    Convenience function to get current context.
    
    Returns:
        Current AuthContext or None
    """
    return SessionService.get_current_context()


def require_auth() -> AuthContext:
    """
    Convenience function to require auth.
    
    Returns:
        Current AuthContext
        
    Raises:
        SessionNotFound: If not authenticated
    """
    return SessionService.require_auth()


def is_authenticated() -> bool:
    """
    Convenience function to check auth.
    
    Returns:
        True if authenticated
    """
    return SessionService.is_authenticated()
