import pydantic


class RegisterUserRequest(pydantic.BaseModel):
    """Body for registering a stub user. Idempotent on ``email``."""

    model_config = pydantic.ConfigDict(populate_by_name=True)

    email: str
    first_name: str | None = pydantic.Field(default=None, alias="firstName")
    last_name: str | None = pydantic.Field(default=None, alias="lastName")


class MembersResponse(pydantic.BaseModel):
    """The stub users granted access to a mural."""

    model_config = pydantic.ConfigDict(populate_by_name=True)

    mural_id: str = pydantic.Field(serialization_alias="muralId")
    members: list[str]
