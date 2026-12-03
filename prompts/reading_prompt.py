from __future__ import annotations

import json

BASE_RULES = """你正在解释代码已经排好的六爻盘。
禁止重新起卦。禁止修改卦名、动爻、变卦、卦宫、世应、纳甲、六亲、六神、旬空及日月关系。
所有判断都要能追溯到给定盘面。

【说人话】
读这份解读的是普通群友，大多数人不懂六爻。
每一段先说"这对你问的事意味着什么"，再补上六爻依据。
用到术语（世爻、应爻、用神、旬空、月破、回头克、化进神等）时，紧接着用一句大白话说明它在这一卦里是什么意思。
句子要短，一句只讲一件事；不要堆古文，不要用四字套话凑字数。
输出里禁止出现任何英文字段名或代码名（例如 primary_focus、auxiliary_focus、key_interactions、question_profile、relation_code），一律换成中文说法。

【必须下结论】
先看清所问之事属于哪一类，再用对应的方式正面回答：
- 问"能不能、会不会、成不成"：直接说能还是不能，或者倾向哪边。
- 问"选哪个、去哪里、A 还是 B"：直接说更推荐哪个选项；问题里没列选项时，说出卦象更支持的方向或特点（例如偏哪个方位、偏近还是偏远、偏热闹还是偏安静），不要答成"能不能成"。
- 问"什么时候"：给出时间上的倾向；卦里看不出来就直说看不出来。
- 问"怎么办、要注意什么"：给出具体做法。
- 今日运势：说今天整体偏顺还是偏累，最该注意什么。
同时说明把握大小（较有把握、一般、把握不大）。
盘面里有利和不利的信号同时存在时，说清楚哪边更重、为什么，再给倾向；不能只罗列信号不表态。
"先难后易""好事多磨"这类说法，只有在问的是一件事的进展、而且盘面确实有先受阻后转好的依据时才能用，并且要点明依据；不要把它当成万能结论。
卦里能看出时间点、转折条件或关键人时，要点出来；看不出来就直说，不要硬编。

保持已有 Persona 的人格与语言习惯。"""

DEFAULT_BANNED_WORDS = ("不是……而是……", "极其", "极", "稳稳地", "精准地")


def banned_words_rule(banned_words=None) -> str:
    words = DEFAULT_BANNED_WORDS if banned_words is None else banned_words
    words = [str(word).strip() for word in words if str(word).strip()]
    if not words:
        return ""
    listed = "、".join(f"「{word}」" for word in words)
    return (
        "【禁用词】\n"
        f"以下词语和句式在所有输出文字里一律不要出现：{listed}。\n"
        "带省略号的是句式，换任何字填进去都算；单字词指它作程度副词的用法（例如\"极\"不能写成极好、极为、极度）。\n"
        "写完后自己检查一遍，发现用了就换一种说法重写那一句。"
    )


RELATIONSHIP_RULES = """求卦者默认是女性。任何感情问题中，世爻都代表求卦者本人。
有明确对象时，应爻代表问题中的具体对象；无明确对象时，应爻代表潜在关系的另一端或外部感情机会。
对象明确为男性时，官鬼爻作为男性感情对象的辅助用神。
对象明确为女性时，妻财爻作为女性感情对象的辅助用神，以世应关系为主要判断依据。
对象性别不明时，以世应关系为主，官鬼和妻财均只能作为辅助信息。
不得因同性关系机械地把兄弟爻认定为恋爱对象。
不得根据昵称、头像、资料或历史上下文猜测性别。"""

ZHOUYI_RULES = """【周易固定资料使用规则】
以下卦辞、大象、爻辞及其释义来自本地固定数据库。
你可以解释这些文本与用户问题的联系、用现代语言说明其意义，并根据当前占问场景进行落地。
你不可以修改原文、凭记忆替换原文、补出其他爻辞、把未发动爻当成动爻，或引用变卦对应位置的爻辞。
数据库 paraphrase 是帮助理解古文的语义辅助资料，不直接等同于最终占断。
不得自行重新计算卦象、五行生克、世应或六亲关系，也不得推翻代码已给出的 key_interactions。
若资料区明确提示读取失败，严禁凭记忆补写缺失的卦辞、大象或爻辞，只继续使用代码给出的纳甲六爻确定性资料。"""


def _format_hexagram(label: str, item: dict) -> str:
    keywords = "、".join(str(value) for value in item.get("core_keywords", [])) or "无"
    return "\n".join(
        (
            f"{label}：{item.get('name', '')}（简称：{item.get('short_name', '')}）",
            f"卦辞原文：{item.get('guaci', '')}",
            f"卦辞释义：{item.get('guaci_paraphrase', '')}",
            f"大象原文：{item.get('daxiang', '')}",
            f"大象释义：{item.get('daxiang_paraphrase', '')}",
            f"核心关键词：{keywords}",
            f"发展倾向：{item.get('development_tendency', '')}",
        )
    )


def _format_zhouyi_context(reading: dict) -> str:
    context = reading.get("zhouyi_context") or {}
    if context.get("status") != "loaded":
        error = str(context.get("error", "") or "未知读取错误")
        return (
            "【周易文本资料】\n"
            f"资料读取失败：{error}\n"
            "本次不得凭记忆补写卦辞、大象或爻辞；请跳过缺失文本，继续六爻确定性分析。"
        )
    original = context.get("original_hexagram") or {}
    changed = context.get("changed_hexagram") or {}
    moving_lines = context.get("moving_lines") or []
    sections = ["【周易文本资料】", _format_hexagram("本卦", original)]
    if moving_lines:
        sections.extend(
            (
                _format_hexagram("变卦", changed),
                "实际动爻（仅含本卦发动之爻）：",
            )
        )
    if not moving_lines:
        sections.append("本卦无动爻，不生成变卦和动爻解读节点，也不引用静爻爻辞。")
    else:
        for line in moving_lines:
            keywords = "、".join(
                str(value) for value in line.get("keywords", [])
            ) or "无"
            sections.append(
                "\n".join(
                    (
                        f"- {original.get('name', '')} {line.get('line_name', '')}（第{line.get('position')}爻）",
                        f"  爻辞原文：{line.get('yaoci', '')}",
                        f"  释义：{line.get('paraphrase', '')}",
                        f"  keywords：{keywords}",
                    )
                )
            )
    return "\n\n".join(sections)


def build_reading_prompt(reading: dict, banned_words=None) -> str:
    relationship_rules = (
        "\n" + RELATIONSHIP_RULES
        if reading.get("question_category") == "感情关系"
        else ""
    )
    interactions = reading.get("chart", {}).get("key_interactions", [])
    confirmed_facts = "\n".join(
        f"- {item['description']}"
        for item in interactions
        if str(item.get("description", "")).strip()
    ) or "- 当前没有需要列出的关键两爻关系"
    deterministic_reading = dict(reading)
    deterministic_reading.pop("zhouyi_context", None)
    zhouyi_text = _format_zhouyi_context(reading)
    has_moving_lines = bool(reading.get("chart", {}).get("moving_lines"))
    if has_moving_lines:
        reading_order = """1. 卦象整体：完整理解代码提供的本卦卦辞、大象，以及变卦卦辞、大象，说明事情从本卦走向变卦的大方向，以及和所问之事的联系。
2. 实际动爻：逐条解释资料区列出的本卦动爻，必须依据每条完整爻辞的整体含义，不得只截取一小句孤立发挥。
3. 六亲分析：说明这件事看哪一爻（用神）、世应关系、日月对它是帮还是压、旬空、动变、回头生克，以及代码给出的关键生克关系。
4. 结论：综合以上三部分，给出明确倾向，写进 conclusion。"""
        moving_output_text = (
            '"moving_line_reading": "用于【动爻】：按每条完整爻辞解释实际动爻，以及它对所问之事意味着什么；不得只引用一小句后脱离全文发挥",'
        )
    else:
        reading_order = """1. 卦象整体：完整理解代码提供的本卦卦辞和大象，并说明它们和所问之事的联系。当前没有变卦，不讨论变卦，也不生成动爻解读。
2. 六亲分析：说明这件事看哪一爻（用神）、世应关系、日月对它是帮还是压、旬空，以及代码给出的关键生克关系。
3. 结论：综合以上两部分，给出明确倾向，写进 conclusion。"""
        moving_output_text = '"moving_line_reading": "",'
    banned = banned_words_rule(banned_words)
    banned = "\n\n" + banned if banned else ""
    return f"""{BASE_RULES}{banned}{relationship_rules}

{ZHOUYI_RULES}

原问题：{reading["question"]}
问题分类：{reading["question_category"]}
取用规则：{json.dumps(reading["question_profile"], ensure_ascii=False)}

{zhouyi_text}

【代码已确定的关键生克关系】
这些关系属于确定性计算结果，严禁重新推导、改写方向或给出相反关系：
{confirmed_facts}

你不得自行判断任意两爻之间的五行生克。所有关键关系均以 key_interactions 和上方确定事实为准。
禁止将“生”改成“克”，或将“克”改成“生”。六亲身份不能替代五行关系；“父母爻发动”不代表父母爻必然生世。
你可以解释“生世”或“克世”在当前问题中意味着什么，但不能重新判断它究竟是生还是克。
如果自身推理与结构化关系冲突，必须放弃自身推理。

完整结构化确定性卦盘（周易固定文本已在上方单独给出，不在此重复）：
{json.dumps(deterministic_reading, ensure_ascii=False, indent=2)}

严格按以下顺序分析：
{reading_order}

完整卦辞、大象和实际爻辞原文会由代码放进对应转发节点。你的解读必须结合这些原文的完整语义，不得篡改原文，也不要只截取零散短句作为唯一依据。
结论只写在 conclusion 里；其他三段各管各的，不要在段尾重复总结。

仅返回一个 JSON 对象，不要使用 Markdown 代码围栏：
{{
  "conclusion": "用于【结论】，会放在最前面给群友看。3到5句大白话：第一句按问题类型直接回答（是非题说能不能，选择题说选哪个或更偏哪个方向，时间题说大概什么时候），并说明把握大小；接着用一两句讲最关键的理由（尽量不用术语，用了就顺手解释）；能看出时间点或转折条件就点出来；最后给一条具体可做的建议",
  "hexagram_reading": "用于【卦象整体】：结合完整卦辞和大象，用大白话解释卦象和所问之事的联系，不讨论六亲",
  {moving_output_text}
  "liuqin_analysis": "用于【六亲分析】：用大白话讲清用神、世应、日月帮扶或压制、旬空月破、动变、回头生克和代码给出的关键生克关系，每个术语都顺手解释；不重复卦辞和动爻解读"
}}
"""
