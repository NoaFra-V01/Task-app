"""Integration tests for the /tasks HTTP endpoints."""
from fastapi.testclient import TestClient

from app.auth.security import create_access_token


# --- UI ---

def test_serve_ui(client: TestClient):
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]


# --- Health ---

def test_health(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


# --- Auth required ---

def test_create_task_no_token(client: TestClient):
    r = client.post("/tasks/", json={"title": "T"})
    assert r.status_code in (401, 403)


def test_list_tasks_no_token(client: TestClient):
    r = client.get("/tasks/")
    assert r.status_code in (401, 403)


def test_get_task_no_token(client: TestClient):
    r = client.get("/tasks/1")
    assert r.status_code in (401, 403)


def test_update_task_no_token(client: TestClient):
    r = client.put("/tasks/1", json={"title": "X"})
    assert r.status_code in (401, 403)


def test_delete_task_no_token(client: TestClient):
    r = client.delete("/tasks/1")
    assert r.status_code in (401, 403)


def test_create_task_invalid_token(client: TestClient):
    r = client.post("/tasks/", json={"title": "T"}, headers={"Authorization": "Bearer invalid.token.here"})
    assert r.status_code == 401


def test_list_tasks_invalid_token(client: TestClient):
    r = client.get("/tasks/", headers={"Authorization": "Bearer bad_token"})
    assert r.status_code == 401


def test_token_valid_but_user_deleted(client: TestClient):
    # Create a token for a non-existent user_id
    token = create_access_token(user_id=99999, username="ghost")
    r = client.get("/tasks/", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


# --- POST /tasks ---

def test_create_task_minimal(client: TestClient, auth_headers):
    r = client.post("/tasks/", json={"title": "Buy milk"}, headers=auth_headers)
    assert r.status_code == 201
    body = r.json()
    assert body["title"] == "Buy milk"
    assert body["status"] == "pending"
    assert body["description"] is None
    assert body["priority"] == "medium"
    assert body["due_date"] is None


def test_create_task_full(client: TestClient, auth_headers):
    r = client.post("/tasks/", json={
        "title": "Write tests",
        "description": "100% coverage",
        "status": "in_progress",
        "priority": "high",
        "due_date": "2026-12-31",
    }, headers=auth_headers)
    assert r.status_code == 201
    body = r.json()
    assert body["title"] == "Write tests"
    assert body["description"] == "100% coverage"
    assert body["status"] == "in_progress"
    assert body["priority"] == "high"
    assert body["due_date"] == "2026-12-31"


def test_create_task_invalid_empty_title(client: TestClient, auth_headers):
    r = client.post("/tasks/", json={"title": ""}, headers=auth_headers)
    assert r.status_code == 422


def test_create_task_invalid_status(client: TestClient, auth_headers):
    r = client.post("/tasks/", json={"title": "T", "status": "unknown"}, headers=auth_headers)
    assert r.status_code == 422


def test_create_task_missing_title(client: TestClient, auth_headers):
    r = client.post("/tasks/", json={"description": "No title"}, headers=auth_headers)
    assert r.status_code == 422


def test_create_task_invalid_priority(client: TestClient, auth_headers):
    r = client.post("/tasks/", json={"title": "T", "priority": "invalid"}, headers=auth_headers)
    assert r.status_code == 422


def test_create_task_invalid_due_date(client: TestClient, auth_headers):
    r = client.post("/tasks/", json={"title": "T", "due_date": "not-a-date"}, headers=auth_headers)
    assert r.status_code == 422


def test_create_task_with_priority_high(client: TestClient, auth_headers):
    r = client.post("/tasks/", json={"title": "Urgent Task", "priority": "high"}, headers=auth_headers)
    assert r.status_code == 201
    body = r.json()
    assert body["priority"] == "high"
    assert body["title"] == "Urgent Task"


# --- GET /tasks ---

def test_list_tasks_empty(client: TestClient, auth_headers):
    r = client.get("/tasks/", headers=auth_headers)
    assert r.status_code == 200
    assert r.json() == []


def test_list_tasks_returns_all(client: TestClient, auth_headers):
    client.post("/tasks/", json={"title": "T1"}, headers=auth_headers)
    client.post("/tasks/", json={"title": "T2"}, headers=auth_headers)
    r = client.get("/tasks/", headers=auth_headers)
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_list_tasks_filter_by_status(client: TestClient, auth_headers):
    client.post("/tasks/", json={"title": "T1", "status": "pending"}, headers=auth_headers)
    client.post("/tasks/", json={"title": "T2", "status": "done"}, headers=auth_headers)
    r = client.get("/tasks/?status=done", headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 1
    assert data[0]["title"] == "T2"


def test_list_tasks_skip_and_limit(client: TestClient, auth_headers):
    for i in range(5):
        client.post("/tasks/", json={"title": f"T{i}"}, headers=auth_headers)
    r = client.get("/tasks/?skip=1&limit=2", headers=auth_headers)
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_list_tasks_invalid_skip(client: TestClient, auth_headers):
    r = client.get("/tasks/?skip=-1", headers=auth_headers)
    assert r.status_code == 422


def test_list_tasks_invalid_limit(client: TestClient, auth_headers):
    r = client.get("/tasks/?limit=0", headers=auth_headers)
    assert r.status_code == 422


def test_list_tasks_invalid_status(client: TestClient, auth_headers):
    r = client.get("/tasks/?status=invalid", headers=auth_headers)
    assert r.status_code == 422


def test_list_tasks_isolation(client: TestClient, auth_headers, second_auth_headers):
    client.post("/tasks/", json={"title": "User1 task"}, headers=auth_headers)
    r = client.get("/tasks/", headers=second_auth_headers)
    assert r.json() == []


# --- GET /tasks/{id} ---

def test_get_task_existing(client: TestClient, auth_headers):
    created = client.post("/tasks/", json={"title": "Hello"}, headers=auth_headers).json()
    r = client.get(f"/tasks/{created['id']}", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["title"] == "Hello"


def test_get_task_not_found(client: TestClient, auth_headers):
    r = client.get("/tasks/999", headers=auth_headers)
    assert r.status_code == 404
    assert r.json()["detail"] == "Task not found"


def test_get_task_wrong_user(client: TestClient, auth_headers, second_auth_headers):
    created = client.post("/tasks/", json={"title": "Private"}, headers=auth_headers).json()
    r = client.get(f"/tasks/{created['id']}", headers=second_auth_headers)
    assert r.status_code == 404


# --- PUT /tasks/{id} ---

def test_update_task_title(client: TestClient, auth_headers):
    created = client.post("/tasks/", json={"title": "Old"}, headers=auth_headers).json()
    r = client.put(f"/tasks/{created['id']}", json={"title": "New"}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["title"] == "New"


def test_update_task_status(client: TestClient, auth_headers):
    created = client.post("/tasks/", json={"title": "T"}, headers=auth_headers).json()
    r = client.put(f"/tasks/{created['id']}", json={"status": "done"}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["status"] == "done"


def test_update_task_description(client: TestClient, auth_headers):
    created = client.post("/tasks/", json={"title": "T"}, headers=auth_headers).json()
    r = client.put(f"/tasks/{created['id']}", json={"description": "New desc"}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["description"] == "New desc"


def test_update_task_not_found(client: TestClient, auth_headers):
    r = client.put("/tasks/999", json={"title": "X"}, headers=auth_headers)
    assert r.status_code == 404
    assert r.json()["detail"] == "Task not found"


def test_update_task_empty_payload(client: TestClient, auth_headers):
    created = client.post("/tasks/", json={"title": "Original"}, headers=auth_headers).json()
    r = client.put(f"/tasks/{created['id']}", json={}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["title"] == "Original"


def test_update_task_invalid_empty_title(client: TestClient, auth_headers):
    created = client.post("/tasks/", json={"title": "T"}, headers=auth_headers).json()
    r = client.put(f"/tasks/{created['id']}", json={"title": ""}, headers=auth_headers)
    assert r.status_code == 422


def test_update_task_wrong_user(client: TestClient, auth_headers, second_auth_headers):
    created = client.post("/tasks/", json={"title": "T"}, headers=auth_headers).json()
    r = client.put(f"/tasks/{created['id']}", json={"title": "Hacked"}, headers=second_auth_headers)
    assert r.status_code == 404


def test_update_task_priority(client: TestClient, auth_headers):
    created = client.post("/tasks/", json={"title": "Task", "priority": "low"}, headers=auth_headers).json()
    r = client.put(f"/tasks/{created['id']}", json={"priority": "high"}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["priority"] == "high"


def test_update_task_due_date(client: TestClient, auth_headers):
    created = client.post("/tasks/", json={"title": "Task"}, headers=auth_headers).json()
    r = client.put(f"/tasks/{created['id']}", json={"due_date": "2026-06-15"}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["due_date"] == "2026-06-15"


def test_update_task_clear_due_date(client: TestClient, auth_headers):
    created = client.post("/tasks/", json={"title": "Task", "due_date": "2026-12-31"}, headers=auth_headers).json()
    r = client.put(f"/tasks/{created['id']}", json={"due_date": None}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["due_date"] is None


# --- DELETE /tasks/{id} ---

def test_delete_task_existing(client: TestClient, auth_headers):
    created = client.post("/tasks/", json={"title": "To delete"}, headers=auth_headers).json()
    r = client.delete(f"/tasks/{created['id']}", headers=auth_headers)
    assert r.status_code == 204
    assert client.get(f"/tasks/{created['id']}", headers=auth_headers).status_code == 404


def test_delete_task_not_found(client: TestClient, auth_headers):
    r = client.delete("/tasks/999", headers=auth_headers)
    assert r.status_code == 404
    assert r.json()["detail"] == "Task not found"


def test_delete_task_removes_from_list(client: TestClient, auth_headers):
    created = client.post("/tasks/", json={"title": "T"}, headers=auth_headers).json()
    client.delete(f"/tasks/{created['id']}", headers=auth_headers)
    r = client.get("/tasks/", headers=auth_headers)
    assert r.json() == []


def test_delete_task_wrong_user(client: TestClient, auth_headers, second_auth_headers):
    created = client.post("/tasks/", json={"title": "T"}, headers=auth_headers).json()
    r = client.delete(f"/tasks/{created['id']}", headers=second_auth_headers)
    assert r.status_code == 404
