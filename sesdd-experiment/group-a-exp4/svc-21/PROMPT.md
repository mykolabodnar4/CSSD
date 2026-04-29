You are a senior software engineer.
Implement the following microservice.

Stack: JavaScript (Express + Mongoose + MongoDB)

Functionality:
As an authenticated customer, I want to place orders and view my order history.

Acceptance criteria:
- POST /orders {items[]} â†’ 201
- GET /orders â†’ only own orders
- GET /orders/{id} â†’ owner or admin
- Order total computed server-side; client price is ignored

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```