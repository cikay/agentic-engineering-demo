from app.tasks import celery_app


def test_job_finishes():
    assert celery_app.test_job() == "done"


def test_scheduler_starts_the_test_job_every_minute_in_utc():
    entry = celery_app.app.conf.beat_schedule["test-job"]
    assert entry["task"] == celery_app.test_job.name == "test_job"
    assert entry["schedule"] == 60
    assert entry["options"] == {"expires": 60}
    assert celery_app.app.conf.timezone == "UTC"
