from __future__ import annotations

from pathlib import Path

import pytest

from skills_validator_lite import Finding, validate
from skills_validator_lite.rules import CATALOG
from tests.conftest import DESC, FIXTURES, write_skill

CLAUDE_FIELDS = (
    "argument-hint",
    "disable-model-invocation",
    "user-invocable",
    "model",
    "context",
    "agent",
    "hooks",
    "allowed-tools",
)


def ids(findings: list[Finding], level: str | None = None) -> list[str]:
    return [f.id for f in findings if level is None or f.level == level]


def test_good_skill_passes_all_profiles() -> None:
    for profile in ("spec", "claude-code", "lenient"):
        assert validate(FIXTURES / "good", profile) == []


def test_a_path_to_skill_md_checks_its_folder() -> None:
    assert validate(FIXTURES / "good" / "SKILL.md") == []
    assert ids(validate(FIXTURES / "bad-sv004" / "SKILL.md")) == ["SV004"]


def test_every_rule_has_a_fixture_that_triggers_it() -> None:
    expected = {
        "bad-sv001": "SV001", "bad-sv002": "SV002", "bad-sv003": "SV003", "bad-sv004": "SV004",
        "bad-sv005": "SV005", "bad-sv006": "SV006", "bad-sv007": "SV007", "bad-sv008": "SV008",
        "bad-sv009": "SV009", "bad-sv010": "SV010", "bad-sv011": "SV011", "bad-sv012": "SV012",
        "bad-sv014": "SV014",
    }  # fmt: skip
    for folder, rule in expected.items():
        profile = "claude-code" if rule == "SV009" else "spec"
        assert rule in ids(validate(FIXTURES / folder, profile)), folder
    assert set(expected.values()) | {"SV013"} == set(CATALOG)


def test_name_dir_mismatch_sv004() -> None:
    (finding,) = validate(FIXTURES / "bad-sv004")
    assert finding.id == "SV004" and finding.level == "error" and finding.line == 2
    assert finding.message == "Directory name 'bad-sv004' must match skill name 'other-name'"


def test_name_dir_comparison_is_nfkc_normalised(tmp_path: Path) -> None:
    folder = tmp_path / "café-skill"
    folder.mkdir()
    (folder / "SKILL.md").write_text(f"---\nname: café-skill\ndescription: {DESC}\n---\nBody\n")
    assert validate(folder) == []


@pytest.mark.parametrize("bad", ["Bad", "a--b", "-a", "a-", "a_b", "a b", "x" * 65])
def test_bad_names_fail_sv003(tmp_path: Path, bad: str) -> None:
    folder = tmp_path / bad
    folder.mkdir()
    (folder / "SKILL.md").write_text(f'---\nname: "{bad}"\ndescription: {DESC}\n---\nBody\n')
    assert "SV003" in ids(validate(folder))


@pytest.mark.parametrize("good", ["a", "a1", "pdf-summarizer", "x" * 64, "技能"])
def test_valid_names_pass(tmp_path: Path, good: str) -> None:
    assert validate(write_skill(tmp_path, good)) == []


def test_missing_name_is_sv003(tmp_path: Path) -> None:
    folder = write_skill(tmp_path, "x-skill", front=f"description: {DESC}\n")
    (finding,) = validate(folder)
    assert (finding.id, finding.line, finding.message) == ("SV003", 1, "name is required")


def test_description_1024_passes_1025_fails(tmp_path: Path) -> None:
    ok = write_skill(tmp_path, "ok-skill", front=f"name: ok-skill\ndescription: {'x' * 1024}\n")
    assert validate(ok) == []
    over = write_skill(
        tmp_path, "over-skill", front=f"name: over-skill\ndescription: {'x' * 1025}\n"
    )
    (finding,) = validate(over)
    assert finding.id == "SV005" and "1025 characters" in finding.message and finding.line == 3
    assert ids(validate(FIXTURES / "bad-sv005")) == ["SV005"]
    blank = write_skill(tmp_path, "blank", front='name: blank\ndescription: "  "\n')
    assert ids(validate(blank)) == ["SV005"]


def test_frontmatter_problems_are_sv002_with_a_line(tmp_path: Path) -> None:
    (finding,) = validate(FIXTURES / "bad-sv002")
    assert (
        finding.id == "SV002" and finding.line == 2 and finding.message.startswith("invalid YAML")
    )
    for text, message in (
        ("# no frontmatter\n", "must start with a --- frontmatter block"),
        ("---\nname: x\n", "never closed"),
        ("---\n---\nBody\n", "block is empty"),
        ("---\n- a\n- b\n---\n", "must be a mapping"),
        ("", "must start with a --- frontmatter block"),
    ):
        folder = tmp_path / "t"
        folder.mkdir(exist_ok=True)
        (folder / "SKILL.md").write_text(text)
        (finding,) = validate(folder)
        assert finding.id == "SV002" and message in finding.message, text


def test_compatibility_and_metadata_types(tmp_path: Path) -> None:
    assert ids(validate(FIXTURES / "bad-sv006")) == ["SV006"]
    long = write_skill(
        tmp_path, "c1", front=f"name: c1\ndescription: {DESC}\ncompatibility: {'y' * 501}\n"
    )
    assert ids(validate(long)) == ["SV006"]
    fine = write_skill(
        tmp_path,
        "c2",
        front=f"name: c2\ndescription: {DESC}\ncompatibility: {'y' * 500}\nmetadata:\n  author: me\n",
    )
    assert validate(fine) == []
    assert ids(validate(FIXTURES / "bad-sv007")) == ["SV007"]


def test_unknown_key_fails_spec_profile() -> None:
    (finding,) = validate(FIXTURES / "bad-sv008", "spec")
    assert finding.id == "SV008" and finding.level == "error" and finding.line == 4
    assert finding.message == "Unexpected fields in frontmatter: argument-hint"
    assert validate(FIXTURES / "bad-sv008", "lenient") == []
    assert validate(FIXTURES / "bad-sv008", "claude-code") == []


def test_claude_fields_pass_claude_profile() -> None:
    assert len(CLAUDE_FIELDS) == 8
    assert validate(FIXTURES / "claude-fields", "claude-code") == []
    assert validate(FIXTURES / "claude-fields", "lenient") == []
    unexpected = [f.message for f in validate(FIXTURES / "claude-fields", "spec")]
    assert sorted(m.split(": ")[1] for m in unexpected) == sorted(
        k for k in CLAUDE_FIELDS if k != "allowed-tools"
    )


def test_unknown_keys_still_warn_in_lenient_and_fail_in_claude_profile(tmp_path: Path) -> None:
    folder = write_skill(
        tmp_path, "odd-skill", front=f"name: odd-skill\ndescription: {DESC}\ncolour: red\n"
    )
    assert [(f.id, f.level) for f in validate(folder, "lenient")] == [("SV008", "warning")]
    assert [(f.id, f.level) for f in validate(folder, "claude-code")] == [("SV008", "error")]


def test_context_must_be_fork() -> None:
    (finding,) = validate(FIXTURES / "bad-sv009", "claude-code")
    assert (finding.id, finding.level, finding.message) == (
        "SV009",
        "error",
        "context must be 'fork', not 'thread'",
    )
    assert ids(validate(FIXTURES / "bad-sv009", "spec")) == ["SV008"]


def test_boolean_string_and_hooks_types(tmp_path: Path) -> None:
    front = f"name: t1\ndescription: {DESC}\ndisable-model-invocation: yes please\nuser-invocable: 1\nmodel: 3\nargument-hint: [a, b]\nhooks: nope\n"
    messages = [
        f.message for f in validate(write_skill(tmp_path, "t1", front=front), "claude-code")
    ]
    assert any(m.startswith("disable-model-invocation must be true or false") for m in messages)
    assert any(m.startswith("user-invocable must be true or false") for m in messages)
    assert (
        "model must be a string" in messages
        and "argument-hint must be a string" in messages
        and "hooks must be a mapping" in messages
    )


def test_agent_without_fork_warns(tmp_path: Path) -> None:
    folder = write_skill(tmp_path, "a1", front=f"name: a1\ndescription: {DESC}\nagent: reviewer\n")
    (finding,) = validate(folder, "claude-code")
    assert (finding.id, finding.level) == (
        "SV009",
        "warning",
    ) and "unless context is 'fork'" in finding.message
    both = write_skill(
        tmp_path, "a2", front=f"name: a2\ndescription: {DESC}\nagent: reviewer\ncontext: fork\n"
    )
    assert validate(both, "claude-code") == []


def test_broken_link_reports_line() -> None:
    (finding,) = validate(FIXTURES / "bad-sv010")
    assert (finding.id, finding.line) == ("SV010", 8)
    assert finding.message == "link 'references/missing.md' does not exist"
    text = (FIXTURES / "bad-sv010" / "SKILL.md").read_text().splitlines()
    assert "references/missing.md" in text[finding.line - 1]


def test_links_in_code_urls_anchors_and_fragments_are_not_errors() -> None:
    assert validate(FIXTURES / "good") == []


def test_skill_md_over_500_lines_warns(tmp_path: Path) -> None:
    (finding,) = validate(FIXTURES / "bad-sv011")
    assert (finding.id, finding.level, finding.line) == ("SV011", "warning", 501)
    body = "".join(f"line {n}\n" for n in range(500 - 5))
    exactly = write_skill(tmp_path, "five-hundred", body=body)
    assert len((exactly / "SKILL.md").read_text().splitlines()) == 500 and validate(exactly) == []


def test_env_file_bundled_fails() -> None:
    findings = validate(FIXTURES / "bad-sv012")
    assert sorted(f.file for f in findings) == [".env", "references/id_rsa"]
    assert all(f.id == "SV012" and f.level == "error" for f in findings)


@pytest.mark.parametrize(
    "name", ["server.pem", "tls.key", "id_ed25519", ".env.production", "ID_RSA"]
)
def test_other_secret_names(tmp_path: Path, name: str) -> None:
    folder = write_skill(tmp_path, "s-skill")
    (folder / name).write_text("fake")
    assert ids(validate(folder)) == ["SV012"]


@pytest.mark.parametrize(
    "name", [".env.example", ".env.sample", "notes.txt", "key-notes.md", "publickey.txt"]
)
def test_safe_names_are_not_secrets(tmp_path: Path, name: str) -> None:
    folder = write_skill(tmp_path, "s-skill")
    (folder / name).write_text("fine")
    assert validate(folder) == []


def test_git_and_node_modules_are_not_searched(tmp_path: Path) -> None:
    folder = write_skill(tmp_path, "s-skill")
    for hidden in (".git", "node_modules"):
        (folder / hidden).mkdir()
        (folder / hidden / "id_rsa").write_text("x")
    assert validate(folder) == []


def test_empty_scripts_folder_warns(tmp_path: Path) -> None:
    (finding,) = validate(FIXTURES / "bad-sv014")
    assert (finding.id, finding.level) == ("SV014", "warning")
    folder = write_skill(tmp_path, "s-skill")
    (folder / "scripts").mkdir()
    assert ids(validate(folder)) == ["SV014"]
    (folder / "scripts" / "run.sh").write_text("echo")
    assert validate(folder) == []


def test_no_skill_md_is_sv001(tmp_path: Path) -> None:
    (finding,) = validate(FIXTURES / "bad-sv001")
    assert (finding.id, finding.file, finding.line) == ("SV001", "SKILL.md", 1)
    assert "has no SKILL.md" in finding.message


def test_unknown_profile_is_a_value_error() -> None:
    with pytest.raises(ValueError, match="unknown profile 'strict'"):
        validate(FIXTURES / "good", "strict")


def test_findings_are_sorted_with_skill_md_first(tmp_path: Path) -> None:
    folder = write_skill(tmp_path, "mixed", front=f"name: Mixed\ndescription: {DESC}\n")
    (folder / "id_rsa").write_text("x")
    assert [f.file for f in validate(folder)] == ["SKILL.md", "SKILL.md", "id_rsa"]
