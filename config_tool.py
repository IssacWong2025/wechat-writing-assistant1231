# 公众号自动写作助手 - 可视化配置工具
# 基于 Streamlit 的 Web 配置界面

import streamlit as st
import os
import sys
import json
from typing import List, Dict

# 页面配置
st.set_page_config(
    page_title="公众号写作助手 - 配置工具",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .section-header {
        font-size: 1.8rem;
        font-weight: bold;
        color: #2c3e50;
        margin-top: 2rem;
        margin-bottom: 1rem;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid #3498db;
    }
    .subsection-header {
        font-size: 1.3rem;
        font-weight: bold;
        color: #34495e;
        margin-top: 1.5rem;
        margin-bottom: 0.8rem;
    }
    .info-box {
        background-color: #e8f4f8;
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
        border-left: 4px solid #3498db;
    }
</style>
""", unsafe_allow_html=True)

# =============================================================================
# 辅助函数
# =============================================================================

def load_config():
    """从 config.py 加载配置"""
    try:
        # 添加项目目录到 Python 路径
        project_dir = os.path.dirname(__file__)
        if project_dir not in sys.path:
            sys.path.insert(0, project_dir)

        # 动态导入 config 模块
        import importlib
        if 'config' in sys.modules:
            # 重新加载模块以获取最新配置
            config_module = importlib.reload(sys.modules['config'])
        else:
            config_module = __import__('config')

        # 提取配置项
        config = {
            "GLM4_CONFIG": getattr(config_module, "GLM4_CONFIG", {}),
            "REDDIT_CONFIG": getattr(config_module, "REDDIT_CONFIG", {}),
            "XAI_CONFIG": getattr(config_module, "XAI_CONFIG", {}),
            "TWITTER_KEYWORDS": getattr(config_module, "TWITTER_KEYWORDS", []),
            "TWITTER_EXPERTS": getattr(config_module, "TWITTER_EXPERTS", []),
            "TWITTER_HYBRID_CONFIG": getattr(config_module, "TWITTER_HYBRID_CONFIG", {}),
            "REDDIT_RSS_CONFIG": getattr(config_module, "REDDIT_RSS_CONFIG", {}),
            "RSS_SOURCES": getattr(config_module, "RSS_SOURCES", {}),
            "READER_PROFILE": getattr(config_module, "READER_PROFILE", ""),
            "OUTPUT_CONFIG": getattr(config_module, "OUTPUT_CONFIG", {}),
            "BACKUP_DIR": getattr(config_module, "BACKUP_DIR", ""),
            "LOG_DIR": getattr(config_module, "LOG_DIR", ""),
        }

        return config

    except Exception as e:
        st.error(f"加载配置失败: {str(e)}")
        import traceback
        st.error(traceback.format_exc())
        return None


def save_config(config):
    """保存配置到 config.py"""
    config_path = os.path.join(os.path.dirname(__file__), "config.py")

    try:
        # 生成 config.py 内容
        content = generate_config_py(config)

        # 备份原文件
        backup_path = config_path + ".backup"
        if os.path.exists(config_path):
            import shutil
            shutil.copy2(config_path, backup_path)

        # 写入新配置
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return True
    except Exception as e:
        st.error(f"保存配置失败: {str(e)}")
        return False


def generate_config_py(config) -> str:
    """生成 config.py 文件内容"""

    # 提取配置
    glm4_config = config.get("GLM4_CONFIG", {})
    reddit_config = config.get("REDDIT_CONFIG", {})
    xai_config = config.get("XAI_CONFIG", {})
    twitter_keywords = config.get("TWITTER_KEYWORDS", [])
    twitter_experts = config.get("TWITTER_EXPERTS", [])
    twitter_hybrid_config = config.get("TWITTER_HYBRID_CONFIG", {})
    reddit_rss_config = config.get("REDDIT_RSS_CONFIG", {})
    rss_sources = config.get("RSS_SOURCES", {})
    reader_profile = config.get("READER_PROFILE", "")
    output_config = config.get("OUTPUT_CONFIG", {})
    backup_dir = config.get("BACKUP_DIR", "")
    log_dir = config.get("LOG_DIR", "")

    content = f"""# 公众号自动写作助手 - 配置文件
# 由可视化配置工具生成
# 生成时间: {config.get("generated_at", "")}

import os

# =============================================================================
# GLM-4 API 配置
# =============================================================================
GLM4_CONFIG = {{
    "api_key": "{glm4_config.get("api_key", "")}",
    "base_url": "{glm4_config.get("base_url", "https://open.bigmodel.cn/api/paas/v4/")}",
    "model": "{glm4_config.get("model", "glm-4-flash")}",
    "timeout": {glm4_config.get("timeout", 30)}
}}

# =============================================================================
# Reddit 数据源配置
# =============================================================================
REDDIT_CONFIG = {{
    "enabled": {str(reddit_config.get("enabled", True))},
    "base_url": "{reddit_config.get("base_url", "https://old.reddit.com")}",
    "subreddits": {json.dumps(reddit_config.get("subreddits", []), ensure_ascii=False, indent=8)},
    "time_filter": "{reddit_config.get("time_filter", "hot")}",
    "limit": {reddit_config.get("limit", 10)},
    "user_agent": "{reddit_config.get("user_agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")}",
    "use_proxy": {str(reddit_config.get("use_proxy", True))},
    "proxies": {{
        "http": "{reddit_config.get("proxies", {}).get("http", "http://127.0.0.1:7897")}",
        "https": "{reddit_config.get("proxies", {}).get("https", "http://127.0.0.1:7897")}"
    }}
}}

# =============================================================================
# Twitter 数据源配置
# =============================================================================
XAI_CONFIG = {{
    "enabled": {str(xai_config.get("enabled", True))},
    "api_key": "{xai_config.get("api_key", "")}",
    "model": "{xai_config.get("model", "grok-4-1-fast-reasoning")}",
    "base_url": "{xai_config.get("base_url", "https://api.x.ai/v1/responses")}"
}}

TWITTER_KEYWORDS = {json.dumps(twitter_keywords, ensure_ascii=False, indent=4)}

TWITTER_EXPERTS = {json.dumps(twitter_experts, ensure_ascii=False, indent=4)}

TWITTER_HYBRID_CONFIG = {{
    "strategy": "{twitter_hybrid_config.get("strategy", "hybrid")}",
    "allocation": {{
        "keywords_ratio": {twitter_hybrid_config.get("allocation", {}).get("keywords_ratio", 0.6)},
        "experts_ratio": {twitter_hybrid_config.get("allocation", {}).get("experts_ratio", 0.4)}
    }},
    "filters": {{
        "hours_ago": {twitter_hybrid_config.get("filters", {}).get("hours_ago", 72)},
        "min_likes": {twitter_hybrid_config.get("filters", {}).get("min_likes", 50)},
        "min_retweets": {twitter_hybrid_config.get("filters", {}).get("min_retweets", 10)},
        "min_followers": {twitter_hybrid_config.get("filters", {}).get("min_followers", 1000)},
        "max_results_per_source": {twitter_hybrid_config.get("filters", {}).get("max_results_per_source", 15)},
        "exclude_keywords": {json.dumps(twitter_hybrid_config.get("filters", {}).get("exclude_keywords", []), ensure_ascii=False)}
    }},
    "scoring": {{
        "min_score": {twitter_hybrid_config.get("scoring", {}).get("min_score", 55)},
        "max_items": {twitter_hybrid_config.get("scoring", {}).get("max_items", 10)}
    }},
    "weights": {{
        "quick_value": {twitter_hybrid_config.get("weights", {}).get("quick_value", 0.35)},
        "viral_potential": {twitter_hybrid_config.get("weights", {}).get("viral_potential", 0.25)},
        "authority": {twitter_hybrid_config.get("weights", {}).get("authority", 0.20)},
        "engagement": {twitter_hybrid_config.get("weights", {}).get("engagement", 0.20)}
    }}
}}

# =============================================================================
# Reddit/RSS 配置
# =============================================================================
REDDIT_RSS_CONFIG = {{
    "filters": {{
        "hours_ago": {reddit_rss_config.get("filters", {}).get("hours_ago", 24)},
        "min_score": {reddit_rss_config.get("filters", {}).get("min_score", 10)},
        "min_comments": {reddit_rss_config.get("filters", {}).get("min_comments", 3)}
    }},
    "scoring": {{
        "min_score": {reddit_rss_config.get("scoring", {}).get("min_score", 60)},
        "max_items": {reddit_rss_config.get("scoring", {}).get("max_items", 15)}
    }},
    "weights": {{
        "practicality": {reddit_rss_config.get("weights", {}).get("practicality", 0.40)},
        "timeliness": {reddit_rss_config.get("weights", {}).get("timeliness", 0.20)},
        "relevance": {reddit_rss_config.get("weights", {}).get("relevance", 0.30)},
        "popularity": {reddit_rss_config.get("weights", {}).get("popularity", 0.10)}
    }}
}}

# =============================================================================
# RSS 数据源配置
# =============================================================================
RSS_SOURCES = {json.dumps(rss_sources, ensure_ascii=False, indent=4)}

# =============================================================================
# 通用配置
# =============================================================================
READER_PROFILE = \"\"\"{reader_profile}\"\"\"

OBSIDIAN_VAULT = os.path.join(os.path.expanduser("~"), "Documents", "IssacWong")

OUTPUT_CONFIG = {{
    "inspiration_pool": os.path.join(OBSIDIAN_VAULT, "公众号", "00灵感池"),
    "drafts": os.path.join(OBSIDIAN_VAULT, "公众号", "01草稿"),
    "published": os.path.join(OBSIDIAN_VAULT, "公众号", "02已发布")
}}

BACKUP_DIR = os.path.join(os.path.dirname(__file__), "data")
LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")

# =============================================================================
# 其他配置
# =============================================================================
MIN_SCORE = 60
MAX_ARTICLES = 20
HOURS_AGO = 24

REQUEST_TIMEOUT = 10
MAX_RETRIES = 3
USE_PROXY = False

LOG_LEVEL = "INFO"

MIN_TITLE_LENGTH = 10
MIN_CONTENT_LENGTH = 50

FILTER_KEYWORDS = [
    "招聘",
    "hiring",
    "job opening",
    "we are hiring"
]

PRIORITY_KEYWORDS = [
    "提示词",
    "prompt",
    "教程",
    "tutorial",
    "how to",
    "工具",
    "tool",
    "workflow",
    "自动化",
    "automation"
]

SCORING_WEIGHTS = {{
    "practicality": 0.4,
    "timeliness": 0.2,
    "relevance": 0.3,
    "popularity": 0.1
}}
"""
    return content


# =============================================================================
# 主界面
# =============================================================================

def main():
    st.markdown('<div class="main-header">⚙️ 公众号写作助手 - 配置工具</div>', unsafe_allow_html=True)

    # 加载配置
    config = load_config()
    if not config:
        st.error("无法加载配置文件，请检查 config.py 是否存在")
        return

    # 侧边栏导航
    st.sidebar.title("📑 配置导航")
    page = st.sidebar.radio(
        "选择配置页面",
        [
            "📊 数据收集配置",
            "🎯 筛选评分规则",
            "🔑 API密钥配置",
            "👤 读者画像设置",
            "💾 保存配置"
        ]
    )

    # 根据选择的页面显示不同内容
    if page == "📊 数据收集配置":
        show_data_collection_config(config)
    elif page == "🎯 筛选评分规则":
        show_scoring_rules_config(config)
    elif page == "🔑 API密钥配置":
        show_api_config(config)
    elif page == "👤 读者画像设置":
        show_reader_profile_config(config)
    elif page == "💾 保存配置":
        show_save_config(config)


def show_data_collection_config(config):
    """数据收集配置页面"""
    st.markdown('<div class="section-header">📱 Reddit 数据收集</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        reddit_enabled = st.checkbox(
            "启用 Reddit 数据源",
            value=config.get("REDDIT_CONFIG", {}).get("enabled", True),
            help="开启后将从Reddit收集数据"
        )

        reddit_base_url = st.text_input(
            "Reddit 域名",
            value=config.get("REDDIT_CONFIG", {}).get("base_url", "https://old.reddit.com"),
            help="建议使用 old.reddit.com 以避免访问限制"
        )

        reddit_time_filter = st.selectbox(
            "时间筛选方式",
            ["hot", "new", "top"],
            index=["hot", "new", "top"].index(config.get("REDDIT_CONFIG", {}).get("time_filter", "hot")),
            help="hot: 热门, new: 最新, top: 最高赞"
        )

    with col2:
        reddit_limit = st.slider(
            "每个社区抓取数量",
            min_value=1,
            max_value=50,
            value=config.get("REDDIT_CONFIG", {}).get("limit", 10)
        )

        reddit_use_proxy = st.checkbox(
            "使用代理",
            value=config.get("REDDIT_CONFIG", {}).get("use_proxy", True)
        )

        if reddit_use_proxy:
            reddit_proxy_http = st.text_input(
                "HTTP 代理地址",
                value=config.get("REDDIT_CONFIG", {}).get("proxies", {}).get("http", "http://127.0.0.1:7897")
            )
            reddit_proxy_https = st.text_input(
                "HTTPS 代理地址",
                value=config.get("REDDIT_CONFIG", {}).get("proxies", {}).get("https", "http://127.0.0.1:7897")
            )

    st.subheader("Subreddit 列表")
    reddit_subreddits = st.text_area(
        "Subreddit列表 (每行一个)",
        value="\n".join(config.get("REDDIT_CONFIG", {}).get("subreddits", [])),
        height=200,
        help="输入要监控的subreddit名称，每行一个，不需要 r/ 前缀"
    )
    reddit_subreddits_list = [s.strip() for s in reddit_subreddits.split("\n") if s.strip()]

    # 更新配置
    if "REDDIT_CONFIG" not in config:
        config["REDDIT_CONFIG"] = {}
    config["REDDIT_CONFIG"]["enabled"] = reddit_enabled
    config["REDDIT_CONFIG"]["base_url"] = reddit_base_url
    config["REDDIT_CONFIG"]["time_filter"] = reddit_time_filter
    config["REDDIT_CONFIG"]["limit"] = reddit_limit
    config["REDDIT_CONFIG"]["use_proxy"] = reddit_use_proxy
    config["REDDIT_CONFIG"]["subreddits"] = reddit_subreddits_list
    if reddit_use_proxy:
        if "proxies" not in config["REDDIT_CONFIG"]:
            config["REDDIT_CONFIG"]["proxies"] = {}
        config["REDDIT_CONFIG"]["proxies"]["http"] = reddit_proxy_http
        config["REDDIT_CONFIG"]["proxies"]["https"] = reddit_proxy_https

    st.markdown("---")

    # Twitter 配置
    st.markdown('<div class="section-header">🐦 Twitter 数据收集</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        twitter_enabled = st.checkbox(
            "启用 Twitter 数据源",
            value=config.get("XAI_CONFIG", {}).get("enabled", True)
        )

        twitter_strategy = st.selectbox(
            "数据收集策略",
            ["hybrid", "keywords_only", "experts_only"],
            index=["hybrid", "keywords_only", "experts_only"].index(
                config.get("TWITTER_HYBRID_CONFIG", {}).get("strategy", "hybrid")
            ),
            help="hybrid: 混合模式, keywords_only: 仅关键词, experts_only: 仅专家"
        )

    with col2:
        keywords_ratio = st.slider(
            "关键词搜索占比",
            min_value=0.0,
            max_value=1.0,
            value=config.get("TWITTER_HYBRID_CONFIG", {}).get("allocation", {}).get("keywords_ratio", 0.6),
            step=0.1
        )
        experts_ratio = 1.0 - keywords_ratio
        st.info(f"专家追踪占比: {experts_ratio:.1f}")

    st.subheader("关键词列表")
    twitter_keywords = st.text_area(
        "搜索关键词 (每行一个)",
        value="\n".join(config.get("TWITTER_KEYWORDS", [])),
        height=150,
        help="输入用于搜索推文的关键词，每行一个"
    )
    twitter_keywords_list = [k.strip() for k in twitter_keywords.split("\n") if k.strip()]

    st.subheader("专家列表")
    st.info("💡 专家配置格式: username|name|category|priority (每行一个，用|分隔)")

    twitter_experts_input = st.text_area(
        "专家列表 (username|name|category|priority)",
        value="\n".join([
            f"{e['username']}|{e['name']}|{e['category']}|{e['priority']}"
            for e in config.get("TWITTER_EXPERTS", [])
        ]),
        height=150,
        help="例如: AndrewYNg|吴恩达|AI教育|1"
    )

    twitter_experts_list = []
    for line in twitter_experts_input.split("\n"):
        parts = line.strip().split("|")
        if len(parts) == 4:
            twitter_experts_list.append({
                "username": parts[0].strip(),
                "name": parts[1].strip(),
                "category": parts[2].strip(),
                "priority": int(parts[3].strip())
            })

    # 更新配置
    if "XAI_CONFIG" not in config:
        config["XAI_CONFIG"] = {}
    config["XAI_CONFIG"]["enabled"] = twitter_enabled

    if "TWITTER_HYBRID_CONFIG" not in config:
        config["TWITTER_HYBRID_CONFIG"] = {}
    config["TWITTER_HYBRID_CONFIG"]["strategy"] = twitter_strategy
    if "allocation" not in config["TWITTER_HYBRID_CONFIG"]:
        config["TWITTER_HYBRID_CONFIG"]["allocation"] = {}
    config["TWITTER_HYBRID_CONFIG"]["allocation"]["keywords_ratio"] = keywords_ratio
    config["TWITTER_HYBRID_CONFIG"]["allocation"]["experts_ratio"] = experts_ratio

    config["TWITTER_KEYWORDS"] = twitter_keywords_list
    config["TWITTER_EXPERTS"] = twitter_experts_list

    st.markdown("---")

    # RSS 配置
    st.markdown('<div class="section-header">📰 RSS 数据收集</div>', unsafe_allow_html=True)

    st.info("💡 RSS源配置格式: name|url|priority|category|enabled (每行一个，用|分隔)")

    rss_sources_input = st.text_area(
        "RSS源列表",
        value="\n".join([
            f"{name}|{source['url']}|{source['priority']}|{source['category']}|{source['enabled']}"
            for name, source in config.get("RSS_SOURCES", {}).items()
        ]),
        height=200,
        help="例如: OpenAI Blog|https://openai.com/blog/rss.xml|1|AI官方|True"
    )

    rss_sources_dict = {}
    for line in rss_sources_input.split("\n"):
        parts = line.strip().split("|")
        if len(parts) >= 5:
            rss_sources_dict[parts[0].strip()] = {
                "url": parts[1].strip(),
                "priority": int(parts[2].strip()),
                "category": parts[3].strip(),
                "enabled": parts[4].strip().lower() == "true"
            }

    config["RSS_SOURCES"] = rss_sources_dict


def show_scoring_rules_config(config):
    """筛选评分规则配置页面"""
    st.markdown('<div class="section-header">🐦 Twitter 筛选与评分规则</div>', unsafe_allow_html=True)

    st.subheader("筛选标准")

    col1, col2, col3 = st.columns(3)

    with col1:
        twitter_hours_ago = st.slider(
            "时间窗口 (小时)",
            min_value=6,
            max_value=168,
            value=config.get("TWITTER_HYBRID_CONFIG", {}).get("filters", {}).get("hours_ago", 72),
            help="只保留最近N小时内的推文"
        )

        twitter_min_likes = st.slider(
            "最小点赞数",
            min_value=0,
            max_value=1000,
            value=config.get("TWITTER_HYBRID_CONFIG", {}).get("filters", {}).get("min_likes", 50)
        )

    with col2:
        twitter_min_retweets = st.slider(
            "最小转发数",
            min_value=0,
            max_value=500,
            value=config.get("TWITTER_HYBRID_CONFIG", {}).get("filters", {}).get("min_retweets", 10)
        )

        twitter_min_followers = st.slider(
            "最小粉丝数",
            min_value=0,
            max_value=10000,
            value=config.get("TWITTER_HYBRID_CONFIG", {}).get("filters", {}).get("min_followers", 1000)
        )

    with col3:
        twitter_max_results = st.slider(
            "每源最大条数",
            min_value=1,
            max_value=50,
            value=config.get("TWITTER_HYBRID_CONFIG", {}).get("filters", {}).get("max_results_per_source", 15)
        )

    twitter_exclude_keywords = st.text_area(
        "排除关键词 (逗号分隔)",
        value=",".join(config.get("TWITTER_HYBRID_CONFIG", {}).get("filters", {}).get("exclude_keywords", [])),
        help="包含这些关键词的推文将被过滤"
    )

    st.subheader("评分阈值")

    col1, col2 = st.columns(2)

    with col1:
        twitter_min_score = st.slider(
            "最低评分",
            min_value=0,
            max_value=100,
            value=config.get("TWITTER_HYBRID_CONFIG", {}).get("scoring", {}).get("min_score", 55)
        )

    with col2:
        twitter_max_items = st.slider(
            "最大保留条数",
            min_value=1,
            max_value=30,
            value=config.get("TWITTER_HYBRID_CONFIG", {}).get("scoring", {}).get("max_items", 10)
        )

    st.subheader("评分权重 (总和应为1.0)")

    col1, col2 = st.columns(2)

    with col1:
        quick_value_weight = st.slider(
            "快速价值权重",
            min_value=0.0,
            max_value=1.0,
            value=config.get("TWITTER_HYBRID_CONFIG", {}).get("weights", {}).get("quick_value", 0.35),
            step=0.05
        )

        viral_potential_weight = st.slider(
            "爆款潜力权重",
            min_value=0.0,
            max_value=1.0,
            value=config.get("TWITTER_HYBRID_CONFIG", {}).get("weights", {}).get("viral_potential", 0.25),
            step=0.05
        )

    with col2:
        authority_weight = st.slider(
            "权威性权重",
            min_value=0.0,
            max_value=1.0,
            value=config.get("TWITTER_HYBRID_CONFIG", {}).get("weights", {}).get("authority", 0.20),
            step=0.05
        )

        engagement_weight = st.slider(
            "互动质量权重",
            min_value=0.0,
            max_value=1.0,
            value=config.get("TWITTER_HYBRID_CONFIG", {}).get("weights", {}).get("engagement", 0.20),
            step=0.05
        )

    total_weight = quick_value_weight + viral_potential_weight + authority_weight + engagement_weight
    if total_weight != 1.0:
        st.warning(f"⚠️ 权重总和为 {total_weight:.2f}，建议调整为 1.0")
    else:
        st.success(f"✅ 权重总和为 {total_weight:.2f}")

    # 更新配置
    if "TWITTER_HYBRID_CONFIG" not in config:
        config["TWITTER_HYBRID_CONFIG"] = {}

    config["TWITTER_HYBRID_CONFIG"]["filters"] = {
        "hours_ago": twitter_hours_ago,
        "min_likes": twitter_min_likes,
        "min_retweets": twitter_min_retweets,
        "min_followers": twitter_min_followers,
        "max_results_per_source": twitter_max_results,
        "exclude_keywords": [k.strip() for k in twitter_exclude_keywords.split(",") if k.strip()]
    }

    config["TWITTER_HYBRID_CONFIG"]["scoring"] = {
        "min_score": twitter_min_score,
        "max_items": twitter_max_items
    }

    config["TWITTER_HYBRID_CONFIG"]["weights"] = {
        "quick_value": quick_value_weight,
        "viral_potential": viral_potential_weight,
        "authority": authority_weight,
        "engagement": engagement_weight
    }

    st.markdown("---")

    # Reddit/RSS 配置
    st.markdown('<div class="section-header">📱 Reddit/RSS 筛选与评分规则</div>', unsafe_allow_html=True)

    st.subheader("筛选标准")

    col1, col2, col3 = st.columns(3)

    with col1:
        reddit_hours_ago = st.slider(
            "时间窗口 (小时)",
            min_value=1,
            max_value=72,
            value=config.get("REDDIT_RSS_CONFIG", {}).get("filters", {}).get("hours_ago", 24)
        )

    with col2:
        reddit_min_score = st.slider(
            "最低 upvote 数",
            min_value=0,
            max_value=100,
            value=config.get("REDDIT_RSS_CONFIG", {}).get("filters", {}).get("min_score", 10)
        )

    with col3:
        reddit_min_comments = st.slider(
            "最小评论数",
            min_value=0,
            max_value=50,
            value=config.get("REDDIT_RSS_CONFIG", {}).get("filters", {}).get("min_comments", 3)
        )

    st.subheader("评分阈值")

    col1, col2 = st.columns(2)

    with col1:
        reddit_min_score_threshold = st.slider(
            "最低评分",
            min_value=0,
            max_value=100,
            value=config.get("REDDIT_RSS_CONFIG", {}).get("scoring", {}).get("min_score", 60)
        )

    with col2:
        reddit_max_items = st.slider(
            "最大保留条数",
            min_value=1,
            max_value=50,
            value=config.get("REDDIT_RSS_CONFIG", {}).get("scoring", {}).get("max_items", 15)
        )

    st.subheader("评分权重 (总和应为1.0)")

    col1, col2 = st.columns(2)

    with col1:
        practicality_weight = st.slider(
            "实用性权重",
            min_value=0.0,
            max_value=1.0,
            value=config.get("REDDIT_RSS_CONFIG", {}).get("weights", {}).get("practicality", 0.40),
            step=0.05
        )

        timeliness_weight = st.slider(
            "时效性权重",
            min_value=0.0,
            max_value=1.0,
            value=config.get("REDDIT_RSS_CONFIG", {}).get("weights", {}).get("timeliness", 0.20),
            step=0.05
        )

    with col2:
        relevance_weight = st.slider(
            "相关性权重",
            min_value=0.0,
            max_value=1.0,
            value=config.get("REDDIT_RSS_CONFIG", {}).get("weights", {}).get("relevance", 0.30),
            step=0.05
        )

        popularity_weight = st.slider(
            "热度权重",
            min_value=0.0,
            max_value=1.0,
            value=config.get("REDDIT_RSS_CONFIG", {}).get("weights", {}).get("popularity", 0.10),
            step=0.05
        )

    total_weight_reddit = practicality_weight + timeliness_weight + relevance_weight + popularity_weight
    if total_weight_reddit != 1.0:
        st.warning(f"⚠️ 权重总和为 {total_weight_reddit:.2f}，建议调整为 1.0")
    else:
        st.success(f"✅ 权重总和为 {total_weight_reddit:.2f}")

    # 更新配置
    if "REDDIT_RSS_CONFIG" not in config:
        config["REDDIT_RSS_CONFIG"] = {}

    config["REDDIT_RSS_CONFIG"]["filters"] = {
        "hours_ago": reddit_hours_ago,
        "min_score": reddit_min_score,
        "min_comments": reddit_min_comments
    }

    config["REDDIT_RSS_CONFIG"]["scoring"] = {
        "min_score": reddit_min_score_threshold,
        "max_items": reddit_max_items
    }

    config["REDDIT_RSS_CONFIG"]["weights"] = {
        "practicality": practicality_weight,
        "timeliness": timeliness_weight,
        "relevance": relevance_weight,
        "popularity": popularity_weight
    }


def show_api_config(config):
    """API密钥配置页面"""
    st.markdown('<div class="section-header">🔑 API 密钥配置</div>', unsafe_allow_html=True)

    st.markdown('<div class="info-box">ℹ️ API密钥将加密保存到 config.py 文件中，请妥善保管</div>', unsafe_allow_html=True)

    # GLM-4 API
    st.subheader("🤖 GLM-4 API (智谱AI)")

    glm4_api_key = st.text_input(
        "API Key",
        value=config.get("GLM4_CONFIG", {}).get("api_key", ""),
        type="password",
        help="用于内容评分，成本 ¥1/百万tokens"
    )

    glm4_model = st.selectbox(
        "模型",
        ["glm-4-flash", "glm-4-plus"],
        index=["glm-4-flash", "glm-4-plus"].index(
            config.get("GLM4_CONFIG", {}).get("model", "glm-4-flash")
        ),
        help="glm-4-flash: 速度快成本低, glm-4-plus: 质量更高"
    )

    # xAI Grok API
    st.subheader("🚀 xAI Grok API")

    xai_api_key = st.text_input(
        "API Key",
        value=config.get("XAI_CONFIG", {}).get("api_key", ""),
        type="password",
        help="用于Twitter数据收集"
    )

    xai_model = st.selectbox(
        "模型",
        ["grok-4-1-fast-reasoning", "grok-4-1-mini"],
        index=["grok-4-1-fast-reasoning", "grok-4-1-mini"].index(
            config.get("XAI_CONFIG", {}).get("model", "grok-4-1-fast-reasoning")
        ),
        help="grok-4-1-fast-reasoning: 支持x_search工具"
    )

    # 更新配置
    if "GLM4_CONFIG" not in config:
        config["GLM4_CONFIG"] = {}
    config["GLM4_CONFIG"]["api_key"] = glm4_api_key
    config["GLM4_CONFIG"]["model"] = glm4_model

    if "XAI_CONFIG" not in config:
        config["XAI_CONFIG"] = {}
    config["XAI_CONFIG"]["api_key"] = xai_api_key
    config["XAI_CONFIG"]["model"] = xai_model


def show_reader_profile_config(config):
    """读者画像配置页面"""
    st.markdown('<div class="section-header">👤 读者画像设置</div>', unsafe_allow_html=True)

    st.markdown('<div class="info-box">ℹ️ 读者画像用于指导AI评分，帮助筛选更符合目标读者的内容</div>', unsafe_allow_html=True)

    reader_profile = st.text_area(
        "读者画像描述",
        value=config.get("READER_PROFILE", ""),
        height=300,
        help="描述你的目标读者特征和核心需求"
    )

    # 更新配置
    config["READER_PROFILE"] = reader_profile

    st.markdown("---")

    st.subheader("📁 输出路径配置")

    obsidian_vault = st.text_input(
        "Obsidian Vault 路径",
        value=config.get("OUTPUT_CONFIG", {}).get("inspiration_pool", "").replace("\\00灵感池", ""),
        help="Obsidian笔记库的根目录"
    )

    st.info(f"当前设置:")
    st.info(f"- 灵感池: {os.path.join(obsidian_vault, '公众号', '00灵感池')}")
    st.info(f"- 草稿: {os.path.join(obsidian_vault, '公众号', '01草稿')}")
    st.info(f"- 已发布: {os.path.join(obsidian_vault, '公众号', '02已发布')}")

    # 更新配置
    if "OUTPUT_CONFIG" not in config:
        config["OUTPUT_CONFIG"] = {}
    config["OUTPUT_CONFIG"]["inspiration_pool"] = os.path.join(obsidian_vault, "公众号", "00灵感池")
    config["OUTPUT_CONFIG"]["drafts"] = os.path.join(obsidian_vault, "公众号", "01草稿")
    config["OUTPUT_CONFIG"]["published"] = os.path.join(obsidian_vault, "公众号", "02已发布")


def show_save_config(config):
    """保存配置页面"""
    st.markdown('<div class="section-header">💾 保存配置</div>', unsafe_allow_html=True)

    st.markdown('<div class="info-box">ℹ️ 点击保存后，配置将写入 config.py 文件，原文件将备份为 config.py.backup</div>', unsafe_allow_html=True)

    # 显示配置摘要
    st.subheader("📊 配置摘要")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Reddit社区数", len(config.get("REDDIT_CONFIG", {}).get("subreddits", [])))
        st.metric("Twitter关键词", len(config.get("TWITTER_KEYWORDS", [])))
        st.metric("Twitter专家", len(config.get("TWITTER_EXPERTS", [])))

    with col2:
        st.metric("RSS源数量", len(config.get("RSS_SOURCES", {})))
        twitter_enabled = config.get("XAI_CONFIG", {}).get("enabled", True)
        reddit_enabled = config.get("REDDIT_CONFIG", {}).get("enabled", True)
        st.write(f"Twitter: {'✅ 启用' if twitter_enabled else '❌ 禁用'}")
        st.write(f"Reddit: {'✅ 启用' if reddit_enabled else '❌ 禁用'}")

    with col3:
        twitter_min_score = config.get("TWITTER_HYBRID_CONFIG", {}).get("scoring", {}).get("min_score", 55)
        reddit_min_score = config.get("REDDIT_RSS_CONFIG", {}).get("scoring", {}).get("min_score", 60)
        st.metric("Twitter最低分", twitter_min_score)
        st.metric("Reddit最低分", reddit_min_score)

    st.markdown("---")

    # 保存按钮
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        if st.button("💾 保存配置到 config.py", type="primary", use_container_width=True):
            from datetime import datetime
            config["generated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if save_config(config):
                st.success("✅ 配置保存成功！")
                st.balloons()

                st.info("📝 配置已保存到 config.py，备份文件为 config.py.backup")
                st.info("🔄 请重启主扫描程序以应用新配置")
            else:
                st.error("❌ 配置保存失败，请检查文件权限")

    st.markdown("---")

    # 导出/导入功能
    st.subheader("📥 导出/导入配置")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("📤 导出配置为JSON"):
            from datetime import datetime
            config["generated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            json_str = json.dumps(config, ensure_ascii=False, indent=2)
            st.download_button(
                label="下载配置文件",
                data=json_str,
                file_name="config_backup.json",
                mime="application/json"
            )

    with col2:
        uploaded_file = st.file_uploader("📥 导入配置 (JSON)", type=["json"])
        if uploaded_file is not None:
            try:
                imported_config = json.load(uploaded_file)
                st.success("✅ 配置导入成功！")
                st.json(imported_config)

                if st.button("应用导入的配置"):
                    config.update(imported_config)
                    st.success("✅ 配置已更新，请前往保存页面")
            except Exception as e:
                st.error(f"❌ 导入失败: {str(e)}")


if __name__ == "__main__":
    main()
