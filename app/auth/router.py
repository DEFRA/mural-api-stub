import urllib.parse
from typing import Any

import fastapi

from app import config as app_config
from app.auth import bearer, errors, schemas, service
from app.users import errors as user_errors
from app.users import router as users_router
from app.users import service as users_service

router = fastapi.APIRouter()

_SUPPORTED_GRANTS = {"authorization_code", "refresh_token"}
_JSON = "json"


def get_auth_service() -> service.AuthService:
    config = app_config.get_config()

    return service.AuthService(
        codec=bearer.get_token_codec(),
        expires_in=config.stub_token_expires_in,
        code_expires_in=config.stub_auth_code_expires_in,
        supported_scopes=tuple(config.stub_supported_scopes.split()),
    )


async def _read_params(request: fastapi.Request) -> dict[str, Any]:
    content_type = request.headers.get("content-type", "")

    if "application/json" in content_type:
        body: dict[str, Any] = await request.json()
        return body

    form = await request.form()
    return dict(form)


def _require_redirect_uri(redirect_uri: str | None) -> str:
    """Validate the redirect target before anything is redirected to it.

    A failure here is the one authorize error that cannot be reported by
    redirecting, because there is nowhere safe to send the user.
    """

    msg = "Missing or malformed 'redirect_uri'"

    if not redirect_uri:
        raise errors.InvalidRequestError(msg)

    parsed = urllib.parse.urlparse(redirect_uri)

    if not (parsed.scheme and parsed.netloc):
        raise errors.InvalidRequestError(msg)

    return redirect_uri


def _with_params(redirect_uri: str, params: dict[str, str]) -> str:
    """Append params to a redirect URI, preserving any query it already has."""

    parsed = urllib.parse.urlparse(redirect_uri)
    query = urllib.parse.parse_qsl(parsed.query) + list(params.items())

    return urllib.parse.urlunparse(parsed._replace(query=urllib.parse.urlencode(query)))


def _redirect_error(
    redirect_uri: str,
    error: errors.OAuthError,
    state: str | None,
    as_json: bool,
) -> fastapi.responses.Response:
    """Hand an authorize failure back to the client.

    Mural does not document its authorize-endpoint error behaviour, so this
    follows RFC 6749 section 4.1.2.1: redirect back with an ``error`` param
    rather than rendering anything.
    """

    if as_json:
        raise error

    params = {"error": error.error, "error_description": error.description}

    if state is not None:
        params["state"] = state

    return fastapi.responses.RedirectResponse(
        _with_params(redirect_uri, params), status_code=302
    )


@router.get("/authorization/oauth2/", response_model=None)
async def authorize(
    client_id: str | None = None,
    redirect_uri: str | None = None,
    response_type: str | None = None,
    scope: str | None = None,
    state: str | None = None,
    stub_user: str | None = None,
    stub_response: str | None = None,
    auth_service: service.AuthService = fastapi.Depends(get_auth_service),
    user_service: users_service.UserService = fastapi.Depends(
        users_router.get_user_service
    ),
) -> fastapi.responses.Response:
    """Stand in for Mural's consent screen.

    This never returns a UI. The portal renders its own mock consent screen and
    then calls here, naming the consenting user in ``stub_user`` (an id or an
    email). Pass ``stub_response=json`` to get the code back as JSON instead of
    a 302, which lets the portal drive the handshake server-side -- useful
    because the MCP callback needs an ``X-User-Id`` header a browser redirect
    cannot carry.
    """

    as_json = stub_response == _JSON
    target = _require_redirect_uri(redirect_uri)

    if response_type != "code":
        msg = f"Unsupported response_type: {response_type!r}"
        return _redirect_error(
            target, errors.UnsupportedResponseTypeError(msg), state, as_json
        )

    if not client_id:
        msg = "Missing 'client_id'"
        return _redirect_error(target, errors.InvalidRequestError(msg), state, as_json)

    if not scope:
        msg = "Missing 'scope'"
        return _redirect_error(target, errors.InvalidRequestError(msg), state, as_json)

    granted = auth_service.grant_scopes(scope)

    if not granted:
        msg = f"None of the requested scopes are supported: {scope!r}"
        return _redirect_error(target, errors.InvalidScopeError(msg), state, as_json)

    if not stub_user:
        msg = "Missing 'stub_user' -- name the consenting stub user"
        return _redirect_error(target, errors.AccessDeniedError(msg), state, as_json)

    try:
        user = await user_service.resolve(stub_user)
    except user_errors.UserNotFoundError:
        msg = f"Unknown stub user: {stub_user}"
        return _redirect_error(target, errors.AccessDeniedError(msg), state, as_json)

    code = auth_service.issue_code(
        user_id=user.id,
        scopes=granted,
        client_id=client_id,
        redirect_uri=target,
    )

    if as_json:
        return fastapi.responses.JSONResponse(
            content=schemas.AuthorizationCodeResponse(
                code=code, state=state, redirect_uri=target
            ).model_dump()
        )

    params = {"code": code}

    if state is not None:
        params["state"] = state

    return fastapi.responses.RedirectResponse(
        _with_params(target, params), status_code=302
    )


@router.post("/authorization/oauth2/token", response_model=None)
async def issue_token(
    request: fastapi.Request,
    auth_service: service.AuthService = fastapi.Depends(get_auth_service),
) -> schemas.TokenResponse | schemas.RefreshedTokenResponse:
    params = await _read_params(request)
    grant_type = params.get("grant_type")

    if grant_type not in _SUPPORTED_GRANTS:
        msg = f"Unsupported grant_type: {grant_type!r}"
        raise errors.UnsupportedGrantTypeError(msg)

    if grant_type == "authorization_code":
        return auth_service.exchange_code(
            params.get("code"), params.get("redirect_uri")
        )

    return auth_service.refresh(params.get("refresh_token"))
