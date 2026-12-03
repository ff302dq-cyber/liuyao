from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class CalendarInfo:
    timestamp: int
    time_text: str
    year_gz: str
    month_gz: str
    day_gz: str
    time_gz: str
    month_branch: str
    day_branch: str
    day_stem: str
    void_branches: tuple[str, str]

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["void_branches"] = list(self.void_branches)
        return data


@dataclass(slots=True)
class HiddenLine:
    position: int
    stem: str
    branch: str
    relative: str


@dataclass(slots=True)
class ElementInteraction:
    source_element: str
    target_element: str
    relation_code: str
    description: str


@dataclass(slots=True)
class KeyInteraction:
    source_position: int
    target_position: int
    source_role: str
    target_role: str
    source_stem: str
    source_branch: str
    source_element: str
    target_stem: str
    target_branch: str
    target_element: str
    relation_code: str
    description: str


@dataclass(slots=True)
class ZhouyiHexagramText:
    name: str
    index: int
    short_name: str
    guaci: str
    guaci_paraphrase: str
    daxiang: str
    daxiang_paraphrase: str
    core_keywords: tuple[str, ...]
    development_tendency: str
    special_use: dict[str, Any] | None = None


@dataclass(slots=True)
class ZhouyiLineText:
    position: int
    line_name: str
    yaoci: str
    paraphrase: str
    keywords: tuple[str, ...]


@dataclass(slots=True)
class ZhouyiContext:
    status: str
    original_hexagram: ZhouyiHexagramText | None = None
    changed_hexagram: ZhouyiHexagramText | None = None
    moving_lines: list[ZhouyiLineText] = field(default_factory=list)
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class Line:
    position: int
    value: int
    faces: tuple[str, str, str]
    yin_yang: str
    old_young: str
    moving: bool
    stem: str
    branch: str
    element: str
    relative: str
    spirit: str
    shi_ying: str = ""
    hidden: list[HiddenLine] = field(default_factory=list)
    month_state: str = ""
    day_state: str = ""
    relations: list[str] = field(default_factory=list)
    changed_stem: str = ""
    changed_branch: str = ""
    changed_relative: str = ""
    change_relations: list[str] = field(default_factory=list)


@dataclass(slots=True)
class Chart:
    original_bits: tuple[int, int, int, int, int, int]
    changed_bits: tuple[int, int, int, int, int, int]
    original_name: str
    changed_name: str
    lower_trigram: str
    upper_trigram: str
    palace: str
    palace_element: str
    palace_stage: str
    shi_position: int
    ying_position: int
    moving_lines: list[int]
    structure_flags: list[str]
    lines: list[Line]
    key_interactions: list[KeyInteraction] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["original_bits"] = list(self.original_bits)
        data["changed_bits"] = list(self.changed_bits)
        return data


@dataclass(slots=True)
class Reading:
    reading_id: str
    question: str
    question_category: str
    question_profile: dict[str, Any]
    calendar: CalendarInfo
    faces: list[tuple[str, str, str]]
    line_values: list[int]
    chart: Chart
    zhouyi_context: ZhouyiContext | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "reading_id": self.reading_id,
            "question": self.question,
            "question_category": self.question_category,
            "question_profile": self.question_profile,
            "calendar": self.calendar.to_dict(),
            "faces": [list(item) for item in self.faces],
            "line_values": self.line_values,
            "chart": self.chart.to_dict(),
            "zhouyi_context": (
                self.zhouyi_context.to_dict() if self.zhouyi_context else None
            ),
        }
