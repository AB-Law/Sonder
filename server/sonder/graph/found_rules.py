"""When two found names count as the same. No database and no AI calls."""


def name_key(name: str) -> str:
    """Capitals and spacing do not make a different name."""
    return " ".join(name.split()).casefold()
