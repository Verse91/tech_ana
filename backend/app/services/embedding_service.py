"""
Embedding 服务 - 使用本地 sentence-transformers (免费)
"""
import numpy as np
from typing import List, Dict
from sentence_transformers import SentenceTransformer


# 使用本地模型 (免费)
MODEL_NAME = 'paraphrase-multilingual-MiniLM-L12-v2'


class EmbeddingService:
    """Embedding 服务"""
    
    def __init__(self):
        print(f"加载Embedding模型: {MODEL_NAME}")
        self.model = SentenceTransformer(MODEL_NAME)
    
    def get_embedding(self, text: str) -> List[float]:
        """获取单个文本的 embedding"""
        embedding = self.model.encode(text)
        return embedding.tolist()
    
    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """批量获取 embedding"""
        embeddings = self.model.encode(texts)
        return embeddings.tolist()


class SimilarityCalculator:
    """相似度计算"""
    
    @staticmethod
    def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
        """计算余弦相似度"""
        v1 = np.array(vec1)
        v2 = np.array(vec2)
        
        dot_product = np.dot(v1, v2)
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return float(dot_product / (norm1 * norm2))
    
    @classmethod
    def find_best_match(cls, 
                       requirement_embedding: List[float],
                       standard_embeddings: List[Dict],
                       threshold: float = 0.8) -> Dict:
        """
        找到最佳匹配
        
        Args:
            requirement_embedding: 需求项向量
            standard_embeddings: 标准项列表 [{"id": 1, "text": "...", "embedding": [...]}]
            threshold: 相似度阈值
            
        Returns:
            {"standard_id": int, "standard_text": str, "score": float}
        """
        best_match = {
            "standard_id": None,
            "standard_text": None,
            "score": 0.0
        }
        
        for std in standard_embeddings:
            score = cls.cosine_similarity(requirement_embedding, std["embedding"])
            
            if score > best_match["score"]:
                best_match = {
                    "standard_id": std["id"],
                    "standard_text": std["text"],
                    "score": score
                }
        
        return best_match
