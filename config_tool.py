# 公众号自动写作助手 - 可视化配置工具
# 基于 Streamlit 的 Web 配置界面

import streamlit as st
import os
import sys
import json
import subprocess
import threading
import pandas as pd
from datetime import datetime
from typing import List, Dict
from pprint import pformat
from dotenv import set_key


class CodeExpr:
    """
    哨兵对象：用于在pformat序列化时输出不带引号的代码表达式

    用途：防止Python代码表达式被当作字符串序列化
    示例：
        CodeExpr('os.getenv("KEY", "")') -> 输出: os.getenv("KEY", "")
        而不是: 'os.getenv("KEY", "")'
    """
    def __init__(self, expr: str):
        self.expr = expr

    def __repr__(self) -> str:
        """返回代码表达式本身，不带引号"""
        return self.expr

    def __str__(self) -> str:
        """字符串表示也返回代码表达式"""
        return self.expr

# 加载.env环境变量（必须在import config之前）
try:
    from dotenv import load_dotenv
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        load_dotenv(env_path)
except ImportError:
    pass  # 如果没有安装python-dotenv，跳过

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

    .ai-summary-box {
        padding: 1.5rem;
        border-radius: 0.75rem;
        margin-bottom: 1rem;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        line-height: 1.8;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }

    .ai-summary-box h1, .ai-summary-box h2, .ai-summary-box h3 {
        color: white;
        margin-top: 1rem;
    }

    .ai-summary-box strong {
        color: #ffd700;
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

        # 先尝试导入config模块（确保它在sys.modules中）
        try:
            config_module = __import__('config')
        except ImportError as e:
            return None

        # 如果config已经在sys.modules中，尝试reload
        if 'config' in sys.modules:
            try:
                config_module = importlib.reload(sys.modules['config'])
            except Exception:
                # reload失败，使用已导入的模块
                config_module = sys.modules.get('config')
        else:
            # config不在sys.modules中（不太可能，因为我们刚刚导入了）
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


def redact_secrets(config: Dict) -> Dict:
    """
    移除配置中的敏感信息（API密钥），用于导出/展示

    Args:
        config: 原始配置字典

    Returns:
        移除了api_key字段的配置副本
    """
    import copy
    config_clean = copy.deepcopy(config)

    # 移除 GLM-4 API 密钥
    if "GLM4_CONFIG" in config_clean:
        if "api_key" in config_clean["GLM4_CONFIG"]:
            config_clean["GLM4_CONFIG"]["api_key"] = ""
        # 添加标记表明密钥已移除
        config_clean["GLM4_CONFIG"]["_api_key_redacted"] = True

    # 移除 xAI API 密钥
    if "XAI_CONFIG" in config_clean:
        if "api_key" in config_clean["XAI_CONFIG"]:
            config_clean["XAI_CONFIG"]["api_key"] = ""
        # 添加标记表明密钥已移除
        config_clean["XAI_CONFIG"]["_api_key_redacted"] = True

    return config_clean


def save_config(config):
    """
    保存配置到 config.py 和 .env

    安全改进：
    - config.py: 使用 pprint.pformat() 安全序列化，禁止 f-string 拼接用户输入
    - .env: 使用 dotenv.set_key() 自动处理引号和转义
    """
    config_path = os.path.join(os.path.dirname(__file__), "config.py")
    env_path = os.path.join(os.path.dirname(__file__), ".env")

    try:
        # 生成 config.py 内容（使用安全的序列化方式）
        content = generate_config_py(config)

        # 备份原文件
        backup_path = config_path + ".backup"
        if os.path.exists(config_path):
            import shutil
            shutil.copy2(config_path, backup_path)

        # 写入新配置
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write(content)

        # 保存 API keys 到 .env 文件（使用 dotenv.set_key 安全写入）
        glm4_key = config.get("GLM4_CONFIG", {}).get("api_key", "")
        xai_key = config.get("XAI_CONFIG", {}).get("api_key", "")

        if glm4_key:
            # dotenv.set_key 会自动处理值的引号包裹和转义
            set_key(env_path, "GLM4_API_KEY", glm4_key)

        if xai_key:
            set_key(env_path, "XAI_API_KEY", xai_key)

        return True
    except Exception as e:
        st.error(f"保存配置失败: {str(e)}")
        import traceback
        st.error(traceback.format_exc())
        return False


def generate_config_py(config) -> str:
    """
    生成 config.py 文件内容

    安全改进：
    - 禁止使用 f-string 拼接用户输入到可执行代码
    - 改用构建纯Python数据结构 + pprint.pformat() 安全序列化
    - 所有字符串字段都经过安全序列化，防止配置注入攻击
    """

    # 提取配置
    glm4_config_raw = config.get("GLM4_CONFIG", {})
    reddit_config_raw = config.get("REDDIT_CONFIG", {})
    xai_config_raw = config.get("XAI_CONFIG", {})
    twitter_keywords_raw = config.get("TWITTER_KEYWORDS", [])
    twitter_experts_raw = config.get("TWITTER_EXPERTS", [])
    twitter_hybrid_config_raw = config.get("TWITTER_HYBRID_CONFIG", {})
    reddit_rss_config_raw = config.get("REDDIT_RSS_CONFIG", {})
    rss_sources_raw = config.get("RSS_SOURCES", {})
    reader_profile_raw = config.get("READER_PROFILE", "")

    # 构建纯Python数据结构（dict/list），不使用f-string拼接
    # 这样pprint.pformat()会安全地序列化所有字符串，防止代码注入
    config_data = {
        "GLM4_CONFIG": {
            "api_key": CodeExpr('os.getenv("GLM4_API_KEY", "")'),  # 使用CodeExpr确保输出为代码表达式而非字符串
            "base_url": glm4_config_raw.get("base_url", "https://open.bigmodel.cn/api/paas/v4/"),
            "model": glm4_config_raw.get("model", "glm-4-flash"),
            "timeout": glm4_config_raw.get("timeout", 30)
        },
        "REDDIT_CONFIG": {
            "enabled": reddit_config_raw.get("enabled", True),
            "base_url": reddit_config_raw.get("base_url", "https://old.reddit.com"),
            "subreddits": reddit_config_raw.get("subreddits", []),
            "time_filter": reddit_config_raw.get("time_filter", "hot"),
            "limit": reddit_config_raw.get("limit", 10),
            "user_agent": reddit_config_raw.get("user_agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"),
            "use_proxy": reddit_config_raw.get("use_proxy", True),
            "proxies": reddit_config_raw.get("proxies", {
                "http": "http://127.0.0.1:7897",
                "https": "http://127.0.0.1:7897"
            })
        },
        "XAI_CONFIG": {
            "enabled": xai_config_raw.get("enabled", True),
            "api_key": CodeExpr('os.getenv("XAI_API_KEY", "")'),  # 使用CodeExpr确保输出为代码表达式而非字符串
            "model": xai_config_raw.get("model", "grok-4-1-fast-reasoning"),
            "base_url": xai_config_raw.get("base_url", "https://api.x.ai/v1/responses")
        },
        "TWITTER_KEYWORDS": twitter_keywords_raw,
        "TWITTER_EXPERTS": twitter_experts_raw,
        "TWITTER_HYBRID_CONFIG": {
            "strategy": twitter_hybrid_config_raw.get("strategy", "hybrid"),
            "allocation": twitter_hybrid_config_raw.get("allocation", {
                "keywords_ratio": 0.6,
                "experts_ratio": 0.4
            }),
            "filters": twitter_hybrid_config_raw.get("filters", {
                "hours_ago": 72,
                "min_likes": 50,
                "min_retweets": 10,
                "min_followers": 1000,
                "max_results_per_source": 15,
                "exclude_keywords": []
            }),
            "scoring": twitter_hybrid_config_raw.get("scoring", {
                "min_score": 55,
                "max_items": 10
            }),
            "weights": twitter_hybrid_config_raw.get("weights", {
                "quick_value": 0.35,
                "viral_potential": 0.25,
                "authority": 0.20,
                "engagement": 0.20
            })
        },
        "REDDIT_RSS_CONFIG": {
            "filters": reddit_rss_config_raw.get("filters", {
                "hours_ago": 24,
                "min_score": 10,
                "min_comments": 3
            }),
            "scoring": reddit_rss_config_raw.get("scoring", {
                "min_score": 60,
                "max_items": 15
            }),
            "weights": reddit_rss_config_raw.get("weights", {
                "practicality": 0.40,
                "timeliness": 0.20,
                "relevance": 0.30,
                "popularity": 0.10
            })
        },
        "RSS_SOURCES": rss_sources_raw,  # 保持布尔值，不用json.dumps().replace()
        "READER_PROFILE": reader_profile_raw,
        "FILTER_KEYWORDS": [
            "招聘",
            "hiring",
            "job opening",
            "we are hiring"
        ],
        "PRIORITY_KEYWORDS": [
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
        ],
        "SCORING_WEIGHTS": {
            "practicality": 0.4,
            "timeliness": 0.2,
            "relevance": 0.3,
            "popularity": 0.1
        }
    }

    # 使用pprint.pformat()安全序列化
    # 对于每个配置项，生成安全的Python代码
    lines = []

    # 文件头
    lines.append("# 公众号自动写作助手 - 配置文件")
    lines.append("# 由可视化配置工具生成")
    lines.append(f"# 生成时间: {config.get('generated_at', '')}")
    lines.append("")
    lines.append("import os")
    lines.append("")

    # GLM4_CONFIG
    lines.append("# ==============================================================================")
    lines.append("# GLM-4 API 配置")
    lines.append("# ⚠️ 安全提示：API密钥从环境变量读取，请勿在代码中硬编码")
    lines.append("# 在 .env 文件或系统环境变量中设置 GLM4_API_KEY")
    lines.append("# ==============================================================================")
    lines.append("GLM4_CONFIG = {")
    lines.append(f'    "api_key": {config_data["GLM4_CONFIG"]["api_key"]},')
    lines.append(f'    "base_url": {pformat(config_data["GLM4_CONFIG"]["base_url"])},')
    lines.append(f'    "model": {pformat(config_data["GLM4_CONFIG"]["model"])},')
    lines.append(f'    "timeout": {config_data["GLM4_CONFIG"]["timeout"]}')
    lines.append("}")
    lines.append("")

    # REDDIT_CONFIG
    lines.append("# ==============================================================================")
    lines.append("# Reddit 数据源配置")
    lines.append("# ==============================================================================")
    lines.append("REDDIT_CONFIG = {")
    lines.append(f'    "enabled": {pformat(config_data["REDDIT_CONFIG"]["enabled"])},')
    lines.append(f'    "base_url": {pformat(config_data["REDDIT_CONFIG"]["base_url"])},')
    lines.append(f'    "subreddits": {pformat(config_data["REDDIT_CONFIG"]["subreddits"], indent=8)},')
    lines.append(f'    "time_filter": {pformat(config_data["REDDIT_CONFIG"]["time_filter"])},')
    lines.append(f'    "limit": {config_data["REDDIT_CONFIG"]["limit"]},')
    lines.append(f'    "user_agent": {pformat(config_data["REDDIT_CONFIG"]["user_agent"])},')
    lines.append(f'    "use_proxy": {pformat(config_data["REDDIT_CONFIG"]["use_proxy"])},')
    lines.append('    "proxies": {')
    lines.append(f'        "http": {pformat(config_data["REDDIT_CONFIG"]["proxies"]["http"])},')
    lines.append(f'        "https": {pformat(config_data["REDDIT_CONFIG"]["proxies"]["https"])}')
    lines.append('    }')
    lines.append("}")
    lines.append("")

    # XAI_CONFIG
    lines.append("# ==============================================================================")
    lines.append("# Twitter 数据源配置")
    lines.append("# ⚠️ 安全提示：API密钥从环境变量读取，请勿在代码中硬编码")
    lines.append("# 在 .env 文件或系统环境变量中设置 XAI_API_KEY")
    lines.append("# ==============================================================================")
    lines.append("XAI_CONFIG = {")
    lines.append(f'    "enabled": {pformat(config_data["XAI_CONFIG"]["enabled"])},')
    lines.append(f'    "api_key": {config_data["XAI_CONFIG"]["api_key"]},')
    lines.append(f'    "model": {pformat(config_data["XAI_CONFIG"]["model"])},')
    lines.append(f'    "base_url": {pformat(config_data["XAI_CONFIG"]["base_url"])}')
    lines.append("}")
    lines.append("")

    # TWITTER_KEYWORDS
    lines.append(f"TWITTER_KEYWORDS = {pformat(config_data['TWITTER_KEYWORDS'], indent=4)}")
    lines.append("")

    # TWITTER_EXPERTS
    lines.append(f"TWITTER_EXPERTS = {pformat(config_data['TWITTER_EXPERTS'], indent=4)}")
    lines.append("")

    # TWITTER_HYBRID_CONFIG
    lines.append("TWITTER_HYBRID_CONFIG = {")
    lines.append(f'    "strategy": {pformat(config_data["TWITTER_HYBRID_CONFIG"]["strategy"])},')
    lines.append('    "allocation": {')
    lines.append(f'        "keywords_ratio": {config_data["TWITTER_HYBRID_CONFIG"]["allocation"]["keywords_ratio"]},')
    lines.append(f'        "experts_ratio": {config_data["TWITTER_HYBRID_CONFIG"]["allocation"]["experts_ratio"]}')
    lines.append('    },')
    lines.append('    "filters": {')
    lines.append(f'        "hours_ago": {config_data["TWITTER_HYBRID_CONFIG"]["filters"]["hours_ago"]},')
    lines.append(f'        "min_likes": {config_data["TWITTER_HYBRID_CONFIG"]["filters"]["min_likes"]},')
    lines.append(f'        "min_retweets": {config_data["TWITTER_HYBRID_CONFIG"]["filters"]["min_retweets"]},')
    lines.append(f'        "min_followers": {config_data["TWITTER_HYBRID_CONFIG"]["filters"]["min_followers"]},')
    lines.append(f'        "max_results_per_source": {config_data["TWITTER_HYBRID_CONFIG"]["filters"]["max_results_per_source"]},')
    lines.append(f'        "exclude_keywords": {pformat(config_data["TWITTER_HYBRID_CONFIG"]["filters"]["exclude_keywords"])}')
    lines.append('    },')
    lines.append('    "scoring": {')
    lines.append(f'        "min_score": {config_data["TWITTER_HYBRID_CONFIG"]["scoring"]["min_score"]},')
    lines.append(f'        "max_items": {config_data["TWITTER_HYBRID_CONFIG"]["scoring"]["max_items"]}')
    lines.append('    },')
    lines.append('    "weights": {')
    lines.append(f'        "quick_value": {config_data["TWITTER_HYBRID_CONFIG"]["weights"]["quick_value"]},')
    lines.append(f'        "viral_potential": {config_data["TWITTER_HYBRID_CONFIG"]["weights"]["viral_potential"]},')
    lines.append(f'        "authority": {config_data["TWITTER_HYBRID_CONFIG"]["weights"]["authority"]},')
    lines.append(f'        "engagement": {config_data["TWITTER_HYBRID_CONFIG"]["weights"]["engagement"]}')
    lines.append('    }')
    lines.append("}")
    lines.append("")

    # REDDIT_RSS_CONFIG
    lines.append("# ==============================================================================")
    lines.append("# Reddit/RSS 配置")
    lines.append("# ==============================================================================")
    lines.append("REDDIT_RSS_CONFIG = {")
    lines.append('    "filters": {')
    lines.append(f'        "hours_ago": {config_data["REDDIT_RSS_CONFIG"]["filters"]["hours_ago"]},')
    lines.append(f'        "min_score": {config_data["REDDIT_RSS_CONFIG"]["filters"]["min_score"]},')
    lines.append(f'        "min_comments": {config_data["REDDIT_RSS_CONFIG"]["filters"]["min_comments"]}')
    lines.append('    },')
    lines.append('    "scoring": {')
    lines.append(f'        "min_score": {config_data["REDDIT_RSS_CONFIG"]["scoring"]["min_score"]},')
    lines.append(f'        "max_items": {config_data["REDDIT_RSS_CONFIG"]["scoring"]["max_items"]}')
    lines.append('    },')
    lines.append('    "weights": {')
    lines.append(f'        "practicality": {config_data["REDDIT_RSS_CONFIG"]["weights"]["practicality"]},')
    lines.append(f'        "timeliness": {config_data["REDDIT_RSS_CONFIG"]["weights"]["timeliness"]},')
    lines.append(f'        "relevance": {config_data["REDDIT_RSS_CONFIG"]["weights"]["relevance"]},')
    lines.append(f'        "popularity": {config_data["REDDIT_RSS_CONFIG"]["weights"]["popularity"]}')
    lines.append('    }')
    lines.append("}")
    lines.append("")

    # RSS_SOURCES（关键：使用pprint.pformat，不用json.dumps().replace()）
    lines.append("# ==============================================================================")
    lines.append("# RSS 数据源配置")
    lines.append("# ==============================================================================")
    lines.append(f"RSS_SOURCES = {pformat(config_data['RSS_SOURCES'], indent=4)}")
    lines.append("")

    # 通用配置
    lines.append("# ==============================================================================")
    lines.append("# 通用配置")
    lines.append("# ==============================================================================")
    lines.append(f"READER_PROFILE = {pformat(config_data['READER_PROFILE'])}")
    lines.append("")
    lines.append("OBSIDIAN_VAULT = os.path.join(os.path.expanduser(\"~\"), \"Documents\", \"IssacWong\")")
    lines.append("")
    lines.append("OUTPUT_CONFIG = {")
    lines.append('    "inspiration_pool": os.path.join(OBSIDIAN_VAULT, "公众号", "00灵感池"),')
    lines.append('    "drafts": os.path.join(OBSIDIAN_VAULT, "公众号", "01草稿"),')
    lines.append('    "published": os.path.join(OBSIDIAN_VAULT, "公众号", "02已发布")')
    lines.append("}")
    lines.append("")
    lines.append("BACKUP_DIR = os.path.join(os.path.dirname(__file__), \"data\")")
    lines.append("LOG_DIR = os.path.join(os.path.dirname(__file__), \"logs\")")
    lines.append("")

    # 其他配置
    lines.append("# ==============================================================================")
    lines.append("# 其他配置")
    lines.append("# ==============================================================================")
    lines.append("MIN_SCORE = 60")
    lines.append("MAX_ARTICLES = 20")
    lines.append("HOURS_AGO = 24")
    lines.append("")
    lines.append("REQUEST_TIMEOUT = 10")
    lines.append("MAX_RETRIES = 3")
    lines.append("USE_PROXY = False")
    lines.append("")
    lines.append("LOG_LEVEL = \"INFO\"")
    lines.append("")
    lines.append("MIN_TITLE_LENGTH = 10")
    lines.append("MIN_CONTENT_LENGTH = 50")
    lines.append("")
    lines.append(f"FILTER_KEYWORDS = {pformat(config_data['FILTER_KEYWORDS'], indent=4)}")
    lines.append("")
    lines.append(f"PRIORITY_KEYWORDS = {pformat(config_data['PRIORITY_KEYWORDS'], indent=4)}")
    lines.append("")
    lines.append("SCORING_WEIGHTS = {")
    lines.append(f'    "practicality": {config_data["SCORING_WEIGHTS"]["practicality"]},')
    lines.append(f'    "timeliness": {config_data["SCORING_WEIGHTS"]["timeliness"]},')
    lines.append(f'    "relevance": {config_data["SCORING_WEIGHTS"]["relevance"]},')
    lines.append(f'    "popularity": {config_data["SCORING_WEIGHTS"]["popularity"]}')
    lines.append("}")

    return "\n".join(lines)


# =============================================================================
# 主界面
# =============================================================================

def main():
    st.markdown('<div class="main-header">⚙️ 公众号写作助手 - 配置工具</div>', unsafe_allow_html=True)

    # 初始化 session_state 用于保存配置
    if 'config' not in st.session_state:
        st.session_state.config = load_config()
        if not st.session_state.config:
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
            "🚀 启动热点搜索工具",
            "📝 手动评分反馈",
            "💾 保存配置"
        ]
    )

    # 根据选择的页面显示不同内容
    if page == "📊 数据收集配置":
        show_data_collection_config(st.session_state.config)
    elif page == "🎯 筛选评分规则":
        show_scoring_rules_config(st.session_state.config)
    elif page == "🔑 API密钥配置":
        show_api_config(st.session_state.config)
    elif page == "👤 读者画像设置":
        show_reader_profile_config(st.session_state.config)
    elif page == "🚀 启动热点搜索工具":
        show_run_scanner()
    elif page == "📝 手动评分反馈":
        show_feedback_page()
    elif page == "💾 保存配置":
        show_save_config(st.session_state.config)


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

    # Subreddit 列表 - 改进版
    st.subheader("Subreddit 列表")

    st.info("💡 **Subreddit**：添加你想监控的Reddit社区，系统会自动获取热门帖子")

    # 初始化 session state
    if "reddit_subreddits" not in st.session_state:
        st.session_state.reddit_subreddits = config.get("REDDIT_CONFIG", {}).get("subreddits", [])

    # 添加新 Subreddit
    with st.expander("➕ 添加新社区", expanded=False):
        col1, col2, col3 = st.columns([2, 1, 1])

        with col1:
            new_subreddit = st.text_input(
                "Subreddit 名称",
                placeholder="LocalLLaMA",
                help="不需要 r/ 前缀，只输入社区名即可"
            )

        with col2:
            category = st.selectbox(
                "分类",
                ["AI模型", "提示词", "生产力", "营销", "编程", "创业"]
            )

        with col3:
            if st.button("➕ 添加", use_container_width=True, key="add_subreddit"):
                if new_subreddit:
                    if new_subreddit not in st.session_state.reddit_subreddits:
                        st.session_state.reddit_subreddits.append(new_subreddit)
                        st.success(f"✅ 已添加: r/{new_subreddit}")
                        st.rerun()
                    else:
                        st.warning(f"⚠️ r/{new_subreddit} 已存在")
                else:
                    st.error("❌ 请输入社区名")

    # 快捷添加热门社区
    st.write("**热门社区一键添加**:")
    col1, col2, col3 = st.columns(3)

    popular_subreddits = {
        "AI模型": ["LocalLLaMA", "ChatGPT", "artificial", "MachineLearning"],
        "提示词": ["ChatGPTPromptGenius", "PromptEngineering"],
        "生产力": ["Productivity", "tools"]
    }

    with col1:
        for name, subs in popular_subreddits.items():
            if st.button(f"+ {name}", key=f"preset_reddit_{name}", use_container_width=True):
                added = 0
                for sub in subs:
                    if sub not in st.session_state.reddit_subreddits:
                        st.session_state.reddit_subreddits.append(sub)
                        added += 1
                if added > 0:
                    st.success(f"✅ 已添加 {added} 个社区")
                    st.rerun()
                else:
                    st.info("所有社区都已存在")

    # 显示当前列表
    if st.session_state.reddit_subreddits:
        st.write(f"#### 当前社区列表 ({len(st.session_state.reddit_subreddits)} 个)")

        # 转换为 DataFrame
        import pandas as pd
        df = pd.DataFrame(st.session_state.reddit_subreddits, columns=["Subreddit"])
        df["_操作"] = ["🗑️ 删除"] * len(df)

        # 显示表格
        for i, row in df.iterrows():
            col1, col2, col3 = st.columns([4, 1, 1])

            with col1:
                st.text(f"r/{row['Subreddit']}")

            with col3:
                if st.button("🗑️", key=f"del_subreddit_{i}", help="删除"):
                    st.session_state.reddit_subreddits.pop(i)
                    st.rerun()

            st.markdown("---")

    # 更新配置
    if "REDDIT_CONFIG" not in config:
        config["REDDIT_CONFIG"] = {}
    config["REDDIT_CONFIG"]["enabled"] = reddit_enabled
    config["REDDIT_CONFIG"]["base_url"] = reddit_base_url
    config["REDDIT_CONFIG"]["time_filter"] = reddit_time_filter
    config["REDDIT_CONFIG"]["limit"] = reddit_limit
    config["REDDIT_CONFIG"]["use_proxy"] = reddit_use_proxy
    config["REDDIT_CONFIG"]["subreddits"] = st.session_state.reddit_subreddits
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

    # 关键词列表 - 改进版
    st.subheader("关键词列表")

    st.info("💡 **关键词**：用于搜索Twitter上的相关推文")

    # 初始化 session state
    if "twitter_keywords" not in st.session_state:
        st.session_state.twitter_keywords = config.get("TWITTER_KEYWORDS", [])

    # 添加新关键词
    with st.expander("➕ 添加新关键词", expanded=False):
        col1, col2 = st.columns([3, 1])

        with col1:
            new_keyword = st.text_input(
                "搜索关键词",
                placeholder="ChatGPT prompt",
                help="输入要搜索的关键词"
            )

        with col2:
            if st.button("➕ 添加", use_container_width=True, key="add_keyword"):
                if new_keyword:
                    if new_keyword not in st.session_state.twitter_keywords:
                        st.session_state.twitter_keywords.append(new_keyword)
                        st.success(f"✅ 已添加: {new_keyword}")
                        st.rerun()
                    else:
                        st.warning(f"⚠️ 关键词已存在")
                else:
                    st.error("❌ 请输入关键词")

    # 快捷添加热门关键词
    st.write("**热门关键词一键添加**:")
    col1, col2 = st.columns(2)

    with col1:
        if st.button("+ AI工具", use_container_width=True, key="preset_keywords_ai"):
            presets = ["ChatGPT prompt", "AI automation", "productivity AI"]
            added = 0
            for kw in presets:
                if kw not in st.session_state.twitter_keywords:
                    st.session_state.twitter_keywords.append(kw)
                    added += 1
            if added > 0:
                st.success(f"✅ 已添加 {added} 个关键词")
                st.rerun()

    with col2:
        if st.button("+ 营销", use_container_width=True, key="preset_keywords_marketing"):
            presets = ["marketing automation", "SEO tips", "content creation AI"]
            added = 0
            for kw in presets:
                if kw not in st.session_state.twitter_keywords:
                    st.session_state.twitter_keywords.append(kw)
                    added += 1
            if added > 0:
                st.success(f"✅ 已添加 {added} 个关键词")
                st.rerun()

    # 显示关键词标签
    if st.session_state.twitter_keywords:
        st.write(f"#### 当前关键词 ({len(st.session_state.twitter_keywords)} 个)")

        # 使用 columns 显示标签，每个标签带删除按钮
        cols_per_row = 3
        keywords = st.session_state.twitter_keywords[:]

        for i in range(0, len(keywords), cols_per_row):
            cols = st.columns(cols_per_row)
            for j in range(cols_per_row):
                idx = i + j
                if idx < len(keywords):
                    with cols[j]:
                        st.markdown(f"**{keywords[idx]}**")
                        if st.button("🗑️", key=f"del_keyword_{idx}", help="删除"):
                            st.session_state.twitter_keywords.pop(idx)
                            st.rerun()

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

    config["TWITTER_KEYWORDS"] = st.session_state.twitter_keywords

    st.markdown("---")

    # 专家列表 - 改进版
    st.subheader("专家列表")

    st.info("💡 **专家配置**：添加你想追踪的Twitter专家账号，系统会自动获取他们最近的推文")

    # 初始化 session state
    if "twitter_experts" not in st.session_state:
        st.session_state.twitter_experts = config.get("TWITTER_EXPERTS", [])

    # 添加新专家的表单
    with st.expander("➕ 添加新专家", expanded=False):
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            new_username = st.text_input("Username @", placeholder="AndrewYNg", help="Twitter用户名（不带@）", key="exp_username")
        with col2:
            new_name = st.text_input("姓名", placeholder="吴恩达", key="exp_name")
        with col3:
            new_category = st.selectbox("分类", ["AI研究", "AI教育", "AI工程", "官方", "营销专家", "技术专家", "其他"], key="exp_category")
        with col4:
            new_priority = st.selectbox("优先级", [1, 2, 3], help="1=高优先级, 2=中, 3=低", index=1, key="exp_priority")

        if st.button("➕ 添加专家", use_container_width=True, key="add_expert"):
            if new_username and new_name:
                st.session_state.twitter_experts.append({
                    "username": new_username.strip(),
                    "name": new_name.strip(),
                    "category": new_category,
                    "priority": new_priority
                })
                st.success(f"✅ 已添加专家: {new_name} (@{new_username})")
                st.rerun()
            else:
                st.error("❌ 请填写完整信息")

    # 显示专家列表
    if st.session_state.twitter_experts:
        st.write(f"#### 当前专家列表 ({len(st.session_state.twitter_experts)} 个)")

        # 按优先级排序
        experts_sorted = sorted(st.session_state.twitter_experts, key=lambda x: x.get("priority", 2))

        for i, expert in enumerate(experts_sorted):
            col1, col2, col3, col4, col5 = st.columns([2, 2, 2, 1, 1])

            with col1:
                st.text(f"@{expert['username']}")

            with col2:
                st.text(expert['name'])

            with col3:
                st.markdown(f"<small>{expert['category']}</small>", unsafe_allow_html=True)

            with col4:
                priority_badge = "🔴 高" if expert['priority'] == 1 else "🟡 中" if expert['priority'] == 2 else "🟢 低"
                st.markdown(f"<small>{priority_badge}</small>", unsafe_allow_html=True)

            with col5:
                if st.button("🗑️", key=f"del_expert_{i}", help="删除"):
                    # 找到原始列表中的索引
                    original_idx = st.session_state.twitter_experts.index(expert)
                    st.session_state.twitter_experts.pop(original_idx)
                    st.rerun()

            st.markdown("---")

        # 统计信息
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("专家总数", len(st.session_state.twitter_experts))
        with col2:
            high_priority = sum(1 for e in st.session_state.twitter_experts if e.get("priority") == 1)
            st.metric("高优先级", high_priority)
        with col3:
            categories = set(e.get("category", "") for e in st.session_state.twitter_experts)
            st.metric("分类数", len(categories))

    else:
        st.info("📝 还没有添加专家，点击上方「添加新专家」开始添加")

    config["TWITTER_EXPERTS"] = st.session_state.twitter_experts

    # RSS 配置
    st.markdown('<div class="section-header">📰 RSS 数据收集</div>', unsafe_allow_html=True)

    st.info("💡 **RSS源**：添加技术媒体和官方博客的RSS订阅，自动获取最新文章")

    # 初始化 session state
    if "rss_sources" not in st.session_state:
        rss_sources = []
        for name, source in config.get("RSS_SOURCES", {}).items():
            rss_sources.append({
                "name": name,
                "url": source["url"],
                "priority": source["priority"],
                "category": source["category"],
                "enabled": source["enabled"]
            })
        st.session_state.rss_sources = rss_sources

    # 添加新RSS源的表单
    with st.expander("➕ 添加新RSS源", expanded=False):
        col1, col2 = st.columns(2)

        with col1:
            new_rss_name = st.text_input("源名称", placeholder="OpenAI Blog", help="RSS源的显示名称", key="rss_name")
            new_rss_url = st.text_input("RSS URL", placeholder="https://openai.com/blog/rss.xml", help="RSS订阅地址", key="rss_url")

        with col2:
            new_rss_priority = st.selectbox("优先级", [1, 2, 3], help="1=高优先级, 2=中, 3=低", index=0, key="rss_priority")
            new_rss_category = st.selectbox("分类", ["AI官方", "AI新闻", "技术趋势", "营销", "工具", "其他"], key="rss_category")
            new_rss_enabled = st.checkbox("启用", value=True, key="rss_enabled")

        col1, col2, col3 = st.columns([1, 1, 2])

        with col1:
            if st.button("➕ 添加RSS源", use_container_width=True, key="add_rss"):
                if new_rss_name and new_rss_url:
                    st.session_state.rss_sources.append({
                        "name": new_rss_name.strip(),
                        "url": new_rss_url.strip(),
                        "priority": new_rss_priority,
                        "category": new_rss_category,
                        "enabled": new_rss_enabled
                    })
                    st.success(f"✅ 已添加RSS源: {new_rss_name}")
                    st.rerun()
                else:
                    st.error("❌ 请填写完整信息")

        with col2:
            # 预设RSS源快捷添加
            st.write("**快速添加热门源**:")
            preset_sources = {
                "OpenAI Blog": "https://openai.com/blog/rss.xml",
                "Google AI Blog": "https://blog.google/technology/ai/rss/",
                "Hacker News": "https://news.ycombinator.com/rss",
                "TechCrunch AI": "https://techcrunch.com/category/artificial-intelligence/feed/"
            }

            for name, url in preset_sources.items():
                if st.button(f"+ {name}", key=f"preset_rss_{name}", use_container_width=True):
                    if not any(s["name"] == name for s in st.session_state.rss_sources):
                        st.session_state.rss_sources.append({
                            "name": name,
                            "url": url,
                            "priority": 1,
                            "category": "AI官方" if "Blog" in name else "AI新闻" if "AI" in name else "技术趋势",
                            "enabled": True
                        })
                        st.success(f"✅ 已添加: {name}")
                        st.rerun()
                    else:
                        st.warning(f"⚠️ {name} 已存在")

    # 显示RSS源列表
    if st.session_state.rss_sources:
        st.write(f"#### 当前RSS源列表 ({len(st.session_state.rss_sources)} 个)")

        # 按优先级和名称排序
        rss_sources_sorted = sorted(st.session_state.rss_sources, key=lambda x: (x.get("priority", 2), x["name"]))

        for i, source in enumerate(rss_sources_sorted):
            col1, col2, col3, col4, col5 = st.columns([2, 3, 1, 1, 1])

            with col1:
                st.markdown(f"**{source['name']}**")

            with col2:
                st.caption(source['url'][:50] + "..." if len(source['url']) > 50 else source['url'])

            with col3:
                priority_badge = "🔴 高" if source['priority'] == 1 else "🟡 中" if source['priority'] == 2 else "🟢 低"
                st.markdown(f"<small>{priority_badge}</small>", unsafe_allow_html=True)

            with col4:
                enabled_badge = "✅ 启用" if source['enabled'] else "❌ 禁用"
                st.markdown(f"<small>{enabled_badge}</small>", unsafe_allow_html=True)

            with col5:
                if st.button("🗑️", key=f"del_rss_{i}", help="删除"):
                    # 找到原始列表中的索引
                    original_idx = st.session_state.rss_sources.index(source)
                    st.session_state.rss_sources.pop(original_idx)
                    st.rerun()

            st.markdown("---")

        # 统计信息
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("RSS源总数", len(st.session_state.rss_sources))
        with col2:
            enabled_count = sum(1 for s in st.session_state.rss_sources if s.get("enabled"))
            st.metric("已启用", enabled_count)
        with col3:
            high_priority = sum(1 for s in st.session_state.rss_sources if s.get("priority") == 1)
            st.metric("高优先级", high_priority)
        with col4:
            categories = set(s.get("category", "") for s in st.session_state.rss_sources)
            st.metric("分类数", len(categories))

    else:
        st.info("📝 还没有添加RSS源，点击上方「添加新RSS源」开始添加")

    # 转换为字典格式保存
    rss_sources_dict = {}
    for source in st.session_state.rss_sources:
        rss_sources_dict[source["name"]] = {
            "url": source["url"],
            "priority": source["priority"],
            "category": source["category"],
            "enabled": source["enabled"]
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

    st.markdown('<div class="info-box">ℹ️ API密钥仅用于本次会话，将保存到环境变量(.env)文件，不会在代码中明文存储</div>', unsafe_allow_html=True)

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

                # 清除 session_state 并重新加载
                if 'config' in st.session_state:
                    del st.session_state.config
                st.rerun()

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

            # 安全改进：导出前必须调用 redact_secrets() 移除敏感信息
            config_safe = redact_secrets(config)
            json_str = json.dumps(config_safe, ensure_ascii=False, indent=2)
            st.download_button(
                label="下载配置文件（已脱敏）",
                data=json_str,
                file_name="config_backup_redacted.json",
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


def show_run_scanner():
    """运行扫描器页面"""
    st.markdown('<div class="main-header">🚀 启动热点搜索工具</div>', unsafe_allow_html=True)

    st.markdown('<div class="info-box">ℹ️ 点击下方按钮运行热点扫描器，扫描结果将自动保存到 Obsidian 灵感池</div>', unsafe_allow_html=True)

    # 显示当前配置摘要
    col1, col2, col3 = st.columns(3)

    try:
        from config import OUTPUT_CONFIG
        obsidian_path = OUTPUT_CONFIG.get("inspiration_pool", "未配置")
        col1.metric("Obsidian路径", obsidian_path[:30] + "..." if len(obsidian_path) > 30 else obsidian_path)
    except:
        col1.metric("Obsidian路径", "配置加载失败")

    # 运行按钮
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        if st.button("🚀 开始扫描", type="primary", use_container_width=True):
            run_scanner()

    # 显示最近的输出文件和报告
    st.markdown("---")

    # 创建标签页
    tab1, tab2 = st.tabs(["📊 扫描报告", "📂 历史文件"])

    with tab1:
        show_latest_report()

    with tab2:
        show_history_files()


def show_latest_report():
    """显示最新扫描报告的可视化"""
    st.subheader("📊 最新扫描报告")

    try:
        from config import OUTPUT_CONFIG
        import glob
        import os
        import re

        inspiration_pool = OUTPUT_CONFIG.get("inspiration_pool", "")

        if not inspiration_pool or not os.path.exists(inspiration_pool):
            st.warning("⚠️ Obsidian路径不存在或未配置")
            return

        # 查找最近的 Markdown 文件
        md_files = glob.glob(os.path.join(inspiration_pool, "hot_topics_*.md"))
        md_files.sort(key=os.path.getmtime, reverse=True)

        if not md_files:
            st.info("💡 还没有扫描结果，运行一次扫描吧！")
            return

        # 读取最新文件
        latest_file = md_files[0]
        file_name = os.path.basename(latest_file)
        file_time = datetime.fromtimestamp(os.path.getmtime(latest_file)).strftime("%Y-%m-%d %H:%M:%S")

        st.success(f"✅ 最新报告: {file_name} (生成于 {file_time})")

        # 读取并解析报告
        with open(latest_file, 'r', encoding='utf-8') as f:
            content = f.read()

        # 提取统计信息
        stats = parse_report_stats(content)

        if stats:
            # 检测是否为分平台版
            is_platform = "twitter_count" in stats or "reddit_count" in stats

            if is_platform:
                # 分平台版：显示各板块数量
                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    st.metric("总文章数", stats.get("total", 0))
                with col2:
                    st.metric("Twitter", stats.get("twitter_count", 0))
                with col3:
                    st.metric("Reddit", stats.get("reddit_count", 0))
                with col4:
                    st.metric("平均分", f"{stats.get('avg_score', 0):.1f}")

                # 第二行：分数统计
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("最高分", stats.get("max_score", 0))
                with col2:
                    st.metric("高推荐(≥80分)", stats.get("high_recommend", 0))
                with col3:
                    st.metric("值得关注(60-79分)", stats.get("worth_attention", 0))
            else:
                # 标准版：显示总分统计
                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    st.metric("总文章数", stats.get("total", 0))
                with col2:
                    st.metric("平均分", f"{stats.get('avg_score', 0):.1f}")
                with col3:
                    st.metric("最高分", stats.get("max_score", 0))
                with col4:
                    st.metric("高推荐(≥80分)", stats.get("high_recommend", 0))

        st.markdown("---")

        # AI报告概况
        st.subheader("🤖 AI选题建议")

        # 添加生成按钮
        col1, col2 = st.columns([3, 1])
        with col1:
            st.info("💡 **AI分析师**将站在公众号运营角度，为你推荐最有价值的选题和创作方向")
        with col2:
            generate_summary = st.button("✨ 获取建议", type="secondary", key="gen_summary")

        # 使用session_state缓存概况
        if "report_summary" not in st.session_state:
            st.session_state.report_summary = None

        if generate_summary or st.session_state.report_summary:
            if not st.session_state.report_summary and generate_summary:
                # 显示加载状态
                with st.spinner("🤖 AI正在分析报告并生成选题建议，请稍候（约10秒）..."):
                    st.session_state.report_summary = generate_report_summary(content, stats)

            # 显示概况
            if st.session_state.report_summary:
                st.markdown('<div class="ai-summary-box">', unsafe_allow_html=True)
                st.markdown(st.session_state.report_summary)
                st.markdown('</div>', unsafe_allow_html=True)

                # 添加重新生成按钮
                if st.button("🔄 重新生成", key="regenerate_summary"):
                    st.session_state.report_summary = None
                    st.rerun()
            else:
                st.error("❌ 生成概况失败，请查看错误信息")

        # 操作按钮
        st.markdown("---")
        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("📂 在资源管理器中打开", use_container_width=True):
                import subprocess
                subprocess.Popen(['explorer', '/select,', latest_file])

        with col2:
            if st.button("🔄 刷新报告", use_container_width=True):
                st.rerun()

    except Exception as e:
        st.error(f"读取报告失败: {str(e)}")
        import traceback
        st.text(traceback.format_exc())


def show_history_files():
    """显示历史文件列表"""
    st.subheader("📂 历史扫描文件")

    try:
        from config import OUTPUT_CONFIG
        import glob
        import os

        inspiration_pool = OUTPUT_CONFIG.get("inspiration_pool", "")

        if not inspiration_pool or not os.path.exists(inspiration_pool):
            st.warning("⚠️ Obsidian路径不存在或未配置")
            return

        # 查找所有 Markdown 文件
        md_files = glob.glob(os.path.join(inspiration_pool, "hot_topics_*.md"))
        md_files.sort(key=os.path.getmtime, reverse=True)

        if not md_files:
            st.info("💡 还没有扫描结果，运行一次扫描吧！")
            return

        st.write(f"共找到 {len(md_files)} 个历史文件")

        # 显示文件列表
        for i, file_path in enumerate(md_files[:10], 1):  # 只显示最近10个
            file_name = os.path.basename(file_path)
            file_time = datetime.fromtimestamp(os.path.getmtime(file_path)).strftime("%Y-%m-%d %H:%M:%S")
            file_size = os.path.getsize(file_path) / 1024  # KB

            col1, col2, col3, col4 = st.columns([3, 2, 2, 1])

            with col1:
                st.text(f"📄 {file_name}")

            with col2:
                st.text(f"🕒 {file_time}")

            with col3:
                st.text(f"📊 {file_size:.1f} KB")

            with col4:
                if st.button("打开", key=f"open_hist_{i}"):
                    import subprocess
                    subprocess.Popen(['explorer', '/select,', file_path])

            st.markdown("---")

    except Exception as e:
        st.error(f"读取历史文件失败: {str(e)}")


def parse_report_stats(content):
    """解析报告统计信息（支持标准版和分平台版）"""
    stats = {}

    import re

    # 检测报告类型
    is_platform_version = "分平台版" in content or "Twitter板块" in content

    if is_platform_version:
        # 分平台版解析
        # 提取总计
        total_match = re.search(r'- 总计:\s*(\d+)', content)
        if total_match:
            stats["total"] = int(total_match.group(1))

        # 提取各板块数量
        reddit_match = re.search(r'- Reddit板块:\s*(\d+)', content)
        if reddit_match:
            stats["reddit_count"] = int(reddit_match.group(1))

        twitter_match = re.search(r'- Twitter板块:\s*(\d+)', content)
        if twitter_match:
            stats["twitter_count"] = int(twitter_match.group(1))

        rss_match = re.search(r'- RSS板块:\s*(\d+)', content)
        if rss_match:
            stats["rss_count"] = int(rss_match.group(1))

        # 提取所有分数并计算统计
        # 匹配格式：**评分**: 快速价值85 | 爆款潜力90 | 权威性75
        # 或：**评分**: 实用性90 | 时效性90 | 相关性90
        score_matches = re.findall(r'\*\*评分\*\*:\s*(.+)', content)

        scores = []
        for match in score_matches:
            # 提取数字
            numbers = re.findall(r'(\d+)', match)
            if numbers:
                # 取第一个数字作为该条目的代表分数
                scores.append(int(numbers[0]))

        if scores:
            stats["avg_score"] = round(sum(scores) / len(scores), 1)
            stats["max_score"] = max(scores)
            stats["high_recommend"] = sum(1 for s in scores if s >= 80)
            stats["worth_attention"] = sum(1 for s in scores if 60 <= s < 80)
    else:
        # 标准版解析
        total_match = re.search(r'- 总计:\s*(\d+)', content)
        if total_match:
            stats["total"] = int(total_match.group(1))

        avg_match = re.search(r'- 平均分:\s*([\d.]+)', content)
        if avg_match:
            stats["avg_score"] = float(avg_match.group(1))

        max_match = re.search(r'- 最高分:\s*([\d.]+)', content)
        if max_match:
            stats["max_score"] = float(max_match.group(1))

        high_rec_match = re.findall(r'### .*?(\d+)分', content)
        if high_rec_match:
            scores_list = [int(s) for s in high_rec_match]
            stats["high_recommend"] = sum(1 for s in scores_list if s >= 80)
            stats["worth_attention"] = sum(1 for s in scores_list if 60 <= s < 80)

    return stats


def parse_platform_section(section_content):
    """解析分平台版的单个section（Twitter或Reddit）"""
    import re
    items = []

    # 使用 split 按条目分割（按 "### 数字." 分割）
    parts = re.split(r'\n###\s*\d+\.\s*', section_content)

    # 跳过第一部分（标题行）
    for part in parts[1:]:
        if not part.strip():
            continue

        # 提取分数 (xxx分)
        score_match = re.search(r'[（\(](\d+\.?\d*)分[）\)]', part)
        score = score_match.group(1) if score_match else "N/A"

        # 提取标题（从开头到第一处 "..." 或分数字段）
        title_part = part.split('\n')[0]
        # 如果第一行太短，可能标题跨行，取前两行
        if len(title_part) < 50 and '\n\n' in part[:200]:
            title_part = part.split('\n\n')[0].replace('\n', ' ').strip()

        # 清理标题（移除分数部分）
        title = re.sub(r'\s*[（\(].*?分[）\)].*$', '', title_part).strip()

        # 提取来源
        source_match = re.search(r'\*\*来源\*\*:\s*(.+?)(?:\n|\*\*)', part)
        source = source_match.group(1).strip() if source_match else "N/A"
        # 清理多余的@符号
        source = re.sub(r'^@+', '@', source) if source.startswith('@') else source

        # 提取理由
        reason_match = re.search(r'\*\*理由\*\*:\s*(.+?)(?:\n\n\*\*|\n\*\*|\Z)', part, re.DOTALL)
        reason = reason_match.group(1).strip() if reason_match else ""
        # 清理换行符
        reason = re.sub(r'\s+', ' ', reason)

        # 提取链接
        link_match = re.search(r'\*\*链接\*\*:\s*(.+?)(?:\n|$)', part)
        link = link_match.group(1).strip() if link_match else "N/A"

        # 提取内容
        content_match = re.search(r'\*\*内容\*\*:\s*(.+?)(?=\n\n---|\n\n###|\Z)', part, re.DOTALL)
        if content_match:
            content_text = content_match.group(1).strip()[:200] + "..."
        else:
            content_text = ""

        items.append({
            "title": title,
            "score": score,
            "source": source,
            "reason": reason,
            "link": link,
            "content": content_text
        })

    return items


def generate_report_summary(content, stats):
    """使用GLM-4生成报告概况"""
    import requests

    try:
        # 从config加载GLM-4配置
        from config import GLM4_CONFIG

        api_key = GLM4_CONFIG.get("api_key", "")
        if not api_key:
            return "⚠️ 未配置GLM-4 API密钥，无法生成AI概况"

        # 提取前几条内容作为参考
        items = parse_high_recommend_content(content)
        items_sample = items[:10] if len(items) > 10 else items  # 增加到10条，让AI有更多选择

        # 构建样本摘要（包含完整标题和链接）
        sample_text = ""
        for i, item in enumerate(items_sample, 1):
            title = item.get('title', 'N/A')
            score = item.get('score', 'N/A')
            source = item.get('source', 'N/A')
            link = item.get('link', 'N/A')
            reason = item.get('reason', 'N/A')[:100] if item.get('reason') else ''

            sample_text += f"\n{i}. 【{score}分】{title}\n   来源: {source}\n   链接: {link}\n   理由: {reason}...\n"

        # 构建prompt
        prompt = f"""你是一个经验丰富的公众号内容策划专家，专注于为营销人和内容创作者挖掘有价值的选题。

现在是2026年1月1日，你刚刚收到了一份最新的海外热点扫描报告。请站在**公众号运营者**的角度，分析这份报告的价值。

## 报告统计数据：
- 总文章数: {stats.get('total', 0)} 条
- Twitter爆款: {stats.get('twitter_count', 0)} 条
- Reddit深度教程: {stats.get('reddit_count', 0)} 条
- 平均分: {stats.get('avg_score', 0):.1f}
- 最高分: {stats.get('max_score', 0)}
- 高推荐(≥80分): {stats.get('high_recommend', 0)} 条

## 高分内容样本：
{sample_text}

## 你的目标读者画像：
- **主要人群**：营销人、内容创作者、打工人
- **核心需求**：实用性优先、喜欢实操教程、避免纯资讯
- **偏好内容**：工具推荐、工作流优化、AI应用技巧、效率提升

请生成一份500-800字的**选题建议报告**，重点回答：

1. **🎯 本期最值得写的5个选题**
   - 从报告中选出5个最适合公众号的选题
   - 每个选题必须包含：原始链接（便于查看详情）
   - 说明为什么值得写（结合读者需求）
   - 给出写作角度建议（如何转化成公众号内容）
   - 格式示例：
     ```
     1. 选题标题
     🔗 原文链接: https://...
     ✅ 推荐理由: （为什么适合你的读者）
     💡 写作角度: （如何转化，比如：深度解读、实战教程、案例分析等）
     ```

2. **🔥 本期热点趋势**
   - 当前最火的话题是什么
   - 营销人/创作者最关心的痛点
   - 有哪些新兴机会值得关注

3. **💡 内容创作建议**
   - Twitter vs Reddit，哪个平台的内容更适合你的读者
   - 如何将Twitter热点转化为深度内容
   - 如何将Reddit教程转化为实战指南

4. **⚠️ 避坑指南**
   - 哪些话题虽然热但不适合你的读者
   - 哪类内容容易踩坑

要求：
- 直接给出建议，不要泛泛而谈
- 每个建议都要有针对性、可操作
- 多用emoji，让内容更生动
- 语气要像资深运营者在给建议

请直接输出建议，不要开场白。"""

        # 调用GLM-4 API
        url = f"{GLM4_CONFIG.get('base_url', 'https://open.bigmodel.cn/api/paas/v4/')}chat/completions"

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "model": GLM4_CONFIG.get("model", "glm-4-flash"),
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 1500  # 增加到1500，因为要输出5个选题的详细信息
        }

        response = requests.post(
            url,
            headers=headers,
            json=data,
            timeout=GLM4_CONFIG.get("timeout", 30)
        )

        if response.status_code == 200:
            result = response.json()
            summary = result["choices"][0]["message"]["content"].strip()
            return summary
        else:
            return f"⚠️ API调用失败: {response.status_code} - {response.text}"

    except Exception as e:
        return f"⚠️ 生成概况时出错: {str(e)}"


def parse_high_recommend_content(content):
    """解析高推荐内容（支持标准版和分平台版）"""
    items = []

    import re

    # 检测报告类型
    is_platform_version = "分平台版" in content or "Twitter板块" in content

    if is_platform_version:
        # 分平台版：提取所有条目
        # 策略：找到每个板块的标题，然后提取到下一个板块标题之间的内容

        # 查找所有二级标题位置
        section_headers = []
        for match in re.finditer(r'^##\s+', content, re.MULTILINE):
            title = content[match.start():match.start()+100].split('\n')[0]
            section_headers.append({
                'pos': match.start(),
                'title': title
            })

        # 找到Twitter和Reddit部分的位置范围
        for i, header in enumerate(section_headers):
            if 'Twitter' in header['title']:
                # 找到下一个section的位置
                next_pos = section_headers[i+1]['pos'] if i+1 < len(section_headers) else len(content)
                section_content = content[header['pos']:next_pos]

                # 解析这个section中的条目
                items.extend(parse_platform_section(section_content))

            elif 'Reddit' in header['title'] and '深度教程' in header['title']:
                # 找到下一个section的位置
                next_pos = section_headers[i+1]['pos'] if i+1 < len(section_headers) else len(content)
                section_content = content[header['pos']:next_pos]

                # 解析这个section中的条目
                items.extend(parse_platform_section(section_content))
    else:
        # 标准版：查找高推荐部分
        high_rec_section = re.search(r'## 🎯 高推荐内容.*?(?=##|---|\Z)', content, re.DOTALL)

        if high_rec_section:
            section_content = high_rec_section.group(0)

            # 提取每个条目
            entries = re.findall(r'### (.+?)\((\d+)分\).*?来源: (.+?)\n.*?理由: (.+?)\n.*?链接: (.+?)\n.*?内容摘要.*?\n(.+?)?---', section_content, re.DOTALL)

            for entry in entries:
                title = entry[0].strip()
                score = entry[1].strip()
                source = entry[2].strip().replace('**', '')
                reason = entry[3].strip().replace('**', '')
                url = entry[4].strip()
                content_text = entry[5].strip() if len(entry) > 5 else ""

                items.append({
                    "title": title,
                    "score": score,
                    "source": source,
                    "reason": reason,
                    "url": url,
                    "content": content_text[:500] if content_text else ""
                })

    return items


def parse_worth_attention_content(content):
    """解析值得关注内容"""
    items = []

    import re

    # 查找值得关注部分
    worth_section = re.search(r'## ⭐ 值得关注.*?(?=##|---|\Z)', content, re.DOTALL)

    if worth_section:
        section_content = worth_section.group(0)

        # 提取每个条目（简化版）
        entries = re.findall(r'### (.+?)\((\d+)分\)', section_content)

        for entry in entries[:5]:  # 只取前5个
            title = entry[0].strip()
            score = entry[1].strip()

            items.append({
                "title": title,
                "score": score
            })

    return items


def run_scanner():
    """执行扫描器"""
    # 获取项目目录
    project_dir = os.path.dirname(os.path.abspath(__file__))

    # 使用分平台版扫描脚本
    script_file = "scanner_final_v2.py"

    script_path = os.path.join(project_dir, script_file)

    # 检查脚本是否存在
    if not os.path.exists(script_path):
        st.error(f"❌ 脚本文件不存在: {script_file}")
        return

    # 创建进度容器
    progress_container = st.container()

    with progress_container:
        st.info(f"🔄 正在运行 {script_file}，请稍候...")
        st.text("这可能需要 2-5 分钟，取决于数据量和网络速度")

        progress_bar = st.progress(0)
        status_text = st.empty()

    try:
        # 运行脚本
        import sys

        # 使用 Python 运行脚本
        python_exe = sys.executable
        process = subprocess.Popen(
            [python_exe, script_path],
            cwd=project_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            bufsize=1
        )

        # 实时显示输出
        output_lines = []
        progress_bar.progress(10)
        status_text.text("正在获取数据...")

        for line in iter(process.stdout.readline, ''):
            if line:
                output_lines.append(line.strip())
                # 更新进度
                if "获取" in line:
                    progress_bar.progress(30)
                    status_text.text("数据获取中...")
                elif "评分" in line:
                    progress_bar.progress(50)
                    status_text.text("GLM-4 评分中...")
                elif "保存" in line:
                    progress_bar.progress(80)
                    status_text.text("保存结果中...")

        process.wait()
        progress_bar.progress(100)

        # 显示结果
        progress_container.empty()

        if process.returncode == 0:
            st.success("✅ 扫描完成！")
            st.balloons()

            # 提取关键信息
            output_text = '\n'.join(output_lines)

            # 尝试提取保存的文件路径
            for line in output_lines:
                if "Markdown报告:" in line or "已保存:" in line:
                    st.info(f"📄 {line.strip()}")

            # 显示完整输出（可折叠）
            with st.expander("📋 查看完整运行日志"):
                st.text_area("运行日志", '\n'.join(output_lines), height=300)

        else:
            st.error(f"❌ 扫描失败，返回码: {process.returncode}")
            with st.expander("查看错误信息"):
                st.text_area("错误日志", '\n'.join(output_lines), height=300)

    except Exception as e:
        progress_container.empty()
        st.error(f"❌ 运行出错: {str(e)}")
        import traceback
        st.text(traceback.format_exc())


def show_feedback_page():
    """手动评分反馈页面"""
    st.markdown('<div class="section-header">📝 手动评分反馈</div>', unsafe_allow_html=True)

    st.markdown("""
    <div class="info-box">
    💡 <b>功能说明</b>：对生成的报告进行手动评分，帮助系统学习你的偏好，提升内容质量。
    <br>
    • 评分会保存到 <code>data/feedback/user_feedback.jsonl</code>
    • 系统会根据你的反馈调整评分策略
    • 支持批量评分多条内容
    </div>
    """, unsafe_allow_html=True)

    # 初始化反馈目录
    feedback_dir = os.path.join(os.path.dirname(__file__), "data", "feedback")
    os.makedirs(feedback_dir, exist_ok=True)
    feedback_file = os.path.join(feedback_dir, "user_feedback.jsonl")

    # Tab 1: 评分最新报告
    tab1, tab2, tab3 = st.tabs(["📄 评分报告", "📊 反馈统计", "📜 反馈历史"])

    with tab1:
        st.subheader("选择要评分的报告")

        # 查找报告文件
        obsidian_vault = os.path.join(os.path.expanduser("~"), "Documents", "IssacWong")
        inspiration_pool = os.path.join(obsidian_vault, "公众号", "00灵感池")

        import glob
        pattern = os.path.join(inspiration_pool, "hot_topics_platform_*.md")
        report_files = glob.glob(pattern)

        if not report_files:
            st.warning("⚠️ 未找到报告文件，请先运行热点搜索工具")
        else:
            # 按时间排序
            report_files.sort(reverse=True)

            # 文件选择
            file_options = [os.path.basename(f) for f in report_files]
            selected_file = st.selectbox("选择报告文件", file_options)

            if selected_file:
                file_path = os.path.join(inspiration_pool, selected_file)

                # 读取并解析报告内容
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                # 解析报告内容（提取每条内容的信息）
                items = parse_report_content(content)

                if items:
                    st.info(f"📄 报告包含 {len(items)} 条内容")

                    # 批量评分界面
                    st.markdown("---")
                    st.subheader("阅读并评分")

                    # 选择要评分的数量
                    num_to_rate = st.slider("本次评分数量", 1, len(items), len(items))

                    # 为每条内容创建评分界面
                    for i, item in enumerate(items[:num_to_rate], 1):
                        # 使用expander展示内容
                        with st.expander(f"{i}. 【{item.get('score', 'N/A')}分】{item.get('title', '')[:80]}...", expanded=True):
                            # 显示内容详情
                            col1, col2 = st.columns([3, 1])

                            with col1:
                                # 来源信息
                                st.markdown(f"**来源**: {item.get('source', 'N/A')}")
                                st.markdown(f"**链接**: [{item.get('url', '')}]({item.get('url', '')})")

                                # 评分详情
                                if item.get('scores'):
                                    scores = item['scores']
                                    score_text = " | ".join([f"{k}:{v}" for k, v in scores.items()])
                                    st.markdown(f"**评分详情**: {score_text}")

                                # 评分理由
                                if item.get('reason'):
                                    st.markdown(f"**评分理由**: {item['reason']}")

                                # 内容摘要
                                st.markdown("---")
                                st.markdown("**内容摘要**:")
                                st.markdown(item.get('content', ''))

                            with col2:
                                st.markdown("### 你的评分")
                                # 评分滑块
                                rating = st.slider(
                                    "⭐ 评分",
                                    1, 5, 3,
                                    key=f"rating_{i}",
                                    help="1=很差, 2=较差, 3=一般, 4=较好, 5=很好"
                                )

                                # 标签选择
                                tags = st.multiselect(
                                    "🏷️ 标签",
                                    ["✅ 有用", "😴 无聊", "📢 广告", "🔁 重复", "❌ 不相关",
                                     "⭐ 质量高", "🌐 翻译差", "📏 太长", "💡 有启发"],
                                    key=f"tags_{i}"
                                )

                                # 备注
                                notes = st.text_area(
                                    "📝 备注",
                                    key=f"notes_{i}",
                                    max_chars=200,
                                    height=80,
                                    help="记录你对这条内容的具体意见"
                                )

                                # 临时保存到session_state
                                st.session_state[f"item_{i}"] = {
                                    "url": item.get('url', ''),
                                    "title": item.get('title', ''),
                                    "source": item.get('source', ''),
                                    "score": item.get('score', 0),
                                }

                        st.markdown("---")

                    # 提交按钮
                    st.markdown("---")
                    if st.button("💾 提交所有评分", type="primary"):
                        # 保存所有评分
                        import json
                        from datetime import datetime

                        feedback_list = []
                        for i in range(1, num_to_rate + 1):
                            rating = st.session_state.get(f"rating_{i}", 3)
                            tags = st.session_state.get(f"tags_{i}", [])
                            notes = st.session_state.get(f"notes_{i}", "")
                            item_info = st.session_state.get(f"item_{i}", {})

                            feedback = {
                                "timestamp": datetime.now().isoformat(),
                                "report_file": selected_file,
                                "item": {
                                    "url": item_info.get('url', ''),
                                    "title": item_info.get('title', ''),
                                    "source": item_info.get('source', ''),
                                    "ai_score": item_info.get('score', 0),
                                },
                                "user_rating": rating,
                                "tags": tags,
                                "notes": notes
                            }
                            feedback_list.append(feedback)

                        # 追加到文件
                        with open(feedback_file, 'a', encoding='utf-8') as f:
                            for feedback in feedback_list:
                                f.write(json.dumps(feedback, ensure_ascii=False) + '\n')

                        st.success(f"✅ 成功保存 {len(feedback_list)} 条反馈！")
                        st.balloons()

                        # 显示保存的摘要
                        with st.expander("📋 查看本次评分摘要"):
                            for feedback in feedback_list:
                                st.markdown(f"⭐{feedback['user_rating']} {feedback['item']['title'][:50]}...")

                else:
                    st.warning("⚠️ 报告解析失败或无内容")

    with tab2:
        st.subheader("反馈统计分析")

        # 读取所有反馈
        if os.path.exists(feedback_file):
            feedback_data = []
            with open(feedback_file, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        feedback_data.append(json.loads(line.strip()))
                    except:
                        continue

            if feedback_data:
                # 统计数据
                total = len(feedback_data)
                avg_rating = sum(f["user_rating"] for f in feedback_data) / total

                # 基本统计
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("总反馈数", total)
                with col2:
                    st.metric("平均评分", f"{avg_rating:.2f}")
                with col3:
                    high_quality = sum(1 for f in feedback_data if f["user_rating"] >= 4)
                    st.metric("高质量占比", f"{high_quality/total*100:.1f}%")

                # 评分分布
                st.subheader("评分分布")
                rating_dist = {i: 0 for i in range(1, 6)}
                for f in feedback_data:
                    rating_dist[f["user_rating"]] += 1

                import pandas as pd
                df_rating = pd.DataFrame({
                    "星级": [f"{i}⭐" for i in range(1, 6)],
                    "数量": [rating_dist[i] for i in range(1, 6)]
                })
                st.bar_chart(df_rating.set_index("星级"))

                # 标签统计
                st.subheader("标签统计")
                tag_counts = {}
                for f in feedback_data:
                    for tag in f.get("tags", []):
                        tag_counts[tag] = tag_counts.get(tag, 0) + 1

                if tag_counts:
                    df_tags = pd.DataFrame(
                        sorted(tag_counts.items(), key=lambda x: -x[1]),
                        columns=["标签", "数量"]
                    ).head(10)
                    st.dataframe(df_tags, use_container_width=True)

            else:
                st.info("📭 暂无反馈数据，请先进行评分")
        else:
            st.info("📭 暂无反馈数据，请先进行评分")

    with tab3:
        st.subheader("反馈历史记录")

        if os.path.exists(feedback_file):
            # 读取最新20条反馈
            feedback_list = []
            with open(feedback_file, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        feedback_list.append(json.loads(line.strip()))
                    except:
                        continue

            if feedback_list:
                # 显示最新20条
                recent_feedback = list(reversed(feedback_list))[:20]

                for i, feedback in enumerate(recent_feedback, 1):
                    with st.expander(f"{i}. ⭐{feedback['user_rating']} - {feedback['item']['url'][:60]}..."):
                        st.write(f"**时间**: {feedback['timestamp']}")
                        st.write(f"**报告**: {feedback.get('report_file', 'N/A')}")
                        st.write(f"**标签**: {', '.join(feedback.get('tags', []))}")
                        if feedback.get('notes'):
                            st.write(f"**备注**: {feedback['notes']}")
            else:
                st.info("📭 暂无反馈数据")
        else:
            st.info("📭 暂无反馈数据")


def parse_report_content(content: str) -> list:
    """
    解析报告Markdown内容，提取每条内容的详细信息

    Args:
        content: 报告的Markdown文本

    Returns:
        内容列表，每个元素包含: title, content, url, source, score, scores, reason
    """
    import re

    items = []

    # 按条目分割（使用 ### 作为分隔符）
    sections = content.split('### ')[1:]  # 跳过第一个空部分

    for section in sections:
        try:
            lines = section.strip().split('\n')

            # 第一行：标题和分数（可能跨行）
            title_lines = []
            score_match = None
            line_index = 0

            # 收集标题行（直到找到（XX分））
            for i, line in enumerate(lines):
                if '（' in line and '分）' in line:
                    # 提取分数
                    score_match = re.search(r'（(.+?)分）', line)
                    title_lines.append(line[:line.rfind('（')].strip())
                    line_index = i + 1
                    break
                else:
                    title_lines.append(line.strip())

            title = ' '.join(title_lines).strip()
            score = score_match.group(1) if score_match else 'N/A'

            # 提取其他信息
            source = ""
            scores = {}
            reason = ""
            url = ""
            content_text = ""

            # 解析剩余行
            in_content = False
            content_lines = []

            for i in range(line_index, len(lines)):
                line = lines[i].strip()

                if '**来源**:' in line:
                    source = line.replace('**来源**:', '').strip()
                elif '**评分**:' in line:
                    score_text = line.replace('**评分**:', '').strip()
                    # 解析评分详情
                    for part in score_text.split('|'):
                        if ':' in part:
                            key, value = part.split(':')
                            scores[key.strip()] = value.strip()
                elif '**理由**:' in line:
                    reason = line.replace('**理由**:', '').strip()
                elif '**链接**:' in line:
                    url = line.replace('**链接**:', '').strip()
                elif '**内容**:' in line or '**内容摘要（中文翻译）**:' in line or '**内容（中文翻译）**:' in line:
                    in_content = True
                elif in_content:
                    if line == '---':
                        break
                    if line:  # 跳过空行
                        content_lines.append(line)

            content_text = '\n'.join(content_lines).strip()

            # 只保存有URL的内容
            if url and title:
                items.append({
                    'title': title,
                    'score': score,
                    'source': source,
                    'url': url,
                    'content': content_text,
                    'scores': scores,
                    'reason': reason
                })

        except Exception as e:
            # 解析失败，跳过这条
            print(f"解析失败: {e}")
            continue

    return items


if __name__ == "__main__":
    main()

