"""Steps for features/004-send-message.

What the app must provide:
- POST /messages with {"user_id": "...", "text": "hello"}: 201 with {"reply": "..."}, or an
  error with {"detail": "<message>"}: 422 for a text that is not allowed or not text, 404 for a
  user ID that is unknown or missing, 429 for a user who hit the limit
- a table "messages" with the columns user_id, text and created_at. The app uses created_at
  to find the messages of today

The day changes at 00:00 UTC. A test that runs at exactly that moment can fail.
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from uuid import uuid4

from acceptance.handlers import step
from acceptance.steps.users import Users
from acceptance.world import World

Answer = tuple[int, dict]  # HTTP status and JSON

ACCEPTED = (201, {"reply": "your message is received"})
# Error message -> HTTP status
REFUSED = {
    "you hit your limit": 429,
    "this user does not exist": 404,
    "a message has 1 to 500 characters and is not only spaces": 422,
    "a message must be text": 422,
}
MOST_MESSAGES = 60  # more than any scenario needs
START_OF_TODAY = "date_trunc('day', now(), 'UTC')"


@dataclass
class Messages:
    answers: list[Answer] = field(default_factory=list)  # one per message in the When steps


def send(world: World, body: dict) -> Answer:
    return world.request("POST", "/messages", body)


def send_as(world: World, username: str, text: str) -> Answer:
    return send(world, {"user_id": world.data(Users).ids[username], "text": text})


def assert_accepted(answer: Answer) -> None:
    assert answer == ACCEPTED, f"expected {ACCEPTED}, got {answer}"


def assert_refused(answer: Answer, message: str) -> None:
    expected = (REFUSED[message], {"detail": message})
    assert answer == expected, f"expected {expected}, got {answer}"


def send_together(world: World, usernames: list[str]) -> None:
    """Send one message for each username in the list, all at the same time."""
    with ThreadPoolExecutor(len(usernames)) as pool:
        # Without this, one request can finish before the others arrive.
        with world.hold_saves("messages"):
            requests = [pool.submit(send_as, world, name, "hello") for name in usernames]
            world.wait_for_blocked(len(usernames))
        world.data(Messages).answers = [request.result() for request in requests]


def move_messages(world: World, username: str, count: str, time: str) -> None:
    """Change the time of all messages of this user."""
    user_id = world.data(Users).ids[username]
    result = world.sql(f"UPDATE messages SET created_at = {time} WHERE user_id = '{user_id}'")
    assert result == f"UPDATE {count}", result


# Given


@step(r'"([^"]*)" sent (\d+) messages?')
def sent(world: World, username: str, count: str) -> None:
    for _ in range(int(count)):
        assert_accepted(send_as(world, username, "hello"))


@step(r'"([^"]*)" sent (\d+) messages? yesterday at 23:59 UTC')
def sent_yesterday(world: World, username: str, count: str) -> None:
    sent(world, username, count)
    move_messages(world, username, count, f"{START_OF_TODAY} - interval '1 second'")


@step(r'"([^"]*)" sent (\d+) messages? today at 00:00 UTC')
def sent_at_start_of_today(world: World, username: str, count: str) -> None:
    sent(world, username, count)
    move_messages(world, username, count, START_OF_TODAY)


# When


@step('"([^"]*)" sends the message "([^"]*)"')
def sends(world: World, username: str, text: str) -> None:
    world.data(Messages).answers.append(send_as(world, username, text))


@step('"([^"]*)" sends messages until one is refused')
def sends_until_refused(world: World, username: str) -> None:
    answers = world.data(Messages).answers
    for _ in range(MOST_MESSAGES):
        answers.append(send_as(world, username, "hello"))
        if answers[-1] != ACCEPTED:
            return
    raise AssertionError(f"{MOST_MESSAGES} messages were accepted, and none was refused")


@step(r'"([^"]*)" sends a message with (\d+) characters')
def sends_with_length(world: World, username: str, length: str) -> None:
    # "ş" is 1 character but 2 bytes, so this finds an app that counts bytes.
    world.data(Messages).answers.append(send_as(world, username, "ş" * int(length)))


@step('"([^"]*)" sends a message with only spaces')
def sends_only_spaces(world: World, username: str) -> None:
    world.data(Messages).answers.append(send_as(world, username, "   "))


@step('"([^"]*)" sends a message with no text')
def sends_without_text(world: World, username: str) -> None:
    body = {"user_id": world.data(Users).ids[username]}
    world.data(Messages).answers.append(send(world, body))


@step(r'"([^"]*)" sends the number (\d+) as a message, not as text')
def sends_number(world: World, username: str, number: str) -> None:
    body = {"user_id": world.data(Users).ids[username], "text": int(number)}
    world.data(Messages).answers.append(send(world, body))


@step("someone sends a message with a user ID that is not registered")
def unknown_user_sends(world: World) -> None:
    world.data(Messages).answers.append(send(world, {"user_id": str(uuid4()), "text": "hello"}))


@step('someone sends a message with the user ID "([^"]*)"')
def sends_with_user_id(world: World, user_id: str) -> None:
    world.data(Messages).answers.append(send(world, {"user_id": user_id, "text": "hello"}))


@step("someone sends a message without a user ID")
def sends_without_user(world: World) -> None:
    world.data(Messages).answers.append(send(world, {"text": "hello"}))


@step(r'"([^"]*)" sends (\d+) messages at the same time')
def one_user_sends_together(world: World, username: str, count: str) -> None:
    send_together(world, [username] * int(count))


@step(r"the (\d+) users send one message each at the same time")
def users_send_together(world: World, count: str) -> None:
    usernames = list(world.data(Users).ids)
    assert len(usernames) == int(count)
    send_together(world, usernames)


# Then


@step('the user gets the reply "([^"]*)"')
def reply(world: World, text: str) -> None:
    answer = world.data(Messages).answers[-1]
    expected = (201, {"reply": text})
    assert answer == expected, f"expected {expected}, got {answer}"


@step('the (?:last )?message is refused with "([^"]*)"')
def message_refused(world: World, message: str) -> None:
    assert_refused(world.data(Messages).answers[-1], message)


@step(r'the other (\d+) messages are refused with "([^"]*)"')
def others_refused(world: World, count: str, message: str) -> None:
    refused = [answer for answer in world.data(Messages).answers if answer != ACCEPTED]
    assert len(refused) == int(count), refused
    for answer in refused:
        assert_refused(answer, message)


@step(r"(\d+) messages? (?:is|are) accepted")
def accepted_count(world: World, count: str) -> None:
    answers = world.data(Messages).answers
    assert answers.count(ACCEPTED) == int(count), answers


@step(r"(\d+) messages? (?:is|are) saved")
def saved_count(world: World, count: str) -> None:
    saved = world.sql("SELECT count(*) FROM messages")
    assert saved == count, f"expected {count} saved messages, got {saved}"


@step('the message "([^"]*)" from "([^"]*)" is saved')
def message_saved(world: World, text: str, username: str) -> None:
    user_id = world.data(Users).ids[username]
    saved = world.sql(f"SELECT text FROM messages WHERE user_id = '{user_id}'")
    assert saved == text, f"expected the message {text!r}, got {saved!r}"
