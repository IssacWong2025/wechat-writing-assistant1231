# 公众号自动写作助手 - 配置文件模板
# 使用方法：复制此文件为 config.py，然后填入你的真实密钥

import os

# =============================================================================
# GLM-4 API 配置
# =============================================================================
GLM4_CONFIG = {
    "api_key": "你的GLM-4-API密钥",  # 从 https://open.bigmodel.cn/ 获取
    "base_url": "https://open.bigmodel.cn/api/paas/v4/",
    "model": "glm-4-flash",  # 成本：¥1/百万tokens
    "timeout": 30
}

# =============================================================================
# Reddit 数据源配置
# =============================================================================
REDDIT_CONFIG = {
    "enabled": True,
    "base_url": "https://old.reddit.com",
    "subreddits": [
        # AI模型讨论 (5个)
        "LocalLLaMA",
        "ChatGPT",
        "artificial",
        "MachineLearning",
        "deeplearning",

        # 提示词工程 (4个)
        "ChatGPTPromptGenius",
        "PromptEngineering",
        "Midjourney",
        "StableDiffusion",

        # 生产力工具 (3个)
        "Productivity",
        "tools",
        "UsefulTools",

        # 营销与自动化 (5个)
        "Marketing",
        "digital_marketing",
        "SEO",
        "socialmedia",

        # 编程与技术 (4个)
        "learnprogramming",
        "webdev",
        "Python",
        "Javascript",

        # 创业与效率 (4个)
        "Entrepreneur",
        "startups",
        "getdisciplined",
        "nomoneyleftbehind"
    ],
    "time_filter": "hot",
    "limit": 10,
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    # 代理设置（如果需要）
    "use_proxy": True,
    "proxies": {
        "http": "http://127.0.0.1:7897",
        "https": "http://127.0.0.1:7897"
    }
}

# =============================================================================
# Twitter 数据源配置（混合模式：关键词+专家）
# =============================================================================
XAI_CONFIG = {
    "enabled": True,
    "api_key": "你的xAI-API密钥",  # 从 https://console.x.ai/ 获取
    "model": "grok-4-1-fast-reasoning",
    "base_url": "https://api.x.ai/v1/responses"
}

TWITTER_KEYWORDS = [
    # AI工具相关
    "ChatGPT prompt",
    "AI automation",
    "productivity AI",

    # 营销相关
    "marketing automation",
    "SEO tips",
    "content creation AI",

    # 工作流相关
    "workflow automation",
    "productivity hack",
    "AI tool",
]

TWITTER_EXPERTS = [
    # AI研究/教育类（高优先级）
    {"username": "AndrewYNg", "name": "吴恩达", "category": "AI教育", "priority": 1},
    {"username": "karpathy", "name": "Andrej Karpathy", "category": "AI工程", "priority": 1},
    {"username": "ylecun", "name": "Yann LeCun", "category": "AI研究", "priority": 1},

    # 官方账号
    {"username": "OpenAI", "name": "OpenAI官方", "category": "官方", "priority": 2},
    {"username": "AnthropicAI", "name": "Anthropic官方", "category": "官方", "priority": 2},
    {"username": "GoogleAI", "name": "Google AI官方", "category": "官方", "priority": 2},
]

TWITTER_HYBRID_CONFIG = {
    "strategy": "hybrid",  # hybrid / keywords_only / experts_only

    # 分配比例
    "allocation": {
        "keywords_ratio": 0.6,  # 60%来自关键词搜索
        "experts_ratio": 0.4,   # 40%来自专家追踪
    },

    # 筛选标准
    "filters": {
        "hours_ago": 72,         # Twitter: 3天内
        "min_likes": 50,         # 点赞≥50
        "min_retweets": 10,      # 转发≥10
        "min_followers": 1000,   # 粉丝≥1000
        "max_results_per_source": 15,
        "exclude_keywords": ["crypto", "giveaway", "bet"],
    },

    # 评分阈值
    "scoring": {
        "min_score": 55,         # Twitter评分阈值
        "max_items": 10,
    },

    # 评分权重（Twitter专属）
    "weights": {
        "quick_value": 0.35,     # 快速价值
        "viral_potential": 0.25,  # 爆款潜力
        "authority": 0.20,       # 权威性
        "engagement": 0.20,      # 互动质量
    }
}

# =============================================================================
# Reddit/RSS配置
# =============================================================================
REDDIT_RSS_CONFIG = {
    # 筛选标准
    "filters": {
        "hours_ago": 24,         # Reddit/RSS: 1天内
        "min_score": 10,         # Reddit upvote≥10
        "min_comments": 3,
    },

    # 评分阈值
    "scoring": {
        "min_score": 60,         # Reddit/RSS评分阈值
        "max_items": 15,
    },

    # 评分权重（Reddit/RSS标准）
    "weights": {
        "practicality": 0.40,    # 实用性
        "timeliness": 0.20,      # 时效性
        "relevance": 0.30,       # 相关性
        "popularity": 0.10       # 热度
    }
}

# =============================================================================
# RSS 数据源配置
# =============================================================================
RSS_SOURCES = {
    # 官方博客
    "OpenAI Blog": {
        "url": "https://openai.com/blog/rss.xml",
        "priority": 1,
        "category": "AI官方",
        "enabled": True
    },
    "Google AI Blog": {
        "url": "https://blog.google/technology/ai/rss/",
        "priority": 1,
        "category": "AI官方",
        "enabled": True
    },

    # 技术媒体
    "TechCrunch AI": {
        "url": "https://techcrunch.com/category/artificial-intelligence/feed/",
        "priority": 2,
        "category": "AI新闻",
        "enabled": True
    },
    "Hacker News": {
        "url": "https://news.ycombinator.com/rss",
        "priority": 1,
        "category": "技术趋势",
        "enabled": True
    },
}

# =============================================================================
# 通用配置
# =============================================================================
READER_PROFILE = """
目标读者：营销人、内容创作者、打工人
核心需求：
1. 实用性优先：需要能立即使用的工具和技巧
2. 实操教程：喜欢"如何使用"、"提示词"等内容
3. 避免纯资讯：不感兴趣融资、收购等资讯
"""

# Obsidian配置
OBSIDIAN_VAULT = os.path.join(os.path.expanduser("~"), "Documents", "IssacWong")

OUTPUT_CONFIG = {
    "inspiration_pool": os.path.join(OBSIDIAN_VAULT, "公众号", "00灵感池"),
    "drafts": os.path.join(OBSIDIAN_VAULT, "公众号", "01草稿"),
    "published": os.path.join(OBSIDIAN_VAULT, "公众号", "02已发布")
}

BACKUP_DIR = os.path.join(os.path.dirname(__file__), "data")
LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")
