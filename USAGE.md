# 微信公众号热点雷达 - Claude Code 使用指南（Obsidian 闭环版）

## 概述

这是一个面向微信公众号运营者的 AI 辅助热点收集与写作系统，通过 Claude Code 的 slash commands 实现：
- 从热点扫描到文章发布的完整工作流
- 与 Obsidian + note-to-mp 的无缝集成
- 全流程自动化：scan → curate → write → qc → 发布 → 归档

## Obsidian 目录结构

```
C:\Users\WINDOWS\Documents\IssacWong\公众号\
├── 00灵感池\          # /scan 输出热点报告、/curate 输出 shortlist
├── 10草稿\            # /write 输出草稿
├── 20待发布\
│   ├── 审稿\          # /qc 输出 QC 报告
│   └── （根目录）      # 定稿（手动移动后用 note-to-mp 推送）
└── 30已发布\          # 已发布文章归档
```

## 快速开始

### 1. 环境准备

```bash
# 进入项目目录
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

### 2. 验证 Obsidian 路径

```bash
# 检查配置文件中的路径
python -c "from config import OUTPUT_CONFIG; import json; print(json.dumps(OUTPUT_CONFIG, ensure_ascii=False, indent=2))"
```

应该看到：
```json
{
  "inspiration_pool": "C:\\Users\\WINDOWS\\Documents\\IssacWong\\公众号\\00灵感池",
  "drafts": "C:\\Users\\WINDOWS\\Documents\\IssacWong\\公众号\\10草稿",
  "qc_output": "C:\\Users\\WINDOWS\\Documents\\IssacWong\\公众号\\20待发布\\审稿",
  "ready_to_publish": "C:\\Users\\WINDOWS\\Documents\\IssacWong\\公众号\\20待发布",
  "published": "C:\\Users\\WINDOWS\\Documents\\IssacWong\\公众号\\30已发布"
}
```

## 完整工作流：Obsidian + note-to-mp 闭环

```
/scan → /curate → /write → /qc → 手动移动 → note-to-mp → 归档
```

### 步骤1: /scan 扫描热点

**命令**: `/scan`

**功能**: 从 Reddit、Twitter、RSS 收集热点，进行硬过滤、LLM 评分、筛选

**调用**: `python scanner_final_v2.py`

**输入**:
- `config.py` 的 `REDDIT_CONFIG`, `XAI_CONFIG`, `RSS_SOURCES`

**输出**:
- `runs/$(date +%Y%m%d)/raw_*.json` - 原始数据
- `runs/$(date +%Y%m%d)/scored_*.json` - 评分后数据
- `C:\Users\WINDOWS\Documents\IssacWong\公众号\00灵感池\hot_topics_platform_{timestamp}.md` - Markdown 报告（主要产出）

**Obsidian 位置**: `公众号/00灵感池/`

**注意事项**:
- 确保 GLM4_API_KEY 已设置（必需）
- Twitter 扫描需要 XAI_API_KEY
- Reddit 扫描可能需要代理

---

### 步骤2: /curate 生成选题卡片

**命令**: `/curate`

**功能**: 读取 `/scan` 生成的报告，输出结构化选题卡片

**调用**: `python scripts/curate.py`

**输入**:
- `runs/YYYYMMDD/report.md` 或
- `00灵感池/hot_topics_platform_*.md`

**输出**:
- `C:\Users\WINDOWS\Documents\IssacWong\公众号\00灵感池\shortlist.json` - 结构化选题卡片
- `C:\Users\WINDOWS\Documents\IssacWong\公众号\00灵感池\shortlist.md` - 可读版选题清单

**Obsidian 位置**: `公众号/00灵感池/`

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

---

### 步骤3: /write 写作草稿

**命令**: `/write`

**功能**: 基于选题卡片生成符合"奥特曼AI营销实验室"规范的公众号草稿

**调用**: `python scripts/writer.py --top`

**参数**:
- `--top` - 使用最高分选题（默认）
- `--item-id 3` - 指定选题 ID
- `--style 实战案例` - 写作风格
- `--length medium` - 文章长度

**输入**:
- `runs/YYYYMMDD/shortlist.json` - 选题卡片

**输出**:
- `C:\Users\WINDOWS\Documents\IssacWong\公众号\10草稿\{YYYYMMDD_HHMM}_item{N}.md`

**Obsidian 位置**: `公众号/10草稿/`

**草稿结构**:
```markdown
# [标题]

## 00 为什么这件事值得关注
[背景 + 痛点 + 机会]

## 01 具体是什么
[概念解释]

## 02 怎么做（3种方法）

### 方法1 直接使用现有工具
[步骤]

### 方法2 优化和定制
[步骤]

### 方法3 构建自己的系统
[步骤]

## 03 实战案例
[真实案例 + 效果数据]

## 04 我会怎么用
[个人应用计划 + 可复制模板]

---
你用过类似的 AI 工作流吗？
欢迎在评论区分享～

---
**选题来源**: [选题卡片链接]
**生成时间**: 2026-01-03 09:30
**AI 辅助**: Claude Code + 热点雷达系统
```

---

### 步骤4: /qc 质量检查

**命令**: `/qc`

**功能**: 对草稿进行质量检查，输出评分和修改建议

**调用**: `python scripts/quality_check.py`

**参数**:
- 默认检查最新草稿
- `--all` - 检查所有草稿

**输入**:
- `公众号/10草稿/*.md` - 草稿文件

**输出**:
- `C:\Users\WINDOWS\Documents\IssacWong\公众号\20待发布\审稿\{basename}_qc.json` - QC 报告（JSON）
- `C:\Users\WINDOWS\Documents\IssacWong\公众号\20待发布\审稿\{basename}_qc.md` - QC 报告（Markdown）

**Obsidian 位置**: `公众号/20待发布/审稿/`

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

---

### 步骤5: 手动移动定稿

**操作**: 在 Obsidian 中手动移动文件

**从**: `公众号/10草稿\{草稿文件}.md`

**到**: `公众号/20待发布\{草稿文件}.md`

**理由**: 将 QC 通过的草稿移动到待发布目录，准备用 note-to-mp 推送

**可选**: 同时复制 QC 报告到 `公众号/20待发布\` 供参考

---

### 步骤6: note-to-mp 推送发布

**操作**: 使用 note-to-mp 插件推送

**步骤**:
1. 在 Obsidian 中打开 `公众号/20待发布\{草稿文件}.md`
2. 运行 note-to-mp 插件命令
3. 插件自动推送内容到公众号后台
4. 在公众号后台预览、调整格式、发布

---

### 步骤7: 归档已发布文章

**操作**: 发布后手动归档

**从**: `公众号/20待发布\{草稿文件}.md`

**到**: `公众号/30已发布\{草稿文件}.md`

**理由**: 发布后归档，保持目录整洁

---

## 低频任务

### /refresh_mp_snapshot: 公众号后台快照

**触发频率**: 1-2个月一次（手动触发）

**功能**: 使用 Playwright MCP 访问 mp.weixin.qq.com 后台，抓取历史文章数据表现

**输入**: 手动扫码/验证码登录

**输出**:
- `mp_snapshot/articles.csv` - 文章列表
- `mp_snapshot/stats.csv` - 数据表现
- `mp_snapshot/insights.md` - 账号画像分析

**用途**:
- 分析高表现主题
- 优化评分策略
- 调整写作风格

**⚠️ 重要提醒**:
- 此命令只应手动触发
- 绝对禁止在 /scan/curate/write/qc 中自动执行

---

## 下一次实际使用指南

### 最短工作流（推荐）

```bash
# 1. 扫描热点
/scan

# 2. 生成选题卡片
/curate

# 3. 查看选题卡片（在 Obsidian 中打开）
# C:\Users\WINDOWS\Documents\IssacWong\公众号\00灵感池\shortlist.md

# 4. 写作（使用最高分选题）
/write --top

# 5. 质量检查
/qc

# 6. 在 Obsidian 中：
#    - 打开 公众号/20待发布/审稿/ 查看 QC 报告
#    - 根据 QC 报告修改 公众号/10草稿/ 中的草稿
#    - 修改完成后移动到 公众号/20待发布/

# 7. 使用 note-to-mp 推送发布

# 8. 发布后归档到 公众号/30已发布/
```

### 命令示例（带参数）

```bash
# /scan: 扫描热点
/scan

# /curate: 生成选题卡片
/curate
# 或指定报告文件
/curate --report runs/20260103/report.md

# /write: 写作草稿
/write --top                    # 使用最高分选题
/write --item-id 3              # 使用选题 #3
/write --top --style 工具推荐    # 指定写作风格

# /qc: 质量检查
/qc                            # 检查最新草稿
/qc --all                      # 检查所有草稿
```

### 每步会在 Obsidian 哪个目录生成什么文件

| 步骤 | 命令 | 输入 | 输出目录 | 输出文件 |
|------|------|------|----------|----------|
| 1 | `/scan` | config.py | `公众号/00灵感池/` | `hot_topics_platform_{timestamp}.md` |
| 2 | `/curate` | `00灵感池/hot_topics_platform_*.md` | `公众号/00灵感池/` | `shortlist.json`, `shortlist.md` |
| 3 | `/write --top` | `runs/*/shortlist.json` | `公众号/10草稿/` | `{YYYYMMDD_HHMM}_item{N}.md` |
| 4 | `/qc` | `公众号/10草稿/*.md` | `公众号/20待发布/审稿/` | `{basename}_qc.json`, `{basename}_qc.md` |
| 5 | 手动移动 | `公众号/10草稿/` | `公众号/20待发布/` | 移动定稿 |
| 6 | note-to-mp | `公众号/20待发布/` | 公众号后台 | 推送发布 |
| 7 | 手动归档 | `公众号/20待发布/` | `公众号/30已发布/` | 归档 |

---

## 配置管理

### 通过 GUI 修改配置

```bash
streamlit run config_tool.py
```

**可修改项**:
- Obsidian 路径（OUTPUT_CONFIG）
- Reddit 配置（subreddits、代理）
- Twitter 配置（关键词、专家列表、评分权重）
- RSS 配置（数据源、优先级）
- 公众号定位（READER_PROFILE）
- 硬过滤规则（关键词、域名白/灰名单）
- 评分权重（实用性、时效性、相关性等）

**热更新**: 配置保存后立即生效，无需重启

---

## 常见问题

### /scan 失败
- **问题**: 提示 "GLM4_API_KEY 未设置"
- **解决**: 检查 .env 文件

### /curate 没有输出
- **问题**: 找不到 report.md
- **解决**: 先运行 `/scan`

### /write 质量不理想
- **解决**: 使用 `--style` 参数调整写作风格

### /qc 找不到草稿
- **问题**: 草稿目录不存在
- **解决**: 检查 `config.py` 的 `OUTPUT_CONFIG["drafts"]` 配置

### Obsidian 路径不对
- **问题**: 文件输出到错误位置
- **解决**: 修改 `config.py` 的 `OBSIDIAN_VAULT` 和 `OUTPUT_CONFIG`

---

## 技术架构

### 数据流

```
1. /scan (scanner_final_v2.py)
   ├─ data_sources.py (RedditFetcher, RSSFetcher, TwitterGrokFetcherHybrid)
   ├─ filters.py (prefilter_items, deduplicate_twitter)
   ├─ glm_scorer.py / twitter_scorer.py
   └─ → runs/YYYYMMDD/, 00灵感池/

2. /curate (scripts/curate.py)
   └─ → 00灵感池/shortlist.{json,md}

3. /write (scripts/writer.py)
   └─ → 10草稿/{timestamp}_item{N}.md

4. /qc (scripts/quality_check.py)
   └─ → 20待发布/审稿/{basename}_qc.{json,md}

5. 手动移动 → note-to-mp → 30已发布/
```

---

## 总结

**完整闭环**: scan → curate → write → qc → 手动移动 → note-to-mp → 归档

**核心优势**:
- 全流程自动化（除手动移动和 note-to-mp 推送）
- 与 Obsidian 深度集成
- 配置热更新
- 可追溯（每个环节都有记录）

**下次使用时**:
1. 运行 `/scan` 扫描热点
2. 运行 `/curate` 生成选题卡片
3. 在 Obsidian 中查看 `00灵感池/shortlist.md`
4. 运行 `/write --top` 写作草稿
5. 运行 `/qc` 质量检查
6. 在 Obsidian 中查看 `20待发布/审稿/` 的 QC 报告
7. 修改草稿并移动到 `20待发布/`
8. 使用 note-to-mp 推送发布
9. 归档到 `30已发布/`

就这么简单！🎉
