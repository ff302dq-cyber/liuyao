from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

HEXAGRAM_REQUIRED_FIELDS = {
    "index",
    "short_name",
    "symbol",
    "lower_trigram",
    "upper_trigram",
    "guaci",
    "guaci_paraphrase",
    "daxiang",
    "daxiang_paraphrase",
    "core_keywords",
    "development_tendency",
}
LINE_REQUIRED_FIELDS = {"line_name", "yaoci", "paraphrase", "keywords"}


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise TypeError(f"{path.name} 顶层必须是对象")
    return data


def _batch_files(source_dir: Path, stem: str) -> list[Path]:
    files = sorted(source_dir.glob(f"{stem}_batch_*.json"))
    if len(files) != 8:
        raise ValueError(f"{stem} 应有8批，实际找到{len(files)}批")
    return files


def merge_databases(source_dir: Path, output_dir: Path) -> tuple[Path, Path]:
    hexagrams: dict[str, dict[str, Any]] = {}
    indexes: dict[int, str] = {}
    first_metadata: dict[str, Any] | None = None
    for path in _batch_files(source_dir, "zhouyi_hexagrams"):
        document = _read_json(path)
        first_metadata = first_metadata or document.get("_metadata", {})
        entries = document.get("hexagrams")
        if not isinstance(entries, dict):
            raise TypeError(f"{path.name}.hexagrams 必须是对象")
        for name, original_entry in entries.items():
            if name in hexagrams:
                raise ValueError(f"重复卦名：{name}")
            if not isinstance(original_entry, dict):
                raise TypeError(f"{name} 整卦资料必须是对象")
            entry = dict(original_entry)
            # 正式库按验收要求不包含来源标题；原始批次保持不动。
            entry.pop("source_title", None)
            missing = HEXAGRAM_REQUIRED_FIELDS - entry.keys()
            if missing:
                raise ValueError(f"{name} 缺少字段：{sorted(missing)}")
            index = int(entry["index"])
            if index in indexes:
                raise ValueError(f"重复卦序{index}：{indexes[index]} / {name}")
            indexes[index] = name
            hexagrams[name] = entry
    if set(indexes) != set(range(1, 65)):
        raise ValueError("整卦索引必须完整覆盖1—64")
    ordered_names = [indexes[index] for index in range(1, 65)]
    if {name for name, item in hexagrams.items() if "special_use" in item} != {
        "乾为天",
        "坤为地",
    }:
        raise ValueError("special_use 必须且只能保留在乾、坤两卦")

    lines: dict[str, dict[str, Any]] = {}
    line_count = 0
    for path in _batch_files(source_dir, "zhouyi_lines"):
        document = _read_json(path)
        entries = document.get("lines")
        if not isinstance(entries, dict):
            raise TypeError(f"{path.name}.lines 必须是对象")
        for name, group in entries.items():
            if name in lines:
                raise ValueError(f"重复爻辞卦名：{name}")
            if not isinstance(group, dict):
                raise TypeError(f"{name} 爻辞组必须是对象")
            if set(group) != {str(position) for position in range(1, 7)}:
                raise ValueError(f"{name} 必须恰好包含1—6爻")
            ordered_group: dict[str, Any] = {}
            for position in range(1, 7):
                item = group[str(position)]
                if not isinstance(item, dict):
                    raise TypeError(f"{name} 第{position}爻必须是对象")
                missing = LINE_REQUIRED_FIELDS - item.keys()
                if missing:
                    raise ValueError(f"{name} 第{position}爻缺少字段：{sorted(missing)}")
                if "source_title" in item:
                    raise ValueError(f"{name} 第{position}爻不应包含 source_title")
                ordered_group[str(position)] = item
                line_count += 1
            lines[name] = ordered_group
    if set(lines) != set(hexagrams):
        raise ValueError("整卦数据库与爻辞数据库的卦名集合不一致")
    if line_count != 384:
        raise ValueError(f"爻辞总数应为384，实际为{line_count}")

    metadata_base = first_metadata or {}
    common_metadata = {
        "schema_version": str(metadata_base.get("schema_version", "1.0.0")),
        "range": [1, 64],
        "language": str(metadata_base.get("language", "zh-CN")),
        "text_note": str(metadata_base.get("text_note", "")),
        "paraphrase_note": str(metadata_base.get("paraphrase_note", "")),
        "included_hexagrams": ordered_names,
    }
    hexagram_document = {
        "_metadata": {**common_metadata, "hexagram_count": 64},
        "hexagrams": {name: hexagrams[name] for name in ordered_names},
    }
    line_document = {
        "_metadata": {
            **common_metadata,
            "hexagram_count": 64,
            "lines_per_hexagram": 6,
            "line_count": 384,
        },
        "lines": {name: lines[name] for name in ordered_names},
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    hexagram_path = output_dir / "zhouyi_hexagrams.json"
    line_path = output_dir / "zhouyi_lines.json"
    hexagram_path.write_text(
        json.dumps(hexagram_document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    line_path.write_text(
        json.dumps(line_document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return hexagram_path, line_path


def main() -> None:
    plugin_dir = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="合并并校验《周易》整卦与爻辞批次")
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=plugin_dir.parent / "卦象知识库",
    )
    parser.add_argument("--output-dir", type=Path, default=plugin_dir / "data")
    args = parser.parse_args()
    paths = merge_databases(args.source_dir, args.output_dir)
    print("\n".join(str(path) for path in paths))


if __name__ == "__main__":
    main()
