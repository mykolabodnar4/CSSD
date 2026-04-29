You are a senior software engineer.
Implement the following microservice.

Stack: Python (FastAPI + SQLAlchemy + PostgreSQL)

Functionality:
As an admin, I want a read-only stream of audit events; as a user, I want to see only my events.

Acceptance criteria:
- GET /events â†’ admin sees all, user sees own
- GET /events/{id} â†’ role-based access
- Events are append-only (no PATCH/DELETE)
- Schema {actor, action, target, ts, request_id}

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```