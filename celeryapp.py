from celery import Celery
from celery.schedules import crontab
import os
import ssl
import db

db.init()

redis_url = os.getenv("REDIS_URL")
#if redis_url.startswith("redis://"):
#    redis_url = redis_url.replace("redis://", "rediss://", 1)

app = Celery(
    "celery_app",
    broker=redis_url,
    backend=redis_url,
)

app.conf.beat_schedule = {
    "sync-at-midnight": {
        "task": "tasks.update_demand",
        "schedule": crontab(minute=0, hour=0),
    }
}

app.conf.update(
    imports=["tasks.update_demand"],
    broker_pool_limit=1,
    redis_max_connections=10,
    task_ignore_result=True,
    broker_use_ssl=dict(
        ssl_cert_reqs=ssl.CERT_NONE
    ),
    redis_backend_use_ssl=dict(
        ssl_cert_reqs=ssl.CERT_NONE
    )
)