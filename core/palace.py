from __future__ import annotations

TRIGRAM_BITS = {
    "乾": (1, 1, 1),
    "兑": (1, 1, 0),
    "离": (1, 0, 1),
    "震": (1, 0, 0),
    "巽": (0, 1, 1),
    "坎": (0, 1, 0),
    "艮": (0, 0, 1),
    "坤": (0, 0, 0),
}
BITS_TRIGRAM = {bits: name for name, bits in TRIGRAM_BITS.items()}
PALACE_ELEMENTS = {
    "乾": "金",
    "兑": "金",
    "离": "火",
    "震": "木",
    "巽": "木",
    "坎": "水",
    "艮": "土",
    "坤": "土",
}

STAGES = (
    ("本宫", (), 6, 3),
    ("一世", (0,), 1, 4),
    ("二世", (0, 1), 2, 5),
    ("三世", (0, 1, 2), 3, 6),
    ("四世", (0, 1, 2, 3), 4, 1),
    ("五世", (0, 1, 2, 3, 4), 5, 2),
    ("游魂", (0, 1, 2, 4), 4, 1),
    ("归魂", (0, 1, 2, 4, 0, 1, 2), 3, 6),
)


def palace_hexagrams():
    result = {}
    for palace, trigram_bits in TRIGRAM_BITS.items():
        base = list(trigram_bits + trigram_bits)
        for stage, flips, shi, ying in STAGES:
            bits = base.copy()
            for index in flips:
                bits[index] ^= 1
            result[tuple(bits)] = (palace, stage, shi, ying)
    return result


PALACE_LOOKUP = palace_hexagrams()


def get_palace_info(bits: tuple[int, ...]) -> tuple[str, str, int, int]:
    return PALACE_LOOKUP[tuple(bits)]
