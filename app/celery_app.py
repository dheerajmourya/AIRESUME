from celery import Celery

celery_app = Celery(
    "alresume",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/1",
    include=["app.celery_tasks.auto_apply"],  # ?? IMPORTANT
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

# ?? keep this (extra safety)
from app.celery_tasks import auto_apply
