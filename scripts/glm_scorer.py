# GLM-4语义评分模块
# 功能：使用GLM-4进行内容理解和评分

import requests
import json
from typing import Dict, List, Optional


class GLM4Scorer:
    """GLM-4语义评分器"""

    def __init__(self, config: dict, weights: dict, reader_profile: str):
        self.api_key = config["api_key"]
        self.base_url = config["base_url"]
        self.model = config["model"]
        self.timeout = config.get("timeout", 30)
        self.weights = weights
        self.reader_profile = reader_profile

    def score(self, item: Dict) -> Dict:
        """对单个内容项进行评分"""
        # 准备输入
        title = item.get("title", "")
        content = item.get("content", "")
        source_name = item.get("source_name", "")

        # 如果内容太长，截取前1000字符
        if len(content) > 1000:
            content = content[:1000] + "..."

        # 构建提示词
        prompt = self._build_prompt(title, content, source_name)

        try:
            # 调用GLM-4 API
            response = self._call_glm4(prompt)

            # 解析评分结果
            result = self._parse_response(response, item)

            return result

        except Exception as e:
            print(f"⚠️ 评分失败: {str(e)}")
            # 返回默认评分
            return {
                **item,
                "practicality_score": 50,
                "timeliness_score": 50,
                "relevance_score": 50,
                "ad_suspicion_score": 50,
                "final_score": 50,
                "score_reason": f"评分失败: {str(e)}"
            }

    def score_batch(self, items: List[Dict]) -> List[Dict]:
        """批量评分"""
        scored_items = []

        for i, item in enumerate(items):
            print(f"评分进度: {i+1}/{len(items)}")
            scored_item = self.score(item)
            scored_items.append(scored_item)

        return scored_items

    def _build_prompt(self, title: str, content: str, source_name: str) -> str:
        """构建GLM-4提示词"""
        prompt = f"""请评估以下内容是否适合作为公众号文章的选题素材。

【读者画像】
{self.reader_profile if self.reader_profile else "营销人、内容创作者、打工人，关注AI营销工作流、提示词、SEO、自动化工具"}

【评分标准】
请从以下4个维度评分（0-100分）：

1. 实用性 (40%权重):
   - 90-100分: 提供具体操作步骤/提示词/代码，可立即使用
   - 70-89分: 提供实用技巧或工具推荐
   - 50-69分: 有一定启发，但缺乏实操细节
   - 30-49分: 泛泛而谈，实用性较低
   - 0-29分: 完全无实用价值

2. 时效性 (20%权重):
   - 90-100分: 最新发布的工具/技巧（本周内）
   - 70-89分: 近期内容（本月内）
   - 50-69分: 内容较新（3个月内）
   - 30-49分: 内容较旧
   - 0-29分: 过时内容

3. 相关性 (30%权重):
   - 90-100分: 完全符合目标读者需求（营销场景、工作流可复用）
   - 70-89分: 基本符合需求
   - 50-69分: 有一定相关性
   - 30-49分: 相关性较低
   - 0-29分: 完全不相关

4. 广告嫌疑 (10%权重，负向指标):
   - 0-20分: 明显自推广告/求反馈/推销产品（低分表示高嫌疑）
   - 21-40分: 可能是软广
   - 41-60分: 中立，无法判断
   - 61-80分: 较有价值内容
   - 81-100分: 纯粹分享，无商业动机

【待评估内容】
来源: {source_name}
标题: {title}
内容: {content}

【输出格式】
请严格按照以下JSON格式输出（不要包含其他文字）：
{{
    "practicality": 实用性分数,
    "timeliness": 时效性分数,
    "relevance": 相关性分数,
    "ad_suspicion": 广告嫌疑分数(越高越纯碎),
    "reason": "评分理由（简短说明为什么给这些分数）"
}}
"""
        return prompt

    def _call_glm4(self, prompt: str) -> str:
        """调用GLM-4 API"""
        url = f"{self.base_url}chat/completions"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json; charset=utf-8"
        }

        data = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,  # 降低温度以获得更稳定的输出
            "max_tokens": 500
        }

        # 手动序列化JSON，确保UTF-8编码
        json_data = json.dumps(data, ensure_ascii=False)

        response = requests.post(
            url,
            headers=headers,
            data=json_data.encode('utf-8'),
            timeout=self.timeout
        )

        if response.status_code != 200:
            raise Exception(f"API调用失败: HTTP {response.status_code}")

        result = response.json()

        # 提取回复内容
        content = result["choices"][0]["message"]["content"]

        return content

    def _parse_response(self, response: str, item: Dict) -> Dict:
        """解析GLM-4的回复"""
        try:
            # 尝试提取JSON
            # 找到第一个{和最后一个}
            start = response.find("{")
            end = response.rfind("}") + 1

            if start == -1 or end == 0:
                raise Exception("未找到JSON格式")

            json_str = response[start:end]
            scores = json.loads(json_str)

            # 计算加权总分
            practicality_score = scores.get("practicality", 50)
            timeliness_score = scores.get("timeliness", 50)
            relevance_score = scores.get("relevance", 50)
            ad_suspicion_score = scores.get("ad_suspicion", 50)  # 广告嫌疑（越高越纯）

            # 广告嫌疑是负向指标，如果低于30分，强制扣分
            ad_penalty = 0
            if ad_suspicion_score < 30:
                ad_penalty = 20  # 明显广告扣20分
            elif ad_suspicion_score < 50:
                ad_penalty = 10  # 可能软广扣10分

            final_score = (
                practicality_score * self.weights["practicality"] +
                timeliness_score * self.weights["timeliness"] +
                relevance_score * self.weights["relevance"] +
                ad_suspicion_score * self.weights.get("popularity", 0.1)  # 复用popularity权重
            ) - ad_penalty

            return {
                **item,
                "practicality_score": practicality_score,
                "timeliness_score": timeliness_score,
                "relevance_score": relevance_score,
                "ad_suspicion_score": ad_suspicion_score,
                "final_score": round(final_score, 1),
                "score_reason": scores.get("reason", "")
            }

        except Exception as e:
            print(f"⚠️ 解析响应失败: {str(e)}")
            print(f"响应内容: {response}")

            # 返回默认评分
            return {
                **item,
                "practicality_score": 50,
                "timeliness_score": 50,
                "relevance_score": 50,
                "popularity_score": 50,
                "final_score": 50,
                "score_reason": f"解析失败: {str(e)}"
            }


def filter_by_score(items: List[Dict], min_score: float = 60) -> List[Dict]:
    """按评分过滤"""
    filtered = [item for item in items if item.get("final_score", 0) >= min_score]
    return filtered


def sort_by_score(items: List[Dict]) -> List[Dict]:
    """按评分降序排序"""
    sorted_items = sorted(items, key=lambda x: x.get("final_score", 0), reverse=True)
    return sorted_items


if __name__ == "__main__":
    # 测试代码
    from config import GLM4_CONFIG, SCORING_WEIGHTS, READER_PROFILE

    scorer = GLM4Scorer(GLM4_CONFIG, SCORING_WEIGHTS, READER_PROFILE)

    # 测试评分
    test_item = {
        "source": "reddit",
        "source_name": "r/LocalLLaMA",
        "title": "How to run Llama 3.1 on your laptop",
        "content": "Here's a complete guide with step-by-step instructions...",
        "url": "https://reddit.com/...",
        "score": 500
    }

    print("=== 测试GLM-4评分 ===")
    result = scorer.score(test_item)

    print(f"\n标题: {result['title']}")
    print(f"实用性: {result['practicality_score']}")
    print(f"时效性: {result['timeliness_score']}")
    print(f"相关性: {result['relevance_score']}")
    print(f"热度: {result['popularity_score']}")
    print(f"总分: {result['final_score']}")
    print(f"理由: {result['score_reason']}")
