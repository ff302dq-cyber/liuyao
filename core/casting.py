from __future__ import annotations

import secrets
from collections.abc import Callable

FacePicker = Callable[[tuple[str, str]], str]


def default_secure_picker(options: tuple[str, str]) -> str:
    return secrets.choice(options)


def line_value(faces: tuple[str, str, str]) -> int:
    flowers = faces.count("花")
    return {0: 6, 1: 7, 2: 8, 3: 9}[flowers]


def cast_six_lines(
    face_picker: FacePicker = default_secure_picker,
) -> tuple[list[tuple[str, str, str]], list[int]]:
    """从初爻到上爻各投三次；线上默认使用 secrets.choice。"""
    all_faces: list[tuple[str, str, str]] = []
    values: list[int] = []
    for _ in range(6):
        faces = tuple(face_picker(("花", "字")) for _ in range(3))
        all_faces.append(faces)  # type: ignore[arg-type]
        values.append(line_value(faces))  # type: ignore[arg-type]
    return all_faces, values
