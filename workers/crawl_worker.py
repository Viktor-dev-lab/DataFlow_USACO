from queue_manager.celery_app import app
from crawlers.codeforces.detail_scraper import CodeforcesScraper
from utils.processor import convert_scraped_data_to_markdown
from workers.ai_worker import task_ai_translate 

scraper = CodeforcesScraper()

@app.task(bind=True, max_retries=3, default_retry_delay=60, name='workers.crawl_worker.task_crawl_html')
def task_crawl_html(self, problem_metadata: dict):
    problem_id = problem_metadata['external_id']
    url = problem_metadata['original_url']
    print(f"[Crawl Worker] Nhận nhiệm vụ cào bài: {problem_id}")
    
    try:
        scraped_data = scraper.scrape_problem_html(url)
        
        if not scraped_data:
            raise Exception("Lỗi cào dữ liệu hoặc bị Cloudflare block.")
            
        clean_text = convert_scraped_data_to_markdown(problem_metadata, scraped_data)
        
        # TODO: Chỗ này tương lai sẽ gọi s3_client.upload_to_s3() như tài liệu của bạn
        
        # 3. Gom gói Payload và đẩy sang GIAI ĐOẠN 3: Processing_Queue (AI Worker)
        payload = {
            "metadata": problem_metadata,
            "raw_markdown": clean_text
        }
        
        print(f"[Crawl Worker] Cào thành công {problem_id}. Đang đẩy sang Processing_Queue cho AI...")
        
        # delay() chính là hàm để bắn message vào hàng đợi tiếp theo
        task_ai_translate.delay(payload)
        
        return f"Done {problem_id}"

    except Exception as exc:
        print(f"[Crawl Worker] Lỗi bài {problem_id}. Đang thử lại lần {self.request.retries + 1}/3...")
        # Lỗi thì quăng lại vào Queue. Quá 3 lần rớt vào Dead Letter Queue (DLQ)
        raise self.retry(exc=exc)