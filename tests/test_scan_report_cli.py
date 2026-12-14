from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from skills_validator_lite import Finding, validate
from skills_validator_lite.cli import main
from skills_validator_lite.report import as_github, as_json, as_text
from skills_validator_lite.scan import ROOT_NAMES, default_roots, duplicates, find_skills
from tests.conftest import DESC, FIXTURES, write_skill


def test_scan_reports_duplicate_across_roots(tmp_path: Path) -> None:
    project, home = tmp_path / "project", tmp_path / "home"
    write_skill(project / ".agents/skills", "pdf-tool")
    write_skill(home / ".claude/skills", "pdf-tool", body="# a different copy\n")
    write_skill(project / ".github/skills", "only-here")
    found = find_skills(default_roots(project, home))
    assert sorted(s.folder.name for s in found) == ["only-here", "pdf-tool", "pdf-tool"]
    (finding,) = duplicates(found)
    assert (finding.id, finding.level) == ("SV013", "warning")
    assert "skill name 'pdf-tool' is found 2 times" in finding.message
    assert (
        str(project / ".agents/skills/pdf-tool") in finding.message
        and str(home / ".claude/skills/pdf-tool") in finding.message
    )


def test_symlinked_copies_are_not_duplicates(tmp_path: Path) -> None:
    write_skill(tmp_path / ".agents/skills", "shared-skill")
    (tmp_path / ".claude").mkdir()
    os.symlink("../.agents/skills", tmp_path / ".claude/skills")
    (tmp_path / ".github/skills").mkdir(parents=True)
    os.symlink("../../.agents/skills/shared-skill", tmp_path / ".github/skills/shared-skill")
    found = find_skills(default_roots(tmp_path, tmp_path / "empty-home"))
    assert [s.folder.name for s in found] == ["shared-skill"]
    assert duplicates(found) == []


def test_known_roots_cover_every_agent_folder() -> None:
    assert ROOT_NAMES == (".agents/skills", ".claude/skills", ".github/skills", ".codex/skills")
    roots = default_roots(Path("/p"), Path("/h"))
    assert (
        len(roots) == 8
        and roots[0] == Path("/p/.agents/skills")
        and roots[-1] == Path("/h/.codex/skills")
    )


def test_recursive_scan_finds_nested_skills(tmp_path: Path) -> None:
    write_skill(tmp_path / "packs/a", "deep-skill")
    write_skill(tmp_path / "top", "top-skill")
    assert [s.folder.name for s in find_skills([tmp_path])] == []
    assert sorted(s.folder.name for s in find_skills([tmp_path], recursive=True)) == [
        "deep-skill",
        "top-skill",
    ]
    assert find_skills([tmp_path / "missing"]) == []


def test_scan_command_with_roots_exit_codes_and_formats(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project, home = tmp_path / "project", tmp_path / "home"
    project.mkdir()
    home.mkdir()
    write_skill(project / ".agents/skills", "good-skill")
    base = ["scan", "--project", str(project), "--home", str(home)]
    assert main(base) == 0
    assert "1 skill(s) checked: 0 error(s), 0 warning(s)" in capsys.readouterr().out
    write_skill(home / ".claude/skills", "good-skill", body="# other\n")
    assert main(base) == 0
    assert "SV013" in capsys.readouterr().out
    assert main([*base, "--warnings-as-errors"]) == 1
    write_skill(
        project / ".claude/skills", "bad-skill", front=f"name: wrong\ndescription: {DESC}\n"
    )
    assert main(base) == 1
    capsys.readouterr()
    assert main([*base, "--format", "json"]) == 1
    assert json.loads(capsys.readouterr().out)["summary"] == {
        "skills": 3,
        "errors": 1,
        "warnings": 1,
    }


def test_scan_extra_root_and_no_default_roots(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_skill(tmp_path / "custom", "custom-skill")
    project = tmp_path / "project"
    write_skill(project / ".agents/skills", "default-skill")
    argv = [
        "scan",
        "--project",
        str(project),
        "--home",
        str(tmp_path / "h"),
        "--root",
        str(tmp_path / "custom"),
    ]
    assert main(argv) == 0 and "2 skill(s) checked" in capsys.readouterr().out
    assert (
        main([*argv, "--no-default-roots"]) == 0 and "1 skill(s) checked" in capsys.readouterr().out
    )
    nested = tmp_path / "packs"
    write_skill(nested / "x", "nested-skill")
    assert (
        main(["scan", "--no-default-roots", "--root", str(nested)]) == 0
        and "0 skill(s) checked" in capsys.readouterr().out
    )
    assert (
        main(["scan", "--no-default-roots", "--root", str(nested), "--recursive"]) == 0
        and "1 skill(s) checked" in capsys.readouterr().out
    )


FINDINGS = [
    Finding(
        "SV004",
        "error",
        "skills/x/SKILL.md",
        2,
        "Directory name 'x' must match skill name 'y'",
        "rename it",
    ),
    Finding("SV011", "warning", "skills/x/SKILL.md", 501, "too long"),
]


def test_github_format_annotations() -> None:
    lines = as_github(FINDINGS, 1).splitlines()
    assert (
        lines[0]
        == "::error file=skills/x/SKILL.md,line=2::SV004 Directory name 'x' must match skill name 'y' (rename it)"
    )
    assert lines[1] == "::warning file=skills/x/SKILL.md,line=501::SV011 too long"
    tricky = Finding("SV010", "error", "a,b:c/SKILL.md", 3, "100% broken\nsecond line")
    assert (
        as_github([tricky], 1)
        == "::error file=a%2Cb%3Ac/SKILL.md,line=3::SV010 100%25 broken%0Asecond line"
    )
    assert as_github([], 0) == ""


def test_json_schema_v1_stable() -> None:
    data = json.loads(as_json(FINDINGS, 4))
    assert list(data) == ["schema", "summary", "findings"]
    assert data["schema"] == 1 and data["summary"] == {"skills": 4, "errors": 1, "warnings": 1}
    assert list(data["findings"][0]) == ["id", "level", "file", "line", "message", "hint"]
    assert data["findings"][1]["hint"] == ""


def test_text_format() -> None:
    text = as_text(FINDINGS, 4).splitlines()
    assert (
        text[0]
        == "skills/x/SKILL.md:2: error SV004 Directory name 'x' must match skill name 'y' (rename it)"
    )
    assert text[1] == "skills/x/SKILL.md:501: warning SV011 too long"
    assert text[-1] == "4 skill(s) checked: 1 error(s), 1 warning(s)"


def test_check_command_formats_and_exit_codes(capsys: pytest.CaptureFixture[str]) -> None:
    good, bad = str(FIXTURES / "good"), str(FIXTURES / "bad-sv004")
    assert main(["check", good]) == 0
    assert main(["check", bad]) == 1
    assert main(["check", good, bad, "--format", "json"]) == 1
    capsys.readouterr()
    assert main(["check", bad, "--format", "github"]) == 1
    assert capsys.readouterr().out.startswith(
        "::error file=tests/fixtures/bad-sv004/SKILL.md,line=2::SV004 Directory name 'bad-sv004'"
    )
    assert main(["check", str(FIXTURES / "bad-sv014")]) == 0
    assert main(["check", str(FIXTURES / "bad-sv014"), "--warnings-as-errors"]) == 1
    assert main(["check", str(FIXTURES / "claude-fields")]) == 1
    assert main(["check", str(FIXTURES / "claude-fields"), "--profile", "claude-code"]) == 0
    assert main(["check", str(FIXTURES / "claude-fields"), "--profile", "lenient"]) == 0


def test_check_accepts_skill_md_paths_like_pre_commit_passes_them(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        main(
            [
                "check",
                str(FIXTURES / "good" / "SKILL.md"),
                str(FIXTURES / "claude-fields" / "SKILL.md"),
                "--profile",
                "claude-code",
            ]
        )
        == 0
    )
    assert "2 skill(s) checked" in capsys.readouterr().out


def test_usage_errors_exit_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["check", str(tmp_path / "missing")]) == 2
    assert "was not found" in capsys.readouterr().err
    for argv in (
        [],
        ["check"],
        ["check", "x", "--profile", "strict"],
        ["check", "x", "--format", "xml"],
        ["bogus"],
    ):
        with pytest.raises(SystemExit) as raised:
            main(argv)
        assert raised.value.code == 2


def test_rules_command_lists_every_rule(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["rules"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert [line.split()[0] for line in out] == [f"SV{n:03d}" for n in range(1, 15)]


def test_module_entry_point_and_version() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "skills_validator_lite", "--version"], capture_output=True, text=True
    )
    assert result.returncode == 0 and result.stdout.strip() == "0.1.0"
    bad = subprocess.run(
        [
            sys.executable,
            "-m",
            "skills_validator_lite",
            "check",
            str(FIXTURES / "bad-sv004"),
            "--format",
            "github",
        ],
        capture_output=True,
        text=True,
    )
    assert bad.returncode == 1 and bad.stdout.startswith(
        "::error file=tests/fixtures/bad-sv004/SKILL.md,line=2::SV004"
    )


def test_validate_is_the_public_api() -> None:
    assert validate(FIXTURES / "good") == []
    assert isinstance(validate(FIXTURES / "bad-sv004")[0], Finding)


def test_every_rule_is_documented_with_a_section() -> None:
    docs = (Path(__file__).resolve().parent.parent / "docs" / "rules.md").read_text()
    readme = (Path(__file__).resolve().parent.parent / "README.md").read_text()
    for number in range(1, 15):
        rule = f"SV{number:03d}"
        assert f"## {rule}:" in docs, rule
        assert f"| {rule} |" in readme, rule


def test_action_and_hook_files_are_consistent() -> None:
    root = Path(__file__).resolve().parent.parent
    action = (root / "action.yml").read_text()
    assert (
        "using: composite" in action
        and "--format github" in action
        and "--no-default-roots" in action
    )
    hook = (root / ".pre-commit-hooks.yaml").read_text()
    assert (
        "id: skills-validator-lite" in hook
        and "files: SKILL\\.md$" in hook
        and "pass_filenames: true" in hook
    )


def test_cli_findings_name_the_skill_file_not_just_skill_md(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    write_skill(tmp_path / "skills", "good-skill")
    write_skill(tmp_path / "skills", "other-skill", front=f"name: wrong\ndescription: {DESC}\n")
    (tmp_path / "skills" / "good-skill" / ".env").write_text("fake")
    monkeypatch.chdir(tmp_path)
    assert main(["scan", "--no-default-roots", "--root", "skills", "--format", "json"]) == 1
    files = sorted(f["file"] for f in json.loads(capsys.readouterr().out)["findings"])
    assert files == ["skills/good-skill/.env", "skills/other-skill/SKILL.md"]
    assert main(["check", "skills/other-skill", "--format", "github"]) == 1
    assert capsys.readouterr().out.startswith(
        "::error file=skills/other-skill/SKILL.md,line=2::SV004"
    )
    elsewhere = tmp_path.parent / f"{tmp_path.name}-elsewhere"
    write_skill(elsewhere, "far-skill", front=f"name: wrong\ndescription: {DESC}\n")
    assert main(["check", str(elsewhere / "far-skill"), "--format", "json"]) == 1
    assert (
        json.loads(capsys.readouterr().out)["findings"][0]["file"]
        == (elsewhere / "far-skill" / "SKILL.md").as_posix()
    )
