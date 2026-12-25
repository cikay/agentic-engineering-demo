from app.domain.users import User, UsernameTaken, check_username
from app.repositories import users


def register_user(username: str) -> User:
    check_username(username)
    user = users.add(username)
    if user is None:
        raise UsernameTaken
    return user
