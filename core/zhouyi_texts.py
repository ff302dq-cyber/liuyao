from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from .hexagram_names import HEXAGRAM_NAMES
from .models import ZhouyiContext, ZhouyiHexagramText, ZhouyiLineText

CANONICAL_NAME_MAP = {name: name for name in HEXAGRAM_NAMES.values()}
EXPECTED_INDEXES = set(range(1, 65))
EXPECTED_POSITIONS = {str(position) for position in range(1, 7)}


class ZhouyiDataError(ValueError):
    pass


class ZhouyiTextRepository:
    def __init__(self, data_dir: Path | None = None):
        self.data_dir = data_dir or Path(__file__).resolve().parents[1] / "data"
        self._hexagrams: dict[str, ZhouyiHexagramText] = {}
        self._lines: dict[str, dict[int, ZhouyiLineText]] = {}
        self.load()

    @staticmethod
    def _read_json(path: Path) -> dict[str, Any]:
        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, json.JSONDecodeError) as exc:
            raise ZhouyiDataError(f"无法读取{path.name}: {exc}") from exc
        if not isinstance(data, dict):
            raise ZhouyiDataError(f"{path.name} 顶层必须是对象")
        return data

    @staticmethod
    def _contains_source_title(value: Any) -> bool:
        if isinstance(value, dict):
            return "source_title" in value or any(
                ZhouyiTextRepository._contains_source_title(item)
                for item in value.values()
            )
        if isinstance(value, list):
            return any(
                ZhouyiTextRepository._contains_source_title(item) for item in value
            )
        return False

    def load(self) -> None:
        hexagram_document = self._read_json(self.data_dir / "zhouyi_hexagrams.json")
        line_document = self._read_json(self.data_dir / "zhouyi_lines.json")
        if self._contains_source_title(hexagram_document) or self._contains_source_title(
            line_document
        ):
            raise ZhouyiDataError("正式周易数据库不得包含 source_title")
        raw_hexagrams = hexagram_document.get("hexagrams")
        raw_lines = line_document.get("lines")
        if not isinstance(raw_hexagrams, dict) or not isinstance(raw_lines, dict):
            raise ZhouyiDataError("正式周易数据库缺少 hexagrams 或 lines 对象")
        canonical_names = set(CANONICAL_NAME_MAP)
        if set(raw_hexagrams) != canonical_names or set(raw_lines) != canonical_names:
            raise ZhouyiDataError("数据库卦名必须与排盘核心64卦标准名称完全一致")

        indexes: set[int] = set()
        hexagrams: dict[str, ZhouyiHexagramText] = {}
        lines: dict[str, dict[int, ZhouyiLineText]] = {}
        for name in CANONICAL_NAME_MAP:
            entry = raw_hexagrams[name]
            if not isinstance(entry, dict):
                raise ZhouyiDataError(f"{name} 整卦资料必须是对象")
            index = int(entry["index"])
            if index in indexes:
                raise ZhouyiDataError(f"重复卦序：{index}")
            indexes.add(index)
            hexagrams[name] = ZhouyiHexagramText(
                name=name,
                index=index,
                short_name=str(entry["short_name"]),
                guaci=str(entry["guaci"]),
                guaci_paraphrase=str(entry["guaci_paraphrase"]),
                daxiang=str(entry["daxiang"]),
                daxiang_paraphrase=str(entry["daxiang_paraphrase"]),
                core_keywords=tuple(str(item) for item in entry["core_keywords"]),
                development_tendency=str(entry["development_tendency"]),
                special_use=entry.get("special_use"),
            )
            line_group = raw_lines[name]
            if not isinstance(line_group, dict) or set(line_group) != EXPECTED_POSITIONS:
                raise ZhouyiDataError(f"{name} 必须恰好包含1—6爻")
            lines[name] = {
                position: ZhouyiLineText(
                    position=position,
                    line_name=str(line_group[str(position)]["line_name"]),
                    yaoci=str(line_group[str(position)]["yaoci"]),
                    paraphrase=str(line_group[str(position)]["paraphrase"]),
                    keywords=tuple(
                        str(item) for item in line_group[str(position)]["keywords"]
                    ),
                )
                for position in range(1, 7)
            }
        if indexes != EXPECTED_INDEXES:
            raise ZhouyiDataError("整卦索引必须完整覆盖1—64")
        if sum(len(group) for group in lines.values()) != 384:
            raise ZhouyiDataError("爻辞数据库必须恰好包含384爻")
        self._hexagrams = hexagrams
        self._lines = lines

    @staticmethod
    def canonical_name(name: str) -> str:
        try:
            return CANONICAL_NAME_MAP[name]
        except KeyError as exc:
            raise ZhouyiDataError(f"未知标准卦名：{name}") from exc

    def get_hexagram(self, name: str) -> ZhouyiHexagramText:
        return self._hexagrams[self.canonical_name(name)]

    def get_line(self, name: str, position: int) -> ZhouyiLineText:
        canonical = self.canonical_name(name)
        if position not in range(1, 7):
            raise ZhouyiDataError(f"爻位必须为1—6，实际为{position}")
        return self._lines[canonical][position]

    def build_context(
        self,
        original_name: str,
        changed_name: str,
        moving_positions: list[int],
    ) -> ZhouyiContext:
        return ZhouyiContext(
            status="loaded",
            original_hexagram=self.get_hexagram(original_name),
            changed_hexagram=self.get_hexagram(changed_name),
            moving_lines=[
                self.get_line(original_name, position)
                for position in moving_positions
            ],
        )

    @property
    def hexagram_count(self) -> int:
        return len(self._hexagrams)

    @property
    def line_count(self) -> int:
        return sum(len(group) for group in self._lines.values())


@lru_cache(maxsize=1)
def get_default_zhouyi_repository() -> ZhouyiTextRepository:
    return ZhouyiTextRepository()
