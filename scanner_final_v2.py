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

# 加载.env环境变量（在import config之前）
try:
    from dotenv import load_dotenv
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    load_dotenv(env_path)
except ImportError:
    pass  # 如果没有安装python-dotenv，跳过

# 添加scripts目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "scripts"))

from config import (
    REDDIT_CONFIG, RSS_SOURCES,
    XAI_CONFIG, TWITTER_KEYWORDS, TWITTER_EXPERTS, TWITTER_HYBRID_CONFIG,
    REDDIT_RSS_CONFIG, TWITTER_HYBRID_CONFIG,
    GLM4_CONFIG, OUTPUT_CONFIG, BACKUP_DIR, LOG_DIR,
    READER_PROFILE, CONTENT_FILTER_CONFIG
)
import json
import requests

from scripts.data_sources import RedditFetcher, RSSFetcher, filter_by_time
from scripts.glm_scorer import GLM4Scorer, filter_by_score as reddit_filter_by_score
from scripts.twitter_scorer import TwitterScorer, filter_by_score as twitter_filter_by_score
from scripts.filters import prefilter_items, deduplicate_twitter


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

        # P0: 硬过滤（在LLM评分前）
        reddit_items = prefilter_items(reddit_items, CONTENT_FILTER_CONFIG)
        print(f"  硬过滤后: {len(reddit_items)} 条")

        reddit_items = deduplicate(reddit_items)
        print(f"  URL去重后: {len(reddit_items)} 条")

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

        # P0: 硬过滤（在LLM评分前）
        twitter_items = prefilter_items(twitter_items, CONTENT_FILTER_CONFIG)
        print(f"  硬过滤后: {len(twitter_items)} 条")

        # P1: Twitter语义去重（不是只按URL）
        threshold = CONTENT_FILTER_CONFIG.get("twitter_similarity_threshold", 0.9)
        twitter_items = deduplicate_twitter(twitter_items, similarity_threshold=threshold)
        print(f"  语义去重后: {len(twitter_items)} 条")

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


def translate_to_chinese(text):
    """将英文文本翻译成中文（使用GLM4）"""
    if not text or len(text) < 50:
        return text  # 太短不翻译，或为空

    try:
        url = f"{GLM4_CONFIG['base_url']}chat/completions"
        headers = {
            "Authorization": f"Bearer {GLM4_CONFIG['api_key']}",
            "Content-Type": "application/json"
        }

        prompt = f"""请将以下英文内容翻译成中文。要求：
1. 保持原意准确
2. 语言通顺自然
3. 保留专业术语（如AI、prompt、workflow等）
4. 保留链接和@用户名
5. 简洁明了，不要逐字直译

原文：
{text}

请直接输出翻译结果，不要包含其他解释。"""

        data = {
            "model": GLM4_CONFIG['model'],
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3
        }

        response = requests.post(url, headers=headers, json=data, timeout=GLM4_CONFIG['timeout'])
        result = response.json()

        if "choices" in result and len(result["choices"]) > 0:
            translated = result["choices"][0]["message"]["content"].strip()
            return translated
        else:
            return text
    except:
        return text  # 翻译失败，返回原文


def format_twitter_item(i, item):
    """格式化Twitter条目"""
    content = item['content']

    # 翻译内容（如果太长，先截取前500字符翻译）
    if len(content) > 500:
        content_to_translate = content[:500] + "..."
    else:
        content_to_translate = content

    translated_content = translate_to_chinese(content_to_translate)

    md = f"""### {i}. {item['title'][:80]}... （{item['final_score']}分）

**来源**: @{item['author']}
{f"**专家**: {item.get('expert_name', 'N/A')} ({item.get('expert_category', '')})" if item.get('source_type') == 'expert' else ""}
**评分**: 快速价值{item.get('quick_value_score', 0)} | 爆款潜力{item.get('viral_potential_score', 0)} | 权威性{item.get('authority_score', 0)}
**理由**: {item.get('score_reason', '')}

**链接**: {item['url']}

**内容（中文翻译）**:
{translated_content}

---
"""
    return md


def format_reddit_item(i, item):
    """格式化Reddit条目"""
    content = item.get('content', item['title'])

    # 翻译内容（如果太长，先截取前800字符翻译）
    if len(content) > 800:
        content_to_translate = content[:800] + "\n\n...(内容过长，已截断，点击链接查看完整内容)"
    else:
        content_to_translate = content

    translated_content = translate_to_chinese(content_to_translate)

    # 如果有评论质量信息，显示出来
    comment_info = ""
    if item.get('top_comment_sentiment'):
        sentiment = item['top_comment_sentiment']
        if sentiment == 'positive':
            comment_info = f"\n**社区评价**: 👍 正面（高赞评论支持）"
        elif sentiment == 'negative':
            comment_info = f"\n**社区评价**: 👎 负面（评论有质疑）"
        elif sentiment == 'mixed':
            comment_info = f"\n**社区评价**: ⚖️ 混合（观点不一）"

    md = f"""### {i}. {item['title']} （{item['final_score']}分）

**来源**: {item['source_name']}
**评分**: 实用性{item.get('practicality_score', 0)} | 时效性{item.get('timeliness_score', 0)} | 相关性{item.get('relevance_score', 0)}
**理由**: {item.get('score_reason', '')}{comment_info}

**链接**: {item['url']}

**内容摘要（中文翻译）**:
{translated_content}

---
"""
    return md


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
