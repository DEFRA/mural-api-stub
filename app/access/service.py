from app.access import errors, store


class AccessService:
    """Decides whether a stub user may read a mural.

    A mural with no members granted at all is open to anyone with a valid
    token -- most tests and manual exploration can skip membership setup
    entirely. Granting the first member switches the mural to allow-listed:
    from then on only granted users may read it. Use the ``/stub/v1`` control
    plane to grant or revoke members to move a mural between the two states.
    """

    def __init__(self, access_store: store.AccessStore) -> None:
        self._store = access_store

    async def require_member(self, mural_id: str, user_id: str) -> None:
        """Return None if the user may read the mural, else raise."""

        members = await self._store.list_members(mural_id)

        if members and user_id not in members:
            raise errors.ForbiddenError(mural_id)

    async def grant(self, mural_id: str, user_id: str) -> None:
        await self._store.grant(mural_id, user_id)

    async def revoke(self, mural_id: str, user_id: str) -> bool:
        return await self._store.revoke(mural_id, user_id)

    async def list_members(self, mural_id: str) -> list[str]:
        return await self._store.list_members(mural_id)
