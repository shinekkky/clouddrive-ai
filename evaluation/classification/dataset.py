"""Classification ground truth — hand-annotated against backend/services/taxonomy.py.

Each filename maps to (top_category, subcategory) per the configured taxonomy.
"""

from __future__ import annotations

CLASSIFICATION_GROUND_TRUTH: dict[str, tuple[str, str | None]] = {
    "CloudDrive产品需求文档.docx": ("工作办公", "项目文档"),
    "搜索策略设计.md": ("技术资料", "技术教程"),
    "项目周报-2026W51.md": ("工作办公", "工作报告"),
    "机器学习入门指南.pdf": ("技术资料", "技术教程"),
    "transformer架构笔记.md": ("学习资料", "笔记"),
    "向量检索与Embedding技术.docx": ("技术资料", "技术教程"),
    "2026年度预算.xlsx": ("财务资料", "财务报表"),
    "用户反馈统计.xlsx": ("工作办公", "工作报告"),
    "季度业务汇报.pptx": ("工作办公", "工作报告"),
    "巧克力蛋糕食谱.txt": ("个人生活", "个人记录"),
    "成都旅行攻略.md": ("个人生活", "旅行"),
    "Python最佳实践.md": ("技术资料", "技术教程"),
    "数据库设计规范.docx": ("技术资料", "技术教程"),
    "租房合同样本.pdf": ("工作办公", "合同"),
    "健身计划与饮食.txt": ("个人生活", "个人记录"),
    "基金投资入门.pdf": ("财务资料", "财务报表"),
    "会议纪要-产品评审.txt": ("工作办公", "会议记录"),
    "推荐系统设计.md": ("技术资料", "技术教程"),
    "项目计划_v1.txt": ("工作办公", "项目文档"),
    "项目计划_v2.txt": ("工作办公", "项目文档"),
    "演示文档A.txt": ("其他", None),
    "演示文档B.txt": ("其他", None),
    "机器学习概述.txt": ("技术资料", "技术教程"),
    "人工智能基础.txt": ("技术资料", "技术教程"),
}

DATASET_VERSION = "1.0"


def iter_ground_truth() -> dict[str, tuple[str, str | None]]:
    return dict(CLASSIFICATION_GROUND_TRUTH)
