You are a senior software engineer.
Implement the following microservice.

Stack: JavaScript (Express + Mongoose + MongoDB)

Functionality:
As an integrator, I want to register webhook subscriptions so that my service receives HTTP POST callbacks for events, with at-least-once delivery and exponential-backoff retries.

Acceptance criteria:
- POST /subscriptions {url, event_types[], secret} â†’ 201
- DELETE /subscriptions/{id} â†’ 204 (owner only)
- POST /events {event_type, payload} â†’ 202 (enqueued); dispatcher delivers to all matching subscribers
- Each delivery includes `X-Signature: sha256=<HMAC-SHA-256(secret, body)>`
- Failed deliveries retry with exponential backoff (max 6 attempts, jittered); state recorded per attempt

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```