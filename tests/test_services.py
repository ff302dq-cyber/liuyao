import asyncio
import sys
import types
from datetime import datetime
from zoneinfo import ZoneInfo

from astrbot_plugin_jia_liuyao.renderer.forward_renderer import render_forward_texts
from astrbot_plugin_jia_liuyao.services.forward_service import send_reading_forward
from astrbot_plugin_jia_liuyao.services.identity_service import display_name
from astrbot_plugin_jia_liuyao.services.interpretation_service import (
    parse_interpretation,
    resolve_provider_id,
)
from astrbot_plugin_jia_liuyao.services.reading_service import create_reading


def test_reading_service_invokes_caster_once_and_render_never_casts_again():
    calls = 0

    def caster():
        nonlocal calls
        calls += 1
        return [("花", "字", "字")] * 6, [7] * 6

    reading = asyncio.run(
        create_reading(
            "LY-TEST",
            "今日运势",
            datetime(2026, 8, 6, 12, tzinfo=ZoneInfo("Asia/Shanghai")),
            caster=caster,
        )
    )
    result = render_forward_texts(
        "菌菌",
        reading,
        {
            "hexagram_reading": "整体",
            "moving_line_reading": "不应显示的无动爻内容",
            "liuqin_analysis": "六亲内容",
        },
    )
    assert calls == 1
    assert len(result) == 4
    assert "【菌菌】的六爻结果" in result[0]
    assert result[2].startswith("【卦象整体】")
    assert "卦辞：" in result[2]
    assert "大象：" in result[2]
    assert "变卦：无" in result[1]
    assert result[3].startswith("【六亲分析】")
    assert "不应显示的无动爻内容" not in "\n".join(result)
    serialized = reading.to_dict()
    assert serialized["chart"]["key_interactions"]
    assert all(
        "relation_code" in item and "description" in item
        for item in serialized["chart"]["key_interactions"]
    )


def test_interpretation_json_and_plain_text_fallback():
    parsed = parse_interpretation(
        '```json\n{"conclusion":"零","hexagram_reading":"一","moving_line_reading":"二","liuqin_analysis":"三"}\n```'
    )
    assert parsed == {
        "conclusion": "零",
        "hexagram_reading": "一",
        "moving_line_reading": "二",
        "liuqin_analysis": "三",
    }
    fallback = parse_interpretation("普通文本")
    assert fallback["hexagram_reading"] == "普通文本"
    assert set(fallback) == {
        "conclusion",
        "hexagram_reading",
        "moving_line_reading",
        "liuqin_analysis",
    }


def test_legacy_interpretation_json_is_mapped_without_another_model_call():
    parsed = parse_interpretation(
        '{"overall":"一","moving_lines":"二","relations_and_conclusion":"三"}'
    )
    assert parsed == {
        "conclusion": "",
        "hexagram_reading": "一",
        "moving_line_reading": "二",
        "liuqin_analysis": "三",
    }


def test_heading_fallback_keeps_conclusion():
    parsed = parse_interpretation("结论：偏成。卦象整体：一。动爻：二。六亲分析：三。")
    assert parsed["conclusion"].startswith("偏成")
    assert parsed["liuqin_analysis"].startswith("三")


def test_model_text_is_never_rewritten_by_code():
    parsed = parse_interpretation(
        '{"conclusion":"你是不是太累了，要不是他提醒","hexagram_reading":"一","liuqin_analysis":"三"}'
    )
    assert parsed["conclusion"] == "你是不是太累了，要不是他提醒"


def test_banned_words_are_injected_into_both_prompts():
    from astrbot_plugin_jia_liuyao.prompts.followup_prompt import build_followup_prompt
    from astrbot_plugin_jia_liuyao.prompts.reading_prompt import (
        DEFAULT_BANNED_WORDS,
        banned_words_rule,
    )

    rule = banned_words_rule(None)
    for word in DEFAULT_BANNED_WORDS:
        assert f"「{word}」" in rule
    assert "「稳稳地」" in banned_words_rule(["稳稳地"])
    assert banned_words_rule([]) == ""
    record = {
        "question": "q",
        "cast_time_text": "t",
        "chart_json": {},
        "interpretation_json": {},
    }
    assert "「精准地」" in build_followup_prompt(record, "追问", ["精准地"])


def test_configured_provider_overrides_current_chat_provider():
    class Context:
        def get_provider_by_id(self, provider_id):
            return object() if provider_id == "expensive-model" else None

        async def get_current_chat_provider_id(self, **_kwargs):
            return "default-model"

    event = types.SimpleNamespace(unified_msg_origin="umo")
    context = Context()
    assert (
        asyncio.run(resolve_provider_id(context, event, "expensive-model"))
        == "expensive-model"
    )
    assert asyncio.run(resolve_provider_id(context, event, "")) == "default-model"
    assert (
        asyncio.run(resolve_provider_id(context, event, "removed-model"))
        == "default-model"
    )


def _install_fake_components(monkeypatch):
    class Plain:
        def __init__(self, text):
            self.text = text

    class Node:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

    class Nodes:
        def __init__(self, nodes):
            self.nodes = nodes

        async def to_dict(self):
            return {"messages": [node.kwargs for node in self.nodes]}

    astrbot = types.ModuleType("astrbot")
    api = types.ModuleType("astrbot.api")
    components = types.ModuleType("astrbot.api.message_components")
    components.Plain = Plain
    components.Node = Node
    components.Nodes = Nodes
    astrbot.api = api
    api.message_components = components
    monkeypatch.setitem(sys.modules, "astrbot", astrbot)
    monkeypatch.setitem(sys.modules, "astrbot.api", api)
    monkeypatch.setitem(sys.modules, "astrbot.api.message_components", components)


class _FakeApi:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = []

    async def call_action(self, action, **payload):
        self.calls.append((action, payload))
        if self.error:
            raise self.error
        return self.result


class _FakeEvent:
    def __init__(self, api, group_id="100"):
        self.bot = types.SimpleNamespace(api=api)
        self.group_id = group_id

    def get_self_id(self):
        return "900"

    def get_group_id(self):
        return self.group_id

    def get_sender_id(self):
        return "800"


def test_display_name_uses_raw_group_card_then_nickname():
    event = _FakeEvent(_FakeApi(), group_id="100")
    event.message_obj = types.SimpleNamespace(
        sender=types.SimpleNamespace(card="", nickname="直读昵称"),
        raw_message={"sender": {"card": "群名片", "nickname": "原始昵称"}},
    )
    event.get_sender_name = lambda: "框架昵称"
    assert asyncio.run(display_name(event)) == "群名片"

    event.group_id = ""
    assert asyncio.run(display_name(event)) == "直读昵称"


def test_forward_timeout_or_exception_is_unknown_and_never_retried(monkeypatch):
    _install_fake_components(monkeypatch)
    for error in (TimeoutError("late"), ConnectionError("connection reset")):
        api = _FakeApi(error=error)
        result = asyncio.run(send_reading_forward(_FakeEvent(api), ["一"] * 5, "甲"))
        assert result.status == "unknown"
        assert len(api.calls) == 1


def test_forward_explicit_failure_and_success_message_id(monkeypatch):
    _install_fake_components(monkeypatch)
    failed_api = _FakeApi(result={"status": "failed", "retcode": 1404})
    failed = asyncio.run(send_reading_forward(_FakeEvent(failed_api), ["一"] * 5, "甲"))
    assert failed.status == "failed"
    assert len(failed_api.calls) == 1

    sent_api = _FakeApi(
        result={"status": "ok", "retcode": 0, "data": {"message_id": 42}}
    )
    sent = asyncio.run(
        send_reading_forward(_FakeEvent(sent_api, group_id=""), ["一"] * 5, "甲")
    )
    assert sent.status == "sent"
    assert sent.message_id == "42"
    assert sent_api.calls[0][0] == "send_private_forward_msg"
