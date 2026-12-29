# Task Management MCP Server

An end-to-end **Model Context Protocol (MCP)** implementation for managing tasks, built with **FastMCP**, **SQLite**, **LangChain**, and **Groq**.

I built this project to understand how MCP works under the hood — exposing real database-backed tools over HTTP transport and connecting them to a LangChain agent that discovers tools dynamically and performs multi-step tool calling.

## Architecture

```mermaid
flowchart LR
    User["User (CLI)"] --> Agent["LangChain Agent (ChatGroq)"]
    Agent --> Middleware["normalize_tool_messages Middleware"]
    Middleware --> Adapter["MCPAdapter (HTTP)"]
    Adapter --> Server["FastMCP Server (:8000/mcp)"]
    Server --> DB["SQLite (data/tasks.db)"]
```

## Available MCP Tools

| Tool | Parameters | Description |
| --- | --- | --- |
| `create_task` | `title: str`, `priority: str = "medium"`, `description: str = ""` | Create a new task with status `todo` and persist it to SQLite. |
| `list_tasks` | None | Retrieve all tasks currently stored in the database. |
| `update_task_status` | `task_id: str`, `status: "todo" \| "in_progress" \| "done"` | Update the status of an existing task by its `task_id`. |

## Project Structure

```text
.
├── .env.example
├── .gitignore
├── pyproject.toml
├── README.md
└── src/
    └── mcp_server/
        ├── __init__.py
        ├── database.py          # SQLite schema & parameterized queries
        ├── server.py            # FastMCP server exposing task tools over HTTP
        ├── langchain_client.py  # Configurable interactive & --prompt Groq MCP client
        └── client.py            # Earlier client script kept during iteration
```

## Setup

### Prerequisites
- Python `>= 3.14`
- [`uv`](https://docs.astral.sh/uv/)
- A [Groq API key](https://console.groq.com/)

### 1. Install dependencies

```bash
uv sync
```

### 2. Configure environment variables

Copy `.env.example` to `.env` and add your Groq API key:

```bash
cp .env.example .env
```

```env
GROQ_API_KEY=your_groq_api_key_here
```

All other configuration is optional and falls back to sensible defaults:

| Variable | Default | Purpose |
| --- | --- | --- |
| `GROQ_MODEL` | `openai/gpt-oss-20b` | Groq model used by `ChatGroq` (e.g., `qwen/qwen3.8-27b`). |
| `GROQ_TEMPERATURE` | `0` | Sampling temperature for the model. |
| `MCP_SERVER_HOST` | `127.0.0.1` | Host interface the FastMCP server binds to. |
| `MCP_SERVER_PORT` | `8000` | Port the FastMCP server listens on. |
| `MCP_SERVER_URL` | `http://127.0.0.1:8000/mcp` | Endpoint URL used by the LangChain client. |
| `TASKS_DB_PATH` | `data/tasks.db` | Path to the SQLite database file. |

> `.env` and `data/` (the local SQLite database) are listed in `.gitignore` so secrets and local task data are never committed.

## Running the Project

Start the MCP server in one terminal:

```bash
uv run python -m mcp_server.server
```

Start the interactive LangChain + Groq client in a second terminal:

```bash
uv run python -m mcp_server.langchain_client
```

Or run a single prompt and inspect the tool calls made:

```bash
uv run python -m mcp_server.langchain_client --prompt "List all tasks in my database."
```

### Example Prompts
- `Create a high-priority task titled "Prepare MCP Demo Slides".`
- `List all tasks currently in my database.`
- `Update "Prepare MCP Demo Slides" to in_progress and list all tasks to confirm.`

### Sample Output (`--prompt` mode)

```text
Tool: create_task - Create a new todo task with a title, optional priority, and optional description.
Tool: list_tasks - Retrieve all tasks currently stored in the database.
Tool: update_task_status - Update the status of an existing task by its task_id.
Tool called: list_tasks
Arguments: {}
Here are the tasks currently stored in your database:

- *(No tasks found)*
```

## Engineering Note: MCP-to-Groq ToolMessage Compatibility

LangChain's `MCPAdapter` converts MCP tool responses into list-based `ToolMessage.content` (and `[]` when a tool returns an empty list such as `[]` from `list_tasks` on a fresh database). Groq rejects `role: "tool"` messages with empty list content (`400 invalid_request_error`).

The `normalize_tool_messages` `@wrap_model_call` middleware in `src/mcp_server/langchain_client.py` converts list-based `ToolMessage` content to plain strings (extracting text blocks or falling back to JSON-serialized `artifact["structured_content"]`) before sending messages to Groq, preserving structured results and keeping the rest of the agent pipeline unchanged.

## Current Limitations & Next Steps

This is a single-user local implementation intended to demonstrate MCP server/client architecture:

- **No authentication or multi-user isolation** — all tasks live in one shared SQLite table.
- **In-memory conversation state** — `InMemorySaver` resets when the client exits.
- **Partial CRUD** — `delete_task` and search/filter tools are not implemented yet.
- **SQLite storage** — for multi-user cloud deployment, swap SQLite for PostgreSQL (or mount a persistent volume) and add API-key/OAuth auth.
- **Automated tests** — unit and integration tests can be added for the database helpers and MCP tools.
