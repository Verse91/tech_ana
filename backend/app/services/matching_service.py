"""
相似度匹配服务
"""
from typing import List, Dict
from .embedding_service import EmbeddingService, SimilarityCalculator


class MatchingService:
    """匹配服务"""
    
    def __init__(self):
        self.embedding_service = EmbeddingService()
    
    def match_requirements(self,
                          requirements: List[Dict],
                          standards: List[Dict],
                          threshold: float = 0.8) -> List[Dict]:
        """
        匹配需求项与标准项
        
        Args:
            requirements: 需求项列表 [{"id": 1, "requirement_text": "..."}]
            standards: 标准项列表 [{"id": 1, "standard_requirement": "..."}]
            threshold: 相似度阈值
            
        Returns:
            匹配结果列表
        """
        # 1. 获取所有标准项的 embedding
        print(f"正在生成 {len(standards)} 个标准项的 embedding...")
        standard_texts = [s["standard_requirement"] for s in standards]
        standard_embeddings = self.embedding_service.get_embeddings(standard_texts)
        
        # 构建标准项 embedding 列表
        std_embed_list = []
        for i, std in enumerate(standards):
            std_embed_list.append({
                "id": std["id"],
                "text": std["standard_requirement"],
                "embedding": standard_embeddings[i]
            })
        
        # 2. 对每个需求项进行匹配
        results = []
        for req in requirements:
            # 获取需求项 embedding
            req_embedding = self.embedding_service.get_embedding(req["requirement_text"])
            
            # 找最佳匹配
            best_match = SimilarityCalculator.find_best_match(
                req_embedding, 
                std_embed_list, 
                threshold
            )
            
            results.append({
                "requirement_id": req["id"],
                "requirement_text": req["requirement_text"],
                "matched_standard_id": best_match["standard_id"],
                "matched_standard_text": best_match["standard_text"],
                "similarity_score": best_match["score"],
                "below_threshold": best_match["score"] < threshold
            })
        
        return results
