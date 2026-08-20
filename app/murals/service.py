from typing import Any

from app.access import service as access_service
from app.murals import errors, store


class MuralService:
    """Application service for reading a single mural."""

    def __init__(
        self,
        mural_store: store.MuralStore,
        access: access_service.AccessService,
        default_workspace_id: str | None,
    ) -> None:
        self._store = mural_store
        self._access = access
        self._default_workspace_id = default_workspace_id

    async def get_mural(self, mural_id: str, user_id: str) -> dict[str, Any]:
        parsed_id = store.MuralId.parse(mural_id, self._default_workspace_id)
        board = await self._store.get_board(parsed_id)

        if board is None:
            raise errors.MuralNotFoundError(mural_id)

        # Existence before permission: a missing mural reads as 404 rather than
        # 403, which is easier to debug and costs nothing in a stub.
        await self._access.require_member(mural_id, user_id)

        return board
