"""Steps for features/002-register-user.

What the app must provide:
- POST /users with {"username": "..."}: 201 with {"id", "username"}, or an error with
  {"detail": "<message>"}: 409 for a taken username, 422 for one that is not allowed
- a table "users" with the columns id and username
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from acceptance.handlers import step
from acceptance.world import World

Answer = tuple[int, dict]  # HTTP status and JSON

ACCEPTED = 201
# Error message -> HTTP status
REFUSED = {
    "this username is already taken": 409,
    "a username has 3 to 30 characters, starts with a letter, "
    "and uses only lowercase letters a to z, digits and _": 422,
}


@dataclass
class Users:
    answers: list[Answer] = field(default_factory=list)  # one per registration
    ids: dict[str, str] = field(default_factory=dict)  # username -> user ID, from the setup


def register(world: World, body: dict) -> Answer:
    return world.request("POST", "/users", body)


def user_count(world: World) -> int:
    return int(world.sql("SELECT count(*) FROM users"))


def saved_id(world: World, username: str) -> str:
    return world.sql(f"SELECT id FROM users WHERE username = '{username}'")


def assert_accepted(answer: Answer) -> None:
    assert answer[0] == ACCEPTED, f"the registration was not accepted: {answer}"


def assert_refused(answer: Answer, message: str) -> None:
    expected = (REFUSED[message], {"detail": message})
    assert answer == expected, f"expected {expected}, got {answer}"


@step("there are no registered users")
def no_users(world: World) -> None:
    if not world.data(Users).answers:  # used as a precondition
        world.shared_app()
    assert user_count(world) == 0


@step('"([^"]*)" is registered')
def user_exists(world: World, username: str) -> None:
    users = world.data(Users)
    if not users.ids:  # the first user of this test
        world.shared_app()
    answer = register(world, {"username": username})
    assert_accepted(answer)
    users.ids[username] = str(answer[1]["id"])


@step(r"(\d+) users are registered")
def users_exist(world: World, count: str) -> None:
    for number in range(1, int(count) + 1):
        user_exists(world, f"user_{number}")


@step('a new user registers as "([^"]*)"')
def register_user(world: World, username: str) -> None:
    world.data(Users).answers.append(register(world, {"username": username}))


@step("a new user registers without a username")
def register_without_username(world: World) -> None:
    world.data(Users).answers.append(register(world, {}))


@step(r'(\d+) people register as "([^"]*)" at the same time')
def register_together(world: World, count: str, username: str) -> None:
    people = int(count)
    with ThreadPoolExecutor(people) as pool:
        # Without this, one request can finish before the others arrive.
        with world.hold_saves("users"):
            requests = [pool.submit(register, world, {"username": username}) for _ in range(people)]
            world.wait_for_saves("users", people)
        world.data(Users).answers = [request.result() for request in requests]


@step("the registration is accepted")
def registration_accepted(world: World) -> None:
    assert_accepted(world.data(Users).answers[-1])


@step('the user gets a user ID and the username "([^"]*)"')
def user_details(world: World, username: str) -> None:
    body = world.data(Users).answers[-1][1]
    assert body["username"] == username, body
    assert body["id"], body
    assert saved_id(world, username) == str(body["id"])


@step(r"the (\d+) users have different user IDs")
def different_ids(world: World, count: str) -> None:
    answers = world.data(Users).answers
    for answer in answers:
        assert_accepted(answer)
    assert len({body["id"] for _, body in answers}) == int(count)


@step(r"there is (\d+) registered user")
def registered_users(world: World, count: str) -> None:
    assert user_count(world) == int(count)


@step('the registration is refused with "([^"]*)"')
def registration_refused(world: World, message: str) -> None:
    assert_refused(world.data(Users).answers[-1], message)


@step('the user ID of "([^"]*)" is unchanged')
def user_id_unchanged(world: World, username: str) -> None:
    assert saved_id(world, username) == world.data(Users).ids[username]


@step(r"exactly (\d+) registration is accepted")
def accepted_count(world: World, count: str) -> None:
    answers = world.data(Users).answers
    assert len([a for a in answers if a[0] == ACCEPTED]) == int(count), answers


@step(r'the other (\d+) registrations are refused with "([^"]*)"')
def others_refused(world: World, count: str, message: str) -> None:
    refused = [a for a in world.data(Users).answers if a[0] != ACCEPTED]
    assert len(refused) == int(count), refused
    for answer in refused:
        assert_refused(answer, message)
