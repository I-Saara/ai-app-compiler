from pydantic import BaseModel, Field
from typing import List

class AuthRole(BaseModel):
    name: str = Field(..., description="Role name, e.g., admin, user")
    permissions: List[str] = Field(..., description="List of permission scopes")

class AuthSchema(BaseModel):
    roles: List[AuthRole]
    default_role: str = "user"
