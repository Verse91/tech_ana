"""
数据模型定义
"""
from pydantic import BaseModel
from typing import List, Optional


# 标准需求项
class StandardRequirement(BaseModel):
    id: int
    standard_requirement: str


# 客户需求项
class RequirementItem(BaseModel):
    id: int
    requirement_text: str


# 偏离项（最终输出）
class DeviationItem(BaseModel):
    id: int
    requirement_text: str
    matched_standard_id: Optional[int] = None
    matched_standard_text: Optional[str] = None
    similarity_score: float = 0.0
    is_deviation: bool = False
    deviation_reason: str = ""


# 上传响应
class UploadResponse(BaseModel):
    success: bool
    data: Optional[List[dict]] = None
    error: Optional[str] = None


# 比对请求
class CompareRequest(BaseModel):
    threshold: float = 0.8
    granularity: str = "fine"
    strict_mode: float = 0.9


# 比对响应
class CompareResponse(BaseModel):
    success: bool
    data: Optional[List[DeviationItem]] = None
    error: Optional[str] = None


# 历史记录
class HistoryItem(BaseModel):
    id: str
    filename: str
    upload_time: str
    status: str
    result_count: int = 0
