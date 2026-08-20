"""MongoDB-backed record of which stub users may read which murals.

One document per ``(mural_id, user_id)`` pair. Grants are keyed on the *raw*
mural id the client sends, so they match whatever callers actually pass --
``workspace.board`` or a bare board id resolved against the default workspace.
"""

import pymongo.asynchronous.database

COLLECTION = "stub_mural_members"


class AccessStore:
    """Reads and writes mural membership grants."""

    def __init__(self, database: pymongo.asynchronous.database.AsyncDatabase) -> None:
        self._collection = database[COLLECTION]

    async def grant(self, mural_id: str, user_id: str) -> None:
        await self._collection.update_one(
            {"muralId": mural_id, "userId": user_id},
            {"$set": {"muralId": mural_id, "userId": user_id}},
            upsert=True,
        )

    async def revoke(self, mural_id: str, user_id: str) -> bool:
        result = await self._collection.delete_one(
            {"muralId": mural_id, "userId": user_id}
        )

        return result.deleted_count > 0

    async def list_members(self, mural_id: str) -> list[str]:
        cursor = self._collection.find({"muralId": mural_id})

        return [document["userId"] async for document in cursor]
