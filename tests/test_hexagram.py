from datetime import datetime
from zoneinfo import ZoneInfo

from astrbot_plugin_jia_liuyao.core.calendar import build_calendar_info
from astrbot_plugin_jia_liuyao.core.hexagram import build_chart
from astrbot_plugin_jia_liuyao.core.palace import PALACE_LOOKUP

CAL = build_calendar_info(datetime(2026, 8, 6, 22, 0, tzinfo=ZoneInfo("Asia/Shanghai")))


def faces(face="花"):
    return [(face, face, face)] * 6


def test_palace_lookup_covers_all_64_hexagrams():
    assert len(PALACE_LOOKUP) == 64
    assert len(set(PALACE_LOOKUP)) == 64


def test_pure_qian_and_all_moving_change_to_kun():
    chart = build_chart(CAL, faces(), [9] * 6)
    assert chart.original_name == "乾为天"
    assert chart.changed_name == "坤为地"
    assert (chart.palace, chart.palace_stage) == ("乾", "本宫")
    assert (chart.shi_position, chart.ying_position) == (6, 3)
    assert chart.moving_lines == [1, 2, 3, 4, 5, 6]
    assert "六冲" in chart.structure_flags
    assert [line.branch for line in chart.lines] == list("子寅辰午申戌")
    assert [line.changed_branch for line in chart.lines] == list("未巳卯丑亥酉")


def test_qian_palace_eight_stage_examples():
    expected = {
        "本宫": "乾为天",
        "一世": "天风姤",
        "二世": "天山遁",
        "三世": "天地否",
        "四世": "风地观",
        "五世": "山地剥",
        "游魂": "火地晋",
        "归魂": "火天大有",
    }
    names = {}
    for bits, (palace, stage, _, _) in PALACE_LOOKUP.items():
        if palace != "乾":
            continue
        values = [7 if bit else 8 for bit in bits]
        names[stage] = build_chart(CAL, [("花", "字", "字")] * 6, values).original_name
    assert names == expected


def test_moving_relations_are_calculated_from_same_chart():
    chart = build_chart(
        CAL, [("字", "字", "字")] + [("花", "字", "字")] * 5, [6, 7, 7, 7, 7, 7]
    )
    assert chart.lines[0].moving is True
    assert chart.lines[0].changed_branch
    assert all(not line.changed_branch for line in chart.lines[1:])


def test_moving_si_fire_controls_shi_you_metal_in_key_interactions():
    chart = build_chart(
        CAL,
        [("花", "花", "字"), ("字", "字", "字")] + [("花", "花", "字")] * 4,
        [8, 6, 8, 8, 8, 8],
    )
    assert chart.original_name == "坤为地"
    assert chart.shi_position == 6
    interaction = next(
        item
        for item in chart.key_interactions
        if item.source_position == 2 and item.target_position == chart.shi_position
    )
    assert interaction.source_branch == "巳"
    assert interaction.source_element == "火"
    assert interaction.target_branch == "酉"
    assert interaction.target_element == "金"
    assert interaction.relation_code == "controls"
    assert interaction.description == "二爻巳火克世爻酉金"


def test_moving_shi_line_never_creates_self_interaction():
    chart = build_chart(
        CAL,
        [("花", "花", "字")] * 5 + [("字", "字", "字")],
        [8, 8, 8, 8, 8, 6],
    )
    assert chart.shi_position == 6
    assert all(
        item.source_position != item.target_position
        for item in chart.key_interactions
    )


def test_primary_focus_candidates_only_add_nonduplicate_moving_relations():
    chart = build_chart(
        CAL,
        [("花", "花", "字"), ("字", "字", "字")] + [("花", "花", "字")] * 4,
        [8, 6, 8, 8, 8, 8],
        primary_focus="妻财",
    )
    focus_interaction = next(
        item
        for item in chart.key_interactions
        if item.source_position == 2 and item.target_role == "主要观察对象：妻财"
    )
    assert focus_interaction.target_position == 5
    pairs = [
        (item.source_position, item.target_position)
        for item in chart.key_interactions
        if item.source_position == 2
    ]
    assert len(pairs) == len(set(pairs))
