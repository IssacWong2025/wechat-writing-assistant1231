# Twitter专属的GLM-4评分模块
# 评分维度：快速价值35% + 爆款潜力25% + 权威性20% + 互动质量20%

import requests
import json
from typing import Dict, List


class TwitterScorer:
    """Twitter内容专属评分器"""

    def __init__(self, glm_config: dict, weights: dict, reader_profile: str):
        self.api_key = glm_config["api_key"]
        self.base_url = glm_config["base_url"]
        self.model = glm_config["model"]
        self.timeout = glm_config.get("timeout", 30)
        self.weights = weights
        self.reader_profile = reader_profile

    def score(self, item: Dict) -> Dict:
        """对单个Twitter内容进行评分"""
        # 准备输入
        author = item.get("author", "")
        content = item.get("content", "")
        likes = item.get("score", 0)
        retweets = item.get("retweets", 0)
        source_type = item.get("source_type", "keyword")  # "keyword" or "expert"

        # 专家信息
        expert_name = item.get("expert_name", "")
        expert_category = item.get("expert_category", "")
        expert_priority = item.get("expert_priority", 2)

        # 构建提示词
        prompt = self._build_prompt(author, content, likes, retweets, source_type, expert_name, expert_category)

        try:
            # 调用GLM-4 API
            response = self._call_glm4(prompt)

            # 解析评分结果
            result = self._parse_response(response, item)

            return result

        except Exception as e:
            print(f"⚠️ Twitter评分失败: {str(e)}")
            # 返回默认评分
            return {
                **item,
                "quick_value_score": 50,
                "viral_potential_score": 50,
                "authority_score": 50,
                "engagement_score": 50,
                "final_score": 50,
                "score_reason": f"评分失败: {str(e)}"
            }

    def score_batch(self, items: List[Dict]) -> List[Dict]:
        """批量评分Twitter内容"""
        scored_items = []

        for i, item in enumerate(items):
            print(f"Twitter评分进度: {i+1}/{len(items)}")
            scored_item = self.score(item)
            scored_items.append(scored_item)

        return scored_items

    def _build_prompt(self, author: str, content: str, likes: int, retweets: int,
                     source_type: str, expert_name: str = "", expert_category: str = "") -> str:
        """构建Twitter专属的GLM-4提示词"""

        expert_info = ""
        if source_type == "expert":
            expert_info = f"""
专家信息：
- 姓名：{expert_name}
- 领域：{expert_category}
- 这是该领域的专家，其观点具有较高的权威性
"""

        prompt = f"""你是Twitter内容质量评估专家。请评估以下推文是否适合作为公众号选题灵感。

【读者画像】
{self.reader_profile if self.reader_profile else "营销人、内容创作者、打工人，关注AI营销工作流、提示词、SEO、自动化工具"}

【Twitter内容特点】
- 短小精悍（280字符限制）
- 重点在"快"和"新"
- 偏向"灵感"和"观点"，而非完整教程
- 关注趋势和热点话题
{expert_info}

【待评估推文】
作者：@{author}
内容：{content}
数据：点赞{likes} | 转发{retweets}

【评分标准】
请从以下5个维度评分（0-100分）：

1. 快速价值 (30%权重):
   - 90-100分: 提供具体工具链接/提示词，立即可用
   - 70-89分: 有实用建议或技巧，能快速应用
   - 50-69分: 有启发但缺乏细节，需要进一步探索
   - 30-49分: 泛泛而谈，实用性较低
   - 0-29分: 完全无实用价值

2. 爆款潜力 (20%权重):
   - 90-100分: 前瞻性观点、独特角度、可能引发热议
   - 70-89分: 有新意但不罕见，有一定传播性
   - 50-69分: 常规观点，中规中矩
   - 30-49分: 陈词滥调，缺乏新意
   - 0-29分: 完全无价值

3. 权威性 (15%权重):
   - 90-100分: 领域专家、官方账号、知名研究者
   - 70-89分: 有一定影响力的博主、从业者
   - 50-69分: 普通用户但有见解
   - 30-49分: 匿名用户或身份不明
   - 0-29分: 可疑账号或低质量账号

4. 互动质量 (15%权重):
   - 90-100分: 高质量讨论/补充/辩论
   - 70-89分: 有一定互动和讨论
   - 50-69分: 互动一般
   - 30-49分: 互动少或质量低
   - 0-29分: 无互动或全是垃圾评论

5. 公众号定位匹配度 (20%权重，新增):
   - 90-100分: 完美匹配"AI营销工作流"场景（提示词/工具/自动化/SEO/增长实验）
   - 70-89分: 较好匹配，有营销或效率提升角度
   - 50-69分: 有一定关联，但需要较多转化
   - 30-49分: 匹配度低，需要大量二次创作
   - 0-29分: 完全不匹配（如纯技术新闻/娱乐/带货）

【输出格式】
请严格按照以下JSON格式输出（不要包含其他文字）：
{{
    "quick_value": 快速价值分数,
    "viral_potential": 爆款潜力分数,
    "authority": 权威性分数,
    "engagement": 互动质量分数,
    "account_match": 公众号定位匹配度分数,
    "reason": "评分理由（简短说明）",
    "tags": ["标签1", "标签2"]  # 如：工具推荐、观点、提示词
}}
"""
        return prompt

    def _call_glm4(self, prompt: str) -> str:
        """调用GLM-4 API"""
        url = f"{self.base_url}chat/completions"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": 500
        }

        response = requests.post(
            url,
            headers=headers,
            json=data,
            timeout=self.timeout
        )

        if response.status_code != 200:
            raise Exception(f"API调用失败: HTTP {response.status_code}")

        result = response.json()
        content = result["choices"][0]["message"]["content"]

        return content

    def _parse_response(self, response: str, item: Dict) -> Dict:
        """解析GLM-4的回复"""
        try:
            # 尝试提取JSON
            start = response.find("{")
            end = response.rfind("}") + 1

            if start == -1 or end == 0:
                raise Exception("未找到JSON格式")

            json_str = response[start:end]
            scores = json.loads(json_str)

            # 计算加权总分
            quick_value = scores.get("quick_value", 50)
            viral_potential = scores.get("viral_potential", 50)
            authority = scores.get("authority", 50)
            engagement = scores.get("engagement", 50)
            account_match = scores.get("account_match", 50)  # 公众号定位匹配度

            # 公众号定位匹配度硬门槛（低于60分直接淘汰）
            if account_match < 60:
                final_score = 0  # 直接淘汰
            else:
                final_score = (
                    quick_value * 0.30 +
                    viral_potential * 0.20 +
                    authority * 0.15 +
                    engagement * 0.15 +
                    account_match * 0.20
                )

            return {
                **item,
                "quick_value_score": quick_value,
                "viral_potential_score": viral_potential,
                "authority_score": authority,
                "engagement_score": engagement,
                "account_match_score": account_match,
                "final_score": round(final_score, 1),
                "score_reason": scores.get("reason", ""),
                "tags": scores.get("tags", [])
            }

        except Exception as e:
            print(f"⚠️ 解析响应失败: {str(e)}")
            # 返回默认评分
            return {
                **item,
                "quick_value_score": 50,
                "viral_potential_score": 50,
                "authority_score": 50,
                "engagement_score": 50,
                "account_match_score": 50,
                "final_score": 50,
                "score_reason": f"解析失败: {str(e)}",
                "tags": []
            }


def filter_by_score(items: List[Dict], min_score: float = 55) -> List[Dict]:
    """按评分过滤（Twitter专用）"""
    filtered = [item for item in items if item.get("final_score", 0) >= min_score]
    return filtered


def sort_by_score(items: List[Dict]) -> List[Dict]:
    """按评分降序排序"""
    sorted_items = sorted(items, key=lambda x: x.get("final_score", 0), reverse=True)
    return sorted_items
