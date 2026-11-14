import pytest
from solomon_chat.domain.errors import InvalidMessageError
from solomon_chat.domain.message import Message


def test_valid_user_message():
    m = Message(role="user", content="Hello")
    assert m.role == "user"
    assert m.content == "Hello"


def test_assistant_role_is_allowed():
    assert Message(role="assistant", content="Hi").role == "assistant"


def test_content_is_trimmed():
    assert Message(role="user", content="  hi  ").content == "hi"


@pytest.mark.parametrize("bad", ["", "   ", "\n\t"])
def test_empty_content_is_rejected(bad):
    with pytest.raises(InvalidMessageError):
        Message(role="user", content=bad)


def test_max_length_is_allowed():
    Message(role="user", content="a" * 4000)


def test_too_long_is_rejected():
    with pytest.raises(InvalidMessageError):
        Message(role="user", content="a" * 4001)


@pytest.mark.parametrize("bad_role", ["admin", "", "USER"])
def test_invalid_role_is_rejected(bad_role):
    with pytest.raises(InvalidMessageError):
        Message(role=bad_role, content="Hello")