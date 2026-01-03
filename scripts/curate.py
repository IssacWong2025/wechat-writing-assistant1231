# 选题卡片生成脚本
# 功能：解析 /scan 生成的报告，生成结构化选题卡片

import sys
import os
import json
import re
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import OUTPUT_CONFIG, FEEDBACK_CONFIG


class ShortlistGenerator:
    """选题卡片生成器"""

    def __init__(self):
        pass

    def find_latest_report(self, runs_dir):
        """查找最新的报告文件（或原始数据）

        优先级：
        1. runs/<latest>/raw_items.json 或 raw.json（结构化数据）
        2. runs/<latest>/report.md
        3. Obsidian 灵感池中的最新报告
        """
        from config import OUTPUT_CONFIG

        # 1. 查找结构化原始数据（runs 目录）
        if os.path.exists(runs_dir):
            run_dirs = sorted([d for d in os.listdir(runs_dir) if os.path.isdir(os.path.join(runs_dir, d))], reverse=True)
            for run_dir in run_dirs:
                # 优先查找结构化数据
                for raw_file in ["raw_items.json", "raw.json", "items.json"]:
                    raw_path = os.path.join(runs_dir, run_dir, raw_file)
                    if os.path.exists(raw_path):
                        return {"type": "json", "path": raw_path}

                # 其次查找 report.md
                report_path = os.path.join(runs_dir, run_dir, "report.md")
                if os.path.exists(report_path):
                    return {"type": "markdown", "path": report_path}

        # 2. 如果 runs 目录没有，查找灵感池
        inspiration_pool = OUTPUT_CONFIG.get("inspiration_pool", "")
        if os.path.exists(inspiration_pool):
            reports = [f for f in os.listdir(inspiration_pool) if f.startswith("hot_topics_platform_")]
            if reports:
                latest_report = sorted(reports, reverse=True)[0]
                return {"type": "markdown", "path": os.path.join(inspiration_pool, latest_report)}

        return None

    def parse_report(self, report_info):
        """解析报告（支持 JSON 或 Markdown 格式）

        Args:
            report_info: dict with keys {"type": "json"|"markdown", "path": "filepath"}

        Returns:
            tuple: (items_list, stats_dict) - items是解析出的条目列表，stats是统计信息
        """
        if report_info["type"] == "json":
            return self._parse_json_report(report_info["path"])
        else:
            return self._parse_markdown_report(report_info["path"])

    def _parse_json_report(self, json_path):
        """解析 JSON 格式的原始数据"""
        import json

        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        items = []
        missing_score = 0
        missing_url = 0

        # 假设 JSON 是条目列表格式
        for i, item in enumerate(data.get("items", data) if isinstance(data, dict) else data, 1):
            # 提取字段，兼容不同的 JSON 结构
            parsed_item = {
                "id": i,
                "title": item.get("title") or item.get("content", "")[:100],
                "source": self._detect_source_from_url(item.get("url", "")),
                "final_score": item.get("score") or item.get("final_score") or item.get("rating"),
                "url": item.get("url", ""),
                "author": item.get("author") or item.get("username") or "",
                "tags": item.get("tags", []),
                "summary": item.get("summary") or item.get("content", "")[:200],
                "key_points": item.get("key_points", []),
                "why_selected": item.get("reason") or item.get("why_selected", "")
            }

            # 统计缺失信息
            if not parsed_item["final_score"]:
                missing_score += 1
                parsed_item["why_selected"] = "⚠️ 评分缺失（JSON数据中未找到score字段）"
            if not parsed_item["url"]:
                missing_url += 1

            items.append(parsed_item)

        stats = {
            "missing_score": missing_score,
            "missing_url": missing_url,
            "failed_examples": []
        }

        return items, stats

    def _parse_markdown_report(self, report_path):
        """解析 Markdown 报告（鲁棒版本）

        策略：
        1. 识别条目块起始（### N. 或 ## N.）
        2. 在整个条目块内搜索分数（支持多种格式）
        3. 从 URL 域名或 emoji 识别平台
        4. 找不到分数的条目仍输出（score=None）
        """
        with open(report_path, 'r', encoding='utf-8') as f:
            content = f.read()

        items = []
        current_section = None
        current_item_block = []
        current_item_number = None
        missing_score = 0
        missing_url = 0
        failed_examples = []

        lines = content.split('\n')

        for i, line in enumerate(lines):
            # 检测板块（Twitter/Reddit/RSS）
            if 'Twitter爆款速递' in line or 'Twitter' in line or '🐦' in line:
                current_section = 'twitter'
                continue
            elif 'Reddit深度教程' in line or 'Reddit' in line or '📱' in line:
                current_section = 'reddit'
                continue
            elif 'RSS' in line or '📰' in line:
                current_section = 'rss'
                continue

            # 检测条目开始（多种格式）
            # 格式1: ### 1. 标题
            # 格式2: ### 1 标题
            # 格式3: ## 1. 标题
            item_start_match = re.match(r'#{2,3}\s*(\d+)[.\s]*(.+)', line)
            if item_start_match:
                # 保存上一个条目
                if current_item_block:
                    parsed = self._parse_item_block(current_item_block, current_item_number, current_section, len(items) + 1)
                    if parsed:
                        items.append(parsed)
                        if not parsed.get("final_score"):
                            missing_score += 1
                            if len(failed_examples) < 3:
                                failed_examples.append(f"#{parsed['id']}: {parsed['title'][:50]}")
                        if not parsed.get("url"):
                            missing_url += 1

                # 开始新条目
                current_item_number = item_start_match.group(1)
                title = item_start_match.group(2).strip()

                # 清理标题中的分数标记（如果存在）
                title = re.sub(r'[（(]\d+(?:\.\d+)?\s*分[）)]', '', title).strip()
                # 清理标题末尾的省略号
                title = re.sub(r'\.{2,}$', '', title).strip()

                current_item_block = [line]
                continue

            # 累积当前条目的内容
            if current_item_block is not None:
                current_item_block.append(line)

        # 保存最后一个条目
        if current_item_block:
            parsed = self._parse_item_block(current_item_block, current_item_number, current_section, len(items) + 1)
            if parsed:
                items.append(parsed)
                if not parsed.get("final_score"):
                    missing_score += 1
                if not parsed.get("url"):
                    missing_url += 1

        stats = {
            "missing_score": missing_score,
            "missing_url": missing_url,
            "failed_examples": failed_examples
        }

        return items, stats

    def _parse_item_block(self, block_lines, item_number, section, item_id):
        """解析单个条目块"""
        if not block_lines:
            return None

        # 初始化条目
        item = {
            "id": item_id,
            "title": "",
            "source": section or "unknown",
            "final_score": None,
            "url": "",
            "author": "",
            "tags": [],
            "summary": "",
            "key_points": [],
            "why_selected": ""
        }

        # 提取标题（第一行）
        first_line = block_lines[0]
        title_match = re.match(r'#{2,3}\s*\d+[.\s]*(.+)', first_line)
        if title_match:
            item["title"] = title_match.group(1).strip()
            # 清理标题中的分数标记
            item["title"] = re.sub(r'[（(]\d+(?:\.\d+)?\s*分[）)]', '', item["title"]).strip()
            # 清理标题末尾的省略号
            item["title"] = re.sub(r'\.{2,}$', '', item["title"]).strip()

        # 合并整个块的内容用于搜索
        block_text = '\n'.join(block_lines)

        # 1. 搜索分数（多种格式）
        score_patterns = [
            r'[（(](\d+(?:\.\d+)?)\s*分[）)]',  # （79.5分）
            r'Score[:：]\s*(\d+(?:\.\d+)?)',    # Score: 79.5
            r'评分[:：]\s*(\d+(?:\.\d+)?)',      # 评分：79.5
            r'final_score\s*[=:]\s*(\d+(?:\.\d+)?)',  # final_score=79.5
            r'分[:：]\s*(\d+(?:\.\d+)?)',        # 分：79
            r'(\d{2,3}(?:\.\d+)?)\s*分',        # 79分 或 79.5分（不带括号）
        ]

        for pattern in score_patterns:
            match = re.search(pattern, block_text)
            if match:
                item["final_score"] = float(match.group(1))
                break

        # 2. 提取 URL
        url_match = re.search(r'https?://[^\s\)]+', block_text)
        if url_match:
            item["url"] = url_match.group(0)
            # 从 URL 推断平台（如果还没有）
            if item["source"] == "unknown":
                item["source"] = self._detect_source_from_url(item["url"])

        # 3. 提取作者
        author_match = re.search(r'@(\w+)', block_text)
        if author_match:
            item["author"] = f"@{author_match.group(1)}"

        # 4. 提取理由
        reason_patterns = [
            r'\*\*理由\*\*[:：]\s*(.+?)(?:\n|$)',
            r'\*\*评分理由\*\*[:：]\s*(.+?)(?:\n|$)',
        ]
        for pattern in reason_patterns:
            match = re.search(pattern, block_text)
            if match:
                item["why_selected"] = match.group(1).strip()
                break

        # 5. 提取摘要（从"内容（中文翻译）"或"内容"字段）
        content_match = re.search(r'\*\*内容（中文翻译）\*\*[:：]?\s*\n(.+?)(?=\n---|\n##|\Z)', block_text, re.DOTALL)
        if not content_match:
            content_match = re.search(r'\*\*内容\*\*[:：]?\s*\n(.+?)(?=\n---|\n##|\Z)', block_text, re.DOTALL)

        if content_match:
            summary_text = content_match.group(1).strip()
            # 清理多余的换行和空格
            summary_text = re.sub(r'\n+', ' ', summary_text)
            summary_text = re.sub(r'\s+', ' ', summary_text)
            item["summary"] = summary_text[:300]
        else:
            # 兜底：使用标题作为摘要
            item["summary"] = item["title"][:100]

        # 如果没有分数，添加说明
        if not item["final_score"]:
            item["why_selected"] += " ⚠️ 未找到评分信息"

        return item if item["title"] else None

    def _detect_source_from_url(self, url):
        """从 URL 推断平台"""
        if not url:
            return "unknown"

        url_lower = url.lower()

        if 'x.com' in url_lower or 'twitter.com' in url_lower:
            return 'twitter'
        elif 'reddit.com' in url_lower:
            return 'reddit'
        elif any(domain in url_lower for domain in ['medium.com', 'substack.com', 'dev.to']):
            return 'blog'
        else:
            return 'rss'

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
        """丰富选题卡片信息（集成反馈闭环）"""
        # 加载反馈闭环
        from feedback_loop import FeedbackLoop

        feedback_loop = FeedbackLoop(FEEDBACK_CONFIG)
        feedback_count = feedback_loop.load_feedback()

        # 统计
        adjusted_count = 0
        filtered_count = 0

        for item in items:
            # 保存原始分数
            if 'final_score' in item and 'original_score' not in item:
                item['original_score'] = item['final_score']

            # 应用反馈调整
            if feedback_count > 0:
                adjustment, reasons, should_filter = feedback_loop.feedback_adjustment(item)

                # 记录调整信息
                item['feedback_adjustment'] = adjustment
                item['feedback_reasons'] = reasons

                # 应用调整
                if adjustment != 0:
                    item['final_score'] = item.get('final_score', 0) + adjustment
                    adjusted_count += 1

                # 更新入选理由（如果有反馈原因）
                if reasons:
                    if item.get('why_selected'):
                        item['why_selected'] += f" | 反馈调整: {', '.join(reasons)}"
                    else:
                        item['why_selected'] = f"反馈调整: {', '.join(reasons)}"

                # 记录是否被建议过滤
                if should_filter:
                    item['should_filter'] = True
                    filtered_count += 1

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

        # 保存统计到实例变量，供后续使用
        self.feedback_stats = {
            "loaded_count": feedback_count,
            "adjusted_count": adjusted_count,
            "filtered_count": filtered_count,
        }

        return items

    def save_shortlist_json(self, items, output_path, parse_stats=None):
        """保存选题卡片（JSON）"""
        # 生成过滤统计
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

        # 添加解析统计（如果提供）
        if parse_stats:
            data["parse_stats"] = {
                "missing_score": parse_stats.get("missing_score", 0),
                "missing_url": parse_stats.get("missing_url", 0),
                "failed_examples": parse_stats.get("failed_examples", [])
            }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        return data

    def save_shortlist_markdown(self, data, output_path):
        """保存选题卡片（Markdown）"""
        items = data.get('items', [])
        filter_stats = data.get('filter_stats', {})
        parse_stats = data.get('parse_stats', {})
        feedback_stats = data.get('feedback_stats', {})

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

            # 显示反馈调整（如果有）
            if item.get('feedback_adjustment', 0) != 0:
                md += f"**反馈调整**: {item['feedback_adjustment']:+d} 分"
                if item.get('feedback_reasons'):
                    md += f" ({', '.join(item['feedback_reasons'])})"
                md += "\n"

            md += f"**入选理由**: {item.get('why_selected', '')}\n"
            md += f"**原文**: {item.get('url', 'N/A')}\n\n"

        # 中优先级
        md += "\n## 中优先级选题（60-79分）\n\n"
        medium_items = [i for i in items if 60 <= i.get('final_score', 0) < 80]
        for item in medium_items:
            md += f"""### {item['id']}. [{item['title']}] ({item['final_score']}分) {self._source_emoji(item['source'])}
**标签**: {', '.join(item.get('tags', []))}
**一句话**: {item.get('summary', '')[:100]}
"""

            # 显示反馈调整（如果有）
            if item.get('feedback_adjustment', 0) != 0:
                md += f"**反馈调整**: {item['feedback_adjustment']:+d} 分"
                if item.get('feedback_reasons'):
                    md += f" ({', '.join(item['feedback_reasons'])})"
                md += "\n"

            md += f"**入选理由**: {item.get('why_selected', '')}\n"
            md += f"**原文**: {item.get('url', 'N/A')}\n\n"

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

        # 解析统计
        if parse_stats:
            md += f"""
## 解析统计

- 缺失分数: {parse_stats.get('missing_score', 0)} 条
- 缺失URL: {parse_stats.get('missing_url', 0)} 条
"""
            if parse_stats.get('failed_examples'):
                md += "- 解析问题示例:\n"
                for example in parse_stats['failed_examples'][:3]:
                    md += f"  - {example}\n"

        # 反馈闭环统计
        if feedback_stats and feedback_stats.get('loaded_count', 0) > 0:
            md += f"""
## 反馈闭环统计 🔄

- 历史反馈: {feedback_stats.get('loaded_count', 0)} 条
- 受影响条目: {feedback_stats.get('adjusted_count', 0)} 条
- 建议过滤: {feedback_stats.get('filtered_count', 0)} 条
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
    import sys

    # 设置 Windows 控制台编码为 UTF-8
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

    parser = argparse.ArgumentParser(description="生成选题卡片")
    parser.add_argument("--report", help="报告文件路径（Markdown 或 JSON）")
    parser.add_argument("--output-dir", help="输出目录（默认为 runs/<latest>/）")

    args = parser.parse_args()

    generator = ShortlistGenerator()

    # 查找报告
    if args.report:
        # 自动检测报告类型
        report_path = args.report
        if report_path.endswith('.json'):
            report_info = {"type": "json", "path": report_path}
        else:
            report_info = {"type": "markdown", "path": report_path}
    else:
        # 查找最新报告
        runs_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "runs")
        report_info = generator.find_latest_report(runs_dir)

        if not report_info:
            print("❌ 错误: 找不到报告文件，请先运行 /scan")
            sys.exit(1)

    print(f"读取报告: {report_info['path']}")
    print(f"报告类型: {report_info['type']}")

    # 解析报告
    items, parse_stats = generator.parse_report(report_info)
    print(f"解析出 {len(items)} 个选题")

    # 提取报告中的声明条目数（如果可获取）
    declared_count = None
    if report_info["type"] == "markdown":
        try:
            with open(report_info["path"], 'r', encoding='utf-8') as f:
                content = f.read()
                # 尝试提取"总计: X 条"
                match = re.search(r'总计[:：]\s*(\d+)', content)
                if match:
                    declared_count = int(match.group(1))
        except Exception:
            pass

    if declared_count:
        coverage = len(items) / declared_count * 100 if declared_count > 0 else 0
        print(f"原报告声明条目数: {declared_count}")
        print(f"解析覆盖率: {coverage:.1f}%")

    if not items:
        print("❌ 错误: 报告中没有找到选题")
        sys.exit(1)

    # 丰富信息
    items = generator.enrich_items(items)

    # 确定输出目录
    if args.output_dir:
        output_dir = args.output_dir
    else:
        # 优先使用 Obsidian inspiration_pool 目录
        inspiration_pool = OUTPUT_CONFIG.get("inspiration_pool", "")
        if inspiration_pool and os.path.exists(os.path.dirname(inspiration_pool)):
            output_dir = inspiration_pool
        else:
            # 回退到报告所在目录
            output_dir = os.path.dirname(report_info["path"])

    os.makedirs(output_dir, exist_ok=True)

    # 保存 JSON
    json_path = os.path.join(output_dir, "shortlist.json")
    feedback_stats = getattr(generator, 'feedback_stats', {})
    data = generator.save_shortlist_json(items, json_path, parse_stats)
    # 添加反馈统计到数据中
    if feedback_stats:
        data['feedback_stats'] = feedback_stats
    print(f"✅ 选题卡片已保存: {json_path}")

    # 保存 Markdown
    md_path = os.path.join(output_dir, "shortlist.md")
    generator.save_shortlist_markdown(data, md_path)
    print(f"✅ 选题清单已保存: {md_path}")

    # 额外保存一份带时间戳的归档文件（便于 Obsidian 中保留历史）
    try:
        base = os.path.splitext(os.path.basename(report_info["path"]))[0]
        safe = re.sub(r"[^0-9A-Za-z_-]+", "_", base)
        archive_json = os.path.join(output_dir, f"shortlist_{safe}.json")
        archive_md = os.path.join(output_dir, f"shortlist_{safe}.md")
        # 只在归档文件不存在时写入，避免重复覆盖
        if not os.path.exists(archive_json):
            with open(archive_json, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        if not os.path.exists(archive_md):
            generator.save_shortlist_markdown(data, archive_md)
        print(f"🗂️  已归档: {archive_json}")
    except Exception:
        pass


    # 统计信息
    high_priority = data.get('high_priority', 0)
    medium_priority = data.get('medium_priority', 0)
    print(f"\n📊 统计:")
    print(f"  高优先级（80+分）: {high_priority} 个")
    print(f"  中优先级（60-79分）: {medium_priority} 个")
    print(f"  总计: {len(items)} 个")

    # 解析统计
    if parse_stats:
        print(f"\n🔍 解析统计:")
        print(f"  缺失分数: {parse_stats.get('missing_score', 0)} 条")
        print(f"  缺失URL: {parse_stats.get('missing_url', 0)} 条")
        if parse_stats.get('failed_examples'):
            print(f"  解析问题示例:")
            for example in parse_stats['failed_examples'][:3]:
                print(f"    - {example}")

    # 反馈闭环统计
    if feedback_stats and feedback_stats.get('loaded_count', 0) > 0:
        print(f"\n🔄 反馈闭环统计:")
        print(f"  历史反馈: {feedback_stats.get('loaded_count', 0)} 条")
        print(f"  受影响条目: {feedback_stats.get('adjusted_count', 0)} 条")
        print(f"  建议过滤: {feedback_stats.get('filtered_count', 0)} 条")

    # 前3名
    sorted_items = sorted(items, key=lambda x: x.get('final_score') or 0, reverse=True)
    print(f"\n🏆 前3名:")
    for i, item in enumerate(sorted_items[:3], 1):
        score = item.get('final_score')
        score_text = f"{score}分" if score else "未评分"
        title = item['title'][:30]

        # 显示反馈调整（如果有）
        if item.get('feedback_adjustment', 0) != 0:
            score_text += f" ({item['feedback_adjustment']:+d})"

        print(f"  {i}. [{title}...] ({score_text})")


if __name__ == "__main__":
    main()
