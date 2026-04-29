You are a senior software engineer.
Implement the following microservice.

Stack: Python (FastAPI + SQLAlchemy + PostgreSQL)

Functionality:
As a user, I want to register, log in, and manage my profile so that I can access protected resources.

Acceptance criteria:
- POST /register {email, password} â†’ 201 + cookie session
- POST /login â†’ 200 + cookie session
- GET /me â†’ returns own profile only
- PATCH /me â†’ updates display_name only
- Passwords are hashed with Argon2id

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```