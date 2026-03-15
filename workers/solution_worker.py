import sys
import os
import json
from utils.convert_markdown import convert_solution_to_markdown
from database.repository import ProblemRepository
from crawlers.codeforces.solution_scraper import CFSolutionScraper

def format_preview(text: str, max_len: int = 150) -> str:
    if not text:
        return "Không có dữ liệu."
    cleaned_text = ' '.join(text.replace('\n', ' ').split())
    if len(cleaned_text) > max_len:
        return cleaned_text[:max_len] + " ... [CÒN TIẾP]"
    return cleaned_text

def test_solution_pipeline():

    scraper = CFSolutionScraper()
    
    with ProblemRepository() as repo:
        problems = repo.get_problems_for_solution_crawl(limit=5) 
        
        if not problems:
            print("=> Database đã cào đủ Solution.")
            return

        for idx, p in enumerate(problems, 1):
            print(f"\n[{idx}/{len(problems)}] ĐANG XỬ LÝ BÀI: {p.title} (ID: {p.id})")
            print(f"🔗 Link gốc: {p.original_url}")
            
            # 1. Cào HTML cô lập
            solution_data = scraper.scrape(p.original_url, p.title)
            
            if not solution_data['tutorial_html'] and not solution_data['hints'] and not solution_data['code']:
                print("❌ THẤT BẠI: Không cào được nội dung.")
                print("="*70)
                continue
                
            print(f"✅ THÀNH CÔNG: Đã trích xuất chính xác dữ liệu của bài.")
            
            # 2. Chuyển đổi Markdown
            clean_md_data = convert_solution_to_markdown(solution_data)
            
            save_data = {
                "problem_id": p.id,
                "problem_title": p.title,
                "original_url": p.original_url,
                "author": clean_md_data["author"],
                "hints": clean_md_data["hints"],
                "tutorial_md": clean_md_data["tutorial_md"],
                "code": clean_md_data["code"]
            }
            
            
            # 4. Ghi thẳng xuống Database
            db_success = repo.save_problem_solution(problem_id=p.id, solution_data=save_data)
            if db_success:
                print(f"🗄️  ĐÃ GHI DATABASE THÀNH CÔNG cho bản ghi Solution bài {p.title}!")
            else:
                print("⚠️  LỖI KHI GHI DATABASE!")
                
            # In Preview
            print(f"  👤 Tác giả: {clean_md_data['author']}")
            print(f"  💡 Hints: {len(clean_md_data['hints'])} gợi ý.")
            print(f"  📝 Tutorial: {format_preview(clean_md_data['tutorial_md'], 100)}")
            print("="*70)

if __name__ == "__main__":
    test_solution_pipeline()