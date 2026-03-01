"""
大模型判断服务
使用 Minimax API 判断需求是否偏离标准
"""
import os
import json
import requests
from typing import Dict, List

# 从环境变量获取 API Key
MINIMAX_API_KEY = os.getenv("MINIMAX_API_KEY", "sk-cp-WmhpWGprQDMOtpIMw6PyQhjZ8vCMUXeh7F7IlJEbIiFz2Lr8kfvikru008dN-lS2kkYT2xeA64LQE3x-FpaCeUDKv_TnHWaziuhPKND8xVo7Ce5o-f2zVpE")
MINIMAX_BASE_URL = "https://api.minimaxi.com/v1"
CHAT_MODEL = "MiniMax-M2.1"


SYSTEM_PROMPT = """你是非标装备制造行业的技术评审专家。
你的任务是判断客户需求是否偏离企业标准。

规则：
1. 严格逐条判断
2. 不允许遗漏
3. 只输出合法JSON
4. 不允许输出解释性文字"""


USER_PROMPT_TEMPLATE = """标准需求：{matched_standard_text}

客户需求：{requirement_text}

请判断：
1. 是否偏离（true/false）
2. 若偏离，说明偏离点
3. 保持技术严谨

强制输出格式：
{{"is_deviation": true/false, "deviation_reason": "具体偏离说明"}}"""


class LlmJudgeService:
    """大模型判断服务"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or MINIMAX_API_KEY
        self.model = CHAT_MODEL
        self.base_url = MINIMAX_BASE_URL
    
    def judge_deviation(self, 
                       requirement_text: str, 
                       matched_standard_text: str) -> Dict:
        """
        判断单个需求是否偏离
        
        Returns:
            {"is_deviation": bool, "deviation_reason": str}
        """
        user_prompt = USER_PROMPT_TEMPLATE.format(
            matched_standard_text=matched_standard_text,
            requirement_text=requirement_text
        )
        
        url = f"{self.base_url}/text/chatcompletion_v2"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.1
        }
        
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                
                # 尝试解析 JSON
                result = self._parse_json(content)
                return result
            else:
                print(f"API错误: {response.status_code} - {response.text}")
                return {
                    "is_deviation": False,
                    "deviation_reason": "模型调用失败"
                }
        except Exception as e:
            print(f"判断偏离时出错: {e}")
            return {
                "is_deviation": False,
                "deviation_reason": f"判断异常: {str(e)}"
            }
    
    def judge_batch(self, 
                   matches: List[Dict],
                   threshold: float = 0.8) -> List[Dict]:
        """
        批量判断偏离
        
        Args:
            matches: 匹配结果列表
            threshold: 相似度阈值，低于此值直接标记为偏离
            
        Returns:
            添加了偏离判断的结果列表
        """
        results = []
        
        for match in matches:
            # 如果相似度低于阈值，直接标记为偏离
            if match["below_threshold"]:
                results.append({
                    "id": match["requirement_id"],
                    "requirement_text": match["requirement_text"],
                    "matched_standard_id": match["matched_standard_id"],
                    "matched_standard_text": match["matched_standard_text"],
                    "similarity_score": match["similarity_score"],
                    "is_deviation": True,
                    "deviation_reason": f"相似度 {match['similarity_score']:.2f} 低于阈值 {threshold}，标记为潜在偏离"
                })
            else:
                # 调用大模型判断
                judge_result = self.judge_deviation(
                    match["requirement_text"],
                    match["matched_standard_text"]
                )
                
                results.append({
                    "id": match["requirement_id"],
                    "requirement_text": match["requirement_text"],
                    "matched_standard_id": match["matched_standard_id"],
                    "matched_standard_text": match["matched_standard_text"],
                    "similarity_score": match["similarity_score"],
                    "is_deviation": judge_result.get("is_deviation", False),
                    "deviation_reason": judge_result.get("deviation_reason", "")
                })
        
        return results
    
    def _parse_json(self, content: str) -> Dict:
        """解析 JSON 内容"""
        try:
            # 尝试直接解析
            return json.loads(content)
        except:
            pass
        
        # 尝试提取 JSON 块
        import re
        json_pattern = r'\{[^{}]*\}'
        matches = re.findall(json_pattern, content)
        
        for match in matches:
            try:
                return json.loads(match)
            except:
                continue
        
        # 无法解析，返回默认值
        return {
            "is_deviation": False,
            "deviation_reason": "无法解析模型输出"
        }
