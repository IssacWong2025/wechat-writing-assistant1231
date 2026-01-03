# 公众号热点收集工具 - 核心文件说明

## 项目概述
这是一个面向微信公众号运营者的AI辅助热点收集工具，从Reddit、Twitter、RSS等平台收集高价值内容，并使用GLM4进行智能评分和筛选。

## 核心功能
1. **多平台内容获取**：Reddit、Twitter（通过x.ai Grok API）、RSS
2. **智能质量过滤**：硬过滤（关键词/域名/内容长度） + LLM评分
3. **分平台管理**：不同平台使用不同的评分策略
4. **内容翻译**：自动将英文内容翻译成中文
5. **手动反馈系统**：用户可对生成内容进行评分，帮助系统学习偏好

## 文件结构

### 根目录核心文件

#### 1. scanner_final_v2.py（主脚本）
- **功能**：主扫描脚本，协调整个内容收集和评分流程
- **关键流程**：
  ```
  1. fetch_all_content() - 从各平台获取原始数据
  2. process_by_platform() - 分平台处理
     - Reddit/RSS: 硬过滤 -> URL去重 -> GLM4评分 -> 筛选
     - Twitter: 硬过滤 -> 语义去重 -> Twitter评分 -> 筛选
  3. generate_markdown_report() - 生成分板块Markdown报告
  ```
- **核心改进**：
  - P0: 硬过滤在LLM评分前执行（提升效率）
  - P1: Twitter语义去重（避免相似内容）
  - P1: 添加内容翻译功能
  - P2: 公众号定位配置到评分系统

#### 2. config.py（配置文件）
- **GLM4_CONFIG**：GLM-4 API配置（api_key从环境变量读取）
- **REDDIT_CONFIG**：Reddit数据源配置（subreddits、代理等）
- **XAI_CONFIG**：x.ai Grok API配置（用于Twitter搜索）
- **TWITTER_EXPERTS**：专家账号列表（用于追踪特定用户）
- **TWITTER_HYBRID_CONFIG**：Twitter混合模式配置（关键词+专家）
- **READER_PROFILE**：公众号定位描述（影响LLM评分标准）
- **CONTENT_FILTER_CONFIG**：硬过滤规则（关键词、域名白名单/灰名单）

#### 3. config_tool.py（配置GUI工具）
- **功能**：Streamlit图形界面，用于修改配置和手动评分反馈
- **主要页面**：
  - 🔧 基础配置：Reddit、Twitter、RSS设置
  - 📝 手动评分反馈：对生成的报告进行人工评分
  - 📊 AI概况分析：使用GLM4生成内容摘要
  - 🗂️ 配置管理：导入/导出配置
- **关键函数**：
  - `parse_report_content()` - 解析Markdown报告，提取内容项
  - `show_feedback_page()` - 显示评分界面

#### 4. feedback_tool.py（反馈工具）
- **功能**：独立的手动反馈工具（已被集成到config_tool.py）

### scripts目录核心模块

#### 1. data_sources.py（数据源获取）
- **RedditFetcher**：无需API，直接爬取公开JSON接口
- **RSSFetcher**：使用feedparser解析RSS feeds
- **filter_by_time()**：统一时间过滤（支持GMT和ISO格式）
- **关键改进**：
  - 修复Twitter时间解析（支持GMT格式）
  - 添加Reddit评论情感分析

#### 2. filters.py（质量过滤模块）
- **ContentFilter类**：硬过滤器
  - 检测自推/广告语言（"I built", "we launched"等）
  - 检测反馈请求（"looking for feedback"等）
  - 检测带货内容（"earn in USD"等）
  - 域名白名单/灰名单机制
  - 短内容过滤（Reddit < 150字符）
- **TwitterDeduplicator类**：语义去重器
  - 精确去重（基于文本hash）
  - 语义去重（基于difflib相似度，阈值0.9）
  - **已禁用域名活动检测**（会导致过度去重）

#### 3. glm_scorer.py（GLM4评分器 - Reddit/RSS）
- **评分维度**：
  1. 实用性（40%）：操作步骤、工具推荐、可复用性
  2. 时效性（20%）：发布时间、趋势热度
  3. 相关性（30%）：与目标读者的匹配度
  4. **广告嫌疑（10%）：负向指标，明显广告扣分**
- **改进**：
  - 添加"ad_suspicion"维度替代"popularity"
  - 实现惩罚系统（明显广告扣20分，可能软广扣10分）
  - 默认READER_PROFILE fallback值

#### 4. twitter_scorer.py（Twitter评分器）
- **评分维度**：
  1. 快速价值（35%）：可直接拿来用的技巧/工具
  2. 爆款潜力（25%）：话题热度、讨论价值
  3. 权威性（20%）：作者影响力、账号认证
  4. 互动质量（20%）：点赞/转发/评论质量
  5. **公众号定位匹配度（20%）：与AI营销工作流的匹配度**
- **关键改进**：
  - 新增"account_match"维度（20%权重）
  - **硬阈值**：account_match < 60 直接淘汰
  - 权重调整为5个维度

#### 5. twitter_hybrid.py（Twitter混合获取器）
- **功能**：使用x.ai Grok API搜索Twitter
- **双模式**：
  - 关键词搜索：搜索指定关键词的热门推文
  - 专家追踪：追踪特定专家的最新推文
- **Grok API调用**：
  - 使用x_search工具搜索
  - 返回JSON格式的推文数据
  - 包含：text, likes, retweets, url, created_at等

#### 6. twitter_grok.py（Grok API封装）
- **功能**：x.ai Grok API的底层封装

## 核心改进点总结

### P0: 硬过滤（高优先级）
- ✅ 在LLM评分前执行，提升效率
- ✅ 基于关键词/域名的可解释过滤
- ✅ 过滤统计输出（显示过滤原因分布）

### P1: Twitter语义去重（高优先级）
- ✅ 使用difflib.SequenceMatcher计算相似度
- ✅ 阈值可配置（默认0.9）
- ✅ 保留第一条，去除后续相似内容

### P1: Twitter营销内容过滤（高优先级）
- ✅ 账号匹配度维度（20%权重）
- ✅ 硬阈值：匹配度<60直接淘汰
- ✅ 基于READER_PROFILE的评分标准

### P1: Reddit自推检测（高优先级）
- ✅ 广告嫌疑维度（10%权重）
- ✅ 惩罚系统：明显广告-20分，软广-10分
- ✅ 关键词+域名灰名单检测

### P2: 公众号定位配置（中优先级）
- ✅ READER_PROFILE配置项
- ✅ 传递给所有LLM评分器
- ✅ 默认值防止空配置

### P2: 内容翻译（中优先级）
- ✅ translate_to_chinese()函数
- ✅ Twitter: 500字符截断 + 翻译
- ✅ Reddit: 800字符截断 + 翻译
- ✅ 使用GLM4 API，保持专业术语

### P2: 手动反馈系统（中优先级）
- ✅ feedback_tool.py独立工具
- ✅ 集成到config_tool.py GUI
- ✅ 保存到JSONL格式
- ✅ 统计分析功能

## 配置文件说明

### .env文件（敏感信息）
```
GLM4_API_KEY=xxx  # GLM-4 API密钥（用于评分+翻译）
XAI_API_KEY=xxx   # x.ai Grok API密钥（用于Twitter搜索）
```

### 数据流
```
1. 数据源获取（data_sources.py）
   ↓
2. 时间过滤（filter_by_time）
   ↓
3. 硬过滤（filters.py -> prefilter_items）
   ↓
4. 去重（filters.py -> deduplicate_twitter）
   ↓
5. LLM评分（glm_scorer.py / twitter_scorer.py）
   ↓
6. 筛选（按min_score和max_items）
   ↓
7. 翻译（translate_to_chinese）
   ↓
8. 生成报告（format_twitter_item / format_reddit_item）
```

## 依赖项
- requests：HTTP请求
- feedparser：RSS解析
- streamlit：GUI界面
- python-dotenv：环境变量加载
- difflib：相似度计算（标准库）

## 运行方式
```bash
# 1. 配置API密钥（在GUI中或直接编辑.env）
# 2. 运行主脚本
python scanner_final_v2.py

# 或使用GUI配置
streamlit run config_tool.py
```

## 已知问题
1. **Twitter时间解析**：GMT格式支持已添加，但需测试
2. **域名活动去重**：已禁用（会过度去重）
3. **Reddit代理**：需要确保代理（1080端口）正常运行
4. **翻译功能**：需要有效的GLM4_API_KEY

## 下一步开发建议
1. 使用反馈数据调整评分权重
2. 添加更多数据源（LinkedIn、YouTube等）
3. 实现自动选题功能
4. 添加内容质量监控
5. 支持多账号管理
