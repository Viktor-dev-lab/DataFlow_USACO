import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    CF_API_KEY = os.getenv("CF_API_KEY")
    CF_API_SECRET = os.getenv("CF_API_SECRET")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") 
    DATABASE_URL = os.getenv("DATABASE_URL")
    
    if not CF_API_KEY or not CF_API_SECRET:
        raise ValueError("Vui lòng cấu hình CF_API_KEY hoặc CF_API_SECRET trong file .env")
        
    if not GEMINI_API_KEY:
        raise ValueError("Vui lòng cấu hình GEMINI_API_KEY trong file .env")
    
    if not DATABASE_URL:
        raise ValueError("Vui lòng cấu hình DATABASE_URL trong file .env")

config = Config()