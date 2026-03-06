import os
import json

class BufferService:
    def __init__(self, buffer_dir="data/pending_translation"):
        self.buffer_dir = buffer_dir
        os.makedirs(self.buffer_dir, exist_ok=True)

    def save_to_pending(self, problem_id: str, payload: dict) -> str:
        file_path = os.path.join(self.buffer_dir, f"{problem_id}.json")
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=4)
        return file_path
        
    # TODO sau này cho AI Worker: def get_all_pending(self): ...
    # TODO sau này cho AI Worker: def mark_as_completed(self, problem_id): ...