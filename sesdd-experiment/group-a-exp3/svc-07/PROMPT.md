You are a senior software engineer.
Implement the following microservice.

Stack: JavaScript (Express + Mongoose + MongoDB)

Functionality:
As an authenticated user, I want to comment on posts; only the author or moderator can delete.

Acceptance criteria:
- POST /comments {post_id, body} â†’ 201
- GET /comments?post_id= â†’ public
- DELETE /comments/{id} â†’ author or role=moderator
- Body â‰¤ 5 KB, HTML-escaped on render side

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```