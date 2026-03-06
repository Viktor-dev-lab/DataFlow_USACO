import sys
from crawlers.codeforces.discovery import CodeforcesCrawler
from workers.crawl_worker import task_crawl_html

def main():
    print("="*60)
    print("🚀 BƯỚC 1: DISCOVERY & ĐẨY VÀO HÀNG ĐỢI (CELERY) 🚀")
    print("="*60)

    try:
        # Khởi tạo bộ tìm kiếm
        crawler = CodeforcesCrawler()
    except ValueError as e:
        print(f"\n[LỖI CẤU HÌNH] {e}")
        sys.exit(1)

    target_tags = ["dp"] 
    so_luong_can_lay = 1 # Lấy thử 2 bài để test luồng

    print(f"\n>>> Đang quét API Codeforces lấy {so_luong_can_lay} bài (Tag: '{target_tags[0]}')...")
    problems = crawler.fetch_problems_by_tag(target_tags[0], limit=so_luong_can_lay)

    if not problems:
        print("Không tìm thấy bài tập nào. Dừng hệ thống.")
        return

    print(f"\n>>> Đã tìm thấy {len(problems)} bài. Bắt đầu đẩy vào Raw_Crawl_Queue...")

    for problem in problems:
        problem_id = problem['external_id']
        
        # ==========================================
        # BẮN MESSAGE VÀO QUEUE
        # Lệnh .delay() sẽ đưa task vào Redis thay vì chạy ngay lập tức
        # ==========================================
        task_crawl_html.delay(problem)
        print(f"✅ Đã tống bài {problem_id} ({problem['title']}) vào hàng đợi!")

    print("\n" + "="*60)
    print("🎉 [HOÀN TẤT] File run_all.py đã làm xong nhiệm vụ điều phối!")
    print("Dữ liệu đang nằm trong Redis. Chờ các Worker tỉnh dậy và xử lý...")
    print("="*60)

if __name__ == "__main__":
    main()