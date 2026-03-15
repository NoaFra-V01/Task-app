"""Unit tests for app/auth/crud.py."""
from sqlalchemy.orm import Session

from app.auth import crud
from app.auth.schemas import UserRegister


# --- create_user ---

def test_create_user_returns_user_with_id(db: Session):
    user = crud.create_user(db, UserRegister(username="alice", password="password123"))
    assert user.id is not None
    assert user.username == "alice"
    assert user.hashed_password != "password123"


def test_create_user_hashes_password(db: Session):
    user = crud.create_user(db, UserRegister(username="bob", password="mypassword"))
    assert user.hashed_password != "mypassword"
    assert len(user.hashed_password) > 20


# --- get_user_by_username ---

def test_get_user_by_username_existing(db: Session):
    crud.create_user(db, UserRegister(username="charlie", password="password123"))
    user = crud.get_user_by_username(db, "charlie")
    assert user is not None
    assert user.username == "charlie"


def test_get_user_by_username_not_found(db: Session):
    result = crud.get_user_by_username(db, "nonexistent")
    assert result is None


# --- get_user_by_id ---

def test_get_user_by_id_existing(db: Session):
    created = crud.create_user(db, UserRegister(username="dave", password="password123"))
    user = crud.get_user_by_id(db, created.id)
    assert user is not None
    assert user.id == created.id
    assert user.username == "dave"


def test_get_user_by_id_not_found(db: Session):
    result = crud.get_user_by_id(db, 99999)
    assert result is None


# --- authenticate_user ---

def test_authenticate_user_success(db: Session):
    crud.create_user(db, UserRegister(username="eve", password="correctpass"))
    user = crud.authenticate_user(db, "eve", "correctpass")
    assert user is not None
    assert user.username == "eve"


def test_authenticate_user_wrong_password(db: Session):
    crud.create_user(db, UserRegister(username="frank", password="rightpass"))
    result = crud.authenticate_user(db, "frank", "wrongpass")
    assert result is None


def test_authenticate_user_nonexistent(db: Session):
    result = crud.authenticate_user(db, "nobody", "anypassword")
    assert result is None
