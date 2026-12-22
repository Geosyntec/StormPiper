from uuid import uuid4

from fastapi import APIRouter, Depends
from fastapi.routing import APIRoute
from pydantic import ConfigDict
from sqlalchemy import select

from stormpiper.apps.supersafe import models
from stormpiper.apps.supersafe.users import (
    User,
    check_protect_role_field,
    fastapi_users,
    user_role_ge_other_user,
    user_role_ge_reader,
    user_role_ge_user_admin,
)

from ..depends import AsyncSessionDB, Reader, UserDB


class UserResponse(models.UserRead):
    model_config = ConfigDict(from_attributes=True)


router = APIRouter()


@router.get(
    "/me/readonly_token",
    name="users:get_readonly_token",
    dependencies=[Depends(user_role_ge_reader)],
    response_model=UserResponse,
)
async def get_readonly_token(
    user: Reader,
    user_db: UserDB,
):
    if user.readonly_token:  # type: ignore
        return user

    user_ = await user_db.update(user, {"readonly_token": str(uuid4())})
    return user_


@router.post(
    "/me/rotate_readonly_token",
    name="users:rotate_readonly_token",
    dependencies=[Depends(user_role_ge_reader)],
    response_model=UserResponse,
)
async def rotate_readonly_token(
    user: Reader,
    user_db: UserDB,
):
    user_ = await user_db.update(user, {"readonly_token": str(uuid4())})
    return user_


users_router = fastapi_users.get_users_router(models.UserRead, models.UserUpdate)
users_routes = {r.name: r for r in users_router.routes if isinstance(r, APIRoute)}

# fastapi-users only checks that the caller is active, or a superuser. The role checks
# are added to its routes here, before the router is included: from FastAPI 0.137 the
# included routes are no longer in `router.routes`, so they cannot be changed afterwards.
for name, checks in {
    # read another user
    "users:user": [user_role_ge_user_admin],
    # change another user
    "users:patch_user": [
        user_role_ge_user_admin,
        user_role_ge_other_user,
        check_protect_role_field,
    ],
    # remove a user
    "users:delete_user": [user_role_ge_user_admin, user_role_ge_other_user],
    # change oneself
    "users:patch_current_user": [check_protect_role_field],
}.items():
    users_routes[name].dependencies.extend(Depends(check) for check in checks)

router.include_router(users_router)


@router.get(
    "/",
    response_model=list[UserResponse],
    name="users:get_users",
    dependencies=[Depends(user_role_ge_user_admin)],
)
async def get_users(db: AsyncSessionDB):
    result = await db.execute(select(User))
    return result.scalars().all()
