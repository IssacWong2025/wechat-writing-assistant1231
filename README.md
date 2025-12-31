# 公众号自动写作助手 - 热点扫描模块

## 📖 功能说明

自动扫描海外AI/营销资讯源，智能筛选适合"奥大曼的AI营销实验室"的选题。

## 🚀 快速开始

### 1. 安装依赖

```bash
cd C:\Users\WINDOWS\Documents\IssacWong\公众号自动写作助手
pip install -r requirements.txt
```

### 2. 运行热点扫描

```bash
python scripts/hot_topics_scanner.py
```

### 3. 查看结果

打开Obsidian，导航到：
```
公众号/00灵感池/海外热点_YYYYMMDD.md
```

## 📊 当前配置的资讯源

| 优先级 | 资讯源 | 类型 | 状态 |
|--------|--------|------|------|
| ⭐⭐⭐⭐⭐ | Product Hunt | AI工具发布 | ✅ 启用 |
| ⭐⭐⭐⭐⭐ | Hacker News | 技术讨论 | ✅ 启用 |
| ⭐⭐⭐⭐ | Reddit AI | AI讨论 | ✅ 启用 |
| ⭐⭐⭐⭐ | Reddit ML | 机器学习 | ✅ 启用 |
| ⭐⭐⭐ | TechCrunch AI | AI新闻 | ✅ 启用 |
| ⭐⭐⭐ | OpenAI Blog | 官方发布 | ✅ 启用 |

## ⚙️ 自定义配置

### 修改扫描时间范围

编辑 `scripts/hot_topics_scanner.py`:

```python
HOURS_AGO = 24  # 改成你想要的小时数
```

### 启用/禁用资讯源

编辑 `RSS_SOURCES` 配置:

```python
"The Verge AI": {
    "url": "...",
    "enabled": True  # 改成 True 启用
}
```

### 添加新的RSS源

```python
"新源名称": {
    "url": "https://example.com/feed.rss",
    "priority": 2,
    "category": "分类",
    "enabled": True
}
```

### 调整关键词筛选

编辑 `KEYWORDS` 配置，添加你关注的关键词。

## 📈 工作原理

1. **RSS抓取**: 从各个源获取最新文章
2. **时间过滤**: 只保留最近24小时的内容
3. **智能打分**:
   - 来源优先级分 (0-40分)
   - 关键词匹配分 (0-60分)
4. **自动保存**: 保存TOP 20到Obsidian灵感池

## 💡 后续功能规划

- [ ] 支持Twitter API获取精选账号推文
- [ ] 接入GLM-4进行更智能的选题筛选
- [ ] 自动生成文章初稿
- [ ] 定时任务（每天早上8点自动运行）

## 🔧 故障排查

### RSS解析失败
- 检查网络连接
- 某些RSS源可能暂时不可用，等待重试

### 没有找到符合条件的文章
- 增加扫描时间范围（HOURS_AGO）
- 调整关键词配置
- 降低评分阈值（score > 30）

## 📝 待办事项

- [ ] 测试热点扫描功能
- [ ] 根据测试结果优化关键词
- [ ] 添加更多RSS源
- [ ] 集成GLM-4进行智能摘要生成
