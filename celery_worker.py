import os
from celery import Celery
from dotenv import load_dotenv

from logging_config import configure_logging

load_dotenv()
configure_logging()

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
EMAIL_QUEUE = os.environ.get("EMAIL_QUEUE", "email-queue")
OTHER_QUEUE = os.environ.get("OTHER_QUEUE", "other-queue")

celery_app = Celery(
    'furnitureapp',
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=['tasks.email_tasks', 'tasks.other_tasks']
)

celery_app.conf.task_queues = (
    {
        'name': EMAIL_QUEUE,
        'exchange': EMAIL_QUEUE,
        'routing_key': EMAIL_QUEUE
    },
    {
        'name': OTHER_QUEUE,
        'exchange': OTHER_QUEUE,
        'routing_key': OTHER_QUEUE
    }
)

celery_app.conf.task_default_queue = EMAIL_QUEUE
celery_app.conf.task_routes = {
    'tasks.email_tasks.send_welcome_email': {'queue': EMAIL_QUEUE},
    # Add more routes for other tasks as needed
}

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_acks_late=True,  # Ensures tasks are acknowledged after completion
    worker_prefetch_multiplier=1,  # For fair task distribution
    broker_transport_options={'visibility_timeout': 3600},
)
