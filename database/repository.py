import re
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
from database.models import Platform, Problem, Tag, ProblemTag, Division

def slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r'[^a-z0-9]+', '-', text)
    return text.strip('-')

def init_divisions(db: Session):
    if db.query(Division).first():
        return
        
    divisions = [
        Division(name="Bronze", min_rating=0, max_rating=1299),
        Division(name="Silver", min_rating=1300, max_rating=1699),
        Division(name="Gold", min_rating=1700, max_rating=2099),
        Division(name="Platinum", min_rating=2100, max_rating=9999)
    ]
    db.add_all(divisions)
    db.flush()

def get_division_id(db: Session, rating: int) -> int:
    div = db.query(Division).filter(Division.min_rating <= rating, Division.max_rating >= rating).first()
    return div.id if div else None

def save_problem_to_db(db: Session, payload: dict, translated_md: str) -> bool:
    metadata = payload['metadata']
    raw_markdown = payload.get('raw_markdown', '')
    
    try:
        init_divisions(db)
        
        platform_name = "Codeforces"
        platform = db.query(Platform).filter_by(name=platform_name).first()
        if not platform:
            platform = Platform(name=platform_name, slug="codeforces", base_url="https://codeforces.com")
            db.add(platform)
            db.flush()

        ext_id = metadata['external_id']
        diff_level = int(metadata.get('difficulty') or 0)
        title_slug = slugify(metadata['title'])
        div_id = get_division_id(db, diff_level)

        stmt = insert(Problem).values(
            external_id=ext_id,
            platform_id=platform.id,
            division_id=div_id,
            slug=title_slug,
            title=metadata['title'],
            difficulty=diff_level,
            original_url=metadata['original_url'],
            content_en=raw_markdown,  
            content_vi=translated_md  
        )
        
        upsert_stmt = stmt.on_conflict_do_update(
            index_elements=['external_id', 'platform_id'], 
            set_={
                'division_id': stmt.excluded.division_id,
                'content_en': stmt.excluded.content_en,
                'content_vi': stmt.excluded.content_vi,
                'difficulty': stmt.excluded.difficulty
            }
        )
        problem_id = db.scalars(upsert_stmt.returning(Problem.id)).first()

        all_tags = metadata.get('tags', []) + payload.get('ai_tags', [])
        clean_tags = list(set([t.strip().lower() for t in all_tags if t]))

        db.query(ProblemTag).filter_by(problem_id=problem_id).delete()

        for tag_name in clean_tags:
            tag_slug = slugify(tag_name)
            tag = db.query(Tag).filter_by(slug=tag_slug).first()
            if not tag:
                tag = Tag(name=tag_name, slug=tag_slug)
                db.add(tag)
                db.flush()
            
            prob_tag = ProblemTag(problem_id=problem_id, tag_id=tag.id)
            db.add(prob_tag)

        db.commit()
        return True

    except Exception as e:
        db.rollback()
        raise e