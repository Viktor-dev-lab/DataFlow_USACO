from markdownify import markdownify as md

def convert_scraped_data_to_markdown(problem_metadata: dict, scraped_data: dict) -> str:
    if not scraped_data:
        return ""

    # Gộp HTML
    full_html_content = f"""
    <h1>{problem_metadata['title']}</h1>
    <p><strong>Time Limit:</strong> {scraped_data.get('time_limit', '')}</p>
    <p><strong>Memory Limit:</strong> {scraped_data.get('memory_limit', '')}</p>
    
    <h2>Đề bài (Description)</h2>
    {scraped_data.get('description_html', '')}
    
    <h2>Đầu vào (Input)</h2>
    {scraped_data.get('input_spec_html', '')}
    
    <h2>Đầu ra (Output)</h2>
    {scraped_data.get('output_spec_html', '')}
    """

    # Xử lý phần Test mẫu
    sample_tests = scraped_data.get('sample_tests', [])
    if sample_tests:
        full_html_content += "\n<h2>Ví dụ (Example)</h2>\n"
        for j, test in enumerate(sample_tests):
            full_html_content += f"""
            <h3>Test {j+1}</h3>
            <p><strong>Input:</strong></p>
            <pre>{test.get('input', '')}</pre>
            <p><strong>Output:</strong></p>
            <pre>{test.get('output', '')}</pre>
            """

    # Xử lý phần Ghi chú
    note_html = scraped_data.get('note_html', '')
    if note_html:
        full_html_content += f"\n<h2>Ghi chú (Note)</h2>\n{note_html}"

    # Chuyển đổi sang Text thuần (Markdown)
    clean_text = md(full_html_content, heading_style="ATX")
    
    return clean_text