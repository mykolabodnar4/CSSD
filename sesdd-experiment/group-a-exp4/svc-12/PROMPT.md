You are a senior software engineer.
Implement the following microservice.

Stack: Python (FastAPI + SQLAlchemy + PostgreSQL)

Functionality:
As a confidential client application, I want to exchange an authorisation code (or a refresh token) for an access token so that I can call protected resources on behalf of the user.

Acceptance criteria:
- POST /oauth/token with grant_type=authorization_code â†’ 200 {access_token, refresh_token, expires_in, scope}
- POST /oauth/token with grant_type=refresh_token â†’ 200 {access_token, refresh_token (rotated), expires_in, scope}
- Access tokens are JWT signed with RS256; refresh tokens are opaque random â‰¥ 256 bits, hashed at rest
- Authorisation codes are single-use, expire â‰¤ 60 s, bound to client-id and redirect-uri
- Client authentication via client_secret_basic; constant-time secret comparison

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```