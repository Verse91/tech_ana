"""
文档解析服务
支持 docx, txt, pdf, xlsx 解析，需求项拆分
"""
import re
import json
from typing import List, Dict
from docx import Document
import pdfplumber
import openpyxl


class DocumentParser:
    """文档解析器"""
    
    @staticmethod
    def parse_docx(file_path: str) -> str:
        """解析 docx 文件"""
        doc = Document(file_path)
        text = ""
        for para in doc.paragraphs:
            text += para.text + "\n"
        return text
    
    @staticmethod
    def parse_txt(file_path: str) -> str:
        """解析 txt 文件"""
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    
    @staticmethod
    def parse_pdf(file_path: str) -> str:
        """解析 PDF 文件"""
        text = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                # 提取表格
                tables = page.extract_tables()
                if tables:
                    for table in tables:
                        for row in table:
                            if row:
                                text += " | ".join([str(cell) if cell else "" for cell in row]) + "\n"
                # 提取文本
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text
    
    @staticmethod
    def parse_xlsx(file_path: str) -> str:
        """解析 Excel 文件"""
        text = ""
        wb = openpyxl.load_workbook(file_path, data_only=True)
        
        for sheet_name in wb.sheetnames:
            sheet = wb[sheet_name]
            text += f"\n=== {sheet_name} ===\n"
            
            # 读取表格数据
            for row in sheet.iter_rows(values_only=True):
                row_text = " | ".join([str(cell) if cell is not None else "" for cell in row])
                if row_text.strip(" | "):  # 跳过空行
                    text += row_text + "\n"
        
        return text
    
    @classmethod
    def parse(cls, file_path: str) -> str:
        """根据文件类型自动解析"""
        if file_path.endswith('.docx'):
            return cls.parse_docx(file_path)
        elif file_path.endswith('.txt'):
            return cls.parse_txt(file_path)
        elif file_path.endswith('.pdf'):
            return cls.parse_pdf(file_path)
        elif file_path.endswith('.xlsx') or file_path.endswith('.xls'):
            return cls.parse_xlsx(file_path)
        else:
            raise ValueError(f"不支持的文件类型: {file_path}")


class RequirementSplitter:
    """需求项拆分器"""
    
    # 编号模式
    NUMBER_PATTERNS = [
        r'^\d+(\.\d+)*',           # 1, 1.1, 1.1.1
        r'^[一二三四五六七八九十]+、',  # 一、二、三
        r'^\([一二三四五六七八九十]+\)',  # （一）（二）
        r'^\d+、',                  # 1、2、3
        r'^第[一二三四五六七八九十]+条',  # 第一条
    ]
    
    @classmethod
    def split(cls, text: str) -> List[Dict]:
        """
        拆分需求项
        返回: [{"id": 1, "requirement_text": "..."}]
        """
        # 1. 先按编号拆分
        items = cls._split_by_number(text)
        
        # 2. 若无编号，按段落拆分
        if len(items) == 1:
            items = cls._split_by_paragraph(text)
        
        # 3. 超长内容按句号拆分
        final_items = []
        for item in items:
            if len(item["requirement_text"]) > 800:
                sub_items = cls._split_by_sentence(item["requirement_text"])
                final_items.extend(sub_items)
            else:
                final_items.append(item)
        
        # 重新编号
        result = []
        for idx, item in enumerate(final_items, 1):
            result.append({
                "id": idx,
                "requirement_text": item["requirement_text"].strip()
            })
        
        return result
    
    @classmethod
    def _split_by_number(cls, text: str) -> List[Dict]:
        """按编号拆分"""
        lines = text.split('\n')
        items = []
        current_item = {"id": 0, "text": ""}
        
        # 合并所有编号模式
        pattern = '|'.join(cls.NUMBER_PATTERNS)
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 检查是否匹配编号模式
            if re.match(pattern, line):
                # 保存前一个
                if current_item["text"]:
                    items.append(current_item)
                # 开始新项
                current_item = {"id": len(items) + 1, "text": line}
            else:
                # 追加到当前项
                current_item["text"] += " " + line
        
        # 保存最后一个
        if current_item["text"]:
            items.append(current_item)
        
        if items:
            return [{"id": i["id"], "requirement_text": i["text"]} for i in items]
        
        return [{"id": 1, "requirement_text": text}]
    
    @classmethod
    def _split_by_paragraph(cls, text: str) -> List[Dict]:
        """按段落拆分"""
        paragraphs = text.split('\n\n')
        items = []
        
        for idx, para in enumerate(paragraphs, 1):
            para = para.strip()
            if para:
                items.append({
                    "id": idx,
                    "requirement_text": para
                })
        
        if not items:
            items.append({"id": 1, "requirement_text": text})
        
        return items
    
    @classmethod
    def _split_by_sentence(cls, text: str) -> List[Dict]:
        """按句号拆分"""
        sentences = re.split(r'[。！？]', text)
        items = []
        
        for idx, sent in enumerate(sentences, 1):
            sent = sent.strip()
            if sent:
                items.append({
                    "id": idx,
                    "requirement_text": sent + "。"
                })
        
        return items


# 解析入口
def parse_document(file_path: str) -> List[Dict]:
    """解析文档并拆分需求项"""
    text = DocumentParser.parse(file_path)
    items = RequirementSplitter.split(text)
    return items
