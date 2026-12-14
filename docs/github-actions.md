# How do I validate SKILL.md in GitHub Actions?

Use the composite Action. It finds every `SKILL.md` below `path` and reports each problem on the file and line in the pull request:

```yaml
name: Skills
on: [pull_request]
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: NHTanvir/skills-validator-lite@v0.1
        with:
          path: skills
          profile: claude-code
```

Or run the CLI yourself:

```yaml
      - uses: astral-sh/setup-uv@v5
      - run: uvx skills-validator-lite@0.1 scan --no-default-roots --root skills --recursive --format github
```

`--format github` prints workflow commands such as `::error file=skills/x/SKILL.md,line=2::SV004 ...`. The job fails when there is an error. Add `--warnings-as-errors` to fail on warnings too.

## Pre-commit

```yaml
repos:
  - repo: https://github.com/NHTanvir/skills-validator-lite
    rev: v0.1.0
    hooks:
      - id: skills-validator-lite
        args: [--profile, claude-code]
```
