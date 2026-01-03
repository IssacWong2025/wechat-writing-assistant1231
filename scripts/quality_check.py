# 公众号草稿质量检查脚本
# 功能：对草稿进行全面质量检查，输出评分和修改建议

import sys
import os
import json
import re
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import OUTPUT_CONFIG


class DraftQualityChecker:
    """草稿质量检查器"""

    # AI 口癖列表
    AI_CLIICHES = [
        "让我们", "让我们来", "让我们先",
        "首先", "其次", "再次", "最后",
        "总之", "综上所述", "总的来说",
        "值得注意的是", "值得一提的是",
        "需要注意的是", "需要指出的是",
        "显而易见", "毫无疑问"
    ]

    # 小标题正则（00/01/02...）
    SECTION_PATTERN = re.compile(r'^##\s*(\d{2})\s+(.+)$', re.MULTILINE)

    # 标题中的冒号格式（XXX：XXX）
    COLON_TITLE_PATTERN = re.compile(r'^(.+?)[:：](.+?)$')

    def __init__(self):
        self.issues = []
        self.suggestions = []

    def load_draft(self, filepath):
        """加载草稿文件"""
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()

    def check_title(self, content):
        """检查标题（20分）

        检查项：
        - 是否吸引人
        - 是否避免"XXX：XXX"格式
        - 是否包含数字/疑问句/强动词
        """
        score = 20
        feedback = []
        suggestions = []

        # 提取标题
        lines = content.split('\n')
        title = None
        for line in lines:
            if line.startswith('#'):
                title = line.lstrip('#').strip()
                break

        if not title:
            return {"score": 0, "max_score": 20, "feedback": "未找到标题", "suggestions": ["添加标题"]}

        # 检查冒号格式
        if self.COLON_TITLE_PATTERN.match(title):
            score -= 5
            feedback.append("❌ 标题使用了冒号格式")
            suggestions.append(f"移除冒号，改为：{title.split('：')[-1] if '：' in title else title.split(':')[-1]}")

        # 检查疑问句
        if '？' in title or '?' in title:
            feedback.append("✅ 标题使用疑问句")
        else:
            suggestions.append("建议使用疑问句增强吸引力")

        # 检查数字
        if re.search(r'\d+', title):
            feedback.append("✅ 标题包含数字")
        else:
            suggestions.append("建议加入数字（如'3个技巧'）")

        # 检查强动词
        strong_verbs = ['提升', '倍增', '自动化', '优化', '生成', '构建']
        if any(verb in title for verb in strong_verbs):
            feedback.append("✅ 标题包含强动词")
        else:
            suggestions.append("建议加入强动词（如'提升'、'自动化'）")

        # 检查长度
        if len(title) > 50:
            suggestions.append("标题过长，建议精简到50字以内")

        return {
            "score": max(score, 0),
            "max_score": 20,
            "feedback": "；".join(feedback) if feedback else "标题结构完整",
            "suggestions": suggestions
        }

    def check_structure(self, content):
        """检查结构（20分）

        检查项：
        - 是否有 00/01/02 小标题
        - 小标题是否使用数字编号格式
        - 逻辑是否清晰
        - 每节是否不超过500字
        """
        score = 20
        feedback = []
        suggestions = []

        # 提取所有小标题
        sections = self.SECTION_PATTERN.findall(content)

        if not sections:
            return {
                "score": 0,
                "max_score": 20,
                "feedback": "❌ 未找到符合规范的小标题",
                "suggestions": ["使用 00/01/02 格式的小标题"]
            }

        # 检查小标题编号
        section_numbers = [int(num) for num, _ in sections]
        if section_numbers == list(range(min(section_numbers), max(section_numbers) + 1)):
            feedback.append(f"✅ 有{len(sections)}个小标题，编号连续")
        else:
            score -= 5
            feedback.append("⚠️  小标题编号不连续")
            suggestions.append("检查小标题编号是否按顺序")

        # 检查每节字数
        current_section = None
        section_length = 0
        long_sections = []

        for line in content.split('\n'):
            match = self.SECTION_PATTERN.match(line)
            if match:
                # 上一节
                if current_section and section_length > 500:
                    long_sections.append(f"{current_section}: {section_length}字")
                current_section = match.group(2)
                section_length = 0
            else:
                section_length += len(line)

        # 最后一节
        if current_section and section_length > 500:
            long_sections.append(f"{current_section}: {section_length}字")

        if long_sections:
            score -= 5
            feedback.append(f"⚠️  {len(long_sections)}节超过500字")
            suggestions.append(f"精简以下章节：{', '.join(long_sections[:2])}")
        else:
            feedback.append("✅ 每节长度适中")

        return {
            "score": max(score, 0),
            "max_score": 20,
            "feedback": "；".join(feedback),
            "suggestions": suggestions
        }

    def check_content(self, content):
        """检查内容（30分）

        检查项：
        - 是否有具体可操作建议
        - 是否有案例佐证
        - 是否符合目标读者需求
        - 技术术语是否有解释
        - 是否有自己的观点
        """
        score = 30
        feedback = []
        suggestions = []

        # 检查可操作建议（关键词）
        actionable_keywords = ['步骤', '方法', '如何', '怎么做', '建议', '模板', '工具']
        has_actionable = any(keyword in content for keyword in actionable_keywords)

        if has_actionable:
            feedback.append("✅ 包含可操作建议")
        else:
            score -= 10
            suggestions.append("缺少具体可操作建议，建议添加步骤/方法/工具")

        # 检查案例
        case_keywords = ['案例', '例如', '比如', '实例', '实际', '效果']
        has_case = any(keyword in content for keyword in case_keywords)

        if has_case:
            feedback.append("✅ 包含案例或实例")
        else:
            score -= 8
            suggestions.append("建议增加真实案例或实例")

        # 检查模板（可复用内容）
        if '```' in content or '模板' in content or '清单' in content:
            feedback.append("✅ 包含可复用模板/清单")
        else:
            suggestions.append("建议增加可复用模板或清单")

        # 检查技术术语（简单检测：大写英文缩写）
        tech_terms = re.findall(r'\b[A-Z]{2,}\b', content)
        if tech_terms:
            feedback.append(f"⚠️  发现{len(tech_terms)}个技术术语，建议解释")

        # 检查段落数量
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip() and not p.strip().startswith('#')]
        if len(paragraphs) < 5:
            suggestions.append("内容较少，建议增加细节")

        return {
            "score": max(score, 0),
            "max_score": 30,
            "feedback": "；".join(feedback) if feedback else "内容完整",
            "suggestions": suggestions
        }

    def check_cta(self, content):
        """检查 CTA（15分）

        检查项：
        - 是否有结尾 CTA
        - 是否引导评论
        """
        score = 15
        feedback = []
        suggestions = []

        # 提取最后几段
        last_sections = content.split('\n')[-10:]

        # 检查 CTA 关键词
        cta_keywords = ['欢迎', '分享', '评论', '留言', '在看', '点赞']
        has_cta = any(keyword in ' '.join(last_sections) for keyword in cta_keywords)

        if has_cta:
            feedback.append("✅ 包含 CTA 引导")
        else:
            score = 0
            suggestions.append("缺少结尾 CTA，建议添加：'欢迎在评论区分享～'")

        # 检查 CTA 位置（应该在最后）
        found_cta_at_end = False
        for line in reversed(last_sections):
            if any(keyword in line for keyword in cta_keywords):
                found_cta_at_end = True
                break
            elif line.strip() and not line.startswith('---') and not line.startswith('**'):
                break

        if not found_cta_at_end and has_cta:
            suggestions.append("CTA 应该放在文章最后")

        return {
            "score": max(score, 0),
            "max_score": 15,
            "feedback": "；".join(feedback) if feedback else "CTA 完整",
            "suggestions": suggestions
        }

    def check_taboo(self, content):
        """检查禁忌（15分）

        检查项：
        - AI 口癖
        - 技术术语堆砌
        - 过度营销
        - 政治敏感内容
        """
        score = 15
        feedback = []
        suggestions = []
        found_cliches = []

        # 检查 AI 口癖
        for cliche in self.AI_CLIICHES:
            if cliche in content:
                # 找到位置
                lines = content.split('\n')
                for i, line in enumerate(lines, 1):
                    if cliche in line:
                        found_cliches.append(f"第{i}段: \"{cliche}\"")
                        score -= 2

        if found_cliches:
            feedback.append(f"❌ 发现{len(found_cliches)}处 AI 口癖")
            suggestions.extend(found_cliches[:5])  # 最多显示5处
        else:
            feedback.append("✅ 无 AI 口癖")

        # 检查技术术语堆砌（简单检测：连续3个以上大写缩写）
        tech_clusters = re.findall(r'([A-Z]{2,}[\s，,]+){2,}[A-Z]{2,}', content)
        if tech_clusters:
            score -= 3
            suggestions.append("⚠️  发现技术术语堆砌，建议解释或简化")

        # 检查营销关键词
        marketing_keywords = ['立即购买', '限时优惠', '点击购买', '扫码支付']
        found_marketing = [kw for kw in marketing_keywords if kw in content]
        if found_marketing:
            score -= 5
            suggestions.append(f"⚠️  发现营销语言：{', '.join(found_marketing)}")

        return {
            "score": max(score, 0),
            "max_score": 15,
            "feedback": "；".join(feedback),
            "suggestions": suggestions
        }

    def check(self, filepath):
        """执行完整检查

        Args:
            filepath: 草稿文件路径

        Returns:
            dict: 检查报告
        """
        # 加载草稿
        content = self.load_draft(filepath)

        # 执行各维度检查
        title_result = self.check_title(content)
        structure_result = self.check_structure(content)
        content_result = self.check_content(content)
        cta_result = self.check_cta(content)
        taboo_result = self.check_taboo(content)

        # 计算总分
        total_score = (
            title_result["score"] +
            structure_result["score"] +
            content_result["score"] +
            cta_result["score"] +
            taboo_result["score"]
        )

        # 计算等级
        if total_score >= 90:
            grade = "优秀"
        elif total_score >= 80:
            grade = "良好"
        elif total_score >= 70:
            grade = "需改进"
        else:
            grade = "不合格"

        # 汇总建议
        all_suggestions = []
        for result in [title_result, structure_result, content_result, cta_result, taboo_result]:
            for suggestion in result.get("suggestions", []):
                all_suggestions.append({
                    "dimension": result.get("feedback", "").split('；')[0][:10],
                    "suggestion": suggestion
                })

        # 按优先级排序
        high_priority = [s for s in all_suggestions if "❌" in s["suggestion"] or "缺少" in s["suggestion"]]
        medium_priority = [s for s in all_suggestions if "⚠️" in s["suggestion"] or "建议" in s["suggestion"]]
        low_priority = [s for s in all_suggestions if "✅" in s["suggestion"]]

        return {
            "file": filepath,
            "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_score": total_score,
            "grade": grade,
            "dimensions": {
                "title": title_result,
                "structure": structure_result,
                "content": content_result,
                "cta": cta_result,
                "taboo": taboo_result
            },
            "overall_feedback": self._generate_overall_feedback(total_score, grade),
            "action_items": [
                {
                    "priority": "high",
                    "items": high_priority
                },
                {
                    "priority": "medium",
                    "items": medium_priority
                },
                {
                    "priority": "low",
                    "items": low_priority
                }
            ]
        }

    def _generate_overall_feedback(self, score, grade):
        """生成整体评价"""
        if grade == "优秀":
            return "文章质量优秀，可直接发布"
        elif grade == "良好":
            return "文章整体不错，小幅修改后可发布"
        elif grade == "需改进":
            return "文章需要中等修改，建议优先处理高优先级问题"
        else:
            return "文章质量不合格，需要大幅修改或重写"

    def save_report(self, report, output_path):
        """保存 QC 报告（JSON）"""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    def save_markdown_report(self, report, output_path):
        """保存 QC 报告（Markdown）"""
        md = f"""# 质量检查报告: {os.path.basename(report['file'])}

## 总体评分
**总分**: {report['total_score']}/100
**等级**: {report['grade']} {"✅" if report['grade'] in ["优秀", "良好"] else "⚠️"}

## 分项评分

### 标题（{report['dimensions']['title']['score']}/{report['dimensions']['title']['max_score']}）
{self._format_dimension(report['dimensions']['title'])}

### 结构（{report['dimensions']['structure']['score']}/{report['dimensions']['structure']['max_score']}）
{self._format_dimension(report['dimensions']['structure'])}

### 内容（{report['dimensions']['content']['score']}/{report['dimensions']['content']['max_score']}）
{self._format_dimension(report['dimensions']['content'])}

### CTA（{report['dimensions']['cta']['score']}/{report['dimensions']['cta']['max_score']}）
{self._format_dimension(report['dimensions']['cta'])}

### 禁忌（{report['dimensions']['taboo']['score']}/{report['dimensions']['taboo']['max_score']}）
{self._format_dimension(report['dimensions']['taboo'])}

## 修改清单

### 高优先级
{self._format_action_items(report['action_items'][0]['items'])}

### 中优先级
{self._format_action_items(report['action_items'][1]['items'])}

### 低优先级
{self._format_action_items(report['action_items'][2]['items'])}

## 下一步
{self._generate_next_steps(report)}
"""

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(md)

    def _format_dimension(self, dimension):
        """格式化维度结果"""
        lines = [dimension.get("feedback", "")]
        for suggestion in dimension.get("suggestions", []):
            lines.append(f"- {suggestion}")
        return "\n".join(lines)

    def _format_action_items(self, items):
        """格式化行动项"""
        if not items:
            return "- 无\n"
        return "\n".join([f"- [ ] {item['suggestion']}" for item in items]) + "\n"

    def _generate_next_steps(self, report):
        """生成下一步建议"""
        grade = report["grade"]
        if grade == "优秀":
            return "文章质量优秀，可以直接发布。"
        elif grade == "良好":
            high_count = len(report['action_items'][0]['items'])
            return f"修复{high_count}个高优先级问题后，文章即可发布。"
        elif grade == "需改进":
            return "建议优先处理高优先级问题，然后重新检查。"
        else:
            return "建议大幅修改或重写，然后重新检查。"


def main():
    """主函数"""
    import argparse
    import sys

    # 设置 Windows 控制台编码为 UTF-8
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

    parser = argparse.ArgumentParser(description="公众号草稿质量检查")
    parser.add_argument("draft", nargs="?", help="草稿文件路径")
    parser.add_argument("--all", action="store_true", help="检查所有草稿")

    args = parser.parse_args()

    checker = DraftQualityChecker()

    # 获取草稿目录（从 config.py 读取）
    default_draft_dir = OUTPUT_CONFIG.get("drafts", "")
    default_qc_dir = OUTPUT_CONFIG.get("qc_output", "")

    # 查找草稿
    if args.draft:
        drafts = [args.draft]
    elif args.all:
        # 查找所有草稿
        output_dir = default_draft_dir
        if os.path.exists(output_dir):
            drafts = [os.path.join(output_dir, f)
                      for f in os.listdir(output_dir)
                      if f.endswith('.md') and not f.endswith('_qc.md')]
        else:
            print(f"❌ 错误: 草稿目录不存在 ({output_dir})")
            sys.exit(1)
    else:
        # 查找最新草稿
        output_dir = default_draft_dir
        if os.path.exists(output_dir):
            drafts = [os.path.join(output_dir, f)
                      for f in sorted(os.listdir(output_dir), reverse=True)
                      if f.endswith('.md') and not f.endswith('_qc.md')][:1]
        else:
            print(f"❌ 错误: 草稿目录不存在 ({output_dir})")
            sys.exit(1)

    if not drafts:
        print("❌ 错误: 找不到草稿文件")
        sys.exit(1)

    # 检查每个草稿
    for draft in drafts:
        print(f"\n检查草稿: {draft}")
        report = checker.check(draft)

        # 保存报告（默认保存到 qc_output 目录）
        if default_qc_dir:
            os.makedirs(default_qc_dir, exist_ok=True)
            base = os.path.splitext(os.path.basename(draft))[0]
            qc_json = os.path.join(default_qc_dir, f"{base}.qc.json")
            qc_md = os.path.join(default_qc_dir, f"{base}_qc.md")
        else:
            # 如果没有配置 qc_output，则保存在草稿旁边
            qc_json = f"{draft}.qc.json"
            qc_md = f"{draft[:-3]}_qc.md"
        checker.save_report(report, qc_json)
        checker.save_markdown_report(report, qc_md)

        print(f"总分: {report['total_score']}/100")
        print(f"等级: {report['grade']}")
        print(f"✅ QC 报告已保存: {qc_json}")


if __name__ == "__main__":
    main()
