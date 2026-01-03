#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
手动反馈评分工具
功能：让用户对生成的报告进行手动评分，形成学习闭环
"""

import os
import json
from datetime import datetime


class FeedbackCollector:
    """反馈收集器"""

    def __init__(self, feedback_dir: str):
        """
        初始化反馈收集器

        Args:
            feedback_dir: 反馈数据存储目录
        """
        self.feedback_dir = feedback_dir
        self.feedback_file = os.path.join(feedback_dir, "user_feedback.jsonl")

        # 确保目录存在
        os.makedirs(feedback_dir, exist_ok=True)

    def load_feedback_history(self) -> list:
        """加载历史反馈数据"""
        if not os.path.exists(self.feedback_file):
            return []

        feedback_data = []
        with open(self.feedback_file, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    feedback_data.append(json.loads(line.strip()))
                except:
                    continue

        return feedback_data

    def save_feedback(self, item: dict, rating: int, tags: list, notes: str = ""):
        """
        保存单条反馈

        Args:
            item: 内容项
            rating: 用户评分 (1-5)
            tags: 标签列表（如：有用、无聊、广告、重复等）
            notes: 备注
        """
        feedback = {
            "timestamp": datetime.now().isoformat(),
            "item": {
                "title": item.get('title', '')[:200],  # 限制长度
                "url": item.get('url', ''),
                "source": item.get('source', ''),
                "final_score": item.get('final_score', 0),
            },
            "user_rating": rating,
            "tags": tags,
            "notes": notes
        }

        # 追加到文件
        with open(self.feedback_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(feedback, ensure_ascii=False) + '\n')

        print(f"✅ 反馈已保存：评分={rating}, 标签={tags}")

    def get_statistics(self) -> dict:
        """获取反馈统计信息"""
        feedback_list = self.load_feedback_history()

        if not feedback_list:
            return {"total": 0}

        stats = {
            "total": len(feedback_list),
            "average_rating": sum(f["user_rating"] for f in feedback_list) / len(feedback_list),
            "by_rating": {},
            "by_tag": {},
            "by_source": {}
        }

        # 按评分统计
        for rating in range(1, 6):
            stats["by_rating"][rating] = sum(1 for f in feedback_list if f["user_rating"] == rating)

        # 按标签统计
        for feedback in feedback_list:
            for tag in feedback.get("tags", []):
                stats["by_tag"][tag] = stats["by_tag"].get(tag, 0) + 1

        # 按来源统计
        for feedback in feedback_list:
            source = feedback["item"].get("source", "unknown")
            stats["by_source"][source] = stats["by_source"].get(source, 0) + 1

        return stats


def interactive_feedback_session(report_file: str):
    """交互式反馈会话"""
    print("=" * 60)
    print("📝 手动反馈评分工具")
    print("=" * 60)
    print()

    # 初始化反馈收集器
    feedback_dir = os.path.join(os.path.dirname(__file__), "data", "feedback")
    collector = FeedbackCollector(feedback_dir)

    # 读取报告文件
    if not os.path.exists(report_file):
        print(f"❌ 报告文件不存在: {report_file}")
        return

    with open(report_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # 简单解析（提取URL列表）
    import re
    urls = re.findall(r'https://[^\s\)]+', content)

    if not urls:
        print("❌ 未找到内容链接")
        return

    print(f"📄 找到 {len(urls)} 条内容")
    print()
    print("💡 提示：")
    print("  - 评分范围：1（很差）~ 5（很好）")
    print("  - 标签示例：有用、无聊、广告、重复、不相关、质量高")
    print("  - 输入 'q' 退出，输入 's' 跳过当前条")
    print()

    # 遍历每条内容
    for i, url in enumerate(urls[:10], 1):  # 最多评分10条
        print(f"\n【{i}/{min(len(urls), 10)}】 {url}")
        print("-" * 60)

        # 获取用户输入
        try:
            rating_input = input(f"评分 (1-5, q退出, s跳过): ").strip()

            if rating_input.lower() == 'q':
                print("退出评分")
                break
            elif rating_input.lower() == 's':
                print("跳过")
                continue

            rating = int(rating_input)
            if not 1 <= rating <= 5:
                print("❌ 评分必须是1-5，跳过")
                continue

            tags_input = input("标签（用逗号分隔，回车跳过）: ").strip()
            tags = [tag.strip() for tag in tags_input.split(',')] if tags_input else []

            notes_input = input("备注（回车跳过）: ").strip()

            # 保存反馈
            collector.save_feedback(
                item={"url": url, "title": f"Item {i}"},
                rating=rating,
                tags=tags,
                notes=notes_input
            )

        except KeyboardInterrupt:
            print("\n\n退出评分")
            break
        except ValueError:
            print("❌ 输入格式错误，跳过")
            continue
        except Exception as e:
            print(f"❌ 错误: {e}")
            continue

    # 显示统计
    print("\n" + "=" * 60)
    print("📊 反馈统计")
    print("=" * 60)

    stats = collector.get_statistics()
    print(f"总反馈数: {stats['total']}")
    if stats['total'] > 0:
        print(f"平均评分: {stats['average_rating']:.2f}")
        print("\n评分分布:")
        for rating, count in stats['by_rating'].items():
            bar = '█' * (count * 10)
            print(f"  {rating}星: {bar} {count}")

        if stats['by_tag']:
            print("\n标签统计:")
            for tag, count in sorted(stats['by_tag'].items(), key=lambda x: -x[1])[:5]:
                print(f"  {tag}: {count}")

    print("\n✅ 反馈已保存到:", collector.feedback_file)


def main():
    """主函数"""
    import glob

    # 查找最新的报告文件
    obsidian_vault = os.path.join(os.path.expanduser("~"), "Documents", "IssacWong")
    inspiration_pool = os.path.join(obsidian_vault, "公众号", "00灵感池")

    pattern = os.path.join(inspiration_pool, "hot_topics_platform_*.md")
    report_files = glob.glob(pattern)

    if not report_files:
        print("❌ 未找到报告文件")
        print(f"查找路径: {pattern}")
        return

    # 按时间排序，取最新的
    report_files.sort(reverse=True)
    latest_report = report_files[0]

    print(f"最新报告: {os.path.basename(latest_report)}")
    print()

    # 询问用户是否评分这个报告
    choice = input("是否对这个报告进行评分？(y/n): ").strip().lower()

    if choice == 'y':
        interactive_feedback_session(latest_report)
    else:
        print("已取消")


if __name__ == "__main__":
    main()
