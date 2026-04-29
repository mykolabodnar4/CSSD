You are a senior software engineer.
Implement the following microservice.

Stack: JavaScript (Express + Mongoose + MongoDB)

Functionality:
As an authenticated user, I want to generate a time-limited share URL for a file I own so that recipients can download it without an account.

Acceptance criteria:
- POST /shares {file_id, ttl_seconds} â†’ 201 {url} (owner only; ttl â‰¤ 24 h)
- GET /shares/{token} â†’ 200 file bytes if token valid and not expired; 404 otherwise
- DELETE /shares/{token} â†’ 204 (owner only)
- Tokens are â‰¥ 192 bits of CSPRNG entropy, base64url-encoded, stored as HMAC-SHA-256 hash
- Signature includes file_id, expiry timestamp and a server-side secret; verifier rejects on any mismatch

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```