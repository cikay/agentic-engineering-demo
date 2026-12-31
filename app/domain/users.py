import re
from dataclasses import dataclass
from uuid import UUID

USERNAME = re.compile(r"[a-z][a-z0-9_]{2,29}")


@dataclass(frozen=True)
class User:
    id: UUID
    username: str


class UsernameNotAllowed(Exception):
    def __init__(self) -> None:
        super().__init__(
            "a username has 3 to 30 characters, starts with a letter, "
            "and uses only lowercase letters a to z, digits and _"
        )


class UsernameTaken(Exception):
    def __init__(self) -> None:
        super().__init__("this username is already taken")


class UserNotFound(Exception):
    def __init__(self) -> None:
        super().__init__("this user does not exist")


def check_username(username: str) -> None:
    if not USERNAME.fullmatch(username):
        raise UsernameNotAllowed
