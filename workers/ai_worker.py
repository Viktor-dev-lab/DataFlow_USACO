import os
import json
from queue_manager.celery_app import app
from clients.gemini_client import GeminiClient
from database.session import get_db
from database.repository import save_problem_to_db

gemini_client = GeminiClient()

@app.task(bind=True, max_retries=3, default_retry_delay=120, name='workers.ai_worker.task_ai_translate')
def task_ai_translate(self, payload: dict):
    metadata = payload['metadata']
    problem_id = metadata['external_id']
    raw_markdown = payload['raw_markdown']
    
    print(f"[AI Worker] Xử lý bài {problem_id}...")
    
    try:
        ai_result = gemini_client.translate_and_extract_tags(raw_markdown)
        if not ai_result:
            raise Exception("Gemini API trả về rỗng.")
            
        content_en_str = json.dumps(ai_result['content_en'], ensure_ascii=False, indent=2)
        content_vi_str = json.dumps(ai_result['content_vi'], ensure_ascii=False, indent=2)
        suggested_tags = ai_result.get('tags', [])
        
        final_data = {
            "platform": "Codeforces",
            "external_id": metadata.get("external_id"),
            "title": metadata.get("title"),
            "difficulty": metadata.get("difficulty"),
            "solved_count": metadata.get("solved_count"),
            "original_url": metadata.get("original_url"),
            "original_tags": metadata.get("tags"),
            "ai_tags": suggested_tags,
            "content_en": ai_result['content_en'],
            "content_vi": ai_result['content_vi']
        }

        output_dir = "data/completed_translation"
        os.makedirs(output_dir, exist_ok=True)
        
        json_file_path = os.path.join(output_dir, f"{problem_id}_complete.json")
        with open(json_file_path, "w", encoding="utf-8") as f:
            json.dump(final_data, f, ensure_ascii=False, indent=4)
            
        payload['ai_tags'] = suggested_tags
        payload['raw_markdown'] = content_en_str 
        
        db_generator = get_db()
        db_session = next(db_generator)
        
        try:
            save_problem_to_db(db=db_session, payload=payload, translated_md=content_vi_str)
            print(f"[SUCCESS] {problem_id} lưu Database thành công!")
        except Exception as db_err:
            print(f"[ERROR DB] {problem_id}: {db_err}")
            raise db_err
        finally:
            db_generator.close()

        return "Thành công"

    except Exception as exc:
        print(f"[RETRY] Lỗi bài {problem_id}, thử lại sau...")
        raise self.retry(exc=exc)