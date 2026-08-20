"""Bearer token authentication for the emulated Mural endpoints.

Every route under ``/api/public/v1`` that the real Mural API protects is gated
here. The header is parsed by hand rather than with ``fastapi.security`` so that
failures render through the Mural ``{code, message}`` envelope like every other
error the stub returns.
"""

import dataclasses
from collections.abc import Callable, Coroutine
from typing import Any

import fastapi

from app import config as app_config
from app.auth import errors, tokens

_BEARER_PREFIX = "bearer "


@dataclasses.dataclass(frozen=True)
class Principal:
    """The stub user a request is acting as, and what it was granted."""

    user_id: str
    scopes: tuple[str, ...]
    client_id: str

    def has_scope(self, scope: str) -> bool:
        return scope in self.scopes


def get_token_codec() -> tokens.TokenCodec:
    return tokens.TokenCodec(signing_key=app_config.get_config().stub_signing_key)


def require_token(
    request: fastapi.Request,
    codec: tokens.TokenCodec = fastapi.Depends(get_token_codec),
) -> Principal:
    """Resolve the caller from the ``Authorization`` header, or raise 401."""

    header = request.headers.get("authorization", "")

    if not header.lower().startswith(_BEARER_PREFIX):
        msg = "Missing or malformed bearer token"
        raise errors.UnauthorizedError(msg)

    raw = header[len(_BEARER_PREFIX) :].strip()

    try:
        claims = codec.decode_access(raw)
    except tokens.InvalidTokenError as exc:
        msg = f"Invalid bearer token: {exc}"
        raise errors.UnauthorizedError(msg) from exc

    return Principal(
        user_id=claims.user_id,
        scopes=claims.scopes,
        client_id=claims.client_id,
    )


def require_scope(
    scope: str,
) -> Callable[[Principal], Coroutine[Any, Any, Principal]]:
    """Build a dependency asserting the token carries ``scope``."""

    async def dependency(
        principal: Principal = fastapi.Depends(require_token),
    ) -> Principal:
        if not principal.has_scope(scope):
            raise errors.InsufficientScopeError(scope)

        return principal

    return dependency
