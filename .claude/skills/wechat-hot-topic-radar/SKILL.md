---
name: wechat-hot-topic-radar
description: 微信公众号热点雷达 - 从 Reddit/Twitter/RSS 收集高价值内容，智能评分筛选，生成选题卡片和公众号草稿。适用于"奥特曼AI营销实验室"的 AI 营销工作流选题与写作。
allowed-tools: ["Read", "Glob", "Grep", "Bash(python:*,cd,ls,mkdir)"]
---

# 微信公众号热点雷达 Skill

## 概述

这是一个面向微信公众号运营者的 AI 辅助热点收集与写作系统，从 Reddit、Twitter、RSS 等平台收集高价值内容，使用 GLM4 进行智能评分和筛选，最终生成符合"奥特曼AI营销实验室"定位的公众号文章。

## 核心能力

### 1. 热点扫描与筛选 (/scan)
- **数据源**: Reddit、Twitter (x.ai Grok API)、RSS
- **硬过滤**: 自推检测、广告过滤、带货检测、域名白/灰名单
- **LLM 评分**: 分平台评分策略（Reddit/RSS vs Twitter）
- **输出**: Markdown 报告 + 原始数据备份

### 2. 选题卡片生成 (/curate)
- **输入**: /scan 生成的 Markdown 报告
- **输出**: 结构化选题卡片 (JSON + Markdown)
- **能力**: 过滤原因统计、选题排序、标签提取

### 3. 公众号草稿写作 (/write)
- **输入**: 选题卡片 (item_id)
- **输出**: 公众号草稿 Markdown
- **约束**: 遵循"奥特曼AI营销实验室"写作规范

### 4. 质量检查 (/qc)
- **输入**: 草稿 Markdown
- **输出**: QC 报告 (JSON + 修改建议)
- **维度**: 标题、结构、内容、CTA、禁忌检测

### 5. 公众号后台快照 (/refresh_mp_snapshot)
- **触发**: 手动触发（1-2个月一次）
- **功能**: 抓取公众号历史文章数据表现
- **用途**: 持续优化评分策略和写作风格

## 工作流推荐

```
/scan → /curate → /write <item_id> → /qc
```

典型使用场景：
1. **每日/每周选题**: `/scan` 扫描最新热点 → `/curate` 生成选题卡片 → 选择高潜选题
2. **快速写作**: `/write 3` 基于选题卡片 #3 生成草稿 → `/qc` 质量检查
3. **策略优化** (低频): `/refresh_mp_snapshot` 刷新公众号数据 → 分析历史表现 → 调整评分权重

## 何时使用此 Skill

当用户需求涉及以下场景时，Claude 应优先使用本 Skill 的 commands 和脚本：

### 适合场景
- "帮我扫描一下今天的热点"
- "有没有适合 AI 营销的选题"
- "生成一篇关于 XXX 的公众号文章"
- "检查这篇文章的标题是否吸引人"
- "最近有什么爆款话题可以写"
- "帮我筛选一下这些热点"
- "基于这些热点写一篇草稿"

### 不适合场景
- 纯粹的 API 请求处理（应直接调用 Python 脚本）
- 不相关领域的写作（如娱乐、体育、财经新闻）
- 需要 Claude"凭空创作"而非基于数据源的内容

## 关键约束

### 1. 配置契约
- **所有可变参数**（关键词、阈值、权重、博主列表）必须从 `config.py` 读取
- **禁止**在 SKILL.md 或 commands 中硬编码参数
- 配置修改通过 Streamlit GUI (`streamlit run config_tool.py`)

### 2. 公众号后台访问原则
- **默认只读**: `mp_snapshot/` 目录仅读取历史快照
- **手动触发**: 只有用户明确输入 `/refresh_mp_snapshot` 时才访问公众号后台
- **低频执行**: 1-2 个月一次，绝不自动触发

### 3. 写作规范
- 目标读者: 市场/内容/运营从业者（非程序员为主）
- 内容偏好: 场景明确、步骤明确、能复用（模板/流程/清单/提示词）
- 禁止: 纯 AI 工程新闻、泛鸡汤、带货/割韭菜风格、明显自推

## 输出格式规范

### 选题卡片 (shortlist.json)
```json
{
  "items": [
    {
      "id": 1,
      "title": "标题",
      "source": "twitter/reddit/rss",
      "url": "原文链接",
      "final_score": 85,
      "tags": ["AI自动化", "工作流"],
      "summary": "一句话总结",
      "key_points": ["关键点1", "关键点2"],
      "why_selected": "入选理由"
    }
  ]
}
```

### 公众号草稿结构
```markdown
# 吸引眼球的标题

## 00 为什么这件事值得关注
[背景+痛点+机会]

## 01 具体是什么
[概念解释/核心逻辑]

## 02 怎么做（3种方法）

### 方法1：XXX
[步骤1、步骤2、步骤3]

### 方法2：XXX
[步骤1、步骤2、步骤3]

### 方法3：XXX
[步骤1、步骤2、步骤3]

## 03 实战案例
[真实案例+效果数据]

## 04 我会怎么用
[个人应用计划+可复制模板]

---
你用过类似的 AI 工作流吗？
欢迎在评论区分享你的经验～
```

## 质量标准

### 选题质量
- **最低分数**: 60分（Twitter账号匹配度<60直接淘汰）
- **实用性权重**: 40%（Reddit/RSS）
- **快速价值权重**: 35%（Twitter）

### 文章质量
- 标题: 避免"XXX：XXX"格式，使用疑问句/数字/强动词
- 结构: 00/01/02... 小标题，每节不超过500字
- CTA: 结尾必须引导评论
- 禁忌: 无 AI 口癖（"让我们"、"首先"、"总之"等）

## 相关文件

- **主脚本**: `scanner_final_v2.py`
- **配置**: `config.py`, `config_tool.py` (Streamlit GUI)
- **数据源**: `scripts/data_sources.py`
- **评分**: `scripts/glm_scorer.py`, `scripts/twitter_scorer.py`
- **过滤**: `scripts/filters.py`
- **写作**: `scripts/writer.py` (待创建)
- **质检**: `scripts/quality_check.py` (待创建)

## 扩展阅读

- `reference.md`: 公众号定位与写作约束详情
- `operations.md`: 各 command 的详细使用说明
- `config_contract.md`: 配置项详解与热更新机制
