"""
Service decorators for authorization and logging.

Provides decorators for permission checks, audit logging, and error handling.
"""

import functools
from typing import Callable, Any
from sqlalchemy.orm import Session

from app.core.logger import get_logger
from app.core.exceptions import PermissionDenied, SessionNotFound
from app.services.session_service import SessionService

logger = get_logger(__name__)


def require_permission(*permissions: str) -> Callable:
    """
    Decorator to require specific permission(s).
    
    Usage:
        @require_permission('create_sale', 'view_reports')
        def my_function():
            pass
    
    Args:
        *permissions: Permission action(s) required
        
    Returns:
        Decorated function
        
    Raises:
        SessionNotFound: If user not authenticated
        PermissionDenied: If user lacks required permission
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            # Require authentication
            context = SessionService.require_auth()
            
            # Check at least one permission matches
            has_permission = any(
                context.has_permission(p) for p in permissions
            )
            
            if not has_permission:
                logger.warning(
                    f"Permission denied for {context.username}: "
                    f"requires {permissions}"
                )
                raise PermissionDenied(context.user_id, permissions[0])
            
            logger.debug(
                f"Permission granted for {context.username}: {permissions}"
            )
            
            return func(*args, **kwargs)
        
        return wrapper
    
    return decorator


def require_role(*roles: str) -> Callable:
    """
    Decorator to require specific role(s).
    
    Usage:
        @require_role('Owner', 'Manager')
        def my_function():
            pass
    
    Args:
        *roles: Role name(s) required
        
    Returns:
        Decorated function
        
    Raises:
        SessionNotFound: If user not authenticated
        PermissionDenied: If user has wrong role
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            # Require authentication
            context = SessionService.require_auth()
            
            # Check role
            if context.role not in roles:
                logger.warning(
                    f"Role access denied for {context.username}: "
                    f"requires {roles}, has {context.role}"
                )
                raise PermissionDenied(context.user_id, f"role:{context.role}")
            
            logger.debug(
                f"Role access granted for {context.username}: {context.role}"
            )
            
            return func(*args, **kwargs)
        
        return wrapper
    
    return decorator


def audit_log(action: str, entity_type: str) -> Callable:
    """
    Decorator to automatically audit log an operation.
    
    Usage:
        @audit_log('create_sale', 'Sale')
        def create_sale(data):
            pass
    
    Args:
        action: Action name for audit log
        entity_type: Entity type for audit log
        
    Returns:
        Decorated function
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            context = SessionService.get_current_context()
            user_id = context.user_id if context else None
            
            try:
                result = func(*args, **kwargs)
                logger.info(f"Audit: {action} on {entity_type} by {user_id}")
                return result
                
            except Exception as e:
                logger.error(
                    f"Audit: {action} on {entity_type} by {user_id} - {e}"
                )
                raise
        
        return wrapper
    
    return decorator


def handle_errors(func: Callable) -> Callable:
    """
    Decorator to handle and log errors consistently.
    
    Usage:
        @handle_errors
        def my_function():
            pass
    
    Returns:
        Decorated function
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        try:
            return func(*args, **kwargs)
            
        except (SessionNotFound, PermissionDenied):
            raise
            
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {e}", exc_info=True)
            raise
    
    return wrapper


def with_session(func: Callable) -> Callable:
    """
    Decorator to automatically handle session lifecycle.
    
    Usage:
        @with_session
        def my_function(session):
            # session is automatically provided
            pass
    
    Returns:
        Decorated function
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        from app.database.connection import get_session
        
        session = get_session()
        try:
            return func(*args, session=session, **kwargs)
        finally:
            session.close()
    
    return wrapper


def requires_auth(func: Callable) -> Callable:
    """
    Decorator to require authentication for a function.
    
    Usage:
        @requires_auth
        def my_function():
            # context = SessionService.get_current_context()
            pass
    
    Returns:
        Decorated function
        
    Raises:
        SessionNotFound: If user not authenticated
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        context = SessionService.require_auth()
        logger.debug(f"Auth required for: {context.username}")
        return func(*args, **kwargs)
    
    return wrapper
