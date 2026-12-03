import types

from astrbot_plugin_jia_liuyao.prompts.reading_prompt import build_reading_prompt
from astrbot_plugin_jia_liuyao.services.identity_service import (
    explicitly_mentions_bot,
    extract_command_question,
    has_explicit_wake_prefix,
    is_ly_command_text,
)
from astrbot_plugin_jia_liuyao.services.reading_service import classify_question


def test_command_uses_configured_prefix_instead_of_hardcoded_plus():
    assert extract_command_question("!ly 考试能过吗", ["!"]) == "考试能过吗"
    assert extract_command_question("ly", ["!"]) == "今日运势"
    assert extract_command_question("!ly   ", ["!"]) == "今日运势"
    assert extract_command_question("+ly 问题", ["!"]) is None
    assert is_ly_command_text("!ly 问题", ["!"])


def _group_event(message, raw_message=""):
    return types.SimpleNamespace(
        message_str="普通群聊",
        message_obj=types.SimpleNamespace(message=message, raw_message=raw_message),
        get_self_id=lambda: "900",
    )


def test_group_followup_requires_explicit_prefix_or_at_current_bot():
    ordinary = _group_event(
        [
            {"type": "reply", "data": {"id": "42"}},
            {"type": "text", "data": {"text": "我在和群友聊天"}},
        ]
    )
    assert not has_explicit_wake_prefix(ordinary, ["!"])
    assert not explicitly_mentions_bot(ordinary)

    prefixed = _group_event(
        [
            {"type": "reply", "data": {"id": "42"}},
            {"type": "text", "data": {"text": "!什么时候有结果"}},
        ]
    )
    assert has_explicit_wake_prefix(prefixed, ["!"])

    at_bot = _group_event(
        [
            {"type": "reply", "data": {"id": "42"}},
            {"type": "at", "data": {"qq": "900"}},
            {"type": "text", "data": {"text": "什么时候有结果"}},
        ]
    )
    assert explicitly_mentions_bot(at_bot)
    at_other = _group_event([{"type": "at", "data": {"qq": "901"}}])
    assert not explicitly_mentions_bot(at_other)


def test_wake_prefix_can_be_read_from_onebot_raw_text_after_reply_segment():
    event = _group_event([], "[CQ:reply,id=42]!继续看看")
    assert has_explicit_wake_prefix(event, ["!"])


def test_relationship_gender_rules_for_default_female_querent():
    male = classify_question("我和这个男生能不能在一起")
    assert male.category == "感情关系"
    assert male.querent_gender == "女性"
    assert male.object_gender == "男性"
    assert male.auxiliary_focus == ["官鬼"]

    female = classify_question("我和她能不能在一起")
    assert female.object_gender == "女性"
    assert female.primary_focus == "世应关系"
    assert female.auxiliary_focus == ["妻财"]

    unknown = classify_question("我和ta有可能吗")
    assert unknown.object_gender == "不明确"
    assert unknown.auxiliary_focus == ["官鬼", "妻财"]


def test_female_romance_without_specific_object_and_non_romance_guard():
    future = classify_question("我什么时候能谈女朋友")
    assert future.category == "感情关系"
    assert future.has_specific_object is False
    assert future.object_gender == "女性"
    assert future.auxiliary_focus == ["妻财"]
    female_fate = classify_question("今年有没有女性桃花")
    assert female_fate.category == "感情关系"
    assert female_fate.has_specific_object is False
    assert female_fate.object_gender == "女性"
    assert female_fate.auxiliary_focus == ["妻财"]
    work = classify_question("我姐姐能不能找到工作")
    assert work.category == "工作求职"
    assert work.primary_focus == "官鬼"
    assert work.auxiliary_focus == ["世爻", "应爻"]


def test_relationship_constraints_are_only_added_to_relationship_prompt():
    base = {
        "question": "测试",
        "question_profile": {},
    }
    romance = build_reading_prompt({**base, "question_category": "感情关系"})
    work = build_reading_prompt({**base, "question_category": "工作求职"})
    assert "求卦者默认是女性" in romance
    assert "不得根据昵称、头像、资料或历史上下文猜测性别" in romance
    assert "求卦者默认是女性" not in work


def test_reading_prompt_uses_precomputed_key_interaction_as_fixed_fact():
    reading = {
        "question": "测试",
        "question_category": "其他",
        "question_profile": {},
        "chart": {
            "key_interactions": [
                {
                    "relation_code": "controls",
                    "description": "二爻巳火克世爻酉金",
                }
            ]
        },
    }
    prompt = build_reading_prompt(reading)
    assert "【代码已确定的关键生克关系】" in prompt
    assert "二爻巳火克世爻酉金" in prompt
    assert "不得自行判断任意两爻之间的五行生克" in prompt
    assert "二爻巳火生世爻酉金" not in prompt
    assert "父母爻发动来生世爻" not in prompt


def test_qita_and_tamen_do_not_count_as_male_object():
    profile = classify_question("我和喜欢的人其他方面合不合适")
    assert profile.object_gender == "不明确"
    profile = classify_question("他们会不会让我们在一起")
    assert profile.object_gender == "不明确"
    profile = classify_question("他喜欢我吗")
    assert profile.object_gender == "男性"


def test_reading_prompt_requires_plain_conclusion():
    from astrbot_plugin_jia_liuyao.prompts.reading_prompt import BASE_RULES

    assert "必须下结论" in BASE_RULES
    assert "说人话" in BASE_RULES


def test_conclusion_rules_follow_question_type_and_limit_xian_nan_hou_yi():
    from astrbot_plugin_jia_liuyao.prompts.reading_prompt import BASE_RULES

    assert "选哪个、去哪里" in BASE_RULES
    assert "不要把它当成万能结论" in BASE_RULES
    assert '"偏成""偏不成""先难后易""暂时未定"' not in BASE_RULES
