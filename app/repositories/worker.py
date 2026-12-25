import redis
from celery import Celery
from kombu.exceptions import OperationalError

from app.config import get_settings

# A separate client, because this layer must not import app.tasks.
client = Celery(broker=get_settings().redis_url)
# Do not share connections. With Celery's limit of 10, many checks at the same time
# wait for each other or fail.
client.conf.broker_pool_limit = None


def is_up() -> bool:
    """Ask the workers for an answer. The first answer is enough."""
    timeout = get_settings().check_timeout_seconds
    try:
        return bool(client.control.ping(timeout=timeout, limit=1))
    except (OperationalError, redis.RedisError):
        return False
