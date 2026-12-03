from __future__ import annotations

import json
import re
from typing import Any

from ..prompts.followup_prompt import build_followup_prompt
from ..prompts.reading_prompt import build_reading_prompt
from .._ledger_shim import LedgerInsufficient, billed_generate  # ledger patch

FIELDS = ("conclusion", "hexagram_reading", "moving_line_reading", "liuqin_analysis")
# 旧版字段名：兼容数据库里存着的老解读，以及模型偶尔沿用旧键名
FIELD_ALIASES = {
    "conclusion": ("conclusion", "liuyao_conclusion", "summary", "结论"),
    "hexagram_reading": ("hexagram_reading", "overall"),
    "moving_line_reading": ("moving_line_reading", "moving_lines"),
    "liuqin_analysis": ("liuqin_analysis", "relations_and_conclusion"),
}

def _pick(data: dict, field: str) -> str:
    for key in FIELD_ALIASES[field]:
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _parsed_fields(data: dict) -> dict[str, str]:
    parsed = {field: _pick(data, field) for field in FIELDS}
    if parsed["hexagram_reading"] and (parsed["liuqin_analysis"] or parsed["conclusion"]):
        return parsed
    return {}


_HEADINGS = re.compile(
    r"(结论|卦象整体|整体卦象|动爻解释|动爻|六亲分析|六爻分析与结论|六亲综合与结论|综合结论)\s*[:：]?"
)
_HEADING_FIELD = {
    "结论": "conclusion",
    "综合结论": "conclusion",
    "卦象整体": "hexagram_reading",
    "整体卦象": "hexagram_reading",
    "动爻解释": "moving_line_reading",
    "动爻": "moving_line_reading",
    "六亲分析": "liuqin_analysis",
    "六爻分析与结论": "liuqin_analysis",
    "六亲综合与结论": "liuqin_analysis",
}


def parse_interpretation(text: str) -> dict[str, str]:
    raw = str(text or "").strip()
    cleaned = re.sub(
        r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE | re.DOTALL
    ).strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start >= 0 and end > start:
        try:
            data = json.loads(cleaned[start : end + 1])
            if isinstance(data, dict):
                parsed = _parsed_fields(data)
                if parsed:
                    return parsed
        except json.JSONDecodeError:
            pass
    # 本地修复一次：按标题切段，不额外调用模型，避免一次起卦调用两次模型。
    result = dict.fromkeys(FIELDS, "")
    parts = _HEADINGS.split(cleaned)
    if len(parts) >= 3:
        for heading, body in zip(parts[1::2], parts[2::2], strict=False):
            field = _HEADING_FIELD[heading]
            body = body.strip()
            if body and not result[field]:
                result[field] = body
        if result["hexagram_reading"] or result["conclusion"]:
            return result
    return {
        "conclusion": "",
        "hexagram_reading": cleaned or "本次卦象整体解读生成失败。",
        "moving_line_reading": "",
        "liuqin_analysis": "模型返回格式异常，暂未形成可靠六亲分析。",
    }


async def _persona_prompt(context: Any, event: Any) -> str:
    try:
        persona = await context.persona_manager.get_default_persona_v3(
            umo=event.unified_msg_origin
        )
        return str(persona.get("prompt", "") or "").strip()
    except Exception:  # noqa: BLE001 - Persona 不可用时仍可使用当前模型
        return ""


async def resolve_provider_id(
    context: Any, event: Any, configured_provider_id: str = ""
) -> str:
    configured = str(configured_provider_id or "").strip()
    if configured:
        try:
            if context.get_provider_by_id(configured):
                return configured
        except Exception:  # noqa: BLE001, S110 - 旧版 Context 无校验接口时回退会话模型
            pass
    provider_id = await context.get_current_chat_provider_id(
        umo=event.unified_msg_origin
    )
    provider_id = str(provider_id or "").strip()
    if not provider_id:
        raise ValueError("未找到可用的 LLM Provider，请在六爻插件配置中选择解卦模型。")
    return provider_id


async def _generate(
    context: Any,
    event: Any,
    prompt: str,
    configured_provider_id: str = "",
) -> str:
    provider_id = await resolve_provider_id(context, event, configured_provider_id)
    kwargs = {"chat_provider_id": provider_id, "prompt": prompt}
    persona = await _persona_prompt(context, event)
    if persona:
        kwargs["system_prompt"] = persona
    response = await billed_generate(context, event, "liuyao", **kwargs)  # ledger patch
    if response is None:
        raise LedgerInsufficient("话费不足")
    return str(getattr(response, "completion_text", "") or "").strip()


async def interpret_reading(
    context: Any,
    event: Any,
    reading: dict,
    configured_provider_id: str = "",
    banned_words=None,
) -> dict[str, str]:
    return parse_interpretation(
        await _generate(
            context,
            event,
            build_reading_prompt(reading, banned_words),
            configured_provider_id,
        )
    )


async def answer_followup(
    context: Any,
    event: Any,
    record: dict,
    question: str,
    configured_provider_id: str = "",
    banned_words=None,
) -> str:
    return await _generate(
        context,
        event,
        build_followup_prompt(record, question, banned_words),
        configured_provider_id,
    )
