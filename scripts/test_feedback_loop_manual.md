# 反馈闭环手工验收步骤

## 目的
验证用户反馈真的会影响下一次 shortlist 的排序和过滤。

## 测试准备

1. 确认反馈文件位置：
   ```bash
   echo %BACKUP_DIR%
   # 应该显示：C:\Users\WINDOWS\wechat-writing-assistant1231\data\feedback
   ```

2. 检查当前是否有历史反馈：
   ```bash
   type "C:\Users\WINDOWS\wechat-writing-assistant1231\data\feedback\user_feedback.jsonl" 2>nul || echo "无历史反馈"
   ```

---

## 测试步骤

### 步骤 1: 创建测试反馈数据

创建（或追加）测试反馈到 `data/feedback/user_feedback.jsonl`：

```json
{"timestamp": "2026-01-03T12:00:00", "item": {"title": "Test spam content", "url": "https://example.com/spam-article", "source": "twitter", "final_score": 75}, "user_rating": 1, "tags": ["广告", "引流"], "notes": "测试用：低分域名"}
{"timestamp": "2026-01-03T12:01:00", "item": {"title": "Another spam", "url": "https://example.com/another-spam", "source": "twitter", "final_score": 70}, "user_rating": 2, "tags": ["广告"], "notes": "测试用：低分域名"}
{"timestamp": "2026-01-03T12:02:00", "item": {"title": "Third spam", "url": "https://example.com/third-spam", "source": "twitter", "final_score": 72}, "user_rating": 1, "tags": ["广告"], "notes": "测试用：低分域名"}
```

**说明**：
- 同一域名 `example.com` 的 3 条内容都是 1-2 星低分
- 标签包含"广告/引流"
- 样本数达到 `min_samples=3`，会触发过滤规则

---

### 步骤 2: 运行 /curate 生成 shortlist

```bash
python scripts/curate.py
```

---

### 步骤 3: 检查输出

#### 3.1 检查终端输出

应该看到：
```
🔄 反馈闭环统计:
  历史反馈: 3 条
  受影响条目: X 条（取决于是否有 example.com 的内容）
  建议过滤: X 条
```

#### 3.2 检查 shortlist.json

找到任何 `url` 包含 `example.com` 的条目，检查是否有：
```json
{
  "original_score": 75,
  "feedback_adjustment": -25,
  "feedback_reasons": ["域名低分(example.com, 3样本, 平均1.3★)"],
  "final_score": 50,
  "should_filter": true
}
```

#### 3.3 检查 shortlist.md

应该有新的章节：
```markdown
## 反馈闭环统计 🔄

- 历史反馈: 3 条
- 受影响条目: X 条
- 建议过滤: X 条
```

并且受影响的条目应该显示：
```markdown
### X. [某标题] (50分) 🐦
**标签**: ...
**一句话**: ...
**反馈调整**: -25 分 (域名低分(example.com, 3样本, 平均1.3★))
**入选理由**: ... | 反馈调整: 域名低分(example.com, 3样本, 平均1.3★)
**原文**: https://example.com/...
```

---

## 预期结果

✅ **如果反馈闭环生效**：
1. `example.com` 域名的内容分数被大幅下调（-25 分）
2. `final_score` = `original_score` + `feedback_adjustment`
3. `should_filter: true` 标记建议过滤
4. shortlist.md 中显示反馈调整原因
5. 排名下降或被过滤

❌ **如果反馈闭环未生效**：
1. `feedback_adjustment` 为 0 或不存在
2. `final_score` = `original_score`（无变化）
3. 没有"反馈闭环统计"章节

---

## 清理测试数据

测试完成后，删除测试反馈：

```bash
# 方式1: 完全删除反馈文件
del "C:\Users\WINDOWS\wechat-writing-assistant1231\data\feedback\user_feedback.jsonl"

# 方式2: 只删除测试反馈（保留真实反馈）
# 手动编辑 jsonl，删除测试的 3 行
```

---

## 进阶测试（可选）

### 测试场景 A: 正向反馈

给高质量内容（如 github.com）打 5 星，预期：
- 同域名后续内容 +10 分加分

### 测试场景 B: 标签过滤

给某条内容打标签"广告"，预期：
- 同域名或相似标题的内容会被标记 `should_filter: true`

### 测试场景 C: 作者过滤

对同一作者（@spam_bot）的多条内容打 1 星，预期：
- 该作者的后续内容会被惩罚

---

## 故障排查

如果测试失败：

1. **检查配置是否启用**：
   ```python
   # 在 config.py 中检查
   FEEDBACK_CONFIG["enabled"]  # 应该是 True
   ```

2. **检查反馈文件路径**：
   ```python
   # 在 config.py 中检查
   FEEDBACK_CONFIG["feedback_file"]  # 应该指向正确的 jsonl 文件
   ```

3. **查看详细错误**：
   ```bash
   python scripts/feedback_loop.py
   # 应该显示"已加载 N 条历史反馈"
   ```

4. **检查 curate.py 是否导入**：
   ```bash
   type scripts\curate.py | findstr "feedback_loop"
   # 应该看到 "from feedback_loop import FeedbackLoop"
   ```
