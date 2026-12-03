from __future__ import annotations

from .models import ElementInteraction, KeyInteraction, Line
from .six_relatives import BRANCH_ELEMENTS, CONTROLS, GENERATES, source_effect

CLASH = {"子": "午", "丑": "未", "寅": "申", "卯": "酉", "辰": "戌", "巳": "亥"}
CLASH.update({value: key for key, value in tuple(CLASH.items())})
COMBINE = {"子": "丑", "寅": "亥", "卯": "戌", "辰": "酉", "巳": "申", "午": "未"}
COMBINE.update({value: key for key, value in tuple(COMBINE.items())})
HARM = {"子": "未", "丑": "午", "寅": "巳", "卯": "辰", "申": "亥", "酉": "戌"}
HARM.update({value: key for key, value in tuple(HARM.items())})
TOMBS = {"木": "未", "火": "戌", "土": "辰", "金": "丑", "水": "辰"}
ADVANCE = {
    "亥": "子",
    "寅": "卯",
    "巳": "午",
    "申": "酉",
    "丑": "辰",
    "辰": "未",
    "未": "戌",
    "戌": "丑",
}
RETREAT = {value: key for key, value in ADVANCE.items()}
POSITION_NAMES = {1: "初爻", 2: "二爻", 3: "三爻", 4: "四爻", 5: "五爻", 6: "上爻"}
SIX_RELATIVES = {"兄弟", "父母", "子孙", "妻财", "官鬼"}


def get_element_interaction(
    source_element: str,
    target_element: str,
) -> ElementInteraction:
    """返回 source 对 target 的方向明确的五行作用。"""
    if source_element == target_element:
        return ElementInteraction(
            source_element, target_element, "same", f"{source_element}与{target_element}同五行"
        )
    if GENERATES[source_element] == target_element:
        return ElementInteraction(
            source_element,
            target_element,
            "generates",
            f"{source_element}生{target_element}",
        )
    if CONTROLS[source_element] == target_element:
        return ElementInteraction(
            source_element,
            target_element,
            "controls",
            f"{source_element}克{target_element}",
        )
    if GENERATES[target_element] == source_element:
        return ElementInteraction(
            source_element,
            target_element,
            "generated_by",
            f"{source_element}得{target_element}生",
        )
    if CONTROLS[target_element] == source_element:
        return ElementInteraction(
            source_element,
            target_element,
            "controlled_by",
            f"{source_element}受{target_element}克",
        )
    raise ValueError(f"无法确定五行关系：{source_element} -> {target_element}")


def _interaction_label(line: Line, role: str) -> str:
    if role in {"世爻", "应爻"}:
        return role
    position = POSITION_NAMES[line.position]
    if role.startswith("主要观察对象："):
        return f"{position}（{role}）"
    return position


def _build_key_interaction(
    source: Line,
    target: Line,
    source_role: str,
    target_role: str,
) -> KeyInteraction:
    relation = get_element_interaction(source.element, target.element)
    source_text = f"{_interaction_label(source, source_role)}{source.branch}{source.element}"
    target_text = f"{_interaction_label(target, target_role)}{target.branch}{target.element}"
    if relation.relation_code == "generates":
        description = f"{source_text}生{target_text}"
    elif relation.relation_code == "controls":
        description = f"{source_text}克{target_text}"
    elif relation.relation_code == "same":
        description = f"{source_text}与{target_text}同五行"
    elif relation.relation_code == "generated_by":
        description = f"{source_text}得{target_text}生"
    else:
        description = f"{source_text}受{target_text}克"
    return KeyInteraction(
        source_position=source.position,
        target_position=target.position,
        source_role=source_role,
        target_role=target_role,
        source_stem=source.stem,
        source_branch=source.branch,
        source_element=source.element,
        target_stem=target.stem,
        target_branch=target.branch,
        target_element=target.element,
        relation_code=relation.relation_code,
        description=description,
    )


def build_key_interactions(
    lines: list[Line],
    shi_position: int,
    ying_position: int,
    primary_focus: str = "",
) -> list[KeyInteraction]:
    """生成动爻、世应和主要观察候选之间的确定五行关系。"""
    by_position = {line.position: line for line in lines}
    shi_line = by_position[shi_position]
    ying_line = by_position[ying_position]
    moving_lines = [line for line in lines if line.moving]
    result: list[KeyInteraction] = []

    def add(source: Line, target: Line, source_role: str, target_role: str) -> None:
        if source.position == target.position:
            return
        result.append(_build_key_interaction(source, target, source_role, target_role))

    for moving_line in moving_lines:
        add(moving_line, shi_line, "动爻", "世爻")
        add(moving_line, ying_line, "动爻", "应爻")
    add(shi_line, ying_line, "世爻", "应爻")
    add(ying_line, shi_line, "应爻", "世爻")

    focus = str(primary_focus or "").strip()
    if focus == "世爻":
        focus_targets = [shi_line]
    elif focus == "应爻":
        focus_targets = [ying_line]
    elif focus in SIX_RELATIVES:
        focus_targets = [line for line in lines if line.relative == focus]
    else:
        focus_targets = []
    existing_pairs = {
        (interaction.source_position, interaction.target_position)
        for interaction in result
    }
    for moving_line in moving_lines:
        for target in focus_targets:
            pair = (moving_line.position, target.position)
            if moving_line.position == target.position or pair in existing_pairs:
                continue
            result.append(
                _build_key_interaction(
                    moving_line,
                    target,
                    "动爻",
                    f"主要观察对象：{focus}",
                )
            )
            existing_pairs.add(pair)
    return result


def are_punishing(a: str, b: str) -> bool:
    if a == b and a in "辰午酉亥":
        return True
    if {a, b} == {"子", "卯"}:
        return True
    if a == b:
        return False
    return (a in "寅巳申" and b in "寅巳申") or (a in "丑未戌" and b in "丑未戌")


def static_line_states(
    branch: str,
    month_branch: str,
    day_branch: str,
    void_branches: tuple[str, str],
) -> tuple[str, str, list[str]]:
    element = BRANCH_ELEMENTS[branch]
    month_state = source_effect(BRANCH_ELEMENTS[month_branch], element)
    day_state = source_effect(BRANCH_ELEMENTS[day_branch], element)
    flags = []
    if branch in void_branches:
        flags.append("旬空")
    if CLASH[branch] == month_branch:
        flags.append("月破")
    if CLASH[branch] == day_branch:
        flags.append("日冲")
    for label, other, table in (
        ("合月", month_branch, COMBINE),
        ("合日", day_branch, COMBINE),
        ("害月", month_branch, HARM),
        ("害日", day_branch, HARM),
    ):
        if table[branch] == other:
            flags.append(label)
    if are_punishing(branch, month_branch):
        flags.append("刑月")
    if are_punishing(branch, day_branch):
        flags.append("刑日")
    if TOMBS[element] in (month_branch, day_branch):
        flags.append("入墓")
    return month_state, day_state, flags


def moving_change_relations(
    original_branch: str,
    changed_branch: str,
    month_branch: str,
    void_branches: tuple[str, str],
) -> list[str]:
    original_element = BRANCH_ELEMENTS[original_branch]
    changed_element = BRANCH_ELEMENTS[changed_branch]
    flags = []
    if GENERATES[changed_element] == original_element:
        flags.append("回头生")
    if CONTROLS[changed_element] == original_element:
        flags.append("回头克")
    if ADVANCE.get(original_branch) == changed_branch:
        flags.append("化进神")
    if RETREAT.get(original_branch) == changed_branch:
        flags.append("化退神")
    if changed_branch in void_branches:
        flags.append("化空")
    if CLASH[changed_branch] == month_branch:
        flags.append("化破")
    if TOMBS[original_element] == changed_branch:
        flags.append("化墓")
    if COMBINE[original_branch] == changed_branch:
        flags.append("化合")
    if CLASH[original_branch] == changed_branch:
        flags.append("化冲")
        flags.append("反吟")
    if original_branch == changed_branch:
        flags.append("伏吟")
    return list(dict.fromkeys(flags))


def structure_flags(branches: list[str]) -> list[str]:
    pairs = ((0, 3), (1, 4), (2, 5))
    flags = []
    if all(CLASH[branches[a]] == branches[b] for a, b in pairs):
        flags.append("六冲")
    if all(COMBINE[branches[a]] == branches[b] for a, b in pairs):
        flags.append("六合")
    return flags
