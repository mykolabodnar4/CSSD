You are a senior software engineer.
Implement the following microservice.

Stack: JavaScript (Express + Mongoose + MongoDB)

Functionality:
As the platform, I want to receive billing webhooks and update user subscription state.

Acceptance criteria:
- POST /webhooks/billing â€” signature-verified
- Idempotency by event_id
- GET /subscription/me â†’ own subscription
- PATCH /subscription/cancel

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```