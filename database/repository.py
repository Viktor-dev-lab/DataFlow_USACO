from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
import re
from database.models import Platform, Problem, Tag, ProblemTag # Import các model của bạn

def slugify(text):
    """Hàm tạo slug đơn giản từ string"""
    text = text.lower()
    text = re.sub(r'[^a-z0-9]+', '-', text)
    return text.strip('-')

def convert_cf_difficulty(rating):
    """Chuyển đổi Rating Codeforces sang thang 1-2-3"""
    if not rating: return 1
    rating = int(rating)
    if rating < 1300: return 1
    if rating <= 1900: return 2
    return 3

def save_problem_to_db(db: Session, payload: dict, translated_md: str):
    """
    Nhận payload đầy đủ từ AI Worker và lưu vào Database.
    Sử dụng logic Upsert (Update on Conflict).
    """
    metadata = payload['metadata']
    raw_markdown = payload['raw_markdown']
    
    try:
        # ---------------------------------------------------------
        # 1. BẢNG PLATFORMS (Lấy hoặc Tạo mới)
        # ---------------------------------------------------------
        platform_name = "Codeforces"
        platform = db.query(Platform).filter_by(name=platform_name).first()
        if not platform:
            platform = Platform(name=platform_name, slug="codeforces", base_url="https://codeforces.com")
            db.add(platform)
            db.flush() # Lấy ID tạm thời

        # ---------------------------------------------------------
        # 2. BẢNG PROBLEMS (Upsert)
        # ---------------------------------------------------------
        ext_id = metadata['external_id']
        diff_level = convert_cf_difficulty(metadata.get('difficulty'))
        title_slug = slugify(metadata['title'])

        # Lệnh Insert của PostgreSQL, nếu trùng external_id + platform_id thì Update
        stmt = insert(Problem).values(
            external_id=ext_id,
            platform_id=platform.id,
            slug=title_slug,
            title=metadata['title'],
            difficulty=diff_level,
            original_url=metadata['original_url'],
            content_en=raw_markdown,  # TIẾNG ANH GỐC
            content_vi=translated_md  # TIẾNG VIỆT ĐÃ DỊCH
        )
        
        # Xử lý Conflict (Cập nhật lại nội dung nếu bài đã tồn tại)
        upsert_stmt = stmt.on_conflict_do_update(
            index_elements=['external_id', 'platform_id'], # Yêu cầu phải có Unique Constraint cho 2 cột này trong DB
            set_={
                'content_en': stmt.excluded.content_en,
                'content_vi': stmt.excluded.content_vi,
                'difficulty': stmt.excluded.difficulty
            }
        )
        # Thực thi Upsert và lấy ra problem_id
        problem_id = db.scalars(upsert_stmt.returning(Problem.id)).first()

        # ---------------------------------------------------------
        # 3. BẢNG TAGS & PROBLEM_TAGS
        # ---------------------------------------------------------
        # Trộn tags gốc và tags AI, làm sạch
        all_tags = metadata.get('tags', []) + payload.get('ai_tags', [])
        clean_tags = list(set([t.strip().lower() for t in all_tags if t]))

        # Xóa các liên kết tags cũ của bài này (để tránh rác khi update)
        db.query(ProblemTag).filter_by(problem_id=problem_id).delete()

        for tag_name in clean_tags:
            # Lấy hoặc tạo tag
            tag_slug = slugify(tag_name)
            tag = db.query(Tag).filter_by(slug=tag_slug).first()
            if not tag:
                tag = Tag(name=tag_name, slug=tag_slug)
                db.add(tag)
                db.flush()
            
            # Liên kết tag với problem
            prob_tag = ProblemTag(problem_id=problem_id, tag_id=tag.id)
            db.add(prob_tag)

        # Commit toàn bộ Transaction (Nếu lỗi ở bất kỳ bước nào, toàn bộ sẽ bị hủy)
        db.commit()
        return True

    except Exception as e:
        db.rollback()
        print(f"❌ Lỗi ghi Database: {e}")
        raise e