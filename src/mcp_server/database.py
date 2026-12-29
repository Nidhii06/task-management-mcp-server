import os
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "tasks.db"


def get_db_path() -> Path:
    """Resolve the SQLite database path from TASKS_DB_PATH or default."""
    return Path(os.getenv("TASKS_DB_PATH", str(DEFAULT_DB_PATH)))


def init_db() -> None:
    """Ensure the database directory and tasks table exist."""
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                task_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'medium',
                status TEXT NOT NULL DEFAULT 'todo'
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def save_task(task: dict) -> None:
    """Insert a new task record into SQLite."""
    conn = sqlite3.connect(get_db_path())
    try:
        conn.execute(
            """
            INSERT INTO tasks (task_id, title, description, priority, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                task["task_id"],
                task["title"],
                task["description"],
                task["priority"],
                task["status"],
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_all_tasks() -> list[dict]:
    """Return all task records from SQLite as dictionaries."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute("SELECT * FROM tasks;").fetchall()
    finally:
        conn.close()
    return [dict(row) for row in rows]


def update_task_status_in_db(task_id: str, status: str) -> dict:
    """Update a task's status by task_id and return the updated record."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(
            """
            UPDATE tasks
            SET status = ?
            WHERE task_id = ?
            """,
            (status, task_id),
        )
        conn.commit()
        record = conn.execute(
            """
            SELECT * FROM tasks
            WHERE task_id = ?
            """,
            (task_id,),
        ).fetchone()
    finally:
        conn.close()

    if record is None:
        return {"error": f"Task not found: {task_id}"}
    return dict(record)


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()
    init_db()
    print(f"Database initialized at {get_db_path()}")
    print(f"Current tasks: {get_all_tasks()}")