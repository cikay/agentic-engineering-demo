from celery import Celery

from app.config import get_settings

app = Celery("suspended_messages", broker=get_settings().redis_url)
app.conf.update(
    timezone="UTC",
    task_ignore_result=True,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        # If the worker was stopped, it skips jobs older than 60 seconds when it starts again.
        "test-job": {"task": "test_job", "schedule": 60, "options": {"expires": 60}},
    },
)


@app.task(name="test_job")
def test_job() -> str:
    """Show that the worker and the scheduler run jobs."""
    return "done"
