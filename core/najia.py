from __future__ import annotations

from .palace import BITS_TRIGRAM

NAJIA = {
    "乾": (("甲子", "甲寅", "甲辰"), ("壬午", "壬申", "壬戌")),
    "兑": (("丁巳", "丁卯", "丁丑"), ("丁亥", "丁酉", "丁未")),
    "离": (("己卯", "己丑", "己亥"), ("己酉", "己未", "己巳")),
    "震": (("庚子", "庚寅", "庚辰"), ("庚午", "庚申", "庚戌")),
    "巽": (("辛丑", "辛亥", "辛酉"), ("辛未", "辛巳", "辛卯")),
    "坎": (("戊寅", "戊辰", "戊午"), ("戊申", "戊戌", "戊子")),
    "艮": (("丙辰", "丙午", "丙申"), ("丙戌", "丙子", "丙寅")),
    "坤": (("乙未", "乙巳", "乙卯"), ("癸丑", "癸亥", "癸酉")),
}


def najia_for_bits(bits: tuple[int, ...]) -> list[tuple[str, str]]:
    lower = BITS_TRIGRAM[tuple(bits[:3])]
    upper = BITS_TRIGRAM[tuple(bits[3:])]
    pillars = list(NAJIA[lower][0]) + list(NAJIA[upper][1])
    return [(item[0], item[1]) for item in pillars]
