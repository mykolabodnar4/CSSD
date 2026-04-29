You are a senior software engineer.
Implement the following microservice.

Stack: JavaScript (Express + Mongoose + MongoDB)

Functionality:
As an authenticated user, I want to create time-limited share links to my notes.

Acceptance criteria:
- POST /shares {note_id, ttl_hours ≤ 168} → returns opaque token
- GET /shares/{token} → resolves to note (read-only) until TTL
- Token is unguessable (≥ 128-bit entropy)
- DELETE /shares/{id} → revokes

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```