#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
反馈闭环模块（Feedback Loop）
功能：加载用户反馈，生成偏好模型，对候选内容进行调整和过滤

作者：Feedback Loop Implementation
日期：2026-01-03
"""

import os
import json
import re
from typing import Dict, List, Tuple, Optional
from collections import defaultdict

# 添加项目根目录到路径
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import FEEDBACK_CONFIG


class FeedbackLoop:
    """反馈闭环引擎"""

    def __init__(self, config: dict = None):
        """
        初始化反馈闭环

        Args:
            config: 反馈配置（默认使用 FEEDBACK_CONFIG）
        """
        self.config = config or FEEDBACK_CONFIG
        self.feedback_file = self.config.get("feedback_file")

        # 偏好模型（从历史反馈学习）
        self.domain_stats = defaultdict(self._create_stats_dict)
        self.source_stats = defaultdict(self._create_stats_dict)
        self.author_stats = defaultdict(self._create_stats_dict)
        self.tag_stats = defaultdict(int)

        # 是否启用
        self.enabled = self.config.get("enabled", True)

    def _create_stats_dict(self):
        """创建新的统计字典"""
        return {"total": 0, "sum_rating": 0, "ratings": []}

    def load_feedback(self) -> int:
        """
        加载反馈历史，生成偏好模型

        Returns:
            int: 加载的反馈记录数
        """
        if not self.enabled or not self.feedback_file:
            return 0

        if not os.path.exists(self.feedback_file):
            return 0

        count = 0
        try:
            with open(self.feedback_file, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        feedback = json.loads(line.strip())
                        self._update_stats(feedback)
                        count += 1
                    except (json.JSONDecodeError, KeyError):
                        continue
        except Exception as e:
            print(f"⚠️  加载反馈失败: {e}")
            return 0

        return count

    def _update_stats(self, feedback: dict):
        """更新统计模型"""
        item = feedback.get("item", {})
        rating = feedback.get("user_rating", 0)
        tags = feedback.get("tags", [])

        # 更新域名统计
        url = item.get("url", "")
        if url:
            domain = self._extract_domain(url)
            if domain:
                self.domain_stats[domain]["total"] += 1
                self.domain_stats[domain]["sum_rating"] += rating
                self.domain_stats[domain]["ratings"].append(rating)

        # 更新来源统计
        source = item.get("source", "")
        if source:
            self.source_stats[source]["total"] += 1
            self.source_stats[source]["sum_rating"] += rating
            self.source_stats[source]["ratings"].append(rating)

        # 更新作者统计（从 URL 中提取 @username）
        author = self._extract_author(url)
        if author:
            self.author_stats[author]["total"] += 1
            self.author_stats[author]["sum_rating"] += rating
            self.author_stats[author]["ratings"].append(rating)

        # 更新标签统计
        for tag in tags:
            self.tag_stats[tag] += 1

    def feedback_adjustment(self, item: dict) -> Tuple[int, List[str], bool]:
        """
        计算反馈调整值

        Args:
            item: 候选内容项（至少包含 url/title/source/author）

        Returns:
            tuple: (adjustment分值, reasons列表, should_filter是否应该过滤)
        """
        if not self.enabled:
            return 0, [], False

        adjustment = 0
        reasons = []
        should_filter = False

        url = item.get("url", "")
        source = item.get("source", "")
        title = item.get("title", "").lower()

        # 1. 基于域名历史评分调整
        domain = self._extract_domain(url)
        if domain and domain in self.domain_stats:
            stats = self.domain_stats[domain]
            avg_rating = stats["sum_rating"] / stats["total"]

            # 样本数加权（样本数越多，权重越大）
            sample_weight = min(stats["total"] / self.config.get("min_samples_for_full_weight", 3), 1.0)

            if stats["total"] >= self.config["domain_filter"]["min_samples"]:
                if avg_rating <= self.config["domain_filter"]["max_avg_rating"]:
                    # 触发过滤
                    penalty = self.config["domain_filter"]["penalty"]
                    adjustment += penalty * sample_weight
                    reasons.append(f"域名低分({domain}, {stats['total']}样本, 平均{avg_rating:.1f}★)")
                    should_filter = True
                else:
                    # 基于平均评分调整
                    rating_key = round(avg_rating)
                    rating_adjust = self.config["rating_adjustment"].get(rating_key, 0)
                    if rating_adjust != 0:
                        adjustment += rating_adjust * sample_weight
                        reasons.append(f"域名历史({domain}, 平均{avg_rating:.1f}★)")

        # 2. 基于来源历史评分调整
        if source and source in self.source_stats:
            stats = self.source_stats[source]
            avg_rating = stats["sum_rating"] / stats["total"]

            sample_weight = min(stats["total"] / self.config.get("min_samples_for_full_weight", 3), 1.0)

            rating_key = round(avg_rating)
            rating_adjust = self.config["rating_adjustment"].get(rating_key, 0)
            if rating_adjust != 0:
                adjustment += rating_adjust * sample_weight
                reasons.append(f"来源历史({source}, 平均{avg_rating:.1f}★)")

        # 3. 基于作者历史评分调整
        author = self._extract_author(url)
        if author and author in self.author_stats:
            stats = self.author_stats[author]
            avg_rating = stats["sum_rating"] / stats["total"]

            if stats["total"] >= self.config["author_filter"]["min_samples"]:
                if avg_rating <= self.config["author_filter"]["max_avg_rating"]:
                    penalty = self.config["author_filter"]["penalty"]
                    adjustment += penalty
                    reasons.append(f"作者低分({author}, {stats['total']}样本, 平均{avg_rating:.1f}★)")
                else:
                    rating_key = round(avg_rating)
                    rating_adjust = self.config["rating_adjustment"].get(rating_key, 0)
                    if rating_adjust != 0:
                        adjustment += rating_adjust
                        reasons.append(f"作者历史({author}, 平均{avg_rating:.1f}★)")

        # 4. 限制最大调整幅度
        max_adj = self.config.get("max_adjustment", 25)
        if adjustment > max_adj:
            adjustment = max_adj
            reasons.append("达到正向调整上限")
        elif adjustment < -max_adj:
            adjustment = -max_adj
            reasons.append("达到负向调整下限")

        return int(adjustment), reasons, should_filter

    def _extract_domain(self, url: str) -> Optional[str]:
        """从 URL 提取域名"""
        if not url:
            return None

        try:
            # 移除协议前缀
            domain = url.replace("https://", "").replace("http://", "").split("/")[0]

            # 移除 www. 前缀
            if domain.startswith("www."):
                domain = domain[4:]

            return domain
        except Exception:
            return None

    def _extract_author(self, url: str) -> Optional[str]:
        """从 URL 提取作者（针对 Twitter/X/Reddit）"""
        if not url:
            return None

        try:
            # Twitter/X: https://x.com/username/status/...
            if "x.com/" in url or "twitter.com/" in url:
                match = re.search(r'(?:x\.com|twitter\.com)/([^/]+)', url)
                if match:
                    return f"@{match.group(1)}"

            # Reddit: https://reddit.com/r/.../comments/.../...
            elif "reddit.com/" in url:
                match = re.search(r'reddit\.com/r/([^/]+)', url)
                if match:
                    return f"r/{match.group(1)}"
        except Exception:
            pass

        return None

    def get_statistics(self) -> dict:
        """获取偏好模型统计"""
        return {
            "domain_stats": dict(self.domain_stats),
            "source_stats": dict(self.source_stats),
            "author_stats": dict(self.author_stats),
            "tag_stats": dict(self.tag_stats),
            "total_feedback": sum(s["total"] for s in self.domain_stats.values()),
        }


def demo_feedback_adjustment():
    """演示反馈调整效果"""
    print("=" * 60)
    print("🔄 反馈闭环演示")
    print("=" * 60)
    print()

    # 初始化
    loop = FeedbackLoop()
    count = loop.load_feedback()

    print(f"📊 已加载 {count} 条历史反馈")
    print()

    # 展示统计
    stats = loop.get_statistics()
    print("📈 偏好模型统计:")
    print(f"  域名数量: {len(stats['domain_stats'])}")
    print(f"  来源数量: {len(stats['source_stats'])}")
    print(f"  作者数量: {len(stats['author_stats'])}")
    print()

    # 演示调整
    test_items = [
        {
            "url": "https://x.com/spam_bot/status/123456",
            "source": "twitter",
            "title": "Earn $10000 daily with AI!"
        },
        {
            "url": "https://github.com/awesome-project/tutorial",
            "source": "blog",
            "title": "Complete guide to AI automation"
        },
    ]

    print("🎯 调整演示:")
    for item in test_items:
        adjustment, reasons, should_filter = loop.feedback_adjustment(item)
        print(f"\n  URL: {item['url'][:50]}")
        print(f"  调整: {adjustment:+d}")
        if reasons:
            print(f"  原因: {', '.join(reasons)}")
        if should_filter:
            print(f"  ⚠️  建议过滤")


if __name__ == "__main__":
    demo_feedback_adjustment()
