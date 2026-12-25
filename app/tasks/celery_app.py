from celery import Celery

from app.config import get_settings

app = Celery("suspended_messages", broker=get_settings().redis_url)
app.conf.update(
    timezone="UTC",
    task_ignore_result=True,
    broker_connection_retry_on_startup=True,
    beat_schedule={"test-job": {"task": "test_job", "schedule": 60}},
)


@app.task(name="test_job")
def test_job() -> str:
    """Show that the worker and the scheduler run jobs."""
    return "done"
