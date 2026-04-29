You are a senior software engineer.
Implement the following microservice.

Stack: Python (FastAPI + SQLAlchemy + PostgreSQL)

Functionality:
As a user who forgot my password, I want to request a reset link by email and choose a new password so that I can regain access without contacting support.

Acceptance criteria:
- POST /password/forgot {email} â†’ 202 (always; no enumeration in response)
- POST /password/reset {token, new_password} â†’ 204 on success
- Reset tokens are single-use, expire â‰¤ 30 min, bound to user-id
- Tokens are stored hashed (HMAC-SHA-256 with server pepper); raw token never persisted
- New password must pass the same Argon2id policy as M01

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```