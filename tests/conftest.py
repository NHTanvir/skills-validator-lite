from __future__ import annotations

from pathlib import Path

FIXTURES = Path(__file__).resolve().parent / "fixtures"
DESC = "Does a thing. Use when the user asks to do the thing. Don't use for other things."


def write_skill(
    root: Path, name: str, front: str | None = None, body: str = "# Title\n\n1. Do it.\n"
) -> Path:
    folder = root / name
    folder.mkdir(parents=True, exist_ok=True)
    text = f"name: {name}\ndescription: {DESC}\n" if front is None else front
    (folder / "SKILL.md").write_text(f"---\n{text}---\n\n{body}")
    return folder
