from __future__ import annotations

BRANCH_ELEMENTS = {
    "子": "水",
    "丑": "土",
    "寅": "木",
    "卯": "木",
    "辰": "土",
    "巳": "火",
    "午": "火",
    "未": "土",
    "申": "金",
    "酉": "金",
    "戌": "土",
    "亥": "水",
}
GENERATES = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
CONTROLS = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}


def six_relative(line_element: str, palace_element: str) -> str:
    if line_element == palace_element:
        return "兄弟"
    if GENERATES[line_element] == palace_element:
        return "父母"
    if GENERATES[palace_element] == line_element:
        return "子孙"
    if CONTROLS[line_element] == palace_element:
        return "官鬼"
    return "妻财"


def source_effect(source_element: str, line_element: str) -> str:
    if source_element == line_element:
        return "同气旺扶"
    if GENERATES[source_element] == line_element:
        return "得生扶"
    if CONTROLS[source_element] == line_element:
        return "受克"
    if GENERATES[line_element] == source_element:
        return "泄气"
    return "耗力"
