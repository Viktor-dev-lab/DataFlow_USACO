import os
from celery import Celery
from celery.schedules import crontab

REDIS_URL = os.getenv("CELERY_BROKER_URL")

app = Celery(
    'cp_crawler_app',
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=['workers.crawl_worker', 'workers.ai_worker', 'run_all'] 
)

# === SỬA Ở ĐÂY: Thêm luồng chỉ đường cho auto_discover_problems ===
app.conf.task_routes = {
    'run_all.auto_discover_problems': {'queue': 'Raw_Crawl_Queue'}, 
    'workers.crawl_worker.task_crawl_html': {'queue': 'Raw_Crawl_Queue'},
    'workers.ai_worker.task_ai_translate': {'queue': 'Processing_Queue'},
}

app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Ho_Chi_Minh',
    enable_utc=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True
)

app.conf.beat_schedule = {
    'discovery-every-15-minutes': {
        'task': 'run_all.auto_discover_problems', 
        'schedule': crontab(minute='*/30'),
    },
}