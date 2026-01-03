# 配置契约：如何读取和使用配置

## 核心原则

### 1. 单一数据源
所有可变参数必须从 `config.py` 读取，禁止在以下位置硬编码：
- ❌ SKILL.md
- ❌ commands/*.md
- ❌ 脚本内部默认值（除非有明确 fallback）

### 2. 配置修改方式
唯一正确的配置修改方式：
```bash
streamlit run config_tool.py
```

禁止：
- ❌ 直接编辑 `config.py`（除非你是开发者）
- ❌ 在 SKILL 或 commands 中覆盖配置值
- ❌ 使用环境变量覆盖配置项（API keys 除外）

### 3. 热更新机制
配置保存后立即生效，无需重启：
- Commands 每次运行时重新 `import config`
- Skills 不缓存配置值
- 脚本使用运行时配置

## 配置项详解

### API 密钥配置

#### GLM4_API_KEY（必需）
```python
# 读取方式
GLM4_CONFIG = {
    "api_key": os.getenv("GLM4_API_KEY", ""),  # 从环境变量读取
    "base_url": 'https://open.bigmodel.cn/api/paas/v4/',
    "model": 'glm-4-flash',
    "timeout": 30
}
```

**用途**:
- Reddit/RSS 内容评分
- Twitter 内容评分
- 内容翻译
- 写作辅助（未来）

**设置方式**:
```bash
# .env 文件
GLM4_API_KEY=your_key_here
```

**Fallback**: 空字符串（会报错）

#### XAI_API_KEY（可选）
```python
XAI_CONFIG = {
    "enabled": True,
    "api_key": os.getenv("XAI_API_KEY", ""),
    "model": 'grok-4-1-fast-reasoning',
    "base_url": 'https://api.x.ai/v1/responses'
}
```

**用途**:
- Twitter 搜索（x.ai Grok API）

**设置方式**:
```bash
# .env 文件
XAI_API_KEY=your_key_here
```

**Fallback**: 空字符串（Twitter 扫描会跳过）

### Reddit 配置

```python
REDDIT_CONFIG = {
    "enabled": True,                      # 是否启用 Reddit
    "base_url": 'https://old.reddit.com',
    "subreddits": [                       # 订阅的 subreddit
        'ChatGPTPromptGenius',
        'PromptEngineering',
        'Productivity'
    ],
    "time_filter": 'hot',                 # hot/new/top
    "limit": 10,                          # 每个 subreddit 获取数量
    "user_agent": 'Mozilla/5.0...',
    "use_proxy": True,                    # 是否使用代理
    "proxies": {
        "http": 'http://127.0.0.1:1080',
        "https": 'http://127.0.0.1:1080'
    }
}
```

**可修改项**（通过 GUI）:
- `enabled`: 是否启用 Reddit
- `subreddits`: 订阅列表（添加/删除）
- `time_filter`: 热度筛选方式
- `limit`: 获取数量
- `use_proxy`: 是否使用代理（墙内必需）

**不可修改项**（硬编码）:
- `base_url`, `user_agent`

**Fallback**:
- `enabled=False`: 跳过 Reddit 扫描

### Twitter 配置

```python
# 关键词搜索
TWITTER_KEYWORDS = [
    'nano banana',
    'ChatGPT prompt',
    'AI automation',
    'productivity AI'
]

# 专家追踪
TWITTER_EXPERTS = [
    {'category': 'AI工程', 'name': '宝玉', 'priority': 1, 'username': 'dotey'},
    {'category': 'AI研究', 'name': 'Orange AI', 'priority': 2, 'username': 'oran_ge'},
    {'category': '营销专家', 'name': '肖师傅', 'priority': 2, 'username': 'xiaojietongxue'},
    {'category': 'AI研究', 'name': 'dontbesilent', 'priority': 1, 'username': 'dontbesilent12'},
    {'category': 'AI研究', 'name': 'guizang.ai', 'priority': 1, 'username': 'op418'}
]

# 混合模式配置
TWITTER_HYBRID_CONFIG = {
    "strategy": 'hybrid',                 # hybrid/keywords/experts
    "allocation": {
        "keywords_ratio": 0.5,            # 关键词搜索占比
        "experts_ratio": 0.5              # 专家追踪占比
    },
    "filters": {
        "hours_ago": 90,                  # 时间范围
        "min_likes": 20,                  # 最低点赞
        "min_retweets": 10,               # 最低转发
        "min_followers": 1000,            # 最低粉丝数
        "max_results_per_source": 15,     # 每个源最大结果数
        "exclude_keywords": []            # 排除关键词
    },
    "scoring": {
        "min_score": 55,                  # 最低分数
        "max_items": 10                   # 最大选题数
    },
    "weights": {
        "quick_value": 0.35,              # 快速价值权重
        "viral_potential": 0.25,          # 爆款潜力权重
        "authority": 0.2,                 # 权威性权重
        "engagement": 0.2                 # 互动质量权重
    }
}
```

**可修改项**（通过 GUI）:
- `TWITTER_KEYWORDS`: 添加/删除关键词
- `TWITTER_EXPERTS`: 添加/删除专家
- `filters`: 过滤阈值
- `scoring`: 评分阈值
- `weights`: 评分权重

**Fallback**:
- `enabled=False`: 跳过 Twitter 扫描

### RSS 配置

```python
RSS_SOURCES = {
    "TechCrunch AI": {
        "url": "https://techcrunch.com/category/artificial-intelligence/feed/",
        "priority": 1,
        "category": "Tech",
        "enabled": True
    },
    "VentureBeat AI": {
        "url": "https://venturebeat.com/ai/feed/",
        "priority": 2,
        "category": "Tech",
        "enabled": True
    }
}
```

**可修改项**（通过 GUI）:
- 添加/删除 RSS 源
- 修改 priority（影响排序）
- 启用/禁用某个源

**Fallback**: 空字典（跳过 RSS 扫描）

### 公众号定位配置

```python
READER_PROFILE = '''
## 公众号定位：奥特曼AI营销实验室

### 目标读者
- **主要人群**: 市场/内容/运营从业者（非程序员为主）
...
'''
```

**可修改项**（通过 GUI）:
- 完整内容可编辑

**影响范围**:
- LLM 评分标准（"相关性"维度）
- Twitter "账号匹配度"评分
- 写作风格（未来）

**Fallback**:
```python
READER_PROFILE = "面向市场/运营/内容从业者的AI营销工作流"
```

### 硬过滤配置

```python
CONTENT_FILTER_CONFIG = {
    # 自推/广告关键词
    "promo_keywords": [
        "i built", "i created", "i launched",
        "looking for feedback", "sign up", "join now"
    ],
    # 不相关主题关键词
    "off_topic_keywords": [
        "tesla fsd", "cryptocurrency", "gaming pc"
    ],
    # 带货/割韭菜关键词
    "earn_money_keywords": [
        "earn in usd", "make money online", "passive income"
    ],
    # 域名白名单（优先信任）
    "domain_whitelist": [
        "github.com", "arxiv.org", "huggingface.co"
    ],
    # 域名灰名单（可能广告）
    "domain_greylist": [
        "medium.com", "substack.com", "dev.to"
    ],
    # 短内容阈值（Reddit）
    "min_content_length": 150,
    # Twitter语义去重相似度阈值
    "twitter_similarity_threshold": 0.9,
}
```

**可修改项**（通过 GUI）:
- 所有关键词列表（添加/删除）
- 阈值（`min_content_length`, `twitter_similarity_threshold`）

**影响范围**:
- `/scan` 的硬过滤阶段
- 过滤统计（`/curate`）

### Reddit/RSS 评分配置

```python
REDDIT_RSS_CONFIG = {
    "filters": {
        "hours_ago": 24,
        "min_score": 10,
        "min_comments": 3
    },
    "scoring": {
        "min_score": 60,                   # 最低分数
        "max_items": 15                    # 最大选题数
    },
    "weights": {
        "practicality": 0.4,               # 实用性
        "timeliness": 0.2,                 # 时效性
        "relevance": 0.3,                  # 相关性
        "popularity": 0.1                  # 热度
    }
}
```

**可修改项**（通过 GUI）:
- 所有 filters 和 weights

### 通用配置

```python
# 输出路径
OUTPUT_CONFIG = {
    "inspiration_pool": "~/Documents/IssacWong/公众号/00灵感池",
    "drafts": "~/Documents/IssacWong/公众号/01草稿",
    "published": "~/Documents/IssacWong/公众号/02已发布"
}

# 备份和日志
BACKUP_DIR = "./data"
LOG_DIR = "./logs"

# 全局配置
MIN_SCORE = 60
MAX_ARTICLES = 20
HOURS_AGO = 24
LOG_LEVEL = "INFO"
```

**可修改项**（部分）:
- `OUTPUT_CONFIG`: 通过 GUI 修改
- `MIN_SCORE`, `MAX_ARTICLES`, `HOURS_AGO`: 通过 GUI 修改

**不可修改项**（硬编码）:
- `BACKUP_DIR`, `LOG_DIR`

## 配置读取示例

### 正确方式（Python 脚本）
```python
# scripts/writer.py
from config import READER_PROFILE, TWITTER_HYBRID_CONFIG

def generate_draft(topic):
    # 使用运行时配置
    profile = READER_PROFILE  # 直接读取
    weights = TWITTER_HYBRID_CONFIG["weights"]
    # ...
```

### 错误方式（❌）
```python
# 硬编码配置值
PROMPT_TEMPLATE = """
你是一个AI营销专家，针对市场/运营/内容从业者...
"""  # ❌ 应该从 READER_PROFILE 读取

TWITTER_WEIGHTS = {
    "quick_value": 0.35,
    "viral_potential": 0.25,
    "authority": 0.2,
    "engagement": 0.2
}  # ❌ 应该从 TWITTER_HYBRID_CONFIG 读取
```

### 正确方式（Command 文件）
```markdown
# .claude/commands/write.md

在调用 writer.py 时，传递配置路径：
```bash
python scripts/writer.py \
  --config config.py \
  --item-id 3
```

writer.py 内部会自动 import config 读取最新配置。
```

### 错误方式（Command 文件）
```markdown
# ❌ 在 command 中覆盖配置
使用以下参数写作：
- 快速价值权重: 35%
- 爆款潜力权重: 25%
...

# ❌ 应该提示用户去 GUI 修改
如需调整评分权重，请运行：
streamlit run config_tool.py
```

## 配置验证

### 启动时检查
脚本启动时应检查必需配置：
```python
# scanner_final_v2.py
if not GLM4_CONFIG["api_key"]:
    print("❌ 错误: GLM4_API_KEY 未设置")
    print("请在 .env 文件中设置: GLM4_API_KEY=your_key")
    sys.exit(1)
```

### 运行时检查
Commands 应提示缺失配置：
```bash
$ /scan
⚠️  Twitter 扫描已禁用（XAI_API_KEY 未设置）
继续扫描 Reddit 和 RSS...
```

## 配置迁移

### 从硬编码迁移到配置
如果发现脚本中有硬编码配置：

1. 在 `config.py` 中添加配置项
2. 在 `config_tool.py` 中添加编辑界面
3. 修改脚本从配置读取
4. 更新 `config_contract.md`

示例：
```python
# 步骤1: config.py 添加
WRITER_CONFIG = {
    "default_style": "实战案例",
    "default_length": "medium",
    "cta_templates": [...]
}

# 步骤2: config_tool.py 添加
st.subheader("写作配置")
WRITER_CONFIG["default_style"] = st.selectbox("默认风格", ...)

# 步骤3: writer.py 修改
from config import WRITER_CONFIG
style = WRITER_CONFIG["default_style"]

# 步骤4: 更新本文档
```

## 配置文件结构

```
config.py
├── GLM4_CONFIG (API密钥从环境变量)
├── XAI_CONFIG (API密钥从环境变量)
├── REDDIT_CONFIG
├── TWITTER_KEYWORDS
├── TWITTER_EXPERTS
├── TWITTER_HYBRID_CONFIG
├── RSS_SOURCES
├── REDDIT_RSS_CONFIG
├── READER_PROFILE
├── CONTENT_FILTER_CONFIG
├── OUTPUT_CONFIG
├── BACKUP_DIR
├── LOG_DIR
└── 通用配置 (MIN_SCORE, MAX_ARTICLES, etc.)
```

## 总结

### Do's ✅
- 所有可变参数从 `config.py` 读取
- 通过 `streamlit run config_tool.py` 修改配置
- 脚本每次运行时重新 `import config`
- 提供合理的 fallback 值
- 启动时验证必需配置
- 在 commands 中提示用户去 GUI 修改配置

### Don'ts ❌
- 在 SKILL.md 或 commands 中硬编码参数
- 直接编辑 `config.py`（除非你是开发者）
- 在脚本中硬编码默认值
- 缓存配置值（避免热更新失败）
- 在 commands 中覆盖配置值


## Obsidian 输出目录约定（推荐）

为了和 Obsidian + Note to MP 形成闭环，建议在 `OUTPUT_CONFIG` 中配置以下目录（可以由你的 GUI 保存到 config.py）：

- `inspiration_pool`: Obsidian 中的热点报告目录（推荐：`<vault>/公众号/00灵感池`）
- `drafts`: 草稿输出目录（推荐：`<vault>/公众号/10草稿`）
- `review`: QC 输出目录（推荐：`<vault>/公众号/20待发布/审稿`）
- `to_publish`: 待发布目录（推荐：`<vault>/公众号/20待发布`）
- `published`: 已发布归档目录（推荐：`<vault>/公众号/30已发布`）

如果你没有显式配置这些路径，脚本会尝试向上查找包含 `.obsidian/` 的目录作为 Vault 根目录，并按上述默认相对路径创建目录作为兜底（不会硬编码你的绝对路径）。
