# 公众号自动写作助手 - 热点扫描 V2.0

## 🎉 V2.0 重大更新

### 核心改进

1. **🤖 GLM-4语义理解评分**
   - 不再依赖简单的关键词匹配
   - AI真正理解内容的实用性
   - 智能判断是否符合读者需求

2. **📊 多源聚合**
   - ✅ Reddit热门帖子（LocalLLaMA, ChatGPT等社区）
   - ✅ Twitter精选账号（专家观点、工具推荐）
   - ✅ RSS官方发布（OpenAI、Google等）

3. **🎯 实用性优先**
   - 优先筛选教程、提示词、工具使用类内容
   - 过滤纯行业资讯、融资新闻
   - 匹配你的读者需求：营销人、打工人

---

## 📖 快速开始

### 1. 配置API Key

编辑 `config.py`:

```python
# 必填：GLM-4 API Key（从 https://open.bigmodel.cn/ 获取）
GLM4_CONFIG = {
    "api_key": "your_api_key_here",  # 替换成你的API Key
    ...
}
```

### 2. 安装依赖

```bash
cd "C:\Users\WINDOWS\Documents\IssacWong\公众号自动写作助手"
"C:\Users\WINDOWS\AppData\Local\Python\bin\python.exe" -m pip install -r requirements.txt
```

### 3. 运行V2.0扫描器

```bash
"C:\Users\WINDOWS\AppData\Local\Python\bin\python.exe" scripts/hot_topics_scanner_v2.py
```

---

## 🆚 V1.0 vs V2.0 对比

| 特性 | V1.0 | V2.0 |
|------|------|------|
| **评分方式** | 关键词匹配 | GLM-4语义理解 ⭐ |
| **数据源** | 仅RSS | Reddit + Twitter + RSS ⭐ |
| **评分维度** | 2个（来源+关键词） | 4个（实用性+时效性+相关性+热度）⭐ |
| **内容筛选** | 泛泛的AI资讯 | 实用性优先（教程/提示词/工具）⭐ |
| **适用场景** | 行业资讯收集 | 选题推荐（直接可写）⭐ |

---

## 📊 评分系统详解

### V2.0 评分维度（总分100分）

| 维度 | 权重 | 说明 |
|------|------|------|
| **实用性** | 40% | 是否有操作步骤/提示词/代码，能否立即使用 |
| **时效性** | 20% | 是否是最新发布的工具/技巧 |
| **相关性** | 30% | 是否符合读者需求（营销人、打工人） |
| **热度** | 10% | 点赞/评论数 |

### 评分示例

**高评分内容（90分）**:
- 标题: "如何用Nano Banana生成专业PPT（附提示词）"
- 实用性: 95分（有具体提示词，可立即使用）
- 时效性: 90分（最新技巧）
- 相关性: 95分（完全符合需求）
- 热度: 80分（500+赞）
- **总分**: 91分

**低评分内容（40分）**:
- 标题: "Meta收购AI初创公司Manus"
- 实用性: 20分（纯资讯，无实操价值）
- 时效性: 80分（最新新闻）
- 相关性: 30分（不符合实用性需求）
- 热度: 90分（热门话题）
- **总分**: 42分

---

## ⚙️ 配置说明

### Reddit数据源

```python
REDDIT_CONFIG = {
    "enabled": True,
    "subreddits": [
        "LocalLLaMA",      # 本地大模型讨论
        "ChatGPT",         # ChatGPT技巧
        "artificial",      # AI讨论
        "Productivity",    # 生产力工具
    ],
    "time_filter": "day",  # 获取最近1天的热门帖子
    "limit": 20           # 每个社区获取20条
}
```

### Twitter数据源（可选）

```python
TWITTER_CONFIG = {
    "bearer_token": "your_token_here",  # 需要从Twitter Developer获取
    "enabled": True
}

TWITTER_ACCOUNTS = [
    "0xbisc",        # 你关注的AI工程师
    "openai",        # OpenAI官方
    # ... 添加更多账号
]
```

### 读者画像配置

编辑 `config.py` 中的 `READER_PROFILE`，告诉AI你的读者喜欢什么：

```python
READER_PROFILE = """
目标读者：营销人、内容创作者、打工人
核心需求：
1. 实用性优先：需要能立即使用的工具和技巧
2. 实操教程：喜欢"如何使用"、"提示词"等内容
3. 避免纯资讯：不感兴趣融资、收购等资讯
"""
```

---

## 🔧 高级配置

### 调整评分阈值

```python
MIN_SCORE = 60  # 最低60分才保留
MAX_ARTICLES = 20  # 每次最多保存20篇
```

### 修改评分权重

```python
SCORING_WEIGHTS = {
    "practicality": 0.4,   # 实用性权重
    "timeliness": 0.2,     # 时效性权重
    "relevance": 0.3,      # 相关性权重
    "popularity": 0.1      # 热度权重
}
```

---

## 💡 使用建议

### 每日工作流

1. **早上8点**: 运行扫描器
   ```bash
   python scripts/hot_topics_scanner_v2.py
   ```

2. **打开Obsidian**: 查看 `公众号/00灵感池/海外热点_v2_YYYYMMDD.md`

3. **筛选选题**:
   - 优先看 **高推荐度（≥80分）** 内容
   - 这些内容有具体操作步骤，适合直接写成教程

4. **快速写作**:
   - 使用GLM-4根据选题生成初稿
   - 人工编辑优化
   - 通过Obsidian插件一键推送

### 定时任务（可选）

创建定时任务，每天自动运行：

**Windows任务计划程序**:
```bash
# 每天早上8点运行
schtasks /create /tn "热点扫描" /tr "python C:\Users\WINDOWS\Documents\IssacWong\公众号自动写作助手\scripts\hot_topics_scanner_v2.py" /sc daily /st 08:00
```

---

## 🐛 故障排查

### 问题1: GLM-4 API调用失败

**原因**: API Key未配置或错误

**解决**:
1. 访问 https://open.bigmodel.cn/ 获取API Key
2. 编辑 `config.py`，填入正确的Key
3. 如果没有Key，系统会自动降级为关键词匹配模式

### 问题2: Reddit获取失败

**原因**: 网络连接问题

**解决**:
- Reddit源无需API，使用公开接口
- 如果连接失败，可能是网络问题，可以：
  - 配置代理
  - 暂时禁用Reddit源

### 问题3: 没有高分内容

**原因**: 阈值设置过高

**解决**:
1. 降低 `MIN_SCORE` 阈值（如改成50）
2. 增加数据源（添加更多Reddit社区）
3. 扩大时间范围（获取72小时内容）

---

## 📈 下一步计划

- [ ] **文章生成模块**: 根据选题自动生成文章
- [ ] **配图生成模块**: 使用FLUX生成封面图
- [ ] **一键发布**: 完善Obsidian到公众号的自动化
- [ ] **Web界面**: 可视化配置和运行

---

## 🎯 V2.0 核心优势

### 1. 真正理解"实用性"

不再误判：
- ❌ "Meta收购AI公司"（旧版可能高分，因为含"AI"关键词）
- ✅ "Nano Banana最新提示词"（新版高分，因为有实操价值）

### 2. 多源聚合，发现更多宝藏

Reddit社区讨论往往包含：
- 实用的提示词技巧
- 工具使用心得
- 工作流分享

这些内容在RSS源中很难获取到！

### 3. 直接可写

高分内容都是：
- ✅ 有具体操作步骤
- ✅ 有提示词/代码
- ✅ 有工具推荐

可以直接参考写成公众号文章！

---

## 📝 更新日志

### V2.0 (2025-12-30)
- ✅ 接入GLM-4进行语义理解
- ✅ 添加Reddit和Twitter数据源
- ✅ 优化评分标准（实用性优先）
- ✅ 重构代码架构

### V1.0 (2025-12-30)
- ✅ 基础RSS热点扫描
- ✅ 关键词匹配评分
