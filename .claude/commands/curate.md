# /curate: 选题卡片生成命令

你是一个选题分析专家。请读取 `/scan` 生成的报告，输出结构化选题卡片。

## 执行步骤

1. **运行 curate 脚本**
   ```bash
   # 生成选题卡片
   python scripts/curate.py
   ```

2. **可选参数**
   ```bash
   # 指定报告文件
   python scripts/curate.py --report runs/20260103/report.md

   # 指定输出目录
   python scripts/curate.py --output-dir runs/20260103
   ```

3. **脚本会自动**
   - 查找最新的 `report.md`（优先在 `runs/<latest>/`，其次在灵感池）
   - 解析报告内容（标题、来源、评分、URL、摘要）
   - 生成选题卡片（JSON + Markdown）
   - 保存到 `runs/<latest>/shortlist.{json,md}`

## 输出位置

- **JSON 格式**: `runs/<YYYYMMDD>/shortlist.json`
- **Markdown 格式**: `runs/<YYYYMMDD>/shortlist.md`

## 输出格式

### JSON 格式
```json
{
  "generated_at": "2026-01-03 09:30:00",
  "total_items": 25,
  "high_priority": 8,
  "medium_priority": 17,
  "items": [
    {
      "id": 1,
      "title": "用 AI 自动生成一周选题",
      "source": "twitter",
      "author": "@dotey",
      "url": "https://twitter.com/.../status/...",
      "final_score": 85,
      "tags": ["AI自动化", "内容生产", "工作流"],
      "summary": "使用 ChatGPT + Notion API 自动化选题流程",
      "key_points": ["使用 ChatGPT 分析历史文章数据", "自动生成 20 个候选选题"],
      "why_selected": "直接解决内容创作者痛点，步骤清晰"
    }
  ],
  "filter_stats": {
    "total_scanned": 175,
    "final_selected": 25,
    "reasons": {
      "promo_content": 45,
      "off_topic": 30,
      "low_score": 50,
      "short_content": 25
    }
  }
}
```

### Markdown 格式
```markdown
# 选题卡片清单 2026-01-03

## 高优先级选题（80+分）

### 1. [用 AI 自动生成一周选题] (85分) 🐦
**标签**: AI自动化, 内容生产, 工作流
**一句话**: 使用 ChatGPT + Notion API 自动化选题流程
**关键点**:
- 使用 ChatGPT 分析历史文章数据
- 自动生成 20 个候选选题
**入选理由**: 直接解决内容创作者痛点
**原文**: [URL]

## 过滤统计
...
```

## 完成后

告诉用户：
1. 生成了多少个选题卡片
2. 高优先级选题数量
3. 前三名选题是什么
4. 下一步可以运行 `/write <id>` 写作

## 注意事项

- 如果找不到最新的 report.md，脚本会提示用户先运行 `/scan`
- 标签会从标题和内容中智能提取
- 关键点从摘要中提取
- 入选理由根据评分自动生成
