# Claude Code 交付清单（修复版 v1.2 (Obsidian 集成)）

## 本次新增/修改文件列表

### Skill 文件 (.claude/skills/wechat-hot-topic-radar/)
- `.claude/skills/wechat-hot-topic-radar/SKILL.md` - Skill 定义（已优化 allowed-tools）
- `.claude/skills/wechat-hot-topic-radar/reference.md` - 公众号定位与写作规范
- `.claude/skills/wechat-hot-topic-radar/operations.md` - 操作手册
- `.claude/skills/wechat-hot-topic-radar/config_contract.md` - 配置契约

### Command 文件 (.claude/commands/)
- `.claude/commands/scan.md` - 热点扫描命令
- `.claude/commands/curate.md` - 选题卡片生成命令
- `.claude/commands/write.md` - 公众号草稿写作命令
- `.claude/commands/qc.md` - 质量检查命令
- `.claude/commands/refresh_mp_snapshot.md` - 公众号后台快照命令（低频手动触发）

### 脚本文件 (scripts/)
- `scripts/writer.py` - 草稿写作脚本（已修复双引号嵌套、小标题冒号格式）
- `scripts/quality_check.py` - 质量检查脚本（已移除硬编码路径）
- `scripts/curate.py` - 选题卡片生成脚本（新增）

### 文档
- `USAGE.md` - Claude Code 使用指南（已移除硬编码路径）
- `MANIFEST.md` - 本文件

## 修复内容（v1.0 → v1.1）

### P0 修复
1. ✅ 修复 writer.py 的双引号嵌套语法错误
2. ✅ 移除所有硬编码绝对路径
3. ✅ /write.md 和 /qc.md 改为实际调用脚本
4. ✅ writer 生成文章的小标题不得使用 "XXX：XXX" 冒号格式

### P1 修复
5. ✅ quality_check.py 从 config.py 读取草稿目录
6. ✅ 新增 scripts/curate.py

### 安全与工程规范
7. ✅ 优化 SKILL.md 的 allowed-tools
8. ✅ 所有可变参数从 config.py 读取

## 命令说明

### /scan
调用: `python scanner_final_v2.py`

### /curate
调用: `python scripts/curate.py`

### /write
调用: `python scripts/writer.py --top`

### /qc
调用: `python scripts/quality_check.py`

### /refresh_mp_snapshot
⚠️ 低频手动触发，仅限用户明确执行时运行

## 端到端验证

### 编译验证
```bash
python -m py_compile scripts/writer.py scripts/quality_check.py scripts/curate.py
# ✅ 所有脚本编译通过
```

### 工作流验证
```bash
/scan      # python scanner_final_v2.py
/curate    # python scripts/curate.py
/write --top  # python scripts/writer.py --top
/qc        # python scripts/quality_check.py
```

## 生成时间

2026-01-03（v1.2 Obsidian 集成修复版）

## 修复总结

1. 语法错误修复
2. 硬编码路径移除
3. 脚本调用实现
4. 格式规范修复
5. 新增 curate.py
6. 安全规范优化

所有修复均经过验证，可正常端到端运行。
