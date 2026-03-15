import re
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
from database.models import Platform, Problem, Tag, ProblemTag, Division, ProblemSolution
from database.session import SessionLocal

class ProblemRepository:
    def __init__(self, db: Session = None):
        # Nếu không truyền session vào thì tự tạo mới (cho các script chạy độc lập)
        self.db = db or SessionLocal()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.db.close()

    # --- UTILS ---
    @staticmethod
    def slugify(text: str) -> str:
        text = text.lower()
        text = re.sub(r'[^a-z0-9]+', '-', text)
        return text.strip('-')

    def init_divisions(self):
        """Khởi tạo các hạng (Divisions) nếu chưa có trong DB"""
        if self.db.query(Division).first():
            return
            
        divisions = [
            Division(name="Bronze", min_rating=0, max_rating=1299),
            Division(name="Silver", min_rating=1300, max_rating=1699),
            Division(name="Gold", min_rating=1700, max_rating=2099),
            Division(name="Platinum", min_rating=2100, max_rating=9999)
        ]
        self.db.add_all(divisions)
        self.db.flush()

    def get_division_id(self, rating: int) -> int:
        """Tìm hạng phù hợp dựa trên rating"""
        div = self.db.query(Division).filter(
            Division.min_rating <= rating, 
            Division.max_rating >= rating
        ).first()
        return div.id if div else None

    # --- LUỒNG CHÍNH: LƯU PROBLEM ---
    def save_problem_to_db(self, payload: dict, translated_md: str) -> bool:
        """
        Nhận payload từ crawler/AI và lưu vào DB với cơ chế Upsert.
        """
        metadata = payload.get('metadata', {})
        raw_markdown = payload.get('raw_markdown', '')
        
        try:
            # 1. Đảm bảo Division và Platform tồn tại
            self.init_divisions()
            
            platform_name = "Codeforces"
            platform = self.db.query(Platform).filter_by(name=platform_name).first()
            if not platform:
                platform = Platform(name=platform_name, slug="codeforces", base_url="https://codeforces.com")
                self.db.add(platform)
                self.db.flush()

            # 2. Xử lý thông tin Problem
            ext_id = metadata['external_id']
            diff_level = int(metadata.get('difficulty') or 0)
            title_slug = self.slugify(metadata['title'])
            div_id = self.get_division_id(diff_level)

            # 3. Lệnh Upsert (PostgreSQL)
            stmt = insert(Problem).values(
                external_id=ext_id,
                platform_id=platform.id,
                division_id=div_id,
                slug=title_slug,
                title=metadata['title'],
                difficulty=diff_level,
                original_url=metadata['original_url'],
                content_en=raw_markdown,  
                content_vi=translated_md,
                updated_at=datetime.utcnow()
            )
            
            upsert_stmt = stmt.on_conflict_do_update(
                index_elements=['external_id', 'platform_id'], 
                set_={
                    'division_id': stmt.excluded.division_id,
                    'content_en': stmt.excluded.content_en,
                    'content_vi': stmt.excluded.content_vi,
                    'difficulty': stmt.excluded.difficulty,
                    'updated_at': datetime.utcnow()
                }
            )
            
            # Thực thi và lấy ID bài tập
            result = self.db.execute(upsert_stmt.returning(Problem.id))
            problem_id = result.scalar()

            # 4. Xử lý Tags (Xóa cũ thêm mới để đồng bộ)
            all_tags = metadata.get('tags', []) + payload.get('ai_tags', [])
            clean_tags = list(set([t.strip().lower() for t in all_tags if t]))

            self.db.query(ProblemTag).filter_by(problem_id=problem_id).delete()

            for tag_name in clean_tags:
                tag_slug = self.slugify(tag_name)
                tag = self.db.query(Tag).filter_by(slug=tag_slug).first()
                if not tag:
                    tag = Tag(name=tag_name, slug=tag_slug)
                    self.db.add(tag)
                    self.db.flush()
                
                self.db.add(ProblemTag(problem_id=problem_id, tag_id=tag.id))

            self.db.commit()
            return True

        except Exception as e:
            self.db.rollback()
            print(f"Error in save_problem_to_db: {e}")
            raise e

    # --- LUỒNG MỚI: LẤY LINK ĐỂ CÀO SOLUTION ---
    def get_problems_for_solution_crawl(self, limit: int = 10):
        """
        Lấy các bài tập đã có trong DB nhưng chưa có lời giải (ProblemSolution).
        Dùng để truyền URL vào Solution Scraper.
        """
        # Trả về các Problem chưa có bản ghi nào bên bảng ProblemSolution
        return self.db.query(Problem).outerjoin(ProblemSolution).filter(
            ProblemSolution.id.is_(None),
            Problem.original_url.isnot(None)
        ).limit(limit).all()

    def save_problem_solution(self, problem_id: int, solution_data: dict) -> bool:
        try:
            solution = ProblemSolution(
                problem_id=problem_id,
                external_author=solution_data.get('author'),
                title="Official Editorial",
                hints_md=solution_data.get('hints', []),
                content_en=solution_data.get('tutorial_md', ''),
                code_sample=solution_data.get('code', ''),
                # content_vi tạm thời để trống, AI Worker sẽ cập nhật sau
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            self.db.add(solution)
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            print(f"❌ Lỗi khi lưu Solution vào Database: {e}")
            return False

    def close(self):
        self.db.close()