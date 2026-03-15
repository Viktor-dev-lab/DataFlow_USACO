from markdownify import markdownify as md
import re

def convert_solution_to_markdown(solution_data: dict) -> dict:
    """
    Gộp và chuyển đổi dữ liệu Solution (HTML thô) sang Markdown chuẩn.
    Bảo vệ tuyệt đối công thức LaTeX.
    """
    if not solution_data:
        return {}

    # 1. Xử lý Hints
    markdown_hints = []
    for i, hint_html in enumerate(solution_data.get('hints', [])):
        # Tạo HTML ảo cho Hint
        hint_wrapper = f"<h3>Hint {i+1}</h3>\n{hint_html}"
        # Dịch sang MD
        md_hint = md(
            hint_wrapper, 
            heading_style="ATX",
            escape_asterisks=False, 
            escape_underscores=False,
            escape_misc=False
        )
        markdown_hints.append(md_hint.strip())

    # 2. Xử lý Tutorial
    tutorial_html = solution_data.get('tutorial_html', '')
    tutorial_md = ""
    if tutorial_html:
        # Loại bỏ thủ công mấy cái thẻ Vote/Rate rác còn sót lại (nếu có)
        tutorial_html = re.sub(r'<div class="spoiler"><b class="spoiler-title">(Rate|Vote).*?</div></div>', '', tutorial_html, flags=re.DOTALL)
        
        tutorial_wrapper = f"<h2>Tutorial</h2>\n{tutorial_html}"
        tutorial_md = md(
            tutorial_wrapper, 
            heading_style="ATX",
            escape_asterisks=False, 
            escape_underscores=False,
            escape_misc=False
        )

    # Dọn dẹp dòng trống thừa
    tutorial_md = re.sub(r'\n{3,}', '\n\n', tutorial_md).strip()

    # 3. Trả về format đã làm sạch
    return {
        "author": solution_data.get("author", "Ẩn danh"),
        "hints": markdown_hints,
        "tutorial_md": tutorial_md,
        "code": solution_data.get("code", "") # Code thường đã là text thuần rồi
    }