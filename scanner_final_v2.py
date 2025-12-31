# 公众号自动写作助手 - 主扫描脚本（分平台版）
# 功能：分平台收集、评分、筛选和输出

import sys
import os
import json
from datetime import datetime, timedelta

# 设置控制台UTF-8编码（Windows）
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# 添加scripts目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "scripts"))

from config import (
    REDDIT_CONFIG, RSS_SOURCES,
    XAI_CONFIG, TWITTER_KEYWORDS, TWITTER_EXPERTS, TWITTER_HYBRID_CONFIG,
    REDDIT_RSS_CONFIG, TWITTER_HYBRID_CONFIG,
    GLM4_CONFIG, OUTPUT_CONFIG, BACKUP_DIR, LOG_DIR,
    READER_PROFILE
)

from scripts.data_sources import RedditFetcher, RSSFetcher
from scripts.glm_scorer import GLM4Scorer, filter_by_score as reddit_filter_by_score
from scripts.twitter_scorer import TwitterScorer, filter_by_score as twitter_filter_by_score


def setup_directories():
    """创建必要的目录"""
    os.makedirs(OUTPUT_CONFIG["inspiration_pool"], exist_ok=True)
    os.makedirs(BACKUP_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)


def fetch_all_content():
    """分平台获取内容"""
    print("=" * 60)
    print("开始获取内容...")
    print("=" * 60)

    all_content = {"reddit": [], "twitter": [], "rss": []}

    # 1. Reddit
    if REDDIT_CONFIG.get("enabled", True):
        print("\n📱 Reddit获取...")
        try:
            reddit_fetcher = RedditFetcher(REDDIT_CONFIG)
            reddit_posts = reddit_fetcher.fetch()
            all_content["reddit"] = reddit_posts
            print(f"✅ Reddit: {len(reddit_posts)} 条")
        except Exception as e:
            print(f"❌ Reddit失败: {str(e)}")

    # 2. Twitter（混合模式）
    if XAI_CONFIG.get("enabled", False):
        print("\n🐦 Twitter混合模式获取...")
        try:
            from scripts.twitter_hybrid import TwitterGrokFetcherHybrid

            twitter_fetcher = TwitterGrokFetcherHybrid(
                XAI_CONFIG["api_key"],
                TWITTER_KEYWORDS,
                TWITTER_EXPERTS,
                TWITTER_HYBRID_CONFIG
            )
            twitter_tweets = twitter_fetcher.fetch()
            all_content["twitter"] = twitter_tweets
            print(f"✅ Twitter: {len(twitter_tweets)} 条")
        except Exception as e:
            print(f"❌ Twitter失败: {str(e)}")

    # 3. RSS
    print("\n📰 RSS获取...")
    try:
        rss_fetcher = RSSFetcher(RSS_SOURCES)
        rss_articles = rss_fetcher.fetch()
        all_content["rss"] = rss_articles
        print(f"✅ RSS: {len(rss_articles)} 条")
    except Exception as e:
        print(f"❌ RSS失败: {str(e)}")

    # 统计
    total = sum(len(items) for items in all_content.values())
    print(f"\n{'=' * 60}")
    print(f"总计获取: {total} 条")
    print(f"{'=' * 60}")

    return all_content


def process_by_platform(all_content):
    """分平台处理内容"""
    print("\n" + "=" * 60)
    print("开始处理内容...")
    print("=" * 60)

    processed = {"reddit": [], "twitter": [], "rss": []}

    # 1. 处理Reddit/RSS
    reddit_items = all_content["reddit"] + all_content["rss"]
    if reddit_items:
        print("\n📱 Reddit/RSS处理...")
        reddit_items = filter_by_time(reddit_items, REDDIT_RSS_CONFIG["filters"]["hours_ago"])
        print(f"  时间过滤后: {len(reddit_items)} 条")
        reddit_items = deduplicate(reddit_items)
        print(f"  去重后: {len(reddit_items)} 条")

        # GLM-4评分（取前50条）
        to_score = reddit_items[:50]
        print(f"  评分进度: 0/{len(to_score)}")

        if to_score:
            scorer = GLM4Scorer(
                GLM4_CONFIG,
                REDDIT_RSS_CONFIG["weights"],
                READER_PROFILE
            )
            scored_reddit = scorer.score_batch(to_score)

            # 筛选
            filtered = reddit_filter_by_score(
                scored_reddit,
                REDDIT_RSS_CONFIG["scoring"]["min_score"]
            )
            sorted_items = sorted(filtered, key=lambda x: x.get("final_score", 0), reverse=True)
            final_reddit = sorted_items[:REDDIT_RSS_CONFIG["scoring"]["max_items"]]

            processed["reddit"] = final_reddit
            print(f"  最终保留: {len(final_reddit)} 条")

    # 2. 处理Twitter
    twitter_items = all_content["twitter"]
    if twitter_items:
        print("\n🐦 Twitter处理...")
        twitter_items = filter_by_time(twitter_items, TWITTER_HYBRID_CONFIG["filters"]["hours_ago"])
        print(f"  时间过滤后: {len(twitter_items)} 条")
        twitter_items = deduplicate(twitter_items)
        print(f"  去重后: {len(twitter_items)} 条")

        # Twitter专属评分（取前30条）
        to_score = twitter_items[:30]
        print(f"  评分进度: 0/{len(to_score)}")

        if to_score:
            scorer = TwitterScorer(
                GLM4_CONFIG,
                TWITTER_HYBRID_CONFIG["weights"],
                READER_PROFILE
            )
            scored_twitter = scorer.score_batch(to_score)

            # 筛选
            filtered = twitter_filter_by_score(
                scored_twitter,
                TWITTER_HYBRID_CONFIG["scoring"]["min_score"]
            )
            sorted_items = sorted(filtered, key=lambda x: x.get("final_score", 0), reverse=True)
            final_twitter = sorted_items[:TWITTER_HYBRID_CONFIG["scoring"]["max_items"]]

            processed["twitter"] = final_twitter
            print(f"  最终保留: {len(final_twitter)} 条")

    return processed


def save_to_obsidian(processed):
    """保存到Obsidian（分板块输出）"""
    if not any(processed.values()):
        print("\n⚠️ 没有高分内容，跳过保存")
        return None

    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    markdown_filename = f"hot_topics_platform_{timestamp}.md"
    markdown_path = os.path.join(OUTPUT_CONFIG["inspiration_pool"], markdown_filename)

    # 生成Markdown
    print(f"\n📝 生成分板块Markdown报告...")
    markdown_content = generate_platform_markdown(processed, timestamp)

    with open(markdown_path, "w", encoding="utf-8") as f:
        f.write(markdown_content)

    print(f"✅ 已保存: {markdown_path}")

    return markdown_path


def generate_platform_markdown(processed, timestamp):
    """生成分板块Markdown报告"""
    md = f"""# 海外热点精选（分平台版） {timestamp}

> 自动生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
> 数据源: Reddit + Twitter + RSS
> 特点: 分平台评分、独立筛选、板块展示

---

## 📊 统计信息

"""

    # 统计
    total = sum(len(items) for items in processed.values())
    md += f"- 总计: {total} 条\n"
    md += f"- Reddit板块: {len(processed['reddit'])} 条\n"
    md += f"- Twitter板块: {len(processed['twitter'])} 条\n"
    md += f"- RSS板块: {len(processed['rss'])} 条\n\n"

    # Twitter板块
    md += "---\n\n"
    md += "## 🐦 Twitter爆款速递\n\n"
    md += f"> 特点：快速、新颖、高传播性（基于{TWITTER_HYBRID_CONFIG['weights']['quick_value']*100:.0f}%快速价值评分）\n\n"

    if processed["twitter"]:
        md += f"共 {len(processed['twitter'])} 条\n\n"
        for i, item in enumerate(processed["twitter"], 1):
            md += format_twitter_item(i, item)
    else:
        md += "暂无内容\n"

    # Reddit板块
    md += "\n---\n\n"
    md += "## 📱 Reddit深度教程\n\n"
    md += f"> 特点：详细、实用、可操作（基于{REDDIT_RSS_CONFIG['weights']['practicality']*100:.0f}%实用性评分）\n\n"

    if processed["reddit"]:
        md += f"共 {len(processed['reddit'])} 条\n\n"
        for i, item in enumerate(processed["reddit"][:10], 1):  # 只显示前10条
            md += format_reddit_item(i, item)
    else:
        md += "暂无内容\n"

    return md


def format_twitter_item(i, item):
    """格式化Twitter条目"""
    md = f"""### {i}. {item['title'][:80]}... （{item['final_score']}分）

**来源**: @{item['author']}
{f"**专家**: {item.get('expert_name', 'N/A')} ({item.get('expert_category', '')})" if item.get('source_type') == 'expert' else ""}
**评分**: 快速价值{item.get('quick_value_score', 0)} | 爆款潜力{item.get('viral_potential_score', 0)} | 权威性{item.get('authority_score', 0)}
**理由**: {item.get('score_reason', '')}

**链接**: {item['url']}

**内容**:
{item['content'][:200]}...

---
"""
    return md


def format_reddit_item(i, item):
    """格式化Reddit条目"""
    md = f"""### {i}. {item['title']} （{item['final_score']}分）

**来源**: {item['source_name']}
**评分**: 实用性{item.get('practicality_score', 0)} | 时效性{item.get('timeliness_score', 0)} | 相关性{item.get('relevance_score', 0)}
**理由**: {item.get('score_reason', '')}

**链接**: {item['url']}

**内容摘要**:
{item.get('content', item['title'])[:200]}...

---
"""
    return md


def filter_by_time(items, hours_ago):
    """按时间过滤"""
    cutoff_time = datetime.now() - timedelta(hours=hours_ago)
    filtered = []

    for item in items:
        try:
            if item["source"] == "reddit":
                created_time = datetime.fromtimestamp(item["created_utc"])
            elif item["source"] == "twitter":
                created_time = datetime.now()  # Twitter时间解析复杂，暂时保留所有
            else:  # RSS
                created_time = item.get("published", datetime.now())

            if created_time > cutoff_time:
                filtered.append(item)
        except:
            filtered.append(item)

    return filtered


def deduplicate(items):
    """去重（基于URL）"""
    seen_urls = set()
    unique_items = []

    for item in items:
        url = item.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_items.append(item)

    return unique_items


def main():
    """主函数"""
    print("\n")
    print("🚀" * 30)
    print("公众号自动写作助手 - 分平台版 V3.0")
    print("🚀" * 30)

    try:
        # 1. 创建目录
        setup_directories()

        # 2. 分平台获取
        all_content = fetch_all_content()

        # 3. 分平台处理
        processed = process_by_platform(all_content)

        # 4. 保存到Obsidian
        markdown_path = save_to_obsidian(processed)

        # 5. 完成
        print("\n" + "🎉" * 30)
        print("✅ 扫描完成!")
        print(f"📄 分板块报告: {markdown_path}")
        print("🎉" * 30)

    except Exception as e:
        print(f"\n❌ 错误: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
