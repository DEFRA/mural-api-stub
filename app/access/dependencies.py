"""DI factories for the access slice.

This slice has no router of its own -- the mural, contents and stub routers all
share these -- so the factories live here rather than in a ``router.py``.
"""

import fastapi
import pymongo.asynchronous.database

from app.access import service, store
from app.common import mongo


def get_access_store(
    database: pymongo.asynchronous.database.AsyncDatabase = fastapi.Depends(
        mongo.get_db
    ),
) -> store.AccessStore:
    return store.AccessStore(database=database)


def get_access_service(
    access_store: store.AccessStore = fastapi.Depends(get_access_store),
) -> service.AccessService:
    return service.AccessService(access_store=access_store)
