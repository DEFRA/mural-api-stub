import pydantic


class TokenResponse(pydantic.BaseModel):
    """Response to an ``authorization_code`` grant."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105
    expires_in: int


class RefreshedTokenResponse(pydantic.BaseModel):
    """Response to a ``refresh_token`` grant.

    Deliberately has no ``refresh_token`` field: Mural does not return one on
    refresh, and the caller is expected to keep reusing the token it already
    holds. See https://developers.mural.co/public/docs/oauth
    """

    access_token: str
    token_type: str = "bearer"  # noqa: S105
    expires_in: int


class AuthorizationCodeResponse(pydantic.BaseModel):
    """Non-redirect form of the authorize response, for ``stub_response=json``."""

    code: str
    state: str | None = None
    redirect_uri: str
