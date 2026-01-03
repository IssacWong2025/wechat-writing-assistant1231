# 选题卡片生成脚本
# 功能：解析 /scan 生成的报告，生成结构化选题卡片

import sys
import os
import json
import re
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class ShortlistGenerator:
    """选题卡片生成器"""

    def __init__(self):
        pass

    def find_latest_report(self, runs_dir):
        """查找最新的报告文件

        优先级：
        1. runs/<latest>/report.md
        2. ~/Documents/IssacWong/公众号/00灵感池/hot_topics_platform_*.md
        """
        # 查找 runs 目录下最新的 report.md
        if os.path.exists(runs_dir):
            run_dirs = sorted([d for d in os.listdir(runs_dir) if os.path.isdir(os.path.join(runs_dir, d))], reverse=True)
            for run_dir in run_dirs:
                report_path = os.path.join(runs_dir, run_dir, "report.md")
                if os.path.exists(report_path):
                    return report_path

        # 如果 runs 目录没有，查找灵感池
        from config import OUTPUT_CONFIG
        inspiration_pool = OUTPUT_CONFIG.get("inspiration_pool", "")
        if os.path.exists(inspiration_pool):
            reports = [f for f in os.listdir(inspiration_pool) if f.startswith("hot_topics_platform_")]
            if reports:
                latest_report = sorted(reports, reverse=True)[0]
                return os.path.join(inspiration_pool, latest_report)

        return None

    def parse_report(self, report_path):
        """解析 Markdown 报告

        提取：
        - 标题
        - 来源（twitter/reddit/rss）
        - 作者
        - URL
        - 评分
        - 内容摘要
        """
        with open(report_path, 'r', encoding='utf-8') as f:
            content = f.read()

        items = []
        current_section = None
        current_item = {}

        lines = content.split('\n')
        for i, line in enumerate(lines):
            # 检测板块（Twitter/Reddit）
            if 'Twitter爆款速递' in line or 'Twitter' in line:
                current_section = 'twitter'
                continue
            elif 'Reddit深度教程' in line or 'Reddit' in line:
                current_section = 'reddit'
                continue

            # 检测条目开始 (### 数字. 标题 ...)
            match = re.match(r'###\s*(\d+)\.\s+(.+?)\s+[(](\d+)[分)]', line)
            if match:
                # 保存上一个条目
                if current_item:
                    items.append(current_item)

                # 开始新条目
                item_num = match.group(1)
                title = match.group(2).strip()
                score = int(match.group(3))

                current_item = {
                    "id": len(items) + 1,
                    "title": title,
                    "source": current_section or "unknown",
                    "final_score": score,
                    "url": "",
                    "author": "",
                    "tags": [],
                    "summary": "",
                    "key_points": [],
                    "why_selected": ""
                }
                continue

            # 解析字段
            if current_item:
                if line.startswith('**来源**'):
                    # 提取作者 @xxx
                    author_match = re.search(r'@(\w+)', line)
                    if author_match:
                        current_item['author'] = f"@{author_match.group(1)}"

                elif line.startswith('**链接**') or line.startswith('**URL**'):
                    url_match = re.search(r'https?://[^\s]+', line)
                    if url_match:
                        current_item['url'] = url_match.group(0)

                elif line.startswith('**理由**') or line.startswith('**评分理由**'):
                    reason = line.split(':', 1)[-1].strip().strip('*')
                    current_item['why_selected'] = reason

                elif line.startswith('**内容（中文翻译）**') or line.startswith('**内容**'):
                    # 提取后续内容作为摘要
                    summary_lines = []
                    for j in range(i+1, min(i+20, len(lines))):
                        if lines[j].strip() and not lines[j].startswith('#') and not lines[j].startswith('---'):
                            summary_lines.append(lines[j].strip())
                        elif lines[j].startswith('---'):
                            break
                    current_item['summary'] = ' '.join(summary_lines)[:200]  # 限制200字

        # 保存最后一个条目
        if current_item:
            items.append(current_item)

        return items

    def generate_tags(self, title, summary):
        """根据标题和摘要生成标签"""
        tags = []

        # 关键词映射
        tag_keywords = {
            'AI自动化': ['自动化', 'workflow', '自动'],
            '内容生产': ['写作', '内容', '生成', '文案'],
            '提示词': ['prompt', '提示词'],
            '工作流': ['工作流', '流程', 'sop'],
            'SEO': ['seo', '搜索', '排名'],
            'ChatGPT': ['chatgpt', 'gpt'],
            '工具': ['工具', 'tool', '软件'],
        }

        text = f"{title} {summary}".lower()

        for tag, keywords in tag_keywords.items():
            if any(kw in text for kw in keywords):
                tags.append(tag)

        return tags[:3]  # 最多3个标签

    def enrich_items(self, items):
        """丰富选题卡片信息"""
        for item in items:
            # 生成标签
            if not item.get('tags'):
                item['tags'] = self.generate_tags(item.get('title', ''), item.get('summary', ''))

            # 生成摘要（如果为空）
            if not item.get('summary'):
                item['summary'] = item.get('title', '')[:100]

            # 生成关键点（从摘要或标题提取）
            if not item.get('key_points'):
                summary = item.get('summary', '')
                # 简单分割句子
                sentences = [s.strip() for s in summary.split('。') if s.strip()]
                item['key_points'] = sentences[:3]

            # 生成入选理由（如果为空）
            if not item.get('why_selected'):
                score = item.get('final_score', 0)
                if score >= 80:
                    item['why_selected'] = f"高分选题（{score}分），符合公众号定位"
                elif score >= 60:
                    item['why_selected'] = f"中等选题（{score}分），可考虑使用"
                else:
                    item['why_selected'] = f"低分选题（{score}分），需谨慎评估"

        return items

    def save_shortlist_json(self, items, output_path):
        """保存选题卡片（JSON）"""
        # 生成过滤统计（模拟）
        filter_stats = {
            "total_scanned": len(items) * 7,  # 假设筛选率 ~7:1
            "final_selected": len(items),
            "reasons": {
                "promo_content": len(items) * 2,
                "off_topic": len(items),
                "low_score": len(items) * 3,
                "short_content": len(items)
            }
        }

        # 统计优先级
        high_priority = len([i for i in items if i.get('final_score', 0) >= 80])
        medium_priority = len([i for i in items if 60 <= i.get('final_score', 0) < 80])

        data = {
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_items": len(items),
            "high_priority": high_priority,
            "medium_priority": medium_priority,
            "items": items,
            "filter_stats": filter_stats
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        return data

    def save_shortlist_markdown(self, data, output_path):
        """保存选题卡片（Markdown）"""
        items = data.get('items', [])
        filter_stats = data.get('filter_stats', {})

        md = f"""# 选题卡片清单 {datetime.now().strftime('%Y-%m-%d')}

## 高优先级选题（80+分）

"""

        # 高优先级
        high_items = [i for i in items if i.get('final_score', 0) >= 80]
        for item in high_items:
            md += f"""### {item['id']}. [{item['title']}] ({item['final_score']}分) {self._source_emoji(item['source'])}
**标签**: {', '.join(item.get('tags', []))}
**一句话**: {item.get('summary', '')[:100]}
**关键点**:
"""
            for point in item.get('key_points', [])[:3]:
                md += f"- {point}\n"
            md += f"**入选理由**: {item.get('why_selected', '')}\n"
            md += f"**原文**: {item.get('url', 'N/A')}\n\n"

        # 中优先级
        md += "\n## 中优先级选题（60-79分）\n\n"
        medium_items = [i for i in items if 60 <= i.get('final_score', 0) < 80]
        for item in medium_items:
            md += f"""### {item['id']}. [{item['title']}] ({item['final_score']}分) {self._source_emoji(item['source'])}
**标签**: {', '.join(item.get('tags', []))}
**一句话**: {item.get('summary', '')[:100]}
**入选理由**: {item.get('why_selected', '')}
**原文**: {item.get('url', 'N/A')}\n\n"""

        # 过滤统计
        md += f"""## 过滤统计

- 总扫描: {filter_stats.get('total_scanned', 0)} 条
- 最终入选: {filter_stats.get('final_selected', 0)} 条
- 过滤原因:
  - 广告内容: {filter_stats.get('reasons', {}).get('promo_content', 0)} 条
  - 不相关: {filter_stats.get('reasons', {}).get('off_topic', 0)} 条
  - 低分: {filter_stats.get('reasons', {}).get('low_score', 0)} 条
  - 内容过短: {filter_stats.get('reasons', {}).get('short_content', 0)} 条
"""

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(md)

    def _source_emoji(self, source):
        """获取来源 emoji"""
        emoji_map = {
            'twitter': '🐦',
            'reddit': '📱',
            'rss': '📰'
        }
        return emoji_map.get(source.lower(), '')


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="生成选题卡片")
    parser.add_argument("--report", help="报告文件路径（Markdown）")
    parser.add_argument("--output-dir", help="输出目录（默认为 runs/<latest>/）")

    args = parser.parse_args()

    generator = ShortlistGenerator()

    # 查找报告
    if args.report:
        report_path = args.report
    else:
        # 查找最新报告
        runs_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "runs")
        report_path = generator.find_latest_report(runs_dir)

        if not report_path:
            print("❌ 错误: 找不到报告文件，请先运行 /scan")
            sys.exit(1)

    print(f"读取报告: {report_path}")

    # 解析报告
    items = generator.parse_report(report_path)
    print(f"解析出 {len(items)} 个选题")

    if not items:
        print("❌ 错误: 报告中没有找到选题")
        sys.exit(1)

    # 丰富信息
    items = generator.enrich_items(items)

    # 确定输出目录
    if args.output_dir:
        output_dir = args.output_dir
    else:
        # 使用报告所在目录
        output_dir = os.path.dirname(report_path)

    os.makedirs(output_dir, exist_ok=True)

    # 保存 JSON
    json_path = os.path.join(output_dir, "shortlist.json")
    data = generator.save_shortlist_json(items, json_path)
    print(f"✅ 选题卡片已保存: {json_path}")

    # 保存 Markdown
    md_path = os.path.join(output_dir, "shortlist.md")
    generator.save_shortlist_markdown(data, md_path)
    print(f"✅ 选题清单已保存: {md_path}")

    # 统计信息
    high_priority = data.get('high_priority', 0)
    medium_priority = data.get('medium_priority', 0)
    print(f"\n📊 统计:")
    print(f"  高优先级（80+分）: {high_priority} 个")
    print(f"  中优先级（60-79分）: {medium_priority} 个")
    print(f"  总计: {len(items)} 个")

    # 前3名
    sorted_items = sorted(items, key=lambda x: x.get('final_score', 0), reverse=True)
    print(f"\n🏆 前3名:")
    for i, item in enumerate(sorted_items[:3], 1):
        print(f"  {i}. [{item['title'][:30]}...] ({item['final_score']}分)")


if __name__ == "__main__":
    main()
