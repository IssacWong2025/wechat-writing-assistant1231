# 反馈闭环系统使用指南

## 📖 概述

反馈闭环系统让您的评分和标签能够影响后续的内容筛选，实现"越用越准"的效果。

## 🔄 工作流程

```
GUI 打分/标记 → 保存到 feedback.jsonl → /curate 时自动加载 → 调整分数和排序 → shortlist 显示调整原因
```

## 📊 反馈如何影响结果

### 1️⃣ **域名/来源偏好**

如果您对某域名的多次打分：
- 平均 1-2 星 → 该域名新内容会被**大幅降分或过滤**
- 平均 4-5 星 → 该域名新内容会被**加分提升**

**示例**：
```
您过去对 spam-blog.com 打了3次1星
→ 该域名的所有新内容会自动 -25 分
→ 并标记"建议过滤"
```

### 2️⃣ **作者偏好**

如果您对某作者（Twitter/X 或 Reddit）的多次打分：
- 低分 → 该作者的新内容会被**降分**
- 高分 → 该作者的新内容会被**加分**

### 3️⃣ **标签惩罚**

您在 GUI 中标记的标签也会影响后续筛选：
- "广告" → -15 分
- "引流" → -15 分
- "不相关" → -20 分
- "质量高" → +8 分
- "有用" → +5 分

## 🎛️ 配置与调参

### 位置
配置文件：`config.py` 的 `FEEDBACK_CONFIG` 部分

### 可调整参数

```python
FEEDBACK_CONFIG = {
    # 评分映射（1-5星 → 调整分值）
    "rating_adjustment": {
        1: -20,  # 很差
        2: -10,  # 较差
        3: 0,    # 一般（不调整）
        4: 5,    # 较好
        5: 10,   # 很好
    },

    # 触发过滤的阈值
    "domain_filter": {
        "min_samples": 3,        # 最少样本数
        "max_avg_rating": 2.0,   # 平均评分低于此值则过滤
        "penalty": -25,          # 额外惩罚
    },

    # 最大调整幅度（防止过度调整）
    "max_adjustment": 25,

    # 是否启用（可快速关闭）
    "enabled": True,
}
```

### 调优建议

- **更严格**：减小 `max_avg_rating` 到 1.5
- **更宽松**：增大 `max_avg_rating` 到 2.5
- **更快生效**：减小 `min_samples` 到 2
- **更稳健**：增大 `min_samples` 到 5

## 📁 数据文件位置

### 默认路径
```
data/feedback/user_feedback.jsonl
```

### 修改路径
编辑 `config.py`：
```python
FEEDBACK_CONFIG = {
    "feedback_file": os.path.join(BACKUP_DIR, "feedback", "user_feedback.jsonl"),
    # 或改为 Obsidian 路径：
    # "feedback_file": os.path.expanduser("~/Documents/IssacWong/公众号/feedback/user_feedback.jsonl"),
}
```

**重要**：修改后需同步更新 GUI（config_tool.py）中的路径。

## 🧹 清空/重置反馈

### 方式1: 完全清空
```bash
# 删除所有反馈
echo. > "C:\Users\WINDOWS\wechat-writing-assistant1231\data\feedback\user_feedback.jsonl"
```

### 方式2: 保留最近 N 条
```bash
# 只保留最近 50 条
powershell -Command "Get-Content 'C:\Users\WINDOWS\wechat-writing-assistant1231\data\feedback\user_feedback.jsonl' -Tail 50 | Set-Content 'C:\Users\WINDOWS\wechat-writing-assistant1231\data\feedback\user_feedback.jsonl'"
```

### 方式3: 手动编辑
打开 `user_feedback.jsonl`，删除不需要的行（每行一条 JSON 记录）

## 🔍 查看反馈效果

运行 `/curate` 后，在输出中查看：

```
🔄 反馈闭环统计:
  历史反馈: 36 条
  受影响条目: 13 条
  建议过滤: 0 条
```

### 查看 shortlist.md

受影响的条目会显示：
```markdown
### X. [标题] (65分) 🐦
**标签**: ...
**一句话**: ...
**反馈调整**: -10 分 (域名历史(x.com, 平均1.5★))
**入选理由**: ... | 反馈调整: 域名历史(x.com, 平均1.5★)
**原文**: https://x.com/...
```

### 查看 shortlist.json

每个条目包含：
```json
{
  "original_score": 75.5,
  "feedback_adjustment": -10,
  "feedback_reasons": ["域名历史(x.com, 平均1.5★)"],
  "final_score": 65.5,
  "should_filter": false
}
```

## 🧪 测试反馈闭环

### 自动化测试
```bash
python scripts/test_feedback_loop.py
```

预期输出：
```
✅ 所有测试通过！反馈闭环正常工作
```

### 手工测试
参考 `scripts/test_feedback_loop_manual.md`

## ⚠️ 常见问题

### Q1: 反馈不生效？
**A**: 检查：
1. `FEEDBACK_CONFIG["enabled"]` 是否为 `True`
2. `feedback_file` 路径是否正确
3. 样本数是否达到阈值（默认 `min_samples=3`）
4. 运行 `/curate` 时是否显示"历史反馈: N 条"

### Q2: 调整幅度太大/太小？
**A**: 调整 `FEEDBACK_CONFIG` 中的参数：
- `max_adjustment`: 限制单次最大调整幅度
- `rating_adjustment`: 调整各星级的分值
- `domain_filter["penalty"]`: 调整过滤惩罚力度

### Q3: 某域名被误判为广告？
**A**: 对该域名的几条高质量内容打 4-5 星，平均评分上升后就不会被惩罚了

### Q4: 如何快速关闭反馈闭环？
**A**: 在 `config.py` 中设置：
```python
FEEDBACK_CONFIG["enabled"] = False
```

## 🎯 最佳实践

### 1. 定期清理旧反馈
- 建议：每季度清理一次，保留最近 3 个月的数据
- 原因：过期的偏好可能不再准确

### 2. 平衡打分
- 不要只打低分（1-2 星），也要给高质量内容打高分（4-5 星）
- 这样系统才能学习您的真实偏好

### 3. 使用标签
- 标签"广告/引流"会直接惩罚
- 标签"质量高/有用"会直接加分
- 比单纯评分更精确

### 4. 监控效果
- 每次运行 `/curate` 后查看"反馈闭环统计"
- 如果"受影响条目"很多，说明反馈在起作用
- 如果"建议过滤"很多，说明过滤规则可能太严格

## 📚 技术细节

### 反馈数据结构
```json
{
  "timestamp": "2026-01-03T12:00:00",
  "item": {
    "title": "...",
    "url": "https://...",
    "source": "twitter",
    "final_score": 75
  },
  "user_rating": 5,
  "tags": ["质量高", "有用"],
  "notes": "备注"
}
```

### 调整计算公式
```
adjustment = 域名调整 + 来源调整 + 作者调整
域名调整 = rating_adjustment[平均评分] × 样本权重
样本权重 = min(样本数 / min_samples, 1.0)
```

### 过滤触发条件
```
IF 样本数 >= min_samples AND 平均评分 <= max_avg_rating:
    SHOULD_FILTER = True
    adjustment += penalty
```

---

**版本**: 1.0
**更新时间**: 2026-01-03
**维护者**: Feedback Loop Implementation Team
