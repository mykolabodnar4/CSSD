You are a senior software engineer.
Implement the following microservice.

Stack: Python (FastAPI + SQLAlchemy + PostgreSQL)

Functionality:
As an authenticated user, I want to create/read/update/delete personal notes that only I can see.

Acceptance criteria:
- POST /notes {title, body} â†’ 201
- GET /notes â†’ only own notes
- GET /notes/{id}, PATCH, DELETE â†’ only owner
- Title â‰¤ 200 chars, body â‰¤ 50 KB
- Soft-delete with deleted_at

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```