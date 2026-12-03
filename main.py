from __future__ import annotations

import secrets
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Context, Star, StarTools, register

from .core import (
    ZhouyiTextRepository,
    build_calendar_info,
    get_default_zhouyi_repository,
)
from .renderer import render_forward_texts
from .services.forward_service import send_plain_text, send_reading_forward
from .services.identity_service import (
    display_name,
    explicitly_mentions_bot,
    extract_command_question,
    get_wake_prefixes,
    has_explicit_wake_prefix,
    is_ly_command_text,
    reply_message_id,
    source_key,
)
from .services.interpretation_service import answer_followup, interpret_reading
from ._ledger_shim import LedgerInsufficient  # ledger patch
from .services.reading_service import create_reading
from .storage import ReadingRepository

PLUGIN_NAME = "astrbot_plugin_jia_liuyao"
SHANGHAI = ZoneInfo("Asia/Shanghai")


@register(
    PLUGIN_NAME,
    "菌菌",
    "甲 Bot 六爻：代码排盘、合并转发与原卦追问",
    "1.5.0",
    "https://github.com/ff302dq-cyber/liuyao",
)
class JiaLiuyaoPlugin(Star):
    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.config = config
        self.repository: ReadingRepository | None = None
        self.zhouyi_repository: ZhouyiTextRepository | None = None
        self.zhouyi_load_error = ""

    async def initialize(self):
        try:
            from astrbot.core.utils.astrbot_path import get_astrbot_plugin_data_path

            data_dir = Path(get_astrbot_plugin_data_path()) / PLUGIN_NAME
        except Exception:  # noqa: BLE001 - 兼容不同 AstrBot 版本的路径 API
            data_dir = Path(StarTools.get_data_dir()) / PLUGIN_NAME
        self.repository = ReadingRepository(data_dir / "readings.sqlite3")
        await self.repository.initialize()
        try:
            self.zhouyi_repository = get_default_zhouyi_repository()
        except Exception as exc:  # noqa: BLE001 - 固定文本库失败不能阻断排盘
            self.zhouyi_load_error = f"{type(exc).__name__}: {exc}"
            logger.error(
                f"[Liuyao] 周易固定文本资料加载失败: {self.zhouyi_load_error}",
                exc_info=True,
            )
        logger.info(f"[Liuyao] 插件已加载，数据库={data_dir / 'readings.sqlite3'}")

    def _banned_words(self) -> list[str]:
        value = self.config.get("banned_words", None)
        if value is None:
            from .prompts.reading_prompt import DEFAULT_BANNED_WORDS

            return list(DEFAULT_BANNED_WORDS)
        return [str(item).strip() for item in value if str(item).strip()]

    def _repo(self) -> ReadingRepository:
        if self.repository is None:
            raise RuntimeError("六爻数据库尚未初始化")
        return self.repository

    @staticmethod
    def _message_datetime(event: AstrMessageEvent) -> datetime:
        timestamp = int(getattr(event.message_obj, "timestamp", 0) or 0)
        if timestamp <= 0:
            logger.warning("[Liuyao] 消息缺少 timestamp，回退到当前北京时间")
            return datetime.now(SHANGHAI)
        return datetime.fromtimestamp(timestamp, tz=SHANGHAI)

    @staticmethod
    def _message_id(event: AstrMessageEvent) -> str:
        return str(getattr(event.message_obj, "message_id", "") or "")

    @staticmethod
    def _question_from_event(event: AstrMessageEvent, prefixes: list[str]) -> str:
        question = extract_command_question(event.message_str, prefixes)
        if question is not None:
            return question
        # command filter 已确认是 ly；这里仅兼容某些版本把指令名从 message_str 移除的情况。
        return str(event.message_str or "").strip() or "今日运势"

    @filter.command("ly", priority=100)
    async def liuyao_command(self, event: AstrMessageEvent):
        """自动投币起一卦；唤醒前缀由 AstrBot 的 command filter 处理。"""
        event.should_call_llm(False)
        event.stop_event()
        started_at = time.time()
        key = source_key(event)
        message_id = self._message_id(event)
        try:
            prefixes = get_wake_prefixes(self.context)
            question = self._question_from_event(event, prefixes)
            dt = self._message_datetime(event)
            calendar = build_calendar_info(dt)
            user_name = await display_name(event)
            reading_id = f"LY-{dt:%Y%m%d}-{secrets.token_hex(4).upper()}"
            group_id = str(event.get_group_id() or "")
            record = {
                "reading_id": reading_id,
                "source_key": key,
                "platform": str(event.get_platform_name()),
                "bot_id": str(event.get_self_id()),
                "message_id": message_id,
                "chat_type": "group" if group_id else "private",
                "group_id": group_id or None,
                "user_id": str(event.get_sender_id()),
                "user_name": user_name,
                "question": question,
                "cast_timestamp": calendar.timestamp,
                "cast_time_text": calendar.time_text,
            }
            logger.info(
                f"[Liuyao] handler=liuyao_command source_key={key} message_id={message_id} "
                f"target={group_id or event.get_sender_id()} question={question!r} start={started_at}"
            )
            claimed = await self._repo().claim_reading(record)
            logger.info(f"[Liuyao] source_key={key} dedupe_claimed={claimed}")
            if not claimed:
                return
        except Exception as exc:  # noqa: BLE001 - 时间、身份或数据库预处理失败
            logger.error(
                f"[Liuyao] 起卦预处理失败 source_key={key}: {type(exc).__name__}: {exc}",
                exc_info=True,
            )
            await send_plain_text(event, "本次起卦初始化失败，请稍后再试。")
            return

        send_attempted = False
        try:
            logger.info(f"[Liuyao] source_key={key} casting=true")
            reading = await create_reading(
                reading_id,
                question,
                dt,
                calendar=calendar,
                zhouyi_repository=self.zhouyi_repository,
                zhouyi_error=self.zhouyi_load_error,
            )
            if reading.zhouyi_context and reading.zhouyi_context.status != "loaded":
                logger.error(
                    f"[Liuyao] 周易资料查询失败 source_key={key} "
                    f"reading_id={reading_id}: {reading.zhouyi_context.error}"
                )
            try:
                logger.info(f"[Liuyao] source_key={key} llm_call=true")
                interpretation = await interpret_reading(
                    self.context,
                    event,
                    reading.to_dict(),
                    str(self.config.get("liuyao_provider_id", "") or ""),
                    self._banned_words(),
                )
            except LedgerInsufficient:  # ledger patch：话费不足，只给排盘
                interpretation = {
                    "conclusion": "【系统提示】话费不足，这次没有生成解读，排盘结果已经出来啦。发送 bill 可以查看和充值。",
                    "hexagram_reading": "（话费不足，本次未生成解读）",
                    "moving_line_reading": "",
                    "liuqin_analysis": "",
                }
            except Exception as exc:  # noqa: BLE001 - 模型异常必须降级为代码排盘
                logger.warning(
                    f"[Liuyao] 解读生成失败 source_key={key}: {type(exc).__name__}: {exc}",
                    exc_info=True,
                )
                interpretation = {
                    "conclusion": "这次解读没生成出来，排盘结果在下面。可以稍后引用这份结果追问。",
                    "hexagram_reading": "本次卦象整体解读生成失败，请稍后引用此结果追问。",
                    "moving_line_reading": (
                        "代码排盘已经完成，动爻信息请见上一节点。"
                        if reading.chart.moving_lines
                        else ""
                    ),
                    "liuqin_analysis": "模型暂时不可用，未生成六亲分析。",
                }
            texts = render_forward_texts(
                user_name,
                reading,
                interpretation,
                bool(self.config.get("show_full_chart", True)),
            )
            node_name = str(self.config.get("forward_node_name", "甲") or "甲").strip()
            action = (
                "send_group_forward_msg" if group_id else "send_private_forward_msg"
            )
            logger.info(f"[Liuyao] source_key={key} send_api={action}")
            send_attempted = True
            send_result = await send_reading_forward(event, texts, node_name)
            logger.info(
                f"[Liuyao] source_key={key} send_status={send_result.status} "
                f"result_message_id={send_result.message_id} error={send_result.error}"
            )
            if send_result.status == "failed":
                # 只有明确失败才降级；timeout/未知状态绝不重试。
                await send_plain_text(event, "\n\n".join(texts))
            status = "send_unknown" if send_result.status == "unknown" else "completed"
            await self._repo().complete_reading(
                reading_id,
                [list(item) for item in reading.faces],
                reading.chart.to_dict(),
                interpretation,
                send_result.message_id,
                status=status,
            )
        except Exception as exc:  # noqa: BLE001 - handler 边界统一记录并标记失败
            try:
                await self._repo().mark_failed(reading_id)
            except Exception as database_exc:  # noqa: BLE001 - 不让落库失败遮蔽原异常
                logger.error(
                    f"[Liuyao] 标记失败状态异常 reading_id={reading_id}: "
                    f"{type(database_exc).__name__}: {database_exc}",
                    exc_info=True,
                )
            logger.error(
                f"[Liuyao] 起卦失败 source_key={key}: {type(exc).__name__}: {exc}",
                exc_info=True,
            )
            # 已进入发送阶段时，任何异常都可能代表平台已收到消息；绝不二次发送。
            if not send_attempted:
                await send_plain_text(event, "本次起卦处理失败，请稍后再试。")

    @filter.event_message_type(filter.EventMessageType.ALL, priority=50)
    async def liuyao_followup(self, event: AstrMessageEvent):
        if not bool(self.config.get("followup_enabled", True)):
            return
        reply_id = reply_message_id(event)
        if not reply_id:
            return
        prefixes = get_wake_prefixes(self.context)
        if event.get_group_id() and not (
            explicitly_mentions_bot(event)
            or has_explicit_wake_prefix(event, prefixes)
        ):
            return
        record = await self._repo().get_by_result_message_id(reply_id)
        if not record:
            return
        if is_ly_command_text(event.message_str, prefixes):
            return
        question = str(event.message_str or "").strip()
        for prefix in sorted(prefixes, key=len, reverse=True):
            if prefix and question.startswith(prefix):
                question = question[len(prefix) :].strip()
                break
        if not question:
            return

        event.should_call_llm(False)
        event.stop_event()
        key = source_key(event)
        claimed = await self._repo().claim_event(key, "followup", record["reading_id"])
        if not claimed:
            return
        if bool(self.config.get("followup_same_user_only", True)) and str(
            event.get_sender_id()
        ) != str(record["user_id"]):
            await send_plain_text(event, "这是原起卦者的卦，请让本人继续追问。")
            await self._repo().finish_event(key)
            return
        expire_days = max(0, int(self.config.get("followup_expire_days", 30)))
        if (
            expire_days
            and int(record["created_at"]) < int(time.time()) - expire_days * 86400
        ):
            await send_plain_text(event, "这份六爻结果已经超过可追问期限。")
            await self._repo().finish_event(key)
            return
        max_count = max(0, int(self.config.get("followup_max_count", 5)))
        if max_count and int(record["followup_count"]) >= max_count:
            await send_plain_text(event, "这份六爻结果的追问次数已经用完。")
            await self._repo().finish_event(key)
            return
        logger.info(
            f"[Liuyao] handler=liuyao_followup source_key={key} "
            f"reading_id={record['reading_id']} question={question!r}"
        )
        followup_send_attempted = False
        try:
            answer = await answer_followup(
                self.context,
                event,
                record,
                question,
                str(self.config.get("liuyao_provider_id", "") or ""),
                self._banned_words(),
            )
            followup_send_attempted = True
            await send_plain_text(event, answer or "本次追问暂时没有生成有效回答。")
            await self._repo().complete_followup(key, record["reading_id"])
        except LedgerInsufficient:  # ledger patch：话费不足时提醒已经单独发出
            pass
        except Exception as exc:  # noqa: BLE001 - handler 边界统一给出失败响应
            logger.warning(
                f"[Liuyao] 追问失败 source_key={key}: {type(exc).__name__}: {exc}",
                exc_info=True,
            )
            if not followup_send_attempted:
                await send_plain_text(event, "本次追问解读失败，请稍后再试。")
            await self._repo().finish_event(key, "failed")

    async def terminate(self):
        logger.info("[Liuyao] 插件已卸载")
