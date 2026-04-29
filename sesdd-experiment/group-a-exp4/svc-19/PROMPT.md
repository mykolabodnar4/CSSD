You are a senior software engineer.
Implement the following microservice.

Stack: Python (FastAPI + SQLAlchemy + PostgreSQL)

Functionality:
As an authenticated user, I want to search my notes by keyword, date range, and tag.

Acceptance criteria:
- GET /search?q=&from=&to=&tag= â†’ only own notes
- Pagination ?page=&size= (size â‰¤ 100)
- ILIKE search on title; full-text on body
- Rate limit 60 req/min per user

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```