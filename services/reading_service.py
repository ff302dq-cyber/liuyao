from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import datetime

from ..core import (
    CalendarInfo,
    Reading,
    ZhouyiContext,
    ZhouyiTextRepository,
    build_calendar_info,
    build_chart,
    cast_six_lines,
    get_default_zhouyi_repository,
)


@dataclass(slots=True)
class QuestionProfile:
    category: str
    querent_gender: str = "女性"
    has_specific_object: bool = False
    object_gender: str = "不明确"
    primary_focus: str = ""
    auxiliary_focus: list[str] | None = None

    def to_dict(self):
        return asdict(self)


NON_RELATION = (
    ("学业考试", r"考试|考研|考公|成绩|录取|学业|论文|答辩"),
    ("工作求职", r"工作|求职|面试|入职|升职|离职|岗位|事业"),
    ("合作签约", r"合作|签约|合同|协议"),
    ("钱财交易", r"财运|赚钱|回款|投资|交易|买卖|收入"),
    ("房屋租赁", r"房屋|房子|租房|租赁|买房|卖房"),
    ("出行见面", r"出行|旅行|见面|赴约|航班|车程"),
    ("寻物", r"丢|遗失|找到|寻物|哪儿去了"),
    ("健康", r"健康|生病|病情|手术|康复|身体"),
    ("创作传播", r"创作|作品|发布|流量|传播|写作|视频"),
    ("项目进度", r"项目|进度|交付|上线|完成"),
)
CATEGORY_FOCUS = {
    "学业考试": ("父母", ["官鬼", "世爻"]),
    "工作求职": ("官鬼", ["世爻", "应爻"]),
    "合作签约": ("世应关系", ["父母", "妻财"]),
    "钱财交易": ("妻财", ["世爻", "应爻"]),
    "房屋租赁": ("父母", ["世爻", "应爻", "二爻"]),
    "出行见面": ("世应关系", ["具体用神", "合冲"]),
    "寻物": ("按物品类别确定六亲", ["世爻", "动爻"]),
    "健康": ("世爻", ["官鬼", "子孙"]),
    "创作传播": ("子孙", ["妻财", "世爻"]),
    "项目进度": ("子孙", ["父母", "官鬼"]),
}
RELATION = re.compile(
    r"感情|恋爱|在一起|喜欢|爱上|复合|桃花|男朋友|女朋友|男友|女友|对象|冷淡|分手|暧昧|缘分"
)
FEMALE = re.compile(r"她(?!们)|女性|女生|女孩|女人|女友|女朋友|姐姐|妹妹")
MALE = re.compile(r"(?<!其)他(?!们)|男性|男生|男孩|男人|男友|男朋友|哥哥|弟弟")
NO_SPECIFIC = re.compile(
    r"什么时候.*恋爱|能不能.*恋爱|桃花|遇到.*(?:男生|女生|对象)|谈(?:男|女)?朋友"
)


def classify_question(question: str) -> QuestionProfile:
    text = str(question or "").strip()
    if text == "今日运势":
        return QuestionProfile(
            "今日运势", primary_focus="世爻", auxiliary_focus=["动爻", "日月"]
        )
    for category, pattern in NON_RELATION:
        if re.search(pattern, text):
            primary, auxiliary = CATEGORY_FOCUS[category]
            return QuestionProfile(
                category, primary_focus=primary, auxiliary_focus=auxiliary
            )
    relationship = bool(RELATION.search(text))
    if not relationship and re.search(
        r"(?:(?<!其)他|她|(?<![a-z])ta(?![a-z])|对方).*(?:联系|回来|理我|冷淡|有可能)", text, re.IGNORECASE
    ):
        relationship = True
    if not relationship:
        return QuestionProfile("其他", primary_focus="世应与动爻", auxiliary_focus=[])
    has_specific = not bool(NO_SPECIFIC.search(text)) and bool(
        re.search(r"(?<!其)他|她|(?<![a-zA-Z])(?:ta|TA)(?![a-zA-Z])|对方|男生|女生|男友|女友|男朋友|女朋友|对象", text)
    )
    female = bool(FEMALE.search(text))
    male = bool(MALE.search(text))
    gender = (
        "女性" if female and not male else "男性" if male and not female else "不明确"
    )
    if gender == "女性":
        auxiliary = ["妻财"]
    elif gender == "男性":
        auxiliary = ["官鬼"]
    else:
        auxiliary = ["官鬼", "妻财"]
    return QuestionProfile(
        "感情关系",
        has_specific_object=has_specific,
        object_gender=gender,
        primary_focus="世应关系",
        auxiliary_focus=auxiliary,
    )


async def create_reading(
    reading_id: str,
    question: str,
    dt: datetime,
    calendar: CalendarInfo | None = None,
    caster=cast_six_lines,
    zhouyi_repository: ZhouyiTextRepository | None = None,
    zhouyi_error: str = "",
) -> Reading:
    calendar = calendar or build_calendar_info(dt)
    faces, values = caster()
    profile = classify_question(question)
    chart = build_chart(
        calendar,
        faces,
        values,
        primary_focus=profile.primary_focus,
    )
    if zhouyi_repository is None and not zhouyi_error:
        try:
            zhouyi_repository = get_default_zhouyi_repository()
        except Exception as exc:  # noqa: BLE001 - 文本库失败不能阻断确定性排盘
            zhouyi_error = f"{type(exc).__name__}: {exc}"
    if zhouyi_repository is not None:
        try:
            zhouyi_context = zhouyi_repository.build_context(
                chart.original_name,
                chart.changed_name,
                chart.moving_lines,
            )
        except Exception as exc:  # noqa: BLE001 - 查找失败时保留六爻分析能力
            zhouyi_context = ZhouyiContext(
                status="unavailable",
                error=f"{type(exc).__name__}: {exc}",
            )
    else:
        zhouyi_context = ZhouyiContext(
            status="unavailable",
            error=zhouyi_error or "周易文本资料库未加载",
        )
    return Reading(
        reading_id=reading_id,
        question=question,
        question_category=profile.category,
        question_profile=profile.to_dict(),
        calendar=calendar,
        faces=faces,
        line_values=values,
        chart=chart,
        zhouyi_context=zhouyi_context,
    )
