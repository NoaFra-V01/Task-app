"""Unit tests for the CRUD layer (uses real SQLite in-memory DB)."""
from datetime import date

from sqlalchemy.orm import Session

from app import crud
from app.auth.crud import create_user
from app.auth.schemas import UserRegister
from app.models import TaskPriority, TaskStatus
from app.schemas import TaskCreate, TaskUpdate


def _make_user(db: Session, username: str = "user1", password: str = "password123"):
    return create_user(db, UserRegister(username=username, password=password))


def _make(title: str = "My Task", status: TaskStatus = TaskStatus.pending) -> TaskCreate:
    return TaskCreate(title=title, description="desc", status=status)


# --- create_task ---

def test_create_task_returns_task_with_id(db: Session):
    user = _make_user(db)
    task = crud.create_task(db, user.id, _make())
    assert task.id is not None
    assert task.title == "My Task"
    assert task.status == TaskStatus.pending
    assert task.user_id == user.id
    assert task.priority == TaskPriority.medium
    assert task.due_date is None


def test_create_task_increments_id(db: Session):
    user = _make_user(db)
    t1 = crud.create_task(db, user.id, _make("T1"))
    t2 = crud.create_task(db, user.id, _make("T2"))
    assert t2.id > t1.id


def test_create_task_default_status(db: Session):
    user = _make_user(db)
    task = crud.create_task(db, user.id, TaskCreate(title="T"))
    assert task.status == TaskStatus.pending


def test_create_task_no_description(db: Session):
    user = _make_user(db)
    task = crud.create_task(db, user.id, TaskCreate(title="T"))
    assert task.description is None


def test_create_task_default_priority(db: Session):
    user = _make_user(db)
    task = crud.create_task(db, user.id, TaskCreate(title="Default Priority"))
    assert task.priority == TaskPriority.medium


def test_create_task_high_priority(db: Session):
    user = _make_user(db)
    task = crud.create_task(db, user.id, TaskCreate(title="High Priority Task", priority=TaskPriority.high))
    assert task.priority == TaskPriority.high


def test_create_task_low_priority(db: Session):
    user = _make_user(db)
    task = crud.create_task(db, user.id, TaskCreate(title="Low Priority Task", priority=TaskPriority.low))
    assert task.priority == TaskPriority.low


def test_create_task_with_due_date(db: Session):
    user = _make_user(db)
    due = date(2026, 12, 31)
    task = crud.create_task(db, user.id, TaskCreate(title="Task with due date", due_date=due))
    assert task.due_date == due


# --- get_task ---

def test_get_task_existing(db: Session):
    user = _make_user(db)
    created = crud.create_task(db, user.id, _make())
    fetched = crud.get_task(db, user.id, created.id)
    assert fetched is not None
    assert fetched.id == created.id


def test_get_task_not_found(db: Session):
    user = _make_user(db)
    assert crud.get_task(db, user.id, 999) is None


def test_get_task_wrong_user(db: Session):
    user1 = _make_user(db, "user_one")
    user2 = _make_user(db, "user_two")
    task = crud.create_task(db, user1.id, _make())
    assert crud.get_task(db, user2.id, task.id) is None


# --- get_all_tasks ---

def test_get_all_tasks_empty(db: Session):
    user = _make_user(db)
    assert crud.get_all_tasks(db, user.id) == []


def test_get_all_tasks_returns_all(db: Session):
    user = _make_user(db)
    crud.create_task(db, user.id, _make("T1"))
    crud.create_task(db, user.id, _make("T2"))
    assert len(crud.get_all_tasks(db, user.id)) == 2


def test_get_all_tasks_filter_by_status(db: Session):
    user = _make_user(db)
    crud.create_task(db, user.id, _make("T1", TaskStatus.pending))
    crud.create_task(db, user.id, _make("T2", TaskStatus.done))
    result = crud.get_all_tasks(db, user.id, status=TaskStatus.pending)
    assert len(result) == 1
    assert result[0].title == "T1"


def test_get_all_tasks_skip_and_limit(db: Session):
    user = _make_user(db)
    for i in range(5):
        crud.create_task(db, user.id, _make(f"T{i}"))
    result = crud.get_all_tasks(db, user.id, skip=2, limit=2)
    assert len(result) == 2


def test_get_all_tasks_filter_status_no_match(db: Session):
    user = _make_user(db)
    crud.create_task(db, user.id, _make("T1", TaskStatus.pending))
    result = crud.get_all_tasks(db, user.id, status=TaskStatus.done)
    assert result == []


def test_get_all_tasks_isolation_between_users(db: Session):
    user1 = _make_user(db, "user_one")
    user2 = _make_user(db, "user_two")
    crud.create_task(db, user1.id, _make("T1"))
    crud.create_task(db, user1.id, _make("T2"))
    assert crud.get_all_tasks(db, user2.id) == []


# --- update_task ---

def test_update_task_title(db: Session):
    user = _make_user(db)
    task = crud.create_task(db, user.id, _make())
    updated = crud.update_task(db, user.id, task.id, TaskUpdate(title="New Title"))
    assert updated is not None
    assert updated.title == "New Title"


def test_update_task_status(db: Session):
    user = _make_user(db)
    task = crud.create_task(db, user.id, _make())
    updated = crud.update_task(db, user.id, task.id, TaskUpdate(status=TaskStatus.done))
    assert updated.status == TaskStatus.done


def test_update_task_description(db: Session):
    user = _make_user(db)
    task = crud.create_task(db, user.id, _make())
    updated = crud.update_task(db, user.id, task.id, TaskUpdate(description="Updated desc"))
    assert updated.description == "Updated desc"


def test_update_task_partial_no_change(db: Session):
    user = _make_user(db)
    task = crud.create_task(db, user.id, _make("Original"))
    updated = crud.update_task(db, user.id, task.id, TaskUpdate())
    assert updated.title == "Original"


def test_update_task_not_found(db: Session):
    user = _make_user(db)
    result = crud.update_task(db, user.id, 999, TaskUpdate(title="X"))
    assert result is None


def test_update_task_wrong_user(db: Session):
    user1 = _make_user(db, "user_one")
    user2 = _make_user(db, "user_two")
    task = crud.create_task(db, user1.id, _make())
    result = crud.update_task(db, user2.id, task.id, TaskUpdate(title="Hacked"))
    assert result is None


def test_update_task_priority(db: Session):
    user = _make_user(db)
    task = crud.create_task(db, user.id, TaskCreate(title="Task", priority=TaskPriority.low))
    updated = crud.update_task(db, user.id, task.id, TaskUpdate(priority=TaskPriority.high))
    assert updated is not None
    assert updated.priority == TaskPriority.high


def test_update_task_due_date(db: Session):
    user = _make_user(db)
    task = crud.create_task(db, user.id, TaskCreate(title="Task"))
    due = date(2026, 6, 15)
    updated = crud.update_task(db, user.id, task.id, TaskUpdate(due_date=due))
    assert updated is not None
    assert updated.due_date == due


# --- delete_task ---

def test_delete_task_existing(db: Session):
    user = _make_user(db)
    task = crud.create_task(db, user.id, _make())
    assert crud.delete_task(db, user.id, task.id) is True
    assert crud.get_task(db, user.id, task.id) is None


def test_delete_task_not_found(db: Session):
    user = _make_user(db)
    assert crud.delete_task(db, user.id, 999) is False


def test_delete_task_reduces_count(db: Session):
    user = _make_user(db)
    t1 = crud.create_task(db, user.id, _make("T1"))
    crud.create_task(db, user.id, _make("T2"))
    crud.delete_task(db, user.id, t1.id)
    assert len(crud.get_all_tasks(db, user.id)) == 1


def test_delete_task_wrong_user(db: Session):
    user1 = _make_user(db, "user_one")
    user2 = _make_user(db, "user_two")
    task = crud.create_task(db, user1.id, _make())
    assert crud.delete_task(db, user2.id, task.id) is False
