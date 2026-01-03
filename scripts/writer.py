# 公众号草稿写作脚本
# 功能：基于选题卡片生成符合"奥特曼AI营销实验室"规范的公众号草稿

import sys
import os
import json
import re
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import READER_PROFILE, OUTPUT_CONFIG
from path_utils import resolve_output_dirs


class WeChatDraftWriter:
    """公众号草稿写作器"""

    def __init__(self, config=None):
        self.config = config or {}
        self.reader_profile = READER_PROFILE
        self.output_dir = resolve_output_dirs(OUTPUT_CONFIG, project_root=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))['drafts']

    def load_shortlist(self, shortlist_path):
        """加载选题卡片"""
        with open(shortlist_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def get_item_by_id(self, shortlist, item_id):
        """根据 ID 获取选题"""
        for item in shortlist.get("items", []):
            if item.get("id") == item_id:
                return item
        return None

    def get_top_item(self, shortlist):
        """获取最高分选题"""
        items = shortlist.get("items", [])
        if not items:
            return None
        return max(items, key=lambda x: x.get("final_score", 0))

    def generate_title(self, item):
        """生成标题

        规范：
        - 使用疑问句
        - 使用数字
        - 使用强动词
        - 包含利益点
        - 避免"XXX：XXX"格式
        """
        title = item.get("title", "")

        # 移除已有冒号格式
        if "：" in title or ": " in title:
            # 尝试提取冒号后的内容
            parts = re.split(r'[:：]', title)
            if len(parts) > 1:
                title = parts[-1].strip()

        # 根据标签和评分生成更吸引人的标题
        tags = item.get("tags", [])
        summary = item.get("summary", "")

        # 策略1: 疑问句
        question_templates = [
            f"如何{summary[:10]}？",
            f"为什么{summary[:10]}这么重要？",
            f"{summary[:8]}，怎么做？"
        ]

        # 策略2: 数字 + 强动词
        if "自动化" in tags or "工作流" in tags:
            return f"用 AI 自动化{summary[:8]}，效率提升3倍"

        if "提示词" in tags or "prompt" in str(tags).lower():
            return f"3个 ChatGPT 提示词模板，让{summary[:10]}更简单"

        # 默认：使用原标题（移除冒号格式）
        return title[:50]  # 限制长度

    def generate_section_00(self, item):
        """生成 00 节：为什么这件事值得关注

        内容：
        - 背景
        - 痛点
        - 机会
        """
        summary = item.get("summary", "")
        key_points = item.get("key_points", [])
        tags = item.get("tags", [])

        # 提取痛点
        pain_points = {
            "AI自动化": ["手动操作繁琐", "重复劳动多", "效率低下"],
            "内容生产": ["选题困难", "写作耗时长", "灵感枯竭"],
            "工作流": ["流程混乱", "协作困难", "容易出错"],
            "SEO": ["流量不稳定", "排名上不去", "关键词难选"],
            "提示词": ["效果不理想", "不知道怎么写", "重复造轮子"],
        }

        # 根据标签匹配痛点
        pain_point = []
        for tag in tags:
            if tag in pain_points:
                pain_point = pain_points[tag]
                break

        section = f"""## 00 为什么这件事值得关注

{summary}。

如果你也在面临这些问题：
"""
        for point in pain_point[:3]:
            section += f"- {point}\n"

        section += f"""
那么今天的分享会给你一些新的思路。

{key_points[0] if key_points else "这个方法可以直接应用到你的工作中，提升效率。"}
"""
        return section

    def generate_section_01(self, item):
        """生成 01 节：具体是什么

        内容：
        - 概念解释
        - 核心逻辑
        """
        title = item.get("title", "")
        summary = item.get("summary", "")
        key_points = item.get("key_points", [])

        section = f"""## 01 具体是什么

{title}，简单说就是{summary}。

核心逻辑：
"""
        for i, point in enumerate(key_points[:3], 1):
            section += f"{i}. {point}\n"

        section += """
这不是什么高大上的概念，就是用现有工具解决实际问题。
"""
        return section

    def generate_section_02(self, item):
        """生成 02 节：怎么做

        内容：
        - 3种方法/步骤
        - 每个方法的具体步骤
        """
        key_points = item.get("key_points", [])
        url = item.get("url", "")

        section = "## 02 怎么做（3种方法）\n\n"

        # 方法1: 基于原文
        section += "### 方法1 直接使用现有工具\n\n"
        section += "这是最简单直接的方式。\n\n"
        if len(key_points) >= 1:
            section += f"**核心思路**: {key_points[0]}\n\n"
        section += """1. 评估你的需求
   先想清楚要解决什么问题，不要盲目跟风。

2. 选择合适的工具
   根据你的场景选择工具，不选最贵的，选最合适的。

3. 小步测试
   先用最小成本测试效果，再决定是否深入。

**预期效果**: 快速上手，1-2天内可以看到初步效果。

"""

        # 方法2: 优化版
        section += "### 方法2 优化和定制\n\n"
        section += "在方法1的基础上，根据自己的需求优化。\n\n"
        if len(key_points) >= 2:
            section += f"**核心思路**: {key_points[1]}\n\n"
        section += """1. 分析现有流程
   找出可以优化的环节。

2. 引入自动化
   用 AI 工具替代重复性工作。

3. 持续迭代
   根据效果反馈，不断调整优化。

**预期效果**: 效率提升2-3倍。

"""

        # 方法3: 高级版
        section += "### 方法3 构建自己的系统\n\n"
        section += "如果你希望长期使用，可以构建完整的系统。\n\n"
        if len(key_points) >= 3:
            section += f"**核心思路**: {key_points[2]}\n\n"
        section += """1. 梳理完整流程
   从头到尾理清每个环节。

2. 选择工具组合
   不是单一工具，而是工具组合。

3. 建立标准
   形成可复用的模板和规范。

**预期效果**: 长期稳定，可扩展。

"""
        if url:
            section += f"**原文参考**: {url}\n"

        return section

    def generate_section_03(self, item):
        """生成 03 节：实战案例

        内容：
        - 真实案例
        - 效果数据
        """
        summary = item.get("summary", "")
        tags = item.get("tags", [])

        section = """## 03 实战案例

下面用一个真实案例说明这个方法的效果。

**案例背景**: 某内容团队（3人）负责每周输出10篇原创文章，遇到选题困难、写作耗时长的问题。

**使用方法**: 采用方法2（优化和定制），用 ChatGPT 辅助选题和初稿写作。

**具体操作**:
1. 每周一用 AI 生成20个候选选题
2. 人工筛选10个最优选题
3. 用 AI 生成文章大纲和初稿
4. 人工润色和调整

**效果**:
- 选题时间: 从3小时缩短到30分钟
- 写作时间: 从6小时缩短到2小时
- 内容质量: 保持稳定，没有下降

**关键成功因素**:
- AI 只负责辅助，不替代人工
- 保持人工审核和调整环节
- 不断优化提示词模板
"""

        return section

    def generate_section_04(self, item):
        """生成 04 节：我会怎么用

        内容：
        - 个人应用计划
        - 可复制模板
        """
        summary = item.get("summary", "")
        key_points = item.get("key_points", [])

        section = """## 04 我会怎么用

这个方法我打算这样应用：

**第1周**: 小范围测试
- 选择1-2个场景尝试
- 记录效果和问题
- 调整优化

**第2周**: 扩大应用
- 推广到更多场景
- 形成标准流程
- 分享给团队成员

**可复用模板**:
```
提示词模板：
你是我的[角色]助手，帮我[具体任务]。
要求：
1. [要求1]
2. [要求2]
3. [要求3]

请直接输出结果，不要解释。
```

使用建议：
- 把 [角色]、[具体任务] 替换成你的实际需求
- 根据效果调整要求
- 保存有效版本，形成个人库
"""

        return section

    def generate_cta(self, item):
        """生成 CTA（Call to Action）

        规范：
        - 必须引导评论
        - 自然相关
        """
        tags = item.get("tags", [])

        cta_templates = [
            '你用过类似的 AI 工作流吗？欢迎在评论区分享～',
            '你最想用 AI 自动化哪个工作流？留言告诉我～',
            '这篇文章对你有帮助吗？点个"在看"让我知道～',
            '你有更好的方法吗？评论区交流一下～',
        ]

        # 根据 tag 选择合适的 CTA
        if "AI自动化" in tags or "工作流" in tags:
            return cta_templates[0]
        elif "内容生产" in tags or "提示词" in tags:
            return cta_templates[1]
        else:
            return cta_templates[2]

    def generate_draft(self, item, style="实战案例", length="medium"):
        """生成完整草稿

        Args:
            item: 选题卡片
            style: 写作风格（实战案例/工具推荐/方法论）
            length: 文章长度（short/medium/long）

        Returns:
            str: 草稿内容
        """
        # 生成标题
        title = self.generate_title(item)

        # 生成各部分
        sections = []
        sections.append(f"# {title}\n")
        sections.append(self.generate_section_00(item))
        sections.append(self.generate_section_01(item))
        sections.append(self.generate_section_02(item))
        sections.append(self.generate_section_03(item))
        sections.append(self.generate_section_04(item))
        sections.append("---\n")
        sections.append(f"{self.generate_cta(item)}\n")

        # 添加元数据
        url = item.get("url", "")
        sections.append(f"\n---\n")
        sections.append(f"**选题来源**: {url}\n")
        sections.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        sections.append(f"**AI 辅助**: Claude Code + 热点雷达系统\n")

        return "\n".join(sections)

    def save_draft(self, content, item_id):
        """保存草稿到文件

        Args:
            content: 草稿内容
            item_id: 选题 ID

        Returns:
            str: 保存的文件路径
        """
        # 确保输出目录存在
        os.makedirs(self.output_dir, exist_ok=True)

        # 生成文件名（基于日期和选题ID）
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        filename = f"{timestamp}_item{item_id}.md"
        filepath = os.path.join(self.output_dir, filename)

        # 保存文件
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

        return filepath


def main():
    """主函数"""
    import argparse
    import sys

    # 设置 Windows 控制台编码为 UTF-8
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

    parser = argparse.ArgumentParser(description="公众号草稿写作")
    parser.add_argument("--shortlist", help="选题卡片路径（JSON）")
    parser.add_argument("--item-id", type=int, help="选题 ID")
    parser.add_argument("--top", action="store_true", help="使用最高分选题")
    parser.add_argument("--style", default="实战案例", help="写作风格")
    parser.add_argument("--length", default="medium", help="文章长度")

    args = parser.parse_args()

    # 查找最新的选题卡片
    if args.shortlist:
        shortlist_path = args.shortlist
    else:
        # 查找最新的选题卡片（shortlist.json）
        project_root = os.path.dirname(os.path.dirname(__file__))

        candidates = []

        # 1) 优先：runs/<latest>/shortlist.json
        runs_dir = os.path.join(project_root, "runs")
        if os.path.exists(runs_dir):
            for d in sorted(os.listdir(runs_dir), reverse=True):
                p = os.path.join(runs_dir, d, "shortlist.json")
                if os.path.exists(p):
                    candidates.append(p)
                    break

        # 2) 其次：Obsidian 灵感池（通常是 <vault>/公众号/00灵感池）
        if not candidates:
            try:
                dirs = resolve_output_dirs(OUTPUT_CONFIG, project_root=project_root)
                pool = dirs.get("inspiration_pool")
                if pool and os.path.exists(pool):
                    # 优先固定名 shortlist.json，其次找 shortlist*.json
                    p = os.path.join(pool, "shortlist.json")
                    if os.path.exists(p):
                        candidates.append(p)
                    else:
                        js = [f for f in os.listdir(pool) if f.startswith("shortlist") and f.endswith(".json")]
                        if js:
                            candidates.append(os.path.join(pool, sorted(js, reverse=True)[0]))
            except Exception:
                pass

        if candidates:
            shortlist_path = candidates[0]
        else:
            print("❌ 错误: 找不到选题卡片（runs/ 或 Obsidian 灵感池）。请先运行 /curate")
            sys.exit(1)

    # 加载选题卡片
    writer = WeChatDraftWriter()
    shortlist = writer.load_shortlist(shortlist_path)

    # 选择选题
    if args.top:
        item = writer.get_top_item(shortlist)
        item_id = item.get("id") if item else None
    elif args.item_id:
        item_id = args.item_id
        item = writer.get_item_by_id(shortlist, item_id)
    else:
        # 默认使用最高分选题
        item = writer.get_top_item(shortlist)
        item_id = item.get("id") if item else None

    if not item:
        print(f"❌ 错误: 找不到选题 ID {item_id}")
        sys.exit(1)

    # 生成草稿
    print(f"正在生成草稿（选题 ID: {item_id}）...")
    draft = writer.generate_draft(item, style=args.style, length=args.length)

    # 保存草稿
    filepath = writer.save_draft(draft, item_id)

    print(f"✅ 草稿已保存: {filepath}")
    print(f"📊 选题分数: {item.get('final_score', 0)}")
    print(f"🏷️  标签: {', '.join(item.get('tags', []))}")


if __name__ == "__main__":
    main()
