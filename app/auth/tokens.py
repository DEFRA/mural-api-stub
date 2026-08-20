"""Encoding and decoding of the stub's three OAuth artefacts.

Authorization codes, access tokens and refresh tokens are all HS256 JWTs signed
with the same configurable key and told apart by a ``typ`` claim. Nothing is
persisted, so tokens survive a restart and need no store.

The JWT encoding is for the stub's own benefit: it lets the stub (standing in
for Mural's resource server) statelessly verify a bearer token and recover the
caller's identity and scopes on every request, with no session store. A client
of the stub -- ``mural-mcp`` included -- is not expected to decode this token
at all: it should treat ``access_token`` as an opaque bearer string, exactly as
it would treat a real Mural token, and take its expiry from the token
response's ``expires_in`` field rather than from the token itself. Mural does
not publish a JWKS or public key, so a client has no way to verify an access
token's signature even if it wanted to -- verification is the resource
server's job, not the client's.
"""

import dataclasses
import datetime
import secrets
from typing import Any

import jwt

_ALGORITHM = "HS256"

CODE = "code"  # noqa: S105
ACCESS = "access"  # noqa: S105
REFRESH = "refresh"  # noqa: S105


class InvalidTokenError(Exception):
    """A token was malformed, expired, or not of the expected ``typ``."""


@dataclasses.dataclass(frozen=True)
class AuthorizationCode:
    """The payload carried through the authorize -> token handshake."""

    user_id: str
    scopes: tuple[str, ...]
    client_id: str
    redirect_uri: str


@dataclasses.dataclass(frozen=True)
class TokenClaims:
    """Identity and grant carried by an access or refresh token."""

    user_id: str
    scopes: tuple[str, ...]
    client_id: str


class TokenCodec:
    """Signs and verifies the stub's authorization codes and tokens."""

    def __init__(self, signing_key: str) -> None:
        self._signing_key = signing_key

    def encode_code(self, code: AuthorizationCode, expires_in: int) -> str:
        now = datetime.datetime.now(datetime.UTC)

        return self._encode(
            {
                "typ": CODE,
                "sub": code.user_id,
                "scope": " ".join(code.scopes),
                "client_id": code.client_id,
                "redirect_uri": code.redirect_uri,
                "iat": now,
                "exp": now + datetime.timedelta(seconds=expires_in),
            }
        )

    def decode_code(self, raw: str) -> AuthorizationCode:
        payload = self._decode(raw, CODE)

        return AuthorizationCode(
            user_id=payload["sub"],
            scopes=tuple(payload.get("scope", "").split()),
            client_id=payload.get("client_id", ""),
            redirect_uri=payload.get("redirect_uri", ""),
        )

    def encode_access(self, claims: TokenClaims, expires_in: int) -> str:
        now = datetime.datetime.now(datetime.UTC)

        return self._encode(
            {
                "typ": ACCESS,
                "sub": claims.user_id,
                "scope": " ".join(claims.scopes),
                "client_id": claims.client_id,
                "iat": now,
                "exp": now + datetime.timedelta(seconds=expires_in),
            }
        )

    def decode_access(self, raw: str) -> TokenClaims:
        return self._to_claims(self._decode(raw, ACCESS))

    def encode_refresh(self, claims: TokenClaims) -> str:
        """Mint a refresh token.

        Mural's refresh tokens do not expire and are reusable, so no ``exp`` is
        set. See https://developers.mural.co/public/docs/oauth
        """

        return self._encode(
            {
                "typ": REFRESH,
                "sub": claims.user_id,
                "scope": " ".join(claims.scopes),
                "client_id": claims.client_id,
                "iat": datetime.datetime.now(datetime.UTC),
            }
        )

    def decode_refresh(self, raw: str) -> TokenClaims:
        return self._to_claims(self._decode(raw, REFRESH))

    def _encode(self, payload: dict[str, Any]) -> str:
        return jwt.encode(
            {**payload, "jti": secrets.token_urlsafe(16)},
            self._signing_key,
            algorithm=_ALGORITHM,
        )

    def _decode(self, raw: str, expected_type: str) -> dict[str, Any]:
        try:
            payload: dict[str, Any] = jwt.decode(
                raw, self._signing_key, algorithms=[_ALGORITHM]
            )
        except jwt.PyJWTError as exc:
            raise InvalidTokenError(str(exc)) from exc

        if payload.get("typ") != expected_type:
            msg = f"Expected a {expected_type} token"
            raise InvalidTokenError(msg)

        return payload

    @staticmethod
    def _to_claims(payload: dict[str, Any]) -> TokenClaims:
        return TokenClaims(
            user_id=payload["sub"],
            scopes=tuple(payload.get("scope", "").split()),
            client_id=payload.get("client_id", ""),
        )
