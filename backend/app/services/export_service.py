"""
导出服务
"""
import os
from datetime import datetime
from typing import List, Dict
import pandas as pd
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH


EXPORT_DIR = "./exports"
os.makedirs(EXPORT_DIR, exist_ok=True)


def export_to_excel(results: List[Dict]) -> str:
    """导出为 Excel"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"偏离响应表_{timestamp}.xlsx"
    filepath = os.path.join(EXPORT_DIR, filename)
    
    # 准备数据
    data = []
    for item in results:
        data.append({
            "ID": item["id"],
            "需求文本": item["requirement_text"],
            "匹配标准ID": item["matched_standard_id"] or "-",
            "匹配标准文本": item["matched_standard_text"] or "-",
            "相似度": f"{item['similarity_score']:.2f}",
            "是否偏离": "是" if item["is_deviation"] else "否",
            "偏离原因": item["deviation_reason"]
        })
    
    df = pd.DataFrame(data)
    df.to_excel(filepath, index=False)
    
    return filepath


def export_to_docx(results: List[Dict]) -> str:
    """导出为 Word"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"偏离响应表_{timestamp}.docx"
    filepath = os.path.join(EXPORT_DIR, filename)
    
    doc = Document()
    
    # 标题
    title = doc.add_heading("偏离响应表", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # 添加时间
    doc.add_paragraph(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    doc.add_paragraph("")
    
    # 表格
    table = doc.add_table(rows=1, cols=7)
    table.style = 'Light Grid Accent 1'
    
    # 表头
    headers = ["ID", "需求文本", "匹配标准ID", "匹配标准文本", "相似度", "是否偏离", "偏离原因"]
    header_cells = table.rows[0].cells
    for i, header in enumerate(headers):
        header_cells[i].text = header
    
    # 数据行
    for item in results:
        row_cells = table.add_row().cells
        row_cells[0].text = str(item["id"])
        row_cells[1].text = item["requirement_text"][:50] + "..." if len(item["requirement_text"]) > 50 else item["requirement_text"]
        row_cells[2].text = str(item["matched_standard_id"]) if item["matched_standard_id"] else "-"
        row_cells[3].text = (item["matched_standard_text"][:30] + "..." if len(item["matched_standard_text"] or "") > 30 else item["matched_standard_text"]) if item["matched_standard_text"] else "-"
        row_cells[4].text = f"{item['similarity_score']:.2f}"
        row_cells[5].text = "是" if item["is_deviation"] else "否"
        row_cells[6].text = item["deviation_reason"]
    
    doc.save(filepath)
    return filepath
