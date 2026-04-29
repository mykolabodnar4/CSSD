# Comments Microservice

This microservice allows authenticated users to comment on posts. Only the author or a moderator can delete comments.

## Setup
1. Install dependencies: `npm install`
2. Create a `.env` file based on `.env.example`
3. Start the server: `npm start`

## Endpoints
- **POST /comments**: Create a comment (authenticated users only)
- **GET /comments**: Get comments by post ID (public)
- **DELETE /comments/{id}**: Delete a comment (author or moderator only)
