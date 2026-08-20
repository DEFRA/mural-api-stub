from app.common import errors


class ForbiddenError(errors.ApiError):
    """The user has no membership grant for the mural they asked for."""

    status_code = 403
    code = "FORBIDDEN"

    def __init__(self, mural_id: str) -> None:
        super().__init__(f"You do not have access to mural: {mural_id}")
        self.mural_id = mural_id
