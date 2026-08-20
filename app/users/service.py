import uuid

from app.users import errors, schemas, store


class UserService:
    """Application service for the stub user registry."""

    def __init__(self, user_store: store.UserStore) -> None:
        self._store = user_store

    async def register(
        self,
        email: str,
        first_name: str | None = None,
        last_name: str | None = None,
    ) -> schemas.StubUser:
        """Register a user, returning the existing one if the email is taken.

        Idempotency on email keeps portal and test setup scripts re-runnable.
        """

        existing = await self._store.get_by_email(email)

        if existing is not None:
            return existing

        return await self._store.create(
            user_id=uuid.uuid4().hex,
            email=email,
            first_name=first_name,
            last_name=last_name,
        )

    async def resolve(self, identifier: str) -> schemas.StubUser:
        """Look a user up by id or by email, raising if neither matches.

        Callers pass whichever is convenient -- the authorize endpoint's
        ``stub_user`` parameter accepts both.
        """

        user = await self._store.get_by_id(identifier)

        if user is None:
            user = await self._store.get_by_email(identifier)

        if user is None:
            raise errors.UserNotFoundError(identifier)

        return user

    async def get(self, user_id: str) -> schemas.StubUser:
        user = await self._store.get_by_id(user_id)

        if user is None:
            raise errors.UserNotFoundError(user_id)

        return user

    async def list_all(self) -> list[schemas.StubUser]:
        return await self._store.list_all()

    async def delete(self, user_id: str) -> None:
        if not await self._store.delete(user_id):
            raise errors.UserNotFoundError(user_id)
