# mural-api-stub

This is work-in-progress. See [To Do List](./TODO.md)

- [mural-api-stub](#mural-api-stub)
  - [Requirements](#requirements)
    - [Python](#python)
    - [Linting and Formatting](#linting-and-formatting)
    - [Docker](#docker)
  - [Local development](#local-development)
    - [Setup & Configuration](#setup--configuration)
    - [Development](#development)
    - [Testing](#testing)
    - [Production Mode](#production-mode)
  - [API endpoints](#api-endpoints)
    - [How identity and access work](#how-identity-and-access-work)
    - [Example cURL requests](#example-curl-requests)
  - [Pointing mural-mcp at the stub](#pointing-mural-mcp-at-the-stub)
  - [Custom Cloudwatch Metrics](#custom-cloudwatch-metrics)
  - [Pipelines](#pipelines)
    - [Dependabot](#dependabot)
    - [SonarCloud](#sonarcloud)
  - [Licence](#licence)
    - [About the licence](#about-the-licence)

## Requirements

### Python

Please install python `>= 3.12` and `pipx` in your environment. This template uses [uv](https://github.com/astral-sh/uv) to manage the environment and dependencies.

```python
# install uv via pipx
pipx install uv

# sync dependencies
uv sync

# source python venv
source .venv/bin/activate

# install the pre-commit hooks
pre-commit install
```

This opinionated template uses the [`Fast API`](https://fastapi.tiangolo.com/) Python API framework.

### Environment Variable Configuration

The application uses Pydantic's `BaseSettings` for configuration management in `app/config.py`, automatically mapping environment variables to configuration fields. Configuration is loaded using `python-dotenv` which supports both `.env` files and environment variables.

In CDP, environment variables and secrets need to be set using CDP conventions. See links below:
- [CDP App Config](https://github.com/DEFRA/cdp-documentation/blob/main/how-to/config.md)
- [CDP Secrets](https://github.com/DEFRA/cdp-documentation/blob/main/how-to/secrets.md)

For local development - see [instructions below](#local-development).

### Linting and Formatting

This project uses [Ruff](https://github.com/astral-sh/ruff) for linting and formatting Python code.

#### Running Ruff

To run Ruff from the command line:

```bash
# Run linting with auto-fix
uv run ruff check . --fix

# Run formatting
uv run ruff format .
```

#### Pre-commit Hooks

This project uses [pre-commit](https://pre-commit.com/) to run linting and formatting checks automatically before each commit.

The pre-commit configuration is defined in `.pre-commit-config.yaml`

To set up pre-commit hooks:

```bash
# Set up the git hooks
pre-commit install
```

To run the hooks manually on all files:

```bash
pre-commit run --all-files
```

#### VS Code Configuration

For the best development experience, configure VS Code to use Ruff:

1. Install the [Ruff extension](https://marketplace.visualstudio.com/items?itemName=charliermarsh.ruff) for VS Code
2. Configure your VS Code settings (`.vscode/settings.json`):

```json
{
    "editor.formatOnSave": true,
    "editor.codeActionsOnSave": {
        "source.fixAll.ruff": "explicit",
        "source.organizeImports.ruff": "explicit"
    },
    "ruff.lint.run": "onSave",
    "[python]": {
        "editor.defaultFormatter": "charliermarsh.ruff",
        "editor.formatOnSave": true,
        "editor.codeActionsOnSave": {
            "source.fixAll.ruff": "explicit",
            "source.organizeImports.ruff": "explicit"
        }
    }
}
```

This configuration will:

- Format your code with Ruff when you save a file
- Fix linting issues automatically when possible
- Organize imports according to isort rules

#### Ruff Configuration

Ruff is configured in the `.ruff.toml` file

### Docker

This repository uses Docker throughput its lifecycle i.e. both for local development and the environments. A benefit of this is that environment variables & secrets are managed consistently throughout the lifecycle

See the `Dockerfile` and `compose.yml` for details

## Local development

### Setup & Configuration

Follow the convention below for environment variables and secrets in local development.

**Environment variables:** `.env` file in the project root.

**Compose directory:** The `compose/` directory contains helper scripts and environment configurations:
- `compose/floci/start.d/10-setup-resources.sh` - This script is used to set up the necessary AWS resources in the local Floci environment. It runs when the Floci container starts, ensuring that your local AWS environment is ready for development.

**Libraries:** Ensure the python virtual environment is configured and libraries are installed using `uv sync`, [as above](#python)

**Pre-Commit Hooks:** Ensure you install the pre-commit hooks, as above

### Development

This app can be run locally by either using the Docker Compose project or project scripts.

#### Using Docker Compose

To run the application using Docker Compose, you can use the following command:

```bash
docker compose up --build
```

If you want to enable hot-reloading, you can press the `w` key once the compose project is running to enable `watch` mode.

#### Using Project Scripts

To run the application using the project scripts, you can use the following command:

```bash
uv run --env-file .env mural-api-stub
```

### Testing

Ensure the python virtual environment is configured and libraries are installed using `uv sync`, [as above](#python)

Testing follows the [FastApi documented approach](https://fastapi.tiangolo.com/tutorial/testing/); using pytest & starlette.

To test the application run:

```bash
uv run pytest
```

## API endpoints

The stub exposes two separate surfaces.

**`/api/public/v1/**` emulates the real Mural API.** Shapes follow
[developers.mural.co](https://developers.mural.co/public/docs/oauth). Every mural endpoint
requires a bearer token — there is no way to turn that off.

| Endpoint                           | Method | Description                           |
| :--------------------------------- | :----- | :------------------------------------ |
| `/health`                          | GET    | Health check endpoint                 |
| `/api/public/v1/authorization/oauth2/` | GET | Fake consent step — 302s back with an authorization code |
| `/api/public/v1/authorization/oauth2/token` | POST | Token endpoint (`authorization_code` and `refresh_token` grants) |
| `/api/public/v1/users/me`          | GET    | The token holder's identity (needs `identity:read`) |
| `/api/public/v1/murals/{id}`       | GET    | Get a mural (board) (needs `murals:read`) |
| `/api/public/v1/murals/{id}/widgets` | GET  | Get widgets in a mural with pagination (needs `murals:read`) |
| `/docs`                            | GET    | Automatic API Swagger docs            |

**`/stub/v1/**` is the control plane.** These routes have no counterpart in the real Mural
API — they exist so the portal or a test script can configure the stub over HTTP. They are
unauthenticated, on the assumption the stub is only reachable from an internal network.

| Endpoint                           | Method | Description                           |
| :--------------------------------- | :----- | :------------------------------------ |
| `/stub/v1/users`                   | POST   | Register a stub user (idempotent on email) |
| `/stub/v1/users`                   | GET    | List registered users                 |
| `/stub/v1/users/{user_id}`         | DELETE | Remove a user                         |
| `/stub/v1/murals/{mural_id}/members/{user_id}` | PUT    | Grant a user access to a mural |
| `/stub/v1/murals/{mural_id}/members/{user_id}` | DELETE | Revoke that access            |
| `/stub/v1/murals/{mural_id}/members` | GET  | List a mural's members                |

### How identity and access work

The stub models *identity* faithfully even though it validates no credentials:

- **Nothing is seeded from fixtures.** Register users and grant murals at runtime through
  `/stub/v1`.
- **The authorize step picks the user.** Real Mural shows a consent screen; this stub never
  returns a UI (the portal renders its own mock consent screen). Instead you name the
  consenting user with the `stub_user` query parameter — an id or an email.
- **The chosen user is carried through.** The authorization code, and every access and
  refresh token minted from it, encode that user's id and granted scopes.
- **Mural access is open until you restrict it.** A mural with no members granted is
  readable by any authenticated user. Granting the first member switches it to
  allow-listed — from then on only granted users can read it. Revoking every member
  reopens it. This lets most tests and manual exploration skip membership setup
  entirely, while still making the 403 path testable when you need it.

### Example cURL requests

#### Health check

```bash
curl http://localhost:8085/health
```

Response (200):
```json
{"status": "ok"}
```

#### Register a user and grant them a mural

```bash
BASE=http://localhost:8085

USER=$(curl -s -X POST $BASE/stub/v1/users \
  -H 'Content-Type: application/json' \
  -d '{"email":"alice@example.com","firstName":"Alice"}' | jq -r .id)

curl -s -X PUT $BASE/stub/v1/murals/workspace1.board1/members/$USER
```

Registering returns the user (201), and is idempotent on `email` so setup scripts re-run
cleanly:

```json
{
  "id": "8f14e45fceea167a5a36dedd4bea2543",
  "email": "alice@example.com",
  "firstName": "Alice",
  "lastName": null,
  "type": "member",
  "createdOn": "2026-08-16T10:00:00Z"
}
```

Granting a mural returns 204. It is idempotent, and 404s if the user is not registered.

#### Authorize (fake consent)

Stands in for Mural's consent screen. Requires `client_id`, `redirect_uri`, `scope` and
`response_type=code`, exactly as Mural does, plus `stub_user` to say who is consenting.
PKCE parameters are accepted and ignored.

```bash
curl -s -i "$BASE/api/public/v1/authorization/oauth2/?client_id=c\
&redirect_uri=http://localhost:8086/connect/mural/callback\
&response_type=code&state=s1&scope=murals:read%20identity:read\
&stub_user=alice@example.com"
```

Response (302), with an empty body:
```
Location: http://localhost:8086/connect/mural/callback?code=eyJhbGci...&state=s1
```

Add `stub_response=json` to get the code back directly instead of a redirect. This is the
useful form for a portal driving the handshake server-side — the MCP callback expects an
`X-User-Id` header that a browser redirect cannot carry.

```json
{
  "code": "eyJhbGci...",
  "state": "s1",
  "redirect_uri": "http://localhost:8086/connect/mural/callback"
}
```

Failures redirect back with an `error` parameter ([RFC 6749 §4.1.2.1](https://www.rfc-editor.org/rfc/rfc6749#section-4.1.2.1); Mural does not document its own behaviour here) — `access_denied` for an unknown
`stub_user`, `invalid_scope`, `invalid_request`, `unsupported_response_type`. The exception
is a missing or malformed `redirect_uri`, which is a 400 because there is nowhere safe to
redirect to.

#### OAuth2 token

Accepts form-encoded or JSON bodies. Credentials are not validated; the code or refresh
token is what carries identity.

```bash
# authorization_code grant
curl -s -X POST $BASE/api/public/v1/authorization/oauth2/token \
  -d grant_type=authorization_code -d code=$CODE \
  -d redirect_uri=http://localhost:8086/connect/mural/callback \
  -d client_id=c -d client_secret=y
```

Response (200):
```json
{
  "access_token": "...",
  "refresh_token": "...",
  "token_type": "bearer",
  "expires_in": 900
}
```

```bash
# refresh_token grant
curl -s -X POST $BASE/api/public/v1/authorization/oauth2/token \
  -H 'Content-Type: application/json' \
  -d '{"grant_type":"refresh_token","refresh_token":"..."}'
```

Response (200) — note there is **no** `refresh_token`, matching Mural. Refresh tokens do
not expire and stay reusable, so the client keeps the one it already holds:
```json
{
  "access_token": "...",
  "token_type": "bearer",
  "expires_in": 900
}
```

Errors use the OAuth envelope (400):
```json
{
  "error": "unsupported_grant_type",
  "error_description": "Unsupported grant_type: 'client_credentials'"
}
```
`invalid_request` (missing parameter), `invalid_grant` (bad, expired, or mismatched code or
refresh token) and `unsupported_grant_type` are all possible.

#### Current user

```bash
curl -s -H "Authorization: Bearer $ACCESS" $BASE/api/public/v1/users/me
```

Response (200):
```json
{
  "value": {
    "id": "8f14e45fceea167a5a36dedd4bea2543",
    "email": "alice@example.com",
    "firstName": "Alice",
    "lastName": null,
    "type": "member",
    "createdOn": "2026-08-16T10:00:00Z"
  }
}
```

#### Get a mural

```bash
# Retrieve a mural by ID (using workspace.board format or default workspace)
curl -H "Authorization: Bearer $ACCESS" \
  http://localhost:8085/api/public/v1/murals/workspace1.board1
```

Response (200):
```json
{
  "value": {
    "id": "board1",
    "title": "Demo Board",
    ...
  }
}
```

Error (404):
```json
{
  "code": "MURAL_NOT_FOUND",
  "message": "Mural not found: workspace1.missing"
}
```

#### Get mural widgets

All examples need `-H "Authorization: Bearer $ACCESS"`, omitted below for brevity.

```bash
# Get all widgets in a mural
curl http://localhost:8085/api/public/v1/murals/workspace1.board1/widgets

# Get widgets with pagination (limit 10 per page)
curl "http://localhost:8085/api/public/v1/murals/workspace1.board1/widgets?limit=10"

# Get the next page using the cursor from the previous response
curl "http://localhost:8085/api/public/v1/murals/workspace1.board1/widgets?limit=10&next=10"

# Filter by widget type(s) (comma-separated)
curl "http://localhost:8085/api/public/v1/murals/workspace1.board1/widgets?type=sticky,text"

# Filter by parent ID (for nested widgets)
curl "http://localhost:8085/api/public/v1/murals/workspace1.board1/widgets?parentId=parent123"

# Combine filters and pagination
curl "http://localhost:8085/api/public/v1/murals/workspace1.board1/widgets?type=sticky&parentId=parent123&limit=5"
```

Response (200):
```json
{
  "value": [
    {
      "id": "widget1",
      "type": "sticky",
      "parentId": null,
      ...
    },
    {
      "id": "widget2",
      "type": "text",
      "parentId": "parent123",
      ...
    }
  ],
  "next": "2"
}
```

Error responses (400):
```json
{
  "code": "PAGINATION_INVALID",
  "message": "Invalid pagination token: abc"
}
```

```json
{
  "code": "LIMIT_INVALID",
  "message": "Invalid limit: 0"
}
```

Error (404):
```json
{
  "code": "MURAL_NOT_FOUND",
  "message": "Mural not found: workspace1.missing"
}
```

#### Auth error responses

These apply to every `/api/public/v1` endpoint other than the two OAuth ones.

Error (401) — no `Authorization: Bearer` header, or a token that is malformed, expired, or
signed with a different key:
```json
{
  "code": "UNAUTHORIZED",
  "message": "Missing or malformed bearer token"
}
```

Error (403) — the token is valid but was not granted the scope the route needs:
```json
{
  "code": "INSUFFICIENT_SCOPE",
  "message": "Token is missing the required scope: murals:read"
}
```

Error (403) — the mural has at least one member granted, and the token's user isn't
one of them:
```json
{
  "code": "FORBIDDEN",
  "message": "You do not have access to mural: workspace1.board1"
}
```

Existence is resolved before permission, so a mural that does not exist is a 404 rather
than a 403 — easier to debug, and the distinction costs nothing in a stub.

## Pointing mural-mcp at the stub

Set `MURAL_API_BASE` in `mural-mcp`'s `.env`; every other Mural setting follows from it.

```bash
MURAL_API_BASE=http://localhost:8085/api
```

Under Docker Compose this must be a container-reachable host rather than `localhost`. Note
also that `mural-mcp` defaults to `PORT=8086`, which collides with the host port this
project's `compose.yaml` maps — check the two before running them side by side.

Known friction worth being aware of:

- `mural-mcp`'s `/connect/mural/callback` depends on a principal, which in the default
  `REST_AUTH_MODE=trusted` means an `X-User-Id` header. A browser following this stub's 302
  sends no such header, so drive the callback server-side (this is what
  `stub_response=json` is for), or by hand:
  `curl -H "X-User-Id: dev@example.com" "localhost:8086/connect/mural/callback?code=…&state=…"`.
- `OAuthClient.exchange_code`/`refresh` call `raise_for_status()` without wrapping it, so a
  400 `invalid_grant` from this stub surfaces as a 500 rather than a clean error.
- `mural-mcp`'s VCR cassettes are pinned to `app.mural.co` URIs and are hand-written rather
  than recorded, so they will not replay against the stub.

## Custom Cloudwatch Metrics

Uses the [aws embedded metrics library](https://github.com/awslabs/aws-embedded-metrics-python). An example can be found in `metrics.py`

In order to make this library work in the environments, the environment variable `AWS_EMF_ENVIRONMENT=local` is set in the app config. This tells the library to use the local cloudwatch agent that has been configured in CDP, and uses the environment variables set up in CDP `AWS_EMF_AGENT_ENDPOINT`, `AWS_EMF_LOG_GROUP_NAME`, `AWS_EMF_LOG_STREAM_NAME`, `AWS_EMF_NAMESPACE`, `AWS_EMF_SERVICE_NAME`

## Pipelines

### Dependabot

We have added an example dependabot configuration file to the repository. You can enable it by renaming
the [.github/example.dependabot.yml](.github/example.dependabot.yml) to `.github/dependabot.yml`

### SonarCloud

Instructions for setting up SonarCloud can be found in [sonar-project.properties](./sonar-project.properties)

## Licence

THIS INFORMATION IS LICENSED UNDER THE CONDITIONS OF THE OPEN GOVERNMENT LICENCE found at:

<http://www.nationalarchives.gov.uk/doc/open-government-licence/version/3>

The following attribution statement MUST be cited in your products and applications when using this information.

> Contains public sector information licensed under the Open Government license v3

### About the licence

The Open Government Licence (OGL) was developed by the Controller of Her Majesty's Stationery Office (HMSO) to enable
information providers in the public sector to license the use and re-use of their information under a common open
licence.

It is designed to encourage use and re-use of information freely and flexibly, with only a few conditions.
