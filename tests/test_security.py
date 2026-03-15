"""Unit tests for app/auth/security.py."""
from datetime import timedelta

from app.auth.security import (
    TokenData,
    create_access_token,
    hash_password,
    verify_password,
    verify_token,
)


# --- hash_password ---

def test_hash_password_returns_different_value():
    hashed = hash_password("mysecret")
    assert hashed != "mysecret"


def test_hash_password_returns_string():
    hashed = hash_password("mysecret")
    assert isinstance(hashed, str)
    assert len(hashed) > 0


# --- verify_password ---

def test_verify_password_valid():
    hashed = hash_password("mypassword")
    assert verify_password("mypassword", hashed) is True


def test_verify_password_invalid():
    hashed = hash_password("mypassword")
    assert verify_password("wrongpassword", hashed) is False


# --- create_access_token ---

def test_create_access_token_returns_string():
    token = create_access_token(user_id=1, username="testuser")
    assert isinstance(token, str)
    assert len(token) > 0


def test_create_access_token_with_custom_expires():
    token = create_access_token(user_id=1, username="testuser", expires_delta=timedelta(hours=1))
    assert isinstance(token, str)
    assert len(token) > 0


# --- verify_token ---

def test_verify_token_valid():
    token = create_access_token(user_id=42, username="alice")
    result = verify_token(token)
    assert result is not None
    assert isinstance(result, TokenData)
    assert result.user_id == 42
    assert result.username == "alice"


def test_verify_token_invalid():
    result = verify_token("this.is.not.a.valid.token")
    assert result is None


def test_verify_token_expired():
    token = create_access_token(user_id=1, username="bob", expires_delta=timedelta(seconds=-1))
    result = verify_token(token)
    assert result is None


def test_verify_token_incomplete_payload():
    # Manually forge a token with missing user_id and username fields
    from jose import jwt
    from app.auth.security import SECRET_KEY, ALGORITHM
    from datetime import datetime, timezone

    payload = {"exp": datetime.now(timezone.utc) + timedelta(minutes=30)}
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    result = verify_token(token)
    assert result is None


def test_verify_token_missing_username():
    from jose import jwt
    from app.auth.security import SECRET_KEY, ALGORITHM
    from datetime import datetime, timezone

    payload = {"user_id": 1, "exp": datetime.now(timezone.utc) + timedelta(minutes=30)}
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    result = verify_token(token)
    assert result is None
