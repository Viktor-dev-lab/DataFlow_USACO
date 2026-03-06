from clients.codeforces_client import CodeforcesClient

class CodeforcesCrawler:
    def __init__(self):
        self.client = CodeforcesClient()


    def fetch_problems_by_tag(self, tag_name: str, limit: int = None):
        print(f"[*] Đang quét API Codeforces với tag: '{tag_name}'...")
        
        response = self.client.get("problemset.problems", {"tags": tag_name})
        
        if not response or response.get('status') != 'OK':
            print("[!] Không thể lấy dữ liệu từ API.")
            return []

        raw_problems = response['result']['problems']
        raw_stats = response['result']['problemStatistics']
        
        clean_problems = []
        
        for prob, stat in zip(raw_problems, raw_stats):
            if 'contestId' not in prob or prob['contestId'] < 1:
                continue
                
            clean_data = {
                "external_id": f"{prob['contestId']}{prob['index']}",
                "contest_id": prob['contestId'],
                "index": prob['index'],
                "title": prob['name'],
                "tags": prob['tags'],
                "difficulty": prob.get('rating', 0),
                "solved_count": stat['solvedCount'],
                "original_url": f"https://codeforces.com/problemset/problem/{prob['contestId']}/{prob['index']}"
            }
            clean_problems.append(clean_data)
            
            # Nếu đã gom đủ số lượng yêu cầu (limit) thì dừng vòng lặp luôn cho nhẹ máy
            if limit is not None and len(clean_problems) >= limit:
                break
            
        print(f"[*] Thu thập thành công {len(clean_problems)} bài tập (tag: {tag_name}).")
        return clean_problems