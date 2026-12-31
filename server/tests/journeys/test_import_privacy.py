"""IMP-3: where imported words go, down to what reaches each model."""

from collections.abc import AsyncGenerator, Callable
from io import BytesIO
from zipfile import ZipFile

import pytest

from sonder.library.folder_import_service import FolderImports
from tests.accounts_in_database import OWNER
from tests.journeys.conftest import Journey
from tests.journeys.copy_of_sonder import Sonder

pytestmark = pytest.mark.integration

Run = Callable[[Journey], None]


async def _zip(files: dict[str, str]) -> AsyncGenerator[bytes]:
    made = BytesIO()
    with ZipFile(made, "w") as archive:
        for name, words in files.items():
            archive.writestr(name, words)
    yield made.getvalue()


async def _import(
    sonder: Sonder, files: dict[str, str], *, cloud_allowed: bool
) -> None:
    imports = FolderImports(sonder.database, sonder.settings.files_dir)
    await imports.start(OWNER, "notes.zip", _zip(files), cloud_allowed=cloud_allowed)
    await sonder.work()


def test_imp_3_without_the_box_no_imported_note_reaches_the_cloud(
    journey: Run,
) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.add_key()
        files = {
            "Story.md": "Priya plays the violin.",
            "2024-03-04.md": "Sam went to Leeds.",
        }

        await _import(sonder, files, cloud_allowed=False)

        assert sonder.companies.hosts == []
        read_at_home = sonder.ollama.model.all_text()
        assert "violin" in read_at_home
        assert "Leeds" in read_at_home

    journey(steps)


def test_with_the_box_an_idea_may_go_out_and_a_journal_page_may_not(
    journey: Run,
) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.add_key()
        files = {
            "Tale.md": "Asha plays chess.",
            "2024-05-06.md": "Ravi sold the boat.",
        }

        await _import(sonder, files, cloud_allowed=True)

        sent = sonder.companies.model.all_text()
        assert "chess" in sent
        assert "boat" not in sent

    journey(steps)
