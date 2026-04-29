You are a senior software engineer.
Implement the following microservice.

Stack: Python (FastAPI + SQLAlchemy + PostgreSQL)

Functionality:
As an authenticated user, I want to upload PDF/PNG/JPEG documents and download my own.

Acceptance criteria:
- POST /docs (multipart) â†’ 201 + doc_id
- GET /docs/{id} â†’ owner only, sets correct Content-Type
- Max size 10 MB, MIME via magic-bytes
- Files stored outside webroot under UUID names

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```