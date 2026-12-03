from __future__ import annotations

SPIRITS = ("青龙", "朱雀", "勾陈", "腾蛇", "白虎", "玄武")
START_INDEX = {
    "甲": 0,
    "乙": 0,
    "丙": 1,
    "丁": 1,
    "戊": 2,
    "己": 3,
    "庚": 4,
    "辛": 4,
    "壬": 5,
    "癸": 5,
}


def six_spirits(day_stem: str) -> list[str]:
    start = START_INDEX[day_stem]
    return [SPIRITS[(start + index) % 6] for index in range(6)]
