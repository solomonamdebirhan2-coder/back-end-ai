import pytest
from solomon_chat.domain.errors import DomainError, InvalidUserError
from solomon_chat.domain.user import User


def make(email="Amara@Example.com"):
    return User(id="u1", email=email, password_hash="hashed-value")


def test_valid_user():
    u = make()
    assert u.id == "u1"
    assert u.password_hash == "hashed-value"


def test_email_is_trimmed_and_lowercased():
    assert make("  Amara@Example.COM ").email == "amara@example.com"


@pytest.mark.parametrize(
    "bad",
    ["", "   ", "no-at-sign", "a@b", "@example.com", "a@@example.com", "a b@example.com"],
)
def test_invalid_email_is_rejected(bad):
    with pytest.raises(InvalidUserError):
        make(bad)


def test_email_longer_than_254_is_rejected():
    with pytest.raises(InvalidUserError):
        make("a" * 250 + "@x.com")


def test_empty_password_hash_is_rejected():
    with pytest.raises(InvalidUserError):
        User(id="u1", email="a@b.com", password_hash="   ")


def test_empty_id_is_rejected():
    with pytest.raises(InvalidUserError):
        User(id="", email="a@b.com", password_hash="x")


def test_repr_does_not_show_password_hash():
    assert "hashed-value" not in repr(make())


def test_user_error_is_a_domain_error():
    assert issubclass(InvalidUserError, DomainError)
def test_local_part_of_64_is_allowed():
    email = "a" * 64 + "@example.com"
    assert make(email).email == email


def test_local_part_of_65_is_rejected():
    with pytest.raises(InvalidUserError):
        make("a" * 65 + "@example.com")