You are a senior software engineer.
Implement the following microservice.

Stack: Python (FastAPI + SQLAlchemy + PostgreSQL)

Functionality:
As an authenticated user, I want to enrol a TOTP authenticator (RFC 6238) and verify codes on subsequent logins so that I have a second factor in addition to my password.

Acceptance criteria:
- POST /2fa/enrol â†’ 200 {otpauth_uri, qr_png_base64} (one pending enrolment per user)
- POST /2fa/confirm {code} â†’ 204 if code matches the pending secret; activates 2FA
- POST /2fa/verify {code} â†’ 204 on success, 401 otherwise (used during login)
- DELETE /2fa â†’ 204 disables 2FA (requires fresh password re-auth)
- TOTP secrets are 160-bit, generated with a CSPRNG, stored encrypted at rest (AES-256-GCM with KMS-managed key)

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```