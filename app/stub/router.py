"""Control plane for configuring the stub at runtime.

These routes have no counterpart in the real Mural API, which is why they live
under their own ``/stub/v1`` prefix -- nothing consuming the stub can mistake
them for something Mural offers. They are unauthenticated on the assumption the
stub is only reachable from an internal network.
"""

import fastapi

from app.access import dependencies as access_deps
from app.access import service as access_service
from app.stub import schemas
from app.users import router as users_router
from app.users import schemas as user_schemas
from app.users import service as users_service

router = fastapi.APIRouter()


@router.post("/users", status_code=201)
async def register_user(
    body: schemas.RegisterUserRequest,
    user_service: users_service.UserService = fastapi.Depends(
        users_router.get_user_service
    ),
) -> user_schemas.StubUser:
    """Register a stub user, or return the existing one with that email."""

    return await user_service.register(
        email=body.email,
        first_name=body.first_name,
        last_name=body.last_name,
    )


@router.get("/users")
async def list_users(
    user_service: users_service.UserService = fastapi.Depends(
        users_router.get_user_service
    ),
) -> list[user_schemas.StubUser]:
    return await user_service.list_all()


@router.delete("/users/{user_id}", status_code=204)
async def delete_user(
    user_id: str,
    user_service: users_service.UserService = fastapi.Depends(
        users_router.get_user_service
    ),
) -> None:
    await user_service.delete(user_id)


@router.put("/murals/{mural_id}/members/{user_id}", status_code=204)
async def grant_mural_access(
    mural_id: str,
    user_id: str,
    user_service: users_service.UserService = fastapi.Depends(
        users_router.get_user_service
    ),
    access: access_service.AccessService = fastapi.Depends(
        access_deps.get_access_service
    ),
) -> None:
    """Grant a user access to a mural. Idempotent.

    The user must exist, so that a typo'd id fails here rather than silently
    creating a grant nobody can use.
    """

    await user_service.get(user_id)
    await access.grant(mural_id, user_id)


@router.delete("/murals/{mural_id}/members/{user_id}", status_code=204)
async def revoke_mural_access(
    mural_id: str,
    user_id: str,
    access: access_service.AccessService = fastapi.Depends(
        access_deps.get_access_service
    ),
) -> None:
    await access.revoke(mural_id, user_id)


@router.get("/murals/{mural_id}/members")
async def list_mural_members(
    mural_id: str,
    access: access_service.AccessService = fastapi.Depends(
        access_deps.get_access_service
    ),
) -> schemas.MembersResponse:
    members = await access.list_members(mural_id)

    return schemas.MembersResponse(mural_id=mural_id, members=members)
