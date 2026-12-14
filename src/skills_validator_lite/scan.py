"""Find skills in the usual folders and report one name found twice."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .findings import WARNING, Finding
from .frontmatter import parse

ROOT_NAMES = (".agents/skills", ".claude/skills", ".github/skills", ".codex/skills")


@dataclass(frozen=True)
class Located:
    folder: Path
    root: Path


def default_roots(project: Path, home: Path) -> list[Path]:
    return [base / name for base in (project, home) for name in ROOT_NAMES]


def find_skills(roots: list[Path], recursive: bool = False) -> list[Located]:
    """Every folder holding a SKILL.md. A folder reached by two paths (a symlink) is listed once."""
    found: list[Located] = []
    seen: set[Path] = set()
    for root in roots:
        if not root.is_dir():
            continue
        if recursive:
            candidates = sorted({p.parent for p in root.rglob("SKILL.md")})
        else:
            candidates = sorted(
                p for p in root.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()
            )
        for folder in candidates:
            real = folder.resolve()
            if real not in seen:
                seen.add(real)
                found.append(Located(folder, root))
    return found


def duplicates(skills: list[Located]) -> list[Finding]:
    """SV013: one declared name in more than one place. Agents then see both copies."""
    names: dict[str, list[Located]] = {}
    for skill in skills:
        try:
            name = parse(
                (skill.folder / "SKILL.md").read_text(encoding="utf-8", errors="replace")
            ).data.get("name")
        except OSError:
            continue
        if isinstance(name, str) and name.strip():
            names.setdefault(name.strip().lower(), []).append(skill)
    findings = []
    for name, places in sorted(names.items()):
        if len(places) > 1:
            where = ", ".join(str(p.folder) for p in places)
            findings.append(
                Finding(
                    "SV013",
                    WARNING,
                    str(places[0].folder / "SKILL.md"),
                    1,
                    f"skill name '{name}' is found {len(places)} times: {where}",
                    "keep one copy; agents load both",
                )
            )
    return findings
