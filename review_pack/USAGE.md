# 微信公众号热点雷达 - Claude Code 使用指南

## 概述

这是一个面向微信公众号运营者的 AI 辅助热点收集与写作系统，通过 Claude Code 的 slash commands 实现从热点扫描到文章发布的完整工作流。

## 快速开始

### 1. 环境准备

```bash
# 进入项目目录（你的项目根目录）
cd <项目根目录>

# 检查依赖
pip install -r requirements.txt

# 配置 API keys
cat > .env << EOF
GLM4_API_KEY=your_glm4_api_key_here
XAI_API_KEY=your_xai_api_key_here
EOF

# 验证配置
python -c "from config import GLM4_CONFIG; print('✅ 配置加载成功')"
```

### 2. 最短工作流（从零到跑通）

```bash
# 步骤1: 扫描热点
/scan

# 步骤2: 生成选题卡片
/curate

# 步骤3: 查看选题卡片
cat runs/$(date +%Y%m%d)/shortlist.md

# 步骤4: 写作（使用最高分选题）
/write --top

# 步骤5: 质量检查
/qc

# 步骤6: 修改后发布（手动）
```

## 命令详解

### /scan: 热点扫描

**功能**: 从 Reddit、Twitter、RSS 收集热点，进行硬过滤、LLM 评分、筛选

**使用方式**:
```
/scan
```

**输出**:
- Markdown 报告: 从 `config.py` 的 `OUTPUT_CONFIG["inspiration_pool"]` 读取（默认为 Obsidian vault）
- 原始数据: `runs/$(date +%Y%m%d)/raw_*.json`
- 评分后数据: `runs/$(date +%Y%m%d)/scored_*.json`

**注意事项**:
- 确保 GLM4_API_KEY 已设置（必需）
- Twitter 扫描需要 XAI_API_KEY
- Reddit 扫描可能需要代理

### /curate: 选题卡片生成

**功能**: 读取 `/scan` 生成的报告，输出结构化选题卡片

**使用方式**:
```
/curate
```

**输出**:
- JSON 格式: `runs/$(date +%Y%m%d)/shortlist.json`
- Markdown 格式: `runs/$(date +%Y%m%d)/shortlist.md`

**选题卡片结构**:
```json
{
  "id": 1,
  "title": "标题",
  "source": "twitter/reddit/rss",
  "final_score": 85,
  "tags": ["AI自动化", "工作流"],
  "summary": "一句话总结",
  "key_points": ["关键点1", "关键点2"],
  "why_selected": "入选理由"
}
```

### /write: 公众号草稿写作

**功能**: 基于选题卡片生成符合"奥特曼AI营销实验室"规范的公众号草稿

**使用方式**:
```
/write <item_id>        # 指定选题 ID
/write --top            # 使用最高分选题
/write 1,5,8            # 批量写作
```

**可选参数**:
- `--style`: 写作风格（实战案例/工具推荐/方法论）
- `--length`: 文章长度（short/medium/long）

**输出**:
- 草稿文件: 从 `config.py` 的 `OUTPUT_CONFIG["drafts"]` 读取（默认为 Obsidian vault）
- 文件名格式: `{YYYYMMDD_HHMM}_item{N}.md`

**草稿结构**:
```markdown
# [标题]

## 00 为什么这件事值得关注
## 01 具体是什么
## 02 怎么做（3种方法）
## 03 实战案例
## 04 我会怎么用

---
[CTA]
```

### /qc: 质量检查

**功能**: 对草稿进行质量检查，输出评分和修改建议

**使用方式**:
```
/qc                    # 检查最新草稿
/qc drafts/xxx.md      # 检查指定草稿
/qc --all              # 检查所有草稿
```

**输出**:
- QC 报告（JSON）: `<草稿文件>.qc.json`
- QC 报告（Markdown）: `<草稿文件名>_qc.md`

**检查维度**:
- 标题（20分）
- 结构（20分）
- 内容（30分）
- CTA（15分）
- 禁忌（15分）

**评分等级**:
- 优秀（90-100）: 可直接发布
- 良好（80-89）: 小幅修改后可发布
- 需改进（70-79）: 需要中等修改
- 不合格（<70）: 需要大幅修改或重写

### /refresh_mp_snapshot: 公众号后台快照

**功能**: 抓取公众号历史文章数据表现，用于优化评分策略和写作风格

**使用方式**:
```
/refresh_mp_snapshot
```

⚠️ **重要提醒**:
- 此命令只能手动触发（1-2个月一次）
- 绝对禁止在 /scan/curate/write/qc 中自动执行

**输出**:
- `mp_snapshot/articles.csv`: 文章列表
- `mp_snapshot/stats.csv`: 数据表现（可选）
- `mp_snapshot/insights.md`: 账号画像分析

## 配置管理

### 通过 GUI 修改配置

```bash
# 启动配置 GUI
streamlit run config_tool.py
```

**可修改项**:
- Reddit 配置（subreddits、代理）
- Twitter 配置（关键词、专家列表、评分权重）
- RSS 配置（数据源、优先级）
- 公众号定位（READER_PROFILE）
- 硬过滤规则（关键词、域名白/灰名单）
- 评分权重（实用性、时效性、相关性等）

**热更新**: 配置保存后立即生效，无需重启

### 环境变量配置

```bash
# .env 文件
GLM4_API_KEY=your_key_here    # 必需（评分+翻译）
XAI_API_KEY=your_key_here     # 可选（Twitter 扫描）
```

## 完整工作流示例

### 每周选题流程

```bash
# 1. 扫描最新热点
/scan

# 2. 生成选题卡片
/curate

# 3. 查看选题卡片
cat runs/20260103/shortlist.md

# 4. 选择高优先级选题写作
/write 3      # 写作选题 #3
/write 7      # 写作选题 #7
/write 12     # 写作选题 #12

# 5. 质量检查
/qc

# 6. 修改后发布（手动）
```

### 快速单选题流程

```bash
# 1. 扫描
/scan

# 2. 直接写最高分选题
/write --top

# 3. 质检
/qc

# 4. 修改后发布
```

### 策略优化流程（1-2个月一次）

```bash
# 1. 刷新公众号数据
/refresh_mp_snapshot

# 2. 分析高表现内容
cat mp_snapshot/insights.md

# 3. 调整评分权重
streamlit run config_tool.py

# 4. 重新扫描测试
/scan
```

## 常见问题

### /scan 失败

**问题**: 提示 "GLM4_API_KEY 未设置"
**解决**:
```bash
# 检查 .env 文件
cat .env | grep GLM4_API_KEY

# 如果为空，添加 API key
echo "GLM4_API_KEY=your_key_here" >> .env
```

**问题**: Reddit 扫描失败
**解决**:
```bash
# 检查代理是否启动
curl -x http://127.0.0.1:1080 https://www.google.com

# 如果代理未启动，在 config_tool.py 中禁用代理
# 或启动代理后重试
```

**问题**: Twitter 扫描失败
**解决**:
```bash
# 检查 XAI_API_KEY
cat .env | grep XAI_API_KEY

# 如果为空，添加 API key 或禁用 Twitter 扫描
# 在 config_tool.py 中设置 XAI_CONFIG["enabled"] = False
```

### /curate 没有输出

**问题**: 找不到 report.md
**解决**:
```bash
# 检查是否有 report.md
ls -la ~/Documents/IssacWong/公众号/00灵感池/hot_topics_platform_*.md

# 如果没有，先运行 /scan
/scan
```

### /write 质量不理想

**问题**: 草稿内容不够好
**解决**:
```bash
# 调整写作风格
/write --style 工具推荐

# 或手动优化 writer.py 中的提示词
vim scripts/writer.py
```

### /refresh_mp_snapshot 登录失败

**问题**: Playwright MCP 不可用
**解决**:
```bash
# 检查 Playwright MCP 是否已安装
# 如果没有，请先安装 Playwright MCP
```

**问题**: 扫码登录失败
**解决**:
```bash
# 手动打开浏览器测试
# 检查网络连接
# 尝试清除浏览器缓存
```

## 项目结构

```
wechat-writing-assistant1231/
├── .claude/
│   ├── skills/
│   │   └── wechat-hot-topic-radar/
│   │       ├── SKILL.md              # Skill 定义
│   │       ├── reference.md          # 写作规范
│   │       ├── operations.md         # 操作手册
│   │       └── config_contract.md    # 配置契约
│   └── commands/
│       ├── scan.md                   # /scan 命令
│       ├── curate.md                 # /curate 命令
│       ├── write.md                  # /write 命令
│       ├── qc.md                     # /qc 命令
│       └── refresh_mp_snapshot.md    # /refresh_mp_snapshot 命令
├── scripts/
│   ├── data_sources.py               # 数据源获取
│   ├── filters.py                    # 硬过滤和去重
│   ├── glm_scorer.py                 # GLM4 评分（Reddit/RSS）
│   ├── twitter_scorer.py             # Twitter 评分
│   ├── twitter_hybrid.py             # Twitter 混合获取
│   ├── twitter_grok.py               # Grok API 封装
│   ├── writer.py                     # 草稿写作
│   └── quality_check.py              # 质量检查
├── scanner_final_v2.py               # 主扫描脚本
├── config.py                         # 配置文件
├── config_tool.py                    # 配置 GUI
├── .env                              # 环境变量（API keys）
├── requirements.txt                  # 依赖列表
├── USAGE.md                          # 本文件
├── runs/                             # 运行目录
│   └── 20260103/
│       ├── raw_*.json                # 原始数据
│       ├── scored_*.json             # 评分后数据
│       ├── shortlist.json            # 选题卡片（JSON）
│       └── shortlist.md              # 选题卡片（Markdown）
├── mp_snapshot/                      # 公众号快照
│   ├── articles.csv                  # 文章列表
│   ├── stats.csv                     # 数据表现
│   └── insights.md                   # 账号画像
└── ~/Documents/IssacWong/公众号/
    ├── 00灵感池/                     # /scan 输出
    ├── 01草稿/                       # /write 输出
    └── 02已发布/                     # 发布后归档
```

## 技术架构

### 数据流

```
1. 数据获取（data_sources.py）
   ├─ Reddit (RedditFetcher)
   ├─ Twitter (TwitterGrokFetcherHybrid)
   └─ RSS (RSSFetcher)

2. 时间过滤（filter_by_time）

3. 硬过滤（filters.py -> prefilter_items）
   ├─ 自推检测
   ├─ 广告检测
   ├─ 带货检测
   └─ 域名白/灰名单

4. 去重（filters.py）
   ├─ URL 去重（Reddit/RSS）
   └─ 语义去重（Twitter）

5. LLM 评分
   ├─ glm_scorer.py（Reddit/RSS）
   │   ├─ 实用性（40%）
   │   ├─ 时效性（20%）
   │   ├─ 相关性（30%）
   │   └─ 广告嫌疑（10%）
   └─ twitter_scorer.py（Twitter）
       ├─ 快速价值（35%）
       ├─ 爆款潜力（25%）
       ├─ 权威性（20%）
       ├─ 互动质量（20%）
       └─ 账号匹配度（20%）

6. 筛选（按 min_score 和 max_items）

7. 翻译（translate_to_chinese）

8. 生成报告（generate_markdown_report）
```

### 写作流程

```
1. 读取选题卡片（shortlist.json）

2. 选择选题
   ├─ 指定 ID
   ├─ 最高分
   └─ 按来源筛选

3. 生成草稿（writer.py）
   ├─ 生成标题（疑问句/数字/强动词）
   ├─ 00 节（为什么值得关注）
   ├─ 01 节（具体是什么）
   ├─ 02 节（怎么做）
   ├─ 03 节（实战案例）
   ├─ 04 节（我会怎么用）
   └─ CTA（引导评论）

4. 质量检查（quality_check.py）
   ├─ 标题检查（20分）
   ├─ 结构检查（20分）
   ├─ 内容检查（30分）
   ├─ CTA 检查（15分）
   └─ 禁忌检查（15分）

5. 修改后发布（手动）
```

## 进阶技巧

### 自定义写作风格

编辑 `scripts/writer.py`，修改 `generate_section_*` 方法：
```python
def generate_section_02(self, item):
    # 自定义"怎么做"部分的生成逻辑
    ...
```

### 调整评分权重

通过 GUI 修改：
```bash
streamlit run config_tool.py

# 导航到"Twitter配置"或"Reddit配置"
# 调整评分权重
# 保存
```

### 添加新数据源

1. 在 `scripts/data_sources.py` 中添加新的 Fetcher 类
2. 在 `scanner_final_v2.py` 中集成
3. 在 `config.py` 中添加配置项
4. 在 `config_tool.py` 中添加编辑界面

### 集成到其他工具

Obsidian 集成：
- 草稿自动保存到 Obsidian vault
- 使用 Obsidian 的模板和插件
- 支持双向链接

## 支持与反馈

如有问题或建议，请：
1. 查看本文档的"常见问题"部分
2. 检查 `.claude/skills/wechat-hot-topic-radar/operations.md`
3. 查看项目 README.md

## 版本历史

- v1.0 (2026-01-03): 初始版本
  - 核心 commands: /scan, /curate, /write, /qc
  - Skill 框架
  - 配置 GUI
  - 公众号快照（低频）
