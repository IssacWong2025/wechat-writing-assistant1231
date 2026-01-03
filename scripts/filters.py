# 内容过滤模块
# 功能：在LLM评分前进行硬过滤，减少token消耗，提升内容纯度

import re
import hashlib
from typing import Dict, List, Tuple, Optional
from urllib.parse import urlparse
import difflib


class ContentFilter:
    """内容硬过滤器 - 在LLM评分前拦截明显低质量内容"""

    def __init__(self, config: dict = None):
        """
        初始化过滤器

        Args:
            config: 过滤配置，包含关键词白名单/黑名单等
        """
        self.config = config or {}

        # 默认配置
        self.promo_keywords = self.config.get(
            "promo_keywords",
            [
                # 自推语言
                "i built", "i created", "i developed", "i made", "i launched",
                "we built", "we created", "we developed", "we launched", "we released",
                "my tool", "my app", "my book", "my guide", "my course",
                "our tool", "our app", "our platform",
                "finally released", "just published", "excited to share",
                "looking for feedback", "brutal honest feedback", "honest feedback",
                "feedback needed", "need your feedback", "we're looking for",
                # CTA
                "sign up", "join now", "subscribe", "register", "start free trial",
                "limited time", "early access", "beta waiting",
                # 推销性质
                "check it out", "give it a try", "try it for free", "click here",
                "link in bio", "link below", "visit our", "go to",
                # 带货/割韭菜
                "earn in usd", "earn dollar", "earning in usd", "make money online",
                "no degree", "no experience needed", "work from home",
                "side hustle", "passive income", "get rich", "quick money",
                # 求关注/转发
                "follow me", "follow for more", "retweet if", "share if",
                "like and subscribe", "smash that like button",
            ]
        )

        self.off_topic_keywords = self.config.get(
            "off_topic_keywords",
            [
                # 与AI营销无关的技术领域
                "tesla fsd", "autopilot", "self-driving car", "autonomous vehicle",
                "cryptocurrency", "crypto trading", "bitcoin", "blockchain",
                "defi", "nft trading", "web3 coin",
                # 游戏相关
                "gaming pc", "rtx 4090 gaming", "game optimization",
                # 纯硬件评测
                "gpu benchmark", "cpu overclock", "ram speed test",
            ]
        )

        self.low_substance_patterns = self.config.get(
            "low_substance_patterns",
            [
                r"^(just|check this out|look at|see this)\s*\.{3,}$",
                r"^(wow|amazing|incredible|unbelievable)\s*!{2,}$",
                r"^(upvote if|like if)\s+",  # 求点赞
                r"^(tag a|tag your)\s+friend",  # 求互动
                r"^(who else|anyone else)\s+(agree|think|want)",
            ]
        )

        # 域名白名单（优先信任的域名）
        self.domain_whitelist = self.config.get(
            "domain_whitelist",
            [
                "github.com", "gist.github.com",
                "arxiv.org", "arxiv.org/pdf",
                "huggingface.co", "huggingface.co/papers",
                "paperswithcode.com",
                "openai.com", "blog.openai.com", "platform.openai.com",
                "anthropic.com", "docs.anthropic.com",
                "google.ai", "blog.google", "developers.google.com",
                "research.google", "deepmind.google",
                "meta.ai", "ai.meta.com",
                "docs.microsoft.com", "learn.microsoft.com",
                "pytorch.org", "tensorflow.org", "keras.io",
                "python.org", "numpy.org", "pandas.pydata.org",
                "nvidia.com", "developer.nvidia.com",
            ]
        )

        # 域名灰名单（可能广告，除非内容质量高）
        self.domain_greylist = self.config.get(
            "domain_greylist",
            [
                "medium.com", "substack.com", "dev.to", "hashnode.com",
                "youtube.com", "youtu.be",
            ]
        )

        # 短内容阈值（Reddit：字符数太少可能是垃圾帖）
        self.min_content_length = self.config.get("min_content_length", 150)

    def filter_item(self, item: Dict) -> Tuple[bool, Optional[str]]:
        """
        过滤单条内容

        Args:
            item: 内容项，包含 title, content, url 等字段

        Returns:
            (should_keep, filter_reason)
            - should_keep: True=保留, False=过滤
            - filter_reason: 如果过滤，返回原因（用于日志/调试）
        """
        title = item.get("title", "").lower()
        content = item.get("content", "").lower()
        url = item.get("url", "").lower()
        source = item.get("source", "")

        # 组合文本用于检测
        full_text = f"{title} {content}"

        # 1. 检测短内容（Reddit）
        if source == "reddit" and len(content) < self.min_content_length:
            # 检查是否只是链接分享（没有实质内容）
            if not self._has_substance(content):
                return False, "low_substance:reddit_short_content"

        # 2. 检测明显广告/自推语言
        promo_score = self._check_promo_language(title, content)
        if promo_score >= 3:  # 命中3个以上特征
            # 如果URL在白名单中，可能是开发者分享项目，适当放宽
            if not self._is_whitelisted_domain(url):
                return False, f"promo_keywords:score_{promo_score}"

        # 3. 检测求反馈/求关注
        if self._check_feedback_request(title, content):
            # 白名单域名例外
            if not self._is_whitelisted_domain(url):
                return False, "feedback_request"

        # 4. 检测带货/割韭菜内容（Twitter特有）
        if source == "twitter":
            if self._check_money_making(title, content):
                return False, "earn_money_scheme"

        # 5. 检测不相关主题
        if self._check_off_topic(title, content):
            return False, "off_topic"

        # 6. 检测低质量模式
        if self._check_low_substance(title, content):
            return False, "low_substance_pattern"

        # 7. 检测营销刷屏域名
        domain = self._extract_domain(url)
        if domain in self.domain_greylist:
            # 灰名单域名需要额外检查标题质量
            if len(title) < 30 or self._has_clickbait(title):
                return False, "greylist_domain_low_quality"

        # 8. 检测UTM参数（营销推广信号）
        if self._has_utm_params(url):
            # 如果不在白名单，很可能是有跟踪参数的推广链接
            if not self._is_whitelisted_domain(url):
                return False, "utm_tracking_params"

        return True, None

    def _check_promo_language(self, title: str, content: str) -> int:
        """检测自推语言，返回命中特征数"""
        score = 0
        text = f"{title} {content}"

        # 检查关键词
        for keyword in self.promo_keywords:
            if keyword in text:
                score += 1

        # 检查第一人称 + 动词模式（更强的信号）
        first_person_patterns = [
            r"\b(i|we)\s+(built|created|made|launched|released|developed)\b",
            r"\b(my|our)\s+(tool|app|book|guide|course|platform)\b",
        ]
        for pattern in first_person_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                score += 2  # 权重更高

        return score

    def _check_feedback_request(self, title: str, content: str) -> bool:
        """检测求反馈/求关注"""
        feedback_patterns = [
            r"looking for (brutal\s+)?honest feedback",
            r"feedback (needed|required|appreciated)",
            r"need your (feedback|thoughts|opinion)",
            r"we['']?re looking for",
            r"(please )?share your (thoughts|feedback)",
        ]

        text = f"{title} {content}"
        for pattern in feedback_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True

        return False

    def _check_money_making(self, title: str, content: str) -> bool:
        """检测带货/割韭菜内容"""
        money_patterns = [
            r"earn (in )?(usd|dollars)",
            r"earning (in )?(usd|dollars)",
            r"make money online",
            r"no degree",
            r"no experience needed",
            r"side hustle",
            r"passive income",
            r"get rich",
            r"work from home",
            r"earn \$\d+",
        ]

        text = f"{title} {content}"
        for pattern in money_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True

        return False

    def _check_off_topic(self, title: str, content: str) -> bool:
        """检测不相关主题"""
        text = f"{title} {content}"

        for keyword in self.off_topic_keywords:
            if keyword in text:
                return True

        return False

    def _check_low_substance(self, title: str, content: str) -> bool:
        """检测低质量模式"""
        text = f"{title} {content}"

        for pattern in self.low_substance_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True

        return False

    def _has_substance(self, content: str) -> bool:
        """检查是否有实质内容（不只是链接）"""
        # 如果内容超过200字符，认为有实质内容
        if len(content) > 200:
            return True

        # 如果包含代码块，认为有实质内容
        if "```" in content or "code" in content.lower():
            return True

        # 如果包含数字或步骤说明，认为有实质内容
        if re.search(r"\d+\.\s+", content):  # 列表格式
            return True

        return False

    def _has_clickbait(self, title: str) -> bool:
        """检测标题党"""
        clickbait_patterns = [
            r"you won['']?t believe",
            r"this (will )?change (your )?life",
            r"shocking (truth|result)",
            r"mind blown",
            r"!\s*$",  # 标题以感叹号结尾
            r"\!\!+",  # 多个感叹号
        ]

        for pattern in clickbait_patterns:
            if re.search(pattern, title, re.IGNORECASE):
                return True

        return False

    def _extract_domain(self, url: str) -> Optional[str]:
        """提取域名"""
        try:
            parsed = urlparse(url)
            return parsed.netloc.lower()
        except:
            return None

    def _is_whitelisted_domain(self, url: str) -> bool:
        """检查域名是否在白名单"""
        domain = self._extract_domain(url)
        if not domain:
            return False

        # 精确匹配
        if domain in self.domain_whitelist:
            return True

        # 子域名匹配
        for whitelist_domain in self.domain_whitelist:
            if domain.endswith("." + whitelist_domain):
                return True

        return False

    def _has_utm_params(self, url: str) -> bool:
        """检查是否有UTM跟踪参数"""
        return "utm_" in url.lower()


class TwitterDeduplicator:
    """Twitter内容语义去重器"""

    def __init__(self, similarity_threshold: float = 0.9):
        """
        初始化去重器

        Args:
            similarity_threshold: 相似度阈值（0-1），超过此值视为重复
        """
        self.similarity_threshold = similarity_threshold
        self.seen_hashes = set()
        self.seen_texts = []

    def normalize_text(self, text: str) -> str:
        """
        标准化文本用于去重

        处理步骤：
        1. 去除URL
        2. 去除多余空白
        3. 去除标点符号
        4. 转小写
        """
        # 去除URL
        text = re.sub(r'https?://\S+', '', text)

        # 去除@mentions（保留用户名以便检测营销号）
        text = re.sub(r'@\w+', '', text)

        # 去除hashtags
        text = re.sub(r'#\w+', '', text)

        # 去除多余空白
        text = re.sub(r'\s+', ' ', text)

        # 去除标点符号（保留基本句子结构）
        text = re.sub(r'[^\w\s]', ' ', text)

        # 转小写并去除首尾空格
        text = text.lower().strip()

        return text

    def compute_text_hash(self, text: str) -> str:
        """
        计算文本指纹（使用hashlib.md5）
        """
        normalized = self.normalize_text(text)
        return hashlib.md5(normalized.encode()).hexdigest()

    def compute_similarity(self, text1: str, text2: str) -> float:
        """
        计算两个文本的相似度（使用difflib.SequenceMatcher）

        Args:
            text1, text2: 原始文本

        Returns:
            相似度（0-1之间）
        """
        norm1 = self.normalize_text(text1)
        norm2 = self.normalize_text(text2)

        # 使用difflib计算相似度
        matcher = difflib.SequenceMatcher(None, norm1, norm2)
        return matcher.ratio()

    def is_duplicate(self, item: Dict) -> Tuple[bool, Optional[str]]:
        """
        检查是否重复

        Args:
            item: 内容项

        Returns:
            (is_duplicate, duplicate_reason)
        """
        text = item.get("content", "")
        url = item.get("url", "")

        # 1. 精确去重（基于文本hash）
        text_hash = self.compute_text_hash(text)
        if text_hash in self.seen_hashes:
            return True, "exact_text_duplicate"

        # 2. 语义去重（基于相似度）
        for seen_text in self.seen_texts:
            similarity = self.compute_similarity(text, seen_text)
            if similarity >= self.similarity_threshold:
                return True, f"semantic_duplicate:similarity_{similarity:.2f}"

        # 3. 域名刷屏检测（已禁用 - 误伤正常内容）
        # 注意：所有Twitter推文都是x.com域名，不能简单用URL域名去重
        # 原本用于检测推广外部链接的刷屏，但需要更复杂的逻辑
        # 未来改进：提取推文中的外部链接并检测刷屏

        # 不重复，记录
        self.seen_hashes.add(text_hash)
        self.seen_texts.append(text)

        return False, None

    def _extract_domain(self, url: str) -> Optional[str]:
        """提取域名"""
        try:
            parsed = urlparse(url)
            return parsed.netloc.lower()
        except:
            return None


def prefilter_items(items: List[Dict], filter_config: dict = None) -> List[Dict]:
    """
    批量预过滤内容（在LLM评分前）

    Args:
        items: 内容列表
        filter_config: 过滤配置

    Returns:
        过滤后的内容列表
    """
    content_filter = ContentFilter(filter_config)
    filtered_items = []
    filter_stats = {
        "total": len(items),
        "kept": 0,
        "filtered": 0,
        "reasons": {}
    }

    for item in items:
        should_keep, reason = content_filter.filter_item(item)

        if should_keep:
            filtered_items.append(item)
            filter_stats["kept"] += 1
        else:
            filter_stats["filtered"] += 1
            filter_stats["reasons"][reason] = filter_stats["reasons"].get(reason, 0) + 1

    # 打印统计
    print(f"  🚫 硬过滤统计:")
    print(f"     输入: {filter_stats['total']} 条")
    print(f"     保留: {filter_stats['kept']} 条")
    print(f"     过滤: {filter_stats['filtered']} 条")

    if filter_stats["reasons"]:
        print(f"  过滤原因分布:")
        for reason, count in sorted(filter_stats["reasons"].items(), key=lambda x: -x[1]):
            print(f"     - {reason}: {count} 条")

    return filtered_items


def deduplicate_twitter(items: List[Dict], similarity_threshold: float = 0.9) -> List[Dict]:
    """
    Twitter内容语义去重

    Args:
        items: Twitter内容列表
        similarity_threshold: 相似度阈值

    Returns:
        去重后的内容列表
    """
    deduplicator = TwitterDeduplicator(similarity_threshold)
    unique_items = []
    duplicate_stats = {
        "total": len(items),
        "kept": 0,
        "duplicates": 0,
        "reasons": {}
    }

    for item in items:
        is_duplicate, reason = deduplicator.is_duplicate(item)

        if not is_duplicate:
            unique_items.append(item)
            duplicate_stats["kept"] += 1
        else:
            duplicate_stats["duplicates"] += 1
            duplicate_stats["reasons"][reason] = duplicate_stats["reasons"].get(reason, 0) + 1

    # 打印统计
    print(f"  🔄 语义去重统计:")
    print(f"     输入: {duplicate_stats['total']} 条")
    print(f"     保留: {duplicate_stats['kept']} 条")
    print(f"     去重: {duplicate_stats['duplicates']} 条")

    if duplicate_stats["reasons"]:
        print(f"  去重原因分布:")
        for reason, count in sorted(duplicate_stats["reasons"].items(), key=lambda x: -x[1])[:5]:
            print(f"     - {reason}: {count} 条")

    return unique_items


if __name__ == "__main__":
    # 测试代码
    print("=== 测试内容过滤器 ===")

    test_items = [
        {
            "title": "I built a tool for AI automation",
            "content": "Check it out at mytool.com",
            "url": "https://mytool.com?utm_source=twitter",
            "source": "reddit"
        },
        {
            "title": "Most people will still be learning AI in 2026",
            "content": "A small group will be shipping, automating, and replacing workflows with it.",
            "url": "https://x.com/user1/status/123",
            "source": "twitter"
        },
        {
            "title": "Most people will still be learning AI in 2026",
            "content": "A small group will be shipping, automating, and replacing workflows with it.",
            "url": "https://x.com/user2/status/456",
            "source": "twitter"
        },
        {
            "title": "15+ Skills to Earn in USD Every Month",
            "content": "No degree needed, start earning today!",
            "url": "https://x.com/user3/status/789",
            "source": "twitter"
        }
    ]

    # 测试预过滤
    filtered = prefilter_items(test_items)
    print(f"\n过滤后: {len(filtered)} 条")

    # 测试去重
    deduplicated = deduplicate_twitter(filtered)
    print(f"\n去重后: {len(deduplicated)} 条")
