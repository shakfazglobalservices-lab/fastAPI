"""Phase 8 security regression checks."""

from datetime import datetime, timedelta
from uuid import uuid4

import pytest

from app.core.security import PasscodeValidator, TokenManager
from app.services.auth_service import AuthContext
from app.core.exceptions import PermissionDenied


def test_passcodes_are_hashed_and_wrong_values_are_rejected():
    hashed = PasscodeValidator.hash_passcode("Ab12CD")

    assert PasscodeValidator.is_hashed(hashed)
    assert PasscodeValidator.verify_passcode("Ab12CD", hashed)
    assert not PasscodeValidator.verify_passcode("wrong1", hashed)


def test_passcode_format_rejects_invalid_values():
    assert PasscodeValidator.is_valid_passcode_format("Ab12CD")
    assert not PasscodeValidator.is_valid_passcode_format("short")
    assert not PasscodeValidator.is_valid_passcode_format("12345!")


def test_expired_tokens_are_rejected():
    token = TokenManager.create_token(
        "user-1", "cashier", "Salesperson", expires_in_minutes=-1
    )

    assert TokenManager.verify_token(token) is None


def test_auth_context_enforces_permissions():
    context = AuthContext(
        user_id=uuid4(),
        username="cashier",
        full_name="Cashier",
        role="Salesperson",
        role_id=uuid4(),
        permissions=["sales.create"],
        session_token="session",
        expires_at=datetime.utcnow() + timedelta(hours=1),
    )

    assert context.has_permission("sales.create")
    assert not context.has_permission("users.create")
    with pytest.raises(PermissionDenied):
        context.require_permission("users.create")
