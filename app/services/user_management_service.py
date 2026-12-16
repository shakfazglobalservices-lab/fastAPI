"""Administrative user and salesperson management."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import RecordNotFound, ValidationError
from app.core.security import PasscodeValidator
from app.database.models.auth import Role, User
from app.services.sync_payload import queue_model


class UserManagementService:
    def __init__(self, session: Session):
        self.session = session

    def list_users(self):
        return self.session.query(User).filter(User.deleted_at.is_(None)).order_by(User.username.asc()).all()

    def create_user(self, username: str, passcode: str, role_name: str, email: str = "") -> User:
        if not username.strip() or not passcode.strip():
            raise ValidationError("Username and passcode are required")
        if len(passcode.strip()) < 6:
            raise ValidationError("Passcode must contain at least 6 characters")
        if self.session.query(User).filter(User.username == username.strip()).first():
            raise ValidationError("Username already exists")
        role = self.session.query(Role).filter(Role.name == role_name, Role.is_active.is_(True)).first()
        if role is None:
            raise RecordNotFound(f"Role not found: {role_name}")
        user = User(username=username.strip(), email=email.strip() or None, passcode=PasscodeValidator.hash_passcode(passcode.strip()), role_id=role.id, is_active=True)
        self.session.add(user)
        self.session.commit()
        queue_model(self.session, "user", user)
        self.session.commit()
        return user

    def set_active(self, user_id: UUID, active: bool) -> User:
        user = self.session.query(User).filter(User.id == user_id).first()
        if user is None:
            raise RecordNotFound(f"User not found: {user_id}")
        user.is_active = active
        self.session.commit()
        queue_model(self.session, "user", user)
        self.session.commit()
        return user
