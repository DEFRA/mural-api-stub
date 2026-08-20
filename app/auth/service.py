from app.auth import errors, schemas, tokens


class AuthService:
    """Issues stub OAuth2 authorization codes and tokens.

    Credentials are never validated -- ``client_id``/``client_secret`` are
    accepted as given. What the stub does model faithfully is *identity*: the
    user chosen at the authorize step is carried through the code into every
    token minted from it, so downstream endpoints can be user-specific.
    """

    def __init__(
        self,
        codec: tokens.TokenCodec,
        expires_in: int,
        code_expires_in: int,
        supported_scopes: tuple[str, ...],
    ) -> None:
        self._codec = codec
        self._expires_in = expires_in
        self._code_expires_in = code_expires_in
        self._supported_scopes = supported_scopes

    def grant_scopes(self, requested: str) -> tuple[str, ...]:
        """Narrow the requested scopes to those the stub supports."""

        return tuple(s for s in requested.split() if s in self._supported_scopes)

    def issue_code(
        self,
        user_id: str,
        scopes: tuple[str, ...],
        client_id: str,
        redirect_uri: str,
    ) -> str:
        return self._codec.encode_code(
            tokens.AuthorizationCode(
                user_id=user_id,
                scopes=scopes,
                client_id=client_id,
                redirect_uri=redirect_uri,
            ),
            expires_in=self._code_expires_in,
        )

    def exchange_code(
        self, code: str | None, redirect_uri: str | None
    ) -> schemas.TokenResponse:
        """Trade an authorization code for an access and refresh token.

        Codes are single-use in real OAuth. Because this one is a stateless JWT
        there is nothing to invalidate, so replay within the code's short
        lifetime succeeds -- acceptable for a stub, and noted so it is not
        mistaken for fidelity.
        """

        if not code:
            msg = "Missing 'code'"
            raise errors.InvalidRequestError(msg)

        try:
            decoded = self._codec.decode_code(code)
        except tokens.InvalidTokenError as exc:
            msg = str(exc)
            raise errors.InvalidGrantError(msg) from exc

        if redirect_uri is not None and redirect_uri != decoded.redirect_uri:
            msg = "'redirect_uri' does not match the authorization request"
            raise errors.InvalidGrantError(msg)

        claims = tokens.TokenClaims(
            user_id=decoded.user_id,
            scopes=decoded.scopes,
            client_id=decoded.client_id,
        )

        return schemas.TokenResponse(
            access_token=self._codec.encode_access(claims, self._expires_in),
            refresh_token=self._codec.encode_refresh(claims),
            expires_in=self._expires_in,
        )

    def refresh(self, refresh_token: str | None) -> schemas.RefreshedTokenResponse:
        if not refresh_token:
            msg = "Missing 'refresh_token'"
            raise errors.InvalidRequestError(msg)

        try:
            claims = self._codec.decode_refresh(refresh_token)
        except tokens.InvalidTokenError as exc:
            msg = str(exc)
            raise errors.InvalidGrantError(msg) from exc

        return schemas.RefreshedTokenResponse(
            access_token=self._codec.encode_access(claims, self._expires_in),
            expires_in=self._expires_in,
        )
