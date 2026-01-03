# /qc: 质量检查命令

你是一个专业的公众号内容质量检查专家。请对草稿进行全面的质量检查，输出评分和修改建议。

## 执行步骤

1. **运行 quality_check 脚本**
   ```bash
   # 检查最新草稿（默认：QC 输出写到 review 目录）
   python scripts/quality_check.py

   # 检查指定草稿
   python scripts/quality_check.py "公众号/10草稿/20260103_ai.md"

   # 将 QC 文件写回草稿旁边（Obsidian 习惯）
   python scripts/quality_check.py "公众号/10草稿/20260103_ai.md" --inplace

   # 或指定 QC 输出目录
   python scripts/quality_check.py "公众号/10草稿/20260103_ai.md" --review-dir "公众号/20待发布/审稿"

   # 检查所有草稿
   python scripts/quality_check.py "公众号/10草稿/20260103_ai.md"

   # 检查所有草稿
   python scripts/quality_check.py --all
   ```

2. **脚本会自动**
   - 从 `config.py` 的 `OUTPUT_CONFIG["drafts"]` 读取草稿目录
   - 加载草稿内容
   - 执行 5 维度质量检查
   - 生成 QC 报告（JSON + Markdown）

3. **质量检查维度**
   - 标题（20分）
   - 结构（20分）
   - 内容（30分）
   - CTA（15分）
   - 禁忌（15分）

## 输出位置

- **QC 报告（JSON）**: `<草稿文件>.qc.json`
- **QC 报告（Markdown）**: `<草稿文件名>_qc.md`

## 检查标准

### 1. 标题检查（20分）
- 是否吸引人？
- 是否避免"XXX：XXX"格式？
- 是否包含数字/疑问句/强动词？
- 是否误导？

### 2. 结构检查（20分）
- 是否有 00/01/02 小标题？
- 小标题是否使用数字编号格式？
- 逻辑是否清晰？
- 每节是否不超过 500 字？

### 3. 内容检查（30分）
- 是否有具体可操作建议？
- 是否有案例佐证？
- 是否符合目标读者需求？
- 技术术语是否有解释？
- 是否有自己的观点？

### 4. CTA 检查（15分）
- 是否有结尾 CTA？
- 是否引导评论？

### 5. 禁忌检查（15分）
- 是否有 AI 口癖？
- 是否有技术术语堆砌？
- 是否有过度营销？
- 是否有政治敏感内容？

## 输出格式

### JSON 格式
```json
{
  "file": "20260103_ai.md",
  "checked_at": "2026-01-03 09:30:00",
  "total_score": 82,
  "grade": "良好",
  "dimensions": {
    "title": {"score": 18, "max_score": 20, "feedback": "...", "suggestions": [...]},
    "structure": {"score": 19, "max_score": 20, "feedback": "...", "suggestions": [...]},
    "content": {"score": 25, "max_score": 30, "feedback": "...", "suggestions": [...]},
    "cta": {"score": 15, "max_score": 15, "feedback": "...", "suggestions": [...]},
    "taboo": {"score": 5, "max_score": 15, "feedback": "...", "suggestions": [...]}
  },
  "overall_feedback": "整体不错，修复 AI 口癖后可发布",
  "action_items": [
    {"priority": "high", "items": [...]},
    {"priority": "medium", "items": [...]},
    {"priority": "low", "items": [...]}
  ]
}
```

### Markdown 格式
```markdown
# 质量检查报告: 20260103_ai.md

## 总体评分
**总分**: 82/100
**等级**: 良好 ✅

## 分项评分

### 标题（18/20）
✅ 优点: 吸引人，避免"XXX：XXX"格式
⚠️  改进: 可以更具体
建议: 加入数字：3个技巧

### 结构（19/20）
✅ 优点: 结构清晰，符合规范
...

## 修改清单

### 高优先级
- [ ] 第 3 段：删除"让我们"
- [ ] 第 7 段：将"总之"改为"关键要点"

## 下一步
修复3个高优先级问题后，文章即可发布。
```

## 评分标准

### 等级划分
- **优秀**: 90-100 分，可直接发布
- **良好**: 80-89 分，小幅修改后可发布
- **需改进**: 70-79 分，需要中等修改
- **不合格**: <70 分，需要大幅修改或重写

## 完成后

告诉用户：
1. 总分和等级
2. 高优先级问题有哪些
3. 是否建议修改后发布
4. QC 报告文件路径

## 注意事项

- 如果找不到草稿文件，提示用户先运行 `/write`
- 严格遵循写作规范（.claude/skills/wechat-hot-topic-radar/reference.md）
- 如果发现严重问题（政治敏感、虚假宣传），必须指出
- 建议要具体，不要泛泛而谈（如"第 3 段第 2 行：..."）

## 可选参数

- `draft`: 草稿文件路径（位置参数）
- `--all`: 检查所有草稿（而非只检查最新的）

## 常见问题

- **Q: 草稿目录找不到？**
  A: 检查 `config.py` 的 `OUTPUT_CONFIG["drafts"]` 配置是否正确（若项目在 Obsidian Vault 内，未配置时会自动兜底到 `公众号/10草稿`）

- **Q: 如何只检查某个维度？**
  A: 目前不支持，可以手动查看 JSON 报告中的特定维度
