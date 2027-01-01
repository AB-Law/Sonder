"""A zip whose list of files is too big is refused before it is read (HOST-16)."""

from pathlib import Path
from zipfile import ZipFile

import pytest

from sonder.library import zip_gate
from sonder.library.folder_import_schemas import ZipTooLargeError
from sonder.library.folder_zip import count_markdown


def zip_of(folder: Path, files: int) -> Path:
    made = folder / "folder.zip"
    with ZipFile(made, "w") as archive:
        for number in range(files):
            archive.writestr(f"{number}.md", "words")
    return made


def test_an_ordinary_zip_passes(tmp_path: Path) -> None:
    assert count_markdown(zip_of(tmp_path, 50)) == 50


def test_a_list_too_big_to_hold_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(zip_gate, "MAX_READ_BYTES", 1000)
    made = zip_of(tmp_path, 50)

    with pytest.raises(ZipTooLargeError):
        count_markdown(made)
