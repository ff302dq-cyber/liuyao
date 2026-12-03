from datetime import datetime
from zoneinfo import ZoneInfo

from lunar_python import Solar

from astrbot_plugin_jia_liuyao.core.calendar import build_calendar_info

TZ = ZoneInfo("Asia/Shanghai")


def info(day, hour, minute=0, second=0):
    return build_calendar_info(datetime(2026, 8, day, hour, minute, second, tzinfo=TZ))


def test_zi_hour_day_boundary_and_hour_pillar():
    before = info(6, 22, 59, 59)
    at_zi = info(6, 23, 0, 0)
    half_zi = info(6, 23, 30, 0)
    late_zi = info(6, 23, 59, 59)
    midnight = info(7, 0, 0, 0)
    half = info(7, 0, 30, 0)
    end = info(7, 0, 59, 59)
    chou = info(7, 1, 0, 0)
    assert before.day_gz == "壬子"
    assert at_zi.day_gz == "癸丑"
    assert (
        at_zi.day_gz
        == half_zi.day_gz
        == late_zi.day_gz
        == midnight.day_gz
        == half.day_gz
        == end.day_gz
    )
    assert (
        at_zi.time_gz
        == half_zi.time_gz
        == late_zi.time_gz
        == midnight.time_gz
        == half.time_gz
        == end.time_gz
        == "壬子"
    )
    assert chou.day_gz == "癸丑"
    assert chou.time_gz == "癸丑"


def test_naive_datetime_is_treated_as_shanghai_time():
    naive = build_calendar_info(datetime(2026, 8, 6, 23, 30, 0))  # noqa: DTZ001
    aware = info(6, 23, 30, 0)
    assert naive.to_dict() == aware.to_dict()


def test_year_and_month_use_actual_instant_near_lichun_not_shifted_day():
    dt = datetime(2026, 2, 3, 23, 30, 0, tzinfo=TZ)
    result = build_calendar_info(dt)
    actual = Solar.fromYmdHms(2026, 2, 3, 23, 30, 0).getLunar().getEightChar()
    assert result.year_gz == actual.getYear()
    assert result.month_gz == actual.getMonth()
    # 日柱独立采用子初换日，不等于库在 23 点仍返回的当日日柱。
    assert result.day_gz != actual.getDay()
