"""Reads the built-in templates from their data files."""

from pathlib import Path
from typing import Self

from pydantic import model_validator

from sonder.notes.service import Label
from sonder.spaces.schemas import Frozen, Switches, TemplateName

FOLDER = Path(__file__).with_name("template_files")


class Template(Frozen):
    """What a new space starts with. Blocks name the note types they list."""

    note_types: tuple[Label, ...]
    blocks: tuple[Label, ...]
    switches: Switches
    keep_separate: bool

    @model_validator(mode="after")
    def blocks_list_its_own_types(self) -> Self:
        if not set(self.blocks) <= set(self.note_types):
            raise ValueError("A block lists a type the template does not create.")
        return self


def load_template(name: TemplateName) -> Template:
    text = (FOLDER / f"{name.value}.json").read_text(encoding="utf-8")
    return Template.model_validate_json(text)
