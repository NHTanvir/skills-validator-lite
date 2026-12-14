"""Output formats: text, json (schema 1) and GitHub annotations."""

from __future__ import annotations

import json
from collections.abc import Sequence

from .findings import ERROR, Finding

SCHEMA = 1


def summary(findings: Sequence[Finding], skills: int) -> dict[str, int]:
    errors = sum(f.level == ERROR for f in findings)
    return {"skills": skills, "errors": errors, "warnings": len(findings) - errors}


def as_text(findings: Sequence[Finding], skills: int) -> str:
    lines = [f.as_text() for f in findings]
    counts = summary(findings, skills)
    lines.append(
        f"{counts['skills']} skill(s) checked: {counts['errors']} error(s), {counts['warnings']} warning(s)"
    )
    return "\n".join(lines)


def as_json(findings: Sequence[Finding], skills: int) -> str:
    payload = {
        "schema": SCHEMA,
        "summary": summary(findings, skills),
        "findings": [
            {
                "id": f.id,
                "level": f.level,
                "file": f.file,
                "line": f.line,
                "message": f.message,
                "hint": f.hint,
            }
            for f in findings
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def _data(text: str) -> str:
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _property(text: str) -> str:
    return _data(text).replace(":", "%3A").replace(",", "%2C")


def as_github(findings: Sequence[Finding], skills: int) -> str:
    """One workflow command per finding, so the problem shows on the file and line in a pull request."""
    lines = []
    for f in findings:
        command = "error" if f.level == ERROR else "warning"
        hint = f" ({f.hint})" if f.hint else ""
        lines.append(
            f"::{command} file={_property(f.file)},line={f.line}::{_data(f.id + ' ' + f.message + hint)}"
        )
    return "\n".join(lines)


FORMATS = {"text": as_text, "json": as_json, "github": as_github}
