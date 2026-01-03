# 操作手册：如何使用 Commands

## 概述

本文档详细说明如何使用 Claude Code 的 slash commands 来驱动热点雷达系统。


## Obsidian（Note to MP）闭环

如果你的项目放在 Obsidian Vault 里（Vault 根目录包含 `.obsidian/`），脚本会自动探测 Vault 根目录，并在未配置 OUTPUT_CONFIG 时使用以下默认目录结构：

- `公众号/00灵感池`：热点报告与 shortlist
- `公众号/10草稿`：/write 输出草稿（你在 Obsidian 里改稿）
- `公众号/20待发布/审稿`：/qc 输出 QC 报告（你对照修改）
- `公众号/20待发布`：你把定稿移动到这里，用 Note to MP 推送到公众号后台
- `公众号/30已发布`：发布后归档（可手动移动）

**建议**：仍然以 `config.py` 的 `OUTPUT_CONFIG` 为准（GUI 修改），自动探测只是兜底。

## 命令列表

| 命令 | 功能 | 触发频率 | 输出位置 |
|------|------|----------|----------|
| /scan | 扫描热点并生成报告 | 每日/每周 | 默认写入 OUTPUT_CONFIG['inspiration_pool']（推荐 Obsidian: 公众号/00灵感池） |
| /curate | 生成选题卡片 | 扫描后 | 与报告同目录输出 shortlist.json / shortlist.md（通常是灵感池目录） |
| /write | 生成公众号草稿 | 选定选题后 | OUTPUT_CONFIG['drafts']（推荐 Obsidian: 公众号/10草稿） |
| /qc | 质量检查 | 写作后 | 默认写入 OUTPUT_CONFIG['review']（推荐 Obsidian: 公众号/20待发布/审稿）。可用 --inplace 写回草稿旁边 |
| /refresh_mp_snapshot | 刷新公众号后台快照 | 1-2个月/次 | OUTPUT_CONFIG['mp_snapshot']（或项目内 mp_snapshot/） |

## /scan: 热点扫描

### 功能
从 Reddit、Twitter、RSS 收集热点，进行硬过滤、LLM 评分、筛选，生成 Markdown 报告。

### 使用方式
```
/scan
```

可选参数（通过后续对话指定）：
- `--platform`: 只扫描指定平台（reddit/twitter/rss）
- `--hours`: 时间范围（默认 Reddit/RSS 24h，Twitter 90h）

### 执行流程
1. 调用 `python scanner_final_v2.py`
2. 从各平台获取原始数据
3. 硬过滤（关键词/域名/内容长度）
4. 去重（URL去重/Twitter语义去重）
5. LLM 评分（分平台评分策略）
6. 筛选高分内容
7. 翻译英文内容
8. 生成 Markdown 报告

### 输出文件
```
runs/20260103/
├── raw_reddit.json      # Reddit原始数据
├── raw_twitter.json     # Twitter原始数据
├── raw_rss.json         # RSS原始数据
├── scored_reddit.json   # Reddit评分后数据
├── scored_twitter.json  # Twitter评分后数据
└── report.md            # Markdown报告（主要产出）
```

### 报告格式
```markdown
# 海外热点精选（分平台版） 20260103_0930

## 📊 统计信息
- 总计: 25 条
- Reddit板块: 10 条
- Twitter板块: 15 条

## 🐦 Twitter爆款速递
### 1. [标题] (85分)
**来源**: @username
**评分**: 快速价值80 | 爆款潜力85 | 权威性75
**理由**: [评分理由]
**链接**: [URL]
**内容（中文翻译）**: [翻译后内容]

## 📱 Reddit深度教程
### 1. [标题] (78分)
...
```

### 注意事项
- 确保 `.env` 文件中有 `GLM4_API_KEY` 和 `XAI_API_KEY`
- Twitter 扫描需要 x.ai Grok API
- Reddit 扫描需要代理（如配置了）
- 扫描日志会显示各阶段过滤数量

## /curate: 选题卡片生成

### 功能
读取 `/scan` 生成的报告，输出结构化选题卡片。

### 使用方式
```
/curate
```

可选参数：
- `--min-score`: 最低分数（默认 60）
- `--max-items`: 最多选题数（默认 20）

### 执行流程
1. 读取最新的 `runs/YYYYMMDD/report.md`
2. 解析每个条目（标题、来源、评分、URL、内容）
3. 生成选题卡片（JSON + Markdown）
4. 统计过滤原因分布

### 输出文件
```
runs/20260103/
├── shortlist.json       # 结构化选题卡片
└── shortlist.md         # 可读版选题清单
```

### shortlist.json 格式
```json
{
  "generated_at": "2026-01-03 09:30:00",
  "total_items": 25,
  "items": [
    {
      "id": 1,
      "title": "标题",
      "source": "twitter",
      "author": "@username",
      "url": "https://...",
      "final_score": 85,
      "tags": ["AI自动化", "工作流"],
      "summary": "一句话总结",
      "key_points": ["关键点1", "关键点2"],
      "why_selected": "入选理由"
    }
  ],
  "filter_stats": {
    "filtered_out": 150,
    "reasons": {
      "promo_content": 45,
      "off_topic": 30,
      "low_score": 50,
      "short_content": 25
    }
  }
}
```

### shortlist.md 格式
```markdown
# 选题卡片清单 2026-01-03

## 高优先级选题（80+分）

### 1. [标题] (85分) 🐦 Twitter
**标签**: AI自动化, 工作流
**一句话**: 用 AI 自动化一周选题，提升 3 倍效率
**关键点**:
- 关键点1
-关键点2
**入选理由**: [理由]
**原文**: [链接]

## 中优先级选题（60-79分）

...

## 过滤统计
- 总扫描: 175 条
- 最终入选: 25 条
- 过滤原因:
  - 广告内容: 45 条
  - 不相关: 30 条
  - 低分: 50 条
  - 内容过短: 25 条
```

## /write: 公众号草稿写作

### 功能
基于选题卡片生成符合"奥特曼AI营销实验室"规范的公众号草稿。

### 使用方式
```
/write <item_id>
```

示例：
```
/write 3        # 基于选题卡片 #3 写作
/write twitter  # 基于最新 Twitter 选题写作
/write 1,5,8    # 批量写作多个选题
```

可选参数：
- `--style`: 写作风格（实战案例/工具推荐/方法论）
- `--length`: 文章长度（short/medium/long，默认 medium）

### 执行流程
1. 读取 `runs/YYYYMMDD/shortlist.json`
2. 根据 item_id 选择选题
3. 获取原文内容（如有必要，访问 URL）
4. 应用写作规范（reference.md）
5. 生成草稿 Markdown

### 输出文件
```
drafts/
└── 20260103_<标题关键词>.md
```

### 草稿格式
```markdown
# [吸引眼球的标题]

## 00 为什么这件事值得关注
[背景 + 痛点 + 机会]

## 01 具体是什么
[概念解释]

## 02 怎么做（3种方法）
...

## 03 实战案例
...

## 04 我会怎么用
[个人应用计划 + 可复制模板]

---
你用过类似的 AI 工作流吗？
欢迎在评论区分享你的经验～

---
**选题来源**: [选题卡片链接]
**生成时间**: 2026-01-03 09:30
**AI 辅助**: Claude Code + 热点雷达系统
```

### 写作风格约束
- 参考 `reference.md` 的写作规范
- 避免所有 AI 口癖（"让我们"、"首先"、"总之"等）
- 使用 00/01/02 小标题
- 结尾必须 CTA 引导评论

## /qc: 质量检查

### 功能
对草稿进行质量检查，输出评分和修改建议。

### 使用方式
```
/qc <draft_file>
```

示例：
```
/qc                           # 检查最新草稿
/qc drafts/20260103_ai.md      # 检查指定草稿
/qc --all                      # 检查所有草稿
```

### 检查维度
1. **标题** (20分)
   - 是否吸引人
   - 是否避免"XXX：XXX"格式
   - 是否包含数字/疑问句/强动词

2. **结构** (20分)
   - 是否有 00/01/02 小标题
   - 是否逻辑清晰
   - 每节是否不超过 500 字

3. **内容** (30分)
   - 是否有具体可操作建议
   - 是否有案例佐证
   - 是否符合目标读者需求

4. **CTA** (15分)
   - 是否有结尾 CTA
   - 是否引导评论

5. **禁忌** (15分)
   - 是否有 AI 口癖
   - 是否有技术术语堆砌
   - 是否有过度营销

### 输出文件
```
drafts/
├── 20260103_ai.md
└── 20260103_ai.qc.json
```

### qc.json 格式
```json
{
  "file": "20260103_ai.md",
  "checked_at": "2026-01-03 09:30:00",
  "total_score": 82,
  "dimensions": {
    "title": {
      "score": 18,
      "max_score": 20,
      "feedback": "标题吸引人，但可以更具体",
      "suggestions": ["建议加入数字：3个技巧"]
    },
    "structure": {
      "score": 19,
      "max_score": 20,
      "feedback": "结构清晰，符合规范",
      "suggestions": []
    },
    "content": {
      "score": 25,
      "max_score": 30,
      "feedback": "有可操作建议，但缺少案例",
      "suggestions": ["建议增加一个真实案例"]
    },
    "cta": {
      "score": 15,
      "max_score": 15,
      "feedback": "CTA 完整",
      "suggestions": []
    },
    "taboo": {
      "score": 5,
      "max_score": 15,
      "feedback": "发现 AI 口癖",
      "suggestions": [
        "第 3 段：\"让我们\" → 删除",
        "第 7 段：\"总之\" → 改为\"关键要点\""
      ]
    }
  },
  "overall_feedback": "整体不错，修复 AI 口癖后可发布",
  "action_items": [
    "修改 3 处 AI 口癖",
    "增加一个实战案例",
    "标题加入数字"
  ]
}
```

## /refresh_mp_snapshot: 公众号后台快照

### 功能
使用 Playwright MCP 访问 mp.weixin.qq.com 后台，抓取历史文章数据。

### 使用方式
```
/refresh_mp_snapshot
```

⚠️ **注意**: 此命令只应手动触发，不会在 /scan/curate/write/qc 中自动执行。

### 执行流程
1. 启动 Playwright MCP
2. 打开 mp.weixin.qq.com
3. 提示用户扫码/验证码登录
4. 登录完成后，抓取文章列表
5. 尝试导出 CSV（优先）或轻量抓取
6. 生成账号画像分析

### 输出文件
```
mp_snapshot/
├── articles.csv        # 文章列表（发布日期、标题、URL等）
├── stats.csv           # 数据表现（阅读/分享/收藏等）
└── insights.md         # 账号画像总结
```

### insights.md 格式
```markdown
# 公众号画像分析 2026-01-03

## 数据概览
- 快照时间: 2026-01-03
- 文章总数: 120 篇
- 时间范围: 2025-01 ~ 2026-01

## 高表现主题 TOP10
1. AI 工作流自动化（平均阅读 5000+）
2. ChatGPT 提示词技巧（平均阅读 4500+）
3. AI 内容生产工具（平均阅读 4200+）
...

## 高表现标题模式
- 疑问句（占高表现文章 60%）
- 数字（"3个技巧"、"5个方法"）
- 强动词（"提升"、"倍增"、"自动化"）

## 结构习惯
- 最常用结构: 00/01/02/03/04（占 70%）
- 平均字数: 1500-2000 字
- 100% 有 CTA

## 雷区（低表现内容）
- 纯技术新闻（平均阅读 < 500）
- 宽泛话题（"AI 改变世界"等）

## 可复用规则
1. 标题必须包含具体场景（"小红书运营"、"B2B 营销"）
2. 必须有 3+ 个可操作步骤
3. 必须有真实案例或数据
4. 避免"XXX：XXX"标题格式
```

### 快照使用原则
- **只读模式**: 其他命令只读取 `mp_snapshot/`，不写入
- **手动刷新**: 只有用户明确说"刷新快照"或快照超过 60 天，才提醒运行此命令
- **绝对禁止**: 在 /scan/curate/write/qc 中自动触发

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
/write 3
/write 7
/write 12

# 5. 质量检查
/qc

# 6. 修改后发布（手动）
```

### 快速单选题流程
```bash
# 1. 扫描
/scan

# 2. 直接写最高分选题（CLI会自动选择）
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

# 3. 调整评分权重（通过GUI）
streamlit run config_tool.py

# 4. 重新扫描测试
/scan
```

## 故障排查

### /scan 失败
- 检查 API keys: `cat .env`
- 检查网络连接: Reddit 代理、Twitter API
- 查看日志: `cat logs/*.log`

### /curate 没有输出
- 检查是否有 report.md: `ls -la runs/*/report.md`
- 检查 report.md 是否有内容

### /write 质量不理想
- 检查选题卡片内容是否充分
- 调整写作风格参数: `--style`
- 手动优化 prompt（scripts/writer.py）

### /refresh_mp_snapshot 登录失败
- 检查 Playwright MCP 是否安装
- 手动打开浏览器检查登录状态
- 尝试清除缓存重新登录

## 配置热更新

配置修改后无需重启，下次运行命令会自动读取新配置：
```bash
# 1. 打开 GUI
streamlit run config_tool.py

# 2. 修改配置（如关键词、权重）

# 3. 保存

# 4. 直接运行命令（会自动读取新配置）
/scan
```
