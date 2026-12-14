# skills-validator-lite — validate Agent Skills (SKILL.md) locally, in pre-commit and in GitHub Actions

One command, or one Action line, that tells you with file and line whether every Agent Skill in your repository or home folder is valid for the spec and for Claude Code.

```bash
uvx skills-validator-lite check skills/pdf-summarizer
uvx skills-validator-lite check skills/* --profile claude-code
uvx skills-validator-lite scan                      # every skill in the usual folders, plus duplicates
```

```
skills/orders-helper/SKILL.md:2: error SV004 Directory name 'orders-helper' must match skill name 'orders' (rename the folder or the name)
skills/review/SKILL.md:4: error SV008 Unexpected fields in frontmatter: argument-hint (not allowed by the 'spec' profile; try --profile claude-code)
2 skill(s) checked: 2 error(s), 0 warning(s)
```

- **Built for CI.** Stable rule ids (`SV001` to `SV014`), exit codes 0, 1 and 2, and `--format text|json|github`. GitHub annotations show on the file and line in a pull request.
- **Profiles, not hard failures.** `spec` is strict (the default). `claude-code` accepts and type-checks Claude Code's own fields. `lenient` turns unknown keys into warnings.
- **Folder checks.** Relative links resolve, `SKILL.md` over 500 lines warns, a bundled `.env`, `id_rsa`, `*.pem` or `*.key` fails, an empty `scripts/` folder warns.
- **`scan` and duplicates.** It walks `.agents/skills`, `.claude/skills`, `.github/skills` and `.codex/skills` in your project and your home folder, plus any `--root` (and `--recursive`), and reports one name found in two places. Symlinked copies count once.
- **One dependency.** PyYAML. Works with `uvx` and `pipx run`.

## Rules

| Id | Level | Checks |
|---|---|---|
| SV001 | error | the folder has a `SKILL.md` |
| SV002 | error | the frontmatter is present and valid YAML (with line) |
| SV003 | error | name format: at most 64 characters, lowercase, no leading, trailing or double hyphen |
| SV004 | error | name equals the directory name (both NFKC-normalised) |
| SV005 | error | description present and at most 1,024 characters |
| SV006 | error | `compatibility` is a string of at most 500 characters |
| SV007 | error | `metadata` is a mapping |
| SV008 | error / warning | a key the profile does not allow (warning in `lenient`) |
| SV009 | error / warning | Claude Code field has the wrong type; `agent` without `context: fork` warns |
| SV010 | error | a relative link in `SKILL.md` points at nothing |
| SV011 | warning | `SKILL.md` is over 500 lines |
| SV012 | error | a secret-like file is bundled |
| SV013 | warning | the same skill name in two scanned roots |
| SV014 | warning | `scripts/` is empty |

Each rule, with a bad and a good example, is in [docs/rules.md](docs/rules.md).

## Use it

```bash
skills-validator-lite check <dir-or-SKILL.md>... [--profile spec|claude-code|lenient] [--format text|json|github] [--warnings-as-errors]
skills-validator-lite scan [--root DIR]... [--recursive] [--no-default-roots] [--project DIR] [--home DIR]
skills-validator-lite rules
```

Exit code 0 means no errors (and no warnings with `--warnings-as-errors`), 1 means errors, 2 means bad usage. From Python:

```python
from skills_validator_lite import validate

for finding in validate("skills/pdf-summarizer", profile="claude-code"):
    print(finding.id, finding.level, finding.file, finding.line, finding.message)
```

### JSON output

`--format json` prints a stable schema: `{"schema": 1, "summary": {"skills", "errors", "warnings"}, "findings": [{"id", "level", "file", "line", "message", "hint"}]}`.

### GitHub Action

```yaml
- uses: NHTanvir/skills-validator-lite@v0.1
  with:
    path: skills
    profile: claude-code
```

### Pre-commit

```yaml
repos:
  - repo: https://github.com/NHTanvir/skills-validator-lite
    rev: v0.1.0
    hooks:
      - id: skills-validator-lite
        args: [--profile, claude-code]
```

## For coding agents

```
After editing any SKILL.md run: uvx skills-validator-lite check <skill-dir> --profile claude-code
Fix every SVxxx error it prints (file:line given), then re-run until exit code 0.
Run `uvx skills-validator-lite scan` to find duplicate skills across .agents/.claude/.github/.codex roots.
```

## Docs

- ["Unexpected fields in frontmatter: argument-hint"](docs/unexpected-fields.md)
- ["Directory name 'x' must match skill name 'y'"](docs/directory-name-must-match.md)
- [How do I validate SKILL.md in GitHub Actions?](docs/github-actions.md)
- [Where should agent skills live: .agents/skills or .claude/skills?](docs/where-skills-live.md)
- [skills-validator-lite vs skills-ref](docs/vs-skills-ref.md)

## What this is not

Not the specification or a docs site, and no `to-prompt` generator. No installer, lockfile or registry. No model-based scoring of descriptions or trigger quality. No `--fix` that rewrites `SKILL.md`. No Cursor rules, `AGENTS.md` or other non-`SKILL.md` formats. No editor extension or web UI.

## Development

```bash
uv sync
uv run ruff check . && uv run mypy && uv run pytest
```

MIT licensed.
