from clients.codeforces_client import CodeforcesClient

class CodeforcesCrawler:
    def __init__(self):
        self.client = CodeforcesClient()

    def _estimate_rating(self, index: str) -> int:
        first_char = index.upper()[0]
        rating_map = {
            'A': 800, 'B': 1200, 'C': 1500, 'D': 1800,
            'E': 2100, 'F': 2400, 'G': 2700, 'H': 3000
        }
        return rating_map.get(first_char, 0)

    def fetch_problems_by_tag(self, tag_name: str, limit: int = None, ignore_ids: set = None):
        print(f"[*] Scanning Codeforces API for tag: '{tag_name}'...")
        
        response = self.client.get("problemset.problems", {"tags": tag_name})
        
        if not response or response.get('status') != 'OK':
            print("[!] Failed to fetch data from API.")
            return []

        raw_problems = response['result']['problems']
        raw_stats = response['result']['problemStatistics']
        
        ignore_ids = ignore_ids or set()
        clean_problems = []
        
        for prob, stat in zip(raw_problems, raw_stats):
            if 'contestId' not in prob or prob['contestId'] < 1:
                continue
                
            contest_id = prob['contestId']
            index = prob['index']
            ext_id = f"{contest_id}{index}"
            
            if ext_id in ignore_ids:
                continue
                
            rating = prob.get('rating')
            if not rating:
                rating = self._estimate_rating(index)
                
            clean_data = {
                "external_id": ext_id,
                "contest_id": contest_id,
                "index": index,
                "title": prob['name'],
                "tags": prob['tags'],
                "difficulty": rating,
                "solved_count": stat['solvedCount'],
                "acceptance_rate": 0.0, 
                "original_url": f"https://codeforces.com/problemset/problem/{contest_id}/{index}"
            }
            clean_problems.append(clean_data)
            
            if limit is not None and len(clean_problems) >= limit:
                break
                
        print(f"[*] Successfully collected {len(clean_problems)} new problems (tag: {tag_name}).")
        return clean_problems