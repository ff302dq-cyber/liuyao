from __future__ import annotations

import json

from .reading_prompt import banned_words_rule


def build_followup_prompt(record: dict, followup: str, banned_words=None) -> str:
    banned = banned_words_rule(banned_words)
    return f"""这是对既有六爻结果的追问，禁止重新起卦，禁止修改原卦任何数据。

原问题：{record["question"]}
原起卦时间：{record["cast_time_text"]}
原卦盘：
{json.dumps(record["chart_json"], ensure_ascii=False, indent=2)}
此前解释：
{json.dumps(record["interpretation_json"], ensure_ascii=False, indent=2)}
用户本次追问：{followup}

请沿用原卦，只回答本次问题。涉及应期时结合用神、动爻、旬空、月破、冲合和变爻。
回答方式：
1. 第一句按追问的类型直接回答：是非题说能不能，选择题说选哪个或更偏哪个方向，时间题说大概什么时候，怎么办就给具体做法。证据不足时直说"卦里看不太出来"，再给出你更倾向的判断。"先难后易"这类说法只有盘面确有依据时才能用。
2. 然后用两三句大白话讲依据。用到术语时顺手解释它在这一卦里的意思。
3. 不要输出 JSON，不要出现任何英文字段名或代码名，不要重新排盘。
保持当前 Persona 的人格和语言习惯。只输出普通文本。

{banned}
"""
