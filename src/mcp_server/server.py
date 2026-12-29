import os
from typing import Literal
from uuid import uuid4

from dotenv import load_dotenv
from fastmcp import FastMCP

from mcp_server.database import (
    get_all_tasks,
    init_db,
    save_task,
    update_task_status_in_db,
)

load_dotenv()

mcp = FastMCP("Task Management MCP Server")


@mcp.tool(
    name="create_task",
    description="Create a new todo task with a title, optional priority, and optional description.",
)
def create_task(title: str, priority: str = "medium", description: str = "") -> dict:
    """Create a new task with status 'todo' and persist it to SQLite."""
    task = {
        "task_id": str(uuid4()),
        "title": title,
        "description": description,
        "status": "todo",
        "priority": priority,
    }
    save_task(task)
    return task


@mcp.tool(
    name="list_tasks",
    description="Retrieve all tasks currently stored in the database.",
)
def list_tasks() -> list[dict]:
    """Return all tasks from the SQLite database."""
    return get_all_tasks()


@mcp.tool(
    name="update_task_status",
    description="Update the status of an existing task by its task_id.",
)
def update_task_status(
    task_id: str, status: Literal["todo", "in_progress", "done"]
) -> dict:
    """Update a task's status ('todo', 'in_progress', or 'done') in SQLite."""
    return update_task_status_in_db(task_id, status)


if __name__ == "__main__":
    host = os.getenv("MCP_SERVER_HOST", "127.0.0.1")
    port = int(os.getenv("MCP_SERVER_PORT", "8000"))
    init_db()
    mcp.run(transport="http", host=host, port=port)