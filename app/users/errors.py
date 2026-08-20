from app.common import errors


class UserNotFoundError(errors.ApiError):
    """No stub user is registered under the given id or email."""

    status_code = 404
    code = "USER_NOT_FOUND"

    def __init__(self, identifier: str) -> None:
        super().__init__(f"User not found: {identifier}")
        self.identifier = identifier
