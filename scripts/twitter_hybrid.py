# Twitter数据获取模块 - 混合模式（关键词+专家）
# 功能：支持关键词搜索和专家追踪混合使用

import requests
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional


class TwitterGrokFetcherHybrid:
    """
    Twitter数据获取器 - 混合模式

    支持两种数据源：
    1. 关键词搜索（发现新内容）
    2. 专家追踪（跟踪权威观点）
    """

    def __init__(self, xai_api_key: str, keywords: list, experts: list, config: dict):
        self.xai_api_key = xai_api_key
        self.keywords = keywords
        self.experts = experts
        self.config = config

        # Grok API配置
        self.xai_base_url = "https://api.x.ai/v1/responses"
        self.grok_model = "grok-4-1-fast-reasoning"

        # 混合模式配置
        self.strategy = config.get("strategy", "hybrid")
        self.allocation = config.get("allocation", {"keywords_ratio": 0.6, "experts_ratio": 0.4})
        self.filters = config.get("filters", {})

    def fetch(self) -> List[Dict]:
        """
        混合模式获取Twitter数据

        Returns:
            List[Dict]: 推文列表
        """
        all_tweets = []

        # 1. 关键词搜索
        if self.strategy in ["hybrid", "keywords_only"]:
            print("\n🔍 关键词搜索模式...")
            keywords_tweets = self._fetch_by_keywords()
            all_tweets.extend(keywords_tweets)
            print(f"✅ 关键词搜索: 获取 {len(keywords_tweets)} 条")

        # 2. 专家追踪
        if self.strategy in ["hybrid", "experts_only"]:
            print("\n👨‍🏫 专家追踪模式...")
            experts_tweets = self._fetch_by_experts()
            all_tweets.extend(experts_tweets)
            print(f"✅ 专家追踪: 获取 {len(experts_tweets)} 条")

        return all_tweets

    def _fetch_by_keywords(self) -> List[Dict]:
        """通过关键词搜索获取推文"""
        tweets = []

        for keyword in self.keywords:
            try:
                keyword_tweets = self._search_keyword(keyword)
                tweets.extend(keyword_tweets)
            except Exception as e:
                print(f"⚠️ 关键词 '{keyword}' 搜索失败: {str(e)}")

        return tweets

    def _fetch_by_experts(self) -> List[Dict]:
        """通过专家追踪获取推文"""
        tweets = []

        # 按优先级分组
        experts_by_priority = {}
        for expert in self.experts:
            priority = expert.get("priority", 2)
            if priority not in experts_by_priority:
                experts_by_priority[priority] = []
            experts_by_priority[priority].append(expert)

        # 按优先级追踪（高优先级先处理）
        for priority in sorted(experts_by_priority.keys()):
            experts_list = experts_by_priority[priority]

            for expert in experts_list:
                try:
                    expert_tweets = self._search_expert(expert)
                    tweets.extend(expert_tweets)
                except Exception as e:
                    print(f"⚠️ 专家 @{expert['username']} 追踪失败: {str(e)}")

        return tweets

    def _search_keyword(self, keyword: str) -> List[Dict]:
        """搜索单个关键词"""
        system_prompt = """你是Twitter数据搜索助手。使用x_search工具搜索推文并返回原始数据。
要求：
1. 必须调用x_search工具
2. 搜索包含指定关键词的推文
3. 筛选条件：
   - likes >= {min_likes}
   - retweets >= {min_retweets}
4. 按likes降序排序
5. 返回纯JSON格式
"""

        user_prompt = f"""搜索最近{self.filters['hours_ago']}小时内包含"{keyword}"的推文。

筛选条件：
- 点赞数 >= {self.filters['min_likes']}
- 转发数 >= {self.filters['min_retweets']}
- 排除垃圾内容（crypto, giveaway等）
- 按点赞数从高到低排序
- 取前{self.filters['max_results_per_source']}条

返回格式（纯JSON数组）：
[
  {{
    "username": "用户名",
    "text": "推文完整内容",
    "likes": 点赞数,
    "retweets": 转发数,
    "url": "推文链接",
    "created_at": "发布时间"
  }}
]

只返回JSON数组，不要有任何其他文字。"""

        response_text = self._call_grok_api(system_prompt, user_prompt)
        tweets = self._parse_response(response_text, keyword, "keyword")

        return tweets

    def _search_expert(self, expert: dict) -> List[Dict]:
        """搜索单个专家的推文"""
        username = expert['username']
        name = expert.get('name', username)
        category = expert.get('category', '未分类')

        system_prompt = """你是Twitter数据搜索助手。使用x_search工具搜索推文并返回原始数据。
要求：
1. 必须调用x_search工具
2. 搜索特定用户的推文
3. 返回纯JSON格式
"""

        user_prompt = f"""搜索 @{username} ({name}) 的最近推文。

筛选条件：
- 时间范围：最近{self.filters['hours_ago']}小时
- 最小点赞：{self.filters['min_likes']}
- 按点赞数从高到低排序
- 取前{self.filters['max_results_per_source']}条

返回格式（纯JSON数组）：
[
  {{
    "username": "{username}",
    "text": "推文完整内容",
    "likes": 点赞数,
    "retweets": 转发数,
    "url": "推文链接",
    "created_at": "发布时间"
  }}
]

只返回JSON数组，不要有任何其他文字。"""

        response_text = self._call_grok_api(system_prompt, user_prompt)
        tweets = self._parse_response(response_text, username, "expert", expert)

        # 标记专家信息
        for tweet in tweets:
            tweet['expert_name'] = name
            tweet['expert_category'] = category
            tweet['expert_priority'] = expert.get('priority', 2)

        return tweets

    def _call_grok_api(self, system_prompt: str, user_prompt: str) -> str:
        """调用xAI Grok API"""
        headers = {
            "Authorization": f"Bearer {self.xai_api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "model": self.grok_model,
            "temperature": 0.1,
            "max_tokens": 2000,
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
            self.xai_base_url,
            headers=headers,
            json=data,
            timeout=60
        )

        if response.status_code != 200:
            raise Exception(f"Grok API调用失败: HTTP {response.status_code}")

        result = response.json()
        output_text = self._extract_output_text(result)

        return output_text

    def _extract_output_text(self, result: dict) -> str:
        """从Grok API响应中提取文本"""
        try:
            output = result.get("output", [])
            for item in output:
                if item.get("type") == "message":
                    content = item.get("content", [])
                    for part in content:
                        if part.get("type") == "output_text":
                            return part.get("text", "")
            return ""
        except:
            return ""

    def _parse_response(self, response: str, source_name: str, source_type: str, expert_info: dict = None) -> List[Dict]:
        """解析Grok返回的JSON数据"""
        try:
            # 提取JSON数组
            start = response.find("[")
            end = response.rfind("]") + 1

            if start == -1 or end == 0:
                return []

            json_str = response[start:end]
            tweets_data = json.loads(json_str)

            if not isinstance(tweets_data, list):
                return []

            # 转换为标准格式
            tweets = []
            for item in tweets_data:
                tweet = {
                    "source": "twitter",
                    "source_name": f"Twitter: {source_name}",
                    "source_type": source_type,  # "keyword" or "expert"
                    "title": item.get("text", "")[:100],
                    "content": item.get("text", ""),
                    "url": item.get("url", ""),
                    "author": item.get("username", ""),
                    "score": item.get("likes", 0),
                    "num_comments": 0,
                    "retweets": item.get("retweets", 0),
                    "created_at": item.get("created_at", ""),
                }

                # 如果是专家推文，添加专家信息
                if source_type == "expert" and expert_info:
                    tweet['expert_name'] = expert_info.get('name', '')
                    tweet['expert_category'] = expert_info.get('category', '')
                    tweet['expert_priority'] = expert_info.get('priority', 2)

                # 预留评分字段
                tweet.update({
                    "quick_value_score": None,
                    "viral_potential_score": None,
                    "authority_score": None,
                    "engagement_score": None,
                    "final_score": None,
                    "score_reason": None,
                })

                tweets.append(tweet)

            return tweets

        except json.JSONDecodeError:
            return []
        except Exception:
            return []


# 测试代码
if __name__ == "__main__":
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    from config import XAI_CONFIG, TWITTER_KEYWORDS, TWITTER_EXPERTS, TWITTER_HYBRID_CONFIG

    print("=" * 60)
    print("Twitter混合模式测试")
    print("=" * 60)

    fetcher = TwitterGrokFetcherHybrid(
        XAI_CONFIG["api_key"],
        TWITTER_KEYWORDS,
        TWITTER_EXPERTS,
        TWITTER_HYBRID_CONFIG
    )

    print(f"\n策略: {TWITTER_HYBRID_CONFIG['strategy']}")
    print(f"关键词数量: {len(TWITTER_KEYWORDS)}")
    print(f"专家数量: {len(TWITTER_EXPERTS)}")
    print(f"分配比例: 关键词{TWITTER_HYBRID_CONFIG['allocation']['keywords_ratio']*100:.0f}% / 专家{TWITTER_HYBRID_CONFIG['allocation']['experts_ratio']*100:.0f}%")

    print("\n" + "=" * 60)
    print("开始获取...")
    print("=" * 60)

    tweets = fetcher.fetch()

    print(f"\n{'=' * 60}")
    print(f"✅ 总计获取: {len(tweets)} 条推文")
    print(f"{'=' * 60}")

    if tweets:
        # 统计来源
        from_keyword = [t for t in tweets if t['source_type'] == 'keyword']
        from_expert = [t for t in tweets if t['source_type'] == 'expert']

        print(f"\n关键词搜索: {len(from_keyword)} 条")
        print(f"专家追踪: {len(from_expert)} 条")

        # 显示前3条
        print("\n前3条推文:")
        for i, tweet in enumerate(tweets[:3], 1):
            print(f"\n{i}. @{tweet['author']}")
            if tweet['source_type'] == 'expert':
                print(f"   类型: 专家 ({tweet.get('expert_category', '')})")
            else:
                print(f"   类型: 关键词 ({tweet['source_name']})")
            print(f"   内容: {tweet['title'][:60]}...")
            print(f"   点赞: {tweet['score']}")
            print(f"   链接: {tweet['url']}")
