"""What a search asks for. Values are checked here, where they come in."""

from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


class SearchQuery(BaseModel):
    """Words to find, and which notes to look in."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    # The database cannot take a null character.
    words: str = Field(min_length=1, max_length=200, pattern=r"^[^\x00]*$")
    type_id: UUID | None = None
    # When the note was last edited. The start counts and the end does not.
    edited_from: AwareDatetime | None = None
    edited_before: AwareDatetime | None = None
    limit: int = Field(default=20, ge=1, le=50)
