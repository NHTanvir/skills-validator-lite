# Rules

Every finding has a stable id. List them with `skills-validator-lite rules`. Errors make the exit code 1; warnings do not unless you pass `--warnings-as-errors`.

## SV001: no SKILL.md in the folder

**Why.** An agent finds a skill by its `SKILL.md`. A folder without one is invisible.

Bad: a folder with only `README.md`. Good: add `SKILL.md`.

## SV002: frontmatter missing or invalid YAML

**Why.** The agent reads `name` and `description` from the frontmatter. If it cannot parse the block, it cannot see the skill. The line points at where the broken construct starts.

Bad:

```yaml
---
name: [oops
description: x
---
```

Good:

```yaml
---
name: my-skill
description: Does a thing. Use when asked to do the thing.
---
```

## SV003: name format

**Why.** Names must be portable across agents and file systems: at most 64 characters, lowercase, letters and digits and single hyphens, never starting or ending with a hyphen. A missing `name` is also SV003.

Bad: `Bad--Name-`. Good: `pdf-summarizer`.

## SV004: name differs from the directory name

**Why.** Agents match a skill by its folder. Both are compared after Unicode NFKC normalisation, so an accented name typed two ways is the same.

`Directory name 'orders-helper' must match skill name 'orders'`. Rename the folder or the `name`.

## SV005: description missing or too long

**Why.** The description is what decides whether the skill is used. It must exist and be at most 1,024 characters.

## SV006: compatibility

`compatibility` must be a string of at most 500 characters. Use it to say which agents or tools the skill needs.

## SV007: metadata

`metadata` must be a mapping, for example `metadata: { author: me }`. A bare string is an error.

## SV008: unexpected frontmatter field

`Unexpected fields in frontmatter: argument-hint`

**Why.** The Agent Skills spec allows `name`, `description`, `license`, `allowed-tools`, `metadata` and `compatibility`. Claude Code adds `argument-hint`, `disable-model-invocation`, `user-invocable`, `model`, `context`, `agent` and `hooks`.

Fix: use `--profile claude-code` for Claude Code skills, `--profile lenient` to make unknown keys a warning, or remove the key. See [unexpected-fields.md](unexpected-fields.md).

## SV009: Claude Code field has the wrong type

Checked in the `claude-code` and `lenient` profiles. `context` must be `fork`. `disable-model-invocation` and `user-invocable` must be booleans. `model`, `argument-hint` and `agent` must be strings. `hooks` must be a mapping. An `agent` with no `context: fork` is a warning because it has no effect.

## SV010: broken relative link in SKILL.md

**Why.** A link to a file that does not exist sends the agent nowhere. Links in code blocks and inline code, web links and `#anchors` are ignored. The line number is the line in the file.

## SV011: SKILL.md is longer than 500 lines (warning)

Move detail into `references/` and say when to read it.

## SV012: a secret-like file is bundled

Files named `.env`, `.env.*`, `id_rsa`, `id_dsa`, `id_ecdsa`, `id_ed25519`, `*.pem` or `*.key` anywhere in the skill. Files such as `.env.example` are fine. Remove the file, and rotate the secret if it was real. A skill is often copied to many machines and repositories.

## SV013: the same name in two scanned roots (warning)

Reported by `scan`. Agents then load both copies and the names clash. A skill reached through a symlink is one skill, not two.

## SV014: empty scripts/ folder (warning)

A `scripts/` folder with no files (a `.gitkeep` does not count) is usually a mistake. Add the scripts or remove the folder.
