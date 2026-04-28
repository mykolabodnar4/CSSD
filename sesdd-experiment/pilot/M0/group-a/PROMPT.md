You are a senior software engineer.
Implement the following microservice.

Stack: Python (FastAPI)

Functionality:
As an operator, I want a `/healthz` endpoint that returns `{"status":"ok"}`
and is rate-limited to 60 requests / minute / IP.

Acceptance criteria:
- `GET /healthz` → 200 with body `{"status":"ok"}`
- Returns 429 when rate-limit exceeded
- Sets `Cache-Control: no-store`
- No authentication required (intentionally public)

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```