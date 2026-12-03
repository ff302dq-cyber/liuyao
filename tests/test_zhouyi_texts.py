import asyncio
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from astrbot_plugin_jia_liuyao.core.hexagram_names import HEXAGRAM_NAMES
from astrbot_plugin_jia_liuyao.core.zhouyi_texts import (
    CANONICAL_NAME_MAP,
    ZhouyiTextRepository,
)
from astrbot_plugin_jia_liuyao.prompts.reading_prompt import build_reading_prompt
from astrbot_plugin_jia_liuyao.renderer.forward_renderer import render_forward_texts
from astrbot_plugin_jia_liuyao.services.reading_service import create_reading

PLUGIN_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PLUGIN_DIR / "data"


def _contains_key(value, key):
    if isinstance(value, dict):
        return key in value or any(_contains_key(item, key) for item in value.values())
    if isinstance(value, list):
        return any(_contains_key(item, key) for item in value)
    return False


def _caster(values):
    def cast():
        return [("字", "字", "字")] * 6, list(values)

    return cast


def _prompt_reading(context, moving_positions):
    return {
        "reading_id": "LY-ZHOUYI-TEST",
        "question": "测试问题",
        "question_category": "其他",
        "question_profile": {"primary_focus": "世爻"},
        "chart": {"moving_lines": moving_positions, "key_interactions": []},
        "zhouyi_context": context.to_dict(),
    }


def test_formal_databases_are_complete_and_have_no_source_title():
    hexagram_document = json.loads(
        (DATA_DIR / "zhouyi_hexagrams.json").read_text(encoding="utf-8")
    )
    line_document = json.loads(
        (DATA_DIR / "zhouyi_lines.json").read_text(encoding="utf-8")
    )
    hexagrams = hexagram_document["hexagrams"]
    lines = line_document["lines"]
    assert len(hexagrams) == 64
    assert {item["index"] for item in hexagrams.values()} == set(range(1, 65))
    assert len(lines) == 64
    assert sum(len(group) for group in lines.values()) == 384
    assert all(set(group) == {str(position) for position in range(1, 7)} for group in lines.values())
    assert not _contains_key(hexagram_document, "source_title")
    assert not _contains_key(line_document, "source_title")
    assert {name for name, item in hexagrams.items() if "special_use" in item} == {
        "乾为天",
        "坤为地",
    }


def test_all_core_names_and_lines_use_exact_canonical_lookup():
    repository = ZhouyiTextRepository()
    core_names = set(HEXAGRAM_NAMES.values())
    assert len(core_names) == 64
    assert CANONICAL_NAME_MAP == {name: name for name in core_names}
    assert repository.hexagram_count == 64
    assert repository.line_count == 384
    for name in core_names:
        assert repository.get_hexagram(name).name == name
        assert [repository.get_line(name, position).position for position in range(1, 7)] == list(range(1, 7))


def test_kun_second_moving_line_context_and_prompt_only_include_required_texts():
    reading = asyncio.run(
        create_reading(
            "LY-KUN-2",
            "这件事接下来怎么发展",
            datetime(2026, 8, 6, 12, tzinfo=ZoneInfo("Asia/Shanghai")),
            caster=_caster([8, 6, 8, 8, 8, 8]),
        )
    )
    assert reading.chart.original_name == "坤为地"
    assert reading.chart.changed_name == "地水师"
    assert reading.chart.moving_lines == [2]
    assert reading.zhouyi_context is not None
    assert [line.position for line in reading.zhouyi_context.moving_lines] == [2]
    prompt = build_reading_prompt(reading.to_dict())
    assert "坤为地" in prompt
    assert "元亨，利牝马之贞。君子有攸往，先迷后得主。" in prompt
    assert "地势坤，君子以厚德载物。" in prompt
    assert "六二" in prompt
    assert "直方大，不习无不利。" in prompt
    assert "地水师" in prompt
    assert "贞，丈人吉，无咎。" in prompt
    assert "地中有水，师；君子以容民畜众。" in prompt
    assert "履霜，坚冰至。" not in prompt
    assert "在师中吉，无咎；王三锡命。" not in prompt
    nodes = render_forward_texts(
        "测试者",
        reading,
        {
            "hexagram_reading": "卦象解释",
            "moving_line_reading": "动爻解释",
            "liuqin_analysis": "六亲内容",
        },
    )
    assert len(nodes) == 5
    assert "「元亨，利牝马之贞。君子有攸往，先迷后得主。" in nodes[2]
    assert "「贞，丈人吉，无咎。」" in nodes[2]
    assert "「地势坤，君子以厚德载物。」" in nodes[2]
    assert "「直方大，不习无不利。」" in nodes[3]
    assert nodes[4].startswith("【六亲分析】")


def test_static_hexagram_loads_no_line_text_and_node_four_uses_model_analysis():
    repository = ZhouyiTextRepository()
    context = repository.build_context("坤为地", "坤为地", [])
    prompt = build_reading_prompt(_prompt_reading(context, []))
    assert context.moving_lines == []
    assert "本卦无动爻，不生成变卦和动爻解读节点" in prompt
    assert "变卦：" not in prompt
    for position in range(1, 7):
        assert repository.get_line("坤为地", position).yaoci not in prompt

    reading = asyncio.run(
        create_reading(
            "LY-STATIC",
            "今日运势",
            datetime(2026, 8, 6, 12, tzinfo=ZoneInfo("Asia/Shanghai")),
            caster=_caster([8] * 6),
        )
    )
    nodes = render_forward_texts(
        "测试者",
        reading,
        {
            "hexagram_reading": "整体",
            "moving_line_reading": "不应出现",
            "liuqin_analysis": "六亲内容",
        },
    )
    assert len(nodes) == 4
    assert all(not node.startswith("【动爻】") for node in nodes)
    assert nodes[3].startswith("【六亲分析】")
    assert "不应出现" not in "\n".join(nodes)


def test_three_moving_lines_include_only_original_selected_lines():
    repository = ZhouyiTextRepository()
    positions = [1, 3, 5]
    context = repository.build_context("坤为地", "乾为天", positions)
    prompt = build_reading_prompt(_prompt_reading(context, positions))
    assert [line.position for line in context.moving_lines] == positions
    for position in positions:
        assert repository.get_line("坤为地", position).yaoci in prompt
        assert repository.get_line("乾为天", position).yaoci not in prompt
    for position in (2, 4, 6):
        assert repository.get_line("坤为地", position).yaoci not in prompt


def test_unavailable_text_context_forbids_model_memory_completion():
    reading = asyncio.run(
        create_reading(
            "LY-NO-TEXT",
            "测试问题",
            datetime(2026, 8, 6, 12, tzinfo=ZoneInfo("Asia/Shanghai")),
            caster=_caster([8] * 6),
            zhouyi_error="测试读取失败",
        )
    )
    prompt = build_reading_prompt(reading.to_dict())
    assert reading.zhouyi_context is not None
    assert reading.zhouyi_context.status == "unavailable"
    assert "资料读取失败：测试读取失败" in prompt
    assert "严禁凭记忆补写" in prompt
