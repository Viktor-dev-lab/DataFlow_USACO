python -c "from database.session import init_db; init_db()"
celery -A queue_manager.celery_app worker -Q Processing_Queue -l info -P solo
celery -A queue_manager.celery_app worker -Q Raw_Crawl_Queue -l info -P solo
python run_all.py