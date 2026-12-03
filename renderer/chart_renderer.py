from __future__ import annotations

from ..core.models import Chart

POSITIONS = {1: "初爻", 2: "二爻", 3: "三爻", 4: "四爻", 5: "五爻", 6: "上爻"}


def _line_symbol(yin_yang: str, moving: bool) -> str:
    # 手机上太长会换行，用三格宽的短符号
    symbol = "━━━" if yin_yang == "阳" else "━ ━"
    return symbol + (" ○" if moving and yin_yang == "阳" else " ×" if moving else "")


def render_chart(chart: Chart) -> str:
    rows = []
    for line in reversed(chart.lines):
        hidden = ""
        if line.hidden:
            hidden = " 伏神:" + "、".join(
                f"{item.relative}{item.stem}{item.branch}" for item in line.hidden
            )
        state = "、".join(
            [f"月{line.month_state}", f"日{line.day_state}"] + line.relations
        )
        changed = ""
        if line.moving:
            change_flags = "、".join(line.change_relations)
            changed = (
                f" → {line.changed_relative}{line.changed_stem}{line.changed_branch}"
                + (f"（{change_flags}）" if change_flags else "")
            )
        rows.append(
            f"{line.spirit}｜{line.relative}{line.stem}{line.branch}｜"
            f"{_line_symbol(line.yin_yang, line.moving)}｜{line.shi_ying or '　'}"
            f"{changed}\n  {state}{hidden}"
        )
    return "\n".join(rows)
