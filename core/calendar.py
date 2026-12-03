from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from lunar_python import Solar

from .models import CalendarInfo

SHANGHAI = ZoneInfo("Asia/Shanghai")
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"


def _as_shanghai(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=SHANGHAI)
    return dt.astimezone(SHANGHAI)


def _eight_char(dt: datetime):
    solar = Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second)
    return solar.getLunar().getEightChar()


def calculate_day_pillar_with_zi_boundary(dt: datetime) -> str:
    target_date = dt.date() + timedelta(days=1) if dt.hour >= 23 else dt.date()
    noon = datetime(
        target_date.year, target_date.month, target_date.day, 12, 0, 0, tzinfo=SHANGHAI
    )
    return str(_eight_char(noon).getDay())


def calculate_hour_pillar(day_stem: str, actual_hour: int) -> str:
    branch_index = ((actual_hour + 1) // 2) % 12
    stem_index = ((STEMS.index(day_stem) % 5) * 2 + branch_index) % 10
    return STEMS[stem_index] + BRANCHES[branch_index]


def calculate_void_branches(day_gz: str) -> tuple[str, str]:
    stem_index = STEMS.index(day_gz[0])
    branch_index = BRANCHES.index(day_gz[1])
    xun_start = (branch_index - stem_index) % 12
    return BRANCHES[(xun_start - 2) % 12], BRANCHES[(xun_start - 1) % 12]


def build_calendar_info(dt: datetime) -> CalendarInfo:
    actual = _as_shanghai(dt)
    actual_eight_char = _eight_char(actual)
    year_gz = str(actual_eight_char.getYear())
    month_gz = str(actual_eight_char.getMonth())
    day_gz = calculate_day_pillar_with_zi_boundary(actual)
    time_gz = calculate_hour_pillar(day_gz[0], actual.hour)
    return CalendarInfo(
        timestamp=int(actual.timestamp()),
        time_text=actual.strftime("%Y年%m月%d日 %H:%M:%S"),
        year_gz=year_gz,
        month_gz=month_gz,
        day_gz=day_gz,
        time_gz=time_gz,
        month_branch=month_gz[1],
        day_branch=day_gz[1],
        day_stem=day_gz[0],
        void_branches=calculate_void_branches(day_gz),
    )
