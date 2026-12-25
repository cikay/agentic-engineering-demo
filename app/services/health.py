from app.domain.health import Health
from app.repositories import cache, database, worker


def get_health() -> Health:
    redis_up = cache.is_up()
    return Health(
        {
            "postgresql": database.is_up(),
            "redis": redis_up,
            # The worker gets its jobs through Redis, so it cannot answer without it.
            "worker": redis_up and worker.is_up(),
        }
    )
