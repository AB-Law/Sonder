"""Adds the routes for images and export."""

from fastapi import FastAPI

from sonder.api.export import export_router
from sonder.api.images import image_refused, images_router
from sonder.database.service import Database
from sonder.library.service import Exports, ImageError, Images
from sonder.library.storage_service import Storage
from sonder.settings import Settings


def add_library_routes(
    app: FastAPI, database: Database, settings: Settings, storage: Storage
) -> None:
    app.add_exception_handler(ImageError, image_refused)
    app.include_router(images_router(Images(database, settings.files_dir), storage))
    app.include_router(export_router(Exports(database, settings.files_dir)))
