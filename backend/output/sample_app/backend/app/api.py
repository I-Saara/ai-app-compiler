from fastapi import APIRouter, Depends, HTTPException
from . import schemas, models

router = APIRouter()

@router.post('/users', response_model=CreateUserResponse)
def create_user(payload: schemas.CreateUserRequest):
    # TODO: Implement create logic for User
    pass
