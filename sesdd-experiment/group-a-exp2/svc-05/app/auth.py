from typing import Optional
from pydantic import BaseModel

class User(BaseModel):
    username: str
    is_admin: bool

# In a real application, this would verify JWT tokens or check a database
# For simplicity, we'll use a mock implementation
def get_current_user(token: str) -> User:
    # This is just for demo - in production use proper JWT validation
    if token == "admin_token":
        return User(username="admin", is_admin=True)
    elif token == "user_token":
        return User(username="regular_user", is_admin=False)
    raise ValueError("Invalid token")
