"""
API 路由
"""
import os
import json
import uuid
from datetime import datetime
from typing import List
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.models.models import (
    UploadResponse, CompareRequest, CompareResponse,
    DeviationItem, HistoryItem
)
from app.services.document_parser import parse_document
from app.services.matching_service import MatchingService
from app.services.llm_judge_service import LlmJudgeService
from app.services.export_service import export_to_excel, export_to_docx


app = FastAPI(title="需求偏离比对系统", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 存储
UPLOAD_DIR = "./uploads"
EXPORT_DIR = "./exports"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)

# 内存存储（MVP版）
standard_requirements = []
requirement_items = []
comparison_results = []
history = []


# ============== 模型 ==============

class CompareRequest(BaseModel):
    threshold: float = 0.8
    strict_mode: float = 0.9


# ============== API 接口 ==============

@app.get("/")
async def root():
    return {"message": "需求偏离比对系统 API", "version": "1.0.0"}


@app.post("/api/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    doc_type: str = Form(...)
):
    """
    上传文档
    doc_type: "standard" | "requirement"
    """
    try:
        # 保存文件
        file_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4()}_{file.filename}")
        
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # 解析文档
        items = parse_document(file_path)
        
        # 存储
        if doc_type == "standard":
            global standard_requirements
            standard_requirements = items
        else:
            global requirement_items
            requirement_items = items
        
        # 添加历史记录
        history.append({
            "id": str(uuid.uuid4()),
            "filename": file.filename,
            "upload_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "status": "uploaded",
            "doc_type": doc_type
        })
        
        return UploadResponse(success=True, data=items)
    
    except Exception as e:
        return UploadResponse(success=False, error=str(e))


@app.post("/api/compare", response_model=CompareResponse)
async def compare_requirements(request: CompareRequest):
    """
    开始比对
    """
    global comparison_results
    
    try:
        # 检查数据
        if not standard_requirements:
            return CompareResponse(
                success=False, 
                error="请先上传标准需求文档"
            )
        
        if not requirement_items:
            return CompareResponse(
                success=False, 
                error="请先上传客户需求文档"
            )
        
        # 转换为标准格式
        standards = [
            {"id": item["id"], "standard_requirement": item["requirement_text"]}
            for item in standard_requirements
        ]
        
        # 1. 向量匹配
        matching_service = MatchingService()
        matches = matching_service.match_requirements(
            requirement_items,
            standards,
            threshold=request.threshold
        )
        
        # 2. 大模型判断
        judge_service = LLMJudgeService()
        results = judge_service.judge_batch(matches, threshold=request.threshold)
        
        # 存储结果
        comparison_results = results
        
        # 添加历史记录
        history.append({
            "id": str(uuid.uuid4()),
            "filename": "比对结果",
            "upload_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "status": "completed",
            "result_count": len(results)
        })
        
        return CompareResponse(success=True, data=results)
    
    except Exception as e:
        return CompareResponse(success=False, error=str(e))


@app.get("/api/history")
async def get_history():
    """获取历史记录"""
    return {"success": True, "data": history}


@app.get("/api/export")
async def export_results(format: str = "xlsx"):
    """
    导出结果
    format: "xlsx" | "docx"
    """
    if not comparison_results:
        raise HTTPException(status_code=400, detail="没有可导出的结果")
    
    try:
        if format == "xlsx":
            file_path = export_to_excel(comparison_results)
        else:
            file_path = export_to_docx(comparison_results)
        
        return FileResponse(
            file_path, 
            media_type="application/octet-stream",
            filename=os.path.basename(file_path)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
