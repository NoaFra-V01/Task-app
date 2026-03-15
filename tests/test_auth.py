"""Integration tests for /auth endpoints."""
from fastapi.testclient import TestClient


# --- POST /auth/register ---

def test_register_success(client: TestClient):
    r = client.post("/auth/register", json={"username": "newuser", "password": "securepass"})
    assert r.status_code == 201
    body = r.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"
    assert body["user"]["username"] == "newuser"
    assert "id" in body["user"]


def test_register_duplicate_username(client: TestClient):
    client.post("/auth/register", json={"username": "dupuser", "password": "password123"})
    r = client.post("/auth/register", json={"username": "dupuser", "password": "password456"})
    assert r.status_code == 409
    assert r.json()["detail"] == "Username already registered"


def test_register_username_too_short(client: TestClient):
    r = client.post("/auth/register", json={"username": "ab", "password": "password123"})
    assert r.status_code == 422


def test_register_password_too_short(client: TestClient):
    r = client.post("/auth/register", json={"username": "validuser", "password": "short"})
    assert r.status_code == 422


def test_register_missing_username(client: TestClient):
    r = client.post("/auth/register", json={"password": "password123"})
    assert r.status_code == 422


def test_register_missing_password(client: TestClient):
    r = client.post("/auth/register", json={"username": "validuser"})
    assert r.status_code == 422


# --- POST /auth/login ---

def test_login_success(client: TestClient):
    client.post("/auth/register", json={"username": "loginuser", "password": "mypassword"})
    r = client.post("/auth/login", json={"username": "loginuser", "password": "mypassword"})
    assert r.status_code == 200
    body = r.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"
    assert body["user"]["username"] == "loginuser"


def test_login_wrong_password(client: TestClient):
    client.post("/auth/register", json={"username": "wrongpassuser", "password": "correctpass"})
    r = client.post("/auth/login", json={"username": "wrongpassuser", "password": "wrongpass"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Invalid username or password"


def test_login_nonexistent_user(client: TestClient):
    r = client.post("/auth/login", json={"username": "nobody", "password": "password123"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Invalid username or password"
