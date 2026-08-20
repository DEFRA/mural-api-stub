import fastapi
import pymongo.asynchronous.database

from app.auth import bearer
from app.common import mongo
from app.users import schemas, service, store

router = fastapi.APIRouter()

IDENTITY_SCOPE = "identity:read"


def get_user_store(
    database: pymongo.asynchronous.database.AsyncDatabase = fastapi.Depends(
        mongo.get_db
    ),
) -> store.UserStore:
    return store.UserStore(database=database)


def get_user_service(
    user_store: store.UserStore = fastapi.Depends(get_user_store),
) -> service.UserService:
    return service.UserService(user_store=user_store)


@router.get("/users/me")
async def get_current_user(
    principal: bearer.Principal = fastapi.Depends(bearer.require_scope(IDENTITY_SCOPE)),
    user_service: service.UserService = fastapi.Depends(get_user_service),
) -> schemas.UserResponse:
    user = await user_service.get(principal.user_id)

    return schemas.UserResponse(value=user)
