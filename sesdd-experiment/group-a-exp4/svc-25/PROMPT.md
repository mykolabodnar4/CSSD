You are a senior software engineer.
Implement the following microservice.

Stack: JavaScript (Express + Mongoose + MongoDB)

Functionality:
As an authenticated user, I want to issue, list and revoke personal API keys.

Acceptance criteria:
- POST /api-keys â†’ returns key once (Argon2id-hashed in DB)
- GET /api-keys â†’ list own (no plaintext)
- DELETE /api-keys/{id} â†’ revoke own
- Keys carry scope; verifier checks scope on each request

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```