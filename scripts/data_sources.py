# 数据源获取模块
# 功能：从Reddit、Twitter、RSS获取内容

import requests
import feedparser
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Optional
import time

# 配置日志
logger = logging.getLogger(__name__)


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
        """获取单个subreddit的热门帖子（包含评论情感分析）"""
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

                # 获取评论情感
                comment_sentiment = self._analyze_post_comments(post.get("permalink", ""))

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
                    "subreddit": subreddit,
                    "top_comment_sentiment": comment_sentiment  # 新增：评论情感
                })

        return posts

    def _analyze_post_comments(self, permalink: str) -> Optional[str]:
        """分析帖子的评论情感（正面/负面/混合）"""
        try:
            # 获取评论JSON
            comment_url = f"{self.base_url}{permalink}.json"
            headers = {"User-Agent": self.user_agent}

            kwargs = {"headers": headers, "timeout": 10}
            if self.config.get("use_proxy", False) and self.config.get("proxies"):
                kwargs["proxies"] = self.config["proxies"]

            response = requests.get(comment_url, **kwargs)
            if response.status_code != 200:
                return None

            data = response.json()

            # 提取前5条评论
            comments = []
            if len(data) > 1 and "data" in data[1]:
                for comment_item in data[1]["data"]["children"][:5]:
                    comment = comment_item.get("data", {})
                    comment_text = comment.get("body", "")
                    comment_score = comment.get("score", 0)

                    if comment_text and comment_score > 0:  # 只看正面评分的评论
                        comments.append({
                            "text": comment_text[:500],  # 限制长度
                            "score": comment_score
                        })

            if not comments:
                return None

            # 分析评论情感（简单版本：基于关键词）
            positive_count = 0
            negative_count = 0

            for comment in comments:
                text = comment["text"].lower()

                # 正面关键词
                positive_keywords = [
                    "thanks", "helpful", "useful", "great", "awesome", "love",
                    "good", "amazing", "perfect", "work", "saved", "appreciate"
                ]
                # 负面关键词
                negative_keywords = [
                    "wrong", "bad", "doesn't work", "broken", "useless", "waste",
                    "problem", "issue", "error", "fail", "scam", "spam", "misleading"
                ]

                positive_score = sum(1 for kw in positive_keywords if kw in text)
                negative_score = sum(1 for kw in negative_keywords if kw in text)

                if positive_score > negative_score:
                    positive_count += 1
                elif negative_score > positive_score:
                    negative_count += 1

            # 判断整体情感
            if positive_count > negative_count and positive_count >= 2:
                return "positive"
            elif negative_count > positive_count and negative_count >= 2:
                return "negative"
            elif positive_count > 0 or negative_count > 0:
                return "mixed"
            else:
                return None

        except Exception as e:
            logger.debug(f"评论分析失败: {e}")
            return None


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
    """
    按时间过滤内容（统一使用UTC时区）

    安全改进：
    - cutoff_time 必须是 timezone-aware (UTC)
    - 所有数据源的 created_time 都转换为 timezone-aware UTC
    - 解析失败时记录 warning 并丢弃该条目（不默认放行）
    """
    # 1. cutoff_time 必须是 timezone-aware (UTC)
    cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours_ago)
    filtered = []

    for item in items:
        try:
            created_time = None

            # 2. 根据数据源类型解析时间并转换为 timezone-aware UTC
            if item["source"] == "reddit":
                # Reddit: created_utc 是Unix时间戳
                created_time = datetime.fromtimestamp(item["created_utc"], tz=timezone.utc)

            elif item["source"] == "twitter":
                # Twitter: 支持多种时间格式
                # 格式1: "2025-12-30T12:00:00.000Z" (ISO格式)
                # 格式2: "Tue, 30 Dec 2025 11:15:04 GMT" (GMT格式)
                try:
                    # 尝试ISO格式
                    created_time = datetime.fromisoformat(item["created_at"].replace("Z", "+00:00"))
                except ValueError:
                    try:
                        # 尝试GMT格式 (使用email.utils的parsedata_to_datetime)
                        from email.utils import parsedate_to_datetime
                        created_time = parsedate_to_datetime(item["created_at"])
                        # 确保是timezone-aware
                        if created_time.tzinfo is None:
                            created_time = created_time.replace(tzinfo=timezone.utc)
                    except Exception as e:
                        logger.warning(f"Twitter时间解析失败 [{item.get('url', 'unknown')}]: {e}")
                        raise  # 重新抛出异常，由外层except处理

            else:  # RSS
                published = item.get("published")
                if isinstance(published, datetime):
                    # 已经是datetime对象
                    if published.tzinfo is None:
                        # naive datetime -> 转换为UTC
                        created_time = published.replace(tzinfo=timezone.utc)
                    else:
                        # 已经是aware datetime
                        created_time = published
                elif isinstance(published, str):
                    # 字符串 -> 尝试解析
                    try:
                        # feedparser的published_parsed是time.struct_time
                        if "published_parsed" in item:
                            created_time = datetime(*item["published_parsed"][:6], tzinfo=timezone.utc)
                        else:
                            raise ValueError("No published_parsed field")
                    except (ValueError, KeyError, TypeError) as e:
                        logger.warning(f"RSS时间解析失败 [{item.get('url', 'unknown')}]: {e}")
                        raise  # 重新抛出异常，由外层except处理
                else:
                    # 既不是datetime也不是字符串，无法处理
                    logger.warning(f"RSS时间格式不支持: {type(published)} [{item.get('url', 'unknown')}]")
                    raise ValueError(f"Unsupported published type: {type(published)}")

            # 3. 比较时间（都是aware datetime）
            if created_time > cutoff_time:
                filtered.append(item)

        except Exception as e:
            # 4. 解析失败时记录warning并丢弃（不默认放行）
            logger.warning(f"时间过滤失败，丢弃条目 [{item.get('url', item.get('title', 'unknown'))}]: {str(e)}")
            # 不添加到filtered列表，即丢弃该条目
            continue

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
