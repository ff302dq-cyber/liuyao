from astrbot_plugin_jia_liuyao.core.casting import cast_six_lines, line_value


def test_all_three_coin_combinations():
    cases = {
        ("花", "花", "花"): 9,
        ("花", "花", "字"): 8,
        ("花", "字", "花"): 8,
        ("字", "花", "花"): 8,
        ("花", "字", "字"): 7,
        ("字", "花", "字"): 7,
        ("字", "字", "花"): 7,
        ("字", "字", "字"): 6,
    }
    assert {faces: line_value(faces) for faces in cases} == cases


def test_cast_calls_picker_exactly_eighteen_times_and_orders_bottom_up():
    source = iter(["花"] * 3 + ["字"] * 3 + ["花", "字", "字"] * 4)
    calls = 0

    def picker(_):
        nonlocal calls
        calls += 1
        return next(source)

    faces, values = cast_six_lines(picker)
    assert calls == 18
    assert len(faces) == len(values) == 6
    assert faces[0] == ("花", "花", "花")
    assert faces[-1] == ("花", "字", "字")
    assert values[:2] == [9, 6]
