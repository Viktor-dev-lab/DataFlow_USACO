import time
import re
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

class CFSolutionScraper:
    def __init__(self):
        pass

    def clean_mathjax(self, html_string: str) -> str:
        if not html_string: 
            return ""
        soup = BeautifulSoup(html_string, 'html.parser')

        for script in soup.find_all('script', type=lambda t: t and t.startswith('math/tex')):
            latex_code = script.string if script.string else ""
            if 'mode=display' in script.get('type', ''):
                math_text = f"$${latex_code}$$"
            else:
                math_text = f"${latex_code}$"
            script.replace_with(math_text)

        for garbage in soup.find_all('span', class_=lambda c: c and ('MathJax_Preview' in c or 'MathJax' in c)):
            garbage.decompose() 
        return str(soup)

    def _isolate_problem_html(self, soup: BeautifulSoup, url: str, problem_title: str) -> BeautifulSoup:
        """
        Thuật toán Laser: Tìm và cắt đúng phần nội dung của bài tập hiện tại, 
        bỏ qua lời giải của các bài khác trong cùng Contest.
        """
        match = re.search(r'(?:contest/|problemset/problem/)(\d+)/(?:problem/)?([A-Za-z0-9]+)', url)
        target_contest = match.group(1) if match else ""
        target_index = match.group(2) if match else ""

        target_elem = None

        # 1. Tìm thẻ <a> chứa link chuẩn xác của bài toán
        if target_contest and target_index:
            for a in soup.find_all('a'):
                href = a.get('href', '')
                if f"/{target_contest}/" in href and f"/{target_index}" in href.upper():
                    target_elem = a
                    break

        # 2. Nếu không có link, thử tìm theo Tiêu đề bài toán trong các thẻ Heading
        if not target_elem and problem_title:
            for tag in soup.find_all(['h1', 'h2', 'h3', 'h4', 'b', 'strong']):
                if problem_title.lower() in tag.text.lower():
                    target_elem = tag
                    break

        # Nếu không tìm thấy điểm bắt đầu, đành trả về toàn bộ HTML (Dự phòng)
        if not target_elem:
            return soup

        # Đẩy lên thẻ Heading gần nhất (h1 -> h6)
        header_tags = ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']
        start_node = target_elem
        if start_node.name not in header_tags:
            parent_header = start_node.find_parent(header_tags)
            if parent_header:
                start_node = parent_header

        # Gom toàn bộ các thẻ anh em (siblings) nằm dưới Heading này
        html_chunks = []
        curr = start_node.next_sibling

        while curr:
            # Nếu đụng phải Heading của bài tiếp theo -> Dừng lại ngay!
            if curr.name in header_tags:
                break
            html_chunks.append(str(curr))
            curr = curr.next_sibling

        # Bọc lại thành một HTML BeautifulSoup mới tinh, hoàn toàn sạch sẽ
        isolated_html = f"<div>{str(start_node)}{''.join(html_chunks)}</div>"
        return BeautifulSoup(isolated_html, 'html.parser')

    def scrape(self, url: str, problem_title: str) -> dict:
        print(f"  [Scraper] Bật Playwright cào từ: {url}")
        
        scraped_data = {
            "author": None,
            "hints": [],
            "tutorial_html": "",
            "code": ""
        }
        blog_html_content = ""

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=False, # Đã test OK, chạy ngầm cho mượt
                    args=["--disable-blink-features=AutomationControlled", "--disable-infobars"]
                )
                
                context = browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    viewport={"width": 1920, "height": 1080}
                )
                context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
                
                page = context.new_page()
                
                # --- VÀO TRANG ĐỀ BÀI LẤY LINK ---
                page.goto(url, timeout=60000)
                try:
                    page.wait_for_selector('.problem-statement', timeout=25000)
                except:
                    print(f"  [!] Kẹt ở trang đề bài.")
                    browser.close()
                    return scraped_data

                tutorial_href = None
                for _ in range(5):
                    tutorial_href = page.evaluate("""() => {
                        const links = Array.from(document.querySelectorAll('a'));
                        const tutLink = links.find(a => 
                            a.textContent.includes('Tutorial') || 
                            a.textContent.includes('Editorial')
                        );
                        return tutLink ? tutLink.getAttribute('href') : null;
                    }""")
                    if tutorial_href:
                        break
                    time.sleep(1)

                if not tutorial_href:
                    browser.close()
                    return scraped_data

                if not tutorial_href.startswith("http"):
                    tutorial_href = "https://codeforces.com" + tutorial_href

                # --- VÀO TRANG BLOG ---
                page.goto(tutorial_href, timeout=60000)
                try:
                    page.evaluate("document.body.style.zoom = '0.2';")
                except: pass
                
                for _ in range(15):
                    if "Just a moment" not in page.title():
                        break
                    time.sleep(2)
                
                try:
                    page.wait_for_selector('.ttypography, .spoiler', timeout=30000)
                    for _ in range(5):
                        page.evaluate("window.scrollBy(0, 1500);")
                        time.sleep(1)
                except: pass
                    
                blog_html_content = page.content()
                browser.close()
                
        except Exception as e:
            print(f"  [X] Lỗi: {e}")
            return scraped_data

        if not blog_html_content or "Just a moment" in blog_html_content:
            return scraped_data

        clean_html = self.clean_mathjax(blog_html_content)
        global_soup = BeautifulSoup(clean_html, 'html.parser')
        
        # 1. Lấy Tác giả từ Global HTML (Thường nằm ở đầu Blog)
        author_tag = global_soup.find('a', class_=re.compile(r'rated-user'))
        if author_tag:
            scraped_data["author"] = author_tag.text.strip()

        # 2. CẮT LỚP DOM: Chỉ lấy phần HTML của đúng bài toán này
        isolated_soup = self._isolate_problem_html(global_soup, url, problem_title)

        # 3. Quét các thẻ Spoiler ĐƯỢC CÔ LẬP
        for spoiler in isolated_soup.find_all('div', class_='spoiler'):
            title_tag = spoiler.find('b', class_='spoiler-title')
            content_tag = spoiler.find('div', class_='spoiler-content')
            
            if not title_tag or not content_tag:
                continue
                
            spoiler_title = title_tag.text.strip().lower()
            inner_html = content_tag.decode_contents().strip()
            
            if "hint" in spoiler_title:
                scraped_data["hints"].append(inner_html)
                spoiler.decompose() # Xóa luôn khỏi DOM để không dính vào Tutorial
                
            elif "code" in spoiler_title or "solution" in spoiler_title:
                code_tag = content_tag.find('code')
                if code_tag:
                    scraped_data["code"] += code_tag.text.strip() + "\n\n"
                else:
                    scraped_data["code"] += content_tag.get_text("\n", strip=True) + "\n\n"
                spoiler.decompose() # Xóa luôn khỏi DOM

        # Lấy Tutorial: Toàn bộ nội dung CÒN LẠI sau khi đã rút hết Hint và Code
        # (Xóa luôn tiêu đề Heading của bài toán cho sạch)
        for h in isolated_soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
            h.decompose()
            
        scraped_data["tutorial_html"] = isolated_soup.decode_contents().strip()
        scraped_data["code"] = scraped_data["code"].strip()
        
        return scraped_data