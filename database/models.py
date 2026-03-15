import uuid
from datetime import datetime
from sqlalchemy import (
    JSON, Column, Integer, BigInteger, SmallInteger, String, Text, 
    Numeric, Boolean, DateTime, ForeignKey, UniqueConstraint, PrimaryKeyConstraint
)
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.dialects.postgresql import UUID

Base = declarative_base()

# ==========================================
# 1. CONTENT CORE
# ==========================================

class Platform(Base):
    __tablename__ = 'platforms'
    
    id = Column(SmallInteger, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False, unique=True)
    slug = Column(String, unique=True)
    base_url = Column(String)

    problems = relationship("Problem", back_populates="platform")

class Division(Base):
    __tablename__ = 'divisions'
    
    id = Column(SmallInteger, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False, unique=True)
    min_rating = Column(Integer, nullable=False, default=0)
    max_rating = Column(Integer, nullable=False, default=0)

    problems = relationship("Problem", back_populates="division")

class Problem(Base):
    __tablename__ = 'problems'
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    external_id = Column(String)
    platform_id = Column(SmallInteger, ForeignKey('platforms.id'))
    division_id = Column(SmallInteger, ForeignKey('divisions.id'))
    slug = Column(String, unique=True)
    title = Column(String, nullable=False)
    difficulty = Column(Integer) 
    original_url = Column(String)
    content_en = Column(Text) 
    content_vi = Column(Text)
    acceptance_rate = Column(Numeric(5, 2), default=0.0)
    view_count = Column(BigInteger, default=0)
    bookmark_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint('external_id', 'platform_id', name='uq_problem_external_platform'),
    )

    platform = relationship("Platform", back_populates="problems")
    division = relationship("Division", back_populates="problems")
    solutions = relationship("ProblemSolution", back_populates="problem")
    tags = relationship("ProblemTag", back_populates="problem", cascade="all, delete-orphan")
    user_status = relationship("UserProblemStatus", back_populates="problem", cascade="all, delete-orphan")

class ProblemSolution(Base):
    __tablename__ = 'problem_solutions'
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    problem_id = Column(BigInteger, ForeignKey('problems.id'), nullable=False)
    author_id = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=True) # Để User nội bộ đăng lời giải sau này
    
    # --- CÁC TRƯỜNG MỚI BỔ SUNG ---
    external_author = Column(String)  # Tác giả cào từ Codeforces (vd: "ecnerwala")
    title = Column(String)            # vd: "Official Editorial"
    hints_md = Column(JSON)           # Lưu mảng Hint dạng JSON Array
    content_en = Column(Text)         # Tutorial tiếng Anh gốc
    content_vi = Column(Text)         # Tutorial tiếng Việt (Gemini sẽ dịch và update vào đây)
    code_sample = Column(Text)        # Code mẫu C++/Java/Python
    
    upvote_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    problem = relationship("Problem", back_populates="solutions")
    author = relationship("User", back_populates="solutions")

# 2. TAG SYSTEM
class Tag(Base):
    __tablename__ = 'tags'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False, unique=True)
    slug = Column(String, unique=True)

    problem_links = relationship("ProblemTag", back_populates="tag")
    stats = relationship("TagStat", back_populates="tag", uselist=False, cascade="all, delete-orphan")

class ProblemTag(Base):
    __tablename__ = 'problem_tags'
    
    problem_id = Column(BigInteger, ForeignKey('problems.id'))
    tag_id = Column(Integer, ForeignKey('tags.id'))

    __table_args__ = (
        PrimaryKeyConstraint('problem_id', 'tag_id'),
    )

    problem = relationship("Problem", back_populates="tags")
    tag = relationship("Tag", back_populates="problem_links")

class TagStat(Base):
    __tablename__ = 'tag_stats'
    
    tag_id = Column(Integer, ForeignKey('tags.id'), primary_key=True)
    problem_count = Column(Integer, default=0)
    solved_count = Column(BigInteger, default=0)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tag = relationship("Tag", back_populates="stats")

class TrendingTopic(Base):
    __tablename__ = 'trending_topics'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tag_id = Column(Integer, ForeignKey('tags.id'))
    score = Column(Numeric(10, 4))
    calculated_at = Column(DateTime, default=datetime.utcnow)

# ==========================================
# 3. USERS & STATUS
# ==========================================

class User(Base):
    __tablename__ = 'users'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String, nullable=False, unique=True)
    email = Column(String, unique=True)
    password_hash = Column(String)
    avatar_url = Column(String)
    bio = Column(Text)
    total_solved = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    solutions = relationship("ProblemSolution", back_populates="author")
    problem_status = relationship("UserProblemStatus", back_populates="user")

class UserProblemStatus(Base):
    __tablename__ = 'user_problem_status'
    
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id'))
    problem_id = Column(BigInteger, ForeignKey('problems.id'))
    status = Column(SmallInteger) 
    noted = Column(Boolean, default=False)
    bookmarked = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        PrimaryKeyConstraint('user_id', 'problem_id'),
    )

    user = relationship("User", back_populates="problem_status")
    problem = relationship("Problem", back_populates="user_status")

# ==========================================
# 4. SOCIAL (Comments)
# ==========================================

class Comment(Base):
    __tablename__ = 'comments'
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    problem_id = Column(BigInteger, ForeignKey('problems.id'))
    solution_id = Column(BigInteger, ForeignKey('problem_solutions.id'))
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id'))
    parent_id = Column(BigInteger, ForeignKey('comments.id'))
    path = Column(String)
    depth = Column(SmallInteger)
    content = Column(Text)
    like_count = Column(Integer, default=0)
    reply_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    deleted = Column(Boolean, default=False)

class CommentLike(Base):
    __tablename__ = 'comment_likes'
    
    comment_id = Column(BigInteger, ForeignKey('comments.id'))
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id'))
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        PrimaryKeyConstraint('comment_id', 'user_id'),
    )