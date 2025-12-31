# Twitter数据获取配置指南 - 使用xAI Grok API

## 🎯 方案对比

### ❌ Twitter官方API（不推荐）
- 需要申请Twitter开发者账号
- 免费版限制1500条/月
- 审核严格，不易通过
- **当前状态**: 已禁用

### ✅ xAI Grok API（推荐）
- **无需Twitter API Key**
- 注册即可使用
- 通过xAI的`x_search`工具搜索Twitter
- 数据经过Grok智能筛选
- **当前状态**: 需要配置API Key

---

## 🚀 启用步骤

### 1. 获取xAI API Key

1. 访问 https://console.x.ai/
2. 注册/登录账号
3. 进入API Keys页面
4. 创建新的API Key
5. 复制API Key

### 2. 配置到项目

编辑 `config.py` 文件：

```python
# 找到XAI_CONFIG部分
XAI_CONFIG = {
    "enabled": True,  # 改为True启用
    "api_key": "你的xAI_API_Key",  # 粘贴你的API Key
    "model": "grok-4-1-fast-reasoning",
    "base_url": "https://api.x.ai/v1/responses"
}
```

### 3. 自定义搜索关键词（可选）

编辑 `TWITTER_KEYWORDS` 列表：

```python
TWITTER_KEYWORDS = [
    # AI工具相关
    "ChatGPT prompt",
    "AI automation",
    "productivity AI",

    # 添加你自己的关键词
    "你的关键词1",
    "你的关键词2",
]
```

### 4. 调整搜索参数（可选）

```python
TWITTER_SEARCH_CONFIG = {
    "hours_ago": 24,  # 搜索最近24小时
    "min_likes": 30,  # 最小点赞数
    "min_views": 10000,  # 最小浏览量
    "max_results": 10  # 每个关键词最多获取10条
}
```

---

## 📊 工作原理

```
用户请求
    ↓
xAI Grok API (grok-4-1-fast-reasoning)
    ↓
x_search 工具搜索Twitter
    ↓
Grok智能筛选（点赞≥30，浏览≥10000）
    ↓
返回排序后的结果（按点赞从高到低）
    ↓
保存到Obsidian灵感池
```

---

## 🎯 优势分析

| 特性 | Twitter官方API | xAI Grok API |
|------|---------------|--------------|
| **API Key获取** | ❌ 困难（企业审核） | ✅ 容易（开放注册） |
| **免费额度** | ❌ 1500条/月 | ✅ 更慷慨 |
| **搜索功能** | ❌ 需要额外API | ✅ 内置x_search工具 |
| **智能筛选** | ❌ 需要自己实现 | ✅ Grok自动筛选 |
| **数据质量** | ✅ 原始数据 | ✅ AI理解后筛选 |
| **成本** | 免费版有限制 | 按使用量计费 |

---

## 💡 使用建议

### 关键词选择技巧

1. **工具类**: "ChatGPT prompt", "AI automation"
2. **场景类**: "productivity hack", "workflow"
3. **问题类**: "SEO tips", "marketing automation"

### 评分阈值调整

```python
TWITTER_SEARCH_CONFIG = {
    "min_likes": 50,  # 提高到50获取更高质量
    "min_views": 50000,  # 提高到5万获取爆款内容
}
```

### 运行频率建议

- 每天1-2次（早上8点，晚上8点）
- 避免频繁调用消耗API额度

---

## 🧪 测试配置

配置完成后，可以测试：

```bash
cd "C:\Users\Administrator\Documents\IssacWong\公众号自动写作助手"
python scripts/twitter_grok.py
```

记得先在脚本中填入你的API Key：

```python
API_KEY = "你的_xai_api_key_here"
```

---

## 📝 预期结果

启用后，每次扫描会额外获取：

- 10个关键词 × 10条 = 约100条Twitter内容
- 经过Grok筛选（点赞≥30）
- 按热度排序
- 高质量的实用内容

**总数据量提升**：
```
当前: Reddit 220条 + RSS 883条 = 1103条
启用Twitter后: 1103条 + 100条 = 1203条 (+9%)
```

---

## ⚠️ 注意事项

1. **API费用**: xAI按使用量计费，建议监控用量
2. **API限额**: 注意xAI的速率限制
3. **数据延迟**: Grok搜索可能有几分钟延迟
4. **关键词质量**: 好的关键词比数量更重要

---

## 🔧 故障排查

### 问题1: API调用失败
```
错误: API调用失败: HTTP 401
解决: 检查API Key是否正确
```

### 问题2: 没有返回数据
```
错误: 共获取 0 条推文
解决: 降低min_likes阈值（30→10）
```

### 问题3: 解析失败
```
错误: 解析响应失败
解决: 检查xAI API响应格式是否改变
```

---

## 📚 参考链接

- xAI官网: https://x.ai/
- API文档: https://docs.x.ai/
- API控制台: https://console.x.ai/

---

*配置指南 - 最后更新: 2025-12-31*
