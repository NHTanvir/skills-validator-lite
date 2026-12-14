"""Split a SKILL.md into frontmatter and body, keeping the line each key is on."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

import yaml

KEY = re.compile(r"^([A-Za-z0-9_][\w.-]*)\s*:")


@dataclass
class Frontmatter:
    data: dict[str, Any] = field(default_factory=dict)
    lines: dict[str, int] = field(default_factory=dict)
    body_start: int = 1
    error: tuple[int, str] | None = None

    def line_of(self, key: str) -> int:
        return self.lines.get(key, 1)


def parse(text: str) -> Frontmatter:
    """Never raises: a problem is stored in `error` as (line, message)."""
    lines = text.lstrip("﻿").splitlines()
    if not lines or lines[0].strip() != "---":
        return Frontmatter(error=(1, "SKILL.md must start with a --- frontmatter block"))
    end = next((i for i in range(1, len(lines)) if lines[i].strip() in ("---", "...")), None)
    if end is None:
        return Frontmatter(error=(1, "the frontmatter block is never closed with ---"))
    block = lines[1:end]
    result = Frontmatter(body_start=end + 2)
    for index, raw in enumerate(block):
        match = KEY.match(raw)
        if match and not raw[0].isspace():
            result.lines.setdefault(match.group(1), index + 2)
    try:
        loaded = yaml.safe_load("\n".join(block))
    except yaml.YAMLError as exc:
        mark = getattr(exc, "context_mark", None) or getattr(
            exc, "problem_mark", None
        )  # where the broken construct starts
        problem = str(getattr(exc, "problem", None) or exc).splitlines()[0]
        result.error = ((mark.line + 2) if mark is not None else 2, f"invalid YAML: {problem}")
        return result
    if loaded is None:
        result.error = (2, "the frontmatter block is empty")
    elif not isinstance(loaded, dict):
        result.error = (2, "the frontmatter must be a mapping of keys to values")
    else:
        result.data = {str(k): v for k, v in loaded.items()}
    return result
