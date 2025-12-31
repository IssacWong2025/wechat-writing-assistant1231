#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
公众号自动写作助手 - 主扫描脚本
功能：从多源获取内容，使用GLM-4评分，保存到Obsidian
"""

import sys
import os
import json
from datetime import datetime

# 设置控制台UTF-8编码（Windows）
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 添加scripts目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "scripts"))

from config import (
    REDDIT_CONFIG, TWITTER_CONFIG, TWITTER_ACCOUNTS, RSS_SOURCES,
    XAI_CONFIG, TWITTER_KEYWORDS, TWITTER_SEARCH_CONFIG,
    GLM4_CONFIG, SCORING_WEIGHTS, READER_PROFILE,
    OUTPUT_CONFIG, BACKUP_DIR, LOG_DIR,
    MIN_SCORE, MAX_ARTICLES, HOURS_AGO
)

from scripts.data_sources import (
    RedditFetcher, TwitterFetcher, RSSFetcher,
    filter_by_time, deduplicate
)

try:
    from scripts.twitter_grok_v2 import TwitterGrokFetcherV2
    GROK_AVAILABLE = True
except ImportError:
    GROK_AVAILABLE = False

from scripts.glm_scorer import GLM4Scorer, filter_by_score, sort_by_score


def setup_directories():
    """创建必要的目录"""
    os.makedirs(OUTPUT_CONFIG["inspiration_pool"], exist_ok=True)
    os.makedirs(BACKUP_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)


def fetch_all_content():
    """从所有数据源获取内容"""
    print("=" * 60)
    print("开始获取内容...")
    print("=" * 60)

    all_content = []

    # 1. Reddit
    if REDDIT_CONFIG.get("enabled", True):
        print("\n📱 获取Reddit内容...")
        reddit_fetcher = RedditFetcher(REDDIT_CONFIG)
        reddit_posts = reddit_fetcher.fetch()
        all_content.extend(reddit_posts)
        print(f"✅ Reddit: 共获取 {len(reddit_posts)} 条")

    # 2. Twitter（优先使用xAI Grok API v2 - 成本优化版）
    if XAI_CONFIG.get("enabled", False) and GROK_AVAILABLE:
        print("\n🤖 使用xAI Grok API获取Twitter内容（成本优化版）...")
        try:
            grok_fetcher = TwitterGrokFetcherV2(
                XAI_CONFIG["api_key"],
                TWITTER_KEYWORDS,
                glm_config=GLM4_CONFIG  # 传入GLM配置（可选）
            )
            twitter_tweets = grok_fetcher.fetch(
                hours_ago=TWITTER_SEARCH_CONFIG["hours_ago"],
                min_likes=TWITTER_SEARCH_CONFIG["min_likes"]
            )
            all_content.extend(twitter_tweets)
            print(f"✅ Twitter (Grok): 共获取 {len(twitter_tweets)} 条")
        except Exception as e:
            print(f"❌ Twitter (Grok) 失败: {str(e)}")
    elif TWITTER_CONFIG.get("enabled", False):
        print("\n🐦 使用Twitter官方API获取内容...")
        twitter_fetcher = TwitterFetcher(TWITTER_CONFIG, TWITTER_ACCOUNTS)
        twitter_tweets = twitter_fetcher.fetch()
        all_content.extend(twitter_tweets)
        print(f"✅ Twitter: 共获取 {len(twitter_tweets)} 条")
    else:
        print("\n⚠️ Twitter: 已禁用（需要配置XAI_CONFIG或TWITTER_CONFIG）")

    # 3. RSS
    print("\n📰 获取RSS内容...")
    rss_fetcher = RSSFetcher(RSS_SOURCES)
    rss_articles = rss_fetcher.fetch()
    all_content.extend(rss_articles)
    print(f"✅ RSS: 共获取 {len(rss_articles)} 条")

    print("\n" + "=" * 60)
    print(f"总计获取: {len(all_content)} 条内容")
    print("=" * 60)

    return all_content


def process_content(all_content):
    """处理内容：时间过滤、去重、评分"""
    print("\n" + "=" * 60)
    print("开始处理内容...")
    print("=" * 60)

    # 1. 时间过滤
    print(f"\n⏰ 时间过滤（最近{HOURS_AGO}小时）...")
    filtered = filter_by_time(all_content, hours_ago=HOURS_AGO)
    print(f"✅ 时间过滤后: {len(filtered)} 条")

    # 2. 去重
    print("\n🔍 去重...")
    unique = deduplicate(filtered)
    print(f"✅ 去重后: {len(unique)} 条")

    # 3. 评分
    print("\n🤖 GLM-4语义评分...")
    scorer = GLM4Scorer(GLM4_CONFIG, SCORING_WEIGHTS, READER_PROFILE)

    # 只评分前50条（节省API调用）
    to_score = unique[:50]
    scored = scorer.score_batch(to_score)
    print(f"✅ 评分完成: {len(scored)} 条")

    # 4. 过滤低分内容
    print(f"\n🎯 过滤低分内容（最低{MIN_SCORE}分）...")
    high_scored = filter_by_score(scored, min_score=MIN_SCORE)
    print(f"✅ 高分内容: {len(high_scored)} 条")

    # 5. 排序
    print("\n📊 按评分排序...")
    sorted_items = sort_by_score(high_scored)

    # 6. 限制数量
    final_items = sorted_items[:MAX_ARTICLES]
    print(f"✅ 最终保留: {len(final_items)} 条")

    print("\n" + "=" * 60)
    print("评分统计:")
    if final_items:
        avg_score = sum(item["final_score"] for item in final_items) / len(final_items)
        max_score = max(item["final_score"] for item in final_items)
        min_score = min(item["final_score"] for item in final_items)
        print(f"  平均分: {avg_score:.1f}")
        print(f"  最高分: {max_score}")
        print(f"  最低分: {min_score}")
    print("=" * 60)

    return final_items


def save_to_obsidian(items):
    """保存到Obsidian"""
    if not items:
        print("\n⚠️ 没有高分内容，跳过保存")
        return None

    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    markdown_filename = f"hot_topics_final_{timestamp}.md"
    json_filename = f"hot_topics_final_{timestamp}.json"

    markdown_path = os.path.join(OUTPUT_CONFIG["inspiration_pool"], markdown_filename)
    json_path = os.path.join(BACKUP_DIR, json_filename)

    # 1. 保存Markdown报告
    print(f"\n📝 生成Markdown报告...")
    markdown_content = generate_markdown(items, timestamp)

    with open(markdown_path, "w", encoding="utf-8") as f:
        f.write(markdown_content)

    print(f"✅ 已保存: {markdown_path}")

    # 2. 保存JSON备份
    print(f"\n💾 保存JSON备份...")

    # 转换datetime对象为字符串
    items_copy = []
    for item in items:
        item_copy = item.copy()
        if "published" in item_copy and hasattr(item_copy["published"], "isoformat"):
            item_copy["published"] = item_copy["published"].isoformat()
        items_copy.append(item_copy)

    json_data = {
        "timestamp": timestamp,
        "total_items": len(items),
        "items": items_copy
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(json_data, f, ensure_ascii=False, indent=2)

    print(f"✅ 已保存: {json_path}")

    return markdown_path


def generate_markdown(items, timestamp):
    """生成Markdown报告"""
    md = f"""# 海外热点精选 {timestamp}

> 自动生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
> 数据源: Reddit + RSS + Twitter
> 评分方式: GLM-4语义理解
> 筛选标准: 总分≥{MIN_SCORE}分

---

## 📊 统计信息

- 总计: {len(items)} 条
- 平均分: {sum(item['final_score'] for item in items)/len(items):.1f} 分
- 最高分: {max(item['final_score'] for item in items)} 分
- 最低分: {min(item['final_score'] for item in items)} 分

---

## 🎯 高推荐内容（≥80分）

"""

    # 高推荐内容
    high_recommend = [item for item in items if item["final_score"] >= 80]
    if high_recommend:
        for item in high_recommend:
            md += format_item(item)
    else:
        md += "无\n"

    md += "\n---\n\n## ⭐ 值得关注（60-79分）\n\n"

    # 值得关注
    worth_attention = [item for item in items if 60 <= item["final_score"] < 80]
    if worth_attention:
        for item in worth_attention:
            md += format_item(item)
    else:
        md += "无\n"

    md += "\n---\n\n## 📋 详细评分列表\n\n"

    # 详细列表
    for i, item in enumerate(items, 1):
        md += f"### {i}. {item['title']}\n\n"
        md += f"- **来源**: {item['source_name']}\n"
        md += f"- **总分**: {item['final_score']}分\n"
        md += f"- **分项**: 实用性{item['practicality_score']} | 时效性{item['timeliness_score']} | 相关性{item['relevance_score']} | 热度{item['popularity_score']}\n"
        md += f"- **理由**: {item['score_reason']}\n"
        md += f"- **链接**: {item['url']}\n"
        md += f"- **内容**: {item['content'][:200]}...\n\n"

    return md


def format_item(item):
    """格式化单个条目"""
    md = f"""### {item['title']} （{item['final_score']}分）

**来源**: {item['source_name']}
**理由**: {item['score_reason']}

**链接**: {item['url']}

**内容摘要**:
{item['content'][:300]}...

---
评分详情: 实用性{item['practicality_score']} | 时效性{item['timeliness_score']} | 相关性{item['relevance_score']} | 热度{item['popularity_score']}

"""
    return md


def main():
    """主函数"""
    print("\n")
    print("🚀" * 30)
    print("公众号自动写作助手 - 热点扫描器 V2.0")
    print("🚀" * 30)

    try:
        # 1. 创建目录
        setup_directories()

        # 2. 获取内容
        all_content = fetch_all_content()

        if not all_content:
            print("\n⚠️ 没有获取到任何内容，退出")
            return

        # 3. 处理内容
        final_items = process_content(all_content)

        if not final_items:
            print("\n⚠️ 没有高分内容，退出")
            return

        # 4. 保存到Obsidian
        markdown_path = save_to_obsidian(final_items)

        # 5. 完成
        print("\n" + "🎉" * 30)
        print("✅ 扫描完成!")
        print(f"📄 Markdown报告: {markdown_path}")
        print(f"📊 共保存 {len(final_items)} 条高分内容")
        print("🎉" * 30)

    except Exception as e:
        print(f"\n❌ 错误: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
