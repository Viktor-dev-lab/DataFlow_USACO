import time
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

class CodeforcesScraper:
    def __init__(self):
        # Playwright sẽ tự động quản lý trình duyệt, không cần cấu hình header thủ công ở đây
        pass

    def clean_mathjax(self, html_string: str) -> str:
        """
        Hàm rửa dữ liệu: Loại bỏ các thẻ <span> rác của MathJax 
        và trích xuất lại công thức LaTeX nguyên bản.
        """
        if not html_string: 
            return ""
            
        soup = BeautifulSoup(html_string, 'html.parser')

        # 1. Trích xuất công thức LaTeX từ thẻ <script type="math/tex">
        for script in soup.find_all('script', type=lambda t: t and t.startswith('math/tex')):
            latex_code = script.string if script.string else ""
            
            # Phân biệt công thức nội tuyến (inline) và công thức khối (display)
            if 'mode=display' in script.get('type', ''):
                math_text = f"$${latex_code}$$"
            else:
                math_text = f"${latex_code}$"
                
            # Thay thế thẻ script bằng đoạn text chứa LaTeX thuần
            script.replace_with(math_text)

        # 2. Xóa sổ toàn bộ các thẻ span tạo giao diện của MathJax để làm nhẹ HTML
        for garbage in soup.find_all('span', class_=lambda c: c and ('MathJax_Preview' in c or 'MathJax' in c)):
            garbage.decompose() 

        return str(soup)

    def scrape_problem_html(self, url: str) -> dict:
        """
        Dùng trình duyệt thật (Playwright) để vượt Cloudflare và bóc tách nội dung bài tập.
        """
        print(f"  [Scraper] Bật Playwright cào từ: {url}")
        
        html_content = ""
        try:
            with sync_playwright() as p:
                # Mở trình duyệt ẩn. Nếu bị block gắt quá, bạn đổi headless=False để xem trực tiếp
                browser = p.chromium.launch(headless=True) 
                page = browser.new_page(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                )
                
                page.goto(url)
                
                # Chờ tối đa 20 giây cho đến khi nội dung bài toán xuất hiện (Vượt Cloudflare)
                page.wait_for_selector('.problem-statement', timeout=20000)
                html_content = page.content()
                
                browser.close()
                
        except Exception as e:
            print(f"  [!] Lỗi khi cào bằng Playwright: {e}")
            return None

        # ==========================================
        # PHẦN BÓC TÁCH HTML (BEAUTIFULSOUP)
        # ==========================================
        soup = BeautifulSoup(html_content, 'html.parser')
        problem_statement = soup.find('div', class_='problem-statement')
        
        if not problem_statement:
            print(f"  [!] Không tìm thấy nội dung bài tập.")
            return None

        scraped_data = {
            "time_limit": "", 
            "memory_limit": "", 
            "description_html": "",
            "input_spec_html": "", 
            "output_spec_html": "",
            "sample_tests": [], 
            "note_html": ""
        }

        # 1. Lấy Header (Thời gian & Bộ nhớ)
        header = problem_statement.find('div', class_='header')
        if header:
            time_div = header.find('div', class_='time-limit')
            if time_div: scraped_data["time_limit"] = time_div.contents[-1].strip() if time_div.contents else ""
            
            mem_div = header.find('div', class_='memory-limit')
            if mem_div: scraped_data["memory_limit"] = mem_div.contents[-1].strip() if mem_div.contents else ""

        # 2. Lấy Đề bài chính (Description)
        description_html = ""
        for child in problem_statement.find_all('div', recursive=False)[1:]:
            if 'class' in child.attrs and any(c in child['class'] for c in ['input-specification', 'output-specification', 'sample-tests', 'note']):
                break
            description_html += str(child)
            
        # RỬA DỮ LIỆU ĐỀ BÀI
        scraped_data["description_html"] = self.clean_mathjax(description_html)

        # 3. Lấy Input/Output Specs
        input_spec = problem_statement.find('div', class_='input-specification')
        if input_spec: 
            scraped_data["input_spec_html"] = self.clean_mathjax(str(input_spec))
        
        output_spec = problem_statement.find('div', class_='output-specification')
        if output_spec: 
            scraped_data["output_spec_html"] = self.clean_mathjax(str(output_spec))

        # 4. Lấy Sample Tests (Test mẫu - Giữ nguyên không cần clean vì là text thuần)
        sample_tests_section = problem_statement.find('div', class_='sample-tests')
        if sample_tests_section:
            sample_divs = sample_tests_section.find_all('div', class_='sample-test')
            for test in sample_divs:
                inputs = test.find_all('div', class_='input')
                outputs = test.find_all('div', class_='output')
                for i in range(len(inputs)):
                    in_pre = inputs[i].find('pre')
                    out_pre = outputs[i].find('pre')
                    in_text = in_pre.get_text(separator='\n').strip() if in_pre else ""
                    out_text = out_pre.get_text(separator='\n').strip() if out_pre else ""
                    scraped_data["sample_tests"].append({"input": in_text, "output": out_text})

        # 5. Lấy Note (nếu có)
        note = problem_statement.find('div', class_='note')
        if note: 
            scraped_data["note_html"] = self.clean_mathjax(str(note))

        return scraped_data