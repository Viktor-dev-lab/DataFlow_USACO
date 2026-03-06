from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from config.settings import config
from database.models import Base

# Khởi tạo Engine với tính năng pool_pre_ping để tự động check kết nối "sống/chết"
engine = create_engine(config.DATABASE_URL, pool_pre_ping=True)

# Khởi tạo nhà máy sản xuất Session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """Hàm này sẽ quét file models.py và tự động tạo bảng trong PostgreSQL nếu chưa có"""
    try:
        Base.metadata.create_all(bind=engine)
        print("📦 [Database] Khởi tạo cấu trúc Database thành công!")
    except Exception as e:
        print(f"❌ [Database] Lỗi khi tạo bảng: {e}")

def get_db():
    """Hàm cung cấp session cho các Worker, dùng xong tự động đóng lại (giải phóng RAM)"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()