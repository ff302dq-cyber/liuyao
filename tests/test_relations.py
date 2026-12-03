from astrbot_plugin_jia_liuyao.core.relations import (
    are_punishing,
    get_element_interaction,
    moving_change_relations,
    static_line_states,
    structure_flags,
)


def test_directional_element_interactions():
    fire_to_metal = get_element_interaction("火", "金")
    assert fire_to_metal.relation_code == "controls"
    assert "火克金" in fire_to_metal.description

    metal_to_fire = get_element_interaction("金", "火")
    assert metal_to_fire.relation_code == "controlled_by"
    assert "金受火克" in metal_to_fire.description

    water_to_wood = get_element_interaction("水", "木")
    assert water_to_wood.relation_code == "generates"
    assert "水生木" in water_to_wood.description

    wood_to_water = get_element_interaction("木", "水")
    assert wood_to_water.relation_code == "generated_by"
    assert "木得水生" in wood_to_water.description

    earth_to_earth = get_element_interaction("土", "土")
    assert earth_to_earth.relation_code == "same"


def test_static_line_states_cover_empty_break_clash_combine_harm_and_tomb():
    month_state, day_state, flags = static_line_states("卯", "酉", "戌", ("寅", "卯"))
    assert month_state == "受克"
    assert day_state == "耗力"
    assert {"旬空", "月破", "合日"} <= set(flags)

    _, _, flags = static_line_states("辰", "卯", "酉", ("午", "未"))
    assert {"害月", "合日"} <= set(flags)
    _, _, flags = static_line_states("丑", "辰", "申", ("午", "未"))
    assert "入墓" in flags
    assert are_punishing("子", "卯")
    assert are_punishing("辰", "辰")


def test_moving_change_relations_cover_supported_fixed_rules():
    assert "回头生" in moving_change_relations("寅", "子", "寅", ("戌", "亥"))
    assert "回头克" in moving_change_relations("巳", "子", "寅", ("戌", "亥"))
    assert {"化进神", "化空", "化破"} <= set(
        moving_change_relations("亥", "子", "午", ("子", "丑"))
    )
    assert "化退神" in moving_change_relations("子", "亥", "寅", ("戌", "丑"))
    assert "化墓" in moving_change_relations("寅", "未", "子", ("戌", "亥"))
    assert "化合" in moving_change_relations("子", "丑", "寅", ("戌", "亥"))
    assert {"化冲", "反吟"} <= set(
        moving_change_relations("子", "午", "寅", ("戌", "亥"))
    )
    assert "伏吟" in moving_change_relations("子", "子", "寅", ("戌", "亥"))


def test_six_clash_and_six_combine_structure_flags():
    assert structure_flags(list("子寅辰午申戌")) == ["六冲"]
    assert structure_flags(["子", "寅", "卯", "丑", "亥", "戌"]) == ["六合"]


def test_same_branch_punishment_only_for_self_punishing_branches():
    from astrbot_plugin_jia_liuyao.core.relations import are_punishing

    assert are_punishing("辰", "辰")
    assert are_punishing("亥", "亥")
    assert not are_punishing("寅", "寅")
    assert not are_punishing("丑", "丑")
    assert are_punishing("寅", "巳")
    assert are_punishing("丑", "戌")
    assert are_punishing("子", "卯")
