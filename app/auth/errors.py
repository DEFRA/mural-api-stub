import fastapi

from app.common import errors


class OAuthError(Exception):
    """An OAuth 2.0 protocol error.

    These do not use the Mural ``{code, message}`` envelope -- the OAuth spec
    defines its own ``{error, error_description}`` shape, which is what Mural
    documents at https://developers.mural.co/public/docs/oauth

    Subclasses set ``error`` and ``status_code``; the description is
    per-instance.
    """

    error: str = "server_error"
    status_code: int = 400

    def __init__(self, description: str) -> None:
        super().__init__(description)
        self.description = description


class InvalidRequestError(OAuthError):
    """A required parameter is missing or malformed."""

    error = "invalid_request"


class InvalidGrantError(OAuthError):
    """The code or refresh token is invalid, expired, or does not match."""

    error = "invalid_grant"


class InvalidScopeError(OAuthError):
    """None of the requested scopes are supported."""

    error = "invalid_scope"


class UnsupportedGrantTypeError(OAuthError):
    """The requested grant type is not implemented."""

    error = "unsupported_grant_type"


class UnsupportedResponseTypeError(OAuthError):
    """The requested response type is not implemented."""

    error = "unsupported_response_type"


class AccessDeniedError(OAuthError):
    """The resource owner did not consent."""

    error = "access_denied"


async def oauth_error_handler(
    _: fastapi.Request, exc: Exception
) -> fastapi.responses.JSONResponse:
    error = exc if isinstance(exc, OAuthError) else OAuthError(str(exc))

    return fastapi.responses.JSONResponse(
        status_code=error.status_code,
        content={"error": error.error, "error_description": error.description},
    )


class UnauthorizedError(errors.ApiError):
    """The request carried no usable bearer token."""

    status_code = 401
    code = "UNAUTHORIZED"


class InsufficientScopeError(errors.ApiError):
    """The token is valid but was not granted the scope the route requires."""

    status_code = 403
    code = "INSUFFICIENT_SCOPE"

    def __init__(self, scope: str) -> None:
        super().__init__(f"Token is missing the required scope: {scope}")
        self.scope = scope
