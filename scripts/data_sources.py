# 数据源获取模块
# 功能：从Reddit、Twitter、RSS获取内容

import requests
import feedparser
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import time


class RedditFetcher:
    """Reddit热门帖子获取器（无需API Key）"""

    def __init__(self, config: dict):
        self.config = config
        self.base_url = config["base_url"]
        self.subreddits = config["subreddits"]
        self.time_filter = config["time_filter"]
        self.limit = config["limit"]
        self.user_agent = config["user_agent"]

    def fetch(self) -> List[Dict]:
        """获取所有Reddit社区的热门帖子"""
        all_posts = []

        for subreddit in self.subreddits:
            try:
                posts = self._fetch_subreddit(subreddit)
                all_posts.extend(posts)
                print(f"✅ Reddit r/{subreddit}: 获取 {len(posts)} 条")
                time.sleep(1)  # 避免请求过快
            except Exception as e:
                print(f"❌ Reddit r/{subreddit}: {str(e)}")

        return all_posts

    def _fetch_subreddit(self, subreddit: str) -> List[Dict]:
        """获取单个subreddit的热门帖子"""
        url = f"{self.base_url}/r/{subreddit}/{self.time_filter}.json"
        headers = {"User-Agent": self.user_agent}

        # 准备请求参数
        kwargs = {
            "headers": headers,
            "timeout": 10
        }

        # 如果启用代理，添加代理设置
        if self.config.get("use_proxy", False) and self.config.get("proxies"):
            kwargs["proxies"] = self.config["proxies"]

        response = requests.get(url, **kwargs)

        if response.status_code != 200:
            raise Exception(f"HTTP {response.status_code}")

        data = response.json()

        posts = []
        if "data" in data and "children" in data["data"]:
            for item in data["data"]["children"][:self.limit]:
                post = item["data"]
                posts.append({
                    "source": "reddit",
                    "source_name": f"r/{subreddit}",
                    "title": post.get("title", ""),
                    "content": post.get("selftext", ""),
                    "url": post.get("url", ""),
                    "author": post.get("author", ""),
                    "score": post.get("score", 0),
                    "num_comments": post.get("num_comments", 0),
                    "created_utc": post.get("created_utc", 0),
                    "subreddit": subreddit
                })

        return posts


class TwitterFetcher:
    """Twitter推文获取器（需要API Key）"""

    def __init__(self, config: dict, accounts: list):
        self.config = config
        self.accounts = accounts
        self.bearer_token = config.get("bearer_token", "")
        self.base_url = config["base_url"]

    def fetch(self) -> List[Dict]:
        """获取所有账号的推文"""
        if not self.bearer_token:
            print("⚠️ Twitter: 未配置Bearer Token，跳过")
            return []

        if not self.config.get("enabled", False):
            print("⚠️ Twitter: 已禁用")
            return []

        all_tweets = []

        for account in self.accounts:
            try:
                tweets = self._fetch_user_tweets(account)
                all_tweets.extend(tweets)
                print(f"✅ Twitter @{account}: 获取 {len(tweets)} 条")
                time.sleep(1)
            except Exception as e:
                print(f"❌ Twitter @{account}: {str(e)}")

        return all_tweets

    def _fetch_user_tweets(self, username: str) -> List[Dict]:
        """获取单个用户的推文"""
        headers = {
            "Authorization": f"Bearer {self.bearer_token}",
            "Content-Type": "application/json"
        }

        # 获取用户ID
        user_url = f"{self.base_url}/users/by/username/{username}"
        response = requests.get(user_url, headers=headers, timeout=10)

        if response.status_code != 200:
            raise Exception(f"获取用户ID失败: HTTP {response.status_code}")

        user_data = response.json()
        user_id = user_data["data"]["id"]

        # 获取推文
        tweets_url = f"{self.base_url}/users/{user_id}/tweets"
        params = {
            "max_results": self.config.get("max_results", 10),
            "tweet.fields": ",".join(self.config.get("tweet_fields", []))
        }

        response = requests.get(tweets_url, headers=headers, params=params, timeout=10)

        if response.status_code != 200:
            raise Exception(f"获取推文失败: HTTP {response.status_code}")

        data = response.json()

        tweets = []
        if "data" in data:
            for tweet in data["data"]:
                tweets.append({
                    "source": "twitter",
                    "source_name": f"@{username}",
                    "title": tweet.get("text", "")[:100],  # 推文前100字作为标题
                    "content": tweet.get("text", ""),
                    "url": f"https://twitter.com/{username}/status/{tweet['id']}",
                    "author": username,
                    "score": tweet.get("public_metrics", {}).get("like_count", 0),
                    "num_comments": tweet.get("public_metrics", {}).get("reply_count", 0),
                    "created_at": tweet.get("created_at", ""),
                    "tweet_id": tweet.get("id", "")
                })

        return tweets


class RSSFetcher:
    """RSS源获取器"""

    def __init__(self, sources: dict):
        self.sources = sources

    def fetch(self) -> List[Dict]:
        """获取所有RSS源的文章"""
        all_articles = []

        for source_name, config in self.sources.items():
            if not config.get("enabled", False):
                continue

            try:
                articles = self._fetch_rss(source_name, config)
                all_articles.extend(articles)
                print(f"✅ RSS {source_name}: 获取 {len(articles)} 条")
                time.sleep(0.5)  # 避免请求过快
            except Exception as e:
                print(f"❌ RSS {source_name}: {str(e)}")

        return all_articles

    def _fetch_rss(self, source_name: str, config: dict) -> List[Dict]:
        """获取单个RSS源的文章"""
        url = config["url"]
        category = config.get("category", "未分类")
        priority = config.get("priority", 2)

        feed = feedparser.parse(url)

        if feed.bozo:
            # RSS解析错误
            if feed.bozo_exception:
                raise Exception(f"RSS解析错误: {str(feed.bozo_exception)}")
            else:
                raise Exception("RSS解析错误")

        articles = []
        for entry in feed.entries:
            # 获取发布时间
            published = entry.get("published", "")
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                try:
                    published = datetime(*entry.published_parsed[:6])
                except:
                    published = datetime.now()

            articles.append({
                "source": "rss",
                "source_name": source_name,
                "category": category,
                "priority": priority,
                "title": entry.get("title", ""),
                "content": entry.get("description", ""),
                "url": entry.get("link", ""),
                "author": entry.get("author", ""),
                "score": 0,  # RSS没有评分
                "num_comments": 0,
                "published": published,
                "summary": entry.get("summary", "")
            })

        return articles


def filter_by_time(items: List[Dict], hours_ago: int = 24) -> List[Dict]:
    """按时间过滤内容"""
    cutoff_time = datetime.now() - timedelta(hours=hours_ago)
    filtered = []

    for item in items:
        try:
            if item["source"] == "reddit":
                created_time = datetime.fromtimestamp(item["created_utc"])
            elif item["source"] == "twitter":
                # Twitter时间格式: "2025-12-30T12:00:00.000Z"
                created_time = datetime.fromisoformat(item["created_at"].replace("Z", "+00:00"))
            else:  # RSS
                created_time = item["published"]
                if isinstance(created_time, str):
                    created_time = datetime.now()  # 解析失败使用当前时间

            if created_time > cutoff_time:
                filtered.append(item)
        except:
            # 时间解析失败，保留该条目
            filtered.append(item)

    return filtered


def deduplicate(items: List[Dict]) -> List[Dict]:
    """去重（基于URL）"""
    seen_urls = set()
    unique_items = []

    for item in items:
        url = item.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_items.append(item)

    return unique_items


if __name__ == "__main__":
    # 测试代码
    from config import REDDIT_CONFIG, RSS_SOURCES

    print("=== 测试Reddit获取 ===")
    reddit_fetcher = RedditFetcher(REDDIT_CONFIG)
    reddit_posts = reddit_fetcher.fetch()
    print(f"共获取 {len(reddit_posts)} 条Reddit帖子")

    print("\n=== 测试RSS获取 ===")
    rss_fetcher = RSSFetcher(RSS_SOURCES)
    rss_articles = rss_fetcher.fetch()
    print(f"共获取 {len(rss_articles)} 条RSS文章")

    print("\n=== 测试时间过滤 ===")
    all_items = reddit_posts + rss_articles
    filtered = filter_by_time(all_items, hours_ago=24)
    print(f"最近24小时: {len(filtered)} 条")

    print("\n=== 测试去重 ===")
    unique = deduplicate(filtered)
    print(f"去重后: {len(unique)} 条")
