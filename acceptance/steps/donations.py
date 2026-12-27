"""Steps for features/003-donate-to-pool.

What the app must provide:
- POST /donations with {"user_id": "...", "amount": "50"}: 201 with {"id", "amount"}, or an
  error with {"detail": "<message>"}: 422 for an amount that is not allowed or not text, 404 for
  a user ID that is unknown or missing
- GET /pool: 200 with {"amount"}
- GET /donations: 200 with a list of {"id", "username", "amount", "created_at"}, newest first
- amounts in answers are text with 2 decimal places, for example "50.00"
- a table "donations". The app saves the donation there before it changes the pool
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from acceptance.handlers import step
from acceptance.steps.users import Users
from acceptance.world import World

Answer = tuple[int, Any]  # HTTP status and JSON

# Error message -> HTTP status
REFUSED = {
    "an amount is more than 0 and at most 1,000,000, with at most 2 decimal places": 422,
    "an amount must be text": 422,
    "this user does not exist": 404,
}


@dataclass
class Donations:
    answers: list[Answer] = field(default_factory=list)  # one per donation


def donate(world: World, body: dict) -> Answer:
    return world.request("POST", "/donations", body)


def donate_as(world: World, username: str, amount: str) -> Answer:
    return donate(world, {"user_id": world.data(Users).ids[username], "amount": amount})


def assert_accepted(answer: Answer) -> None:
    assert answer[0] == 201, f"the donation was not accepted: {answer}"


def assert_details(body: dict, amount: str) -> None:
    assert set(body) == {"id", "amount"}, body
    assert UUID(body["id"]), body
    assert body["amount"] == amount, body


def donation_list(world: World) -> list[dict]:
    status, donations = world.request("GET", "/donations")
    assert status == 200, f"the list of donations did not open: {status} {donations}"
    return donations


# Given


@step(r'"([^"]*)" donated (\S+)')
def donated(world: World, username: str, amount: str) -> None:
    answer = donate_as(world, username, amount)
    assert_accepted(answer)
    assert_details(answer[1], f"{Decimal(amount):.2f}")  # 20.5 -> "20.50"
    world.data(Donations).answers.append(answer)


@step(r'"([^"]*)" made (\d+) donations, with the amounts 1 to (\d+)')
def donated_many(world: World, username: str, count: str, last: str) -> None:
    assert count == last, "the number of donations and the last amount must be the same"
    for amount in range(1, int(last) + 1):
        donated(world, username, str(amount))


# When


@step(r'"([^"]*)" donates (\S+)')
def donates(world: World, username: str, amount: str) -> None:
    world.data(Donations).answers.append(donate_as(world, username, amount))


@step('"([^"]*)" donates without an amount')
def donates_without_amount(world: World, username: str) -> None:
    body = {"user_id": world.data(Users).ids[username]}
    world.data(Donations).answers.append(donate(world, body))


@step(r'"([^"]*)" donates (\d+) as a number, not as text')
def donates_number(world: World, username: str, amount: str) -> None:
    body = {"user_id": world.data(Users).ids[username], "amount": int(amount)}
    world.data(Donations).answers.append(donate(world, body))


@step(r"someone donates (\S+) with a user ID that is not registered")
def unknown_user_donates(world: World, amount: str) -> None:
    body = {"user_id": str(uuid4()), "amount": amount}
    world.data(Donations).answers.append(donate(world, body))


@step(r'someone donates (\S+) with the user ID "([^"]*)"')
def donates_with_user_id(world: World, amount: str, user_id: str) -> None:
    world.data(Donations).answers.append(donate(world, {"user_id": user_id, "amount": amount}))


@step(r"someone donates (\S+) without a user ID")
def donates_without_user(world: World, amount: str) -> None:
    world.data(Donations).answers.append(donate(world, {"amount": amount}))


@step(r"the (\d+) users donate (\S+) each at the same time")
def donate_together(world: World, count: str, amount: str) -> None:
    usernames = list(world.data(Users).ids)
    assert len(usernames) == int(count)
    with ThreadPoolExecutor(len(usernames)) as pool:
        # Without this, one request can finish before the others arrive.
        with world.hold_saves("donations"):
            requests = [pool.submit(donate_as, world, name, amount) for name in usernames]
            world.wait_for_saves("donations", len(usernames))
        world.data(Donations).answers = [request.result() for request in requests]


@step("someone opens the pool")
def open_pool(world: World) -> None:
    world.request("GET", "/pool")


@step("someone opens the list of donations")
def open_list(world: World) -> None:
    world.request("GET", "/donations")


# Then. These steps open the pool and the list again, so they always check the newest data.


@step("the donation is accepted")
def donation_accepted(world: World) -> None:
    assert_accepted(world.data(Donations).answers[-1])


@step(r"the donor gets a donation ID and the amount (\S+)")
def donation_details(world: World, amount: str) -> None:
    assert_details(world.data(Donations).answers[-1][1], amount)


@step(r"the (\d+) donations have different donation IDs")
def different_ids(world: World, count: str) -> None:
    answers = world.data(Donations).answers
    for answer in answers:
        assert_accepted(answer)
    assert len({body["id"] for _, body in answers}) == int(count), answers


@step('the donation is refused with "([^"]*)"')
def donation_refused(world: World, message: str) -> None:
    answer = world.data(Donations).answers[-1]
    expected = (REFUSED[message], {"detail": message})
    assert answer == expected, f"expected {expected}, got {answer}"


@step(r"all (\d+) donations are accepted")
def all_accepted(world: World, count: str) -> None:
    answers = world.data(Donations).answers
    assert len(answers) == int(count), answers
    for answer in answers:
        assert_accepted(answer)


@step(r"the pool amount is (\S+)")
def pool_amount(world: World, amount: str) -> None:
    answer = world.request("GET", "/pool")
    expected = (200, {"amount": amount})
    assert answer == expected, f"expected {expected}, got {answer}"


@step("the list is empty")
def list_empty(world: World) -> None:
    donations = donation_list(world)
    assert donations == [], donations


@step(r"the list shows (\d+) donations?")
def list_length(world: World, count: str) -> None:
    donations = donation_list(world)
    assert len(donations) == int(count), donations


@step(r'donation (\d+) in the list is (\S+) from "([^"]*)"')
def list_item(world: World, position: str, amount: str, username: str) -> None:
    donation = donation_list(world)[int(position) - 1]
    assert (donation["amount"], donation["username"]) == (amount, username), donation


@step("each donation in the list shows its ID and the time it was created, in UTC")
def list_ids_and_times(world: World) -> None:
    donations = donation_list(world)
    expected = [body["id"] for _, body in reversed(world.data(Donations).answers)]
    assert [donation["id"] for donation in donations] == expected, donations
    for donation in donations:
        created_at = datetime.fromisoformat(donation["created_at"])
        assert created_at.utcoffset() == timedelta(0), f"the time is not in UTC: {donation}"
        # The clocks of the test and of Docker can be a little different.
        assert abs(datetime.now(UTC) - created_at) < timedelta(minutes=5), donation


@step("the list does not show any user ID")
def list_without_user_ids(world: World) -> None:
    for donation in donation_list(world):
        assert set(donation) == {"id", "username", "amount", "created_at"}, donation
        for user_id in world.data(Users).ids.values():
            assert user_id not in donation.values(), donation
