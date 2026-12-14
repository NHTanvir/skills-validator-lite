"""The result type shared by every rule."""

from __future__ import annotations

from dataclasses import dataclass

ERROR = "error"
WARNING = "warning"


@dataclass(frozen=True)
class Finding:
    id: str
    level: str
    file: str
    line: int
    message: str
    hint: str = ""

    def as_text(self) -> str:
        hint = f" ({self.hint})" if self.hint else ""
        return f"{self.file}:{self.line}: {self.level} {self.id} {self.message}{hint}"
