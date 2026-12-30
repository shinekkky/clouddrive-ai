"""Configurable classification taxonomy (server-side, not hardcoded in the frontend)."""

TAXONOMY: dict[str, list[str]] = {
    "学习资料": ["课程资料", "考试资料", "学术论文", "笔记"],
    "工作办公": ["项目文档", "工作报告", "会议记录", "合同"],
    "财务资料": ["账单", "报销", "财务报表"],
    "个人生活": ["旅行", "照片资料", "个人记录"],
    "技术资料": ["代码文档", "技术教程", "API 文档"],
    "其他": [],
}


def taxonomy_as_text() -> str:
    lines = []
    for top, subs in TAXONOMY.items():
        if subs:
            lines.append(f"- {top}: {' / '.join(subs)}")
        else:
            lines.append(f"- {top}")
    return "\n".join(lines)


def valid_category(top: str, sub: str | None) -> bool:
    if top not in TAXONOMY:
        return False
    if sub is None:
        return True
    return sub in TAXONOMY[top]
