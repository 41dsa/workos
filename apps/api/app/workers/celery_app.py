"""Celery application entrypoint (wired when Task Engine lands)."""

from celery import Celery

from infrastructure.config.settings import get_settings

settings = get_settings()

celery_app = Celery(
    "workos",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)
