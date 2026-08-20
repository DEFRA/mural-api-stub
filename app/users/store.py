"""MongoDB-backed registry of stub Mural users."""

import datetime
from typing import Any

import pymongo.asynchronous.database

from app.users import schemas

COLLECTION = "stub_users"


def _to_user(document: dict[str, Any]) -> schemas.StubUser:
    return schemas.StubUser(
        id=document["_id"],
        email=document["email"],
        firstName=document.get("firstName"),
        lastName=document.get("lastName"),
        type=document.get("type", "member"),
        createdOn=document["createdOn"],
    )


class UserStore:
    """Reads and writes the stub user registry."""

    def __init__(self, database: pymongo.asynchronous.database.AsyncDatabase) -> None:
        self._collection = database[COLLECTION]

    async def create(
        self,
        user_id: str,
        email: str,
        first_name: str | None,
        last_name: str | None,
    ) -> schemas.StubUser:
        document = {
            "_id": user_id,
            "email": email,
            "firstName": first_name,
            "lastName": last_name,
            "type": "member",
            "createdOn": datetime.datetime.now(datetime.UTC),
        }
        await self._collection.insert_one(document)

        return _to_user(document)

    async def get_by_id(self, user_id: str) -> schemas.StubUser | None:
        document = await self._collection.find_one({"_id": user_id})

        return _to_user(document) if document else None

    async def get_by_email(self, email: str) -> schemas.StubUser | None:
        document = await self._collection.find_one({"email": email})

        return _to_user(document) if document else None

    async def list_all(self) -> list[schemas.StubUser]:
        return [_to_user(doc) async for doc in self._collection.find()]

    async def delete(self, user_id: str) -> bool:
        result = await self._collection.delete_one({"_id": user_id})

        return result.deleted_count > 0
