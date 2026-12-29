"""When two names may mean one thing. No database and no AI calls."""

# A note is named by its first line. A longer one is a sentence, not a name.
NAME_WORDS = 4


def words_of(name: str) -> tuple[str, ...]:
    """Capitals, spacing and a leading "the" do not make a different name."""
    words = tuple(name.casefold().split())
    return words[1:] if len(words) > 1 and words[0] == "the" else words


def same_name(first: str, second: str) -> bool:
    return words_of(first) == words_of(second)


def alike(first: str, second: str) -> bool:
    """The same, or every word of one is in the other: "Ada" and "Ada Okafor"."""
    one, two = set(words_of(first)), set(words_of(second))
    if max(len(one), len(two)) > NAME_WORDS:
        return words_of(first) == words_of(second)
    return bool(one and two) and (one <= two or two <= one)
