from __future__ import annotations

from .models import HiddenLine, Line
from .najia import najia_for_bits
from .palace import TRIGRAM_BITS
from .six_relatives import BRANCH_ELEMENTS, six_relative


def attach_hidden_lines(lines: list[Line], palace: str, palace_element: str) -> None:
    present = {line.relative for line in lines}
    missing = {"兄弟", "父母", "子孙", "妻财", "官鬼"} - present
    if not missing:
        return
    pure_bits = TRIGRAM_BITS[palace] + TRIGRAM_BITS[palace]
    for index, (stem, branch) in enumerate(najia_for_bits(pure_bits), 1):
        relative = six_relative(BRANCH_ELEMENTS[branch], palace_element)
        if relative in missing:
            lines[index - 1].hidden.append(HiddenLine(index, stem, branch, relative))
