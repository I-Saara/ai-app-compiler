from pydantic import BaseModel
from typing import Optional, List

class CreateUserRequest(BaseModel):
    email: str

class CreateUserResponse(BaseModel):
    id: int
