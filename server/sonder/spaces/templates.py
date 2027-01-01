"""Reads the built-in templates from their data files, and makes spaces of them."""

from pathlib import Path
from typing import Self

from pydantic import model_validator
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.service import Label, ensure_note_types
from sonder.spaces.schemas import (
    Block,
    Frozen,
    NewSpace,
    Space,
    Switches,
    TemplateName,
)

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


async def from_template(
    session: AsyncSession, owner: AccountId, new: NewSpace
) -> Space:
    """The space to store, with the note types its template names made."""
    template = load_template(new.template)
    # One of each name, as a block lists a type once.
    names = tuple(dict.fromkeys((*template.note_types, *new.kinds)))
    types = await ensure_note_types(session, owner, names)
    separate = new.keep_separate
    return Space(
        kept_separate=template.keep_separate if separate is None else separate,
        id=new.id,
        name=new.name,
        template=new.template,
        switches=template.switches if new.switches is None else new.switches,
        blocks=tuple(
            Block(note_type_id=types[name])
            for name in dict.fromkeys((*template.blocks, *new.kinds))
        ),
        description=new.description,
    )
