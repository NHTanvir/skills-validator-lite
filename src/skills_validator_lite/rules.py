"""Rules SV001 to SV013 for one skill folder. Each is a small function that returns findings."""

from __future__ import annotations

import fnmatch
import re
import unicodedata
from collections.abc import Callable
from pathlib import Path
from urllib.parse import unquote

from . import frontmatter
from .findings import ERROR, WARNING, Finding
from .profiles import BOOLEAN_KEYS, STRING_KEYS, Profile

MAX_NAME, MAX_DESCRIPTION, MAX_COMPATIBILITY, MAX_LINES = 64, 1024, 500, 500
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
INLINE_CODE = re.compile(r"`[^`]*`")
SKIP_LINK = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|#|/)", re.IGNORECASE)
SECRET_NAMES = (".env", ".env.*", "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "*.pem", "*.key")
SAFE_SECRET_SUFFIXES = (".example", ".sample", ".template", ".dist")
SKIP_DIRS = {".git", "node_modules", "__pycache__"}

#: id -> (default level, what it checks). The CLI `rules` command prints this table.
CATALOG: dict[str, tuple[str, str]] = {
    "SV001": (ERROR, "the folder has no SKILL.md"),
    "SV002": (ERROR, "frontmatter is missing or is not valid YAML"),
    "SV003": (ERROR, "name is missing or malformed (at most 64 characters, lowercase, no leading, trailing or double hyphen)"),
    "SV004": (ERROR, "name differs from the directory name"),
    "SV005": (ERROR, "description is missing or longer than 1,024 characters"),
    "SV006": (ERROR, "compatibility is not a string or is longer than 500 characters"),
    "SV007": (ERROR, "metadata is not a mapping"),
    "SV008": (ERROR, "frontmatter key not allowed by the profile (a warning in lenient)"),
    "SV009": (ERROR, "Claude Code field has the wrong type (an agent without context: fork is a warning)"),
    "SV010": (ERROR, "a relative link in SKILL.md points at a file that does not exist"),
    "SV011": (WARNING, "SKILL.md is longer than 500 lines"),
    "SV012": (ERROR, "a secret-like file is bundled (.env, id_rsa, *.pem, *.key)"),
    "SV013": (WARNING, "the same skill name is found in two scanned roots"),
    "SV014": (WARNING, "the scripts/ folder is empty"),
}  # fmt: skip


def norm(text: str) -> str:
    return unicodedata.normalize("NFKC", text)


Rule = Callable[[Path, frontmatter.Frontmatter, Profile, list[str]], list[Finding]]


def _finding(
    rule: str, file: str, line: int, message: str, hint: str = "", level: str | None = None
) -> Finding:
    return Finding(rule, level or CATALOG[rule][0], file, line, message, hint)


def sv003_name_format(
    path: Path, fm: frontmatter.Frontmatter, profile: Profile, lines: list[str]
) -> list[Finding]:
    name = fm.data.get("name")
    where = fm.line_of("name")
    if not isinstance(name, str) or not name.strip():
        return [
            _finding(
                "SV003",
                "SKILL.md",
                where if "name" in fm.data else 1,
                "name is required",
                "add `name:` to the frontmatter",
            )
        ]
    text = norm(name)
    problems = []
    if len(text) > MAX_NAME:
        problems.append(f"name is {len(text)} characters; the limit is {MAX_NAME}")
    if text != text.lower():
        problems.append("name must be lowercase")
    if text.startswith("-") or text.endswith("-"):
        problems.append("name must not start or end with a hyphen")
    if "--" in text:
        problems.append("name must not contain consecutive hyphens")
    if any(not (c == "-" or c.isalnum()) for c in text):
        problems.append("name may only contain letters, digits and hyphens")
    return [
        _finding("SV003", "SKILL.md", where, p, "for example `pdf-summarizer`") for p in problems
    ]


def sv004_name_dir(
    path: Path, fm: frontmatter.Frontmatter, profile: Profile, lines: list[str]
) -> list[Finding]:
    name = fm.data.get("name")
    if isinstance(name, str) and name.strip() and norm(name) != norm(path.name):
        return [
            _finding(
                "SV004",
                "SKILL.md",
                fm.line_of("name"),
                f"Directory name '{path.name}' must match skill name '{name}'",
                "rename the folder or the name",
            )
        ]
    return []


def sv005_description(
    path: Path, fm: frontmatter.Frontmatter, profile: Profile, lines: list[str]
) -> list[Finding]:
    description = fm.data.get("description")
    if not isinstance(description, str) or not description.strip():
        return [
            _finding(
                "SV005",
                "SKILL.md",
                fm.line_of("description") if "description" in fm.data else 1,
                "description is required",
                "say what the skill does and when to use it",
            )
        ]
    if len(description) > MAX_DESCRIPTION:
        return [
            _finding(
                "SV005",
                "SKILL.md",
                fm.line_of("description"),
                f"description is {len(description)} characters; the limit is {MAX_DESCRIPTION}",
                "shorten it and move detail into the body",
            )
        ]
    return []


def sv006_compatibility(
    path: Path, fm: frontmatter.Frontmatter, profile: Profile, lines: list[str]
) -> list[Finding]:
    if "compatibility" not in fm.data:
        return []
    value, where = fm.data["compatibility"], fm.line_of("compatibility")
    if not isinstance(value, str):
        return [_finding("SV006", "SKILL.md", where, "compatibility must be a string")]
    if len(value) > MAX_COMPATIBILITY:
        return [
            _finding(
                "SV006",
                "SKILL.md",
                where,
                f"compatibility is {len(value)} characters; the limit is {MAX_COMPATIBILITY}",
            )
        ]
    return []


def sv007_metadata(
    path: Path, fm: frontmatter.Frontmatter, profile: Profile, lines: list[str]
) -> list[Finding]:
    if "metadata" in fm.data and not isinstance(fm.data["metadata"], dict):
        return [
            _finding(
                "SV007",
                "SKILL.md",
                fm.line_of("metadata"),
                "metadata must be a mapping of keys to values",
            )
        ]
    return []


def sv008_unknown_keys(
    path: Path, fm: frontmatter.Frontmatter, profile: Profile, lines: list[str]
) -> list[Finding]:
    level = ERROR if profile.unknown_level == "error" else WARNING
    return [
        _finding(
            "SV008",
            "SKILL.md",
            fm.line_of(key),
            f"Unexpected fields in frontmatter: {key}",
            f"not allowed by the '{profile.name}' profile; try --profile claude-code",
            level,
        )
        for key in fm.data
        if key not in profile.allowed
    ]


def sv009_vendor_types(
    path: Path, fm: frontmatter.Frontmatter, profile: Profile, lines: list[str]
) -> list[Finding]:
    if not profile.vendor_types:
        return []
    out: list[Finding] = []
    data = fm.data

    def bad(key: str, message: str, level: str = ERROR) -> None:
        out.append(_finding("SV009", "SKILL.md", fm.line_of(key), message, level=level))

    for key in BOOLEAN_KEYS:
        if key in data and not isinstance(data[key], bool):
            bad(key, f"{key} must be true or false, not {data[key]!r}")
    for key in STRING_KEYS:
        if key in data and not isinstance(data[key], str):
            bad(key, f"{key} must be a string")
    if "context" in data and data["context"] != "fork":
        bad("context", f"context must be 'fork', not {data['context']!r}")
    if "hooks" in data and not isinstance(data["hooks"], dict):
        bad("hooks", "hooks must be a mapping")
    if "agent" in data and data.get("context") != "fork":
        bad("agent", "agent has no effect unless context is 'fork'", WARNING)
    return out


def sv010_links(
    path: Path, fm: frontmatter.Frontmatter, profile: Profile, lines: list[str]
) -> list[Finding]:
    out: list[Finding] = []
    fenced = False
    for number, raw in enumerate(lines, start=1):
        if raw.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if fenced or number < fm.body_start:
            continue
        for target in LINK.findall(INLINE_CODE.sub("", raw)):
            if SKIP_LINK.match(target):
                continue
            if not (path / unquote(re.split(r"[#?]", target)[0])).exists():
                out.append(
                    _finding(
                        "SV010",
                        "SKILL.md",
                        number,
                        f"link '{target}' does not exist",
                        "create the file or fix the path",
                    )
                )
    return out


def sv011_length(
    path: Path, fm: frontmatter.Frontmatter, profile: Profile, lines: list[str]
) -> list[Finding]:
    if len(lines) > MAX_LINES:
        return [
            _finding(
                "SV011",
                "SKILL.md",
                MAX_LINES + 1,
                f"SKILL.md has {len(lines)} lines; the limit is {MAX_LINES}",
                "move detail into references/",
            )
        ]
    return []


def sv012_secrets(
    path: Path, fm: frontmatter.Frontmatter, profile: Profile, lines: list[str]
) -> list[Finding]:
    out: list[Finding] = []
    for entry in sorted(path.rglob("*")):
        relative = entry.relative_to(path)
        if not entry.is_file() or SKIP_DIRS & set(relative.parts):
            continue
        name = entry.name.lower()
        if name.endswith(SAFE_SECRET_SUFFIXES):
            continue
        if any(fnmatch.fnmatch(name, pattern) for pattern in SECRET_NAMES):
            out.append(
                _finding(
                    "SV012",
                    relative.as_posix(),
                    1,
                    f"'{relative.as_posix()}' looks like a secret and must not be bundled",
                    "remove it and rotate the secret if it was real",
                )
            )
    return out


def sv014_scripts(
    path: Path, fm: frontmatter.Frontmatter, profile: Profile, lines: list[str]
) -> list[Finding]:
    scripts = path / "scripts"
    placeholders = {".gitkeep", ".keep"}
    if scripts.is_dir() and not any(
        p.is_file() and p.name not in placeholders for p in scripts.rglob("*")
    ):
        return [
            _finding(
                "SV014",
                "scripts",
                1,
                "the scripts/ folder is empty",
                "add the scripts or remove the folder",
            )
        ]
    return []


RULES: list[Rule] = [
    sv003_name_format, sv004_name_dir, sv005_description, sv006_compatibility, sv007_metadata,
    sv008_unknown_keys, sv009_vendor_types, sv010_links, sv011_length, sv012_secrets, sv014_scripts,
]  # fmt: skip


def check_folder(path: Path, profile: Profile) -> list[Finding]:
    """Run every rule on one skill folder. A path to a SKILL.md file means its folder."""
    path = path.parent if path.is_file() else path
    skill_md = path / "SKILL.md"
    if not skill_md.is_file():
        return [
            _finding(
                "SV001",
                "SKILL.md",
                1,
                f"{path.name}/ has no SKILL.md",
                "every skill folder needs a SKILL.md",
            )
        ]
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    fm = frontmatter.parse(text)
    if fm.error is not None:
        line, message = fm.error
        return [_finding("SV002", "SKILL.md", line, message)]
    lines = text.splitlines()
    findings: list[Finding] = []
    for rule in RULES:
        findings += rule(path, fm, profile, lines)
    return sorted(findings, key=lambda f: (f.file != "SKILL.md", f.file, f.line, f.id))
