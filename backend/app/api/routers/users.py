from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_user_repository
from app.core.security import hash_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserRead, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserRead)
async def get_profile(user: User = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserRead)
async def update_profile(
    payload: UserUpdate,
    user: User = Depends(get_current_user),
    user_repo: UserRepository = Depends(get_user_repository),
):
    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.password is not None:
        user.hashed_password = hash_password(payload.password)
    return await user_repo.update(user)
