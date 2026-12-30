"""Simple markdown report generator (implemented)."""

from __future__ import annotations


def render_metrics_table(name: str, metrics: dict[str, float | None]) -> str:
    lines = [f"## {name}", "", "| metric | value |", "| --- | --- |"]
    for k, v in metrics.items():
        display = "—" if v is None else f"{v:.4f}"
        lines.append(f"| {k} | {display} |")
    return "\n".join(lines) + "\n"


def render_report(sections: list[tuple[str, dict[str, float | None]]]) -> str:
    parts = ["# Evaluation Report", ""]
    for name, metrics in sections:
        parts.append(render_metrics_table(name, metrics))
    return "\n".join(parts)
