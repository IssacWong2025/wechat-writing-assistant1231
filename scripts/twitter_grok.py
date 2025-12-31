# Twitter数据获取模块 - 使用xAI Grok API
# 核心优势：无需Twitter API Key，通过xAI的x_search工具搜索

import requests
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional


class TwitterGrokFetcher:
    """使用xAI Grok API获取Twitter数据"""

    def __init__(self, api_key: str, keywords: list):
        self.api_key = api_key
        self.base_url = "https://api.x.ai/v1/responses"
        self.model = "grok-4-1-fast-reasoning"
        self.keywords = keywords

    def fetch(self, hours_ago: int = 24, min_likes: int = 30) -> List[Dict]:
        """
        获取Twitter数据

        Args:
            hours_ago: 搜索最近几小时的内容
            min_likes: 最小点赞数
        """
        all_tweets = []

        for keyword in self.keywords:
            try:
                tweets = self._search_keyword(keyword, hours_ago, min_likes)
                all_tweets.extend(tweets)
                print(f"✅ Twitter '{keyword}': 获取 {len(tweets)} 条")
            except Exception as e:
                print(f"❌ Twitter '{keyword}': {str(e)}")

        return all_tweets

    def _search_keyword(self, keyword: str, hours_ago: int, min_likes: int) -> List[Dict]:
        """搜索单个关键词"""
        system_prompt = """你是"X热帖监控机器人"。你必须使用 x_search 获取真实搜索结果；禁止编造任何数据。
若字段缺失（例如 views），必须写"未知"，禁止用 0 代替。
输出必须包含可点击的 https://x.com/<user>/status/<id> 链接。"""

        user_prompt = f"""请先调用 x_search，搜索最近{hours_ago}小时内 X（Twitter）平台所有包含以下关键词的帖子：
- {keyword}

筛选条件（必须执行）：
1) 只保留：原创帖或明显与该关键词提示词/技巧/作品相关的帖子（纯搬运/无关转发剔除）
2) 点赞数 likes >= {min_likes}（硬门槛；likes 缺失视为不合格，直接剔除）
3) 浏览量 views 尽量 >= 10000（优先满足；views 缺失允许入选，但必须标注"未知"）
4) 按 likes 从高到低排序，取前10条

输出格式（JSON）：
[
  {{
    "username": "用户名",
    "description": "一句话描述（20-30字）",
    "likes": 点赞数,
    "views": 浏览数或"未知",
    "url": "https://x.com/<用户名>/status/<ID>",
    "tweet_text": "推文内容"
  }}
]

如果当天没有满足条件的内容，返回空数组[]。
重要：你需要先调用 x_search 获取结果，然后输出JSON格式的结果。"""

        response = self._call_grok_api(system_prompt, user_prompt)
        tweets = self._parse_response(response, keyword)

        return tweets

    def _call_grok_api(self, system_prompt: str, user_prompt: str) -> str:
        """调用xAI Grok API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "model": self.model,
            "temperature": 0.2,
            "max_turns": 6,
            "input": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            "tools": [
                {
                    "type": "x_search"
                }
            ]
        }

        response = requests.post(
            self.base_url,
            headers=headers,
            json=data,
            timeout=60
        )

        if response.status_code != 200:
            raise Exception(f"API调用失败: HTTP {response.status_code}")

        result = response.json()

        # 提取输出文本
        output_text = result.get("output", [])
        for item in output_text:
            if item.get("type") == "message":
                content = item.get("content", [])
                for part in content:
                    if part.get("type") == "output_text":
                        return part.get("text", "")

        return ""

    def _parse_response(self, response: str, keyword: str) -> List[Dict]:
        """解析Grok返回的JSON数据"""
        try:
            # 尝试提取JSON数组
            # 查找第一个[和最后一个]
            start = response.find("[")
            end = response.rfind("]") + 1

            if start == -1 or end == 0:
                print(f"⚠️ 未找到JSON格式")
                return []

            json_str = response[start:end]
            tweets_data = json.loads(json_str)

            # 转换为标准格式
            tweets = []
            for item in tweets_data:
                tweets.append({
                    "source": "twitter",
                    "source_name": f"Twitter搜索: {keyword}",
                    "title": item.get("description", "")[:100],
                    "content": item.get("tweet_text", ""),
                    "url": item.get("url", ""),
                    "author": item.get("username", ""),
                    "score": item.get("likes", 0),
                    "num_comments": 0,  # Twitter API不提供评论数
                    "views": item.get("views", "未知"),
                    "keyword": keyword
                })

            return tweets

        except Exception as e:
            print(f"⚠️ 解析响应失败: {str(e)}")
            print(f"响应内容: {response[:500]}")
            return []


# 测试代码
if __name__ == "__main__":
    # 需要从 https://console.x.ai/ 获取API Key
    API_KEY = "your_xai_api_key_here"

    keywords = [
        "AI prompt",
        "ChatGPT tips",
        "automation tool",
        "productivity hack"
    ]

    fetcher = TwitterGrokFetcher(API_KEY, keywords)

    print("=== 测试Twitter/Grok获取 ===")
    tweets = fetcher.fetch(hours_ago=24, min_likes=30)
    print(f"共获取 {len(tweets)} 条推文")

    for tweet in tweets[:3]:
        print(f"\n@{tweet['author']}")
        print(f"标题: {tweet['title']}")
        print(f"点赞: {tweet['score']}")
        print(f"链接: {tweet['url']}")
