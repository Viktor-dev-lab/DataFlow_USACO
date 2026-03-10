import os
import sys
import redis
from queue_manager.celery_app import app
from crawlers.codeforces.discovery import CodeforcesCrawler

@app.task(bind=True, name='run_all.auto_discover_problems')
def auto_discover_problems(self):
    print("🚀 [DISCOVERY] STARTING CODEFORCES SCAN 🚀")
    try:
        crawler = CodeforcesCrawler()
        redis_client = redis.Redis.from_url(os.getenv("CELERY_BROKER_URL"), decode_responses=True)
    except Exception as e:
        print(f"\n[CONFIGURATION ERROR] {e}")
        return "Failed"

    target_tags = ["math"]
    limit = 5

    crawled_ids = redis_client.smembers("crawled_cf_problems")
    print(f"\n>>> Scanning for {limit} new problems (Tag: '{target_tags[0]}')...")
    problems = crawler.fetch_problems_by_tag(target_tags[0], limit=limit, ignore_ids=crawled_ids)

    if not problems:
        print("🎉 All available problems have been crawled. Sleeping!")
        return "All old"

    print(f"\n>>> Found {len(problems)} new problems. Dispatching to Raw_Crawl_Queue...")

    for problem in problems:
        problem_id = problem['external_id']
        
        app.send_task('workers.crawl_worker.task_crawl_html', args=[problem])
        redis_client.sadd("crawled_cf_problems", problem_id)
        
        print(f"✅ Dispatched new problem {problem_id} to queue!")

    print("\n" + "=" * 60)
    print("🎉 [DONE] New tasks dispatched successfully.")
    print("=" * 60)
    return "Success"

if __name__ == "__main__":
    auto_discover_problems(None)