"""
Security utilities for passcode validation and JWT tokens.

Provides passcode validation and JWT token management.
"""

import secrets
import string
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import jwt
import bcrypt

from config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


class PasscodeValidator:
    """Passcode validation utilities."""

    HASH_PREFIXES = ("$2a$", "$2b$", "$2y$")

    @staticmethod
    def generate_passcode(length: int = 6) -> str:
        """
        Generate a random 6-character alphanumeric passcode.
        Format: mix of letters (A-Z) and digits (0-9)
        Example: 1A5G34
        
        Args:
            length: Length of passcode (default: 6)
            
        Returns:
            Random alphanumeric passcode in uppercase
        """
        chars = string.ascii_uppercase + string.digits
        return ''.join(secrets.choice(chars) for _ in range(length))

    @staticmethod
    def verify_passcode(passcode: str, stored_passcode: str) -> bool:
        """
        Verify a passcode against stored passcode.
        
        Args:
            passcode: Plain text passcode to verify
            stored_passcode: Stored bcrypt hash or legacy plaintext passcode
            
        Returns:
            True if passcode matches, False otherwise
        """
        try:
            if not passcode or not stored_passcode:
                return False
            if stored_passcode.startswith(PasscodeValidator.HASH_PREFIXES):
                return bcrypt.checkpw(
                    passcode.upper().strip().encode("utf-8"),
                    stored_passcode.encode("utf-8"),
                )
            return secrets.compare_digest(
                passcode.upper().strip(), stored_passcode.upper().strip()
            )
        except Exception as e:
            logger.error(f"Passcode verification error: {e}")
            return False

    @staticmethod
    def is_valid_passcode_format(passcode: str) -> bool:
        """
        Validate passcode format: 6 alphanumeric characters.
        
        Args:
            passcode: Passcode to validate
            
        Returns:
            True if valid format, False otherwise
        """
        if not passcode or len(passcode) != 6:
            return False
        return all(c in string.ascii_letters + string.digits for c in passcode)

    @staticmethod
    def hash_passcode(passcode: str) -> str:
        """Hash a validated passcode for persistence."""
        if not PasscodeValidator.is_valid_passcode_format(passcode):
            raise ValueError("Passcode must be exactly 6 alphanumeric characters")
        return bcrypt.hashpw(
            passcode.upper().strip().encode("utf-8"),
            bcrypt.gensalt(rounds=settings.password_hash_rounds),
        ).decode("utf-8")

    @staticmethod
    def is_hashed(stored_passcode: str) -> bool:
        """Return whether a stored passcode is already bcrypt-hashed."""
        return bool(stored_passcode) and stored_passcode.startswith(
            PasscodeValidator.HASH_PREFIXES
        )


class TokenManager:
    """JWT token management."""

    @staticmethod
    def create_token(
        user_id: str,
        username: str,
        role: str,
        expires_in_minutes: Optional[int] = None
    ) -> str:
        """
        Create a JWT token.
        
        Args:
            user_id: User ID
            username: Username
            role: User role
            expires_in_minutes: Token expiration time
            
        Returns:
            JWT token string
        """
        if expires_in_minutes is None:
            expires_in_minutes = settings.session_timeout_minutes
        
        payload = {
            "user_id": str(user_id),
            "username": username,
            "role": role,
            "exp": datetime.utcnow() + timedelta(minutes=expires_in_minutes),
            "iat": datetime.utcnow(),
        }
        
        try:
            token = jwt.encode(
                payload,
                settings.secret_key,
                algorithm="HS256"
            )
            return token
        except Exception as e:
            logger.error(f"Token creation error: {e}")
            raise

    @staticmethod
    def verify_token(token: str) -> Optional[Dict[str, Any]]:
        """
        Verify a JWT token.
        
        Args:
            token: JWT token to verify
            
        Returns:
            Token payload if valid, None if invalid
        """
        try:
            payload = jwt.decode(
                token,
                settings.secret_key,
                algorithms=["HS256"]
            )
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("Token has expired")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {e}")
            return None

    @staticmethod
    def create_session_token() -> str:
        """
        Create a random session token.
        
        Returns:
            Random session token
        """
        return secrets.token_urlsafe(32)


class SessionManager:
    """Session management."""

    # In-memory session store (should use database in production)
    _sessions: Dict[str, Dict[str, Any]] = {}

    @classmethod
    def create_session(
        cls,
        user_id: str,
        username: str,
        role: str,
        ip_address: str = ""
    ) -> str:
        """
        Create a new session.
        
        Args:
            user_id: User ID
            username: Username
            role: User role
            ip_address: IP address
            
        Returns:
            Session token
        """
        session_token = SessionManager.create_session_token()
        
        cls._sessions[session_token] = {
            "user_id": user_id,
            "username": username,
            "role": role,
            "ip_address": ip_address,
            "created_at": datetime.utcnow(),
            "last_activity": datetime.utcnow(),
        }
        
        logger.info(f"Session created for user {username}")
        return session_token

    @classmethod
    def get_session(cls, session_token: str) -> Optional[Dict[str, Any]]:
        """
        Get session data.
        
        Args:
            session_token: Session token
            
        Returns:
            Session data if valid, None if invalid or expired
        """
        if session_token not in cls._sessions:
            return None
        
        session = cls._sessions[session_token]
        
        # Check timeout
        time_since_activity = (
            datetime.utcnow() - session["last_activity"]
        ).total_seconds()
        
        if time_since_activity > (settings.session_timeout_minutes * 60):
            cls.destroy_session(session_token)
            logger.warning(f"Session expired: {session_token}")
            return None
        
        # Update last activity
        session["last_activity"] = datetime.utcnow()
        return session

    @classmethod
    def destroy_session(cls, session_token: str) -> bool:
        """
        Destroy a session.
        
        Args:
            session_token: Session token to destroy
            
        Returns:
            True if session was destroyed, False if not found
        """
        if session_token in cls._sessions:
            del cls._sessions[session_token]
            logger.info(f"Session destroyed: {session_token}")
            return True
        return False

    @classmethod
    def destroy_user_sessions(cls, user_id: str) -> int:
        """
        Destroy all sessions for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            Number of sessions destroyed
        """
        sessions_to_destroy = [
            token for token, data in cls._sessions.items()
            if data["user_id"] == user_id
        ]
        
        for token in sessions_to_destroy:
            cls.destroy_session(token)
        
        logger.info(f"Destroyed {len(sessions_to_destroy)} sessions for user {user_id}")
        return len(sessions_to_destroy)

    @classmethod
    def clear_expired_sessions(cls) -> int:
        """
        Clear all expired sessions.
        
        Returns:
            Number of sessions cleared
        """
        expired = []
        
        for token, session in cls._sessions.items():
            time_since_activity = (
                datetime.utcnow() - session["last_activity"]
            ).total_seconds()
            
            if time_since_activity > (settings.session_timeout_minutes * 60):
                expired.append(token)
        
        for token in expired:
            cls.destroy_session(token)
        
        return len(expired)
