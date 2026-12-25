import redis

from app.config import get_settings

client = redis.Redis.from_url(
    get_settings().redis_url,
    socket_connect_timeout=get_settings().check_timeout_seconds,
    socket_timeout=get_settings().check_timeout_seconds,
)


def is_up() -> bool:
    try:
        return bool(client.ping())
    except redis.RedisError:
        return False
