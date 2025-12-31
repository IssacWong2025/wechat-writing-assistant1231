# 🚀 公众号自动写作助手 - 快速开始

## 一键运行

```bash
cd "C:\Users\WINDOWS\Documents\IssacWong\公众号自动写作助手"
"C:\Users\WINDOWS\AppData\Local\Python\bin\python.exe" scanner_final.py
```

**运行后会自动**：
1. 从Reddit和RSS源获取最新内容（约84条）
2. 使用GLM-4进行语义理解和评分
3. 保存高评分内容到Obsidian: `公众号/00灵感池/hot_topics_final_*.md`

---

## 📂 项目文档

| 文档 | 说明 |
|------|------|
| **开发日志_20251230.md** | ⭐ 今日完整开发记录（明天继续开发必读） |
| **项目说明.md** | 项目结构和功能说明 |
| **README_V2.md** | V2.0完整文档 |
| **data_sources_summary.md** | 数据源测试总结 |

---

## ⚙️ 核心配置文件

- **config.py**: 所有配置（API Key、数据源、评分标准）
- **scanner_final.py**: 主扫描脚本（运行这个）
- **scripts/**: 核心代码模块

---

## 🎯 当前状态

### ✅ 已完成
- ✅ 多源聚合（Reddit 30社区 + RSS 8源）
- ✅ GLM-4语义评分（实用性优先）
- ✅ Obsidian自动集成
- ✅ 完整测试通过

### ⚠️ 已知限制
- ❌ Twitter无法通过nitter获取（需手动收集或申请API）
- ⚠️ 部分RSS源解析失败（影响较小）

### 📋 待开发
- [ ] 文章生成模块（根据选题自动写文章）
- [ ] 配图生成模块（FLUX.1-schnell）
- [ ] 定时任务（每天自动运行）

---

## 💡 明天继续开发

1. **阅读** `开发日志_20251230.md` - 了解今天的进展
2. **运行** `scanner_final.py` - 看看实际效果
3. **调整** `config.py` - 根据需要优化配置
4. **继续** - 根据日志中的"下一步计划"开发

---

## 🔧 常用调整

### 降低评分阈值（获取更多内容）

编辑 `config.py`:
```python
MIN_SCORE = 50  # 从60改成50
```

### 添加新的Reddit社区

编辑 `config.py`:
```python
REDDIT_CONFIG["subreddits"] = [
    "LocalLLaMA",
    "新社区名",  # 添加这里
    ...
]
```

---

## 📞 快速参考

**运行命令**:
```bash
"C:\Users\WINDOWS\AppData\Local\Python\bin\python.exe" scanner_final.py
```

**查看结果**:
```
Obsidian → 公众号/00灵感池 → hot_topics_final_*.md
```

**Python路径**:
```
C:\Users\WINDOWS\AppData\Local\Python\bin\python.exe
```

**项目路径**:
```
C:\Users\WINDOWS\Documents\IssacWong\公众号自动写作助手
```

---

*快速开始指南 - 最后更新: 2025-12-30*
