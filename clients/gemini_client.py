import json
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from typing import List, Optional
from config.settings import config

class TestCase(BaseModel):
    input: str
    output: str

class ProblemDetail(BaseModel):
    time_limit: str
    memory_limit: str
    description: str
    input_format: str
    output_format: str
    examples: List[TestCase]
    note: Optional[str]

class ProblemTranslationSchema(BaseModel):
    content_en: ProblemDetail
    content_vi: ProblemDetail
    tags: List[str]

class GeminiClient:
    def __init__(self):
        self.client = genai.Client(api_key=config.GEMINI_API_KEY)
        self.model_name = 'gemini-2.5-flash'

    def translate_and_extract_tags(self, markdown_text: str) -> dict:
        prompt = f"""
        Bóc tách đề bài toán sau thành JSON tiếng Anh (content_en) và dịch tương ứng sang JSON tiếng Việt (content_vi). 
        GIỮ NGUYÊN công thức toán học $LaTeX$.
        
        Đề bài:
        ---
        {markdown_text}
        ---
        """
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=ProblemTranslationSchema, 
                ),
            )
            return json.loads(response.text)
        except Exception as e:
            print(f"[Gemini Error]: {e}")
            return None