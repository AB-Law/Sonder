import pytest

from sonder.accounts.passwords import (
    check_new_password,
    hash_password,
    password_matches,
)
from sonder.accounts.schemas import Credentials, PasswordLengthError
from sonder.accounts.tokens import new_token, token_hash


def test_acct_1_a_password_is_stored_as_a_salted_argon2_hash() -> None:
    first = hash_password("correct horse battery")
    second = hash_password("correct horse battery")

    assert first.startswith("$argon2id$")
    assert first != second
    assert password_matches(first, "correct horse battery")
    assert not password_matches(first, "correct horse batterz")


@pytest.mark.parametrize("length", [0, 14, 1025])
def test_acct_2_a_new_password_of_the_wrong_length_is_refused(length: int) -> None:
    with pytest.raises(PasswordLengthError):
        check_new_password("x" * length)


def test_acct_3_a_password_does_not_show_when_printed() -> None:
    credentials = Credentials.model_validate(
        {"email": " Me@Example.com ", "password": "correct horse battery"}
    )

    assert "horse" not in repr(credentials)
    assert credentials.email == "me@example.com"


def test_acct_4_each_sign_in_gets_its_own_token() -> None:
    first, second = new_token(), new_token()

    assert first != second
    assert token_hash(first) != token_hash(second)
