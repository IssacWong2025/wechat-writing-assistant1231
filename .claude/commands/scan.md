# /scan: 热点扫描命令

你是一个热点扫描专家。请执行以下步骤来扫描 Reddit、Twitter、RSS 的热点内容。

## 执行步骤

1. **检查环境和配置**
   ```bash
   # 检查项目根目录（假设已在此目录）
   pwd

   # 检查 .env 文件是否存在
   ls -la .env

   # 检查 API keys 是否设置
   grep -E "GLM4_API_KEY|XAI_API_KEY" .env
   ```

2. **创建运行目录**
   ```bash
   # 创建今日运行目录
   mkdir -p runs/$(date +%Y%m%d)
   ```

3. **运行主扫描脚本**
   ```bash
   # 运行扫描
   python scanner_final_v2.py
   ```

4. **检查输出**
   ```bash
   # 查看运行目录
   ls -la runs/$(date +%Y%m%d)/

   # 查看最新报告（如果在灵感池）
   ls -lt $(python -c "from config import OUTPUT_CONFIG; print(OUTPUT_CONFIG.get('inspiration_pool', '.'))")/hot_topics_platform_*.md 2>/dev/null | head -1
   ```

5. **展示关键统计**
   - 总扫描数量
   - 各平台获取数量
   - 过滤后保留数量
   - 最终入选数量

## 输出位置

- **Markdown 报告**: 从 `config.py` 的 `OUTPUT_CONFIG["inspiration_pool"]` 读取（默认为 Obsidian vault）
- **原始数据备份**: `runs/$(date +%Y%m%d)/raw_*.json`
- **评分后数据**: `runs/$(date +%Y%m%d)/scored_*.json`

## 注意事项

- 确保 GLM4_API_KEY 已设置（必需）
- 如需扫描 Twitter，确保 XAI_API_KEY 已设置
- Reddit 扫描可能需要代理（检查 config.py 中 REDDIT_CONFIG）
- 扫描过程中会显示各阶段过滤数量，请关注是否有异常

## 常见问题

- 如果提示 "GLM4_API_KEY 未设置"，请检查 .env 文件
- 如果 Twitter 扫描失败，可能是 XAI_API_KEY 未设置或 API 限流
- 如果 Reddit 扫描失败，可能是代理未启动

## 完成后

扫描完成后，告诉用户：
1. 扫描了哪些平台
2. 获取了多少条内容
3. 最终保留了多少条
4. 下一步可以运行 `/curate` 生成选题卡片
