"""Command line: check, scan and rules."""

from __future__ import annotations

import argparse
import dataclasses
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__, profiles
from .findings import ERROR, Finding
from .report import FORMATS
from .rules import CATALOG, check_folder
from .scan import default_roots, duplicates, find_skills


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="skills-validator-lite", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--profile", choices=sorted(profiles.PROFILES), default="spec")
        p.add_argument("--format", choices=sorted(FORMATS), default="text")
        p.add_argument("--warnings-as-errors", action="store_true", help="exit 1 on warnings too")

    check = sub.add_parser("check", help="validate skill folders (or SKILL.md files)")
    check.add_argument("paths", nargs="+", type=Path)
    common(check)
    scan = sub.add_parser("scan", help="find skills in the usual folders and validate them")
    scan.add_argument(
        "--root", action="append", default=[], type=Path, help="extra folder to scan; repeatable"
    )
    scan.add_argument(
        "--recursive", action="store_true", help="find SKILL.md at any depth under each root"
    )
    scan.add_argument(
        "--no-default-roots", action="store_true", help="scan only the --root folders"
    )
    scan.add_argument("--project", type=Path, default=Path("."), help="project folder (default: .)")
    scan.add_argument("--home", type=Path, default=None, help="home folder (default: your home)")
    common(scan)
    sub.add_parser("rules", help="list the rule ids")
    return parser


def shown(path: Path) -> str:
    """The path relative to where you ran the command, so annotations land on the right file."""
    absolute = path.resolve()
    try:
        return absolute.relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return absolute.as_posix()


def qualify(findings: list[Finding], folder: Path) -> list[Finding]:
    """Findings from the rules name a file inside the skill; prefix the skill's folder."""
    return [
        dataclasses.replace(f, file=shown(folder / f.file)) if not Path(f.file).is_absolute() else f
        for f in findings
    ]


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "rules":
        for rule_id, (level, text) in CATALOG.items():
            print(f"{rule_id}  {level:<7}  {text}")
        return 0
    profile = profiles.get(args.profile)
    findings: list[Finding] = []
    if args.command == "check":
        missing = [p for p in args.paths if not p.exists()]
        if missing:
            print(f"error: {missing[0]} was not found", file=sys.stderr)
            return 2
        folders = [p.parent if p.is_file() else p for p in args.paths]
        for folder in folders:
            findings += qualify(check_folder(folder, profile), folder)
        count = len(folders)
    else:
        roots = (
            []
            if args.no_default_roots
            else default_roots(args.project.resolve(), (args.home or Path.home()).resolve())
        )
        roots += [r.resolve() for r in args.root]
        located = find_skills(roots, args.recursive)
        for skill in located:
            findings += qualify(check_folder(skill.folder, profile), skill.folder)
        findings += [dataclasses.replace(f, file=shown(Path(f.file))) for f in duplicates(located)]
        count = len(located)
    output = FORMATS[args.format](findings, count)
    if output:
        print(output)
    failed = any(f.level == ERROR for f in findings) or (args.warnings_as_errors and bool(findings))
    return 1 if failed else 0
