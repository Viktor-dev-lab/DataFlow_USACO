import os
from celery import Celery

REDIS_URL = os.getenv("CELERY_BROKER_URL", "redis://default:root123@localhost:6380/0")

app = Celery(
    'cp_crawler_app',
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=['workers.crawl_worker', 'workers.ai_worker']
)

app.conf.task_routes = {
    'workers.crawl_worker.task_crawl_html': {'queue': 'Raw_Crawl_Queue'},
    'workers.ai_worker.task_ai_translate': {'queue': 'Processing_Queue'},
}

app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Ho_Chi_Minh',
    enable_utc=True,
    # Retry settings
    task_acks_late=True,
    task_reject_on_worker_lost=True
)