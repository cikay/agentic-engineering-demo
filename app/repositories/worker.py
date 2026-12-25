from celery import Celery
from kombu.exceptions import OperationalError

from app.config import get_settings

# A separate client, because this layer must not import app.tasks.
client = Celery(broker=get_settings().redis_url)


def is_up() -> bool:
    """Ask the workers for an answer. The first answer is enough."""
    try:
        return bool(client.control.ping(timeout=get_settings().check_timeout_seconds, limit=1))
    except OperationalError:
        return False
