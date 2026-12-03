from __future__ import annotations

from ..core.models import Reading
from .chart_renderer import POSITIONS, render_chart


def _hexagram_reference_text(reading: Reading) -> str:
    context = reading.zhouyi_context
    if context is None or context.status != "loaded" or context.original_hexagram is None:
        return ""
    original = context.original_hexagram
    parts = [
        f"【本卦原文·{original.name}】",
        f"卦辞：\n「{original.guaci}」",
        f"大象：\n「{original.daxiang}」",
    ]
    if reading.chart.moving_lines and context.changed_hexagram is not None:
        changed = context.changed_hexagram
        parts.extend(
            (
                f"【变卦原文·{changed.name}】",
                f"卦辞：\n「{changed.guaci}」",
                f"大象：\n「{changed.daxiang}」",
            )
        )
    return "\n\n".join(parts)


def _moving_line_reference_text(reading: Reading) -> str:
    context = reading.zhouyi_context
    if context is None or context.status != "loaded":
        return ""
    return "\n\n".join(
        f"【{line.line_name}】\n爻辞：\n「{line.yaoci}」"
        for line in context.moving_lines
    )


def _with_references(reference_text: str, interpretation_text: str) -> str:
    if not reference_text:
        return interpretation_text
    return f"{reference_text}\n\n【解读】\n{interpretation_text}"


def render_forward_texts(
    user_name: str,
    reading: Reading,
    interpretation: dict[str, str],
    show_full_chart: bool = True,
) -> list[str]:
    calendar = reading.calendar
    chart = reading.chart
    title = f"【{user_name}】的六爻结果\n\n所问：{reading.question}\n\n卦号：{reading.reading_id}"
    cast_lines = []
    for line in chart.lines:
        suffix = "，动" if line.moving else ""
        cast_lines.append(
            f"{POSITIONS[line.position]}：{' '.join(line.faces)} → {line.old_young}{suffix}"
        )
    moving = "、".join(POSITIONS[pos] for pos in chart.moving_lines) or "无"
    changed_name = chart.changed_name if chart.moving_lines else "无"
    flags = "、".join(chart.structure_flags) or "无"
    chart_text = (
        f"起卦时间：{calendar.time_text}\n"
        f"干支：{calendar.year_gz}年 {calendar.month_gz}月 {calendar.day_gz}日 {calendar.time_gz}时\n"
        f"月建：{calendar.month_branch}　日辰：{calendar.day_branch}　旬空：{''.join(calendar.void_branches)}\n\n"
        "投掷结果：\n" + "\n".join(cast_lines) + "\n\n"
        f"本卦：{chart.original_name}\n变卦：{changed_name}\n"
        f"卦宫：{chart.palace}宫·{chart.palace_stage}\n"
        f"动爻：{moving}\n世爻：{POSITIONS[chart.shi_position]}　应爻：{POSITIONS[chart.ying_position]}\n"
        f"整体结构：{flags}"
    )
    if show_full_chart:
        chart_text += "\n\n六爻简盘（上爻至初爻）：\n" + render_chart(chart)
    hexagram_text = interpretation.get("hexagram_reading") or interpretation.get(
        "overall", ""
    )
    moving_text = interpretation.get("moving_line_reading") or interpretation.get(
        "moving_lines", ""
    )
    liuqin_text = interpretation.get("liuqin_analysis") or interpretation.get(
        "relations_and_conclusion", ""
    )
    conclusion_text = (interpretation.get("conclusion") or "").strip()
    nodes = [title]
    if conclusion_text:
        nodes.append("【结论】\n\n" + conclusion_text)
    nodes += [
        chart_text,
        "【卦象整体】\n\n"
        + _with_references(
            _hexagram_reference_text(reading),
            hexagram_text or "本次卦象整体解读生成失败。",
        ),
    ]
    if chart.moving_lines:
        nodes.append(
            "【动爻】\n\n"
            + _with_references(
                _moving_line_reference_text(reading),
                moving_text or "本次动爻解读生成失败。",
            )
        )
    nodes.append("【六亲分析】\n\n" + (liuqin_text or "本次六亲分析生成失败。"))
    return nodes
