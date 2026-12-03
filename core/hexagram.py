from __future__ import annotations

from .hexagram_names import HEXAGRAM_NAMES
from .hidden_lines import attach_hidden_lines
from .models import CalendarInfo, Chart, Line
from .najia import najia_for_bits
from .palace import BITS_TRIGRAM, PALACE_ELEMENTS, get_palace_info
from .relations import (
    build_key_interactions,
    moving_change_relations,
    static_line_states,
    structure_flags,
)
from .six_relatives import BRANCH_ELEMENTS, six_relative
from .six_spirits import six_spirits

OLD_YOUNG = {6: "老阴", 7: "少阳", 8: "少阴", 9: "老阳"}


def _hexagram_name(bits: tuple[int, ...]) -> str:
    lower = BITS_TRIGRAM[tuple(bits[:3])]
    upper = BITS_TRIGRAM[tuple(bits[3:])]
    return HEXAGRAM_NAMES[(upper, lower)]


def build_chart(
    calendar: CalendarInfo,
    faces: list[tuple[str, str, str]],
    line_values: list[int],
    primary_focus: str = "",
) -> Chart:
    if len(faces) != 6 or len(line_values) != 6:
        raise ValueError("六爻必须恰好包含六组三钱结果")
    original_bits = tuple(1 if value in (7, 9) else 0 for value in line_values)
    changed_bits = tuple(
        bit ^ (1 if value in (6, 9) else 0)
        for bit, value in zip(original_bits, line_values, strict=True)
    )
    palace, stage, shi, ying = get_palace_info(original_bits)
    palace_element = PALACE_ELEMENTS[palace]
    original_najia = najia_for_bits(original_bits)
    changed_najia = najia_for_bits(changed_bits)
    spirits = six_spirits(calendar.day_stem)
    lines: list[Line] = []
    for index, value in enumerate(line_values, 1):
        stem, branch = original_najia[index - 1]
        changed_stem, changed_branch = changed_najia[index - 1]
        element = BRANCH_ELEMENTS[branch]
        relative = six_relative(element, palace_element)
        moving = value in (6, 9)
        month_state, day_state, flags = static_line_states(
            branch,
            calendar.month_branch,
            calendar.day_branch,
            calendar.void_branches,
        )
        line = Line(
            position=index,
            value=value,
            faces=faces[index - 1],
            yin_yang="阳" if original_bits[index - 1] else "阴",
            old_young=OLD_YOUNG[value],
            moving=moving,
            stem=stem,
            branch=branch,
            element=element,
            relative=relative,
            spirit=spirits[index - 1],
            shi_ying="世" if index == shi else "应" if index == ying else "",
            month_state=month_state,
            day_state=day_state,
            relations=flags,
        )
        if moving:
            line.changed_stem = changed_stem
            line.changed_branch = changed_branch
            line.changed_relative = six_relative(
                BRANCH_ELEMENTS[changed_branch], palace_element
            )
            line.change_relations = moving_change_relations(
                branch,
                changed_branch,
                calendar.month_branch,
                calendar.void_branches,
            )
        lines.append(line)
    attach_hidden_lines(lines, palace, palace_element)
    branches = [line.branch for line in lines]
    flags = structure_flags(branches)
    if stage in ("游魂", "归魂"):
        flags.append(stage)
    key_interactions = build_key_interactions(lines, shi, ying, primary_focus)
    return Chart(
        original_bits=original_bits,  # type: ignore[arg-type]
        changed_bits=changed_bits,  # type: ignore[arg-type]
        original_name=_hexagram_name(original_bits),
        changed_name=_hexagram_name(changed_bits),
        lower_trigram=BITS_TRIGRAM[tuple(original_bits[:3])],
        upper_trigram=BITS_TRIGRAM[tuple(original_bits[3:])],
        palace=palace,
        palace_element=palace_element,
        palace_stage=stage,
        shi_position=shi,
        ying_position=ying,
        moving_lines=[
            index for index, value in enumerate(line_values, 1) if value in (6, 9)
        ],
        structure_flags=flags,
        lines=lines,
        key_interactions=key_interactions,
    )
