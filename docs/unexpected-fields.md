# "Unexpected fields in frontmatter: argument-hint"

This is the error from the strict spec check when a skill uses a key the spec does not define. Skills written for Claude Code use extra keys, so they fail a spec-only check.

The ids and messages here are the same as SV008 in this tool:

```
skills/review/SKILL.md:4: error SV008 Unexpected fields in frontmatter: argument-hint (not allowed by the 'spec' profile; try --profile claude-code)
```

Pick the profile that matches where the skill will run:

| Profile | Accepts | Unknown keys |
|---|---|---|
| `spec` (default) | `name`, `description`, `license`, `allowed-tools`, `metadata`, `compatibility` | error |
| `claude-code` | the spec keys plus `argument-hint`, `disable-model-invocation`, `user-invocable`, `model`, `context`, `agent`, `hooks`, with their types checked | error |
| `lenient` | same as `claude-code` | warning |

```bash
uvx skills-validator-lite check skills/review --profile claude-code
```
