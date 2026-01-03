# =============================================================================
# 反馈闭环配置（Feedback Loop）
# =============================================================================
FEEDBACK_CONFIG = {
    # 反馈数据存储路径（可配置，兼容 Obsidian）
    "feedback_file": os.path.join(BACKUP_DIR, "feedback", "user_feedback.jsonl"),

    # 评分映射规则（1-5星 → 调整分值）
    "rating_adjustment": {
        1: -20,  # 很差
        2: -10,  # 较差
        3: 0,    # 一般（不调整）
        4: 5,    # 较好
        5: 10,   # 很好
    },

    # 标签惩罚规则
    "tag_penalties": {
        "广告": -15,
        "引流": -15,
        "不相关": -20,
        "重复": -10,
        "质量高": 8,
        "有用": 5,
    },

    # 基于历史统计的过滤规则
    "domain_filter": {
        "min_samples": 3,        # 最少样本数
        "max_avg_rating": 2.0,   # 平均评分阈值（低于此值则过滤）
        "penalty": -25,          # 额外惩罚分值
    },

    # 作者过滤规则
    "author_filter": {
        "min_samples": 2,
        "max_avg_rating": 2.0,
        "penalty": -20,
    },

    # 反馈调整的最大幅度（防止过度调整）
    "max_adjustment": 25,

    # 最小样本数（低于此样本数时，调整值会打折）
    "min_samples_for_full_weight": 3,

    # 是否启用反馈闭环（可快速关闭）
    "enabled": True,
}
