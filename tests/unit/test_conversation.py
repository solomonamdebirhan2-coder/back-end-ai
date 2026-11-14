import pytest
from solomon_chat.domain.conversation import Conversation
from solomon_chat.domain.errors import DomainError, InvalidConversationError
from solomon_chat.domain.message import Message


def make(title="My chat"):
    return Conversation(id="c1", owner_id="u1", title=title)


def test_new_conversation_has_no_messages():
    c = make()
    assert c.id == "c1"
    assert c.owner_id == "u1"
    assert c.title == "My chat"
    assert c.messages == []


def test_messages_list_is_not_shared_between_conversations():
    a = make()
    b = make()
    a.add_message(Message(role="user", content="Hi"))
    assert b.messages == []


def test_title_is_trimmed():
    assert make("  Python help  ").title == "Python help"


@pytest.mark.parametrize("bad", ["", "   ", "\n"])
def test_empty_title_is_rejected(bad):
    with pytest.raises(InvalidConversationError):
        make(bad)


def test_title_of_100_characters_is_allowed():
    assert len(make("a" * 100).title) == 100


def test_title_of_101_characters_is_rejected():
    with pytest.raises(InvalidConversationError):
        make("a" * 101)


def test_add_message_keeps_order():
    c = make()
    first = Message(role="user", content="Hello")
    second = Message(role="assistant", content="Hi there")
    c.add_message(first)
    c.add_message(second)
    assert c.messages == [first, second]


def test_add_message_rejects_wrong_type():
    with pytest.raises(InvalidConversationError):
        make().add_message("not a message")


def test_rename_changes_title():
    c = make()
    c.rename("  New title  ")
    assert c.title == "New title"


def test_failed_rename_keeps_old_title():
    c = make("Old")
    with pytest.raises(InvalidConversationError):
        c.rename("   ")
    assert c.title == "Old"


def test_belongs_to_owner_only():
    c = make()
    assert c.belongs_to("u1") is True
    assert c.belongs_to("u2") is False


def test_conversation_error_is_a_domain_error():
    assert issubclass(InvalidConversationError, DomainError)


def test_conversation_accepts_200_messages():
    c = make()
    for _ in range(200):
        c.add_message(Message(role="user", content="Hi"))
    assert len(c.messages) == 200


def test_message_number_201_is_rejected():
    c = make()
    for _ in range(200):
        c.add_message(Message(role="user", content="Hi"))
    with pytest.raises(InvalidConversationError):
        c.add_message(Message(role="user", content="One more"))
    assert len(c.messages) == 200