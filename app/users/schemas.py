import datetime

import pydantic


class StubUser(pydantic.BaseModel):
    """A registered stub Mural user.

    Field names mirror the real Mural user payload so ``/users/me`` responses
    look like the vendor's.
    """

    model_config = pydantic.ConfigDict(populate_by_name=True)

    id: str
    email: str
    first_name: str | None = pydantic.Field(default=None, alias="firstName")
    last_name: str | None = pydantic.Field(default=None, alias="lastName")
    type: str = "member"
    created_on: datetime.datetime = pydantic.Field(alias="createdOn")


class UserResponse(pydantic.BaseModel):
    """Mural wraps single resources in a ``value`` envelope."""

    value: StubUser
